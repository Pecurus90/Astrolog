"""The plan's night at a site (notte-col-plugin.md par. 5): a Sun event plus the setup's offset,
descending to a lighter event when the night lacks it; no dark, no plan."""

import datetime as dt
from dataclasses import dataclass, replace

from ..clock import night_date, night_window
from ..ephemeris import bodies, sun
from ..site_of import Site
from .night_flats import ALTITUDE_DEG, FlatMiss, SkyFlats, sky_flats
from .night_setup import EndEvent, NightSetup, StartEvent

# Unwritten: the end of civil twilight to its start in the morning. Nautical is the lightest sky
# the Planner lets a filter shoot in (planner_twilight; Target Scheduler), stars D4 sit in it.
DEFAULT_START = StartEvent.CIVIL
DEFAULT_END = EndEvent.CIVIL  # morning twin of `DEFAULT_START`
# Each event's `sun.SunEvents` field, darkest first: the order the descent goes in.
_EVENING = {
    StartEvent.ASTRONOMICAL: "astronomical_dusk",
    StartEvent.NAUTICAL: "nautical_dusk",
    StartEvent.CIVIL: "civil_dusk",
    StartEvent.SUNSET: "sunset",
}
# Each morning event's `sun.SunEvents` field, darkest first.
_MORNING = {
    EndEvent.ASTRONOMICAL: "astronomical_dawn",
    EndEvent.NAUTICAL: "nautical_dawn",
    EndEvent.CIVIL: "civil_dawn",
    EndEvent.SUNRISE: "sunrise",
}


@dataclass(frozen=True, slots=True)
class Edge:
    """One end of the night: the event asked for, the one used, its instant, and with the offset."""

    asked: StartEvent | EndEvent
    event: StartEvent | EndEvent | None  # None: the Sun never crosses, the window's edge
    event_at: dt.datetime
    at: dt.datetime
    offset_min: int
    flat_cut: bool = False  # the end moved up to the sky flats' start


@dataclass(frozen=True, slots=True)
class NightFrame:
    """One night at a site: its noon-to-noon window, Sun bands, start and end; None start and
    end: the Sun never sets, with the night dark returns on (`sun.dark_returns`)."""

    day: str
    window_start: dt.datetime
    hours: float
    bands: tuple[sun.SkyBand, ...]
    start: Edge | None
    end: Edge | None
    dark_returns: str | None
    flats: SkyFlats | None = None  # None: the setup takes no sky flats


def frame(site: Site, day: str, ns: NightSetup, flats_deg: float | None = None) -> NightFrame:
    """The night `day` (`YYYY-MM-DD`, the evening's date in the site's zone) for a setup; with
    `flats_deg` the end comes no later than the Sun there (sky flats, `night_flats`)."""
    window_start, hours = night_window(day, site.timezone)
    where = (site.latitude, site.longitude)
    instants, alts = bodies.sampled_night("sun", window_start, *where, hours)
    bands = tuple(sun.bands_of(instants, alts, window_start.tzinfo))
    if all(b.kind == sun.Sky.DAY for b in bands):
        returns = sun.dark_returns(day, site.latitude, site.longitude)
        return NightFrame(day, window_start, hours, bands, None, None, returns)
    events = sun.sun_events(bands)
    start = _edge(
        events, _EVENING, ns.start_event or DEFAULT_START, ns.start_offset_min, bands[0].starts_at
    )
    end = _edge(events, _MORNING, ns.end_event or DEFAULT_END, ns.end_offset_min, bands[-1].ends_at)
    if flats_deg is None:
        return NightFrame(day, window_start, hours, bands, start, end, None)
    sunrise = events.sunrise or bands[-1].ends_at
    flats = sky_flats(instants, alts, flats_deg, start.at, sunrise, where)
    if flats.miss is None and site.covers(flats.azimuth_deg, ALTITUDE_DEG):
        flats = SkyFlats(flats_deg, None, None, 0.0, FlatMiss.COVERED)
    if flats.start is not None and flats.start < end.at:
        end = replace(end, at=flats.start, flat_cut=True)
    return NightFrame(day, window_start, hours, bands, start, end, None, flats)


def _edge(
    events: sun.SunEvents,
    names: dict,
    asked: StartEvent | EndEvent,
    offset: int | None,
    edge: dt.datetime,
) -> Edge:
    """The asked event or the next lighter one that exists; none (polar night): the window's
    edge, never a night without an end."""
    order = list(names)
    offset_min = offset or 0
    for event in order[order.index(asked) :]:
        at = getattr(events, names[event])
        if at is not None:
            return Edge(asked, event, at, at + dt.timedelta(minutes=offset_min), offset_min)
    return Edge(asked, None, edge, edge + dt.timedelta(minutes=offset_min), offset_min)


def night_of(site: Site, now: dt.datetime, ns: NightSetup) -> str:
    """The night in progress, or the next one once its end has passed."""
    day = night_date(now.isoformat(), site.timezone)
    assert day is not None  # an aware instant always has a date
    tonight = frame(site, day, ns)
    if tonight.end is not None and now > tonight.end.at:
        return (dt.date.fromisoformat(day) + dt.timedelta(days=1)).isoformat()
    return day
