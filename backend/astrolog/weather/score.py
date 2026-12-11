"""Score v4 (ADR 0034): hourly Transparency, mean weighted by minutes of dark, verdict, exposure
hours. Lost light multiplies, as DES effective time (Neilsen et al. 2019, arXiv 1912.06254)."""

import math
from collections.abc import Sequence

from ..levels import MoonRule, Verdict, moon_level
from ..units import SECONDS_PER_HOUR
from . import judge
from .judge import Measure
from .verdict import Hour, Summary, is_clear, mean_of, shown, weighted, when, window

# The rules that zero an hour: their "no" is the judge's, one home for the thresholds.
_BLOCKING = (Measure.RAIN, Measure.VISIBILITY, Measure.CLOUD, Measure.WIND, Measure.GUST)

GOOD_FROM = 70.0  # Transparency from which the night is good. [P ADR 0034]
UNCERTAIN_FROM = 40.0  # Transparency from which the night is uncertain, not bad. [P ADR 0034]
# The aerosol scale's "clear" step: the haze starts where its word stops.
CLEAR_AOD = judge.SCALES[Measure.AEROSOL].steps[-1].bound
AOD_FACTOR = 2.0  # [P ADR 0034] e^(-2 (AOD - 0.1)), 550 nm at the zenith
_FACTORY = MoonRule()  # the factory Moon rule, for nights without the user's


def transparency(h: Hour) -> float | None:
    """0-100: zero when a rule blocks the hour, else the light the clouds and the aerosol leave."""
    clouds = h.values.get("cloud_total_pct")
    if clouds is None:
        return None
    scales = [judge.SCALES[m] for m in _BLOCKING]
    if any(judge.level(s, s.read(h)) == Verdict.NOGO for s in scales):
        return 0.0
    aod = h.values.get("aerosol_optical_depth")
    haze = 1.0 if aod is None else min(1.0, math.exp(-AOD_FACTOR * (aod - CLEAR_AOD)))
    return 100.0 * (1 - clouds / 100) * haze


def narrowband_only(h: Hour, rule: MoonRule) -> bool:
    """The Moon up and past the rule's limit (ING 65% of factory): the hour is narrowband only."""
    moon_illumination_pct = h.values.get("moon_illumination_pct")
    return (
        moon_illumination_pct is not None
        and moon_level(moon_illumination_pct, rule) == Verdict.NOGO
    )


def _seconds(weighted_light: float) -> int:
    """Transparency 0-100 times hours of window, as whole seconds of Ore di posa."""
    return round(weighted_light / 100 * SECONDS_PER_HOUR)


def _split(kept: float, narrow: float, known: bool) -> dict[str, int | None]:
    """The exposure by the Moon's band, only where the hours know the Moon (the forecast does,
    the history does not). The broadband part is the rest: the two add up, second for second."""
    if not known:
        return {"broadband_exposure_s": None, "narrowband_exposure_s": None}
    narrow_s = _seconds(narrow)
    return {
        "broadband_exposure_s": _seconds(kept) - narrow_s,
        "narrowband_exposure_s": narrow_s,
    }


def verdict_of(value: float | None) -> Verdict | None:
    """Verdict of a Transparency 0-100: good, uncertain or bad; None without one."""
    if value is None:
        return None
    if value >= GOOD_FROM:
        return Verdict.GO
    return Verdict.MARGINAL if value >= UNCERTAIN_FROM else Verdict.NOGO


def shown_clarity(value: float) -> int:
    """Whole, as pages show it, on its verdict's side: 69.97 is "69", not a "70" saying good."""
    near = math.floor(value + 0.5)
    return near if verdict_of(near) == verdict_of(value) else math.floor(value)


def hourly_exposure(hours: Sequence[Hour]) -> dict[str, int]:
    """Each window hour's Ore di posa in whole seconds, weighed as `assess` weighs it: the sum may
    miss the night's by a few seconds. Hours outside the window, or without clouds, are absent."""
    shares, _ = weighted(hours)
    return {h.at: _seconds(t * w) for h, w in shares if (t := transparency(h)) is not None}


def assess(hours: Sequence[Hour], rule: MoonRule = _FACTORY) -> Summary:
    """Verdict, Transparency, exposure `None` unless every window hour has clouds. Without the
    Moon (the history) any rule says the same: the factory one by default."""
    night, span = window(hours)
    after = {h.at: n.at for h, n in zip(hours, hours[1:], strict=False)}
    shares, _ = weighted(hours)
    lights = [transparency(h) for h, _ in shares]
    complete = bool(shares) and None not in lights
    dark = sum(w for _, w in shares)
    kept = sum(t * w for t, (_, w) in zip(lights, shares, strict=True) if t is not None)
    narrow = sum(
        t * w for t, (h, w) in zip(lights, shares, strict=True) if t and narrowband_only(h, rule)
    )
    true_clarity = kept / dark if complete and dark else None
    clarity = None if true_clarity is None else shown_clarity(true_clarity)
    cover = [h.values.get("cloud_total_pct") for h in night]
    clouds_known = bool(night) and None not in cover
    since, until, clear = when(night, is_clear, after)
    shown_from, shown_until = shown(hours)
    return Summary(
        verdict=verdict_of(true_clarity),
        cloud_total_pct=mean_of(night, "cloud_total_pct") if clouds_known else None,
        usable_hours=clear if clouds_known else None,
        usable_since=since if clouds_known else None,
        usable_until=until if clouds_known else None,
        window=span,
        window_hours=len(night),
        shown_from=shown_from,
        shown_until=shown_until,
        wind_700hpa_kmh=mean_of(night, "wind_700hpa_kmh"),
        transparency=clarity,
        exposure_s=_seconds(kept) if clarity is not None else None,
        **_split(
            kept,
            narrow,
            clarity is not None and any("moon_illumination_pct" in h.values for h, _ in shares),
        ),
        dark_s=round(dark * SECONDS_PER_HOUR),
        without_aerosol=any(h.values.get("aerosol_optical_depth") is None for h, _ in shares),
    )
