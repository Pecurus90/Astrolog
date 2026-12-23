"""La scheda di un oggetto nel Planner (planner.md, "Stanotte e l'anno"; tavola v84 Planner:782-800,
1013-1065): curva, finestra, culminazione, Luna per filtro, 12 mesi. Legge cio' che il giro del
cielo ha scritto: gli stessi numeri di un oggetto solo."""

import datetime as dt
import json

import numpy as np

from astrolog.clock import night_window, now_iso
from astrolog.ephemeris import many
from astrolog.ephemeris.horizon import altitude_at
from astrolog.ephemeris.sun import Sky, night_bands, sky_spans
from astrolog.ephemeris.target import Night, Target, target_night
from astrolog.spine import catalog_sky, planner_object, project_ahead
from astrolog.spine.planner_list import SkyState
from test_planner_list import NOTTE, cielo  # noqa: F401

LAT, LON, FUSO = 45.0, 11.0, "Europe/Rome"
M31 = (10.68, 41.27)
M42 = (83.82, -5.39)
MURO = [[0.0, 10.0], [90.0, 40.0], [200.0, 5.0], [360.0, 10.0]]


def _scheda(conn, chiave="m-31", altezza=30, luna="none"):
    found = planner_object.card(conn, chiave, altitude_deg=altezza, moon=luna, night=NOTTE)
    assert found is not None
    return found


def _da_solo(ra, dec, minima, orizzonte=None):
    inizio, ore = night_window(NOTTE.isoformat(), FUSO)
    fasce = sky_spans(night_bands(inizio, LAT, LON, hours=ore), Sky.DARK)
    return target_night(
        Target(ra, dec), Night(inizio, ore, LAT, LON), sky=fasce, min_altitude_deg=minima,
        horizon=orizzonte,
    )  # fmt: skip


def _muro(conn):
    conn.execute(
        "UPDATE sites SET horizon_json = json_object('points', json(?)), horizon_file = 'h.hrz',"
        " horizon_read = 4, horizon_at = ?",
        (json.dumps(MURO), now_iso()),
    )
    catalog_sky.follow(conn, NOTTE)


def test_the_window_is_the_objects_own_visible_night_to_three_minutes(cielo):  # noqa: F811
    """Primo e ultimo istante sopra la minima nel buio astronomico (tavola 1027)."""
    for minima in (0, 30, 55):
        s = _scheda(cielo, altezza=minima)
        uno = _da_solo(*M31, float(minima))
        assert s.window is not None and uno.visible
        inizio, fine = (dt.datetime.fromisoformat(t) for t in s.window)
        assert abs((inizio - uno.visible[0][0]).total_seconds()) <= 180
        assert abs((fine - uno.visible[-1][1]).total_seconds()) <= 180
        assert s.visible_min == round(uno.visible_s / 60)


def test_an_object_never_high_enough_has_no_window(cielo):  # noqa: F811
    s = _scheda(cielo, "ngc-2070")
    assert s.window is None and s.visible_min == 0
    assert s.highest is not None and s.highest.altitude_deg < 0  # «resta sotto l'orizzonte»


def test_the_track_carries_altitude_and_azimuth_of_each_quarter_hour(cielo):  # noqa: F811
    s = _scheda(cielo)
    assert len(s.track) > 40
    istanti = [dt.datetime.fromisoformat(p.at) for p in s.track]
    assert all(
        (b - a) == dt.timedelta(minutes=15) for a, b in zip(istanti, istanti[1:], strict=False)
    )
    alt, az, _ = many.fixed_altaz(*M31, istanti, LAT, LON)
    assert np.allclose([p.altitude_deg for p in s.track], alt, atol=0.051)
    assert np.allclose([p.azimuth_deg for p in s.track], az, atol=0.051)
    assert all(p.horizon_deg is None for p in s.track)


def test_the_site_horizon_lies_under_each_point_and_closes_the_window(cielo):  # noqa: F811
    _muro(cielo)
    s = _scheda(cielo)
    for p in s.track:
        assert p.horizon_deg is not None
        assert abs(p.horizon_deg - altitude_at([(a, h) for a, h in MURO], p.azimuth_deg)) <= 0.1
    uno = _da_solo(*M31, 30.0, lambda az: altitude_at([(a, h) for a, h in MURO], az))
    assert s.visible_min == round(uno.visible_s / 60)
    if uno.visible:
        assert s.window is not None
        assert (
            abs((dt.datetime.fromisoformat(s.window[1]) - uno.visible[-1][1]).total_seconds())
            <= 180
        )


def test_highest_and_meridian_say_where(cielo):  # noqa: F811
    """«Più alto col buio ... verso», «Passa al meridiano: ora · alt° verso sud» (tavola 1029)."""
    for chiave, centro in (("m-42", M42), ("m-31", M31)):
        s = _scheda(cielo, chiave)
        uno = _da_solo(*centro, 0.0)
        assert s.highest is not None and uno.highest is not None
        assert abs(s.highest.altitude_deg - uno.highest.altitude_deg) <= 0.1
        assert s.transit is not None and uno.transit is not None
        alt, _, _ = many.fixed_altaz(*centro, [uno.transit], LAT, LON)
        assert abs(s.transit.altitude_deg - alt[0]) <= 0.1
        assert s.transit.azimuth_deg == 180.0  # dec under the latitude: south
        assert s.transit.toward == "s"  # «verso sud»
    m42 = _scheda(cielo, "m-42")
    assert m42.highest is not None
    _, az, _ = many.fixed_altaz(*M42, [dt.datetime.fromisoformat(m42.highest.at)], LAT, LON)
    assert abs(m42.highest.azimuth_deg - az[0]) <= 2
    settore = round(m42.highest.azimuth_deg / 45) % 8
    assert m42.highest.toward == ["n", "ne", "e", "se", "s", "sw", "w", "nw"][settore]


def test_the_moon_rule_of_each_band_is_written(conn):
    """Sulla Luna: vicino per ogni banda; lontano: per nessuna (la Lorentziana a mezzanotte,
    ADR 0034). Le ore della banda contano allora solo il buio senza Luna."""
    from astrolog.ephemeris import bodies
    from test_catalog_sky import _casa, _voce

    _casa(conn)
    notte = dt.date(2026, 12, 20)
    mezzanotte = dt.datetime(2026, 12, 20, 23, tzinfo=dt.UTC)
    ra, dec, _ = bodies.astrometric("moon", [mezzanotte], (LAT, LON)).radec()  # pyright: ignore[reportAttributeAccessIssue]
    _voce(conn, "sulla-luna", float(ra.hours[0]) * 15, float(dec.degrees[0]))  # pyright: ignore[reportIndexIssue]
    _voce(conn, "opposta", (float(ra.hours[0]) * 15 + 180) % 360, -float(dec.degrees[0]))  # pyright: ignore[reportIndexIssue]
    catalog_sky.follow(conn, notte)

    def vicino(chiave):
        s = planner_object.card(conn, chiave, altitude_deg=30, moon="broad", night=notte)
        assert s is not None
        return s.moon_near

    assert vicino("sulla-luna") == ["broad", "oiii", "narrow"]
    assert vicino("opposta") == []


def test_months_and_season_are_the_projects(cielo):  # noqa: F811
    s = _scheda(cielo)
    anno = catalog_sky.read_part(cielo, "year")
    buoni = catalog_sky.read_part(cielo, "good")
    assert anno is not None and buoni is not None
    k = anno.keys.index("m-31")
    assert [m.visible_s for m in s.months] == anno.data[:, k].tolist()
    good = [bool(g) for g in buoni.data[:, k]]
    assert [m.good for m in s.months] == good
    assert s.window_until == project_ahead.window_until(good, NOTTE.month)
    assert s.back_month == project_ahead.back_month(good, NOTTE.month)
    assert s.best == project_ahead.best_run(good)  # «Periodo migliore»


def test_a_season_out_of_its_months_says_when_it_comes_back(cielo):  # noqa: F811
    s = _scheda(cielo, "m-13")  # Ercole, d'estate
    assert s.months and not s.months[NOTTE.month - 1].good
    assert s.window_until is None and s.back_month is not None
    assert s.months[s.back_month - 1].good and not s.months[s.back_month - 2].good


def test_the_card_has_the_catalogue_and_the_archive(cielo):  # noqa: F811
    s = _scheda(cielo)
    assert s.state is SkyState.READY and s.night == NOTTE.isoformat()
    assert s.entry.name == "M 31" and s.entry.size_major == 190.0
    assert s.shot is None and s.projects == [] and s.found == [] and s.altitude_deg == 30


def test_the_card_reads_each_setup_found_in_the_frames(cielo):  # noqa: F811
    """Le coppie senza progetto scritte da `project_frames` (DECISIONI v83: «◎ i tuoi frame»): piu'
    ore prima, filtri piu' fatti prima, inquadratura o null; altri oggetti fuori."""
    cielo.executemany(
        "INSERT INTO project_offers (catalog_slug, rig_key, rig_id, frames, integration_s,"
        " last_night, nights, asked, ra_deg, dec_deg, rotation_deg)"
        " VALUES (?, ?, ?, ?, ?, NULL, ?, 0, ?, ?, ?)",
        [("m-31", "a|b|400", 7, 30, 9000.0, None, None, None, None),
         ("m-31", "c|d|560", 8, 186, 33480.0, 4, 10.7, 41.3, 12.0),
         ("m-42", "c|d|560", 8, 5, 600.0, 1, None, None, None)],
    )  # fmt: skip
    cielo.executemany(
        "INSERT INTO project_offer_hours (catalog_slug, rig_key, filter_key, frames,"
        " integration_s, untimed) VALUES ('m-31', 'c|d|560', ?, ?, ?, 0)",
        [("oiii", 60, 10800.0), ("ha", 126, 22680.0)],
    )
    found = _scheda(cielo).found
    assert [(f["rig_key"], f["frames"], f["nights"]) for f in found] == [
        ("c|d|560", 186, 4), ("a|b|400", 30, None),
    ]  # fmt: skip
    assert [h["filter_key"] for h in found[0]["filters"]] == ["ha", "oiii"]
    assert found[0]["framing"] == {
        "ra_deg": 10.7, "dec_deg": 41.3, "rotation_deg": 12.0, "cols": 1, "rows": 1,
        "overlap_pct": 20.0,
    }  # fmt: skip
    assert found[1]["framing"] is None and found[1]["filters"] == []


def test_an_unknown_key_has_no_card(cielo):  # noqa: F811
    assert planner_object.card(cielo, "m-999", altitude_deg=30, moon="none", night=NOTTE) is None


def test_without_a_site_the_card_has_no_sky(conn, tmp_path):
    from astrolog.catalog import load
    from test_planner_list import VOCI

    file = tmp_path / "c.json"
    file.write_text(json.dumps({"version": "p", "objects": VOCI}), encoding="utf-8")
    load.load_catalog(conn, file)
    s = planner_object.card(conn, "m-31", altitude_deg=30, moon="none", night=NOTTE)
    assert s is not None and s.state is SkyState.NO_SITE
    assert s.track == [] and s.months == [] and s.window is None and s.visible_min is None
    assert s.season is planner_object.Season.NO_SITE


def test_the_season_is_written_by_the_backend_as_a_projects_group():
    """La stagione dell'oggetto la scrive il backend, non la pagina (#141)."""
    s, m = planner_object.season_of, planner_object.Month
    buoni = [m(i, 3600, i in (10, 11)) for i in range(1, 13)]
    mai = [m(i, 0, False) for i in range(1, 13)]
    pronto = SkyState.READY
    assert s(SkyState.NO_SITE, buoni, None, 11) == "no_site"
    assert s(pronto, buoni[:6], None, 11) == "pending"
    assert s(SkyState.PENDING, [], None, None) == "pending"
    assert s(pronto, mai, None, None) == "never"
    assert s(pronto, buoni, 10, None) == "waiting"
    assert s(pronto, buoni, None, 11) == "good"
    assert s(pronto, buoni, None, None) == "good"  # every month good: no end, no return
