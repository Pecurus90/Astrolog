"""Un progetto in corso stanotte (planner.md, "La carta della Dashboard").

Transito col Sole sotto l'orizzonte, distanza dalla Luna a mezzanotte, secondi visibili con la
regola della prossima notte, e ore di posa: la trasparenza della previsione per i secondi visibili
dentro ogni ora. Il tipo (banda larga, stretta, tutte e due) e la finestra (l'ultimo mese buono
della stagione in corso) li scrive chi scrive il gruppo.
"""

import datetime as dt
import json
from zoneinfo import ZoneInfo

import pytest

from astrolog.clock import now_iso
from astrolog.db import config
from astrolog.db.connect import connect
from astrolog.site_of import home_tonight
from astrolog.spine import project_ahead, project_tonight
from astrolog.vocab.filters import MoonBand
from conftest import rows

M42 = (83.8221, -5.3911)
OGGI = dt.date(2026, 12, 6)
ROMA = dt.timezone(dt.timedelta(hours=1))


def _t(ora: int, minuti: int = 0, giorno: int = 6) -> dt.datetime:
    return dt.datetime(2026, 12, giorno, ora, minuti, tzinfo=ROMA)


def _ore(luce: dict[int, float | None], dalle: int = 18, ore: int = 14) -> list[dict]:
    """Ore centrate come la previsione, `at` locale; trasparenza 100 dove `luce` tace."""
    out = []
    for k in range(ore):
        at = _t(dalle) + dt.timedelta(hours=k)
        out.append({"at": at.isoformat(), "transparency": luce.get(at.hour, 100.0)})
    return out


# -- le ore di posa ---------------------------------------------------------------------------


def test_clear_sky_gives_every_visible_second():
    assert project_tonight.exposure_s([(_t(22), _t(0, giorno=7))], _ore({})) == 7200


def test_each_hour_weighs_its_own_light():
    """Ora delle 23 (22:30-23:30) a meta' luce: mezz'ora persa."""
    assert project_tonight.exposure_s([(_t(22), _t(0, giorno=7))], _ore({23: 50.0})) == 5400


def test_an_hour_without_clouds_where_it_is_visible_is_not_known():
    assert project_tonight.exposure_s([(_t(22), _t(23))], _ore({22: None})) is None


def test_an_hour_without_clouds_where_it_is_not_visible_does_not_matter():
    assert project_tonight.exposure_s([(_t(22), _t(23))], _ore({3: None})) == 3600


def test_a_visible_stretch_past_the_forecast_is_not_known():
    assert project_tonight.exposure_s([(_t(22), _t(23))], _ore({}, dalle=12, ore=10)) is None


def test_nothing_visible_is_none_of_exposure():
    assert project_tonight.exposure_s([], []) == 0


# -- il tipo e la finestra ----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("bande", "tipo"),
    [
        (frozenset({MoonBand.BROAD}), "broadband"),
        (frozenset({MoonBand.NARROW, MoonBand.OIII}), "narrowband"),
        (frozenset({MoonBand.BROAD, MoonBand.NARROW}), "mixed"),
        (None, None),
    ],
)
def test_the_kind_comes_from_the_goal_filters(bande, tipo):
    assert project_ahead.shooting_of(bande) == tipo


INVERNO = [m in (11, 12, 1, 2) for m in range(1, 13)]


@pytest.mark.parametrize(
    ("buoni", "mese", "fino"),
    [
        (INVERNO, 12, 2),  # la stagione passa l'anno
        (INVERNO, 2, 2),
        (INVERNO, 6, None),  # fuori stagione: in attesa, non in corso
        ([True] * 12, 6, None),  # sempre buono: nessuna fine
        (None, 6, None),  # senza sito
    ],
)
def test_the_window_ends_with_the_good_season(buoni, mese, fino):
    assert project_ahead.window_until(buoni, mese) == fino


# -- scritto dalla porta ------------------------------------------------------------------------


def _casa(conn):
    return conn.execute(
        "INSERT INTO sites(name, latitude, longitude, timezone, is_default, created_at)"
        " VALUES ('Casa', 45.0, 11.0, 'Europe/Rome', 1, ?)",
        (now_iso(),),
    ).lastrowid


def _progetto(conn, centro=M42, slug="m-42"):
    ra, dec = centro if centro else (None, None)
    return conn.execute(
        "INSERT INTO projects (catalog_slug, rig_key, ra_deg, dec_deg, rotation_deg, created_at)"
        " VALUES (?, 'o|c|500.0', ?, ?, ?, '2026-11-20T12:00:00+00:00')",
        (slug, ra, dec, None if centro is None else 0),
    ).lastrowid


def _previsione(conn, sito, luce=100.0, notte=OGGI, modello=None):
    mezzogiorno = dt.datetime.combine(notte, dt.time(12), tzinfo=ZoneInfo("Europe/Rome"))
    ore = [
        {"at": (mezzogiorno + dt.timedelta(hours=k)).isoformat(), "transparency": luce}
        for k in range(25)
    ]
    conn.execute(
        "INSERT OR REPLACE INTO weather_view(site_id, night_date, model, fetched_at, hours_json,"
        " summary_json) VALUES (?, ?, ?, ?, ?, '{}')",
        (
            sito,
            notte.isoformat(),
            modello or config.read(conn).weather_model,
            now_iso(),
            json.dumps(ore),
        ),
    )


def _riga(conn, progetto):
    trovate = rows(conn, "SELECT * FROM project_tonight WHERE project_id = ?", (progetto,))
    return trovate[0] if trovate else None


def test_tonight_without_a_forecast_knows_the_sky_but_not_the_exposure(conn):
    _casa(conn)
    p = _progetto(conn)
    project_ahead.follow(conn, OGGI)
    r = _riga(conn, p)
    assert r["state"] == "no_forecast"
    assert r["exposure_s"] is None
    assert r["visible_s"] > 2 * 3600
    transito = dt.datetime.fromisoformat(r["transit"])
    assert _t(23, 30) < transito < _t(1, 30, giorno=7)  # M42 culmina verso l'una
    assert 0 <= r["moon_deg"] <= 180


def test_without_a_forecast_an_object_out_of_sight_is_not_known_either(conn):
    """Luna piena del 24/12 a 38 gradi da M42: in banda larga zero secondi, ma senza previsione."""
    _casa(conn)
    p = _progetto(conn)
    project_ahead.follow(conn, dt.date(2026, 12, 24))
    r = _riga(conn, p)
    assert r["visible_s"] == 0
    assert r["state"] == "no_forecast"
    assert r["exposure_s"] is None


def test_a_clear_forecast_gives_every_visible_second(conn):
    sito = _casa(conn)
    p = _progetto(conn)
    _previsione(conn, sito)
    project_ahead.follow(conn, OGGI)
    r = _riga(conn, p)
    assert r["state"] == "known"
    assert r["exposure_s"] == pytest.approx(r["visible_s"], abs=1)


def test_a_new_forecast_rewrites_only_then(conn):
    sito = _casa(conn)
    _progetto(conn)
    _previsione(conn, sito)
    project_ahead.follow(conn, OGGI)
    assert project_tonight.refresh(conn, OGGI) == 0
    _previsione(conn, sito, luce=40.0)
    assert project_tonight.refresh(conn, OGGI) == 1


def test_a_daytime_transit_is_not_shown(conn):
    """RA 280, circumpolare: in corso tutto l'anno, ma a dicembre culmina verso le 13:40."""
    _casa(conn)
    p = _progetto(conn, centro=(280.0, 80.0), slug="ngc-6826")
    project_ahead.follow(conn, OGGI)
    assert _riga(conn, p)["transit"] is None


def test_a_project_that_stops_running_loses_its_row(conn):
    _casa(conn)
    p = _progetto(conn)
    project_ahead.follow(conn, OGGI)
    conn.execute("UPDATE projects SET finished_at = ? WHERE id = ?", (now_iso(), p))
    project_ahead.follow(conn, OGGI)
    assert _riga(conn, p) is None


def test_without_a_centre_there_is_no_place_to_compute(conn):
    """Un corpo mobile, o un oggetto senza coordinate: in corso, ma senza cielo."""
    _casa(conn)
    p = _progetto(conn, centro=None, slug="c-2025-a1")
    project_ahead.follow(conn, OGGI)
    r = _riga(conn, p)
    assert (r["state"], r["transit"], r["exposure_s"]) == ("no_place", None, None)


def test_the_list_carries_tonight_kind_and_window(client_vuoto, db_path):
    c = connect(db_path)
    sito = _casa(c)
    p = _progetto(c)
    _previsione(c, sito)
    project_ahead.follow(c, OGGI)
    c.commit()
    c.close()
    (riga,) = [r for r in client_vuoto.get("/api/v1/projects").json()["projects"] if r["id"] == p]
    assert riga["tonight"]["state"] == "known"
    assert riga["tonight"]["exposure_s"] > 0
    assert riga["kind"] is None  # nessun obiettivo, nessun tipo
    assert riga["window_until_month"] in (1, 2, 3)  # M42 da 45 Nord: l'inverno


def test_another_weather_model_in_settings_weighs_tonight_at_once(client_vuoto, db_path):
    """Circumpolare da 45 Nord: in corso in ogni stagione, qualunque giorno giri la suite."""
    c = connect(db_path)
    sito = _casa(c)
    p = _progetto(c, centro=(280.0, 80.0), slug="ngc-6826")
    _previsione(c, sito, notte=home_tonight(c), modello="icon_seamless")
    project_ahead.follow(c, home_tonight(c))
    c.commit()
    assert _riga(c, p)["state"] == "no_forecast"
    risposta = client_vuoto.patch(
        "/api/v1/settings", json={"values": {"weather_model": "icon_seamless"}}
    )
    assert risposta.status_code == 200
    assert _riga(c, p)["state"] == "known"
    c.close()
