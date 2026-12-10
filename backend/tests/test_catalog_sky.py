"""Il cielo di tutto il catalogo al sito di casa (planner.md, "Trova", "Stanotte e l'anno").

Lo scrive il giro del cielo, il Planner lo legge: le ore di stanotte per ogni scelta dei Criteri
(altezza, verso, Luna per filtro), la curva e i 12 mesi. Gli stessi numeri di un oggetto solo.
"""

import datetime as dt
import json
import math

import numpy as np

from astrolog.clock import night_window, now_iso
from astrolog.db import config
from astrolog.ephemeris.sun import Sky, night_bands, sky_spans
from astrolog.ephemeris.target import Night, Target, target_night
from astrolog.spine import catalog_sky, project_seasons
from conftest import rows

M42 = ("m-42", 83.8221, -5.3911)
POLARIS = ("polaris", 37.9546, 89.2641)
M31 = ("m-31", 10.6847, 41.2690)
NOTTE = dt.date(2026, 12, 15)
LAT, LON, FUSO = 45.0, 11.0, "Europe/Rome"


def _casa(conn):
    conn.execute(
        "INSERT INTO sites(name, latitude, longitude, timezone, is_default, created_at)"
        " VALUES ('Casa', ?, ?, ?, 1, ?)",
        (LAT, LON, FUSO, now_iso()),
    )


def _voce(conn, slug, ra, dec):
    r, d = math.radians(ra), math.radians(dec)
    conn.execute(
        "INSERT INTO catalog_entries (slug, name, ra_deg, dec_deg, x, y, z, constellation,"
        " type_code) VALUES (?, ?, ?, ?, ?, ?, ?, 'Ori', 'GALAXY')",
        (slug, slug, ra, dec, math.cos(d) * math.cos(r), math.cos(d) * math.sin(r), math.sin(d)),
    )


def _aggiunto(conn, key, ra, dec):
    conn.execute(
        "INSERT INTO added_objects (key, name, oname, ra_deg, dec_deg, resolver, added_at)"
        " VALUES (?, ?, ?, ?, ?, 'simbad', ?)",
        (key, key, key, ra, dec, now_iso()),
    )


def _cielo(conn):
    _casa(conn)
    for voce in (M42, POLARIS, M31):
        _voce(conn, *voce)


def _minuti(conn, chiave, banda="none", verso=0, altezza=30):
    ore = catalog_sky.read_part(conn, "hours")
    assert ore is not None
    k = ore.keys.index(chiave)
    return int(
        ore.data[ore.grid["bands"].index(banda), verso, ore.grid["altitudes"].index(altezza), k]
    )


def _da_solo(ra, dec, minima=30.0):
    inizio, ore = night_window(NOTTE.isoformat(), FUSO)
    fasce = sky_spans(night_bands(inizio, LAT, LON, hours=ore), Sky.DARK)
    notte = Night(inizio, ore, LAT, LON)
    return target_night(Target(ra, dec), notte, sky=fasce, min_altitude_deg=minima, horizon=None)


def test_tonights_minutes_of_an_object_are_its_own_night_to_the_minute(conn):
    """Criteri di partenza, nessuna Luna: le ore di `target_night` sull'oggetto da solo."""
    _cielo(conn)
    assert catalog_sky.follow(conn, NOTTE)

    for slug, ra, dec in (M42, M31):
        for minima in (0, 30, 55):
            atteso = round(_da_solo(ra, dec, minima).visible_s / 60)
            assert _minuti(conn, slug, altezza=minima) == atteso


def test_the_eight_directions_add_up_to_the_whole_sky(conn):
    """Ogni minuto visibile cade in un verso: la somma dei settori e' il tutto, al giro."""
    _cielo(conn)
    catalog_sky.follow(conn, NOTTE)

    for slug, *_ in (M42, POLARIS, M31):
        tutto = _minuti(conn, slug)
        settori = sum(_minuti(conn, slug, verso=v) for v in range(1, 9))
        assert abs(settori - tutto) <= 8
    assert _minuti(conn, "polaris", verso=5) == 0  # la Polare non sta mai a sud


def test_a_higher_minimum_never_gives_more_minutes(conn):
    _cielo(conn)
    catalog_sky.follow(conn, NOTTE)
    ore = catalog_sky.read_part(conn, "hours")
    assert ore is not None

    assert np.all(np.diff(ore.data, axis=2) <= 0)


def test_near_the_moon_a_band_keeps_only_the_moonless_dark(conn):
    """Piu' vicino della lorentziana della banda: solo le ore con la Luna giu' (ADR 0034)."""
    _cielo(conn)
    catalog_sky.follow(conn, NOTTE)
    ore = catalog_sky.read_part(conn, "hours")
    assert ore is not None

    senza_luna = ore.data[0]
    for b in range(1, len(ore.grid["bands"])):
        assert np.all(ore.data[b] <= senza_luna + 0)


def test_the_year_is_the_projects_good_months(conn):
    """Stesso centro, stesse soglie, banda larga: i mesi del catalogo sono quelli di un progetto."""
    _cielo(conn)
    conn.execute(
        "INSERT INTO projects (catalog_slug, rig_key, ra_deg, dec_deg, rotation_deg, created_at)"
        " VALUES ('m-42', 'o|c|500.0', ?, ?, 0, ?)",
        (M42[1], M42[2], now_iso()),
    )
    project_seasons.refresh(conn, NOTTE)
    catalog_sky.follow(conn, NOTTE)

    anno = catalog_sky.read_part(conn, "year")
    buoni = catalog_sky.read_part(conn, "good")
    assert anno is not None and buoni is not None
    k = anno.keys.index("m-42")
    progetto = rows(conn, "SELECT visible_s, good FROM project_seasons ORDER BY month")
    assert [int(s) for s in anno.data[:, k]] == pytest_approx_list(
        [r["visible_s"] for r in progetto]
    )
    assert [bool(g) for g in buoni.data[:, k]] == [bool(r["good"]) for r in progetto]


def _progetto_stretto(conn, chiave, ra, dec):
    """Un progetto con un solo obiettivo Ha: banda stretta."""
    p = conn.execute(
        "INSERT INTO projects (catalog_slug, rig_key, ra_deg, dec_deg, rotation_deg, created_at)"
        " VALUES (?, 'o|c|500.0', ?, ?, 0, ?)",
        (chiave, ra, dec, now_iso()),
    ).lastrowid
    conn.execute(
        "INSERT INTO filters(name, passband, created_at) VALUES ('Ha', 'HA', ?)", (now_iso(),)
    )
    conn.execute(
        "INSERT INTO project_goals(project_id, panel, filter_key, goal_s)"
        " VALUES (?, 0, 'ha', 3600)",
        (p,),
    )


def test_a_narrowband_project_has_the_same_months_in_the_planner(conn):
    """Issue #141, scelta di Marco: un progetto solo banda stretta col crepuscolo nautico ammesso
    ha gli stessi mesi in Progetti e nel Planner, crepuscolo compreso; senza progetto, buio."""
    _cielo(conn)
    config.write(conn, "planner_twilight", "nautical")
    _progetto_stretto(conn, *POLARIS)
    project_seasons.refresh(conn, NOTTE)
    catalog_sky.follow(conn, NOTTE)

    anno = catalog_sky.read_part(conn, "year")
    buoni = catalog_sky.read_part(conn, "good")
    assert anno is not None and buoni is not None
    k = anno.keys.index("polaris")
    progetto = rows(conn, "SELECT visible_s, good FROM project_seasons ORDER BY month")
    assert [int(s) for s in anno.data[:, k]] == pytest_approx_list(
        [r["visible_s"] for r in progetto]
    )
    assert [bool(g) for g in buoni.data[:, k]] == [bool(r["good"]) for r in progetto]
    # M 31 non e' un progetto: resta sul buio astronomico, come stanotte da solo
    m31 = anno.keys.index("m-31")
    assert abs(int(anno.data[11, m31]) - _da_solo(*M31[1:]).visible_s) <= 1


def pytest_approx_list(valori):
    import pytest

    return pytest.approx(valori, abs=1)


def test_each_object_has_its_highest_point_its_transit_and_the_moon(conn):
    _cielo(conn)
    catalog_sky.follow(conn, NOTTE)

    m42 = rows(conn, "SELECT * FROM catalog_tonight WHERE key = 'm-42'")[0]
    da_solo = _da_solo(M42[1], M42[2])
    assert da_solo.highest is not None
    assert abs(m42["highest_alt"] - da_solo.highest.altitude_deg) <= 0.05
    alto = dt.datetime.fromisoformat(m42["highest_at"])
    assert abs((alto - da_solo.highest.at).total_seconds()) <= 1
    assert da_solo.transit is not None
    transito = dt.datetime.fromisoformat(m42["transit_at"])
    assert abs((transito - da_solo.transit).total_seconds()) <= 5
    assert 0 <= m42["moon_deg"] <= 180


def test_a_culmination_in_civil_twilight_is_the_dashboards(conn):
    """Culmina col Sole gia' sotto l'orizzonte ma prima del buio: c'e', come in Dashboard."""
    from astrolog.spine.project_sky import Nights, ask_of

    _casa(conn)
    _voce(conn, "presto", 339.5, 30.0)
    notte = dt.date(2026, 12, 20)
    catalog_sky.follow(conn, notte)

    riga = rows(conn, "SELECT transit_at FROM catalog_tonight WHERE key = 'presto'")[0]
    from astrolog.site_of import home_site

    casa = home_site(conn)
    assert casa is not None
    notti = Nights(casa, config.read(conn))
    atteso = notti.seen(ask_of(Target(339.5, 30.0), None, config.read(conn)), "2026-12-20")
    assert atteso.transit is not None and riga["transit_at"] is not None
    transito = dt.datetime.fromisoformat(riga["transit_at"])
    assert abs((transito - atteso.transit).total_seconds()) <= 1
    assert transito.utcoffset() == atteso.transit.utcoffset()


def test_near_the_moon_each_band_counts_as_a_project_does(conn):
    """Un oggetto sulla Luna e uno lontano: per ogni banda le ore di un progetto con quei filtri
    (`project_sky.Nights.seen`, ADR 0034)."""
    from astrolog.ephemeris import bodies
    from astrolog.site_of import home_site
    from astrolog.spine.project_sky import Nights, ask_of
    from astrolog.vocab.filters import MoonBand

    _casa(conn)
    giorno = "2026-12-20"
    mezzanotte = dt.datetime(2026, 12, 20, 23, tzinfo=dt.UTC)
    ra, dec, _ = bodies.astrometric("moon", [mezzanotte], (LAT, LON)).radec()  # pyright: ignore[reportAttributeAccessIssue]
    luna = (float(ra.hours[0]) * 15, float(dec.degrees[0]))  # pyright: ignore[reportIndexIssue]
    _voce(conn, "sulla-luna", *luna)
    _voce(conn, *M42)
    catalog_sky.follow(conn, dt.date.fromisoformat(giorno))

    prefs = config.read(conn)
    casa = home_site(conn)
    assert casa is not None
    notti = Nights(casa, prefs)
    for slug, centro in (("sulla-luna", luna), (M42[0], M42[1:])):
        for banda in MoonBand:
            atteso = notti.seen(ask_of(Target(*centro), frozenset({banda}), prefs), giorno)
            assert _minuti(conn, slug, banda=banda.value) == round(atteso.visible_s / 60)
    assert _minuti(conn, "sulla-luna", banda="broad") < _minuti(conn, "sulla-luna")


def test_a_site_horizon_counts_as_it_does_for_one_object(conn):
    _cielo(conn)
    punti = [[0.0, 10.0], [90.0, 40.0], [200.0, 5.0], [360.0, 10.0]]
    conn.execute(
        "UPDATE sites SET horizon_json = json_object('points', json(?)), horizon_file = 'h.hrz',"
        " horizon_read = 4, horizon_at = ?",
        (json.dumps(punti), now_iso()),
    )
    catalog_sky.follow(conn, NOTTE)

    from astrolog.ephemeris.horizon import altitude_at

    muro = [(a, h) for a, h in punti]
    inizio, ore = night_window(NOTTE.isoformat(), FUSO)
    fasce = sky_spans(night_bands(inizio, LAT, LON, hours=ore), Sky.DARK)
    for slug, ra, dec in (M42, M31):
        uno = target_night(
            Target(ra, dec), Night(inizio, ore, LAT, LON), sky=fasce, min_altitude_deg=30.0,
            horizon=lambda az: altitude_at(muro, az),
        )  # fmt: skip
        assert _minuti(conn, slug) == round(uno.visible_s / 60)
        assert _minuti(conn, slug) < round(_da_solo(ra, dec).visible_s / 60) + 1


def test_an_added_object_is_counted_with_its_key(conn):
    _cielo(conn)
    _aggiunto(conn, "sh2-240", 85.25, 28.0)
    catalog_sky.follow(conn, NOTTE)

    assert _minuti(conn, "added:sh2-240") > 0


def test_a_second_round_writes_nothing_until_something_changes(conn):
    _cielo(conn)
    assert catalog_sky.follow(conn, NOTTE)
    assert not catalog_sky.follow(conn, NOTTE)

    config.write(conn, "planner_alt_deg", 32)
    assert catalog_sky.follow(conn, NOTTE)
    assert 32 in catalog_sky.read_part(conn, "hours").grid["altitudes"]  # pyright: ignore[reportOptionalMemberAccess]


def test_without_a_home_site_nothing_is_kept(conn):
    _cielo(conn)
    catalog_sky.follow(conn, NOTTE)
    conn.execute("DELETE FROM sites")

    assert catalog_sky.follow(conn, NOTTE)
    assert rows(conn, "SELECT part FROM catalog_sky") == []
    assert rows(conn, "SELECT key FROM catalog_tonight") == []


def test_the_weather_round_writes_the_catalogues_sky(db_path, monkeypatch):
    """Lo scrive il giro, in un filo suo: mai all'avvio ne' dentro un gesto (secondi di conti)."""
    from astrolog.db.connect import connect
    from astrolog.weather import forecast
    from test_api_weather import giro_senza_servizi

    with connect(db_path) as c:
        _cielo(c)
    giro, _ = giro_senza_servizi(monkeypatch)
    giro(str(db_path), forecast.Cadence(3600))

    with connect(db_path) as c:
        assert {r["part"] for r in rows(c, "SELECT part FROM catalog_sky")} == {
            "hours", "track", "track_az", "window", "year", "good", "season",
        }  # fmt: skip


def test_a_fallen_catalogue_step_is_said_and_the_round_goes_on(db_path, monkeypatch, caplog):
    import astrolog.api.app as app_mod
    from astrolog.db.connect import connect
    from astrolog.weather import forecast
    from test_api_weather import giro_senza_servizi

    def cade(conn, night):
        raise RuntimeError("catalogo illeggibile")

    with connect(db_path) as c:
        _cielo(c)
    giro, chieste = giro_senza_servizi(monkeypatch)
    monkeypatch.setattr(app_mod.catalog_sky, "follow", cade)  # pyright: ignore[reportAttributeAccessIssue]
    giro(str(db_path), forecast.Cadence(3600))

    assert len(chieste) == 1
    errori = [r.getMessage() for r in caplog.records if r.levelname == "ERROR"]
    assert errori == ["planner: il cielo del catalogo non riscritto"]


def test_the_track_has_an_altitude_every_fifteen_minutes(conn):
    _cielo(conn)
    catalog_sky.follow(conn, NOTTE)

    curva = catalog_sky.read_part(conn, "track")
    assert curva is not None
    istanti = [dt.datetime.fromisoformat(t) for t in curva.grid["instants"]]
    assert {(b - a).total_seconds() for a, b in zip(istanti, istanti[1:], strict=False)} == {900}
    assert all(t.minute % 15 == 0 and t.second == 0 for t in istanti)
    assert curva.data.shape == (len(istanti), 3)
