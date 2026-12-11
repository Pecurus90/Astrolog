"""Quali frame sono di un progetto, e le sue ore (planner.md, "Avanzamento").

Lo scrive chi scrive l'uso dell'attrezzatura (`gear_usage.write`, a fine giro e dopo un gesto
della Selezione), non chi legge: Dashboard e Progetti leggono `project_hours`. Un frame e' del
progetto se ha il suo oggetto e il suo setup e, con un'inquadratura, il centro risolto dentro il
campo o un pannello; senza soluzione conta per nome, senza pannello.
"""

import math

import pytest

from astrolog.clock import now_iso
from astrolog.spine import backup, gear_usage
from astrolog.spine import rigs as setups
from astrolog.spine.declarations import follow_filter_key
from astrolog.spine.project_panels import Framing, panel_centers
from conftest import insert_frame, one, rows, sky_solved
from group_bench import attrezzo, filtro, prepara

CHIAVE = "Askar 103Apo|ASI2600MM|560.0"
M31 = (10.6847, 41.2690)
CAMPO = (1.6, 1.07)  # gradi del setup misurato


def _setup(conn, ottica="Askar 103Apo", camera="ASI2600MM", focale=560.0):
    o = attrezzo(conn, "optics", ottica)
    c = attrezzo(conn, "camera", camera)
    return conn.execute(
        "INSERT INTO rigs(optics_id, camera_id, focal_mm, detected, created_at)"
        " VALUES(?, ?, ?, 1, ?)",
        (o, c, focale, now_iso()),
    ).lastrowid


def _progetto(conn, chiave=CHIAVE, slug="m-31", inquadratura=None):
    ra, dec, angolo, colonne, righe = inquadratura or (None, None, None, 1, 1)
    return conn.execute(
        "INSERT INTO projects (catalog_slug, rig_key, ra_deg, dec_deg, rotation_deg, cols,"
        ' "rows", created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
        (slug, chiave, ra, dec, angolo, colonne, righe, now_iso()),
    ).lastrowid


_n = iter(range(10_000))


def _frame(
    conn, rig, *, oggetto=1, filtro_id=None, posa: float | None = 300.0, cielo=None, **altro
):
    f = insert_frame(
        conn, f"fp-{next(_n)}", object_id=oggetto, rig_id=rig, filter_id=filtro_id,
        exposure_s=posa, **altro,
    )  # fmt: skip
    if cielo is not None:
        sky_solved(conn, f, *cielo, width=CAMPO[0], height=CAMPO[1])
    return f


def _di(conn):
    return {
        r["frame_id"]: (r["project_id"], r["panel"])
        for r in rows(conn, "SELECT * FROM project_frames")
    }


def _ore(conn):
    return {
        (r["project_id"], r["panel"], r["filter_key"]): (r["frames"], r["integration_s"])
        for r in rows(conn, "SELECT * FROM project_hours")
    }


@pytest.fixture
def banco(conn):
    prepara(conn)
    return conn, _setup(conn)


def test_a_frame_of_the_project_object_and_rig_is_its_own_by_name(banco):
    """Senza inquadratura: stesso oggetto e stesso setup bastano, senza pannello."""
    conn, rig = banco
    p = _progetto(conn)
    ha = filtro(conn, "Ha 7nm")
    mio = _frame(conn, rig, filtro_id=ha)
    altro_oggetto = _frame(conn, rig, oggetto=2)
    altro_setup = _frame(conn, 1)

    gear_usage.write(conn)

    assert _di(conn) == {mio: (p, 0)}
    assert _ore(conn) == {(p, 0, "ha 7nm"): (1, 300.0)}
    assert altro_oggetto not in _di(conn) and altro_setup not in _di(conn)


def test_a_frame_without_a_duration_is_counted_apart_as_the_archive_does(banco):
    """Tre frame, uno senza EXPTIME: le ore sono dei due, e il terzo si dice (#141)."""
    conn, rig = banco
    _progetto(conn)
    for posa in (300.0, 300.0, None):
        _frame(conn, rig, posa=posa)
    _frame(conn, rig, oggetto=2, posa=None)  # an object without a project: the offer counts it

    gear_usage.write(conn)

    assert rows(conn, "SELECT frames, integration_s, untimed FROM project_hours") == [
        {"frames": 3, "integration_s": 600.0, "untimed": 1}
    ]
    assert [r["untimed"] for r in rows(conn, "SELECT untimed FROM project_offer_hours")] == [1]


def test_a_set_aside_frame_stays_the_projects_but_its_hours_leave(banco):
    """Selezione, "Le ore": lo scartato resta del progetto, le ore no; una copia scritta non e'
    un grezzo e non entra."""
    conn, rig = banco
    p = _progetto(conn)
    tenuto = _frame(conn, rig)
    scartato = _frame(conn, rig, set_aside="deleted")
    copia = _frame(conn, rig, copy_of=tenuto)

    gear_usage.write(conn)

    assert _di(conn) == {tenuto: (p, 0), scartato: (p, 0)}
    assert copia not in _di(conn)
    assert _ore(conn) == {(p, 0, ""): (1, 300.0)}


def test_with_a_framing_a_solved_frame_outside_the_field_is_not_the_projects(banco):
    """Un campo solo: dentro conta, fuori no; il non risolto conta per nome."""
    conn, rig = banco
    p = _progetto(conn, inquadratura=(*M31, 0.0, 1, 1))
    dentro = _frame(conn, rig, cielo=M31)
    fuori = _frame(conn, rig, cielo=(M31[0] + 3.0, M31[1]))
    non_risolto = _frame(conn, rig)

    gear_usage.write(conn)

    assert _di(conn) == {dentro: (p, 0), non_risolto: (p, 0)}
    assert fuori not in _di(conn)


def test_a_mosaic_frame_gets_the_panel_its_centre_falls_in(banco):
    """Un mosaico 2 x 1 al 20%: ogni frame al pannello del suo centro, contato per pannello."""
    conn, rig = banco
    m = (*M31, 0.0, 2, 1)
    p = _progetto(conn, inquadratura=m)
    uno, due = panel_centers(Framing(*m, 20.0), *CAMPO)
    a = _frame(conn, rig, cielo=uno)
    b = _frame(conn, rig, cielo=due, posa=120.0)
    c = _frame(conn, rig, cielo=due, posa=120.0)

    gear_usage.write(conn)

    assert _di(conn) == {a: (p, 1), b: (p, 2), c: (p, 2)}
    assert _ore(conn) == {(p, 1, ""): (1, 300.0), (p, 2, ""): (2, 240.0)}


def test_without_the_rigs_field_a_frame_counts_by_name_without_a_panel(banco):
    """Il campo del setup viene dai suoi frame risolti; finche' nessuno ha la sua misura (qui il
    cielo c'e' ma senza dimensioni), il frame conta per nome, senza pannello."""
    conn, rig = banco
    p = _progetto(conn, inquadratura=(*M31, 0.0, 2, 1))
    f = _frame(conn, rig)
    conn.execute(
        "INSERT INTO pipeline_solutions (frame_id, outcome, ra_deg, dec_deg, scale_arcsec_px,"
        " tried_at) VALUES (?, 'solved', ?, ?, 1.0, 'ora')",
        (f, M31[0] + 10, M31[1]),
    )

    gear_usage.write(conn)

    assert _di(conn) == {f: (p, 0)}


def test_a_renamed_optics_carries_its_projects_with_it(banco):
    """Il progetto sta sotto la chiave del setup (#125): rinominata l'ottica resta suo, e i frame
    tornano suoi."""
    conn, rig = banco
    _progetto(conn)
    f = _frame(conn, rig)

    conn.execute("UPDATE instruments SET name = 'Askar 103 APO' WHERE name = 'Askar 103Apo'")
    setups.follow_rename(conn, "Askar 103Apo", "Askar 103 APO")
    gear_usage.write(conn)

    assert one(conn, "SELECT rig_key FROM projects") == "Askar 103 APO|ASI2600MM|560.0"
    assert f in _di(conn)


def test_a_merged_filter_carries_the_goals_and_the_kept_ones_win(banco):
    """Unione di filtri: gli obiettivi del filtro che sparisce passano al tenuto, se il tenuto
    non ne ha gia' uno suo; il suo vince, come per le soglie."""
    conn, _ = banco
    p = _progetto(conn)
    conn.executemany(
        "INSERT INTO project_goals (project_id, panel, filter_key, goal_s) VALUES (?, 0, ?, ?)",
        [(p, "h-alpha", 3600.0), (p, "ha", 7200.0), (p, "oiii", 1800.0)],
    )

    follow_filter_key(conn, "H-alpha", "Ha")
    follow_filter_key(conn, "OIII", "O3")

    assert {tuple(r) for r in conn.execute("SELECT filter_key, goal_s FROM project_goals")} == {
        ("ha", 7200.0),
        ("o3", 1800.0),
    }


def test_projects_travel_in_the_answers_file_and_hold_their_frames_on_return(banco, tmp_path):
    """ADR 0017: chiave oggetto e setup, obiettivi dentro; tornati, i frame sono subito loro."""
    conn, rig = banco
    p = _progetto(conn, inquadratura=(*M31, 30.0, 2, 2))
    conn.execute(
        "INSERT INTO project_goals (project_id, panel, filter_key, goal_s, exposure_s)"
        " VALUES (?, 3, 'l', 36000, 120)",
        (p,),
    )
    conn.execute("UPDATE projects SET name = 'Andromeda HOO' WHERE id = ?", (p,))
    dati = backup.collect(conn, this_machine=True)
    f = _frame(conn, rig)
    conn.execute("DELETE FROM projects")

    backup.restore(conn, dati)

    (tornato,) = dati["projects"]
    assert tornato["rows"] == 2 and tornato["rotation_deg"] == 30.0
    assert "id" not in tornato
    nuovo = one(conn, "SELECT id FROM projects WHERE name = 'Andromeda HOO'")
    assert rows(conn, "SELECT panel, filter_key, goal_s, exposure_s FROM project_goals") == [
        {"panel": 3, "filter_key": "l", "goal_s": 36000.0, "exposure_s": 120.0}
    ]
    assert _di(conn) == {f: (nuovo, 0)}


def test_the_frames_owned_follow_the_panel_geometry_at_the_pole(banco):
    """Vicino al Polo l'ascensione retta corre: il pannello lo dice la proiezione, non la
    differenza di RA."""
    conn, rig = banco
    m = (0.0, 88.5, 45.0, 2, 2)
    p = _progetto(conn, inquadratura=m)
    centri = panel_centers(Framing(*m, 20.0), *CAMPO)
    frame = [_frame(conn, rig, cielo=c) for c in centri]

    gear_usage.write(conn)

    assert [_di(conn)[f] for f in frame] == [(p, n) for n in (1, 2, 3, 4)]
    assert not math.isclose(centri[0][0], centri[1][0], abs_tol=1.0)
