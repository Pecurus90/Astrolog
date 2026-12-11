"""I giudizi di gruppo scritti per frame (passo 40.9, ADR 0022, 0039): fuoco peggiore e SNR basso
nella notte, SNR basso e HFD alta per l'oggetto, FWHM al limite del setup; muti sotto 10 frame."""

import math

from astrolog.optics_limits import seeing_floor_arcsec
from astrolog.pipeline import frame_judgments
from conftest import insert_frame, one


def _site_night(conn, date="2024-05-17"):
    if not one(conn, "SELECT COUNT(*) FROM sites"):
        conn.execute(
            "INSERT INTO sites (name, latitude, longitude, timezone, is_default, created_at)"
            " VALUES ('Casa', 45.5, 11.5, 'Europe/Rome', 1, 'ora')"
        )
    conn.execute(
        "INSERT INTO nights (site_id, night_date, created_at) VALUES (1, ?, 'ora')", (date,)
    )
    return one(conn, "SELECT MAX(id) FROM nights")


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


def _object(conn):
    conn.execute("INSERT INTO objects (created_at) VALUES ('ora')")
    return one(conn, "SELECT MAX(id) FROM objects")


class _Shots:
    def __init__(self, conn) -> None:
        self.conn = conn
        self.n = 0

    def shot(
        self,
        rig: int | None,
        night: int | None,
        obj: int | None,
        *,
        hfd: float = 2.0,
        snr: float = 20.0,
        fwhm: float = 2.5,
        scale: float | None = None,
        copy: int | None = None,
    ) -> int:
        self.n += 1
        frame_id = insert_frame(
            self.conn,
            f"j{self.n}",
            rig_id=rig,
            exposure_s=300.0,
            night_id=night,
            object_id=obj,
            copy_of=copy,
        )
        self.conn.execute(
            "INSERT INTO pipeline_measures (frame_id, outcome, measured_at, version, hfd_px, stars,"
            " kept,"
            " background_adu, noise_adu, ceiling_adu, saturated, median_adu, sigma_adu,"
            " entropy_bits, noise_ratio, trails, shape, shape_stars, fwhm_px, sampling_class,"
            " eccentricity, eccentricity_sigma, psf_snr, psf_count, psf_flux_adu,"
            " psf_mean_flux_adu, mstar_adu, nstar_adu, psf_signal_weight)"
            " VALUES (?, 'measured', 'ora', 1, ?, 400, 400, 900, 12, 65535, 0, 900, 12, 5, 0.5, 0,"
            " 'fitted', 50, ?, 'ideal', 0.4, 0.01, ?, 50, 1000, 10, 3, 4, 10)",
            (frame_id, hfd, fwhm, snr),
        )
        if scale is not None:
            self.conn.execute(
                "INSERT INTO pipeline_solutions (frame_id, outcome, ra_deg, dec_deg,"
                " scale_arcsec_px, tried_at) VALUES (?, 'solved', 10, 20, ?, 'ora')",
                (frame_id, scale),
            )
        return frame_id


def _judged(conn):
    out: dict[int, set[str]] = {}
    for frame_id, judgment in conn.execute(
        "SELECT frame_id, judgment FROM pipeline_frame_judgments"
    ):
        out.setdefault(frame_id, set()).add(judgment)
    return out


def test_focus_is_worse_past_five_percent_over_the_best_of_the_night(conn):
    """N.I.N.A.: HFD oltre il 5% del 10° percentile della notte (Marco 29/11: 5% sulle migliori)."""
    shots, rig, obj = _Shots(conn), _rig(conn), _object(conn)
    night = _site_night(conn)
    for n in range(10):
        shots.shot(rig, night, obj, hfd=2.0 + n / 1000)
    soft = shots.shot(rig, night, obj, hfd=2.2)  # 10% over: worse
    edge = shots.shot(rig, night, obj, hfd=2.09)  # 4.5% over: not
    frame_judgments.rebuild(conn)
    judged = _judged(conn)
    assert "focus_worse" in judged[soft]
    assert "focus_worse" not in judged.get(edge, set())


def test_under_ten_frames_of_the_night_nothing_is_judged(conn):
    shots, rig, obj = _Shots(conn), _rig(conn), _object(conn)
    night = _site_night(conn)
    for n in range(8):
        shots.shot(rig, night, obj, hfd=2.0 + n / 1000)
    shots.shot(rig, night, obj, hfd=4.0, snr=1.0)
    frame_judgments.rebuild(conn)
    assert _judged(conn) == {}


def test_low_snr_for_the_night_and_for_the_object(conn):
    shots, rig, obj = _Shots(conn), _rig(conn), _object(conn)
    first, second = _site_night(conn, "2024-05-17"), _site_night(conn, "2024-05-18")
    for n in range(12):
        shots.shot(rig, first, obj, snr=20.0 + n / 10)
        shots.shot(rig, second, obj, snr=30.0 + n / 10)
    weak = shots.shot(rig, second, obj, snr=5.0)
    frame_judgments.rebuild(conn)
    judged = _judged(conn)
    assert {"snr_low_night", "snr_low_object"} <= judged[weak]


def test_a_night_lower_than_the_others_is_low_for_the_object_not_for_itself(conn):
    shots, rig, obj = _Shots(conn), _rig(conn), _object(conn)
    good, veiled = _site_night(conn, "2024-05-17"), _site_night(conn, "2024-05-18")
    for n in range(20):
        shots.shot(rig, good, obj, snr=30.0 + n / 10)
    low = [shots.shot(rig, veiled, obj, snr=10.0 + n / 10) for n in range(10)]
    frame_judgments.rebuild(conn)
    judged = _judged(conn)
    assert all(judged[i] == {"snr_low_object"} for i in low)


def test_high_hfd_for_the_object(conn):
    shots, rig, obj = _Shots(conn), _rig(conn), _object(conn)
    night = _site_night(conn)
    for n in range(12):
        shots.shot(rig, night, obj, hfd=2.0 + n / 100)
    big = shots.shot(rig, night, obj, hfd=5.0)
    frame_judgments.rebuild(conn)
    assert "hfd_high_object" in _judged(conn)[big]


def test_two_setups_of_one_night_are_judged_apart(conn):
    shots, obj = _Shots(conn), _object(conn)
    small, large = _rig(conn), _rig(conn)
    night = _site_night(conn)
    for n in range(10):
        shots.shot(small, night, obj, hfd=2.0 + n / 1000)
        shots.shot(large, night, obj, hfd=4.0 + n / 1000)
    frame_judgments.rebuild(conn)
    assert _judged(conn) == {}


def test_a_copy_and_a_frame_without_object_do_not_vote(conn):
    shots, rig, obj = _Shots(conn), _rig(conn), _object(conn)
    night = _site_night(conn)
    first = shots.shot(rig, night, obj, hfd=2.0)
    for n in range(8):
        shots.shot(rig, night, obj, hfd=2.0 + n / 1000, copy=first)
    for n in range(8):
        shots.shot(rig, night, None, hfd=2.0 + n / 1000)
    shots.shot(rig, night, obj, hfd=3.0)
    frame_judgments.rebuild(conn)
    assert _judged(conn) == {}


def test_a_deleted_frame_is_out_of_every_median_as_in_the_selection(conn):
    """Marco (#141): un frame eliminato e' fuori da ogni mediana, Misure e Selezione."""
    shots, rig, obj = _Shots(conn), _rig(conn), _object(conn)
    night = _site_night(conn)
    shots.shot(rig, night, obj, hfd=2.0)
    for n in range(8):
        gone = shots.shot(rig, night, obj, hfd=2.0 + n / 1000)
        conn.execute("UPDATE frames SET set_aside = 'deleted' WHERE id = ?", (gone,))
    shots.shot(rig, night, obj, hfd=3.0)
    frame_judgments.rebuild(conn)
    assert _judged(conn) == {}


def test_fwhm_under_the_setup_floor_is_at_the_setup_limit(conn):
    """F = diffrazione e pixel in quadratura (ADR 0039) sulla scala risolta del frame."""
    shots, rig, obj = _Shots(conn), _rig(conn, aperture=100.0), _object(conn)
    night = _site_night(conn)
    floor = seeing_floor_arcsec(100.0, 1.0)
    sharp = shots.shot(rig, night, obj, fwhm=(floor - 0.05) / 1.0, scale=1.0)
    plain = shots.shot(rig, night, obj, fwhm=(floor + 0.05) / 1.0, scale=1.0)
    unsolved = shots.shot(rig, night, obj, fwhm=0.5)
    frame_judgments.rebuild(conn)
    judged = _judged(conn)
    assert judged[sharp] == {"at_setup_limit"}
    assert plain not in judged
    assert unsolved not in judged


def test_a_setup_whose_floor_is_over_three_arcsec_is_not_judged(conn):
    """ADR 0022: F oltre 3″, "non giudicabile su questo setup"."""
    shots, rig, obj = _Shots(conn), _rig(conn, aperture=100.0), _object(conn)
    night = _site_night(conn)
    assert seeing_floor_arcsec(100.0, 5.0) > 3.0
    coarse = shots.shot(rig, night, obj, fwhm=0.1, scale=5.0)
    frame_judgments.rebuild(conn)
    assert coarse not in _judged(conn)


def test_the_floor_is_diffraction_and_pixel_in_quadrature():
    airy = 1.029 * 551e-9 / 0.1 * 206264.806
    assert math.isclose(seeing_floor_arcsec(100.0, 1.0), math.hypot(airy, 0.6802), rel_tol=1e-3)
