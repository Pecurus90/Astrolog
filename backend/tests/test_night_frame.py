"""Avvio e fine della notte del piano (notte-col-plugin.md par. 5): evento + scarto per setup, con
la discesa all'evento che esiste; quale notte si pianifica."""

import datetime as dt
from zoneinfo import ZoneInfo

from astrolog.site_of import Site
from astrolog.spine import night_frame
from astrolog.spine.night_setup import EndEvent, NightSetup, StartEvent

ROMA = ZoneInfo("Europe/Rome")
CASA = Site(1, "Casa", 45.5455, 11.5354, "Europe/Rome", None)
BERLINO = Site(2, "Berlino", 52.52, 13.40, "Europe/Berlin", None)
OSLO = Site(3, "Oslo", 59.91, 10.75, "Europe/Oslo", None)
TROMSO = Site(4, "Tromso", 69.65, 18.96, "Europe/Oslo", None)


def _ora(t: dt.datetime | None) -> str | None:
    return None if t is None else t.astimezone(ROMA).strftime("%H:%M")


def test_without_written_events_the_night_runs_from_civil_dusk_to_civil_dawn():
    f = night_frame.frame(CASA, "2026-12-12", NightSetup())
    assert (f.start.event, f.end.event) == (StartEvent.CIVIL, EndEvent.CIVIL)
    assert f.start.asked == StartEvent.CIVIL
    # fine del civile ~17:10, inizio del civile al mattino ~07:10 (dicembre, 45.5 N)
    assert "16:55" < _ora(f.start.at) < "17:25"
    assert "06:55" < _ora(f.end.at) < "07:25"


def test_the_offset_moves_the_event():
    base = night_frame.frame(CASA, "2026-12-12", NightSetup())
    ns = NightSetup(
        start_event=StartEvent.ASTRONOMICAL,
        start_offset_min=15,
        end_event=EndEvent.ASTRONOMICAL,
        end_offset_min=-10,
    )
    f = night_frame.frame(CASA, "2026-12-12", ns)
    assert f.start.at - f.start.event_at == dt.timedelta(minutes=15)
    assert f.end.event_at - f.end.at == dt.timedelta(minutes=10)
    assert f.start.at > base.start.at


def test_a_missing_event_descends_to_the_one_that_exists():
    """Berlino a giugno: niente buio astronomico, si scende al nautico, detto."""
    ns = NightSetup(
        start_event=StartEvent.ASTRONOMICAL,
        start_offset_min=0,
        end_event=EndEvent.ASTRONOMICAL,
        end_offset_min=0,
    )
    f = night_frame.frame(BERLINO, "2026-06-21", ns)
    assert (f.start.asked, f.start.event) == (StartEvent.ASTRONOMICAL, StartEvent.NAUTICAL)
    assert (f.end.asked, f.end.event) == (EndEvent.ASTRONOMICAL, EndEvent.NAUTICAL)


def test_two_steps_down_at_oslo():
    ns = NightSetup(
        start_event=StartEvent.ASTRONOMICAL,
        start_offset_min=0,
        end_event=EndEvent.ASTRONOMICAL,
        end_offset_min=0,
    )
    f = night_frame.frame(OSLO, "2026-06-21", ns)
    assert (f.start.event, f.end.event) == (StartEvent.CIVIL, EndEvent.CIVIL)


def test_midnight_sun_has_no_night_and_says_when_dark_returns():
    f = night_frame.frame(TROMSO, "2026-06-21", NightSetup())
    assert f.start is None
    assert f.end is None
    assert f.dark_returns is not None
    assert f.dark_returns > "2026-06-21"


def test_without_any_event_the_night_runs_edge_to_edge_of_its_window_in_the_site_s_zone():
    """Tromso a fine dicembre: il Sole non sorge, niente tramonto ne' levata; fuso del sito."""
    ns = NightSetup(
        start_event=StartEvent.SUNSET,
        start_offset_min=0,
        end_event=EndEvent.SUNRISE,
        end_offset_min=0,
    )
    f = night_frame.frame(TROMSO, "2026-12-21", ns)
    assert (f.start.event, f.end.event) == (None, None)
    assert f.start.at == f.window_start
    assert f.end.at == f.window_start + dt.timedelta(hours=f.hours)
    assert len(f.bands) > 2
    assert f.bands[0].starts_at.utcoffset() == dt.timedelta(hours=1)  # Europe/Oslo, inverno


def test_tonight_is_the_night_of_now_until_its_end():
    sera = dt.datetime(2026, 12, 12, 21, 0, tzinfo=ROMA)
    assert night_frame.night_of(CASA, sera, NightSetup()) == "2026-12-12"
    notte = dt.datetime(2026, 12, 13, 3, 0, tzinfo=ROMA)
    assert night_frame.night_of(CASA, notte, NightSetup()) == "2026-12-12"


def test_after_its_end_tonight_is_the_next_night():
    mattina = dt.datetime(2026, 12, 13, 9, 0, tzinfo=ROMA)
    assert night_frame.night_of(CASA, mattina, NightSetup()) == "2026-12-13"
