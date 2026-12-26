"""What a card of the control tower says from the live status (notte-col-plugin.md par. 8): the
exposure going on, the guiding and the equipment, with what is worth a look."""

import datetime as dt
from dataclasses import dataclass

from ..clock import parse_iso, seconds_between
from .live_status import LiveStatus

# Offline after this many statuses missed.
_MISSED = 3  # [D ACCORDO, 26/12, and the board v92.3]
# Bytes of a pixel in the file N.I.N.A. saves.
_PIXEL_BYTES = 2  # [C FITS standard 4.0, par. 4.4.1.1: BITPIX 16, two bytes]
# Windows' "GB".
_GIB = 2**30  # [C IEC 80000-13: gibi]


@dataclass(frozen=True, slots=True)
class TowerExposure:
    """The exposure going on; without `exposure_s` an autofocus or a centring."""

    exposure_s: float | None
    elapsed_s: float | None
    filter: str | None
    binning: int | None


@dataclass(frozen=True, slots=True)
class TowerGuide:
    """PHD2 now, its last steps' mean."""

    phase: str | None
    rms_arcsec: float | None
    ra_arcsec: float | None
    dec_arcsec: float | None


@dataclass(frozen=True, slots=True)
class Gear:
    """The equipment as last told; None: no such device, or it does not say."""

    camera_temp_c: float | None
    cooler_pct: float | None
    mount: str | None
    side: str | None
    dew_point_c: float | None
    dew_margin_c: float | None  # air less dew point
    disk_free_gb: float | None
    disk_short: bool  # the frames still to come do not fit
    roof: str | None
    safe: bool | None


def _arrived(live: LiveStatus) -> dt.datetime:
    """When AstroLog heard it."""
    moment = parse_iso(live.arrived_at)
    assert moment is not None  # written by `now_iso`
    return moment


def fresh(live: LiveStatus | None, now: dt.datetime) -> bool:
    """Heard within the statuses it may miss, on AstroLog's clock."""
    return live is not None and seconds_between(_arrived(live), now) <= _MISSED * live.interval_s


def offline(live: LiveStatus | None, heard_at: str | None, now: dt.datetime) -> bool:
    """It sent statuses and stopped. Other news long after the last one: its plugin sends no more
    of them, and the silence is read from the frames."""
    if live is None or fresh(live, now):
        return False
    heard = parse_iso(heard_at)
    return heard is None or fresh(live, heard)


def exposure(live: LiveStatus, now: dt.datetime) -> TowerExposure | None:
    """The exposure going on, its seconds counted on N.I.N.A.'s clock up to the status and on
    AstroLog's from there."""
    if not live.exposing:
        return None
    start, said = parse_iso(live.exposure_start), parse_iso(live.said_at)
    elapsed = None
    if start is not None and said is not None and live.exposure_s is not None:
        run = seconds_between(start, said) + seconds_between(_arrived(live), now)
        elapsed = min(live.exposure_s, max(0.0, run))
    return TowerExposure(live.exposure_s, elapsed, live.exposure_filter, live.exposure_binning)


def guide(live: LiveStatus) -> TowerGuide | None:
    """The guiding; None without a guider."""
    if live.guide_phase is None and live.guide_rms_arcsec is None:
        return None
    return TowerGuide(
        live.guide_phase, live.guide_rms_arcsec, live.guide_ra_arcsec, live.guide_dec_arcsec
    )


def gear(live: LiveStatus, to_come_px: float | None) -> Gear:
    """The equipment; `to_come_px`, the pixels of the frames still planned, None when unknown."""
    air, point = live.air_temp_c, live.dew_point_c
    margin = None if air is None or point is None else round(air - point, 1)
    free = live.disk_free_gb
    needed = None if to_come_px is None else to_come_px * _PIXEL_BYTES / _GIB
    return Gear(
        camera_temp_c=live.camera_temp_c,
        cooler_pct=live.cooler_pct,
        mount=live.mount_phase,
        side=live.pier_side,
        dew_point_c=point,
        dew_margin_c=margin,
        disk_free_gb=free,
        disk_short=free is not None and needed is not None and free < needed,
        roof=live.roof,
        safe=live.safe,
    )
