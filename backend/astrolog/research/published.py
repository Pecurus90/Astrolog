"""What the Minor Planet Center did of the user's measures (ricerca.md, "Dagli enti"): published and
where, rejected, or still in its queues. Asked only for the stations the user says are theirs."""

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
from . import reports
from .register import A_NIGHT, SAME, near
from .reports import Measure

log = logging.getLogger(__name__)


class State(StrEnum):
    """Where a measure is, for who it was sent to."""

    PROVISIONAL = "provisional"  # not sent, not found, or still in a queue
    CONFIRMED = "confirmed"
    REJECTED = "rejected"


# Where Are My Observations: the state of measures by the observer's name or by their line.
URL = "https://data.minorplanetcenter.net/api/wamo"  # [C MPC, WAMO API]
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

# The measures not confirmed yet of the user's own stations, where the newest file puts them, with
# what each file wrote.
_WAITING = """
SELECT m.id, m.station, m.at_utc, n.ra_deg, n.dec_deg, s.ra_deg AS said_ra, s.dec_deg AS said_dec,
       s.raw
FROM register_measures m
JOIN register_sources n ON n.measure_id = m.id
  AND n.file_id = (SELECT MAX(file_id) FROM register_sources WHERE measure_id = m.id)
JOIN register_sources s ON s.measure_id = m.id
WHERE m.what = 'place' AND m.state <> 'confirmed'
  AND m.station IN (SELECT mpc_code FROM sites WHERE mpc_code IS NOT NULL)
ORDER BY m.id
"""
# What the Center says of a measure, and of which place.
_SAID = """
UPDATE register_measures SET state = ?, published_in = ?, said = ?,
  said_ra_deg = (SELECT ra_deg FROM register_sources WHERE measure_id = ? ORDER BY file_id DESC),
  said_dec_deg = (SELECT dec_deg FROM register_sources WHERE measure_id = ? ORDER BY file_id DESC)
WHERE id = ?
"""
# How the last round went, one row.
_RECORD = """
INSERT INTO register_checks (agency, attempted_at, status, succeeded_at, changed, next_at)
VALUES ('mpc', :at, :status, :ok_at, :changed, :next)
ON CONFLICT (agency) DO UPDATE SET attempted_at = excluded.attempted_at, status = excluded.status,
  succeeded_at = COALESCE(excluded.succeeded_at, register_checks.succeeded_at),
  changed = excluded.changed, next_at = excluded.next_at
"""
# The same, read.
_CHECKED = (
    "SELECT attempted_at, status, succeeded_at, changed, next_at FROM register_checks"
    " WHERE agency = 'mpc'"
)
# Whether a measure of theirs is there to ask of.
_ASKED = "SELECT 1 FROM sites WHERE mpc_code IS NOT NULL LIMIT 1"


@dataclass(frozen=True, slots=True)
class _Row:
    """A measure waiting for the Center's word."""

    id: int
    at: datetime
    ra_deg: float
    dec_deg: float


@dataclass(frozen=True, slots=True)
class _Word:
    """The Center's word on one measure."""

    state: State
    published_in: str | None
    said: str
    seen: Measure | None  # where and when; None: it hides them until published
    sent: datetime | None  # when it reached the Center


def _own_name(raw: str) -> str | None:
    """The observer's name as the file wrote it, capitals and all; None: an 80-column line."""
    keys, _, values = raw.partition("\n")
    if not values:
        return None
    return dict(zip(keys.split("|"), values.split("|"), strict=False)).get("trkSub") or None


def _identifiers(conn: sqlite3.Connection) -> dict[str, list[_Row]]:
    """What to ask, each with the measures it may be: the observer's name and station, or the line
    as it was sent."""
    out: dict[str, list[_Row]] = defaultdict(list)
    for r in conn.execute(_WAITING):
        at, own = parse_iso(r["at_utc"]), _own_name(r["raw"])
        assert at is not None  # the register writes it
        # an older file's place, since corrected: what became of it says nothing of the new one
        if not near((r["said_ra"], r["said_dec"]), (r["ra_deg"], r["dec_deg"])):
            continue
        if own is None and "\n" in r["raw"]:
            continue  # an ADES row without the observer's name: nothing to ask it by
        key = r["raw"] if own is None else f"{own} {r['station']}"
        out[key].append(_Row(r["id"], at, r["ra_deg"], r["dec_deg"]))
    return out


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
    sent = parse_iso(f"{str(record.get('submission_id') or '').partition('_')[0]}Z")
    return _Word(state, ref or None, said, found[0] if found else None, sent)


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
) -> Iterator[tuple[int, _Word]]:
    """Each measure with its words: by its place; when the Center hides the places, by the night it
    was sent, if those of that sending all say the same and there is one for each."""
    hidden: dict[datetime | None, list[_Word]] = defaultdict(list)
    placed = set()
    for w in words:
        if w.seen is None:
            hidden[w.sent].append(w)
            continue
        for r in rows:
            if _same(r, w.seen):
                placed.add(r.id)
                yield r.id, w
    for sent, said in hidden.items():
        its = rows if len(asked) > _NAME_MOST else _sent_then(rows, sent)
        left = {r.id for r in its} - placed
        if len({w.said for w in said}) == 1 and len(left) <= len(said):
            yield from ((i, said[0]) for i in left)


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
    waiting, best = _identifiers(conn), {}
    status = str(Outcome.OK)
    for batch in _batches(list(waiting)):
        answer, failure = net.ask_why(lambda url, ids=batch: _fetch(url, payload=list(ids)), URL)
        try:
            if failure is None:
                _hear(best, {k.strip(): waiting[k] for k in batch}, answer)
        except ValueError:
            log.warning("ricerca: la risposta di WAMO non si legge")
            failure = Outcome.BAD_ANSWER
        if failure is not None:
            status = str(failure)
            break
    ok = status == Outcome.OK
    changed = sum(w.state != State.PROVISIONAL for w in best.values())
    with transaction(conn):
        said = [(w.state, w.published_in, w.said, i, i, i) for i, w in best.items()]
        conn.executemany(_SAID, said)
        conn.execute(
            _RECORD,
            {
                "at": iso_z(now),
                "status": status,
                "ok_at": iso_z(now) if ok else None,
                "changed": changed,
                "next": iso_z(now + EVERY),
            },
        )
    return status


def _hear(best: dict[int, _Word], waiting: Mapping[str, Sequence[_Row]], answer: object) -> None:
    """The words of one answer, the best of each measure kept: sent twice, the second is refused as
    a duplicate of the first. ValueError: not WAMO's answer."""
    for asked, words in _found(answer):
        for i, w in _matched(asked, waiting.get(asked, ()), words):
            if i not in best or _BEST.index(w.state) < _BEST.index(best[i].state):
                best[i] = w


def step(conn: sqlite3.Connection, now: datetime) -> str | None:
    """The round when it is due and a station is the user's; None: not now."""
    last = conn.execute(_CHECKED).fetchone()
    if conn.execute(_ASKED).fetchone() is None or (last and last["next_at"] > iso_z(now)):
        return None
    return check(conn, now)


def state(conn: sqlite3.Connection) -> dict:
    """How the last round went and when the next is; every field null when never asked."""
    row = conn.execute(_CHECKED).fetchone()
    never = dict.fromkeys(("attempted_at", "status", "succeeded_at", "next_at")) | {"changed": 0}
    return dict(row) if row else never
