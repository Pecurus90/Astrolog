"""Site and first-launch shapes. `bortle` goes out but never into the database: it derives from the
brightness, and on creation it is only an input shortcut converted at once into a brightness."""

from typing import Any, Literal

from pydantic import BaseModel, Field

from ..clock import RelativeDay
from ..ephemeris.edges import Edge
from ..spine.site_horizon import MARGIN_MAX_DEG
from ..units import SQM_MAX, SQM_MIN
from .models_page import Page

# Closed sets of codes, not sentences: they reach the screen, and a new word would arrive
# untranslated.
Missing = Literal["no_active_site", "no_solver", "no_star_database"]
SolverSource = Literal["declared", "env", "path", "known_place"]
SkySource = Literal["measured", "service", "scale", "frames"]
SkyMeasuredStatus = Literal["enough", "too_few", "no_camera_bias"]
ElevationSource = Literal["declared", "service"]
CoordsSource = Literal["place", "declared"]  # found by name, written by hand

# A null alone does not tell "I don't know" from "I didn't ask": each empty field carries its code.
Unknown = Literal["site_no_timezone", "site_no_elevation", "site_no_sky"]


class SiteSkyMeasured(BaseModel):
    """The site's sky from its frames (docs/domini/sito.md): the app proposes, the user chooses."""

    status: SkyMeasuredStatus = Field(
        description="too_few: nights in under 4 of the 12 months up to the last, or a hole over 3."
        " no_camera_bias: no night, and frames at the site would count with the camera bias."
    )
    nights: int = Field(description="Nights in those 12 months; 0 when no frame counts yet.")
    months: int
    sqm: float | None = Field(description="Annual level; None while too few.")
    bortle: int | None = Field(description="DERIVED from `sqm`, as the site's.")
    first_night: str | None
    last_night: str | None
    propose: bool = Field(
        description="Enough, a class other than the site's, and not the one dismissed."
    )
    month_marks: list["SkyMonthMark"] = Field(
        description="The 12 months up to the last night, oldest first: which have measures. "
        "Empty while no frame counts."
    )


class SkyMonthMark(BaseModel):
    """One month of the site's measured sky: whether its frames measured the sky in it."""

    year: int
    month: int = Field(ge=1, le=12)  # [C Gregorian calendar]
    measured: bool


class SiteOut(BaseModel):
    """An observing site: coordinates, elevation, time zone, sky, nights, horizon, empty fields."""

    id: int
    name: str
    latitude: float
    longitude: float
    coords_source: CoordsSource
    elevation_m: float | None = Field(
        description="None = not provided: zero is sea level, and it is a true value."
    )
    elevation_source: ElevationSource | None
    timezone: str | None = Field(
        description="None where no time zone is recognised for the coordinates; in open sea it is"
        " the nautical zone (Etc/GMT...)."
    )
    utc_offset_minutes: int | None = Field(
        description="The zone's offset from UTC today, summer time included; None without a zone."
    )
    sky_sqm: float | None
    sky_source: SkySource | None
    sky_nights: int | None = Field(
        description="With `frames`: the nights of the measure adopted, for 'measured on n nights'."
    )
    measured: SiteSkyMeasured
    bortle: int | None = Field(
        description="DERIVED: not a column, and it never appears without the measurement."
    )
    is_default: bool
    mpc_code: str | None = Field(
        description="The observatory code of the Minor Planet Center; null: it sends no measures."
    )
    nights: int = Field(
        description="How many nights hold it: whoever deletes it knows before trying."
    )
    unknown: list[Unknown] = Field(description="The empty fields, with their reason.")
    horizon: "SiteHorizon | None" = Field(
        description="The site's edges from the N.I.N.A. file and the table of points; None: only"
        " the minimum altitude counts."
    )
    horizon_margin_deg: float = Field(
        description="Degrees kept above the low edge and under the high one, in every count."
    )


class HorizonFile(BaseModel):
    """The N.I.N.A. horizon file, read once at import as N.I.N.A. reads it: low edge only."""

    name: str = Field(description="The file's name as imported.")
    points: int = Field(description="Azimuth-altitude pairs read from the file, at least 2.")
    imported_at: str = Field(description="ISO with the zone.")
    imported_day: RelativeDay | None = Field(
        description="Today or yesterday by the site's clock; None for older days or no zone."
    )


class HorizonPoint(BaseModel):
    """A measured point of the site's low or high edge."""

    azimuth_deg: float = Field(description="From north (0) through east (90), under 360.")
    altitude_deg: float
    edge: Edge
    removable: bool = Field(description="False for the last two of an edge: a line needs them.")


class HorizonTable(BaseModel):
    """The imported table of points: low edge, high edge or both."""

    name: str = Field(description="The file's name as imported.")
    points: list[HorizonPoint] = Field(description="By azimuth; at least 2 per edge present.")
    imported_at: str = Field(description="ISO with the zone.")
    imported_day: RelativeDay | None


class SiteHorizon(BaseModel):
    """The open sky by direction (planner.md, "L'orizzonte del sito"): low edge the higher of the
    two sources, high edge from the points. Each list has one value per whole degree of azimuth,
    from north (0) through east (90)."""

    file: HorizonFile | None
    table: HorizonTable | None
    low_deg: list[float] | None = Field(description="The low edge as measured; None without one.")
    high_deg: list[float | None] | None = Field(
        description="The high edge as measured, None where free to the zenith; None without one."
    )
    from_deg: list[float] | None = Field(description="`low_deg` with the margin: what counts.")
    to_deg: list[float | None] | None = Field(description="`high_deg` with the margin.")


class PointPut(BaseModel):
    """A point back in the table: the undo of a removal."""

    azimuth_deg: float = Field(ge=0, lt=360)  # [C azimuth, a full turn]
    altitude_deg: float = Field(ge=-90, le=90)  # [C altitude]
    edge: Edge


class MarginPut(BaseModel):
    """The site's margin from its edges."""

    margin_deg: float = Field(ge=0, le=MARGIN_MAX_DEG)


class SiteList(Page[SiteOut]):
    """The observing sites, paged, with the sky brightness range a site may be given."""

    sqm_range: "Range" = Field(
        description="The believable sky brightness, both ends included: outside is a 422."
    )
    margin_range: "Range" = Field(
        description="The margin from the horizon's edges a site may ask, both ends included."
    )


class SiteCreate(BaseModel):
    """Request to add a site: name, coordinates, optional elevation and sky, whether it is home."""

    name: str = Field(min_length=1)
    latitude: float = Field(ge=-90, le=90)  # [C geographic latitude]
    longitude: float = Field(ge=-180, le=180)  # [C geographic longitude]
    coords_source: CoordsSource = Field(
        default="declared", description="`place` when they come from a place found by name."
    )
    elevation_m: float | None = Field(
        default=None,
        description="If you don't give it, the app asks the service; if you do, yours wins.",
    )
    sky_sqm: float | None = Field(None, ge=SQM_MIN, le=SQM_MAX)
    bortle: int | None = Field(None, ge=1, le=9)  # [C Bortle 2001: nine classes]
    is_default: bool = False


class SiteEdit(BaseModel):
    """What changes in a site. An absent field stays as it is; changed coordinates redo the time
    zone, because an old time zone on new coordinates is a silent error."""

    name: str | None = Field(None, min_length=1)
    latitude: float | None = Field(None, ge=-90, le=90)  # [C geographic latitude]
    longitude: float | None = Field(None, ge=-180, le=180)  # [C geographic longitude]
    coords_source: CoordsSource | None = Field(
        None, description="With moved coordinates; not sent means written by hand."
    )
    elevation_m: float | None = None
    sky_sqm: float | None = Field(None, ge=SQM_MIN, le=SQM_MAX)
    bortle: int | None = Field(None, ge=1, le=9)  # [C Bortle 2001: nine classes]


class MpcCodeIn(BaseModel):
    """A site's observatory code; null takes it away."""

    code: str | None = Field(pattern=r"^[0-9A-Z]\d\d$")  # [C MPC: observatory codes]


class SiteDeleted(BaseModel):
    """Answer of deleting a site with no nights: its id."""

    site_id: int
    deleted: bool


class PlaceOut(BaseModel):
    """A place found by name. It is not a site of the archive: it is a candidate, and becomes a
    site only when the user creates it."""

    name: str
    latitude: float
    longitude: float


class PointOut(BaseModel):
    """What a point would be as a site, before it is saved: nothing is written."""

    timezone: str | None
    utc_offset_minutes: int | None
    elevation_m: float | None = Field(
        description="From the terrain model; None when the service is silent."
    )


class PlaceList(BaseModel):
    """The search is an ACTION, not a list from the archive: no pages, at most a handful of
    candidates the service proposed."""

    items: list[PlaceOut]


class Range(BaseModel):
    """A numeric setting's allowed bounds, both ends included: a write outside is `out_of_range`."""

    min: int
    max: int


class SettingsOut(BaseModel):
    """Answer of the settings routes: saved values, what is missing, defaults, ranges, theme now."""

    values: dict[str, str | int | None]
    wizard_done: bool = Field(
        description='The stamp is there: a written fact, not "it looks empty".'
    )
    missing: list[Missing]
    factory: dict[str, str | int] = Field(
        description="The keys with a factory value, and that value: the page writes it beside "
        "the field and puts it back (board v82, Planner). The keys without one are not here."
    )
    ranges: dict[str, Range] = Field(
        description="The numeric keys' allowed range, both ends included: a write outside is "
        "`out_of_range`."
    )
    choices: dict[str, list[str | int]] = Field(
        description="The closed keys' allowed values, in order: anything else is `wrong_type`."
    )
    theme_now: "ThemeNowOut | None" = Field(
        description="With `theme_mode` automatico: the mode in force at the home site now, dark "
        "from sunset to sunrise. None with a fixed mode, or when the night is not written yet "
        "(no home site, the round still to come): the page keeps scuro, the board's fallback."
    )
    theme_site: str | None = Field(
        description="The home site whose sunset and sunrise Automatico follows, by name. None "
        "without a home site: Automatico cannot be chosen (board v82, SceltaTema)."
    )


class ThemeNowOut(BaseModel):
    """The theme the automatic mode shows now at the home site, and when it next changes."""

    mode: Literal["scuro", "chiaro"]
    until: str | None = Field(
        description="The next change, ISO in the site's zone: read again then. None in a polar "
        "day or night, when no change comes."
    )


class SolverOut(BaseModel):
    """Where the app takes the solver from, and **what** it deduced that from.

    The channel always comes with the path because "found" alone cannot be disproved: automatic
    search goes wrong exactly when it finds something -- an old ASTAP left in the PATH, or another
    user's in a known place -- and whoever looks must be able to say "no, not that one" without
    guessing which of the four channels answered."""

    path: str | None = Field(
        description="None = not found: the channel is None together with it, never alone."
    )
    source: SolverSource | None
    declared: str | None = Field(
        description="What the user wrote, **even when it leads nowhere**: without it, a wrong "
        "path would vanish from the screen and there would be nothing to correct."
    )
    wrong_env: str | None = Field(
        default=None,
        description="ASTROLOG_ASTAP when, with no path declared, it leads to no file: the run "
        "stops on it and *Cercalo tu* goes past it. None otherwise.",
    )
    databases: list[str] = Field(
        description="The star databases found next to the program, by name (`d80`, `v50`). "
        "Empty **with** a path means ASTAP starts and recognises nothing; empty **without** a "
        "path only means ASTAP is not there."
    )
    set_by_admin: bool = Field(
        default=False,
        description="True on a NAS (a data root): only `ASTROLOG_ASTAP`, set by whoever runs the "
        "container, picks the solver; the screen shows the path and offers no field (#95).",
    )


class SettingsPatch(BaseModel):
    """A write either passes whole or does not pass: half the preferences written would be worse.

    The values go in as they are: the type of each key is judged where the closed list of keys
    lives, and declaring it here as well would mean writing it twice."""

    values: dict[str, Any]


class BackupCounts(BaseModel):
    """How many of each thing the file carries, as the offer says them."""

    written_at: str | None
    sites: int
    folders: int
    instruments: int
    filters: int
    answers: int


class SkyKeyIn(BaseModel):
    """Request with the light-pollution map service key to try and save; empty removes it."""

    key: str | None


class SkyKeyOut(BaseModel):
    """How it went: saved (`ok`), removed (`removed`), or why not; and the hint of the key that is
    there now. `spent_today` (429): the day's requests are used up, the key is neither known good
    nor bad, and is not saved."""

    status: Literal["ok", "removed", "refused", "unreachable", "bad_answer", "spent_today"]
    hint: str | None


class BackupStatus(BaseModel):
    """The backup next to the database (ADR 0017) and whether to offer it.

    `offer` is `found` only on a database just created with a file beside it, until it is
    restored or declined; `none` otherwise. `last` is the file as it is now, `null` without one;
    `unreadable` is true when a file is there but is not a backup this app reads."""

    offer: Literal["found", "none"]
    last: BackupCounts | None
    unreadable: bool
    path: str
    size_bytes: int | None = Field(description="The file's size; None without a readable file.")
    written_day: RelativeDay | None = Field(
        description="`last.written_at`'s day by the home site's clock, as in `LastScanOut`."
    )
