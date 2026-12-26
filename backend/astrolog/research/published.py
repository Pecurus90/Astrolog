"""What the Minor Planet Center did of the user's measures (ricerca-registro.md, "Dagli enti"):
published and where, rejected, or still in its queues. Asked only for the user's own stations."""

import logging
import sqlite3
from collections import defaultdict
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum
from typing import Any

from .. import net
from ..clock import iso_z, parse_iso
from ..db.transaction import transaction
from ..orbits.fetch import Outcome
from . import checks, reports
from .checks import Round
from .register import A_NIGHT, NOT_UNKNOWN, PLACE, SAME, near
from .reports import Measure

log = logging.getLogger(__name__)


class State(StrEnum):
    """Where a measure is, for who it was sent to."""

    PROVISIONAL = "provisional"  # not sent, not found, or still in a queue
    CONFIRMED = "confirmed"
    REJECTED = "rejected"


# Where Are My Observations: the state of measures by the observer's name or by their line.
URL = "https://data.minorplanetcenter.net/api/wamo"  # [C MPC, WAMO API]
# The agency's row among the checks.
AGENCY = "mpc"
# How many are asked at a time.
AT_A_TIME = 2000  # [T] of the 50 000 it takes: an answer of a megabyte or two
# Its queues move in hours or days.
EVERY = timedelta(days=1)  # [C MPC WAMO help: a few to several days]
# The words of a measure nobody will publish. [C MPC WAMO help: observation status]
_NO = (
    "was rejected", "has been deleted", "is not a minor planet", "suspected to be artificial",
    "near-duplicate",
)  # fmt: skip

_fetch = net.fetch

# A name with its station is shorter, a line of 80 columns longer, its blank head aside.
_NAME_MOST = 60  # [C MPC OpticalObs: columns 1-12 may be blank] what is left are 68
# Whose word counts when a measure was sent twice.
_BEST = (State.CONFIRMED, State.PROVISIONAL, State.REJECTED)
# How long after its night a measure is sent, when only the observer's name says which it is.
SENT_WITHIN = timedelta(days=7)  # [T] later, a night nobody imported may be the one

# The measures of the user's own stations, where the newest file puts them, with what each file
# wrote.
_MINE = f"""
SELECT m.id, m.station, m.at_utc, m.state, n.ra_deg, n.dec_deg, s.ra_deg AS said_ra,
       s.dec_deg AS said_dec, s.raw
FROM register_measures m
JOIN register_sources n ON n.measure_id = m.id
  AND n.file_id = (SELECT MAX(file_id) FROM register_sources WHERE measure_id = m.id)
JOIN register_sources s ON s.measure_id = m.id
WHERE {PLACE} AND m.station IN (SELECT mpc_code FROM sites)
ORDER BY m.id
"""  # noqa: S608 - constant text
# What the Center says of a measure, and of which place; not if a file changed it meanwhile.
_SAID = """
UPDATE register_measures
SET state_at = CASE WHEN state = :state THEN state_at WHEN :state <> 'provisional' THEN :now END,
  unread = CASE WHEN state = :state THEN unread ELSE :state <> 'provisional' END,
  state = :state, published_in = :in, said = :said, submission = :submission, unknown_at = NULL,
  said_ra_deg = :ra, said_dec_deg = :dec
WHERE id = :id AND at_utc = :at AND (:ra, :dec) = (
  SELECT ra_deg, dec_deg FROM register_sources WHERE measure_id = :id ORDER BY file_id DESC LIMIT 1)
"""
# That the Center, asked, does not know a measure; not one a file changed meanwhile.
_UNKNOWN = """
UPDATE register_measures SET unknown_at = :now
WHERE id = :id AND at_utc = :at AND said IS NULL AND (:ra, :dec) = (
  SELECT ra_deg, dec_deg FROM register_sources WHERE measure_id = :id ORDER BY file_id DESC LIMIT 1)
"""


@dataclass(frozen=True, slots=True)
class _Row:
    """A measure the Center's word may be of, by one of the ways to ask."""

    id: int
    at: datetime
    ra_deg: float
    dec_deg: float
    done: bool  # confirmed already: it only says which night was sent
    asks: bool  # a file that asks this way has the place that counts now
    corrected: bool  # one that asks this way had another: a word without a place may be of that


@dataclass(frozen=True, slots=True)
class _Word:
    """The Center's word on one measure."""

    state: State
    published_in: str | None
    said: str
    seen: Measure | None  # where and when; None: it hides them until published
    sent: datetime | None  # when it reached the Center
    submission: str | None  # what the Center calls that sending


def _own_name(raw: str) -> str | None:
    """The observer's name as the file wrote it, capitals and all; None: an 80-column line."""
    keys, _, values = raw.partition("\n")
    if not values:
        return None
    return dict(zip(keys.split("|"), values.split("|"), strict=False)).get("trkSub") or None


def _identifiers(conn: sqlite3.Connection) -> dict[str, list[_Row]]:
    """What to ask, each with the measures it may be: the observer's name and station, or the line
    as it was sent."""
    out: dict[str, dict[int, _Row]] = defaultdict(dict)
    for r in conn.execute(_MINE):
        at, own = parse_iso(r["at_utc"]), _own_name(r["raw"])
        assert at is not None  # the register writes it
        if own is None and "\n" in r["raw"]:
            continue  # an ADES row without the observer's name: nothing to ask it by
        key = r["raw"] if own is None else f"{own} {r['station']}"
        had = out[key].get(r["id"])
        here = near((r["said_ra"], r["said_dec"]), (r["ra_deg"], r["dec_deg"]))
        out[key][r["id"]] = _Row(
            r["id"], at, r["ra_deg"], r["dec_deg"], done=r["state"] == State.CONFIRMED,
            asks=here or (had is not None and had.asks),
            corrected=not here or (had is not None and had.corrected),
        )  # fmt: skip
    return {key: list(rows.values()) for key, rows in out.items()}


def reached(submission: str) -> datetime | None:
    """When a sending reached the Center, from its name: '2026-12-09T09:00:00.001_0000Abcd'."""
    return parse_iso(f"{submission.partition('_')[0]}Z")


def _word(record: Mapping[str, Any]) -> _Word:
    """One record of the answer."""
    line, said = str(record.get("obs80") or ""), str(record.get("status_decoded") or "")
    ref = " ".join(str(record.get("ref") or "").split())
    said = said.partition(f"({record.get('obsid')}) ")[2] or said  # without the line it repeats
    state = State.PROVISIONAL
    if ref and "published in" in said:
        state = State.CONFIRMED
    elif any(w in said for w in _NO):
        state = State.REJECTED
    found = reports.read(line).measures
    submission = str(record.get("submission_id") or "")
    sent = reached(submission)
    return _Word(state, ref or None, said, found[0] if found else None, sent, submission or None)


def _same(row: _Row, m: Measure) -> bool:
    """Whether the Center's measure is the register's."""
    assert m.ra_deg is not None and m.dec_deg is not None  # a line of 80 columns has a place
    return abs(m.at - row.at) <= SAME and near((m.ra_deg, m.dec_deg), (row.ra_deg, row.dec_deg))


def _sent_then(rows: Sequence[_Row], sent: datetime | None) -> list[_Row]:
    """The measures a sending holds, when only the observer's name says so: the last night before
    it. That name may be another object's on another night."""
    before = [r for r in rows if sent is not None and r.at <= sent]
    if sent is None or not before:
        return []
    last = max(r.at for r in before)
    return [r for r in before if last - r.at <= A_NIGHT] if sent - last <= SENT_WITHIN else []


def _matched(
    asked: str, rows: Sequence[_Row], words: Sequence[_Word]
) -> Iterator[tuple[_Row, _Word]]:
    """Each measure with its words: by its place; when the Center hides the places, by the night it
    was sent, if those of that sending all say the same and there is one for each."""
    hidden: dict[datetime | None, list[_Word]] = defaultdict(list)
    placed: dict[datetime | None, set[int]] = defaultdict(set)
    for w in words:
        if w.seen is None:
            hidden[w.sent].append(w)
            continue
        for r in rows:
            if _same(r, w.seen):
                placed[w.sent].add(r.id)
                yield r, w
    for sent, said in hidden.items():
        its = rows if len(asked) > _NAME_MOST else _sent_then(rows, sent)
        left = [r for r in its if r.id not in placed[sent]]
        if len({w.said for w in said}) == 1 and len(left) <= len(said):
            yield from ((r, said[0]) for r in left if not r.corrected)


def _found(answer: object) -> Iterator[tuple[str, list[_Word]]]:
    """The answer's records by what was asked, those that read. ValueError: not WAMO's answer."""
    if not isinstance(answer, dict) or not isinstance(answer.get("found"), list):
        raise ValueError
    for one in answer["found"]:
        for asked, records in one.items() if isinstance(one, dict) else ():
            good = [r for r in records if isinstance(r, dict)] if isinstance(records, list) else []
            yield asked.strip(), [_word(r) for r in good]


def _batches(asked: Sequence[str]) -> Iterable[Sequence[str]]:
    """What to ask, a request at a time."""
    return (asked[i : i + AT_A_TIME] for i in range(0, len(asked), AT_A_TIME))


def check(conn: sqlite3.Connection, now: datetime) -> str:
    """One round: 'ok', or why it stopped; what it learned before stays."""
    rows, best = _identifiers(conn), {}
    knew: dict[str, bool] = {}  # what was asked, and whether the Center knew of it
    status = str(Outcome.OK)
    waiting = [k for k, its in rows.items() if any(not r.done and r.asks for r in its)]
    for batch in _batches(waiting):
        answer, failure = net.ask_why(lambda url, ids=batch: _fetch(url, payload=list(ids)), URL)
        try:
            if failure is None:
                known = _hear(best, {k.strip(): rows[k] for k in batch}, answer)
                knew |= {k: k.strip() in known for k in batch}
        except ValueError:
            log.warning("ricerca: la risposta di WAMO non si legge")
            failure = Outcome.BAD_ANSWER
        if failure is not None:
            status = str(failure)
            break
    changed = sum(w.state != State.PROVISIONAL for _, w in best.values())
    with transaction(conn):
        said = [
            {"state": w.state, "in": w.published_in, "said": w.said,
             "submission": w.submission, "id": r.id, "at": iso_z(r.at),
             "ra": r.ra_deg, "dec": r.dec_deg, "now": iso_z(now)}
            for r, w in best.values()
        ]  # fmt: skip
        conn.executemany(_SAID, said)
        conn.executemany(NOT_UNKNOWN, {(r.id,) for k, yes in knew.items() if yes for r in rows[k]})
        conn.executemany(_UNKNOWN, _unknown(rows, knew, now))
        checks.record(conn, AGENCY, now, Round(status, changed, EVERY))
    return status


def _unknown(
    rows: Mapping[str, Sequence[_Row]], knew: Mapping[str, bool], now: datetime
) -> list[dict[str, Any]]:
    """The measures the Center does not know by any of the ways to ask: where it knows the name the
    word may be of another night, and of one it was not asked nothing is said."""
    # a line since corrected is no longer asked: it says nothing of the new one
    known = {r.id for k, its in rows.items() if knew.get(k, True) for r in its if r.asks}
    return [
        {"id": r.id, "at": iso_z(r.at), "ra": r.ra_deg, "dec": r.dec_deg, "now": iso_z(now)}
        for its in rows.values()
        for r in its if r.id not in known
    ]  # fmt: skip


def _hear(
    best: dict[int, tuple[_Row, _Word]], rows: Mapping[str, Sequence[_Row]], answer: object
) -> set[str]:
    """The words of one answer, the best of each measure kept: sent twice, the second is refused as
    a duplicate of the first; of what it knew something. ValueError: not WAMO's answer."""
    known = set()
    for asked, words in _found(answer):
        if words:
            known.add(asked)
        for r, w in _matched(asked, rows.get(asked, ()), words):
            had = best.get(r.id)
            if not r.done and (had is None or _BEST.index(w.state) < _BEST.index(had[1].state)):
                best[r.id] = r, w
    return known


def step(conn: sqlite3.Connection, now: datetime) -> str | None:
    """The round when it is due and a station is the user's; None: not now."""
    return check(conn, now) if checks.due(conn, AGENCY, now) else None
