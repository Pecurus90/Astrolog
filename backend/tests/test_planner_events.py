"""The events of the home site, written by the round and read by the route (eventi.md). When each
happens is proved against published times in `test_ephemeris_*`: here what is told, and when."""

import dataclasses
import datetime as dt
import json
import logging
import sqlite3
import zoneinfo

import numpy as np
import pytest

from astrolog.api import app as app_module
from astrolog.api import planner_events, sky_events
from astrolog.api.models_planner_events import EventType, MomentKey
from astrolog.db import config
from astrolog.db.connect import connect
from astrolog.ephemeris import globe, jovian, meetings
from astrolog.ephemeris.jovian import GalileanMoon
from astrolog.ephemeris.satellites import Satellite
from astrolog.orbits import satellites
from astrolog.site_of import home_site
from astrolog.spine import body_sky
from astrolog.spine.planner_list import SkyState
from test_ephemeris_satellites import OMM

pytestmark = pytest.mark.usefixtures("offline")
UTC = dt.UTC
NOW = dt.datetime(2026, 12, 29, 18, tzinfo=UTC)
# The morning of the transit photographed in 2004.
JUNE = dt.datetime(2004, 6, 8, 6, tzinfo=UTC)


@pytest.fixture
def conn(db_path):
    c = connect(db_path)
    yield c
    c.close()


def _site(conn, **fields):
    values = {"name": "Colle", "latitude": 45.5, "longitude": 11.5, "timezone": "Europe/Rome"}
    conn.execute(
        "INSERT INTO sites(name, latitude, longitude, timezone, is_default, created_at)"
        " VALUES (:name, :latitude, :longitude, :timezone, 1, 'now')",
        values | fields,
    )
    conn.commit()


def _orbit(conn, epoch="2004-06-08T08:19:43Z"):
    conn.execute(
        "INSERT OR REPLACE INTO satellite_orbits(satellite, omm_json, epoch, attempted_at, status,"
        " next_at) VALUES ('25544', ?, ?, 'x', 'ok', 'x')",
        (json.dumps(OMM), epoch),
    )


@pytest.fixture
def short(monkeypatch):
    """A few weeks instead of years: `short(days)`."""

    def set_to(days, shadows=0):
        monkeypatch.setattr(sky_events, "SKY_DAYS", days)
        monkeypatch.setattr(sky_events, "SHADOW_DAYS", shadows)

    set_to(0)
    return set_to


def _told(conn, now=NOW):
    """Written by the round, read by the route."""
    sky_events.step(conn, home_site(conn), now)
    return planner_events.planner_events(conn)


def _of(out, kind):
    return [e for e in out.events if e.type == kind]


def test_without_a_site_or_its_zone_there_is_nothing_and_it_is_said(conn):
    assert sky_events.step(conn, None, NOW) is False
    assert planner_events.planner_events(conn).state == SkyState.NO_SITE
    _site(conn, timezone=None)
    out = _told(conn)
    assert (out.state, out.site, out.events) == (SkyState.NO_SITE, None, [])


def test_before_the_first_round_the_page_waits(conn):
    _site(conn)
    out = planner_events.planner_events(conn)
    assert (out.state, out.site, out.until, out.events) == (SkyState.PENDING, "Colle", None, [])
    assert out.shadows_until is None
    assert (out.orbits.status, out.orbits.kept) == (None, False)


def test_the_transit_of_2004_is_told_with_where_the_line_is(conn, short):
    _site(conn, latitude=48.2579, longitude=17.0272, timezone="Europe/Bratislava")
    conn.execute("UPDATE sites SET elevation_m = 208, elevation_source = 'declared'")
    _orbit(conn)
    (e,) = (e for e in _of(_told(conn, JUNE), EventType.SATELLITE) if e.body == "sun"
            and e.at.startswith("2004-06-08"))  # fmt: skip
    assert e.at.startswith("2004-06-08T12:09:18.")
    assert e.id == "satellite-iss-sun-20040608T1009"
    assert [m.key for m in e.moments] == [MomentKey.ENTERS_DISC, MomentKey.LEAVES_DISC]
    assert (e.starts_at, e.ends_at) == (e.moments[0].at, e.moments[1].at)
    assert (e.low, e.everyday) == (False, False)
    assert e.altitude_deg == pytest.approx(63.3, abs=0.2)
    seen = e.satellite
    assert seen is not None
    assert len(seen.track) > 30
    # to the metre: five decimals of a degree
    assert all(round(x, 5) == x for p in seen.track for x in (*p.line, *p.left, *p.right))
    assert (seen.name, seen.inside, seen.outside_km) == ("iss", True, 0)
    assert seen.duration_s == pytest.approx(0.407, abs=0.01)
    assert seen.line_km == pytest.approx(1.2, abs=0.2)
    assert seen.orbit_at == "2004-06-08T08:19:43Z"
    assert e.face.diameter_arcsec == pytest.approx(1890, abs=3)


def test_off_the_strip_it_passes_beside_and_how_far_is_said(conn, short):
    _site(conn, latitude=48.40, longitude=17.0272, timezone="Europe/Bratislava")
    _orbit(conn)
    (e,) = (e for e in _of(_told(conn, JUNE), EventType.SATELLITE)
            if e.at.startswith("2004-06-08T12:09"))  # fmt: skip
    seen = e.satellite
    assert seen is not None
    assert [m.key for m in e.moments] == [MomentKey.PASSES_BESIDE]
    assert (seen.inside, seen.duration_s) == (False, None)
    assert seen.outside_km == pytest.approx(seen.line_km - seen.strip_km / 2)
    assert seen.outside_km > 5


def test_a_new_orbit_or_a_new_day_rewrites_the_satellites_and_nothing_else_does(conn, short):
    _site(conn)
    _orbit(conn)
    home = home_site(conn)
    assert sky_events.step(conn, home, JUNE) is True
    assert sky_events.step(conn, home, JUNE + dt.timedelta(hours=3)) is False
    _orbit(conn, epoch="2004-06-08T12:00:00Z")
    assert sky_events.step(conn, home, JUNE + dt.timedelta(hours=3)) is True
    assert sky_events.step(conn, home, JUNE + dt.timedelta(days=1)) is True


def test_the_eclipse_of_august_2027_counts_down_to_its_maximum(conn, short):
    short(14)
    _site(conn)
    (e,) = _of(_told(conn, dt.datetime(2027, 7, 28, tzinfo=UTC)), EventType.ECLIPSE)
    assert (e.body, e.id) == ("sun", "eclipse-sun-20270802T0911")
    seen = e.eclipse
    assert seen is not None
    assert (seen.kind, seen.maximum_visible) == ("partial", True)
    assert seen.magnitude == pytest.approx(0.6755, abs=0.001)
    assert [m.key for m in e.moments] == ["partial_begins", "maximum", "partial_ends"]
    assert e.at == e.moments[1].at
    assert seen.credit == "Eclipse Predictions by Fred Espenak, NASA's GSFC"
    assert e.low is False


def test_an_eclipse_that_sets_before_its_maximum_counts_down_to_the_last_that_is_seen(conn, short):
    """26 January 2028: in Italy the Sun sets while the Moon is still coming over it."""
    short(14)
    _site(conn)
    now = dt.datetime(2028, 1, 20, tzinfo=UTC)
    (e,) = (e for e in _of(_told(conn, now), EventType.ECLIPSE) if e.body == "sun")
    assert e.eclipse is not None
    assert e.eclipse.maximum_visible is False
    top = next(m for m in e.moments if m.key == MomentKey.MAXIMUM)
    assert top.altitude_deg < 0 < e.altitude_deg < 0.3
    assert e.starts_at < e.at < top.at
    assert e.low is True


def test_a_planet_behind_the_moon_is_told_once_and_not_as_a_meeting(conn, short):
    short(7)
    _site(conn)
    out = _told(conn, dt.datetime(2025, 1, 1, tzinfo=UTC))
    # Neptune, the day after, is hidden in full daylight: nobody sees it
    (e,) = _of(out, EventType.OCCULTATION)
    seen = e.occultation
    assert seen is not None
    assert (seen.planet, e.body) == ("saturn", "moon")
    assert (seen.vanishes_lit, seen.returns_lit) == (False, True)
    assert [m.key for m in e.moments] == [MomentKey.VANISHES, MomentKey.RETURNS]
    assert e.at == e.moments[0].at
    assert e.at.startswith("2025-01-04T18:37:1")
    met = [e.meeting.other for e in _of(out, EventType.MEETING) if e.meeting]
    assert "saturn" not in met
    assert "venus" in met


def test_a_planet_hidden_where_nobody_sees_it_is_still_told_as_a_meeting(conn, short):
    """29 December 2027, Canaries: Mars goes behind the Moon by day, at dusk they are close."""
    _site(conn, latitude=28.0, longitude=-16.0, timezone="Atlantic/Canary")
    out = _told(conn, dt.datetime(2027, 12, 28, tzinfo=UTC))
    assert _of(out, EventType.OCCULTATION) == []
    (e,) = (e for e in _of(out, EventType.MEETING) if e.meeting and e.meeting.other == "mars")
    assert e.body == "moon"
    assert e.at.startswith("2027-12-29T18:21")


def test_a_planet_behind_the_moon_does_not_cancel_its_meeting_with_another(
    conn, short, monkeypatch
):
    """Saturn's occultation of January 2025, moved to the night Saturn meets Venus."""
    short(14)
    _site(conn)
    january = dt.datetime(2025, 1, 4, tzinfo=UTC)
    (o,) = meetings.occultations(january, january + dt.timedelta(days=1), (45.5, 11.5))
    night = dt.datetime(2027, 5, 7, 20, tzinfo=UTC)
    moved = dataclasses.replace(
        o,
        vanishes=dataclasses.replace(o.vanishes, at=night),
        returns=dataclasses.replace(o.returns, at=night + dt.timedelta(hours=1)),
    )
    monkeypatch.setattr(meetings, "occultations", lambda *_: [moved])
    out = _told(conn, dt.datetime(2027, 5, 3, tzinfo=UTC))
    assert len(_of(out, EventType.OCCULTATION)) == 1
    assert any(
        e.body == "venus" and e.meeting and e.meeting.other == "saturn"
        for e in _of(out, EventType.MEETING)
    )


def test_a_rewrite_that_falls_keeps_the_events_and_is_done_at_the_next_round(
    conn, short, monkeypatch
):
    short(14)
    _site(conn)
    before = _told(conn, dt.datetime(2027, 7, 28, tzinfo=UTC)).events
    assert before
    config.write(conn, "planner_solar_alt_deg", 70)
    real = sky_events.replace_rows

    def busy(conn, table, *args):
        if table == "sky_events" and args[-1] == ("sky",):
            raise sqlite3.OperationalError("database is locked")
        real(conn, table, *args)

    later = dt.datetime(2027, 7, 28, 1, tzinfo=UTC)
    with monkeypatch.context() as m:
        m.setattr(sky_events, "replace_rows", busy)
        with pytest.raises(sqlite3.OperationalError):
            sky_events.step(conn, home_site(conn), later)
    assert planner_events.planner_events(conn).events == before
    assert sky_events.step(conn, home_site(conn), later) is True


def test_a_meeting_is_told_when_the_site_sees_it_best(conn, short):
    """23 January 2027: the Moon is nearest Jupiter at 23:21 UTC, both high in the night."""
    short(20)
    _site(conn)
    found = _of(_told(conn, dt.datetime(2027, 1, 11, tzinfo=UTC)), EventType.MEETING)
    e = next(e for e in found if e.meeting and e.meeting.other == "jupiter")
    assert e.meeting is not None
    assert (e.body, e.low, e.everyday) == ("moon", False, False)
    assert e.altitude_deg > 30
    assert e.meeting.apart_deg == pytest.approx(1.7, abs=0.05)
    away = (e.meeting.place[0] ** 2 + e.meeting.place[1] ** 2) ** 0.5
    assert away == pytest.approx(e.meeting.apart_deg * 3600, rel=1e-6)
    assert all(x.meeting and x.meeting.apart_deg <= 5 for x in found)


def test_how_near_two_bodies_are_to_be_told_is_a_setting(conn, short):
    """23 January 2027, the Moon at 1.7 degrees from Jupiter: under a limit of one, none."""
    short(20)
    _site(conn)
    now = dt.datetime(2027, 1, 11, tzinfo=UTC)
    assert "jupiter" in {e.meeting.other for e in _of(_told(conn, now), EventType.MEETING)}
    config.write(conn, "planner_meeting_deg", 1)
    met = _of(_told(conn, now), EventType.MEETING)
    assert "jupiter" not in {e.meeting.other for e in met if e.meeting}
    assert all(e.meeting and e.meeting.apart_deg <= 1 for e in met)


def test_a_meeting_that_stays_low_is_told_at_its_highest_and_left_out_of_the_whole_list(
    conn, short
):
    """7 May 2027: Venus and Saturn at dawn, a few degrees up."""
    short(14)
    _site(conn)
    found = _of(_told(conn, dt.datetime(2027, 5, 3, tzinfo=UTC)), EventType.MEETING)
    e = next(e for e in found if e.body == "venus" and e.meeting and e.meeting.other == "saturn")
    assert (e.low, e.everyday) == (True, True)
    assert 0 < e.altitude_deg < 30


def test_two_shadows_together_are_an_event_and_each_alone_an_everyday_one(conn, short):
    """2 January 2027, before dawn: Io's and Europa's."""
    short(0, 7)
    _site(conn)
    shadows = _of(_told(conn), EventType.SHADOW)
    night = [e for e in shadows if e.at.startswith("2027-01-02")]
    assert sorted(e.id.split("-2027")[0] for e in night) == [
        "shadow-europa", "shadow-io", "shadow-io-europa",
    ]  # fmt: skip
    assert [e.everyday for e in shadows] == [len(e.shadows) == 1 for e in shadows]
    both = next(e for e in night if len(e.shadows) == 2)
    alone = {e.shadows[0].moon: e for e in night if len(e.shadows) == 1}
    # counted down to when the second one arrives
    assert both.at == max(e.at for e in alone.values())
    assert both.altitude_deg > 30
    assert {m.moon for m in both.moments} == {"io", "europa"}
    assert [m.at for m in both.moments] == sorted(m.at for m in both.moments)
    assert {m.key for m in alone[GalileanMoon.IO].moments} >= {"shadow_enters", "shadow_leaves"}


def test_a_new_way_to_compute_rewrites_what_the_old_one_wrote(conn, short, monkeypatch):
    """Without it the list would keep last week's minutes beside the Solar system's new ones."""
    short(0, 7)
    _site(conn)
    with monkeypatch.context() as old:
        old.setattr(jovian, "shadows", lambda *_, **__: [])
        old.setattr(sky_events, "VERSION", sky_events.VERSION - 1)
        assert _of(_told(conn), EventType.SHADOW) == []
    assert _of(_told(conn), EventType.SHADOW)


def test_the_lowest_altitude_of_the_settings_decides_what_is_low(conn, short):
    short(14)
    _site(conn)
    now = dt.datetime(2027, 7, 28, tzinfo=UTC)
    assert _of(_told(conn, now), EventType.ECLIPSE)[0].low is False
    config.write(conn, "planner_solar_alt_deg", 70)
    out = _told(conn, now)
    assert out.min_altitude_deg == 70
    assert _of(out, EventType.ECLIPSE)[0].low is True


def test_a_moved_site_has_no_events_until_they_are_written_for_it(conn, short):
    _site(conn)
    assert _told(conn).state == SkyState.READY
    conn.execute("UPDATE sites SET latitude = 10")
    moved = planner_events.planner_events(conn)
    assert (moved.state, moved.events, moved.until) == (SkyState.PENDING, [], None)
    assert _told(conn).state == SkyState.READY


def test_the_list_says_how_far_it_looks(conn, short):
    short(30, 7)
    _site(conn)
    out = _told(conn)
    assert out.satellites_until == "2027-01-12T00:00:00.000Z"
    # from the Monday of the week before
    assert out.until == "2027-02-03T00:00:00.000Z"
    assert out.shadows_until == "2027-01-11T00:00:00.000Z"
    assert (out.timezone, out.orbits.source) == ("Europe/Rome", "CelesTrak")
    assert out.place == (45.5, 11.5)


def _forecast(conn, night, clouds):
    """A night of the chosen model, hour by hour from noon."""
    start = dt.datetime.fromisoformat(f"{night}T12:00:00+01:00")
    hours = [
        {"at": (start + dt.timedelta(hours=h)).isoformat(), "cloud_total_pct": clouds}
        for h in range(24)
    ]
    conn.execute(
        "INSERT OR REPLACE INTO weather_view(site_id, night_date, model, fetched_at, hours_json,"
        " summary_json) VALUES (1, ?, ?, 'x', ?, '{}')",
        (night, config.read(conn).weather_model, json.dumps(hours)),
    )


def test_the_clouds_of_the_hour_follow_the_forecast(conn, short):
    short(0, 7)
    _site(conn)
    _forecast(conn, "2027-01-01", 40)
    out = _told(conn)
    on_that_night = [e for e in out.events if e.at.startswith("2027-01-02T0")]
    assert on_that_night
    assert {(e.clouds.cloud_pct, e.clouds.level) for e in on_that_night if e.clouds} == {
        (40, "marginal")
    }
    assert all(e.clouds is None for e in out.events if e not in on_that_night)
    home = home_site(conn)
    assert sky_events.step(conn, home, NOW) is False
    _forecast(conn, "2027-01-01", 10)
    assert sky_events.step(conn, home, NOW) is True
    out = planner_events.planner_events(conn)
    assert {e.clouds.level for e in out.events if e.clouds} == {"go"}


def test_asking_again_brings_the_orbits_and_writes(conn, short, monkeypatch):
    _site(conn)
    asked = []
    monkeypatch.setattr(satellites, "_fetch", lambda url: asked.append(url) or "no")
    out = planner_events.refresh_planner_events(conn)
    assert len(asked) == len(Satellite)
    assert (out.state, out.orbits.status) == (SkyState.READY, "bad_answer")
    assert not conn.in_transaction


def test_the_round_writes_the_events_and_a_fallen_part_does_not_stop_the_other(
    conn, short, monkeypatch, caplog
):
    _site(conn)

    def falls(*_):
        raise RuntimeError("giu'")

    monkeypatch.setattr(satellites, "step", falls)
    with caplog.at_level(logging.ERROR):
        app_module._events_step(conn)
    assert "satelliti: il giro delle orbite e' caduto" in caplog.text
    assert not conn.in_transaction
    assert planner_events.planner_events(conn).state == SkyState.READY


SPRING = dt.datetime(2027, 5, 3, tzinfo=UTC)
JANUARY = (dt.datetime(2025, 1, 1, tzinfo=UTC), dt.datetime(2025, 1, 20, tzinfo=UTC))


def _home(conn, lowest=30):
    """The site as the writer asks for it."""
    _site(conn)
    site = home_site(conn)
    assert site is not None
    return sky_events._Home(site, zoneinfo.ZoneInfo("Europe/Rome"), lowest, 5)


def _saturn():
    """The occultation of 4 January 2025."""
    (o,) = (o for o in meetings.occultations(*JANUARY, (45.5, 11.5)) if o.planet == "saturn")
    return o


def test_an_eclipse_the_moon_rises_into_counts_down_to_its_rising(conn, short):
    """28 August 2026 from the Pacific: the Moon comes up out of the umbra, still in the
    penumbra."""
    short(14)
    _site(conn, latitude=0, longitude=178, timezone="Pacific/Fiji")
    now = dt.datetime(2026, 8, 24, tzinfo=UTC)
    (e,) = (e for e in _of(_told(conn, now), EventType.ECLIPSE) if e.body == "moon")
    assert e.eclipse is not None
    assert e.eclipse.maximum_visible is False
    assert e.eclipse.penumbra_arcsec is not None
    assert e.moments[-2].key == MomentKey.PARTIAL_ENDS
    assert e.moments[-2].at < e.at < e.moments[-1].at
    assert 0 < e.altitude_deg < 0.3


def test_a_maximum_a_hair_over_the_horizon_is_seen(conn, short):
    """12 August 2026 from the hills: 0.3 degrees up."""
    short(14)
    _site(conn)
    now = dt.datetime(2026, 8, 5, tzinfo=UTC)
    (e,) = (e for e in _of(_told(conn, now), EventType.ECLIPSE) if e.body == "sun")
    assert e.eclipse is not None
    assert e.eclipse.maximum_visible is True


def test_the_face_is_the_one_seen_from_the_site(conn):
    """The Moon overhead is nearer than from the Earth's centre."""
    home = _home(conn)
    at = _saturn().vanishes.at
    there, centre = (globe.globes("moon", [at], p)[0] for p in (home.place, None))
    face = home.face("moon", at)
    assert face.diameter_arcsec == there.diameter_arcsec > centre.diameter_arcsec
    # four days old
    assert face.lit_pct == pytest.approx(there.lit_fraction * 100)
    assert 20 < face.lit_pct < 35


def test_what_a_kind_says_of_low_wins_over_the_altitude(conn, monkeypatch):
    """Of two bodies the lower one decides, and the event's altitude is the first's."""
    home = _home(conn)
    night = _saturn().vanishes.at
    monkeypatch.setattr(sky_events, "_best_of", lambda *_: (night, True))
    _, e = next(sky_events._met(home, JANUARY, []))
    assert e.meeting is not None
    assert e.id.startswith(f"meeting-{e.body}-{e.meeting.other}-2025")
    assert (e.low, e.everyday) == (True, True)
    monkeypatch.setattr(sky_events, "_best_of", lambda *_: (night, False))
    home = dataclasses.replace(home, lowest_deg=80)
    assert next(sky_events._met(home, JANUARY, []))[1].low is False


def test_a_shadow_is_never_low_and_brings_its_moon(conn):
    """2 January 2027: Io itself crosses Jupiter with its shadow. It is told only while Jupiter can
    be shot."""
    home = _home(conn, lowest=89)
    start = dt.datetime(2027, 1, 2, tzinfo=UTC)
    shadow = next(s for s in jovian.shadows(start, start + dt.timedelta(days=1)) if s.moon == "io")
    _, e = sky_events._cast(home, [shadow], (shadow.enters, shadow.leaves))
    assert e.low is False
    assert {m.key for m in e.moments} == {
        "shadow_enters", "shadow_leaves", "moon_enters", "moon_leaves",
    }  # fmt: skip


def test_an_occultation_nobody_sees_does_not_hide_the_next(conn, monkeypatch):
    """The first is under the horizon, the second a hair over it."""
    home = _home(conn)

    def at(altitude):
        o = _saturn()
        return dataclasses.replace(
            o,
            vanishes=dataclasses.replace(o.vanishes, altitude_deg=altitude),
            returns=dataclasses.replace(o.returns, altitude_deg=altitude),
        )

    rows = [at(-1.0), at(0.5)]
    monkeypatch.setattr(meetings, "occultations", lambda *_: rows)
    ((o, (_, e)),) = sky_events._hidden(home, JANUARY)
    assert o is rows[1]
    assert e.id.startswith("occultation-saturn-2025")


def test_only_the_meeting_of_the_hidden_planet_is_left_out(conn):
    """The others of those days stay, before and after it, even within hours of it."""
    home = _home(conn)
    hidden = _saturn()

    def told(occultations):
        return [(at, e.body, e.meeting.other)
                for at, e in sky_events._met(home, JANUARY, occultations) if e.meeting]  # fmt: skip

    every = told([])
    assert ("moon", "saturn") in [r[1:] for r in every]
    # as if Saturn were hidden while the Moon passes by Venus
    (venus,) = (r for r in every if r[1:] == ("moon", "venus"))
    early = dataclasses.replace(hidden, vanishes=dataclasses.replace(hidden.vanishes, at=venus[0]))
    assert venus in told([early])
    assert told([hidden]) == [r for r in every if r[1:] != ("moon", "saturn")]
    assert max(r[0] for r in every) > hidden.returns.at + dt.timedelta(days=1)


def test_the_best_moment_is_the_nearest_that_can_be_shot_or_the_highest_that_is_seen(
    conn, monkeypatch
):
    """Venus and Saturn of 7 May 2027 drift apart by minutes of arc: which samples can be shot is
    set by hand."""
    home = _home(conn)
    (m,) = (m for m in meetings.meetings(SPRING, SPRING + dt.timedelta(days=8), 5)
            if (m.first, m.second) == ("venus", "saturn"))  # fmt: skip
    span = (m.at - dt.timedelta(hours=12), m.at + dt.timedelta(hours=12))
    base = body_sky.samples("venus", home.site, 30, {}, span)
    none = np.full(len(base.instants), -1.0)

    def best(**arrays):
        """`first`, `second`: {array: {sample: value}} over the empty ones."""
        made = []
        for who in ("first", "second"):
            row = {"margin": none.copy(), "seen": none.copy(), "altitude": none.copy()}
            for name, values in arrays[who].items():
                for i, v in values.items():
                    row[name][i] = v
            made.append(dataclasses.replace(base, sun=none - 20, **row))
        rows = iter(made)
        monkeypatch.setattr(body_sky, "samples", lambda *_: next(rows))
        found = sky_events._best_of(home, m)
        return found and (base.instants.index(found[0]), found[1])

    half = {10: 0.5, 20: 0.5}
    assert best(first={"margin": half}, second={"margin": {20: 0.5}}) == (20, False)
    assert best(first={"margin": {10: 0.5}}, second={"margin": {10: 0.5, 20: 0.5}}) == (10, False)
    up = {"seen": {10: 1.0, 20: 1.0, 30: 1.0}, "altitude": {10: 5.0, 20: 9.0, 30: 7.0}}
    assert best(first=up, second=up) == (20, True)
    assert best(first=up, second={}) is None
    assert best(first={}, second=up) is None


def test_jupiters_shadows_are_looked_for_as_long_as_the_list_says(conn, short):
    """From the Monday of the week before, two weeks more than the days asked."""
    short(0, 7)
    _site(conn)
    shadows = _of(_told(conn), EventType.SHADOW)
    assert "2027-01-08" < max(e.at for e in shadows) < "2027-01-11T02"


def test_the_day_starts_at_midnight_whatever_the_hour(conn, short):
    _site(conn)
    out = _told(conn, dt.datetime(2026, 12, 29, 18, 47, 12, 345678, tzinfo=UTC))
    assert out.satellites_until == "2027-01-12T00:00:00.000Z"
    assert sky_events._day(NOW.replace(minute=5, microsecond=9)) == NOW.replace(hour=0)


def test_a_site_taken_away_takes_what_was_left_of_its_events(conn, short):
    _site(conn)
    _told(conn)
    conn.execute("DELETE FROM sky_events_written WHERE part = 'sky'")
    assert sky_events.step(conn, None, NOW) is True
    assert conn.execute("SELECT count(*) FROM sky_events_written").fetchone()[0] == 0


@pytest.mark.parametrize(("at", "clouds"), [("09:00", 40), ("09:30", 40), ("09:31", None)])
def test_the_clouds_are_of_the_sites_night_and_of_its_nearest_hour(conn, short, at, clouds):
    """Sydney, eight in the evening of 2 January: in UTC it is still the night before. The forecast
    ends at that hour."""
    _site(conn, latitude=-33.9, longitude=151.2, timezone="Australia/Sydney")
    _told(conn)
    conn.execute(
        "INSERT INTO sky_events(id, part, at, event_json) VALUES ('x', 'sky', ?, '{}')",
        (f"2027-01-02T{at}:00.000Z",),
    )
    hours = [{"at": f"2027-01-02T{h}:00:00+11:00", "cloud_total_pct": 40} for h in (18, 19, 20)]
    conn.execute(
        "INSERT INTO weather_view(site_id, night_date, model, fetched_at, hours_json,"
        " summary_json) VALUES (1, '2027-01-02', ?, 'x', ?, '{}')",
        (config.read(conn).weather_model, json.dumps(hours)),
    )
    sky_events.step(conn, home_site(conn), NOW)
    assert conn.execute("SELECT cloud_pct FROM sky_events WHERE id = 'x'").fetchone()[0] == clouds
