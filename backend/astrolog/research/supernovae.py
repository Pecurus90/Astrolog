"""Active supernovae into `supernovae`: place, type, host galaxy, the last magnitude anybody
measured and the brightest, from the Bright Supernova pages."""

import html
import json
import re
import sqlite3
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import asdict, dataclass, fields
from datetime import UTC, date, datetime

from .. import net
from . import lists, newcomers

KIND = "supernova"  # the blocks' kind, the plugin's word for it
# Who the list comes from.
CREDIT = "Bright Supernova, D. Bishop"  # [C rochesterastronomy.org/supernova.html]
# Every active object as a table, made "so that it can easily be parsed by automated programs".
LIST_URL = "https://www.rochesterastronomy.org/snimages/snactive.html"  # [C the page itself]
# The page is made again every day.
EVERY_DAYS = 1  # [C the page: "Page re-generated at"]
# A page of apology is an answer too: fewer objects than this is not the list.
LEAST_ROWS = 100  # [T] 1000 are supernovae, or may be, of 8476
# Its columns: another table, or these in another order, is not the list.
_COLUMNS = (
    "SN", "Host Galaxy", "R.A.", "Decl.", "Offset", "Latest Mag", "Last Observed", "Type", "z",
    "Max Mag", "Max Mag Date", "First Observed", "Discoverer(s)", "AKA",
)  # fmt: skip
# A supernova's name, with the prefix of one nobody has classified. [C IAU, TNS naming]
_NAME = re.compile(r"(AT)?((?:19|20)\d\d[A-Za-z]+)")
# The types of a supernova; novae, luminous blue variables and nuclei are others.
_TYPE = re.compile(r"I|SLSN|SN$")  # [C TNS: object types, as the page shortens them]
# A survey's own name, with the year it first saw the object.
_SURVEY = re.compile(r"(?:ZTF|ATLAS|Gaia|PS|GOTO)(\d\d)[a-z]")  # [C TNS: internal names]
# Seen so many years before its name was given, it is a nucleus or a variable that came back.
_OLD_YEARS = 2  # [T] one may be just December and January
_UNKNOWN = "unk"  # the page's word for a type nobody has found
_NOWHERE = "none"  # and for a host galaxy nobody has found
# So near that a supernova would be seen by eye: what nobody has classified there is a nova.
_NEXT_DOOR = frozenset({"M31", "M33", "LMC", "SMC"})  # [C SN 1987A mag 2.9, S And 1885 mag 5.8]

_fetch = net.fetch


@dataclass(frozen=True, slots=True)
class Supernova:
    """One active supernova, or an object in a galaxy that may be one."""

    designation: str  # "2026ahvu": it stays when a type is found
    name: str  # "SN 2026ahvu", "AT 2026apjr"
    ra_deg: float
    dec_deg: float
    type: str  # "Ia-91T"; "": nobody has classified it
    host: str  # its galaxy; "": not known
    mag: float  # the last anybody measured
    seen: str  # its day
    peak_mag: float  # the brightest measured
    peak_day: str
    other_names: str  # its other names, comma separated


def _day(written: str) -> str:
    """'2026/12/08' as the app writes a day. ValueError: not one."""
    return date.fromisoformat(written.replace("/", "-")).isoformat()


def _degrees(written: str) -> float:
    """'-47:13:39.39' in the unit of its first number, sign included."""
    whole, minutes, seconds = written.split(":")
    size = abs(float(whole)) + (float(minutes) + float(seconds) / 60) / 60
    return -size if whole.startswith("-") else size


def _supernova(r: Mapping[str, str]) -> Supernova | None:
    """One row; None: something else, or nobody says what it is and its galaxy does not help.
    ValueError: a row without what a plan needs."""
    named = _NAME.fullmatch(r["SN"])
    host = "" if r["Host Galaxy"] == _NOWHERE else r["Host Galaxy"]
    type_ = "" if r["Type"] == _UNKNOWN else r["Type"]
    if named is None:
        return None
    if not (_TYPE.match(type_) if type_ else _may_be(named[2], host, r["AKA"])):
        return None
    seen = _day(r["Last Observed"])
    return Supernova(
        designation=named[2],
        name=f"{named[1] or 'SN'} {named[2]}",
        ra_deg=_degrees(r["R.A."]) * 15,
        dec_deg=_degrees(r["Decl."]),
        type=type_,
        host=host,
        mag=float(r["Latest Mag"].rstrip("*")),
        seen=seen,
        peak_mag=float(r["Max Mag"]),
        peak_day=min(_day(r["Max Mag Date"]), seen),  # some are typed in the future
        other_names=r["AKA"],
    )


def _may_be(designation: str, host: str, other_names: str) -> bool:
    """Whether one nobody has classified may be a supernova: in a galaxy, not next door, and never
    seen years before."""
    years = [int(designation[2:4]) - int(y) for y in _SURVEY.findall(other_names)]
    return host not in ("", *_NEXT_DOOR) and max(years, default=0) < _OLD_YEARS


def _cells(row: str) -> list[str]:
    """The text of a table row's cells."""
    cells = re.split(r"<t[dh][^>]*>", row)[1:]
    return [" ".join(html.unescape(re.sub(r"<[^>]+>", " ", c)).split()) for c in cells]


def _rows(page: str) -> Iterator[Mapping[str, str]]:
    """The list's rows by column; none without its heading."""
    found = False
    for row in re.split(r"<tr[^>]*>", page):
        cells = _cells(row)
        if tuple(cells) == _COLUMNS:
            found = True
        elif found and len(cells) == len(_COLUMNS):
            yield dict(zip(_COLUMNS, cells, strict=True))


def supernovae(page: object) -> list[Supernova]:
    """Every supernova of the page. ValueError when too few: a changed format or another page."""
    found = {}
    for row in _rows(str(page)):
        try:
            one = _supernova(row)
        except ValueError:
            continue
        if one is not None:
            found[one.designation] = one
    if len(found) < LEAST_ROWS:
        raise ValueError(f"solo {len(found)} supernove")
    return list(found.values())


def _read(_conn: sqlite3.Connection) -> list[Supernova]:
    """The list as the page has it now."""
    return supernovae(lists.ask(_fetch, LIST_URL))


# Columns after `id`.
_FIELDS = tuple(f.name for f in fields(Supernova))
# Writes one supernova; its id stays, a saved plan names it.
_UPSERT = (
    f"INSERT INTO supernovae ({', '.join(_FIELDS)})"  # noqa: S608 - constant columns
    f" VALUES ({', '.join(f':{f}' for f in _FIELDS)}) ON CONFLICT (designation) DO UPDATE SET "
    + ", ".join(f"{f} = excluded.{f}" for f in _FIELDS if f != "designation")
)
# Takes out those the page no longer follows, but the user's own: a year later their galaxy is shot.
_DROP = (
    "DELETE FROM supernovae WHERE designation NOT IN (SELECT value FROM json_each(?))"
    " AND name NOT IN (SELECT name FROM research_done WHERE kind = 'supernova')"
)
# Once classified an AT is an SN, and back if it was a mistake: its nights follow its name.
_RENAME = (
    "UPDATE research_done SET name ="
    " (SELECT s.name FROM supernovae s WHERE s.designation = substr(research_done.name, 4))"
    " WHERE kind = 'supernova'"
    " AND substr(name, 4) IN (SELECT designation FROM supernovae)"
)


def write(conn: sqlite3.Connection, found: Sequence[Supernova]) -> None:
    """The copy becomes the list. Caller's transaction."""
    newcomers.meet(conn, KIND, [s.designation for s in found], datetime.now(UTC))
    conn.executemany(_UPSERT, [asdict(s) for s in found])
    conn.execute(_DROP, (json.dumps([s.designation for s in found]),))
    conn.execute(_RENAME)


# What the routes and the hourly round use.
LIST = lists.Listed(
    "supernovae", KIND, CREDIT, EVERY_DAYS, _read, write, "SELECT COUNT(*) FROM supernovae"
)
