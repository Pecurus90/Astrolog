"""A night's measures, ready for the window of the night (`docs/domini/misure.md`): medians and
quartiles written by `night_measures.py`, the frames one by one as the pipeline wrote them."""

from typing import Literal

from pydantic import BaseModel, Field

from ..measure_list import Group, SkySide, Unit
from ..spine.night_criteria import NoFilter
from .models_nights import FilterFrames

FrameState = Literal["measured", "estimated", "too_few_stars", "pending"]
TiltLevel = Literal["go", "marginal", "nogo"]
Sampling = Literal["under", "ideal", "over"]
MedianVerdict = Literal[TiltLevel, Sampling]
SkyVerdict = Literal["as_site", "brighter"]


class MeasureStat(BaseModel):
    """One measure over a set of frames."""

    key: str = Field(description="The measure's name, as in a frame's measures.")
    unit: Unit
    group: Group
    measured: int = Field(description="Frames with a value: the median is over these.")
    median: float | None
    q1: float | None = Field(description="First quartile, type 7 (Hyndman & Fan 1996).")
    q3: float | None
    low: float | None = Field(description="The lowest value: one scale for every row.")
    high: float | None
    trend: list[float] | None = Field(
        description="24 medians along the night in shooting order, each over its stretch of "
        "frames; null under 4 values."
    )
    verdict: MedianVerdict | None = Field(
        description="The median judged by the frame's own rule: `hfd_tilt_pct` the tilt (ADR "
        "0044), `fwhm_px` the sampling (ADR 0022); null for the others."
    )
    silent: Literal["measuring", "no_value", "sqm_not_this_filter", "needs_camera_bias"] | None = (
        Field(
            description="Why `median` is null: frames still to be measured, or none of the "
            "measured has it. Sky brightness says why when its measured frames do: none is L or "
            "colour, or colour frames need the camera's bias (MisureFrame 236). Other reasons "
            "are in each frame's measures. Null with a median."
        )
    )
    per_filter: bool = Field(
        description="Background, noise or sky brightness from more than one filter: each filter "
        "has its own scale, so the set's median does not compare; show it per filter."
    )
    sky_verdict: SkyVerdict | None = Field(
        default=None,
        description="Sky brightness only: its median's Bortle class (ASTAP) against the night's "
        "site, `as_site` or `brighter` (MisureFrame 242); null for other measures, per filter, "
        "or without a site sky.",
    )


PierSide = Literal["east", "west"]


class PierCount(BaseModel):
    """The set's frames whose header writes the pier side (PIERSIDE, ASCOM), per side."""

    east: int = Field(default=0, description="Frames on the east side of the pier.")
    west: int = Field(default=0, description="Frames on the west side of the pier.")


class MeasureSet(BaseModel):
    """All the frames, a group, a filter, or a group in a filter: null is all of them."""

    group: str | None = Field(description="The group's key (`groups`); null: all of them.")
    filter: str | None = Field(
        description="The filter's name, `__no_filter__` for the frames naming none (the Nights' "
        "key), null: all of them."
    )
    frames: int = Field(description="The set's frames, counted as the Nights page counts them.")
    pending: int = Field(description="Of those, still without measures.")
    differs: list[Literal["camera", "gain", "exposure"]] = Field(
        description="What changes among the measured frames: background and noise compare only "
        "when it is empty; the background per second also across exposures."
    )
    differs_values: dict[str, list[str | float]] = Field(
        default_factory=dict,
        description="For each of `differs` its values: the cameras' names, the gains and the "
        "exposures in seconds from the largest.",
    )
    pier_side: PierCount = Field(
        default_factory=PierCount,
        description="Frames per pier side; both zero: no frame writes it (ASIAIR never does).",
    )
    measures: list[MeasureStat] = Field(description="Every measure, in the catalogue's order.")


class MeasuredGroup(BaseModel):
    """What the measures are compared by: a night's objects, an object's nights."""

    key: str = Field(description="An object's stable key, the same as the Nights'; a night's id.")
    name: str | None = Field(description="The object's name; null for a night.")
    night_date: str | None = Field(
        description="The night's date, YYYY-MM-DD in the site's zone; null for an object."
    )
    frames: int
    pending: int


class MeasuredFrame(BaseModel):
    """One frame, in shooting order."""

    frame_id: int
    start: str | None = Field(description="Start of the exposure in the site's zone, with its "
                              "offset; null: not read yet or not written by the file.")  # fmt: skip
    group: str | None = Field(description="Its group's key; null: a night's frame of no object.")
    filter: str | NoFilter = Field(
        description="The filter's name, `__no_filter__`: the header names none."
    )
    state: FrameState = Field(
        description="`measured`, `estimated` (shape from the moments: the fit failed), "
        "`too_few_stars`, or `pending`: not measured yet, or unreadable now and tried again. "
        "A frame never to be measured (a program not read, a rewritten, broken or compressed "
        "file) is not here: it counts only in `frames` (Marco, 8/11)."
    )
    tilt_level: TiltLevel | None = Field(
        description="The tilt's verdict, from `hfd_tilt_pct` (ADR 0044); null without it."
    )
    sampling: Sampling | None = Field(
        description="The sampling from the FWHM in px; null without it."
    )
    angle_axis: Literal["ra", "dec"] | None = Field(
        description="The stars' long axis on the sky; null: round stars or not solved."
    )
    gradient_side: SkySide | None = Field(
        default=None,
        description="Where the background is brighter on the sky, of eight points from "
        "`gradient_pa_deg`; null: not solved or a flat sky.",
    )
    pier_side: PierSide | None = Field(
        default=None, description="The pier side as the header writes it; null: not written."
    )
    sky_verdict: SkyVerdict | None = Field(
        default=None,
        description="Its sky brightness against the night's site class (MisureFrame 358); null "
        "without either, and always in an object's window (its nights' sites may differ).",
    )
    values: dict[str, float] = Field(
        description="Measure -> value, only those it has; why one is missing: the frame's measures."
    )


class Measures(BaseModel):
    """The measures of a set of frames, in groups: what the window of a night and of an object
    share (MisureFrame, `tipo`)."""

    frames: int
    pending: int
    groups: list[MeasuredGroup]
    filters: list[FilterFrames] = Field(
        description="In the app's one filter order; `__no_filter__` last, band `UNKNOWN`."
    )
    sets: list[MeasureSet] = Field(description="Empty until the measures are written after a scan.")
    series: list[MeasuredFrame]


class NightMeasures(Measures):
    """The groups are the night's objects, most frames first."""

    night_id: int
    timezone: str | None = Field(description="The site's zone: the times read in it.")
    site_bortle: int | None = Field(
        default=None,
        ge=1,
        le=9,  # [C Bortle 2001: nine classes]
        description="The site's Bortle class from its sky (ASTAP); null: the site has no sky, "
        "the window says 'senza Bortle del sito' (MisureFrame 358).",
    )


class ObjectMeasures(Measures):
    """The groups are the row's nights, in shooting order; each frame's start in its own site's
    zone."""

    key: str
    one_production: bool = Field(
        description="The frames are of one production (optics and camera): the SNR and the FWHM "
        "in pixels compare across them (ADR 0022: never across setups and cameras)."
    )
