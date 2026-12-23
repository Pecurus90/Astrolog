"""La finestra del sito, bordo basso e bordo alto: si importa la tabella dei punti, si toglie un
punto sbagliato e lo si rimette, si sceglie il margine; conta ovunque conta l'altezza
(planner.md, "L'orizzonte del sito").
"""

import dataclasses
import datetime as dt
import time

import numpy as np
import pytest

from astrolog.db import config
from astrolog.ephemeris.sun import Sky, night_bands, sky_spans
from astrolog.ephemeris.target import Night, Target, target_night
from astrolog.site_of import Site, home_site
from astrolog.spine import (
    catalog_sky,
    night_answer,
    night_block,
    night_frame,
    night_sky,
    project_ahead,
    site_horizon,
)
from astrolog.spine.night_flats import FlatMiss, SkyFlats
from astrolog.spine.night_setup import NightSetup
from astrolog.spine.project_sky import Nights, ask_of
from conftest import rows
from test_catalog_sky import LAT, LON, M31, NOTTE, _cielo, _minuti
from test_night_sky import CASA, _candidato
from test_planner_object import _scheda
from test_site_horizon import ESEMPIO, OGGI, _casa, _dicembre, _importa, _progetto
from test_sites import create

pytestmark = pytest.mark.usefixtures("offline")  # il sito nasce senza chiedere a nessuno

TERRAZZO = (
    b"azimut;altezza;bordo\n90;10;basso\n180;20;basso\n100;60;alto\n140;50;alto\n170;60;alto\n"
)
# una gronda a 45 gradi tutt'intorno: chi culmina alto ci passa dietro
GRONDA = b"0;45;alto\n120;45;alto\n240;45;alto\n"


def _tabella(client, sito, corpo=TERRAZZO, nome="terrazzo.csv"):
    return client.put(
        f"/api/v1/sites/{sito}/horizon/points",
        params={"name": nome},
        content=corpo,
        headers={"content-type": "text/plain"},
    )


def _togli(client, sito, az, bordo):
    return client.delete(
        f"/api/v1/sites/{sito}/horizon/point", params={"azimuth_deg": az, "edge": bordo}
    )


# -- le rotte -----------------------------------------------------------------------------------


def test_an_imported_table_reads_with_its_points_and_its_window(client_vuoto):
    sito = create(client_vuoto)["id"]

    r = _tabella(client_vuoto, sito)

    assert r.status_code == 200, r.text
    corpo = r.json()
    assert corpo["horizon_margin_deg"] == 2
    oriz = corpo["horizon"]
    assert oriz["file"] is None
    tab = oriz["table"]
    assert (tab["name"], tab["imported_day"]) == ("terrazzo.csv", "today")
    assert dt.datetime.fromisoformat(tab["imported_at"]).tzinfo is not None
    assert [(p["azimuth_deg"], p["altitude_deg"], p["edge"]) for p in tab["points"]] == [
        (90, 10, "low"), (100, 60, "high"), (140, 50, "high"), (170, 60, "high"), (180, 20, "low"),
    ]  # fmt: skip
    assert [p["removable"] for p in tab["points"]] == [False, True, True, True, False]
    assert (oriz["low_deg"][135], oriz["from_deg"][135]) == (15, 17)
    assert (oriz["high_deg"][140], oriz["to_deg"][140]) == (50, 48)
    assert (oriz["high_deg"][0], oriz["to_deg"][0]) == (None, None)


def test_file_and_table_live_together_and_leave_one_at_a_time(client_vuoto):
    sito = create(client_vuoto)["id"]
    _importa(client_vuoto, sito)
    oriz = _tabella(client_vuoto, sito).json()["horizon"]
    assert oriz["file"]["name"] == "Casa.hrz" and oriz["table"]["name"] == "terrazzo.csv"
    # il .hrz a 180 dice 30, la tabella 20: vince il piu' alto
    assert oriz["low_deg"][180] == 30

    solo_tabella = client_vuoto.delete(f"/api/v1/sites/{sito}/horizon").json()["horizon"]
    assert solo_tabella["file"] is None and solo_tabella["low_deg"][180] == 20
    _importa(client_vuoto, sito)
    solo_file = client_vuoto.delete(f"/api/v1/sites/{sito}/horizon/points").json()["horizon"]
    assert solo_file["table"] is None and solo_file["high_deg"] is None
    assert client_vuoto.delete(f"/api/v1/sites/{sito}/horizon").json()["horizon"] is None


def test_a_table_that_does_not_read_is_refused_and_the_old_one_stays(client_vuoto):
    sito = create(client_vuoto)["id"]
    _tabella(client_vuoto, sito)

    r = _tabella(client_vuoto, sito, ESEMPIO, "Casa.hrz")

    assert (r.status_code, r.json()["detail"]["code"]) == (422, "horizon_unreadable")
    oriz = client_vuoto.get("/api/v1/sites").json()["items"][0]["horizon"]
    assert oriz["table"]["name"] == "terrazzo.csv"


def test_an_excel_csv_with_an_accented_heading_reads(client_vuoto):
    """Il CSV semplice di Excel e' in cp1252: il segno del grado non e' UTF-8."""
    sito = create(client_vuoto)["id"]
    corpo = "Azimut (°);Altezza (°);Bordo\n90,5;10;basso\n180;20;basso\n".encode("cp1252")

    punti = _tabella(client_vuoto, sito, corpo).json()["horizon"]["table"]["points"]

    assert [p["azimuth_deg"] for p in punti] == [90.5, 180]


def test_a_table_too_big_is_refused(client_vuoto):
    sito = create(client_vuoto)["id"]
    r = _tabella(client_vuoto, sito, b"0;5;basso\n" * (site_horizon.MAX_BYTES // 10 + 1))
    assert (r.status_code, r.json()["detail"]["code"]) == (413, "too_large")


@pytest.mark.parametrize(
    "corpo",
    [b"1," * 100_000, "\n".join(f"{k / 100:.2f};5;b" for k in range(20_000)).encode()],
    ids=["una riga sola", "ventimila punti"],
)
def test_a_table_under_the_cap_never_holds_the_app(client_vuoto, corpo):
    """Il tempo cresce col file, non col suo quadrato: prima erano decine di secondi."""
    sito = create(client_vuoto)["id"]
    assert len(corpo) <= site_horizon.MAX_BYTES
    inizio = time.perf_counter()
    _tabella(client_vuoto, sito, corpo)
    client_vuoto.get("/api/v1/sites")
    assert time.perf_counter() - inizio < 5


def test_a_wrong_point_goes_and_comes_back(client_vuoto):
    sito = create(client_vuoto)["id"]
    prima = _tabella(client_vuoto, sito).json()["horizon"]

    dopo = _togli(client_vuoto, sito, 140, "high").json()["horizon"]
    assert len(dopo["table"]["points"]) == 4
    assert dopo["high_deg"][140] == 60

    r = client_vuoto.put(
        f"/api/v1/sites/{sito}/horizon/point",
        json={"azimuth_deg": 140, "altitude_deg": 50, "edge": "high"},
    )
    assert r.json()["horizon"] == prima


def test_a_point_put_twice_takes_the_place_of_the_first(client_vuoto):
    sito = create(client_vuoto)["id"]
    _tabella(client_vuoto, sito)
    oriz = client_vuoto.put(
        f"/api/v1/sites/{sito}/horizon/point",
        json={"azimuth_deg": 140, "altitude_deg": 55, "edge": "high"},
    ).json()["horizon"]
    assert len(oriz["table"]["points"]) == 5
    assert oriz["high_deg"][140] == 55


def test_the_last_two_points_of_an_edge_stay(client_vuoto):
    sito = create(client_vuoto)["id"]
    _tabella(client_vuoto, sito)

    r = _togli(client_vuoto, sito, 90, "low")

    assert (r.status_code, r.json()["detail"]["code"]) == (409, "horizon_last_points")
    assert (
        len(client_vuoto.get("/api/v1/sites").json()["items"][0]["horizon"]["table"]["points"]) == 5
    )


def test_a_point_alone_on_its_edge_is_refused(client_vuoto):
    """Annulla dopo che la tabella e' stata sostituita con una di soli punti bassi."""
    sito = create(client_vuoto)["id"]
    prima = _tabella(client_vuoto, sito, b"90;10;basso\n180;20;basso\n").json()["horizon"]

    r = client_vuoto.put(
        f"/api/v1/sites/{sito}/horizon/point",
        json={"azimuth_deg": 140, "altitude_deg": 50, "edge": "high"},
    )

    assert (r.status_code, r.json()["detail"]["code"]) == (409, "horizon_last_points")
    assert client_vuoto.get("/api/v1/sites").json()["items"][0]["horizon"] == prima


def test_a_point_that_is_not_there_is_404(client_vuoto):
    sito = create(client_vuoto)["id"]
    codice = "horizon_point_not_found"
    assert _togli(client_vuoto, sito, 140, "high").json()["detail"]["code"] == codice
    punto = {"azimuth_deg": 140, "altitude_deg": 55, "edge": "high"}
    r = client_vuoto.put(f"/api/v1/sites/{sito}/horizon/point", json=punto)
    assert (r.status_code, r.json()["detail"]["code"]) == (404, codice)
    _tabella(client_vuoto, sito)
    # a 140 c'e' il bordo alto, non il basso
    assert _togli(client_vuoto, sito, 140, "low").status_code == 404


def test_the_margin_is_the_sites_and_counts_at_once(client_vuoto):
    sito = create(client_vuoto)["id"]
    _tabella(client_vuoto, sito)

    r = client_vuoto.put(f"/api/v1/sites/{sito}/horizon/margin", json={"margin_deg": 3.5})

    corpo = r.json()
    assert corpo["horizon_margin_deg"] == 3.5
    assert (corpo["horizon"]["from_deg"][90], corpo["horizon"]["to_deg"][140]) == (13.5, 46.5)
    limiti = client_vuoto.get("/api/v1/sites").json()["margin_range"]
    assert limiti == {"min": 0, "max": 45}
    for fuori in (-1, 45.1):
        r = client_vuoto.put(f"/api/v1/sites/{sito}/horizon/margin", json={"margin_deg": fuori})
        assert r.status_code == 422


@pytest.mark.parametrize("coda", ["", "/points", "/point", "/margin"])
def test_every_write_of_the_horizon_is_a_write_of_the_user(coda):
    """Il file delle risposte la segue (ADR 0017)."""
    from astrolog.api.backup import is_user_write

    assert is_user_write("PUT", f"/api/v1/sites/1/horizon{coda}")


def test_a_site_that_does_not_exist_is_404_everywhere(client_vuoto):
    base = "/api/v1/sites/999/horizon"
    punto = {"azimuth_deg": 1, "altitude_deg": 5, "edge": "low"}
    risposte = (
        _tabella(client_vuoto, 999),
        client_vuoto.delete(f"{base}/points"),
        client_vuoto.put(f"{base}/point", json=punto),
        _togli(client_vuoto, 999, 1, "low"),
        client_vuoto.put(f"{base}/margin", json={"margin_deg": 1}),
    )
    assert {(r.status_code, r.json()["detail"]["code"]) for r in risposte} == {
        (404, "site_not_found")
    }


def test_points_and_margin_travel_in_the_answers_file_and_the_window_is_made_again(
    client_vuoto, db_path
):
    from astrolog.db.connect import connect
    from astrolog.spine import backup

    sito = create(client_vuoto)["id"]
    _tabella(client_vuoto, sito)
    client_vuoto.put(f"/api/v1/sites/{sito}/horizon/margin", json={"margin_deg": 5})
    prima = client_vuoto.get("/api/v1/sites").json()["items"][0]
    conn = connect(db_path)
    try:
        detto = {k: conn.execute("SELECT * FROM sites").fetchone()[k] for k in backup._SITE}
        assert "horizon_window_json" not in detto
        conn.execute("DELETE FROM sites")
        backup._restore_site(conn, detto, "2026-12-23T12:00:00+00:00")
        conn.commit()
    finally:
        conn.close()
    dopo = client_vuoto.get("/api/v1/sites").json()["items"][0]
    assert dopo["horizon"] == prima["horizon"]
    assert dopo["horizon_margin_deg"] == 5


# -- un oggetto solo ----------------------------------------------------------------------------


def _da_solo(alto=None, basso=None):
    from astrolog.clock import night_window

    inizio, ore = night_window(NOTTE.isoformat(), "Europe/Rome")
    fasce = sky_spans(night_bands(inizio, LAT, LON, hours=ore), Sky.DARK)
    return target_night(
        Target(*M31[1:]), Night(inizio, ore, LAT, LON), sky=fasce, min_altitude_deg=30.0,
        horizon=basso, ceiling=alto,
    )  # fmt: skip


def test_over_the_high_edge_an_object_is_not_visible_and_comes_back_below_it():
    """M 31 passa quasi allo zenit: con una gronda a 60 si vede prima e dopo, mai in mezzo."""
    libero, chiuso = _da_solo(), _da_solo(alto=lambda _az: 60.0)
    assert len(libero.visible) == 1
    # stanotte M 31 e' gia' alta al buio: resta la discesa, dai 60 ai 30 gradi
    assert 0 < chiuso.visible_s < libero.visible_s
    assert chiuso.visible[-1][1] == libero.visible[-1][1]
    solo_alto = _da_solo(basso=lambda _az: 60.0)
    assert chiuso.visible_s + solo_alto.visible_s == pytest.approx(libero.visible_s, abs=2)


def test_a_high_edge_only_where_it_was_measured():
    assert _da_solo(alto=lambda _az: None) == _da_solo()
    assert _da_solo(alto=lambda _az: 90.0) == _da_solo()


# -- il catalogo, i progetti --------------------------------------------------------------------


def _gronda(conn, corpo=GRONDA, margine=0):
    sito = conn.execute("SELECT id FROM sites").fetchone()[0]
    site_horizon.set_margin(conn, sito, margine)
    site_horizon.put_table(conn, sito, "gronda.csv", corpo)


def test_the_catalogue_counts_under_the_high_edge_as_one_object_does(conn):
    _cielo(conn)
    catalog_sky.follow(conn, NOTTE)
    libero = _minuti(conn, "m-31")
    _gronda(conn)
    assert catalog_sky.follow(conn, NOTTE)

    atteso = _da_solo(alto=lambda _az: 45.0)
    assert _minuti(conn, "m-31") == round(atteso.visible_s / 60) < libero
    casa = home_site(conn)
    assert casa is not None and casa.ceiling is not None
    prefs = config.read(conn)
    chiesto = ask_of(Target(*M31[1:]), None, prefs)
    ore = Nights(casa, prefs).seen(chiesto, NOTTE.isoformat()).visible_s
    senza = Nights(dataclasses.replace(casa, ceiling=None), prefs)
    assert ore < senza.seen(chiesto, NOTTE.isoformat()).visible_s


def test_the_catalogue_counts_between_both_edges_as_one_object_does(conn):
    """Bordo basso a 40 e alto a 60: ognuno dei due da solo lascerebbe piu' minuti."""
    _cielo(conn)
    giro = (0, 120, 240)
    righe = [f"{az};{h};{b}" for az in giro for h, b in ((40, "basso"), (60, "alto"))]
    _gronda(conn, "\n".join(righe).encode())
    catalog_sky.follow(conn, NOTTE)

    tutti = _da_solo(alto=lambda _az: 60.0, basso=lambda _az: 40.0).visible_s
    soli = _da_solo(alto=lambda _az: 60.0).visible_s, _da_solo(basso=lambda _az: 40.0).visible_s
    assert _minuti(conn, "m-31") == round(tutti / 60)
    assert 0 < tutti < min(soli)


def test_every_instant_is_written_in_the_sites_zone(conn):
    """Un fuso che nessun computer di prova ha: +05:45."""
    _cielo(conn)
    conn.execute("UPDATE sites SET timezone = 'Asia/Kathmandu'")
    catalog_sky.follow(conn, NOTTE)
    parti = [catalog_sky.read_part(conn, p) for p in ("track", "window")]
    istanti = [t for p in parti if p is not None for t in p.grid["instants"]]
    for r in rows(conn, "SELECT highest_at, transit_at FROM catalog_tonight"):
        istanti += [t for t in (r["highest_at"], r["transit_at"]) if t is not None]
    assert len(istanti) > 100
    assert {t[-6:] for t in istanti} == {"+05:45"}


def test_the_stretches_of_each_object_first_and_last():
    """Due corse, nessuna, una fino all'ultimo campione: una riga per corsa, -1 dove manca."""
    si = np.array([[1, 0, 0], [1, 0, 0], [0, 0, 1], [1, 0, 1]], dtype=bool)
    assert catalog_sky._stretches(si).tolist() == [
        [[0, -1, 2], [1, -1, 3]],
        [[3, -1, -1], [3, -1, -1]],
    ]
    niente = np.zeros((4, 2), dtype=bool)
    assert catalog_sky._stretches(niente).tolist() == [[[-1, -1], [-1, -1]]]
    # la seconda corsa e' solo l'ultimo campione
    assert catalog_sky._stretches(si[:, :1]).shape == (2, 2, 1)


def test_the_card_says_each_stretch_and_the_highest_inside_the_window(conn):
    """Un tetto a sud fra 150 e 210 gradi: l'oggetto ci passa dietro a meta' notte."""
    from test_catalog_sky import M42

    _cielo(conn)
    catalog_sky.follow(conn, NOTTE)
    (libero,) = _scheda(conn, M42[0]).windows
    _gronda(conn, b"165;20;alto\n195;20;alto\n")
    catalog_sky.follow(conn, NOTTE)

    s = _scheda(conn, M42[0])

    assert len(s.windows) == 2
    prima, dopo = ([dt.datetime.fromisoformat(t) for t in w] for w in s.windows)
    assert (s.windows[0][0], s.windows[1][1]) == libero
    assert prima[0] < prima[1] < dopo[0] < dopo[1]
    assert s.transit is not None and prima[1] < dt.datetime.fromisoformat(s.transit.at) < dopo[0]
    # culmina dietro il tetto: il piu' alto e' dove si vede
    assert s.highest is not None
    assert not 165 <= s.highest.azimuth_deg <= 195
    assert s.highest.altitude_deg < s.transit.altitude_deg


def test_an_object_that_never_enters_the_window_keeps_its_highest(conn):
    _cielo(conn)
    catalog_sky.follow(conn, NOTTE)
    prima = _scheda(conn).highest
    _gronda(conn, b"0;90;basso\n120;90;basso\n240;90;basso\n")
    catalog_sky.follow(conn, NOTTE)
    s = _scheda(conn)
    assert s.windows == [] and s.visible_min == 0
    assert s.highest == prima


def test_a_high_edge_takes_a_projects_months(conn):
    sito, p = _casa(conn), _progetto(conn)
    project_ahead.follow(conn, OGGI)
    assert _dicembre(conn, p) > 0
    site_horizon.put_table(conn, sito, "bassa.csv", b"0;25;alto\n120;25;alto\n240;25;alto\n")
    project_ahead.follow(conn, OGGI)
    assert _dicembre(conn, p) == 0
    assert rows(conn, "SELECT 1 FROM project_tonight WHERE project_id = ?", (p,)) == []


# -- il piano della notte -----------------------------------------------------------------------

TETTO: Site = dataclasses.replace(CASA, horizon=None, ceiling=((0.0, 35.0), (360.0, 35.0)))


def _notte(sito):
    return night_sky.night_sky(sito, night_frame.frame(sito, "2026-12-12", NightSetup()))


@pytest.fixture
def db(conn):
    return conn


def test_a_candidate_over_the_high_edge_is_down_and_says_so(db):
    cielo = _notte(TETTO)
    c = _candidato(db, cielo, TETTO)
    libero = _candidato(db, cielo, dataclasses.replace(TETTO, ceiling=None))
    assert c.alt is not None
    assert np.array_equal(c.roofed, c.alt > 35)
    assert np.array_equal(c.up, libero.up & (c.alt <= 35))
    assert not libero.roofed.any()
    assert not c.walled.any()


def test_a_block_over_the_high_edge_is_a_conflict_and_a_reason(db):
    """M 42 sale: il blocco finisce dove passa il bordo alto, e quello che ci va oltre e' rosso."""
    cielo = _notte(TETTO)
    c = _candidato(db, cielo, TETTO)
    fine = next(i for i in range(1, len(c.up)) if c.up[i - 1] and not c.up[i])
    assert c.roofed[fine]
    prefs = config.read(db)
    b = night_block.Block("b", "oggetto", 1, 0, cielo.at(fine - 4), cielo.at(fine))
    (perche,) = night_block._leaving(b, c, cielo, prefs)
    assert (perche.kind, perche.at) == ("ceiling", cielo.at(fine))
    prima, dopo = (
        dataclasses.replace(b, end=cielo.at(fine + passo))
        for passo in (-2, 1)  # ancora in vista, e gia' nascosto da prima
    )
    assert night_block._leaving(prima, c, cielo, prefs) == []
    assert night_block._leaving(dopo, c, cielo, prefs) == []

    regole = night_answer.night_compose.Rules.of(NightSetup(), prefs)
    lungo = dataclasses.replace(b, end=cielo.at(fine + 3))
    (x,) = night_block.conflicts(lungo, c, [], cielo, regole)
    assert (x.kind, x.at) == ("ceiling", cielo.at(fine))


def test_when_every_project_is_behind_the_edges_the_plan_does_not_say_low(db):
    from types import SimpleNamespace

    prefs = config.read(db)
    basso = dataclasses.replace(TETTO, ceiling=((0.0, 20.0), (360.0, 20.0)))
    cielo = _notte(basso)

    def perche(c):
        return night_answer._idle(
            SimpleNamespace(candidates=(c,), left_out=(), sky=cielo, prefs=prefs)  # pyright: ignore[reportArgumentType]
        )

    c = _candidato(db, cielo, basso)
    assert perche(c) == night_answer.Empty.COVERED
    assert c.alt is not None
    mai = dataclasses.replace(c, alt=np.full_like(c.alt, 30.0))
    assert perche(mai) == night_answer.Empty.NONE_HIGH


def test_sky_flats_behind_the_high_edge_are_not_asked():
    f = night_frame.frame(TETTO, "2026-12-12", NightSetup(), -10.0)
    assert f.flats is not None and f.end is not None
    assert f.flats == SkyFlats(-10.0, None, None, 0.0, FlatMiss.COVERED)
    assert not f.end.flat_cut
    alto = dataclasses.replace(TETTO, ceiling=((0.0, 80.0), (360.0, 80.0)))
    f = night_frame.frame(alto, "2026-12-12", NightSetup(), -10.0)
    assert f.flats is not None and f.flats.miss is None


def test_a_direction_is_covered_behind_either_edge():
    sito = dataclasses.replace(
        CASA, horizon=((0.0, 10.0), (360.0, 10.0)), ceiling=((0.0, 60.0), (360.0, 60.0))
    )
    assert [sito.covers(90, h) for h in (9, 10, 60, 61)] == [True, False, False, True]
    libero = dataclasses.replace(CASA, horizon=None, ceiling=None)
    assert not libero.covers(90, 0)


def test_the_place_changes_with_the_high_edge():
    """La base delle righe scritte: un bordo alto nuovo le fa riscrivere."""
    libero = dataclasses.replace(TETTO, ceiling=None)
    assert TETTO.place() != libero.place()
    assert libero.place()[-1] is None
