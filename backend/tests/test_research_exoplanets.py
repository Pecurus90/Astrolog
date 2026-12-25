"""L'elenco dei pianeti che transitano (passo 44.6.4, ricerca.md): le righe di ExoClock, quelle
senza cio' che serve lasciate fuori, lo scaricamento e la rotta. Righe vere del 24/12/2026."""

from datetime import UTC, datetime, timedelta

import pytest

from astrolog.clock import iso_z
from astrolog.db.connect import connect
from astrolog.research import exoplanets, lists

ORA = datetime(2026, 12, 24, 20, 0, tzinfo=UTC)
HAT_P_32B = {
    "name": "HAT-P-32b", "priority": "low", "total_observations_recent": 10,
    "current_oc_min": -0.058, "t0_bjd_tdb": 2456819.856194, "t0_unc": 3.5e-05,
    "period_days": 2.150008096, "period_unc": 4.8e-08, "ra_j2000": "02:04:10.2775",
    "dec_j2000": "+46:41:16.210", "v_mag": 11.44, "r_mag": 11.23, "depth_r_mmag": 29.39,
    "duration_hours": 3.13, "min_telescope_inches": 5.0, "star": "HAT-P-32",
}  # fmt: skip


@pytest.fixture(autouse=True)
def _pochi(monkeypatch):
    """Uno basta qui; il minimo vero ha la sua prova."""
    monkeypatch.setattr(exoplanets, "LEAST_PLANETS", 1)


@pytest.fixture
def conn(db_path):
    c = connect(db_path)
    yield c
    c.close()


def _uno(**altro):
    return exoplanets.planets({"x": HAT_P_32B, "y": HAT_P_32B | {"name": "Y"} | altro})


def test_a_planet_carries_ephemeris_place_and_what_it_takes():
    (p, _) = _uno()
    assert (p.name, p.priority, p.recent, p.oc_min) == ("HAT-P-32b", "low", 10, -0.058)
    assert (p.t0_jd, p.t0_err_d) == (2456819.856194, 3.5e-05)
    assert (p.period_d, p.period_err_d) == (2.150008096, 4.8e-08)
    assert p.ra_deg == pytest.approx(15 * (2 + 4 / 60 + 10.2775 / 3600))
    assert p.dec_deg == pytest.approx(46 + 41 / 60 + 16.21 / 3600)
    assert (p.kind, p.mag_max, p.aperture_in) == ("transito", 11.23, 5.0)
    assert p.mag_min == pytest.approx(11.25939)
    assert p.duration_d == pytest.approx(3.13 / 24)


def test_a_place_just_south_of_the_equator_keeps_its_sign():
    (_, p) = _uno(dec_j2000="-00:30:36.0")
    assert p.dec_deg == pytest.approx(-0.51)


def test_a_period_or_a_transit_under_a_unit_is_fine():
    (_, p) = _uno(period_days=0.7, duration_hours=0.9, depth_r_mmag=0.5)
    assert (p.period_d, p.mag_min) == (0.7, pytest.approx(11.2305))


def test_errors_are_sizes_and_the_priority_is_read_in_any_case():
    (_, p) = _uno(t0_unc=-0.01, period_unc=-0.02, priority="ALERT")
    assert (p.t0_err_d, p.period_err_d, p.priority) == (0.01, 0.02, "alert")


@pytest.mark.parametrize(
    "manca",
    [
        {"period_days": 0},
        {"duration_hours": 0},
        {"depth_r_mmag": 0},
        {"min_telescope_inches": 0},
        {"min_telescope_inches": None},
        {"period_unc": "nan"},
        {"t0_unc": "inf"},
        {"t0_bjd_tdb": "nan"},
        {"ra_j2000": ""},
        {"dec_j2000": ""},
        {"priority": "boh"},
        {"name": " "},
    ],
)
def test_a_planet_without_what_the_plan_needs_stays_out(manca):
    assert [p.name for p in _uno(**manca)] == ["HAT-P-32b"]


def test_a_row_of_another_shape_does_not_lose_the_others():
    senza = {k: v for k, v in HAT_P_32B.items() if k != "period_days"}
    assert len(exoplanets.planets({"a": senza, "b": "testo", "c": HAT_P_32B})) == 1


def test_a_page_that_is_not_the_list_is_refused(monkeypatch):
    with pytest.raises(ValueError, match="^ExoClock: non e' l'elenco$"):
        exoplanets.planets("<html>manutenzione</html>")
    monkeypatch.setattr(exoplanets, "LEAST_PLANETS", 3)
    with pytest.raises(ValueError, match="solo 2"):
        _uno()
    monkeypatch.setattr(exoplanets, "LEAST_PLANETS", 2)
    assert len(_uno()) == 2


def test_the_list_is_read_again_each_week_and_a_failure_leaves_it(conn, monkeypatch):
    chiesti = []

    def risponde(url):
        chiesti.append(url)
        return {"x": HAT_P_32B}

    monkeypatch.setattr(exoplanets, "_fetch", risponde)
    assert lists.step(conn, exoplanets.LIST, ORA) is None and chiesti == []  # mai chiesto
    assert lists.refresh(conn, exoplanets.LIST, ORA) == "ok"
    assert chiesti == [exoplanets.PLANETS_URL]
    dopo = ORA + timedelta(days=7)
    assert lists.state(conn, exoplanets.LIST) == {
        "status": "ok",
        "attempted_at": iso_z(ORA),
        "succeeded_at": iso_z(ORA),
        "next_at": iso_z(dopo),
        "rows": 1,
    }
    monkeypatch.setattr(exoplanets, "_fetch", lambda url: "<html>")
    assert lists.step(conn, exoplanets.LIST, dopo) == "bad_answer"
    assert conn.execute("SELECT name FROM periodic_stars").fetchone()[0] == "HAT-P-32b"
    assert lists.state(conn, exoplanets.LIST)["next_at"] == iso_z(dopo + timedelta(days=1))


def test_the_routes_know_the_two_lists_and_no_other(client_vuoto, monkeypatch):
    monkeypatch.setattr(exoplanets, "_fetch", lambda url: {"x": HAT_P_32B})
    via = "/api/v1/research/lists/exoplanets"
    fatto = client_vuoto.post(f"{via}/refresh").json()
    assert (fatto["key"], fatto["status"], fatto["rows"]) == ("exoplanets", "ok", 1)
    assert "ExoClock" in fatto["source"]
    assert client_vuoto.get(via).json() == fatto
    binarie = client_vuoto.get("/api/v1/research/lists/binaries").json()
    assert (binarie["key"], binarie["status"]) == ("binaries", None)
    assert client_vuoto.get("/api/v1/research/lists/altro").status_code == 422
