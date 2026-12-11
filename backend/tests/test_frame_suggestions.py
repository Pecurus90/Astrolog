"""Le regole fra frame scritte a fine giro (passo 40.7): eccentricita' rispetto al setup, nuvole
nel gruppo di DSPX (impostazioni, filtro, posa; notti unite), un suggerimento a frame, il terzo."""

import sqlite3

import pytest

from astrolog.pipeline import frame_suggestions
from astrolog.spine.gear_create import create_filter
from conftest import insert_frame, one


def _rig(conn, focal=560.0):
    conn.execute("INSERT INTO rigs (focal_mm, detected, created_at) VALUES (?, 1, 'ora')", (focal,))
    return one(conn, "SELECT MAX(id) FROM rigs")


def _frame(
    conn: sqlite3.Connection,
    rig_id: int,
    n: int,
    *,
    night: str = "2024-05-17",
    ecc: float = 0.40,
    weight: float = 10.0,
    stars: int = 400,
    copy: int | None = None,
) -> int:
    frame_id = insert_frame(
        conn,
        f"h{rig_id}-{night}-{n}",
        rig_id=rig_id,
        exposure_s=300.0,
        local_night=night,
        copy_of=copy,
    )
    conn.execute(
        "INSERT INTO pipeline_measures (frame_id, outcome, measured_at, version, hfd_px, stars,"
        " kept,"
        " background_adu, noise_adu, ceiling_adu, saturated, median_adu, sigma_adu, entropy_bits,"
        " noise_ratio, trails, shape, shape_stars, fwhm_px, sampling_class, eccentricity,"
        " eccentricity_sigma, psf_snr, psf_count, psf_flux_adu, psf_mean_flux_adu, mstar_adu,"
        " nstar_adu, psf_signal_weight)"
        " VALUES (?, 'measured', 'ora', 1, 2.0, ?, ?, 900, 12, 65535, 0, 900, 12, 5, 0.5, 0,"
        " 'fitted', 50, 2.5, 'ideal', ?, 0.01, 20, 50, 1000, 10, 3, 4, ?)",
        (frame_id, stars, stars, ecc, weight),
    )
    return frame_id


def _suggestions(conn):
    return dict(conn.execute("SELECT frame_id, rule FROM pipeline_frame_suggestions").fetchall())


def _notes(conn):
    return {tuple(r) for r in conn.execute("SELECT rule, rig_id FROM pipeline_group_notes")}


def test_eccentricity_is_judged_on_the_setup_over_every_night(conn):
    rig = _rig(conn)
    for n in range(6):
        _frame(conn, rig, n, night="2024-05-17", ecc=0.40 + n / 100)
        _frame(conn, rig, n, night="2024-05-18", ecc=0.41 + n / 100)
    odd = _frame(conn, rig, 9, night="2024-05-18", ecc=0.90)
    frame_suggestions.rebuild(conn)
    assert _suggestions(conn) == {odd: "eccentricity"}


def test_a_deleted_frame_does_not_vote_as_in_the_selection(conn):
    """Marco (#141): un frame eliminato e' fuori da ogni mediana, Misure e Selezione."""
    rig = _rig(conn)
    for n in range(3):
        _frame(conn, rig, n, ecc=0.40 + n / 100)
    for n in range(3, 12):
        gone = _frame(conn, rig, n, ecc=0.40 + n / 100)
        conn.execute("UPDATE frames SET set_aside = 'deleted' WHERE id = ?", (gone,))
    _frame(conn, rig, 99, ecc=0.90)
    frame_suggestions.rebuild(conn)
    assert _suggestions(conn) == {}


def test_a_bad_night_stands_out_against_the_good_ones(conn):
    """Le notti insieme, come il gruppo di DSPX: una notte intera velata non tace da sola sotto la
    regola del terzo (su LBN 576 di Marco, 1.019 frame: per notte 0 dei 79 che DSPX lascia fuori,
    a notti unite tutti e 79)."""
    rig = _rig(conn)
    for n in range(12):
        _frame(conn, rig, n, night="2024-05-17", ecc=0.40 + n / 100)
    veiled = [
        _frame(conn, rig, n, night="2024-05-18", ecc=0.42 + n / 100, weight=3.0) for n in range(5)
    ]
    frame_suggestions.rebuild(conn)
    assert _suggestions(conn) == dict.fromkeys(veiled, "low_signal")


def test_a_frame_gets_one_suggestion_the_first_one(conn):
    rig = _rig(conn)
    for n in range(11):
        _frame(conn, rig, n, ecc=0.40 + n / 100)
    both = _frame(conn, rig, 11, ecc=0.90, weight=1.0)
    frame_suggestions.rebuild(conn)
    assert _suggestions(conn) == {both: "eccentricity"}


def test_over_a_third_suggested_is_the_group_and_nobody_is(conn):
    rig = _rig(conn)
    for n in range(7):
        _frame(conn, rig, n, ecc=0.40 + n / 100)
    for n in range(7, 12):
        _frame(conn, rig, n, ecc=0.45, weight=1.0)  # five of twelve under half the median
    frame_suggestions.rebuild(conn)
    assert _suggestions(conn) == {}
    assert ("low_signal_is_the_group", rig) in _notes(conn)


def test_a_copy_does_not_vote_and_a_setup_of_long_stars_is_said(conn):
    rig = _rig(conn)
    first = _frame(conn, rig, 0, ecc=0.70)
    for n in range(1, 10):
        _frame(conn, rig, n, ecc=0.70 + n / 1000)
    _frame(conn, rig, 99, ecc=0.70, copy=first)
    frame_suggestions.rebuild(conn)
    assert _notes(conn) == {("elongated_stars", rig)}
    assert _suggestions(conn) == {}


def _settings(conn, frame_id, **columns):
    for name, value in columns.items():
        conn.execute(f'UPDATE frames SET "{name}" = ? WHERE id = ?', (value, frame_id))  # noqa: S608


def test_a_setup_whose_stars_are_all_like_that_is_said_and_the_next_one_still_judged(conn):
    """Oltre un terzo dei frame del primo setup fuori: e' il setup, tace e lo dice. Il setup dopo
    si giudica lo stesso, e il suo frame segnato non riceve un secondo suggerimento."""
    tondo = _rig(conn)
    for n in range(7):
        _frame(conn, tondo, n, ecc=0.40 + n / 100)
    for n in range(7, 12):
        _frame(conn, tondo, n, ecc=0.90)
    dopo = _rig(conn, focal=800.0)
    for n in range(11):
        _frame(conn, dopo, n, ecc=0.40 + n / 100)
    odd = _frame(conn, dopo, 11, ecc=0.90, weight=1.0)  # out on both rules
    frame_suggestions.rebuild(conn)
    assert _suggestions(conn) == {odd: "eccentricity"}
    note = conn.execute(
        'SELECT rig_id, filter_id, exposure_ms, gain, "offset", binning FROM pipeline_group_notes'
        " WHERE rule = 'eccentricity_is_the_group'"
    ).fetchall()
    assert [tuple(r) for r in note] == [(tondo, None, None, None, None, None)]


def test_every_setup_s_suggestions_are_kept_for_the_second_rule(conn):
    """I frame segnati dall'eccentricita' in ogni setup, non solo nell'ultimo, non tornano col
    segnale basso."""
    segnati = []
    for focal in (560.0, 800.0):
        rig = _rig(conn, focal=focal)
        for n in range(11):
            _frame(conn, rig, n, ecc=0.40 + n / 100)
        segnati.append(_frame(conn, rig, 11, ecc=0.90, weight=1.0))
    frame_suggestions.rebuild(conn)
    assert _suggestions(conn) == dict.fromkeys(segnati, "eccentricity")


@pytest.mark.parametrize(
    ("column", "other"),
    [("filter_id", "filtro"), ("exposure_s", 120.0), ("gain", 200), ("offset", 50),
     ("binning", 2)],
)  # fmt: skip
def test_a_dspx_group_is_one_setting_apart_from_the_next(conn, column, other):
    """Filtro, posa, guadagno, offset e binning fanno il gruppo: dodici frame deboli con un'altra
    impostazione sono un altro gruppo, uniforme, e nessuno e' segnato."""
    if other == "filtro":
        other = create_filter(conn, "Ha", "HA", "ora")
    rig = _rig(conn)
    for n in range(12):
        _frame(conn, rig, n, weight=10.0)
    for n in range(12, 24):
        _settings(conn, _frame(conn, rig, n, weight=3.0), **{column: other})
    frame_suggestions.rebuild(conn)
    assert (_suggestions(conn), _notes(conn)) == ({}, set())


def test_a_group_that_is_all_low_does_not_silence_the_next(conn):
    rig = _rig(conn)
    for n in range(7):
        _frame(conn, rig, n, weight=10.0)
    for n in range(7, 12):
        _frame(conn, rig, n, weight=1.0)  # five of twelve: the group, said
    for n in range(12, 23):
        _settings(conn, _frame(conn, rig, n, weight=10.0), gain=200)
    debole = _frame(conn, rig, 23, weight=1.0)
    _settings(conn, debole, gain=200)
    frame_suggestions.rebuild(conn)
    assert _suggestions(conn) == {debole: "low_signal"}
    assert _notes(conn) == {("low_signal_is_the_group", rig)}


def test_the_rules_are_written_again_not_added(conn):
    rig = _rig(conn)
    for n in range(11):
        _frame(conn, rig, n, ecc=0.40 + n / 100)
    odd = _frame(conn, rig, 11, ecc=0.90)
    frame_suggestions.rebuild(conn)
    conn.execute("UPDATE pipeline_measures SET eccentricity = 0.45 WHERE frame_id = ?", (odd,))
    frame_suggestions.rebuild(conn)
    assert _suggestions(conn) == {}
