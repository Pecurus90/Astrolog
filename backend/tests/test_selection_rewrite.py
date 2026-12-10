"""La Selezione dei frame scritta da chi scrive (selezione.md, passo 40.1 C2): gruppi, statistiche,
stato di ogni frame col perche'; la scelta a mano vince; la bozza accanto all'applicato."""

from astrolog.db import config
from astrolog.selection import rewrite
from conftest import insert_frame, one


def _rig(conn, aperture=100.0):
    conn.execute(
        "INSERT INTO instruments (kind, name, aperture_mm, created_at)"
        " VALUES ('optics', 'Ottica ' || (SELECT COUNT(*) FROM instruments), ?, 'ora')",
        (aperture,),
    )
    optics = one(conn, "SELECT MAX(id) FROM instruments")
    conn.execute(
        "INSERT INTO rigs (focal_mm, optics_id, detected, created_at) VALUES (560, ?, 1, 'ora')",
        (optics,),
    )
    return one(conn, "SELECT MAX(id) FROM rigs")


def _object(conn, slug):
    conn.execute("INSERT INTO objects (catalog_slug, created_at) VALUES (?, 'ora')", (slug,))
    return one(conn, "SELECT MAX(id) FROM objects")


class _Shots:
    def __init__(self, conn) -> None:
        self.conn = conn
        self.n = 0

    def shot(
        self, rig, obj, *, fwhm=2.5, snr=20.0, ecc=0.4, trails=0, measured=True, altitude=None
    ):
        self.n += 1
        frame_id = insert_frame(
            self.conn, f"s{self.n}", rig_id=rig, exposure_s=300.0, object_id=obj
        )
        if measured:
            self.conn.execute(
                "INSERT INTO pipeline_measures (frame_id, outcome, measured_at, version, hfd_px,"
                " stars, kept, background_adu, noise_adu, ceiling_adu, saturated, median_adu,"
                " sigma_adu, entropy_bits, noise_ratio, trails, shape, shape_stars, fwhm_px,"
                " sampling_class, eccentricity, eccentricity_sigma, psf_snr, psf_count,"
                " psf_flux_adu, psf_mean_flux_adu, mstar_adu, nstar_adu, psf_signal_weight)"
                " VALUES (?, 'measured', 'ora', 1, 2.0, 400, 400, 900, 12, 65535, 0, 900, 12, 5,"
                " 0.5, ?, 'fitted', 50, ?, 'ideal', ?, 0.01, ?, 50, 1000, 10, 3, 4, 10)",
                (frame_id, trails, fwhm, ecc, snr),
            )
        if altitude is not None:
            self.conn.execute(
                "INSERT INTO pipeline_sky (frame_id, solved, mid_utc, altitude_deg, azimuth_deg,"
                " hour_angle_h, computed_at)"
                " VALUES (?, 1, '2026-12-01T22:00:00.000000+00:00', ?, 180, 0, 'ora')",
                (frame_id, altitude),
            )
        return frame_id

    def steady(self, rig, obj, n=11):
        """n frames all a little different, FWHM 2.50..2.60: Qn small, none out."""
        return [self.shot(rig, obj, fwhm=2.5 + i / 100, snr=20 + i / 10) for i in range(n)]


def _states(conn, draft=0):
    return dict(
        conn.execute("SELECT frame_id, state FROM selection_frames WHERE draft = ?", (draft,))
    )


def _verdicts(conn, frame_id, draft=0):
    return {
        r["rule"]: (r["at_limit"], r["value"], r["bound"])
        for r in conn.execute(
            "SELECT rule, at_limit, value, bound FROM selection_verdicts"
            " WHERE frame_id = ? AND draft = ?",
            (frame_id, draft),
        )
    }


def _choose(conn, frame_id, choice):
    conn.execute(
        "INSERT INTO declarations (entity_type, entity_key, field, value, created_at)"
        " SELECT 'frame', fingerprint, 'choice', ?, 'ora' FROM pipeline_frames WHERE id = ?",
        (choice, frame_id),
    )


def test_a_frame_past_median_plus_qn_is_to_discard_with_its_bound(conn):
    shots, rig, obj = _Shots(conn), _rig(conn), _object(conn, "m31")
    steady = shots.steady(rig, obj)
    soft = shots.shot(rig, obj, fwhm=4.0)
    rewrite.rewrite(conn)
    states = _states(conn)
    assert states[soft] == "discard"
    assert {states[f] for f in steady} == {"kept"}
    _, value, bound = _verdicts(conn, soft)["fwhm"]
    stats = conn.execute(
        "SELECT median, dispersion, n FROM selection_group_stats WHERE measure = 'fwhm'"
    ).fetchone()
    assert value == 4.0
    assert bound == stats["median"] + 2.5 * stats["dispersion"]
    assert stats["n"] == 12


def test_under_ten_frames_the_relative_bound_is_silent(conn):
    shots, rig, obj = _Shots(conn), _rig(conn), _object(conn, "m31")
    shots.steady(rig, obj, n=8)
    soft = shots.shot(rig, obj, fwhm=9.0)
    rewrite.rewrite(conn)
    assert _states(conn)[soft] == "kept"
    assert one(conn, "SELECT dispersion FROM selection_group_stats WHERE measure = 'fwhm'") is None


def test_the_hand_wins_over_the_rules_and_follows_the_fingerprint(conn):
    shots, rig, obj = _Shots(conn), _rig(conn), _object(conn, "m31")
    steady = shots.steady(rig, obj)
    soft = shots.shot(rig, obj, fwhm=4.0)
    _choose(conn, soft, "keep")
    _choose(conn, steady[0], "discard")
    rewrite.rewrite(conn)
    states = _states(conn)
    assert states[soft] == "kept_by_hand"
    assert states[steady[0]] == "discard_by_hand"


def test_a_draft_is_written_beside_the_applied_state(conn):
    shots, rig, obj = _Shots(conn), _rig(conn), _object(conn, "m31")
    shots.steady(rig, obj)
    soft = shots.shot(rig, obj, fwhm=4.0)
    rewrite.rewrite(conn)
    keys = conn.execute("SELECT rig_key, filter_key, group_key FROM selection_groups").fetchone()
    conn.execute(
        "INSERT INTO selection_rules VALUES (?, ?, ?, 1, 'fwhm', 0, 'relative', '>', 2.5)",
        tuple(keys),
    )
    rewrite.rewrite(conn)
    assert _states(conn, 0)[soft] == "discard"
    assert _states(conn, 1)[soft] == "kept"
    assert one(conn, "SELECT draft FROM selection_groups") == 1


def test_the_setup_formula_discards_where_it_is_true(conn):
    shots, rig, obj = _Shots(conn), _rig(conn), _object(conn, "m31")
    shots.steady(rig, obj)
    dim = shots.shot(rig, obj, snr=10.0, fwhm=2.55)
    rewrite.rewrite(conn)
    rig_key = one(conn, "SELECT rig_key FROM selection_groups")
    conn.execute(
        "INSERT INTO selection_formulas VALUES (?, '', '', 0, 'SNR < 15 e FWHM > 2', 1)",
        (rig_key,),
    )
    rewrite.rewrite(conn)
    assert _states(conn)[dim] == "discard"
    assert "formula" in _verdicts(conn, dim)


def test_a_value_rule_switched_on_takes_the_trails(conn):
    shots, rig, obj = _Shots(conn), _rig(conn), _object(conn, "m31")
    shots.steady(rig, obj)
    trail = shots.shot(rig, obj, trails=1, fwhm=2.55)
    rewrite.rewrite(conn)
    assert _states(conn)[trail] == "kept"  # Scie spenta di partenza
    keys = tuple(conn.execute("SELECT rig_key, filter_key FROM selection_groups").fetchone())
    conn.execute(
        "INSERT INTO selection_rules VALUES (?, ?, '', 0, 'trails', 1, 'value', '>', 0)", keys
    )
    rewrite.rewrite(conn)
    assert _states(conn)[trail] == "discard"
    assert _verdicts(conn, trail)["trails"] == (0, 1.0, 0.0)


def test_at_limit_is_on_the_good_side_within_one_qn_and_keeps(conn):
    shots, rig, obj = _Shots(conn), _rig(conn), _object(conn, "m31")
    shots.steady(rig, obj, n=20)
    rewrite.rewrite(conn)
    stats = conn.execute(
        "SELECT median, dispersion FROM selection_group_stats WHERE measure = 'fwhm'"
    ).fetchone()
    bound = stats["median"] + 2.5 * stats["dispersion"]
    near = shots.shot(rig, obj, fwhm=bound - 0.5 * stats["dispersion"])
    rewrite.rewrite(conn)
    assert _states(conn)[near] == "kept"
    assert _verdicts(conn, near)["fwhm"][0] == 1


def test_an_unmeasured_frame_is_in_its_group_and_says_so(conn):
    shots, rig, obj = _Shots(conn), _rig(conn), _object(conn, "m31")
    shots.steady(rig, obj)
    waiting = shots.shot(rig, obj, measured=False)
    rewrite.rewrite(conn)
    assert _states(conn)[waiting] == "not_measured"
    assert one(conn, "SELECT frames - measured FROM selection_groups") == 1


def test_eccentricity_is_against_the_setup_over_every_object(conn):
    """v63 2.2: le stelle le allunga il setup; un oggetto con pochi frame si giudica lo stesso."""
    shots, rig = _Shots(conn), _rig(conn)
    m31, m42 = _object(conn, "m31"), _object(conn, "m42")
    for i in range(12):
        shots.shot(rig, m31, ecc=0.40 + i / 1000)
    long = shots.shot(rig, m42, ecc=0.8)
    rewrite.rewrite(conn)
    rig_key = one(conn, "SELECT rig_key FROM selection_groups LIMIT 1")
    conn.execute(
        "INSERT INTO selection_rules SELECT ?, filter_key, '', 0, 'eccentricity', 1, 'relative',"
        " '>', 2.5 FROM selection_groups GROUP BY filter_key",
        (rig_key,),
    )
    rewrite.rewrite(conn)
    assert _states(conn)[long] == "discard"


def test_the_altitude_row_reads_the_planner_altitude(conn):
    """Issue #141: Impostazione a 20, nebulosa a 25: visibile per il Planner, tenuta qui."""
    config.write(conn, "planner_alt_deg", 20)
    shots, rig, obj = _Shots(conn), _rig(conn), _object(conn, "m31")
    shots.steady(rig, obj)
    low = shots.shot(rig, obj, altitude=15.0, fwhm=2.55)
    high = shots.shot(rig, obj, altitude=25.0, fwhm=2.55)
    rewrite.rewrite(conn)
    keys = tuple(conn.execute("SELECT rig_key, filter_key FROM selection_groups").fetchone())
    conn.execute(
        "INSERT INTO selection_rules VALUES (?, ?, '', 0, 'altitude', 1, 'value', '<', 20)",
        keys,
    )
    rewrite.rewrite(conn)
    states = _states(conn)
    assert states[low] == "discard"
    assert states[high] == "kept"


def test_a_group_in_px_has_no_setup_floor(conn):
    """Un frame solo risolto non mette il gruppo in secondi d'arco: senza scala, niente limite F."""
    shots, rig, obj = _Shots(conn), _rig(conn), _object(conn, "m31")
    solved = shots.shot(rig, obj)
    shots.shot(rig, obj)
    conn.execute(
        "INSERT INTO pipeline_solutions (frame_id, outcome, ra_deg, dec_deg, scale_arcsec_px,"
        " tried_at) VALUES (?, 'solved', 10, 20, 1.5, 'ora')",
        (solved,),
    )
    rewrite.rewrite(conn)
    row = conn.execute("SELECT arcsec, floor_arcsec FROM selection_groups").fetchone()
    assert (row["arcsec"], row["floor_arcsec"]) == (0, None)


def test_two_exposures_are_two_groups(conn):
    shots, rig, obj = _Shots(conn), _rig(conn), _object(conn, "m31")
    shots.steady(rig, obj)
    insert_frame(conn, "other", rig_id=rig, exposure_s=180.0, object_id=obj)
    rewrite.rewrite(conn)
    assert one(conn, "SELECT COUNT(*) FROM selection_groups") == 2
