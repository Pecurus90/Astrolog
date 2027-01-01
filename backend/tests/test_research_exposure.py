"""La posa di partenza di una serie di Ricerca (passo 44.6.2): quanto regge la stella prima di
arrivare al 65 % del tetto, e quanto segnale resta al minimo, dai frame misurati del setup."""

import math
from dataclasses import replace

import pytest

from astrolog.db.connect import connect
from astrolog.spine import research_exposure as exposure
from conftest import insert_frame
from night_bench import setup


@pytest.fixture
def db(db_path):
    c = connect(db_path)
    yield c
    c.close()


# Un frame da 100 s: stella di magnitudine 20 = 1 ADU, FWHM 3 px, 60.000 ADU fino al tetto.
FRAME = {
    "zero": 20.0,
    "posa": 100.0,
    "fwhm": 3.0,
    "tetto": 65000.0,
    "fondo": 5000.0,
    "rumore": 20.0,
}


def _misurati(db, quanti, *, rig=None, binning=1, colore=0, esito="measured", giorno=10, **k):
    """`quanti` frame col filtro L misurati come `FRAME`, tranne cio' che si dice."""
    m = FRAME | k
    if rig is None:
        rig, _ = setup(db)
    db.execute("INSERT OR IGNORE INTO filters(name, passband, created_at) VALUES('L', 'L', 'ora')")
    filtro = db.execute("SELECT id FROM filters WHERE name = 'L'").fetchone()[0]
    for n in range(quanti):
        f = insert_frame(
            db,
            f"{rig}-{giorno}-{n}",
            rig_id=rig,
            filter_id=filtro,
            exposure_s=m["posa"],
            binning=binning,
            date_obs=f"2026-12-{giorno:02d}T20:{n:02d}:00.000Z",
        )
        db.execute(
            "INSERT INTO pipeline_measures(frame_id, outcome, stars, kept, hfd_px, background_adu,"
            " noise_adu, shape, shape_stars, fwhm_px, eccentricity, sampling_class, ceiling_adu,"
            " saturated, median_adu, sigma_adu, entropy_bits, noise_ratio, trails, measured_at,"
            " version) VALUES(?, 'measured', 40, 40, 3, ?, ?, 'fitted', 40, ?, 0.1, 'ideal', ?, 0,"
            " 1, 1, 1, 0.5, 0, 'ora', 1)",
            (f, m["fondo"], m["rumore"], m["fwhm"], m["tetto"]),
        )
        db.execute(
            "INSERT INTO pipeline_sky(frame_id, solved, computed_at) VALUES(?, 0, 'ora')", (f,)
        )
        buona = esito == "measured"
        db.execute(
            "INSERT INTO pipeline_sqm(frame_id, outcome, catalogue, zero_point_mag,"
            " calibration_stars, sky_adu, colour, computed_at) VALUES(?, ?, 'd50', ?, ?, ?, ?,"
            " 'ora')",
            (f, esito, m["zero"] if buona else None, 9 if buona else None,
             1.0 if buona else None, colore),
        )  # fmt: skip
    return rig


def test_the_reach_is_the_time_to_65_per_cent_and_the_signal_of_a_second(db):
    r = exposure.reach(db, _misurati(db, 10), "L")
    assert r is not None
    # magnitudine 0: 10^8 ADU in 100 s; il pixel piu' luminoso ne ha 4 ln2 / (pi FWHM^2)
    al_secondo = 1e6
    picco = al_secondo * 4 * math.log(2) / (math.pi * 9)
    assert r.full_s == pytest.approx(0.65 * 60000 / picco)
    rumore_1s = 20 / 10 * math.sqrt(math.pi * 4.5**2)
    assert r.snr_1s == pytest.approx(al_secondo / rumore_1s)


@pytest.mark.parametrize(
    "altro", [{"binning": 2}, {"colore": 1}, {"esito": "calibration_failed"}, {"rumore": 0.0},
              {"tetto": 5000.0}]
)  # fmt: skip
def test_frames_that_say_nothing_are_not_read(db, altro):
    assert exposure.reach(db, _misurati(db, 12, **altro), "L") is None


def test_ten_frames_of_this_setup_and_filter_are_needed(db):
    rig = _misurati(db, 9)
    assert exposure.reach(db, rig, "L") is None
    altro, _ = setup(db, ottica="Altra", camera="Altra")
    _misurati(db, 12, rig=altro)
    assert exposure.reach(db, rig, "L") is None
    _misurati(db, 1, rig=rig, giorno=11)
    assert exposure.reach(db, rig, "L") is not None
    assert exposure.reach(db, rig, "R") is None


def test_the_newest_fifty_frames_count(db):
    rig = _misurati(db, 50, giorno=20)
    nuovo = exposure.reach(db, rig, "L")
    _misurati(db, 55, rig=rig, giorno=1, zero=10.0)
    assert exposure.reach(db, rig, "L") == nuovo


# Magnitudine 0: satura in un centesimo di secondo; magnitudine 10: in 100 s.
R = exposure.Reach(full_s=0.01, snr_1s=1e6, fwhm_px=3.0)
# La stessa, ma dalle schede.
STIMA = replace(R, measured=False)


@pytest.mark.parametrize(
    "r, massimo, minimo, serie_h, attesa",
    [
        (STIMA, 10, 11, 20, 60),  # senza frame misurati un minuto al massimo
        (STIMA, 9, 10, 20, 30),  # satura a 39,8 s
        (STIMA, 14, 17, 20, None),  # e si giudica lo stesso chi e' troppo debole
        (R, 10, 11, 0.5, 30),  # 50 frame in mezz'ora
        (R, 10, 11, 20, 90),  # satura a 100 s
        (R, 7.51, 8, 20, 10),  # 10,09 s
        (R, 7.49, 8, 20, None),  # 9,91 s: scintillazione
        (R, 14, 14.83, 20, 300),  # SNR 20 in 300 s: magnitudine 14,84
        (R, 14, 14.85, 20, None),
        (R, 12, 13, 1, 60),  # 72 s di campionamento
    ],
)
def test_the_exposure_neither_saturates_nor_drowns(r, massimo, minimo, serie_h, attesa):
    assert exposure.start_exposure(r, massimo, minimo, serie_h * 3600) == attesa


@pytest.mark.parametrize(
    "r, massimo, minimo, attesa",
    [
        (R, 10, 10, 10),  # un errore di 0,01 mag in un secondo: basta il gradino piu' corto
        (R, 12.5, 12.5, 120),  # 118 s
        (R, 12.0, 12.55, 180),  # conta la piu' debole: 129 s
        (R, 10, 12.55, 90),  # ma non deve saturare: 100 s
        (R, 14, 14, 300),  # non ci arriva: la piu' lunga
        (R, 14, 14.85, None),
        (R, 7.49, 8, None),
        (STIMA, 10, 10, 60),  # non misurata: la piu' lunga che non satura, mai oltre il minuto
        (STIMA, 9, 9, 30),
        (STIMA, 10, 17, None),
    ],
)
def test_a_few_frames_are_no_longer_than_they_need(r, massimo, minimo, attesa):
    assert exposure.few_exposure(r, massimo, minimo) == attesa


@pytest.mark.parametrize("larga, bin_", [(3.0, 1), (5.99, 1), (6.0, 2), (14.0, 2)])
def test_pixels_go_two_by_two_when_a_star_covers_six(larga, bin_):
    """AAVSO: due o tre pixel per stella; sopra sei e' troppo fine, e oltre 2x2 non si va."""
    portata = exposure.Reach(1.0, 1e6, larga)
    assert exposure.binning(portata) == bin_
    assert exposure.binning(replace(portata, measured=False)) == 1


@pytest.mark.parametrize("pieno, troppa", [(9.99, True), (10.0, False)])
def test_a_star_that_just_holds_the_shortest_frame_is_not_too_bright(pieno, troppa):
    assert exposure.too_bright(exposure.Reach(pieno, 1e6, 3.0), 0) is troppa


@pytest.mark.parametrize(
    "massimo, attesa, sfocata",
    [(5.7, None, True), (5.8, 2, True), (7.49, 5, True), (7.51, 10, True), (8.69, 20, True),
     (8.70, 30, False)],
)  # fmt: skip
def test_a_bright_series_gets_short_frames_and_the_defocus(massimo, attesa, sfocata):
    """46.13.7: sotto i 30 s si sfoca; la posa del piano non satura nemmeno a fuoco."""
    assert exposure.start_exposure(R, massimo, 9, 72000, soft=True) == attesa
    assert exposure.too_bright(R, massimo, soft=True) is (attesa is None)
    assert exposure.defocus(R, massimo) is sfocata
    assert exposure.start_exposure(R, massimo, 9, 499, soft=True) is None


def test_frames_out_of_focus_on_purpose_do_not_say_what_a_setup_sees(db):
    rig = _misurati(db, 10)
    db.execute("UPDATE frames SET date_obs = rtrim(date_obs, 'Z')")
    db.execute(
        "INSERT INTO announced_frames (id, filter_key, exposure_s, start_utc, defocused,"
        " arrived_at) SELECT 'a', '', exposure_s, date_obs || 'Z', 1, 'x' FROM frames LIMIT 1"
    )
    assert exposure.reach(db, rig, "L") is None
    db.execute("UPDATE announced_frames SET defocused = 0")
    assert exposure.reach(db, rig, "L") is not None


@pytest.mark.parametrize("secondi, corta", [(499, True), (500, False)])
def test_a_series_without_room_for_fifty_short_frames_is_too_short(secondi, corta):
    assert exposure.too_short(secondi) is corta
