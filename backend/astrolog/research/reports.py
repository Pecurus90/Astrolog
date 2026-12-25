"""The files a user's measures are sent with, read back: the Minor Planet Center's 80 columns, ADES
as XML or with pipes, the AAVSO's extended format. A line that does not read is given back."""

import math
import re
import xml.etree.ElementTree as ET
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta
from enum import StrEnum

from ..clock import instant, parse_iso
from ..units import sexagesimal
from . import designations


class Format(StrEnum):
    """What a file is written in."""

    MPC80 = "mpc80"
    ADES_XML = "ades_xml"
    ADES_PSV = "ades_psv"
    AAVSO = "aavso"


@dataclass(frozen=True, slots=True, kw_only=True)
class Measure:
    """One measure as its file says it: where an object was, how bright, or both."""

    names: tuple[str, ...]  # "(3202)" and "1998 SQ108", "2P", "SS Cyg": the official ones
    own: str | None = None  # what the observer called it: another night it may be another object
    station: str  # the observatory's code; the observer's for the AAVSO
    at: datetime  # UTC
    heliocentric: bool = False  # `at` is seen from the Sun: minutes away from the Earth's
    ra_deg: float | None = None
    dec_deg: float | None = None
    mag: float | None = None
    mag_err: float | None = None
    fainter: bool = False  # not seen: fainter than `mag`
    band: str | None = None
    raw: str  # the line, or the ADES row with its heading


@dataclass(slots=True)
class Report:
    """What a file holds: its measures, and the lines nobody could read."""

    format: Format
    measures: list[Measure] = field(default_factory=list)
    unread: list[str] = field(default_factory=list)


# The lines before the measures of an MPC report. [C MPC, Observational Details: header keywords]
_HEADER80 = re.compile(r"(?:COD|CON|OBS|MEA|TEL|ACK|AC2|COM|NET|BND|NUM)\b|-{3,}")
_DAY80 = re.compile(r"((?:1[89]|20)\d\d) (\d\d) (\d\d)(\.\d+)")  # "2024 09 08.123456"
# The years of a measure: no plate is older, no computer's clock is further.
_YEARS = range(1800, 2100)  # [C MPC PackedDes: the centuries packed]
# A piece of a numbered comet that split: columns 11 and 12.
_FRAGMENT = re.compile(r"[a-z]{1,2}")  # [C MPC PackedDes: a lower-case letter]
# An observatory's code.
_STATION = re.compile(r"[0-9A-Za-z]\d\d")  # [C MPC: observatory codes]
# How long a record is: the code is last.
_WIDE80 = 80  # [C MPC OpticalObs: columns 78-80]
# The type of a comet's orbit.
_ORBITS = "PCDXAI"  # [C MPC OpticalObs: column 5]
# Radar, replaced discoveries, and the second lines of satellites and travellers: no measure.
_NOT_OPTICAL = "RrXxsv"  # [C MPC OpticalObs: note 2]
# How the AAVSO writes a value nobody gave. [C AAVSO Extended File Format]
_NONE = "NA"
# A magnitude counted from the comparison star.
_DIFFERENCE = "DIF"  # [C the same: MTYPE]
# Its delimiters that have a name. [C the same: DELIM]
_DELIMITERS = {"comma": ",", "tab": "\t", "semicolon": ";"}
# The cells of its line.
_COLUMNS = 15  # [C the same: STARID to NOTES]
# The longest heading: each measure is kept with it.
_HEADING_MOST = 1000  # [C ADES: all its columns together are under it]
# A Julian day the app takes for a date: 1858 to 2132.
_JD = (2_400_000.5, 2_500_000.0)  # [C MJD 0 and MJD 99 999.5]


def _number(written: str | None) -> float | None:
    """A finite number; None: empty, or not one."""
    try:
        value = float(written or "")
    except ValueError:
        return None
    return value if math.isfinite(value) else None


def _place(ra_deg: float | None, dec_deg: float | None) -> tuple[float, float]:
    """A place on the sky. ValueError: not one."""
    if ra_deg is None or dec_deg is None or not 0 <= ra_deg < 360 or abs(dec_deg) > 90:
        raise ValueError
    return ra_deg, dec_deg


def _line80(line: str) -> Measure | None:
    """One record of 80 columns; None: no measure in it. ValueError: it does not read."""
    if len(line) < _WIDE80:
        raise ValueError
    if line[14] in _NOT_OPTICAL:
        return None
    day = _DAY80.match(line[15:32])
    ra = sexagesimal(line[32:44].strip())
    station = line[77:80]
    if day is None or ra is None or not _STATION.fullmatch(station):
        raise ValueError
    at = datetime(int(day[1]), int(day[2]), int(day[3]), tzinfo=UTC) + timedelta(float(day[4]))
    ra_deg, dec_deg = _place(ra * 15, sexagesimal(line[44:56].strip()))
    names, own = _names_of(line[:5].strip(), line[5:12].strip())
    return Measure(
        names=names, own=own, station=station.upper(), at=at, ra_deg=ra_deg, dec_deg=dec_deg,
        mag=_number(line[65:70]), band=line[70].strip() or None, raw=line,
    )  # fmt: skip


def _names_of(number: str, packed: str) -> tuple[tuple[str, ...], str | None]:
    """The official names in columns 1 to 12, then the observer's own. ValueError: neither, or a
    natural satellite, that the register does not hold."""
    if number.endswith("S"):  # [C MPC OpticalObs: column 5 of a satellite]
        raise ValueError
    orbit = number if number and number in _ORBITS else ""
    official = designations.permanent(number)
    if official and _FRAGMENT.fullmatch(packed):
        return (f"{official}-{packed.upper()}",), None
    given = designations.provisional(packed, orbit)
    names = tuple(n for n in (official, given) if n)
    own = packed if packed and given is None else None
    if not names and not own:
        raise ValueError
    return names, own


def _ades(row: Mapping[str, str], raw: str) -> Measure:
    """One ADES row. ValueError: without what a measure needs."""
    written = row.get("obsTime", "")
    # [C ADES: obsTime is UTC, with the Z] without it the computer's own zone would be read
    at, station = parse_iso(written if written.endswith("Z") else f"{written}Z"), row.get("stn")
    number, given, own = row.get("permID"), row.get("provID"), row.get("trkSub")
    if at is None or at.year not in _YEARS or not station or not (number or given or own):
        raise ValueError
    ra_deg, dec_deg = _place(_number(row.get("ra")), _number(row.get("dec")))
    # [C ADES: permID, the number alone for an asteroid, '2P' for a comet]
    official = f"({number})" if number and number.isdigit() else number
    return Measure(
        names=tuple(n for n in (official, given) if n), own=own, station=station.upper(), at=at,
        ra_deg=ra_deg, dec_deg=dec_deg, mag=_number(row.get("mag")),
        mag_err=_number(row.get("rmsMag")), band=row.get("band"), raw=raw,
    )  # fmt: skip


def _piped(keys: Iterable[str], values: Iterable[str]) -> str:
    """An ADES row as it is kept: its heading, then its values."""
    return f"{'|'.join(keys)}\n{'|'.join(values)}"


def _from_xml(text: str) -> Report:
    """Every optical observation of an ADES document. ValueError: not XML, or with entities."""
    out = Report(Format.ADES_XML)
    if re.search(r"<!(?:DOCTYPE|ENTITY)", text):  # ADES has none: bombs do
        raise ValueError
    try:
        root = ET.fromstring(text)  # noqa: S314 - no entity gets here
    except ET.ParseError as e:
        raise ValueError from e
    for seen in (e for e in root.iter() if _bare(e.tag) == "optical"):
        row = {_bare(c.tag): c.text.strip() for c in seen if c.text and c.text.strip()}
        raw = _piped(row, row.values())
        try:
            out.measures.append(_ades(row, raw))
        except ValueError:
            out.unread.append(raw)
    return out


def _bare(tag: str) -> str:
    """An element's name without the namespace a document may put on all of them."""
    return tag.rpartition("}")[2]


def _from_psv(lines: Iterable[str]) -> Report:
    """The rows of an ADES file with pipes: a heading names the columns of those under it."""
    out, keys = Report(Format.ADES_PSV), []
    for line in lines:
        if line.startswith(("#", "!")):  # [C ADES: PSV headers]
            continue
        cells = [c.strip() for c in line.split("|")]
        if "obsTime" in cells:
            keys = cells if len(line) <= _HEADING_MOST else []  # every row keeps it
            continue
        row = {k: v for k, v in zip(keys, cells, strict=False) if v}
        try:
            out.measures.append(_ades(row, _piped(keys, cells)))
        except ValueError:
            out.unread.append(line)
    return out


def _from_80(lines: Iterable[str]) -> Report:
    """The records of an MPC report, its header aside."""
    out = Report(Format.MPC80)
    for line in lines:
        if _HEADER80.match(line):
            continue
        try:
            found = _line80(line)
        except ValueError:
            out.unread.append(line)
        else:
            out.measures += [found] if found else []
    return out


def _given(cell: str) -> str | None:
    """A cell of the AAVSO's; None: nobody gave it."""
    cell = cell.strip()
    return None if cell.upper() in ("", _NONE) else cell


def _aavso(cells: list[str], station: str, kind: str, raw: str) -> Measure:
    """One observation. ValueError: without what a measure needs, or a date of a spreadsheet."""
    name, magnitude, jd = _given(cells[0]), cells[2].strip(), _number(cells[1])
    mag = _number(magnitude.lstrip("<"))
    if len(cells) < _COLUMNS or name is None or mag is None or jd is None or not station:
        raise ValueError
    if cells[6].strip().upper() == _DIFFERENCE:  # from another star: it says no brightness
        raise ValueError
    if kind not in ("JD", "HJD") or not _JD[0] <= jd < _JD[1]:
        raise ValueError
    return Measure(
        names=(name,), station=station, at=instant(jd),
        heliocentric=kind == "HJD", mag=mag, mag_err=_number(cells[3]),
        fainter=magnitude.startswith("<"), band=_given(cells[4]), raw=raw,
    )  # fmt: skip


def _from_aavso(lines: Iterable[str]) -> Report:
    """The observations of an AAVSO file; observer and date may change along the way."""
    out, said = Report(Format.AAVSO), {"DELIM": ",", "DATE": "JD", "OBSCODE": ""}
    for line in lines:
        if line.startswith("#"):
            key, equals, value = line[1:].partition("=")
            if equals:
                said[key.strip().upper()] = value.strip()
            continue
        delimiter = _DELIMITERS.get(said["DELIM"].lower(), said["DELIM"]) or ","
        cells = line.split(delimiter)  # the notes are last and may hold it too
        try:
            measure = _aavso(cells, said["OBSCODE"].upper(), said["DATE"].upper(), line)
        except (ValueError, IndexError):
            out.unread.append(line)
        else:
            out.measures.append(measure)
    return out


def format_of(text: str) -> Format:
    """What a file is written in, from what only that one has."""
    if re.search(r"<optical[\s>]", text):
        return Format.ADES_XML
    if re.search(r"^[ \t]*#[ \t]*TYPE[ \t]*=[ \t]*EXTENDED", text, re.IGNORECASE | re.MULTILINE):
        return Format.AAVSO
    if re.search(r"^[^#!\n]*\bstn[ \t]*\|", text, re.MULTILINE):
        return Format.ADES_PSV
    return Format.MPC80


def _lines(text: str) -> Iterator[str]:
    """The lines with something in them; a tab at the end is an empty cell."""
    return (line.rstrip(" ") for line in text.splitlines() if line.strip())


def read(text: str) -> Report:
    """A file's measures, to the millisecond, and the lines that did not read. ValueError: XML that
    is not."""
    text = text.removeprefix("\ufeff")
    kind = format_of(text)
    if kind == Format.ADES_XML:
        out = _from_xml(text)
    else:
        readers = {
            Format.ADES_PSV: _from_psv, Format.AAVSO: _from_aavso, Format.MPC80: _from_80,
        }  # fmt: skip
        out = readers[kind](_lines(text))
    out.measures = [replace(m, at=_to_the_ms(m.at)) for m in out.measures]
    return out


def _to_the_ms(at: datetime) -> datetime:
    """A day's fraction rounded: two files of one measure give the same instant."""
    return at.replace(microsecond=0) + timedelta(milliseconds=round(at.microsecond / 1000))
