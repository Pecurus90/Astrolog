"""Le parti piccole delle risposte del piano (notte-col-plugin.md par. 6, piano-della-notte.md):
avvisi del plugin, estremi della notte, righe, giorno valido, tendina dei setup."""

import datetime as dt
from dataclasses import replace
from types import SimpleNamespace

import pytest

from astrolog.api import night_plan as api_night_plan
from astrolog.api import night_setup as api_night_setup
from astrolog.db.connect import connect
from astrolog.spine import night_answer, night_view, unfiltered
from astrolog.spine.night_block import Band
from astrolog.spine.night_frame import Edge
from astrolog.spine.night_setup import EndEvent, StartEvent
from astrolog.spine.night_setup import write as write_night
from astrolog.spine.night_sky import FieldGap, Line
from astrolog.vocab.filters import moon_band
from group_bench import luogo
from night_bench import M31, M42, progetto, riga, setup

UTC = dt.UTC
SERA = dt.datetime(2026, 12, 12, 17, 30, tzinfo=UTC)
ALBA = dt.datetime(2026, 12, 13, 5, 10, tzinfo=UTC)
L = Line("l", "L", moon_band("L"), 300.0, 2, 3600.0, 0.0, 3600.0)


def _notte(avvio: Edge | None, fine: Edge | None, mancano: bool = False) -> SimpleNamespace:
    frame = SimpleNamespace(start=avvio, end=fine)
    return SimpleNamespace(
        sky=SimpleNamespace(frame=frame), timing=SimpleNamespace(missing=mancano), kind="deepsky"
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


def test_a_page_edge_says_the_event_used_or_none_at_the_window_s_edge():
    n = SimpleNamespace(sky=SimpleNamespace(frame=SimpleNamespace(window_start=SERA)))
    usato = Edge(EndEvent.ASTRONOMICAL, EndEvent.NAUTICAL, ALBA, ALBA, 0)
    bordo = Edge(EndEvent.ASTRONOMICAL, None, ALBA, ALBA, 0)
    assert night_answer._edge(n, usato, None)["event"] == "nautical"
    assert night_answer._edge(n, bordo, None)["event"] is None


@pytest.mark.parametrize(
    ("manca", "frase"),
    [
        ("pixel_size_um", "manca il pixel di QHY268M. Scrivilo"),
        ("width_px", "manca la risoluzione di QHY268M. Scrivila"),
        ("height_px", "manca la risoluzione di QHY268M. Scrivila"),
        ("focal_mm", "manca la focale del setup. Scrivila"),
        ("camera", "manca la camera del setup. Scrivila"),
        (None, "manca una misura del campo. Scrivila"),
    ],
)
def test_a_mosaic_planned_as_one_field_says_what_is_missing_once(manca, frase):
    def blocco(gap):
        return SimpleNamespace(cand=SimpleNamespace(name="NGC 7000", field_gap=gap))

    vuoto = FieldGap(manca, "QHY268M")
    avvisi = night_answer._mosaic_warnings([blocco(vuoto), blocco(vuoto), blocco(None)])
    assert avvisi == [f"Mosaico di NGC 7000 pianificato come campo unico: {frase} in Attrezzatura."]


def test_a_plugin_row_names_its_filter_only_with_a_wheel():
    assert night_answer._plugin_row(L, 4, True) == {
        "posa_s": 300.0,
        "binning": 2,
        "pose_per_giro": 4,
        "filtro": "L",
    }
    assert "filtro" not in night_answer._plugin_row(L, 4, False)


def test_only_the_first_band_starts_with_the_change():
    """L'inizio del blocco comprende il cambio; le fasce dopo si attaccano a quella prima."""
    mezzo, fine = SERA + dt.timedelta(hours=1), SERA + dt.timedelta(hours=2)
    p = SimpleNamespace(
        block=SimpleNamespace(kind="oggetto", project_id=7, start=SERA, end=fine),
        cand=SimpleNamespace(
            name="M 31",
            ra_deg=10.7,
            dec_deg=41.3,
            event=None,
            moving=None,
            visit=None,
            campaign=None,
            supernova=None,
            series=False,
        ),
        bands=[Band(SERA, mezzo, ((L, 1),)), Band(mezzo, fine, ((L, 2),))],
    )
    n = SimpleNamespace(sky=SimpleNamespace(frame=SimpleNamespace(window_start=SERA)))
    b = night_answer._plugin_block(n, p, dt.timedelta(minutes=6), True)
    assert [(f["inizio"], f["fine"]) for f in b["fasce"]] == [
        ("2026-12-12T17:24:00+00:00", "2026-12-12T18:30:00+00:00"),
        ("2026-12-12T18:30:00+00:00", "2026-12-12T19:30:00+00:00"),
    ]
    assert (b["inizio"], b["fine"], b["progetto_id"]) == (
        "2026-12-12T17:24:00+00:00",
        "2026-12-12T19:30:00+00:00",
        7,
    )


def test_without_a_wheel_the_same_exposure_and_binning_are_one_row():
    """Marco 13/12 col plugin: senza ruota N.I.N.A. riprende tutto col filtro montato."""
    r = replace(L, filter_key="r", filter_name="R")
    ha = replace(L, filter_key="ha", filter_name="Ha", exposure_s=600.0)
    bin1 = replace(L, filter_key="b", filter_name="B", binning=1)
    righe = ((L, 3), (ha, 1), (r, 2), (bin1, 4))
    senza = night_answer._plugin_rows(righe, False)
    assert [(x["posa_s"], x["binning"], x["pose_per_giro"]) for x in senza] == [
        (300.0, 2, 5),
        (600.0, 2, 1),
        (300.0, 1, 4),
    ]
    con = night_answer._plugin_rows(righe, True)
    assert [(x["filtro"], x["pose_per_giro"]) for x in con] == [
        ("L", 3),
        ("Ha", 1),
        ("R", 2),
        ("B", 4),
    ]


def test_a_page_row_carries_key_name_exposure_binning_and_rounds():
    assert night_view._row(L, 3) == {
        "filter_key": "l",
        "filter": "L",
        "passband": None,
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


def _stagioni(giorno: str, lat: float = 41.9, **tempi) -> SimpleNamespace:
    stagioni = dict.fromkeys(("winter", "spring", "summer", "autumn"), None)
    setup = SimpleNamespace(
        cool_s=None, warm_s=None, **{f"{k}_temp_c": v for k, v in stagioni.items()} | tempi
    )
    frame = SimpleNamespace(day=giorno)
    return SimpleNamespace(
        setup=setup, site=SimpleNamespace(latitude=lat), sky=SimpleNamespace(frame=frame)
    )


STAGIONI = {"winter_temp_c": -10.0, "spring_temp_c": -7.5, "summer_temp_c": -5.0}


def test_the_camera_temperature_is_the_setup_s_for_the_meteorological_season():
    def temperatura(giorno, lat=41.9):
        return night_answer._camera(_stagioni(giorno, lat, **STAGIONI), True)["temperatura_c"]

    # NOAA: winter December to February, the evening's date decides
    assert temperatura("2026-12-12") == -10.0
    assert temperatura("2027-02-28") == -10.0
    assert temperatura("2027-03-01") == -7.5
    assert temperatura("2027-08-31") == -5.0
    assert temperatura("2027-09-01") is None  # autumn not written: the profile's
    assert temperatura("2027-11-30") is None  # both digits of the month
    # south of the equator the seasons swap: July is winter
    assert temperatura("2027-07-10", lat=-33.9) == -10.0
    assert temperatura("2027-08-31", lat=-33.9) == -10.0
    assert temperatura("2027-09-01", lat=-33.9) == -7.5
    assert temperatura("2027-01-10", lat=-33.9) == -5.0
    # the equator, and just north of it, keep the north's seasons
    assert temperatura("2027-01-10", lat=0.0) == -10.0
    assert temperatura("2027-01-10", lat=0.5) == -10.0


def test_the_camera_cooling_is_null_only_for_a_camera_that_does_not_cool():
    scritti = _stagioni("2026-12-12")
    scritti.setup.cool_s, scritti.setup.warm_s = 541.0, 3660.0
    assert night_answer._camera(scritti, True) == {
        "temperatura_c": None,
        "raffreddamento_min": 10,  # whole minutes, rounded up
        "riscaldamento_min": 61,
    }
    vuoti = _stagioni("2026-12-12")
    assert night_answer._camera(vuoti, True) == {
        "temperatura_c": None,
        "raffreddamento_min": None,
        "riscaldamento_min": None,
    }
    assert night_answer._camera(scritti, False) is None
    assert night_answer._camera(scritti, None) is None  # not known: never a DSLR told to cool


def test_a_late_object_slides_the_start_and_rows_name_their_filter(
    client_vuoto, db_path, monkeypatch
):
    adesso = "2026-12-12T15:00:00.000Z"
    monkeypatch.setattr("astrolog.api.night_plan.now_iso", lambda: adesso)
    monkeypatch.setattr("astrolog.spine.night_plan.now_iso", lambda: adesso)
    conn = connect(db_path)
    conn.execute("INSERT INTO filters(name, passband, created_at) VALUES('L', 'L', 'ora')")
    luogo(conn)
    rig, key = setup(conn)
    tempi = {"cool_s": 600, "unpark_s": 60, "open_s": 0, "slew_s": 180, "focus_s": 180}
    tempi |= {"start_event": "astronomical", "start_offset_min": 0, "flat_on": True}
    tempi |= {"end_event": "astronomical", "end_offset_min": 0}
    write_night(conn, key, tempi)
    riga(conn, progetto(conn, key, M42, slug="m-42"), "l", 20)  # rises late in December
    piano = client_vuoto.post("/api/v1/stanotte/piano", json={"setup_id": rig}).json()
    conn.close()
    avvio = dt.datetime.fromisoformat(piano["notte"]["avvio"]["ora_utc"].replace("Z", "+00:00"))
    primo = dt.datetime.fromisoformat(piano["blocchi"][0]["inizio"])
    assert primo - avvio == dt.timedelta(minutes=11)  # cooling, unpark, opening
    assert piano["notte"]["fine"]["evento"] == "astronomical" and piano["flat"] is True
    assert all(r["filtro"] == "L" for f in piano["blocchi"][0]["fasce"] for r in f["righe"])


def test_the_camera_card_wins_over_the_column_and_says_not_known(db_path):
    conn = connect(db_path)
    conn.execute(
        "INSERT INTO declarations (entity_type, entity_key, field, value, created_at)"
        " VALUES ('instrument', 'camera|Cam S', 'camera_type', 'mono', 'ora')"
    )
    assert unfiltered.camera_card(conn, "Cam S", "camera_type", "color") == "mono"
    assert unfiltered.camera_type(conn, "Cam S", "color") == "mono"
    assert unfiltered.camera_card(conn, "Cam T", "cooled", 0) == 0  # no card: the column
    assert unfiltered.camera_type(conn, "Cam T", None) is None
    assert unfiltered.camera_card(conn, None, "cooled", 1) is None
    conn.close()
