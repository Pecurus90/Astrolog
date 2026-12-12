"""A night's hours, its window and the shape of its summary. The verdict comes from the hourly
Transparency (`score`, ADR 0034); the clouds keep their own okta word beside it (`judge`)."""

import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum
from typing import Any

from ..ephemeris.sun import Sky
from ..levels import Verdict
from .dew import OKTAS

# [C WMO/ICAO code D-8: FEW 1-2 oktas, SCT 3-4] go to FEW 2/8, marginal to SCT 4/8.
# https://codes.wmo.int/49-2/CloudAmountReportedAtAerodrome
CLOUD_GO_MAX_PCT = 25.0
# Cloud cover up to which the sky is marginal, percent: 4 oktas.
CLOUD_MARGINAL_MAX_PCT = 50.0  # [C WMO/ICAO code D-8: SCT up to 4 oktas]


class SkyWord(StrEnum):
    """The night's sky in words, from the mean cover in the dark in okta (WMO 2700, METAR classes;
    docs/domini/meteo.md): 0 clear, 1-4 scattered (FEW and SCT), 5-7 broken, 8 overcast."""

    CLEAR = "clear"
    SCATTERED = "scattered"
    BROKEN = "broken"
    OVERCAST = "overcast"


def sky_word(cloud_pct: float | None) -> SkyWord | None:
    """The nearest eighth of the sky, then its class; 0 and 8 only for a bare or full sky (WMO)."""
    if cloud_pct is None:
        return None
    if cloud_pct <= 0:
        return SkyWord.CLEAR
    if cloud_pct >= 100:
        return SkyWord.OVERCAST
    eighths = math.floor(cloud_pct / (100 / OKTAS) + 0.5)
    return SkyWord.SCATTERED if eighths <= 4 else SkyWord.BROKEN


def shown_cloud_pct(cloud_pct: float | None) -> int | None:
    """The whole percent beside the sky word, on its class's side: 0.3 is "1%", not a clear "0%"."""
    if cloud_pct is None:
        return None
    near = math.floor(cloud_pct + 0.5)
    if sky_word(near) == sky_word(cloud_pct):
        return near
    return next(s for s in (math.floor(cloud_pct), math.ceil(cloud_pct))
                if sky_word(s) == sky_word(cloud_pct))  # fmt: skip


class Window(StrEnum):
    """The part of the night the verdict judges: dark, past nautical twilight, or Sun down."""

    DARK = "dark"
    NAUTICAL = "nautical"
    SUN_DOWN = "sun_down"


@dataclass(frozen=True, slots=True)
class Hour:
    """An hour: local instant, sky band, quantities by our names. `dark`/`nautical`/`down`: share of
    the hour around `at` with the Sun below -18, -12 and the horizon; else the band stands in."""

    at: str
    sky: Sky | None
    values: dict[str, Any]
    dark: float | None = None
    down: float | None = None
    nautical: float | None = None

    @property
    def dark_share(self) -> float:
        """Share of the hour with the Sun below -18 degrees, else 1 or 0 from its sky band."""
        return self.dark if self.dark is not None else float(self.sky == Sky.DARK)

    @property
    def nautical_share(self) -> float:
        """Share of the hour with the Sun below -12 degrees, else 1 or 0 from its sky band."""
        if self.nautical is not None:
            return self.nautical
        return float(self.sky in (Sky.ASTRONOMICAL, Sky.DARK))

    @property
    def down_share(self) -> float:
        """Share of the hour with the Sun below the horizon, else 1 or 0 from its sky band."""
        return self.down if self.down is not None else float(self.sky not in (None, Sky.DAY))

    def row(self) -> dict[str, Any]:
        """As written in `hourly_json`: a source without sky bands has no `sky` key."""
        if self.sky is None:
            return {"at": self.at, **self.values}
        shares = {"dark": self.dark, "nautical": self.nautical, "down": self.down}
        return {"at": self.at, "sky": self.sky, **shares, **self.values}


type Bites = Callable[[Hour], bool]


@dataclass(frozen=True, slots=True)
class Summary:
    """`usable_*` is the clear hours as an interval and a count; `shown_*` runs from the last hour
    of day before twilight to the first after dawn, the stretch the page draws."""

    verdict: Verdict | None
    cloud_total_pct: float | None
    usable_hours: int | None
    usable_since: str | None
    usable_until: str | None
    window: Window | None
    window_hours: int
    shown_from: str | None
    shown_until: str | None
    wind_700hpa_kmh: float | None
    # score v4 (ADR 0034, `score.py`): None without every window hour's clouds
    transparency: float | None = None
    exposure_s: int | None = None
    broadband_exposure_s: int | None = None
    narrowband_exposure_s: int | None = None
    dark_s: int = 0
    without_aerosol: bool = False


# Each window with the bands it takes, darkest first: the first that has an hour is the night.
# An hour without a band is not day, as it always was here.
_STEPS: tuple[tuple[Window, set[Sky | None]], ...] = (
    (Window.DARK, {Sky.DARK}),
    (Window.NAUTICAL, {Sky.ASTRONOMICAL}),
    (Window.SUN_DOWN, {Sky.CIVIL, Sky.NAUTICAL, Sky.ASTRONOMICAL, None}),
)


def window(hours: Sequence[Hour]) -> tuple[list[Hour], Window | None]:
    """The dark, else the Sun below -12 (ADR 0035), else the hours with the Sun below the horizon,
    and which; none where the Sun never sets. Afternoon clouds never weigh on the night."""
    for span, floor in _STEPS:
        picked = [h for h in hours if h.sky in floor]
        if picked:
            return picked, span
    return [], None


def weighted(hours: Sequence[Hour]) -> tuple[list[tuple[Hour, float]], Window | None]:
    """Every hour holding some of `window`'s step, with its share: one step for both, so the
    weight never shrinks below the window. Only the score weighs edge hours."""
    _, span = window(hours)
    if span is None:
        return [], None
    return [(h, s) for h in hours if (s := _share(h, span)) > 0], span


def _share(hour: Hour, span: Window) -> float:
    """Share of the hour inside a window: dark, Sun below -12 or Sun down."""
    if span == Window.DARK:
        return hour.dark_share
    return hour.nautical_share if span == Window.NAUTICAL else hour.down_share


def _values(hours: Sequence[Hour], field: str) -> list[Any]:
    """A quantity's known values over the hours."""
    return [h.values[field] for h in hours if h.values.get(field) is not None]


def _mean(values: Sequence[float]) -> float | None:
    """Mean to a tenth; None when empty."""
    return round(sum(values) / len(values), 1) if values else None


def when(
    hours: Sequence[Hour], bites: Bites, after: Mapping[str, str]
) -> tuple[str | None, str | None, int]:
    """Start of the first hit hour, end of the last, and the count, so a patchy window does not
    look full. The end is the next hour of the night, not +60 min: clocks jump on change night."""
    hit = [h.at for h in hours if bites(h)]
    if not hit:
        return None, None, 0
    last = hit[-1]
    end = after.get(last) or (datetime.fromisoformat(last) + timedelta(hours=1)).isoformat()
    return hit[0], end, len(hit)


def cloud_word(clouds: float | None) -> Verdict | None:
    """The clouds' own word, on the okta classes: no longer the night's verdict (`score`)."""
    if clouds is None:
        return None
    if clouds <= CLOUD_GO_MAX_PCT:
        return Verdict.GO
    return Verdict.MARGINAL if clouds <= CLOUD_MARGINAL_MAX_PCT else Verdict.NOGO


def is_clear(h: Hour) -> bool:
    """An hour the clouds call clear: one rule for the clear hours and the clear stretch."""
    return (c := h.values.get("cloud_total_pct")) is not None and c <= CLOUD_GO_MAX_PCT


def shown(hours: Sequence[Hour]) -> tuple[str | None, str | None]:
    """First and last hour the chart shows: the night's, one daylight hour either side."""
    night = [i for i, h in enumerate(hours) if h.sky != Sky.DAY]
    if not night:
        return None, None
    first, last = night[0], night[-1]
    return hours[max(first - 1, 0)].at, hours[min(last + 1, len(hours) - 1)].at


def mean_of(hours: Sequence[Hour], field: str) -> float | None:
    """Mean of a quantity's known values over the hours, to a tenth; None if none known."""
    return _mean(_values(hours, field))
