"""Le misure di un progetto: tre mediane su tutti i filtri, sui frame che contano (planner.md, "La
pagina Progetti"; selezione.md, "Le ore"). Le scrive chi scrive le misure delle notti."""

import pytest

from astrolog.pipeline import night_measures
from conftest import LATER, rows
from test_night_measures import _World


@pytest.fixture
def world(conn, tmp_path):
    return _World(conn, tmp_path / "Acquisizioni")


def _progetto(conn):
    return conn.execute(
        "INSERT INTO projects (catalog_slug, rig_key, created_at) VALUES ('m-31', 'k', ?)",
        (LATER,),
    ).lastrowid


def _misurato(conn, world, progetto, fwhm, ecc, **frame):
    f = world.shot(2.0, **frame)
    conn.execute(
        "UPDATE pipeline_measures SET shape = 'fitted', shape_stars = 50, fwhm_px = ?,"
        " sampling_class = 'ideal', eccentricity = ?, eccentricity_sigma = 0.01, psf_snr = 20,"
        " psf_count = 50, psf_flux_adu = 1000, psf_mean_flux_adu = 10, mstar_adu = 3,"
        " nstar_adu = 4, psf_signal_weight = 10 WHERE frame_id = ?",
        (fwhm, ecc, f),
    )
    conn.execute(
        "INSERT INTO project_frames (frame_id, project_id, panel) VALUES (?, ?, 0)", (f, progetto)
    )
    return f


def _misure(conn):
    return {r["project_id"]: dict(r) for r in rows(conn, "SELECT * FROM project_measures")}


def test_the_project_takes_the_medians_of_its_frames(conn, world):
    p = _progetto(conn)
    for fwhm, ecc in ((2.0, 0.3), (3.0, 0.4), (10.0, 0.5)):
        _misurato(conn, world, p, fwhm, ecc)
    night_measures.rebuild(conn)
    m = _misure(conn)[p]
    assert (m["frames"], m["fwhm_px"], m["eccentricity"]) == (3, 3.0, 0.4)
    assert m["fwhm_arcsec"] is None  # nessun frame risolto: non si inventa
    assert m["sampling"] == "ideal"  # 3 px, la regola dei frame (ADR 0022) sulla mediana


def test_a_set_aside_frame_leaves_the_medians(conn, world):
    p = _progetto(conn)
    _misurato(conn, world, p, 2.0, 0.3)
    scartato = _misurato(conn, world, p, 9.0, 0.9)
    conn.execute("UPDATE frames SET set_aside = 'moved' WHERE id = ?", (scartato,))
    night_measures.rebuild(conn)
    assert _misure(conn)[p]["fwhm_px"] == 2.0


def test_a_project_without_measures_has_no_row(conn, world):
    p = _progetto(conn)
    f = world.frame()
    conn.execute(
        "INSERT INTO project_frames (frame_id, project_id, panel) VALUES (?, ?, 0)", (f, p)
    )
    night_measures.rebuild(conn)
    assert p not in _misure(conn)
