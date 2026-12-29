"""I numeri della ripresa di un corpo (sistema-solare.md, "Nel campo del setup"): conti a mano con
un C9.25 a f/10 e un sensore da 2,9 micron, 1936 x 1096."""

import math

import numpy as np
import pytest

from astrolog.spine import body_frame
from astrolog.spine.body_frame import Disc, Mosaic, PlanetaryFilter, Zone

SCALA = 206.265 * 2.9 / 2350
CAMPO = (1936 * SCALA, 1096 * SCALA)
SETUP = body_frame.Optics(
    focal_mm=2350, scale_arcsec_px=SCALA, width_arcsec=CAMPO[0], height_arcsec=CAMPO[1], ratio=10
)
PIENA = Disc(diameter_arcsec=1900, lit_fraction=1, bright_limb_deg=0)


def test_a_barlow_stretches_the_focal_and_narrows_the_field():
    due = SETUP.with_factor(2)
    assert (due.focal_mm, due.ratio) == (4700, 20)
    assert due.scale_arcsec_px == pytest.approx(SCALA / 2)
    assert due.width_arcsec == pytest.approx(CAMPO[0] / 2)
    assert due.height_arcsec == pytest.approx(CAMPO[1] / 2)
    assert due.pixel_um == pytest.approx(2.9)
    assert body_frame.Optics(2350, SCALA, *CAMPO, None).with_factor(2).ratio is None


@pytest.mark.parametrize(
    ("filtro", "critico"),
    # 2 x pixel / lunghezza d'onda: 5,8 micron su 0,400, 0,656, 0,889
    [(PlanetaryFilter.NONE, 14.5), (PlanetaryFilter.HA, 8.84), (PlanetaryFilter.CH4, 6.52)],
)
def test_the_critical_ratio_is_two_pixels_over_the_wavelength(filtro, critico):
    assert body_frame.critical_ratio(2.9, filtro) == pytest.approx(critico, abs=0.01)


def test_the_barlow_that_reaches_the_critical_ratio():
    s = body_frame.reached_ratio(SETUP, 10, PlanetaryFilter.NONE)
    assert (s.reached, s.factor_needed) == (False, pytest.approx(1.45))
    con = body_frame.reached_ratio(SETUP.with_factor(1.45), 10, PlanetaryFilter.NONE)
    assert (con.reached, con.factor_needed) == (True, None)
    # senza apertura non c'e' rapporto, quindi nessun giudizio
    ignoto = body_frame.reached_ratio(body_frame.Optics(2350, SCALA, *CAMPO, None), None,
                                 PlanetaryFilter.NONE)  # fmt: skip
    assert (ignoto.reached, ignoto.factor_needed) == (None, None)
    assert ignoto.ratio == pytest.approx(14.5)


@pytest.mark.parametrize(
    ("corpo", "diametro", "secondi"),
    [
        # 3600 P s / (pi D): Giove 9,925 h a 45", Saturno 10,656 h a 20", Marte 24,623 h a 13,8"
        ("jupiter", 45, 3600 * 9.925 * SCALA / (math.pi * 45)),
        ("saturn", 20, 3600 * 10.656 * SCALA / (math.pi * 20)),
        ("mars", 13.8, 3600 * 24.623 * SCALA / (math.pi * 13.8)),
    ],
)
def test_the_longest_video_moves_the_middle_by_a_pixel(corpo, diametro, secondi):
    assert body_frame.longest_clip_s(corpo, diametro, SCALA) == math.floor(secondi)


def test_only_the_three_that_turn_before_our_eyes_have_a_longest_video():
    for corpo in ("sun", "moon", "mercury", "venus", "uranus", "neptune"):
        assert body_frame.longest_clip_s(corpo, 20, SCALA) is None


def test_a_pixel_on_the_moon_is_half_a_kilometre():
    assert body_frame.km_per_px(SCALA, 384400) == pytest.approx(0.474, abs=0.001)


def test_saturn_enters_with_its_rings():
    """Venti secondi di disco, 45 di anelli: in un campo da 30 il disco sta, Saturno no."""
    stretto = body_frame.Optics(2350, SCALA, 60, 30, 10)
    assert body_frame.width_arcsec("saturn", 20) == pytest.approx(45.4, abs=0.1)
    assert body_frame.width_arcsec("jupiter", 45) == 45
    assert body_frame.fits(stretto, "saturn", 20) is False
    assert body_frame.fits(stretto, "mars", 20) is True
    assert body_frame.fits(stretto, "mars", 30) is True


def _copre(tessere, x, y, meta=(CAMPO[0] / 2, CAMPO[1] / 2)):
    return any(
        abs(x - np.mean([p[0] for p in t])) <= meta[0] + 1e-6
        and abs(y - np.mean([p[1] for p in t])) <= meta[1] + 1e-6
        for t in tessere
    )


def test_the_whole_disc_is_covered_and_the_empty_corners_are_not_shot():
    """1900" con passi di 394" e 223": 5 colonne e 9 righe. Con una barlow 2x gli angoli della
    griglia non toccano il disco, e non si riprendono."""
    m = body_frame.mosaic(SETUP, "sun", PIENA, Mosaic())
    assert (m.cols, m.rows) == (5, 9)
    assert m.count == len(m.panels) == 45
    fine = body_frame.mosaic(SETUP.with_factor(2), "sun", PIENA, Mosaic())
    assert fine.count == len(fine.panels) < fine.cols * fine.rows
    assert all(min(math.hypot(x, y) for x, y in t) < 950 + CAMPO[0] / 4 for t in fine.panels)
    for giro in np.linspace(0, 2 * np.pi, 97):
        for r in (0, 500, 949.9):
            assert _copre(m.panels, r * np.cos(giro), r * np.sin(giro))


def test_the_rows_go_down_from_the_top_left_on_the_sun():
    m = body_frame.mosaic(SETUP, "sun", PIENA, Mosaic())
    centri = [tuple(np.mean(t, axis=0)) for t in m.panels]
    assert centri == sorted(centri, key=lambda c: (round(c[1], 3), c[0]))


def test_a_disc_smaller_than_the_field_is_one_panel_in_the_middle():
    m = body_frame.mosaic(SETUP, "sun", Disc(200, 1, 0), Mosaic())
    assert (m.cols, m.rows, m.count) == (1, 1, 1)
    assert np.mean(m.panels[0], axis=0) == pytest.approx([0, 0], abs=1e-6)
    assert m.panels[0][0] == pytest.approx((-CAMPO[0] / 2, -CAMPO[1] / 2))


def test_the_moon_is_shot_only_where_it_is_lit_from_the_terminator():
    """Primo quarto, lembo illuminato a ovest (270 gradi: a destra sullo schermo)."""
    quarto = Disc(1900, 0.5, 270)
    m = body_frame.mosaic(SETUP, "moon", quarto, Mosaic())
    intera = body_frame.mosaic(SETUP, "moon", PIENA, Mosaic())
    assert m.count < intera.count
    centri = np.array([np.mean(t, axis=0) for t in m.panels])
    # nessun pannello tutto nel buio, la meta' illuminata coperta
    assert (centri[:, 0] + CAMPO[0] / 2 > 0).all()
    for y in np.linspace(-940, 940, 21):
        larga = math.sqrt(950**2 - y**2)
        for x in (0.1, larga / 2, larga - 0.1):
            assert _copre(m.panels, x, y)
    # il terminatore sta a x = 0: si parte da li' e ci si allontana
    lontani = np.abs(centri[:, 0]).round(3)
    assert lontani.tolist() == sorted(lontani.tolist())


@pytest.mark.parametrize(
    ("limbo", "verso"), [(0, (0, -1)), (90, (-1, 0)), (180, (0, 1)), (270, (1, 0))]
)
def test_the_lit_side_is_where_the_limb_says(limbo, verso):
    """Nord in alto, est a sinistra: una falce a nord sta in alto."""
    m = body_frame.mosaic(SETUP, "moon", Disc(1900, 0.1, limbo), Mosaic())
    centro = np.mean([np.mean(t, axis=0) for t in m.panels], axis=0)
    assert float(np.dot(centro, verso)) > 200


def test_past_the_quarter_the_terminator_is_beyond_the_middle():
    """Gibbosa al 90%: il terminatore scende a 760" oltre il centro, dal lato in ombra."""
    m = body_frame.mosaic(SETUP, "moon", Disc(1900, 0.9, 270), Mosaic())
    prima = np.mean(m.panels[0], axis=0)
    assert prima[0] < -300
    for y in (-500, 0, 500):
        assert _copre(m.panels, -0.8 * math.sqrt(950**2 - y**2) + 0.1, y)


@pytest.mark.parametrize(
    ("ottica", "illuminata", "camera"),
    [(SETUP.with_factor(2), 0.95, 0), (SETUP, 0.24, 45)],
)
def test_every_panel_the_terminator_crosses_comes_before_the_others(ottica, illuminata, camera):
    """Verso le cuspidi la curva corre lungo l'asse del lembo: conta la distanza vera, non quella
    lungo l'asse. Lembo a ovest: il terminatore e' x = 950 (1 - 2f) cos t, y = 950 sin t."""
    luna = Disc(1900, illuminata, 270)
    m = body_frame.mosaic(ottica, "moon", luna, Mosaic(rotation_deg=camera))
    t = np.linspace(-np.pi / 2, np.pi / 2, 2001)
    curva = 950 * np.stack([(1 - 2 * illuminata) * np.cos(t), np.sin(t)], axis=1)
    distanze = []
    for angoli in np.array(m.panels):
        centro = angoli.mean(axis=0)
        largo, alto = angoli[1] - angoli[0], angoli[3] - angoli[0]
        fuori = []
        for lato in (largo, alto):
            lungo = np.hypot(*lato)
            fuori.append(np.clip(np.abs((curva - centro) @ lato) / lungo - lungo / 2, 0, None))
        distanze.append(np.hypot(*fuori).min())
    assert distanze[0] == 0 < distanze[-1]
    # la curva qui e' campionata a passi di un secondo e mezzo, nel programma di quattro
    assert (np.diff(distanze) > -3).all()
    attraversati = [d == 0 for d in distanze]
    assert attraversati == sorted(attraversati, reverse=True)


def test_a_zone_is_covered_and_no_more():
    zona = Zone(100, -300, 700, -100)
    m = body_frame.mosaic(SETUP, "moon", PIENA, Mosaic(zone=zona))
    assert (m.cols, m.rows, m.count) == (2, 1, 2)
    for x, y in ((100, -300), (700, -300), (100, -100), (700, -100), (400, -200)):
        assert _copre(m.panels, x, y)
    # disegnata al contrario e' la stessa zona
    rovescia = Mosaic(zone=Zone(700, -100, 100, -300))
    assert body_frame.mosaic(SETUP, "moon", PIENA, rovescia) == m


def _tiene(m, dentro):
    """Per ogni pannello, quanti punti di `dentro` (fitti, a passi di 3 secondi) ci cadono."""
    out = []
    for angoli in np.array(m.panels):
        largo, alto = angoli[1] - angoli[0], angoli[3] - angoli[0]
        da = dentro - angoli[0]
        out.append(
            (da @ largo >= 0) & (da @ largo <= largo @ largo)
             & (da @ alto >= 0) & (da @ alto <= alto @ alto)
        )  # fmt: skip
    return np.array(out)


@pytest.mark.parametrize("illuminata", [0.3, 0.8])
@pytest.mark.parametrize("camera", [0, 35])
def test_every_lit_point_is_held_and_every_panel_holds_one(illuminata, camera):
    """Forza bruta: la Luna a punti fitti, lembo a 250 gradi, pannelli piccoli."""
    lato = np.arange(-950, 951, 3.0)
    punti = np.array([(x, y) for x in lato for y in lato])
    a = math.radians(250)
    verso_lembo = punti @ np.array([-math.sin(a), -math.cos(a)]) / 950
    lungo = punti @ np.array([-math.cos(a), math.sin(a)]) / 950
    dentro = lungo**2 + verso_lembo**2 < 1
    curva = (1 - 2 * illuminata) * np.sqrt(np.clip(1 - lungo**2, 0, None))
    luce = punti[dentro & (verso_lembo > curva)]
    m = body_frame.mosaic(
        SETUP.with_factor(2.5), "moon", Disc(1900, illuminata, 250), Mosaic(rotation_deg=camera)
    )
    tiene = _tiene(m, luce)
    assert tiene.any(axis=0).all()
    # una scheggia piu' stretta del passo puo' non avere punti: mai piu' di qualcuna
    assert (~tiene.any(axis=1)).sum() <= 2
    assert m.count is not None and m.count < m.cols * m.rows


@pytest.mark.parametrize("meta", [(600, 60), (60, 600)])
def test_a_turned_zone_leaves_out_the_corners_that_miss_it(meta):
    """Una striscia larga o alta, camera a 40 gradi, pannelli di 60 per 20 secondi."""
    x, y = meta
    zona = np.array([(i, j) for i in np.arange(-x, x + 1, 4.0) for j in np.arange(-y, y + 1, 4.0)])
    piccolo = body_frame.Optics(2350, SCALA, 60, 20, 10)
    chiesto = Mosaic(Zone(-x, -y, x, y), overlap_pct=0, rotation_deg=40)
    m = body_frame.mosaic(piccolo, "sun", PIENA, chiesto)
    tiene = _tiene(m, zona)
    assert tiene.any(axis=0).all() and (~tiene.any(axis=1)).sum() <= 12
    assert m.count is not None and m.count < m.cols * m.rows / 2


def test_a_panel_all_inside_a_wide_zone_is_kept():
    """Campo dieci volte piu' piccolo della zona: quelli di mezzo non toccano nessun bordo."""
    piccolo = body_frame.Optics(2350, SCALA, 100, 100, 10)
    m = body_frame.mosaic(piccolo, "sun", PIENA, Mosaic(Zone(-450, -450, 450, 450), 0))
    assert (m.cols, m.rows, m.count) == (9, 9, 81)
    # il confine e' della zona, da tutte e quattro le parti; fuori no
    dentro = body_frame._inside(
        np.array([(-1, 0), (5, 0), (2, -3), (2, 4), (-1.1, 0), (5.1, 0), (2, -3.1), (2, 4.1)]),
        PIENA, Zone(-1, -3, 5, 4),
    )  # fmt: skip
    assert dentro.tolist() == [True] * 4 + [False] * 4


def test_the_edge_of_the_lit_part_is_inside_it():
    mezza = Disc(20, 0.5, 0)
    punti = np.array([(0, -10), (0, 0), (0, 0.1), (0, -10.1), (3, -1)])
    assert body_frame._inside(punti, mezza, None).tolist() == [True, True, False, False, True]


def test_the_sun_has_no_shadow_whatever_the_disc_says():
    mezzo = body_frame.mosaic(SETUP, "sun", Disc(1900, 0.5, 90), Mosaic())
    assert mezzo == body_frame.mosaic(SETUP, "sun", PIENA, Mosaic())


def test_a_whole_number_of_panels_does_not_ask_one_more():
    zona = Zone(0, 0, CAMPO[0] * 2.6, CAMPO[1])
    m = body_frame.mosaic(SETUP, "sun", PIENA, Mosaic(zona))
    assert (m.cols, m.rows) == (3, 1)
    dieci = body_frame.Optics(2350, SCALA, 10, 10, 10)
    mille = body_frame.mosaic(dieci, "sun", PIENA, Mosaic(Zone(-200, -125, 200, 125), 0))
    assert (mille.cols, mille.rows, mille.count) == (40, 25, 1000)


def test_a_critical_ratio_is_said_also_when_it_is_not_reached():
    s = body_frame.reached_ratio(SETUP, 10, PlanetaryFilter.HA)
    assert (s.ratio, s.reached) == (pytest.approx(8.84, abs=0.01), True)
    assert body_frame.reached_ratio(SETUP, 10, PlanetaryFilter.B).ratio == pytest.approx(
        12.89, abs=0.01
    )
    # l'apertura manca da una parte sola: nessun giudizio lo stesso
    senza = body_frame.Optics(2350, SCALA, *CAMPO, None)
    assert body_frame.reached_ratio(senza, 10, PlanetaryFilter.B).reached is None


def test_a_wider_overlap_asks_more_panels():
    poca = body_frame.mosaic(SETUP, "sun", PIENA, Mosaic(overlap_pct=0))
    molta = body_frame.mosaic(SETUP, "sun", PIENA, Mosaic(overlap_pct=50))
    assert (poca.cols, poca.rows) == (4, 7)
    assert (molta.cols, molta.rows) == (7, 13)


def test_the_camera_turns_the_panels_from_north_to_east():
    """A 90 gradi il lato lungo va da nord a sud: colonne e righe si scambiano sul cielo."""
    m = body_frame.mosaic(SETUP, "sun", PIENA, Mosaic(rotation_deg=90))
    x, y = np.ptp(np.array(m.panels[0]), axis=0)
    assert (x, y) == pytest.approx((CAMPO[1], CAMPO[0]))
    # di 30 gradi l'alto della camera va verso est, cioe' a sinistra
    trenta = body_frame.mosaic(SETUP, "sun", Disc(200, 1, 0), Mosaic(rotation_deg=30))
    alto = np.mean(trenta.panels[0][:2], axis=0)
    assert alto == pytest.approx(
        (-math.sin(math.radians(30)) * CAMPO[1] / 2, -math.cos(math.radians(30)) * CAMPO[1] / 2)
    )


def test_too_many_panels_are_counted_and_not_drawn():
    minuscolo = body_frame.Optics(20000, 0.01, 10, 10, 80)
    m = body_frame.mosaic(minuscolo, "sun", PIENA, Mosaic())
    assert m.panels == [] and m.count is None
    assert m.cols == m.rows == 238
    # un pixel assurdo: la griglia si conta senza costruirla
    assurdo = body_frame.Optics(20000, 1e-9, 1e-9, 1e-9, 80)
    m = body_frame.mosaic(assurdo, "sun", PIENA, Mosaic())
    assert m.panels == [] and m.cols > 1e12
