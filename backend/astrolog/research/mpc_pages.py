"""The Minor Planet Center's answers for the Ricerca: the list of objects to confirm, and the
ephemerides of one or more objects. Pure: text in, numbers out."""

import datetime as dt
import html
import math
import re
from collections.abc import Iterator
from dataclasses import dataclass

from ..ephemeris import mpc
from ..ephemeris.mpc import Orbit
from ..units import ARCSEC_PER_DEG, SECONDS_PER_HOUR

# What every row of the list must carry, as the MPC names it.
_LISTED = ("Temp_Desig", "R.A.", "Decl.", "V", "Not_Seen_dys")
_TAG = re.compile(r"<[^>]*>")  # HTML left inside a line
# An object's part of a page: its name in bold, then its table.
_OBJECT = re.compile(r"<b>([^<]+)</b>(.*?)<pre>(.*?)</pre>", re.DOTALL)
# What the confirmation page says of a name it no longer has.
_GONE = "no record of an object designated"
# How the paths' page refuses a whole list for one name.
_UNKNOWN = re.compile(r"No object found with the name(?:</a>)? (.+?), please reenter")
# What a table says when it leaves out hours, or all of them, with the object down or by day.
_NOT_UP = re.compile(r"suppressed|below your horizon", re.IGNORECASE)
_DATED = re.compile(r"^\d{4} \d\d \d\d ", re.MULTILINE)  # how every row begins
# Whether the MPC asks for more observations; it says so of asteroids alone.
_FURTHER = re.compile(r"Further observations\?\s*(.+)")
_UNNEEDED = "not necessary"  # how its answer begins when the orbit is good enough
# One row to confirm: date, UT, RA in h m, Dec in deg min, elongation, V if any, the two motions.
_TO_CONFIRM = re.compile(
    r"(\d{4}) (\d\d) (\d\d) (\d\d)(\d\d)\s+(\d\d) (\d\d\.\d+)\s+([+-])(\d\d) (\d\d\.\d+)"
    r"\s+[\d.]+\s{1,2}([\d.]+)?\s+([+-]?[\d.]+)\s+([+-]?[\d.]+)"
)
# One row of a designated object: date, UT, RA, Dec, four numbers, magnitude, the two motions.
_DESIGNATED = re.compile(
    r"(\d{4}) (\d\d) (\d\d) (\d\d)(\d\d)\d\d (\d\d) (\d\d) (\d\d\.\d+) ([+-])(\d\d) (\d\d) (\d\d)"
    r"(?:\s+[\d.]+){4}\s{1,3}([\d.]+)?\s+([+-][\d.]+)\s+([+-][\d.]+)"
)
# Its uncertainty at the end of the row, three standard deviations and an angle.
_THREE_SIGMA = re.compile(r"\s([\d.]+)\s+[\d.]+ / Map")
# The planning aid: how many it chose, then a row each with number or name, Dec, one sigma.
_HOW_MANY = re.compile(r"\(count\s*=\s*(\d+)\)")
# One of its rows.
_WANTED = re.compile(
    r"^\s*(?:\((\d+)\)|(\S+ \S+))\s+Pos = \(\d\d \d\d, ([+-][\d.]+)\).*?1-sig unc\. =\s*([\d.]+)\"",
    re.MULTILINE,
)
_NUMBERED = re.compile(r"\((\d+)\)\s*(.*)")  # "(433) Eros"
_PERIODIC = re.compile(r"(\d+[PDI](?:-[A-Z]+)?)/")  # "29P/Schwassmann-Wachmann"
# "C/2026 X2 (Liao-Gao) B": a comet by its designation, and the piece that broke off it.
_COMET = re.compile(r"(\S+ \S+) \([^)]*\)(?: ([A-Z]+))?$")
# Characters of the shortest name NEOCP Helper takes.
_SHORTEST = 3  # [D notte-col-plugin.md: the block's name has at least three characters]


@dataclass(frozen=True, slots=True)
class ToConfirm:
    """An object of the confirmation page: where it is now, how bright, days since last seen."""

    name: str
    ra_deg: float
    dec_deg: float
    mag: float
    unseen_d: float


@dataclass(frozen=True, slots=True)
class Wanted:
    """A NEO of the observation planning aid, and how little its place is known."""

    name: str
    dec_deg: float
    sigma_arcsec: float  # one standard deviation


@dataclass(frozen=True, slots=True)
class Spot:
    """Where an object is at an instant, how fast it moves and how well that is known."""

    at: dt.datetime
    ra_deg: float
    dec_deg: float
    mag: float | None
    rate_arcsec_min: float
    sigma_arcsec: float | None  # one standard deviation; None: the MPC gives no number


@dataclass(frozen=True, slots=True)
class Path:
    """One object's ephemeris; `wanted`: the MPC asks for observations (None: it does not say)."""

    name: str  # as the MPC and N.I.N.A. find it: "433", "29P", "2P/Encke", "C/2023 A3"
    title: str  # as the MPC writes it: "(433) Eros"
    wanted: bool | None
    spots: tuple[Spot, ...]


def to_confirm(answer: object) -> list[ToConfirm]:
    """The NEO Confirmation Page's list. `ValueError` when its shape is not the known one: a
    changed service must not read as an empty page."""
    if not isinstance(answer, list):
        raise ValueError("NEOCP: the answer is not a list")
    try:
        rows = [[row[k] for k in _LISTED] for row in answer]
        return [
            ToConfirm(str(name), 15.0 * float(ra_h), float(dec), float(mag), float(unseen))
            for name, ra_h, dec, mag, unseen in rows
        ]
    except (KeyError, TypeError, ValueError) as e:
        raise ValueError("NEOCP: a row is not the known one") from e


def wanted(page: str) -> list[Wanted]:
    """The planning aid's objects in the page's order. `ValueError` when the page does not say how
    many: a script's error answers 200 too."""
    said = _HOW_MANY.search(page)
    if said is None:
        raise ValueError("NEA planning aid: no count")
    found = [
        Wanted((number or name).strip(), float(dec), float(sigma))
        for number, name, dec, sigma in _WANTED.findall(_TAG.sub("", page))
    ]
    if len(found) != int(said[1]):
        raise ValueError("NEA planning aid: rows not read")
    return found


def comets(text: object) -> list[Orbit]:
    """The orbits of the list of observable comets, its first line a heading. `ValueError` when
    none can be read."""
    lines = str(text).splitlines()[1:]
    found = [o for line in lines if (o := mpc.comet(line)) is not None]
    if not found:
        raise ValueError("MPC comets: no line read")
    return found


def short_name(title: str) -> str:
    """The name the MPC and NEOCP Helper find it by; under three characters the plugin breaks, so
    there the full name stays: '2P/Encke', '4 Vesta'."""
    if numbered := _NUMBERED.match(title):
        number, name = numbered.groups()
        return number if len(number) >= _SHORTEST else f"{number} {name}".strip()
    if periodic := _PERIODIC.match(title):
        return periodic[1] if len(periodic[1]) >= _SHORTEST else title
    if comet := _COMET.match(title):
        return comet[1] if comet[2] is None else f"{comet[1]}-{comet[2]}"
    return title


def unknown(page: str) -> str | None:
    """The name the MPC does not know, for which it refused the whole list; None: none."""
    m = _UNKNOWN.search(page)
    return m[1] if m else None


def ephemerides(page: str) -> list[Path]:
    """Every object of the page with its rows, none when it is never up; one gone from the
    confirmation page is not here. `ValueError` when the page is neither: an error answers 200."""
    found = _OBJECT.findall(page)
    if not found and _GONE not in page:
        raise ValueError("MPC ephemerides: no object read")
    out = []
    for name, between, table in found:
        said = _FURTHER.search(_TAG.sub("", between))
        wanted = None if said is None else not said[1].lower().startswith(_UNNEEDED)
        rows = html.unescape(_TAG.sub("", table))
        spots = tuple(_spots(rows))
        if not spots and (_DATED.search(rows) or not _NOT_UP.search(rows)):
            raise ValueError("MPC ephemerides: rows not read")
        title = html.unescape(name).strip()
        out.append(Path(short_name(title), title, wanted, spots))
    return out


def _spots(table: str) -> Iterator[Spot]:
    """The rows of a table, of either page; the others (headings, 'Suppressed') are passed over."""
    for line in table.splitlines():
        if m := _TO_CONFIRM.match(line):
            (
                year,
                month,
                day,
                hour,
                minute,
                ra_h,
                ra_m,
                sign,
                deg,
                arcmin,
                mag,
                ra_rate,
                dec_rate,
            ) = m.groups()
            ra_s = arcsec = "0"
        elif m := _DESIGNATED.match(line):
            (year, month, day, hour, minute, ra_h, ra_m, ra_s,
             sign, deg, arcmin, arcsec, mag, ra_rate, dec_rate) = m.groups()  # fmt: skip
        else:
            continue
        size = float(deg) + float(arcmin) / 60 + float(arcsec) / ARCSEC_PER_DEG
        dec = -size if sign == "-" else size
        three = _THREE_SIGMA.search(line)
        yield Spot(
            dt.datetime(int(year), int(month), int(day), int(hour), int(minute), tzinfo=dt.UTC),
            15 * (float(ra_h) + float(ra_m) / 60 + float(ra_s) / SECONDS_PER_HOUR),
            dec,
            None if mag is None else float(mag),
            # "Coord Motion": the RA's is not yet shrunk by the declination
            math.hypot(float(ra_rate) * math.cos(math.radians(dec)), float(dec_rate)),
            None if three is None else float(three[1]) / 3,
        )
