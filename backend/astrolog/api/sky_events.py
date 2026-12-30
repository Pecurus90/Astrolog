"""The events of the home site's sky, written once and read by `planner_events` (eventi.md). In
`api/`, as `tonight_sky`: it stores the route's reply. Seconds of work: never inside a gesture."""

import datetime as dt
import itertools
import json
import sqlite3
import zoneinfo
from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass
from enum import StrEnum

import numpy as np

from ..clock import iso_z, night_date
from ..db import config
from ..db.replace_table import replace_rows
from ..db.transaction import transaction
from ..ephemeris import RISESET_DEG, bodies, eclipses, globe, jovian, meetings, satellites, target
from ..ephemeris.bodies import Body
from ..ephemeris.sky_plane import apart_deg, offset_arcsec, unit
from ..orbits import satellites as orbits
from ..site_of import Site
from ..spine import body_sky
from ..spine.project_tonight import HALF_HOUR, forecast_hours
from ..weather.verdict import cloud_word, shown_cloud_pct
from .models_planner_events import (
    EclipseSeen,
    EventFace,
    EventMoment,
    EventType,
    MeetingSeen,
    MomentKey,
    OccultationSeen,
    SatelliteName,
    SatellitePassage,
    ShadowSeen,
    SkyEvent,
)

# Raised when an event is computed or told another way: every one is rewritten.
VERSION = 2  # [T] a counter, not a rule
# The days behind that stay in the list, and how far each kind is looked for: past two weeks an
# orbit says nothing sure. [C transit-finder.com/help: over 10-14 days "a rough approximation"]
PAST_DAYS, SATELLITE_DAYS = 7, 14
# Three years hold an eclipse of each kind; the shadows come by the dozen. [D tavola v139: 1100]
SKY_DAYS, SHADOW_DAYS = 1100, 365
# How far the centre line may pass from home. [U transit-finder.com/help: "Default is 80 km"]
WITHIN_KM = 80.0
# On each side of the nearest instant, the night it may be seen in.
_HALF_DAY = dt.timedelta(hours=12)  # [P ADR 0035] a night goes from noon to noon
# The credit they ask for. [C eclipse.gsfc.nasa.gov/SEpubs/copyright.html]
ECLIPSE_CREDIT = "Eclipse Predictions by Fred Espenak, NASA's GSFC"

# The names of the reply, by catalogue number.
_NAMES = {
    satellites.Satellite.ISS: SatelliteName.ISS,
    satellites.Satellite.TIANGONG: SatelliteName.TIANGONG,
    satellites.Satellite.HUBBLE: SatelliteName.HUBBLE,
}


class Part(StrEnum):
    """What is written together: the satellites follow their orbits, the rest only the site."""

    SATELLITES = "satellites"
    SKY = "sky"


@dataclass(frozen=True, slots=True)
class _Home:
    """The site as the events ask for it."""

    site: Site
    zone: zoneinfo.ZoneInfo
    lowest_deg: int
    meeting_deg: int

    @property
    def place(self) -> tuple[float, float]:
        """Latitude and longitude."""
        return self.site.latitude, self.site.longitude

    def said(self, at: dt.datetime) -> str:
        """An instant in the site's zone."""
        return at.astimezone(self.zone).isoformat(timespec="milliseconds")

    def moments(
        self, body: Body, keyed: Iterable[tuple[MomentKey, dt.datetime]]
    ) -> list[EventMoment]:
        """Moments in time order, each with the body's altitude."""
        rows = sorted(keyed, key=lambda k: k[1])
        altitudes = bodies.body_altitudes(body, [at for _, at in rows], *self.place)
        return [
            EventMoment(key=key, at=self.said(at), altitude_deg=alt)
            for (key, at), alt in zip(rows, altitudes, strict=True)
        ]

    def face(self, body: Body, at: dt.datetime) -> EventFace:
        """The main body as it is then."""
        g = globe.globes(body, [at], self.place)[0]
        return EventFace(
            diameter_arcsec=g.diameter_arcsec,
            lit_pct=g.lit_fraction * 100,
            bright_limb_deg=g.bright_limb_deg,
            axis_deg=g.axis_deg,
        )


def _event(  # noqa: PLR0913
    home: _Home,
    kind: EventType,
    who: str,
    body: Body,
    at: dt.datetime,
    moments: list[EventMoment],
    *,
    low: bool | None = None,
    everyday: bool = False,
    **detail: object,
) -> tuple[dt.datetime, SkyEvent]:
    """An event with what every type has; `low` is read from the moments unless it is said."""
    (altitude,) = bodies.body_altitudes(body, [at], *home.place)
    top = max(altitude, *(m.altitude_deg for m in moments))
    event = SkyEvent.model_validate(
        {
            "id": f"{kind.value}-{who}-{at.astimezone(dt.UTC):%Y%m%dT%H%M}",
            "type": kind,
            "at": home.said(at),
            "starts_at": moments[0].at,
            "ends_at": moments[-1].at,
            "body": body,
            "altitude_deg": altitude,
            "low": top < home.lowest_deg if low is None else low,
            "everyday": everyday,
            "face": home.face(body, at),
            "moments": moments,
            **detail,
        }
    )
    return at, event


type Told = tuple[dt.datetime, SkyEvent]


def _passages(
    home: _Home, kept: dict[satellites.Satellite, orbits.Orbit], span: target.Span
) -> Iterator[Told]:
    """The satellites before the Sun and the Moon."""
    where = (*home.place, home.site.elevation_m)
    for satellite, orbit in kept.items():
        for t in satellites.transits(satellite, orbit.omm, where, span, WITHIN_KM):
            keyed, duration_s = [(MomentKey.PASSES_BESIDE, t.at)], None
            if t.enters is not None and t.leaves is not None:
                keyed = [(MomentKey.ENTERS_DISC, t.enters), (MomentKey.LEAVES_DISC, t.leaves)]
                duration_s = (t.leaves - t.enters).total_seconds()
            seen = SatellitePassage(
                name=_NAMES[satellite],
                inside=duration_s is not None,
                duration_s=duration_s,
                longest_s=t.longest_s,
                size_arcsec=t.size_arcsec,
                range_km=t.range_km,
                line_km=t.line_km,
                line_bearing_deg=t.line_bearing_deg,
                strip_km=t.strip_km,
                outside_km=max(t.line_km - t.strip_km / 2, 0),
                nearest=t.nearest,
                heading=t.heading,
                orbit_at=orbit.epoch,
                track=list(t.track),
            )
            who = f"{seen.name.value}-{t.disc}"
            moments = home.moments(t.disc, keyed)
            yield _event(home, EventType.SATELLITE, who, t.disc, t.at, moments, satellite=seen)


def _eclipses(home: _Home, span: target.Span) -> Iterator[Told]:
    """The eclipses, counted down to the maximum or, when it is under the horizon, to the visible
    instant nearest to it."""
    for e in eclipses.eclipses(*span, home.place):
        first, last = e.moments[0].at, e.moments[-1].at
        minutes = [first + dt.timedelta(minutes=i) for i in range((last - first).seconds // 60 + 1)]
        up = np.array(bodies.body_altitudes(e.body, minutes, *home.place)) > 0
        top = next(m for m in e.moments if m.contact == eclipses.Contact.MAXIMUM)
        visible = top.altitude_deg > 0
        at = e.at
        if not visible:
            at = min((t for t, u in zip(minutes, up, strict=True) if u),
                     key=lambda t: abs(t - e.at), default=e.at)  # fmt: skip
        seen = EclipseSeen(
            kind=e.kind,
            magnitude=e.magnitude,
            cover=e.cover,
            cover_arcsec=e.cover_arcsec,
            penumbra_arcsec=e.penumbra_arcsec,
            maximum_visible=visible,
            credit=ECLIPSE_CREDIT,
        )
        moments = home.moments(e.body, ((MomentKey(m.contact.value), m.at) for m in e.moments))
        yield _event(home, EventType.ECLIPSE, e.body, e.body, at, moments, eclipse=seen)


def _hidden(home: _Home, span: target.Span) -> Iterator[tuple[meetings.Occultation, Told]]:
    """The planets behind the Moon, where at least one of the two passages can be seen."""
    for o in meetings.occultations(*span, home.place):
        ends = [o.vanishes, o.returns]
        sun = bodies.body_altitudes("sun", [p.at for p in ends], *home.place)
        clear = [
            p.at
            for p, s in zip(ends, sun, strict=True)
            if p.altitude_deg > 0 and (o.planet in body_sky.BY_DAY or s < RISESET_DEG)
        ]
        if not clear:
            continue
        seen = OccultationSeen(
            planet=o.planet,
            planet_arcsec=o.planet_arcsec,
            vanishes=o.vanishes.place,
            returns=o.returns.place,
            vanishes_lit=o.vanishes.lit,
            returns_lit=o.returns.lit,
        )
        keyed = [(MomentKey.VANISHES, o.vanishes.at), (MomentKey.RETURNS, o.returns.at)]
        moments = home.moments("moon", keyed)
        yield (
            o,
            _event(
                home, EventType.OCCULTATION, o.planet, "moon", clear[0], moments, occultation=seen
            ),
        )


def _best_of(home: _Home, m: meetings.Meeting) -> tuple[dt.datetime, bool] | None:
    """When the two are nearest while the site can shoot both in the dark; staying low, when the
    lower one is highest, and True. None: never near enough in the half days around."""
    span = (m.at - _HALF_DAY, m.at + _HALF_DAY)
    a, b = (body_sky.samples(x, home.site, home.lowest_deg, {}, span) for x in (m.first, m.second))
    there = [np.asarray(bodies.observed(x, a.instants, home.place).position.au)
             for x in (m.first, m.second)]  # fmt: skip
    apart = apart_deg(unit(there[0]), unit(there[1]))
    fit = (a.sun < RISESET_DEG) & (apart <= home.meeting_deg)
    up = np.flatnonzero(fit & (a.margin > 0) & (b.margin > 0))
    if len(up):
        return a.instants[int(up[np.argmin(apart[up])])], False
    seen = np.flatnonzero(fit & (a.seen > 0) & (b.seen > 0))
    if not len(seen):
        return None
    lower = np.minimum(a.altitude, b.altitude)
    return a.instants[int(seen[np.argmax(lower[seen])])], True


def _met(home: _Home, span: target.Span, hidden: Sequence[meetings.Occultation]) -> Iterator[Told]:
    """The bodies near each other; the Moon with a planet already told as `hidden` is left out."""
    for m in meetings.meetings(*span, home.meeting_deg):
        if m.first == "moon" and any(
            o.planet == m.second and abs(o.vanishes.at - m.at) < _HALF_DAY for o in hidden
        ):
            continue
        best = _best_of(home, m)
        if best is None:
            continue
        at, low = best
        line, there = (
            unit(np.asarray(bodies.observed(x, [at], home.place).position.au))
            for x in (m.first, m.second)
        )
        x, y = offset_arcsec(line, np.asarray(bodies.as_times([at]).M)[2], there)[:, 0].tolist()
        seen = MeetingSeen(
            other=m.second,
            apart_deg=float(apart_deg(line, there)[0]),
            other_arcsec=globe.globes(m.second, [at])[0].diameter_arcsec,
            place=(x, y),
        )
        moments = home.moments(m.first, [(MomentKey.NEAREST, at)])
        who = f"{m.first}-{m.second}"
        yield _event(
            home, EventType.MEETING, who, m.first, at, moments,
            low=low, everyday=low, meeting=seen,
        )  # fmt: skip


def _shadows(home: _Home, span: target.Span) -> Iterator[Told]:
    """The shadows on Jupiter that cross it while it can be shot, each on its own, everyday, and
    two together, counted down to when both are there."""
    j = body_sky.samples("jupiter", home.site, home.lowest_deg, {}, span)
    nights = target.above(j.instants, j.margin.tolist())
    seen = [
        (s, clear)
        for s in jovian.shadows(*span, during=nights)
        for clear in target.intersect([(s.enters, s.leaves)], nights)[:1]
    ]
    for s, clear in seen:
        yield _cast(home, [s], clear)
    for (a, first), (b, second) in itertools.combinations(seen, 2):
        for both in target.intersect([first], [second]):
            yield _cast(home, [a, b], both)


def _cast(home: _Home, shadows: Sequence[jovian.Shadow], clear: target.Span) -> Told:
    """The event of the shadows there together."""
    moments = []
    for s in shadows:
        keyed = [(MomentKey.SHADOW_ENTERS, s.enters), (MomentKey.SHADOW_LEAVES, s.leaves)]
        if s.moon_enters is not None and s.moon_leaves is not None:
            keyed.append((MomentKey.MOON_ENTERS, s.moon_enters))
            keyed.append((MomentKey.MOON_LEAVES, s.moon_leaves))
        for m in home.moments("jupiter", keyed):
            moments.append(m.model_copy(update={"moon": s.moon}))
    told = [ShadowSeen(moon=s.moon, enters=s.enters_at, leaves=s.leaves_at) for s in shadows]
    return _event(
        home, EventType.SHADOW, "-".join(s.moon.value for s in shadows), "jupiter", clear[0],
        sorted(moments, key=lambda m: dt.datetime.fromisoformat(m.at)),
        low=False, everyday=len(shadows) == 1, shadows=told,
    )  # fmt: skip


def place_of(site: Site) -> str:
    """The site the written events hold for."""
    return json.dumps(site.place())


@dataclass(frozen=True, slots=True)
class _Due:
    """A part to keep: what it depends on besides the place, how far it looks, how it is told."""

    part: Part
    depends_on: list[object]
    span: target.Span
    told: Callable[[], Iterable[Told]]


def _write(conn: sqlite3.Connection, home: _Home, due: _Due) -> bool:
    """Computes and replaces a part when what it depends on, or its first day, changed."""
    part, place = due.part, place_of(home.site)
    basis = json.dumps([VERSION, place, home.lowest_deg, iso_z(due.span[0]), *due.depends_on])
    row = conn.execute("SELECT basis FROM sky_events_written WHERE part = ?", (part,)).fetchone()
    if row and row["basis"] == basis:
        return False
    rows = [(e.id, part.value, iso_z(at), e.model_dump_json()) for at, e in due.told()]
    where, args = "part = ?", (part.value,)
    with transaction(conn):  # a basis without its events would never be written again
        conn.execute("DELETE FROM sky_events WHERE part = ?", args)
        replace_rows(conn, "sky_events_written", ("part", "basis", "place", "until"),
                     [(part.value, basis, place, iso_z(due.span[1]))], where, args)  # fmt: skip
        # two of a kind in the same minute would be the same one told twice
        replace_rows(conn, "sky_events", ("id", "part", "at", "event_json"),
                     {r[0]: r for r in rows}.values(), where, args)  # fmt: skip
    return True


def _clouds(conn: sqlite3.Connection, home: _Home, now: dt.datetime) -> bool:
    """The forecast of the nearest hour beside each event to come; True when one moved."""
    moved = False
    hours: dict[str, list[tuple[dt.datetime, float | None]]] = {}
    ahead = conn.execute(
        "SELECT id, at, cloud_pct, cloud_level FROM sky_events WHERE at >= ? AND at < ?",
        (iso_z(now), iso_z(now + dt.timedelta(days=SATELLITE_DAYS))),
    ).fetchall()
    for row in ahead:
        at = dt.datetime.fromisoformat(row["at"])
        night = str(night_date(row["at"], home.site.timezone))
        if night not in hours:
            hours[night] = [
                (dt.datetime.fromisoformat(h["at"]), h.get("cloud_total_pct"))
                for h in forecast_hours(conn, home.site.id, night)
            ]
        near = min(hours[night], key=lambda h: abs(h[0] - at), default=(at, None))
        pct = near[1] if abs(near[0] - at) <= HALF_HOUR else None
        word = cloud_word(pct)
        said = (shown_cloud_pct(pct), None if word is None else word.value)
        if said != (row["cloud_pct"], row["cloud_level"]):
            conn.execute(
                "UPDATE sky_events SET cloud_pct = ?, cloud_level = ? WHERE id = ?",
                (*said, row["id"]),
            )
            moved = True
    return moved


def step(conn: sqlite3.Connection, site: Site | None, now: dt.datetime) -> bool:
    """Whatever is no longer true is written again; without a site or a zone, nothing stays. True
    when something changed. Each part is confirmed on its own, whole or not at all."""
    if site is None or not site.timezone:
        return conn.execute("DELETE FROM sky_events_written").rowcount > 0
    prefs = config.read(conn)
    zone = zoneinfo.ZoneInfo(site.timezone)
    home = _Home(site, zone, prefs.planner_solar_alt_deg, prefs.planner_meeting_deg)
    written = [_write(conn, home, due) for due in (_satellites(conn, home, now), _sky(home, now))]
    return _clouds(conn, home, now) or any(written)


def shadows_until(until: str) -> str:
    """How far the shadows are looked for, from how far the others are."""
    return iso_z(dt.datetime.fromisoformat(until) - dt.timedelta(days=SKY_DAYS - SHADOW_DAYS))


def _day(now: dt.datetime) -> dt.datetime:
    """The start of a day in UTC."""
    return now.astimezone(dt.UTC).replace(hour=0, minute=0, second=0, microsecond=0)


def _satellites(conn: sqlite3.Connection, home: _Home, now: dt.datetime) -> _Due:
    """The satellites' passages: written again for a new orbit and every day."""
    kept = orbits.kept(conn)
    first = _day(now) - dt.timedelta(days=PAST_DAYS)
    span = (first, first + dt.timedelta(days=PAST_DAYS + SATELLITE_DAYS))
    epochs = {s.value: o.epoch for s, o in kept.items()}
    depends_on: list[object] = [home.site.elevation_m, epochs]
    return _Due(Part.SATELLITES, depends_on, span, lambda: _passages(home, kept, span))


def _sky(home: _Home, now: dt.datetime) -> _Due:
    """The others: written again every week."""
    today = _day(now)
    first = today - dt.timedelta(days=today.weekday() + PAST_DAYS)
    span = (first, first + dt.timedelta(days=2 * PAST_DAYS + SKY_DAYS))
    near = (first, first + dt.timedelta(days=2 * PAST_DAYS + SHADOW_DAYS))

    def told() -> Iterator[Told]:
        """Every kind in turn."""
        hidden = list(_hidden(home, span))
        yield from _eclipses(home, span)
        yield from (event for _, event in hidden)
        yield from _met(home, span, [o for o, _ in hidden])
        yield from _shadows(home, near)

    return _Due(Part.SKY, [home.meeting_deg], span, told)
