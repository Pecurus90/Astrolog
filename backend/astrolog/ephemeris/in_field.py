"""The Moon and the planets at a frame's instant, in the frame's own sky (ADR 0026, step 41.3):
what `identify` sets against a solved field. One ephemeris call per body and site."""

import datetime as dt
from collections.abc import Sequence
from dataclasses import dataclass

from . import bodies

# The Sun is never in a solved night field; Pluto goes with the comets (MPC 134340).
FIELD_BODIES: tuple[bodies.Body, ...] = (
    "moon", "mercury", "venus", "mars", "jupiter", "saturn", "uranus", "neptune"
)  # fmt: skip
# Without a site the Moon is off by up to its parallax, nearly a degree: not placed.
NEEDS_SITE: frozenset[bodies.Body] = frozenset({"moon"})


@dataclass(frozen=True, slots=True)
class BodySeen:
    """The Sun, Moon or a planet at a frame's time, with its astrometric position."""

    body: bodies.Body
    ra_deg: float  # ICRS axes, astrometric: as the catalogue stars a solve is tied to
    dec_deg: float


def mid_exposure(start_utc: str | None, exposure_s: float | None) -> str | None:
    """Start plus half the exposure; exposure unknown: the start."""
    if start_utc is None:
        return None
    start = dt.datetime.fromisoformat(start_utc)
    return (start + dt.timedelta(seconds=(exposure_s or 0.0) / 2)).isoformat(
        timespec="microseconds"
    )


def mid_instant(start_utc: str, exposure_s: float | None) -> dt.datetime:
    """`mid_exposure` as an instant: a header's time without zone is UTC (FITS standard 4.0,
    DATE-OBS)."""
    mid = dt.datetime.fromisoformat(mid_exposure(start_utc, exposure_s) or start_utc)
    return mid if mid.tzinfo else mid.replace(tzinfo=dt.UTC)


def bodies_seen(
    instants: Sequence[dt.datetime], sites: Sequence[tuple[float, float] | None]
) -> list[list[BodySeen]]:
    """One list per frame (site: lat, lon East +, or None). Empty outside DE421: a header's
    wrong clock, so one frame never sinks the others."""
    found: list[list[BodySeen]] = [[] for _ in instants]
    for site in dict.fromkeys(sites):
        at = [i for i, s in enumerate(sites) if s == site and bodies.covers(instants[i])]
        if not at:
            continue
        for body in FIELD_BODIES:
            if site is None and body in NEEDS_SITE:
                continue
            ra, dec, _ = bodies.astrometric(body, [instants[i] for i in at], site).radec()
            for k, i in enumerate(at):
                found[i].append(BodySeen(body, float(ra._degrees[k]), float(dec.degrees[k])))  # pyright: ignore[reportIndexIssue, reportOptionalSubscript]
    return found
