"""The Sun's card of the Dashboard (sole.md): its words, its days, its nights, and when the round
rewrites it."""

import datetime as dt
import json
import zoneinfo
from dataclasses import replace

import pytest

from astrolog import solar_activity
from astrolog.api import app, planner_globes, sun_card
from astrolog.api.models_sun import AuroraChance, KpLevel, SolarActivity, SunCard
from astrolog.db.connect import connect
from astrolog.ephemeris import globe
from astrolog.site_of import home_site
from astrolog.solar_activity import Source

pytestmark = pytest.mark.usefixtures("offline")
NOW = dt.datetime(2026, 12, 30, 10, 55, tzinfo=dt.UTC)
URL = "/api/v1/sun/activity"
HOUR = dt.timedelta(hours=1)
VICENZA = (45.5455, 11.5354, "Europe/Rome")
TROMSO = (69.65, 18.96, "Europe/Oslo")


def _region(number: int, spots: int, area: int = 30, day: str = "2026-12-29", **said) -> dict:
    """A region as kept."""
    return {
        "day": day, "number": number, "spots": spots, "area": area, "complex": False, "new": False,
        "latitude": 7.0, "longitude": 156.0,
    } | said  # fmt: skip


def _day(day: str, wolf: int | None) -> dict:
    return {"day": day, "flux": 111, "wolf": wolf}


def _kps(first: str, *values: float) -> dict[str, float]:
    """Kp every three hours from an instant."""
    start = dt.datetime.fromisoformat(first).replace(tzinfo=dt.UTC)
    step = dt.timedelta(hours=3)
    return {sun_card.iso_z(start + i * step): kp for i, kp in enumerate(values)}


def _kept(**said) -> dict:
    """Everything arrived ten minutes ago, unless said otherwise."""
    found = {
        "days": [_day("2026-12-28", 72), _day("2026-12-29", 33)],
        "regions": [_region(4597, 6), _region(4600, 7, 90)],
        "flares": [{"class": "C3.7", "at": "2026-12-30T02:17:00.000Z"}],
        "watching": "2026-12-30T10:48:00.000Z",
        "kp": _kps("2026-12-29T00:00", *[2.33] * 32),
    } | said
    return {Source(k): (v, "2026-12-30T10:45:00.000Z") for k, v in found.items() if v is not None}


@pytest.fixture
def site(client_vuoto, db_path):
    """The home site, that can be moved elsewhere."""
    latitude, longitude, _ = VICENZA
    body = {"name": "Vicenza", "latitude": latitude, "longitude": longitude, "is_default": True}
    made = client_vuoto.post("/api/v1/sites", json=body)
    assert made.status_code == 201, made.text
    conn = connect(db_path)
    found = home_site(conn)
    conn.close()
    assert found is not None
    return found


def _card(site, kept=None, now=NOW, where=VICENZA) -> SunCard:
    """The card of these data from a place."""
    latitude, longitude, zone = where
    there = replace(site, latitude=latitude, longitude=longitude, timezone=zone)
    return sun_card.card_of(kept or _kept(), now, there, zoneinfo.ZoneInfo(zone))


@pytest.mark.parametrize(
    ("classes", "word"),
    [
        ([], SolarActivity.VERY_LOW),
        (["B9.9", "A1.0"], SolarActivity.VERY_LOW),
        (["C1.0", "B2.0"], SolarActivity.LOW),
        (["M1.0"], SolarActivity.MODERATE),
        (["M4.9"] * 4 + ["C9.0"], SolarActivity.MODERATE),
        (["M1.0"] * 5, SolarActivity.HIGH),
        (["M5.0"], SolarActivity.HIGH),
        (["X1.0"] + ["M6.0"] * 3, SolarActivity.HIGH),
        (["X1.0"] + ["M5.0"] * 4, SolarActivity.VERY_HIGH),
    ],
)
def test_the_word_for_the_activity_is_noaa_s(classes, word):
    assert sun_card.activity_of(classes) == word


@pytest.mark.parametrize(
    ("kp", "whole", "level"),
    [
        (0, 0, KpLevel.QUIET),
        (3.33, 3, KpLevel.QUIET),
        (3.67, 4, KpLevel.ACTIVE),
        (4.33, 4, KpLevel.ACTIVE),
        (4.67, 5, KpLevel.STORM),
        (8.33, 8, KpLevel.STORM),
        (8.67, 8, KpLevel.STORM),  # 9 minus is still a G4
        (9, 9, KpLevel.STORM),
    ],
)
def test_a_kp_is_said_by_its_whole_number(kp, whole, level):
    assert (sun_card.whole_kp(kp), sun_card.kp_level(kp)) == (whole, level)


def test_the_spots_are_those_counted_and_the_number_noaa_s(site):
    day = _card(site).day
    assert day is not None
    assert day.model_dump() == {
        "day": "2026-12-29", "spots": 13, "groups": 2, "wolf": 33, "flux": 111
    }  # fmt: skip


def test_regions_late_do_not_pass_for_a_clean_sun(site):
    """The day before is told, whose two files agree; when none does, only the number is."""
    before = [_region(n, 2, day="2026-12-28") for n in range(6)]
    day = _card(site, _kept(regions=before)).day
    assert day is not None
    assert (day.day, day.spots, day.groups, day.wolf) == ("2026-12-28", 12, 6, 72)
    for regions in ([], None):
        card = _card(site, _kept(regions=regions))
        assert card.day is not None
        assert (card.day.day, card.day.spots, card.day.groups) == ("2026-12-29", None, None)
        assert (card.day.wolf, card.regions) == (33, [])
    alone = _card(site, _kept(days=[_day("2026-12-29", 33)], regions=[])).day
    assert alone is not None
    assert (alone.day, alone.wolf) == ("2026-12-29", 33)


def test_a_day_without_spots_is_zero(site):
    day = _card(site, _kept(days=[_day("2026-12-29", 0)], regions=[])).day
    assert day is not None
    assert (day.spots, day.groups, day.wolf) == (0, 0, 0)


def test_the_three_largest_regions_and_their_order_never_changes(site):
    regions = [_region(1, 1, 30), _region(2, 4, 30), _region(3, 1, 90), _region(4, 1, 30)]
    kept = _kept(days=[_day("2026-12-29", 47)], regions=regions)
    assert [r.number for r in _card(site, kept).regions] == [3, 2, 4]
    first = _region(9, 5, complex=True, new=True)
    (seen,) = _card(site, _kept(days=[_day("2026-12-29", 15)], regions=[first])).regions
    assert seen.model_dump() == {
        "number": 9, "spots": 5, "is_complex": True, "is_new": True, "latitude": 7.0,
        "longitude": 156.0,
    }  # fmt: skip


def test_the_strongest_flare_of_the_last_day(site):
    flares = [
        {"class": "X1.0", "at": "2026-12-29T10:54:00.000Z"},  # a minute too old
        {"class": "C9.9", "at": "2026-12-29T10:55:00.000Z"},
        {"class": "M1.2", "at": "2026-12-30T03:00:00.000Z"},
        {"class": "C2.0", "at": "2026-12-30T04:00:00.000Z"},
    ]
    card = _card(site, _kept(flares=flares))
    assert card.flare is not None
    assert (card.flare.flare_class, card.flare.at) == ("M1.2", "2026-12-30T04:00:00+01:00")
    assert card.flare_activity == SolarActivity.MODERATE
    quiet = _card(site, _kept(flares=[]))
    assert (quiet.flare, quiet.flare_activity) == (None, SolarActivity.VERY_LOW)


@pytest.mark.parametrize(
    "said",
    [{"watching": "2026-12-30T07:54:59.000Z"}, {"watching": None}, {"flares": None}],
)
def test_without_a_satellite_looking_no_word_is_said(site, said):
    card = _card(site, _kept(**said))
    assert (card.flare_activity, card.flare) == (None, None)


def test_a_flares_file_no_longer_arriving_is_no_word_either(site):
    kept = _kept() | {Source.FLARES: ([], "2026-12-30T07:54:59.000Z")}
    card = _card(site, kept)
    assert card.flare_activity is None
    assert card.stale_since == "2026-12-30T08:54:59+01:00"
    assert _card(site).stale_since is None
    kept[Source.FLARES] = ([], "2026-12-30T07:55:00.000Z")
    card = _card(site, kept)
    assert (card.stale_since, card.flare_activity) == (None, SolarActivity.VERY_LOW)


@pytest.mark.parametrize(
    ("where", "first", "nights"),
    [
        # December: dark from six in the evening to seven
        (VICENZA, "2026-12-29T22:00:00+01:00", "NNN---NN"),
        ((-36.8485, 174.7633, "Pacific/Auckland"), "2026-12-29T22:00:00+13:00", "NNN-----"),
        ((34.0, -118.0, "America/Los_Angeles"), "2026-12-29T22:00:00-08:00", "NNN---NN"),
        # a quarter of an hour in the zone
        ((27.7, 85.3, "Asia/Kathmandu"), "2026-12-29T23:45:00+05:45", "NNN---NN"),
        ((-77.8, 166.7, "Antarctica/McMurdo"), "2026-12-29T22:00:00+13:00", "--------"),
    ],
)
def test_the_kp_covers_three_of_the_site_s_days(site, where, first, nights):
    card = _card(site, where=where)
    assert card.days == ["2026-12-30", "2026-12-31", "2027-01-01"]
    assert len(card.slots) == 24
    assert card.slots[0].starts_at == first
    assert "".join("N" if s.night else "-" for s in card.slots[:8]) == nights


def test_a_slot_nobody_foresaw_stays_empty_in_its_place(site):
    card = _card(site, _kept(kp=_kps("2026-12-30T00:00", 4.67, 3.33)))
    said = [(s.kp, s.kp_level) for s in card.slots[:4]]
    assert said == [
        (None, None), (5, KpLevel.STORM), (3, KpLevel.QUIET), (None, None)
    ]  # fmt: skip
    assert (card.kp_now, card.aurora) == (None, None)
    without = _card(site, _kept(kp=None))
    assert (without.slots, without.kp_now, without.aurora) == ([], None, None)


def test_the_kp_now_is_the_one_of_the_running_three_hours(site):
    kept = _kept(kp=_kps("2026-12-30T06:00", 1, 4.33, 7))
    now = _card(site, kept).kp_now
    assert now is not None
    assert (now.kp, now.kp_level) == (4, KpLevel.ACTIVE)
    late = _card(site, kept, now=NOW.replace(hour=12, minute=0)).kp_now
    assert late is not None
    assert late.kp == 7


def _aurora(site, kp, where=VICENZA, now=NOW):
    """The aurora with these Kp from the slot running now."""
    found = _card(site, _kept(kp=_kps("2026-12-30T09:00", *kp)), now, where).aurora
    assert found is not None
    return found


def test_the_aurora_wants_the_kp_of_the_site_in_a_night(site):
    # 9, 12 by day; 15 and 18 UTC in the dark
    seen = _aurora(site, [2, 2, 3, 8])
    assert (seen.chance, seen.needs_kp, seen.kp) == (AuroraChance.POSSIBLE, 8, 8)
    assert seen.night == "2026-12-30"
    by_day = _aurora(site, [9, 9, 3, 7.33])
    assert (by_day.chance, by_day.kp, by_day.night) == (AuroraChance.UNLIKELY, 7, None)
    after_midnight = _aurora(site, [2, 2, 2, 2, 2, 8])
    assert after_midnight.night == "2026-12-30"  # the night is the one it began in


def test_the_aurora_from_other_places(site):
    north = _aurora(site, [2] * 4, TROMSO)
    assert (north.chance, north.needs_kp) == (AuroraChance.POSSIBLE, 0)
    summer = _aurora(site, [9] * 8, (-77.8, 166.7, "Antarctica/McMurdo"))
    assert (summer.chance, summer.kp, summer.night) == (AuroraChance.NO_NIGHT, None, None)
    tropics = _aurora(site, [9] * 8, (1.3, 103.8, "Asia/Singapore"))
    assert (tropics.chance, tropics.needs_kp) == (AuroraChance.NEVER, None)


def test_a_night_gone_by_is_not_told(site):
    kp = [9, 1, 1, 1, 1, 1, 1, 1]
    found = _card(site, _kept(kp=_kps("2026-12-30T03:00", *kp))).aurora
    assert found is not None
    assert (found.chance, found.kp) == (AuroraChance.UNLIKELY, 1)
    running = _card(site, _kept(kp=_kps("2026-12-30T03:00", *kp)), NOW.replace(hour=5)).aurora
    assert running is not None
    assert running.chance == AuroraChance.POSSIBLE


def test_the_sun_rises_and_sets_today(site):
    sky = _card(site).sky
    # USNO, aa.usno.navy.mil, Vicenza on 30/12/2026: 6:54 and 15:39 UTC
    for said, usno in ((sky.rises_at, "07:54"), (sky.sets_at, "16:39")):
        assert said is not None and said.endswith("+01:00")
        published = dt.datetime.fromisoformat(f"2026-12-30T{usno}:00+01:00")
        assert abs(dt.datetime.fromisoformat(said) - published) < dt.timedelta(seconds=45)
    assert sky.always is None
    dark = _card(site, where=TROMSO).sky
    assert (dark.rises_at, dark.sets_at, dark.always) == (None, None, "down")
    south = _card(site, where=(-77.8, 166.7, "Antarctica/McMurdo")).sky
    assert (south.rises_at, south.sets_at, south.always) == (None, None, "up")


def test_the_sun_of_a_day_that_never_gets_dark(site):
    there = replace(site, latitude=61.22, longitude=-149.9)
    sky = sun_card.in_sky(dt.date(2027, 6, 21), there, zoneinfo.ZoneInfo("America/Anchorage"))
    # USNO, aa.usno.navy.mil, Anchorage on 21/6/2027: 4:20 and 23:43, twilight all night
    for said, usno in ((sky.rises_at, "04:20"), (sky.sets_at, "23:43")):
        assert said is not None and said.endswith("-08:00")
        published = dt.datetime.fromisoformat(f"2027-06-21T{usno}:00-08:00")
        assert abs(dt.datetime.fromisoformat(said) - published) < dt.timedelta(seconds=45)


def test_the_day_the_midnight_sun_begins_it_only_rises(site):
    there = replace(site, latitude=TROMSO[0], longitude=TROMSO[1])
    sky = sun_card.in_sky(dt.date(2027, 5, 17), there, zoneinfo.ZoneInfo(TROMSO[2]))
    assert sky.rises_at is not None
    assert (sky.sets_at, sky.always) == (None, None)


@pytest.fixture
def conn(db_path):
    c = connect(db_path)
    yield c
    c.close()


@pytest.fixture
def noaa(monkeypatch):
    """The files arrived, or not: what `step` answers and what is kept."""

    class Found:
        arrived = False
        kept = _kept()

    monkeypatch.setattr(solar_activity, "step", lambda conn, now: Found.arrived)
    monkeypatch.setattr(solar_activity, "kept", lambda conn: Found.kept)
    return Found


def test_the_card_is_written_once_an_hour_and_when_data_arrive(site, conn, noaa):
    assert sun_card.read_card(conn) is None
    assert sun_card.step(conn, site, NOW) is True
    card = sun_card.read_card(conn)
    assert card == _card(site)
    assert sun_card.step(conn, site, NOW + HOUR - dt.timedelta(seconds=1)) is False
    noaa.arrived = True
    assert sun_card.step(conn, site, NOW + dt.timedelta(minutes=1)) is True
    noaa.arrived = False
    assert sun_card.step(conn, site, NOW + HOUR) is False
    assert sun_card.step(conn, site, NOW + HOUR + dt.timedelta(minutes=1)) is True
    assert conn.execute("SELECT COUNT(*) FROM sun_card").fetchone()[0] == 1


def test_a_new_day_at_the_site_has_its_card_at_once(site, conn, noaa):
    evening = NOW.replace(hour=22, minute=50)
    assert sun_card.step(conn, site, evening) is True
    assert sun_card.step(conn, site, evening + dt.timedelta(minutes=9)) is False
    assert sun_card.step(conn, site, evening + dt.timedelta(minutes=10)) is True
    card = sun_card.read_card(conn)
    assert card is not None and card.days[0] == "2026-12-31"


def test_a_site_that_moved_has_no_card_until_the_round(site, conn, noaa):
    sun_card.step(conn, site, NOW)
    conn.execute("UPDATE sites SET latitude = 69.65, longitude = 18.96")
    assert sun_card.read_card(conn) is None
    moved = home_site(conn)
    assert sun_card.step(conn, moved, NOW + dt.timedelta(minutes=1)) is True
    card = sun_card.read_card(conn)
    assert card is not None and card.aurora is not None and card.aurora.needs_kp == 0


def test_no_card_without_data_a_site_or_its_zone(site, conn, noaa):
    assert sun_card.step(conn, None, NOW) is False
    assert sun_card.step(conn, replace(site, timezone=None), NOW) is False
    assert sun_card.step(conn, replace(site, timezone="Marte/Olimpo"), NOW) is False
    noaa.kept = {}
    assert sun_card.step(conn, site, NOW) is False
    assert sun_card.read_card(conn) is None


def test_the_route_reads_what_was_written(client_vuoto, site, conn, noaa):
    assert client_vuoto.get(URL).json() == {"status": None, "card": None}
    sun_card.step(conn, site, NOW)
    conn.commit()
    said = client_vuoto.get(URL).json()["card"]
    assert said == json.loads(_card(site).model_dump_json())


def test_the_round_writes_the_card_and_a_fall_does_not_stop_it(site, conn, noaa, monkeypatch):
    app._sun_step(conn, site)
    conn.rollback()
    assert sun_card.read_card(conn) is not None
    monkeypatch.setattr(sun_card, "step", lambda *_: 1 / 0)
    app._sun_step(conn, site)


def test_the_regions_on_the_disc_where_noaa_draws_them(site):
    """At midnight of the 29th NOAA gives 4600 at 7 north 32 east and 4597 at 10 south 3 west."""
    at = dt.datetime(2026, 12, 30, tzinfo=dt.UTC)
    face = globe.globes("sun", [at])[0]
    regions = [
        _region(4600, 6, 90),
        _region(4597, 6, 60, latitude=-10.0, longitude=191.0),
        _region(4594, 1, 30, latitude=13.0, longitude=290.0),  # gone behind the west limb
    ]
    card = _card(site, _kept(days=[_day("2026-12-29", 43)], regions=regions))
    marks = planner_globes._marks(face, card)
    assert [m.number for m in marks] == [4600, 4597]
    places = [
        globe.place_on_disc(face, m.west * face.diameter_arcsec / 2,
                            m.south * face.diameter_arcsec / 2)
        for m in marks
    ]  # fmt: skip
    assert places == [pytest.approx((7, 156)), pytest.approx((-10, -169))]
    # east on the left, north up; 191 is just past the middle
    assert marks[0].west == pytest.approx(-0.52, abs=0.02) and marks[0].south < 0
    assert marks[1].west == pytest.approx(0.06, abs=0.02) and marks[1].south > 0
    assert planner_globes._marks(face, None) == []
