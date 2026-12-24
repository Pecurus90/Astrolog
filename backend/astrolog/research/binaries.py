"""Eclipsing binaries into `eclipsing_binaries`: Kreiner's elements kept current at Krakow, with
place, magnitudes and eclipse length from the GCVS. A failed round leaves the copy as it was."""

import json
import logging
import re
import sqlite3
from collections.abc import Iterator
from dataclasses import asdict, dataclass, fields
from datetime import datetime, timedelta

from .. import net
from ..clock import iso_z
from ..db.transaction import transaction

# One pace and one set of outcomes for the lists from the network.
from ..orbits.fetch import EVERY_DAYS, RETRY_DAYS, Outcome

log = logging.getLogger(__name__)

# Kreiner's elements as Krakow updates them; VizieR's J/AcA/54/207 stops at 2004.
# [C Kreiner 2004, Acta Astronomica 54, 207: linear elements; the page asks for the citation]
ELEMENTS_URL = "https://www.as.up.krakow.pl/ephem/EPHEM.TXT"
# VizieR's servers, the CDS first, then its official mirror.
VIZIER = ("https://vizier.cds.unistra.fr", "https://vizier.cfa.harvard.edu")
# The GCVS's eclipsing stars as tab-separated lines, positions in decimal degrees.
# [C GCVS 5.1, VizieR B/gcvs: magnitudes, type, `M-m/D` the eclipse in per cent of the period]
GCVS_QUERY = (
    "/viz-bin/asu-tsv?-source=B/gcvs/gcvs_cat&-out.max=unlimited&-oc.form=dec"
    "&-out=GCVS,VarType,magMax,l_Min1,Min1,M-m/D,_RAJ2000,_DEJ2000&VarType=E*"
)
SOURCE = "Kreiner, Acta Astronomica 54, 207 (Cracovia); GCVS, VizieR"  # the credit
# A page of apology is an answer too: fewer stars than this is not the list.
LEAST_STARS = 1000  # [T] some 2600 stars are in both lists

_fetch = net.fetch


@dataclass(frozen=True, slots=True)
class Elements:
    """A star's linear elements of its primary minimum: HJD = m0 + E x period, days."""

    m0_hjd: float
    m0_err_d: float
    period_d: float
    period_err_d: float
    last_year: int  # of the last minimum used


@dataclass(frozen=True, slots=True)
class Binary:
    """A row of `eclipsing_binaries`, in the table's order after `id`."""

    name: str  # "RZ Cas", "bet Per", "V367 Cyg"
    m0_hjd: float
    m0_err_d: float
    period_d: float
    period_err_d: float
    last_year: int
    ra_deg: float
    dec_deg: float
    type: str
    mag_max: float
    mag_min: float
    eclipse_d: float | None  # None: in contact, it varies all the time


# Krakow's line: constellation, star, minima used, M0 and period with the error of their last
# digits, the counts, first and last year.
_LINE = re.compile(
    r"(?P<con>\w{3}) (?P<star>[\w ]+?)\s+(?P<minima>ALL|PRI|SEC)\s+"
    r"(?P<m0>\d+\.\d+)\s*\((?P<m0_err>\d+)\)\s+(?P<per>\d+\.\d+)\s*\((?P<per_err>\d+)\)"
    r".*?\b\d{4}-(?P<last>\d{4})\b",
    re.IGNORECASE,
)
# Columns after `id`.
_FIELDS = tuple(f.name for f in fields(Binary))
# Writes one star; its id stays, a saved plan names it.
_UPSERT = (
    f"INSERT INTO eclipsing_binaries ({', '.join(_FIELDS)})"  # noqa: S608 - constant columns
    f" VALUES ({', '.join(f':{f}' for f in _FIELDS)}) ON CONFLICT (name) DO UPDATE SET "
    + ", ".join(f"{f} = excluded.{f}" for f in _FIELDS[1:])
)
# Takes out the stars the new lists no longer hold: their old hour would be planned for ever.
_DROP = "DELETE FROM eclipsing_binaries WHERE name NOT IN (SELECT value FROM json_each(?))"
# Writes the outcome of the last round, the count and when the next is due.
_RECORD = """
INSERT INTO binaries_fetch(id, attempted_at, status, succeeded_at, stars, next_at)
VALUES(1, :at, :status, :ok_at, :stars, :next)
ON CONFLICT(id) DO UPDATE SET attempted_at = excluded.attempted_at, status = excluded.status,
  succeeded_at = COALESCE(excluded.succeeded_at, binaries_fetch.succeeded_at),
  stars = excluded.stars, next_at = excluded.next_at
"""
_COUNT = "SELECT COUNT(*) FROM eclipsing_binaries"  # stars in the copy
_NEXT = "SELECT next_at FROM binaries_fetch"  # when the round is due


def star_key(designation: str, constellation: str) -> str:
    """One key for the two lists: 'V0367 Cyg' and 'CYG V367' are the same star."""
    star = re.sub(r"^V0+(?=\d)", "V", " ".join(designation.split()).upper())
    return f"{star} {constellation.upper()}"


def _last_digits(value: str, error: str) -> float:
    """'2452500.352' with '(3)' is 0.003: the error counts the last digits written."""
    return int(error) * 10.0 ** -len(value.partition(".")[2])


def elements(text: str) -> Iterator[tuple[str, Elements]]:
    """Krakow's stars with a primary minimum and known errors: a '(*)' error has no size, and
    elements of the secondary alone ('SEC') say nothing of the primary."""
    for line in text.splitlines():
        m = _LINE.match(line)
        if m is None or m["minima"].upper() == "SEC":
            continue
        yield (
            star_key(m["star"], m["con"]),
            Elements(
                float(m["m0"]),
                _last_digits(m["m0"], m["m0_err"]),
                float(m["per"]),
                _last_digits(m["per"], m["per_err"]),
                int(m["last"]),
            ),
        )


def gcvs(text: str) -> Iterator[dict[str, str]]:
    """The rows of a VizieR tab-separated answer: names, units and dashes, then the data."""
    lines = [x for x in text.splitlines() if x.strip() and not x.startswith("#")]
    if not lines:
        return
    head = [x.strip() for x in lines[0].split("\t")]
    for line in lines[3:]:
        cells = [x.strip() for x in line.split("\t")]
        if len(cells) == len(head):
            yield dict(zip(head, cells, strict=True))


def _binary(row: dict[str, str], known: dict[str, Elements]) -> Binary | None:
    """A GCVS star with its elements; None without them, a magnitude, a place, or the eclipse's
    length of a detached or semidetached pair (EA)."""
    star, _, constellation = row["GCVS"].rpartition(" ")
    el = known.get(star_key(star, constellation))
    if el is None or not (row["magMax"] and row["Min1"] and row["_RAJ2000"] and row["_DEJ2000"]):
        return None
    brightest, faintest = float(row["magMax"]), float(row["Min1"])
    if row["l_Min1"] == "(":  # an amplitude
        faintest += brightest
    eclipse = None
    if row["VarType"].startswith("EA"):
        share = re.match(r"\d+", row["M-m/D"])
        if share is None or not int(share[0]):
            return None
        eclipse = int(share[0]) / 100 * el.period_d
    elif not row["VarType"].startswith(("EB", "EW")):
        return None  # 'E': nobody says whether it is ever out of eclipse
    name = f"{re.sub(r'^V0+(?=[0-9])', 'V', star.strip())} {constellation}"
    return Binary(
        name=name,
        ra_deg=float(row["_RAJ2000"]),
        dec_deg=float(row["_DEJ2000"]),
        type=row["VarType"],
        mag_max=brightest,
        mag_min=faintest,
        eclipse_d=eclipse,
        **asdict(el),
    )


def joined(krakow: str, vizier: str) -> list[Binary]:
    """Every star both lists know. ValueError when too few: a changed format or a page that is
    not the list."""
    known = dict(elements(krakow))
    try:
        found = [b for row in gcvs(vizier) if (b := _binary(row, known)) is not None]
    except KeyError as e:
        raise ValueError(f"colonna mancante: {e}") from e
    if len(found) < LEAST_STARS:
        raise ValueError(f"solo {len(found)} stelle nei due elenchi")
    return found


def _ask_vizier() -> tuple[object, net.Failure | None]:
    """The GCVS from the first of VizieR's servers that answers."""
    answer, failure = None, None
    for server in VIZIER:
        answer, failure = net.ask_why(_fetch, server + GCVS_QUERY)
        if failure is None:
            break
    return answer, failure


def refresh(conn: sqlite3.Connection, now: datetime) -> str:
    """One round, written and recorded: 'ok', or why it failed with the copy left as it was."""
    krakow, failure = net.ask_why(_fetch, ELEMENTS_URL)
    vizier = None
    if failure is None:
        vizier, failure = _ask_vizier()
    status: str = failure or Outcome.OK
    if failure is None:
        try:
            found = joined(str(krakow), str(vizier))
        except ValueError:
            log.warning("binarie: gli elenchi non si leggono, la copia resta", exc_info=True)
            status = Outcome.BAD_ANSWER
        else:
            with transaction(conn):
                conn.executemany(_UPSERT, [asdict(b) for b in found])
                conn.execute(_DROP, (json.dumps([b.name for b in found]),))
    _record(conn, now, status)
    return status


def _record(conn: sqlite3.Connection, now: datetime, status: str) -> None:
    """Writes the round's outcome; next round in a month, or a day after a failure."""
    ok = status == Outcome.OK
    wait = EVERY_DAYS if ok else RETRY_DAYS
    with transaction(conn):
        conn.execute(
            _RECORD,
            {
                "at": iso_z(now),
                "status": status,
                "ok_at": iso_z(now) if ok else None,
                "stars": conn.execute(_COUNT).fetchone()[0],
                "next": iso_z(now + timedelta(days=wait)),
            },
        )


def step(conn: sqlite3.Connection, now: datetime) -> str | None:
    """The monthly round, only once the user has asked for the list; None: not due."""
    row = conn.execute(_NEXT).fetchone()
    if row is None or row[0] > iso_z(now):
        return None
    return refresh(conn, now)
