"""How the user's report looks (ricerca-registro.md, "Il report"): its title, two colours, the
letters and a logo. A template may come from someone else's file: only these enter."""

import base64
import binascii
import io
import sqlite3
import struct
import warnings
from collections.abc import Mapping
from dataclasses import dataclass, fields, replace
from enum import StrEnum
from typing import Annotated, Any

from PIL import Image
from pydantic import Field, TypeAdapter, ValidationError


class Letters(StrEnum):
    """The letters a report is written in: those the app carries, and the reader's own serif."""

    OUTFIT = "outfit"
    JAKARTA = "jakarta"
    SERIF = "serif"


class Section(StrEnum):
    """The parts of a report that can be left out."""

    ACTIVITY = "activity"
    STARS = "stars"
    PRECISION = "precision"
    STANDING = "standing"
    STATIONS = "stations"
    OBJECTS = "objects"
    NOTES = "notes"


# Its colours until the user picks theirs.
HEADING, ACCENT = "#1e3a6e", "#f2a93b"  # [P the sheet's: night blue and Sun]
# How large a logo's file may be.
LOGO_BYTES = 5_000_000  # [T] a photo of a badge
# The same file written in base64: four letters every three bytes.
LOGO_MOST = LOGO_BYTES * 4 // 3 + 4  # [C RFC 4648, 4]
# How large it is kept: three centimetres on paper.
LOGO_SIDES = (900, 300)  # [C 300 dots an inch for print: 7.6 by 2.5 cm]
# How a colour is written.
COLOUR = r"^#[0-9a-f]{6}$"  # [C HTML: a colour field gives #rrggbb, small letters]
TITLE_MOST = 120  # [T] two lines at the head of a page
# What Pillow raises on a file that is not a picture, or is one too large.
_BROKEN = (
    OSError, ValueError, SyntaxError, struct.error, Warning,
    Image.DecompressionBombError,
)  # fmt: skip
# The one row there is.
_READ = "SELECT title, heading, accent, letters, logo, hidden FROM report_template"
# Writes it whole.
_WRITE = """
INSERT OR REPLACE INTO report_template (id, title, heading, accent, letters, logo, hidden)
VALUES (1, ?, ?, ?, ?, ?, ?)
"""


@dataclass(frozen=True, slots=True)
class ReportTemplate:
    """How a report looks."""

    title: Annotated[str, Field(max_length=TITLE_MOST)] = ""  # who it is of
    heading: Annotated[str, Field(pattern=COLOUR)] = HEADING
    accent: Annotated[str, Field(pattern=COLOUR)] = ACCENT
    letters: Letters = Letters.OUTFIT
    logo: Annotated[str | None, Field(max_length=LOGO_MOST)] = None  # base64; kept as a PNG
    hidden: tuple[Section, ...] = ()  # the parts left out


# Checks a template from outside against what each field may be.
_CHECKED = TypeAdapter(ReportTemplate)
# Its fields: a backup's row holds more.
_NAMES = {f.name for f in fields(ReportTemplate)}


def read(conn: sqlite3.Connection) -> ReportTemplate:
    """The user's, or the factory's."""
    row = conn.execute(_READ).fetchone()
    return ReportTemplate() if row is None else _CHECKED.validate_python(_unpacked(dict(row)))


def _unpacked(row: dict[str, Any]) -> dict[str, Any]:
    """A row as kept, the parts left out one by one: a word each in their column."""
    return row | {"hidden": str(row.get("hidden") or "").split()}


def write(conn: sqlite3.Connection, t: ReportTemplate) -> None:
    """The template in place of the one there was. ValueError: its logo is no picture. Caller's
    transaction."""
    conn.execute(
        _WRITE, (t.title, t.heading, t.accent, t.letters, _kept(t.logo), " ".join(t.hidden))
    )


def _kept(logo: str | None) -> str | None:
    """A logo as it is kept. ValueError: it is no picture."""
    return None if logo is None else base64.b64encode(small(_bytes(logo))).decode()


def _bytes(text: str) -> bytes:
    """What a base64 text holds. ValueError: it is not one."""
    try:
        return base64.b64decode(text)
    except binascii.Error as e:
        raise ValueError from e


def small(raw: bytes) -> bytes:
    """A picture made again as a PNG that fits `LOGO_SIDES`, see-through where it was. ValueError:
    not a PNG or a JPEG, or too large."""
    if len(raw) > LOGO_BYTES:
        raise ValueError
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            im = Image.open(io.BytesIO(raw), formats=("PNG", "JPEG")).convert("RGBA")
    except _BROKEN as e:
        raise ValueError from e
    im.thumbnail(LOGO_SIDES)
    out = io.BytesIO()
    im.save(out, "PNG")
    return out.getvalue()


def from_backup(row: Mapping[str, Any]) -> ReportTemplate | None:
    """The template of a backup, that may be someone else's: without its logo if that is no picture;
    None: it is no template."""
    if "heading" not in row:
        return None
    try:
        t = _CHECKED.validate_python(_unpacked({k: v for k, v in row.items() if k in _NAMES}))
    except ValidationError:
        return None
    try:
        return replace(t, logo=_kept(t.logo))
    except ValueError:
        return replace(t, logo=None)
