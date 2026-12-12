"""Le parti piccole delle risposte del piano (notte-col-plugin.md par. 6, piano-della-notte.md):
avvisi del plugin, estremi della notte, righe, giorno valido, tendina dei setup."""

import datetime as dt
from types import SimpleNamespace

from astrolog.api import night_plan as api_night_plan
from astrolog.api import night_setup as api_night_setup
from astrolog.db.connect import connect
from astrolog.spine import night_answer, night_view
from astrolog.spine.night_frame import Edge
from astrolog.spine.night_setup import EndEvent, StartEvent
from astrolog.spine.night_sky import Line
from astrolog.vocab.filters import moon_band
from night_bench import M31, progetto, setup

UTC = dt.UTC
SERA = dt.datetime(2026, 12, 12, 17, 30, tzinfo=UTC)
ALBA = dt.datetime(2026, 12, 13, 5, 10, tzinfo=UTC)
L = Line("l", "L", moon_band("L"), 300.0, 2, 3600.0, 0.0, 3600.0)


def _notte(avvio: Edge | None, fine: Edge | None, mancano: bool = False) -> SimpleNamespace:
    frame = SimpleNamespace(start=avvio, end=fine)
    return SimpleNamespace(
        sky=SimpleNamespace(frame=frame), timing=SimpleNamespace(missing=mancano)
    )


def test_a_descended_edge_and_missing_times_are_warned_in_plain_words():
    avvio = Edge(StartEvent.ASTRONOMICAL, StartEvent.ASTRONOMICAL, SERA, SERA, 0)
    fine = Edge(EndEvent.ASTRONOMICAL, EndEvent.NAUTICAL, ALBA, ALBA, 0)
    avvisi = night_answer._warnings(_notte(avvio, fine, mancano=True), [], [], None)
    assert avvisi == [
        "L'evento di fine non c'e' stanotte: si usa il successivo.",
        "Mancano dei tempi del setup in Impostazioni: nel piano valgono zero.",
    ]


def test_a_night_without_dark_says_only_that():
    avvisi = night_answer._warnings(_notte(None, None, mancano=True), [], [1], None)
    assert avvisi == ["Nessun buio stanotte: niente piano."]


def test_the_plugin_edge_is_utc_with_the_event_used_and_a_slid_start_wins():
    fine = Edge(EndEvent.ASTRONOMICAL, EndEvent.NAUTICAL, ALBA, ALBA, -10)
    assert night_answer._plugin_edge(fine, None) == {
        "ora_utc": "2026-12-13T05:10:00.000Z",
        "evento": "nautical",
        "scarto_min": -10,
    }
    assert night_answer._plugin_edge(fine, SERA)["ora_utc"] == "2026-12-12T17:30:00.000Z"
    assert night_answer._plugin_edge(None, SERA) is None


def test_a_plugin_row_names_its_filter_only_with_a_wheel():
    assert night_answer._plugin_row(L, 4, True) == {
        "posa_s": 300.0,
        "binning": 2,
        "pose_per_giro": 4,
        "filtro": "L",
    }
    assert "filtro" not in night_answer._plugin_row(L, 4, False)


def test_a_page_row_carries_key_name_exposure_binning_and_rounds():
    assert night_view._row(L, 3) == {
        "filter_key": "l",
        "filter": "L",
        "exposure_s": 300.0,
        "binning": 2,
        "per_round": 3,
    }


def test_a_night_id_is_a_real_day_written_whole():
    assert api_night_plan._is_date("2026-12-12")
    assert not api_night_plan._is_date("2026-02-30")
    assert not api_night_plan._is_date("20261212")


def test_the_dropdown_lists_setups_with_open_projects_and_their_sub_line(db_path):
    conn = connect(db_path)
    rig, key = setup(conn)
    progetto(conn, key, M31)
    (riga,) = api_night_setup.setups(conn)
    assert riga.id == rig
    assert riga.sub_line == api_night_setup.night_setup.sub_line(riga.colour, riga.wheel_slots)
    conn.close()
