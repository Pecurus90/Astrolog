"""Il campo dell'oggetto nel Planner (planner.md, "I giudizi" e "La carta"; tavola v84
Planner:940-965): l'ellisse all'angolo scelto, i pannelli sullo schermo, il seeing delle ore
visibili. Nord in alto, Est a sinistra: x verso Ovest, y verso Sud, in arcmin."""

import math

import pytest

from astrolog.spine import project_panels
from astrolog.spine.planner_frame import Fit, Shape, fit, outline, panels, seeing
from astrolog.spine.project_panels import Framing
from astrolog.spine.rig_numbers import RigCard, field_deg, numbers

RA, DEC = 10.68, 41.27
M31 = Shape(190.0, 60.0, 35.0, RA, DEC)


def _f(rot=0.0, cols=1, rows=1, overlap=20.0, ra=RA, dec=DEC):
    return Framing(ra, dec, rot, cols, rows, overlap)


def test_the_trial_field_is_the_rigs_own_formula():
    camera = {"pixel_size_um": 3.76, "width_px": 6248, "height_px": 4176}
    rig = RigCard(focal_mm=530.0, camera=camera)
    w, h = field_deg(3.76, 6248, 4176, 530.0)
    assert (w, h) == (numbers(rig)["field"]["width"], numbers(rig)["field"]["height"])


def test_the_major_axis_along_the_long_side_fits_and_across_it_asks_a_turn():
    # 3,5 x 2,5 gradi: 190' sta nei 210' del lato lungo, non nei 150' del corto
    assert fit(M31, _f(rot=125.0), 3.5, 2.5) is Fit.FITS  # psi = 35 - 125 = -90
    assert fit(M31, _f(rot=35.0), 3.5, 2.5) is Fit.FITS_ROTATED  # maggiore in verticale


def test_m31_out_of_one_panel_fits_a_two_by_one_mosaic():
    """planner.md:180-181: la prima regola bocciava M 31 nel mosaico 2 x 1."""
    assert fit(M31, _f(rot=125.0), 2.0, 1.4) is Fit.OUT
    assert fit(M31, _f(rot=125.0, cols=2), 2.0, 1.4) is Fit.FITS


def test_without_an_angle_the_major_axis_is_a_circle_and_turning_does_not_help():
    tondo = Shape(160.0, None, None, RA, DEC)
    assert fit(tondo, _f(), 3.0, 2.8) is Fit.FITS
    assert fit(tondo, _f(), 3.0, 2.6) is Fit.OUT  # 160' > 156' del lato corto


def test_without_a_size_nothing_is_judged():
    assert fit(Shape(None, None, None, RA, DEC), _f(), 3.0, 2.0) is Fit.UNKNOWN


def test_a_centre_moved_north_needs_the_long_side_north_south():
    """Campo stretto 1 x 3 gradi, oggetto 1,2 gradi a Nord del centro."""
    stella = Shape(10.0, None, None, RA, DEC)
    centro = _f(dec=DEC - 1.2)
    assert fit(stella, centro, 1.0, 3.0) is Fit.FITS
    assert fit(stella, _f(rot=90.0, dec=DEC - 1.2), 1.0, 3.0) is Fit.FITS_ROTATED
    # ruotato di 30: l'offset nel campo ha una parte lungo la larghezza, 1,2 sin 30 = 0,6 > 0,5
    assert fit(stella, _f(rot=30.0, dec=DEC - 1.2), 1.0, 3.0) is Fit.FITS_ROTATED
    assert fit(stella, _f(rot=20.0, dec=DEC - 1.2), 1.0, 3.0) is Fit.FITS


def test_the_antipode_of_the_centre_is_out():
    stella = Shape(10.0, None, None, RA, DEC)
    assert fit(stella, _f(ra=RA + 180, dec=-DEC), 3.0, 3.0) is Fit.OUT


def test_the_major_axis_points_north_east_at_angle_45():
    """Nord in alto ed Est a sinistra: a PA 45 il maggiore va da in alto a sinistra."""
    punti = outline(Shape(60.0, 10.0, 45.0, RA, DEC), _f())
    x, y = max(punti, key=lambda p: math.hypot(*p))
    assert abs(math.hypot(x, y) - 30.0) < 0.5
    assert x * y > 0 and abs(abs(x) - abs(y)) < 0.5
    nord = outline(Shape(60.0, 10.0, 0.0, RA, DEC), _f())
    x, y = max(nord, key=lambda p: math.hypot(*p))
    assert abs(x) < 0.5 and abs(abs(y) - 30.0) < 0.5


def test_the_ellipse_is_drawn_where_the_object_is():
    punti = outline(Shape(10.0, None, None, RA, DEC), _f(dec=DEC - 1.0))
    cx = sum(p[0] for p in punti) / len(punti)
    cy = sum(p[1] for p in punti) / len(punti)
    assert abs(cx) < 0.1 and abs(cy + 60.0) < 0.2  # a Nord: y negativo


def test_a_turn_of_90_brings_panel_one_south():
    """Il pannello 1 sta a sinistra (Est); girato di 90 in senso antiorario va in basso."""
    p = panels(_f(rot=90.0, cols=2, overlap=0.0), 1.0, 1.0)
    assert len(p) == 2
    cx = sum(x for x, _ in p[0]) / 4
    cy = sum(y for _, y in p[0]) / 4
    assert abs(cx) < 0.5 and abs(cy - 30.0) < 0.5


def test_a_turn_of_30_moves_panel_one_by_its_angle():
    p = panels(_f(rot=30.0, cols=2, overlap=0.0), 1.0, 1.0)
    cx = sum(x for x, _ in p[0]) / 4
    cy = sum(y for _, y in p[0]) / 4
    # a rotazione 0 il pannello 1 e' a (-30, 0); antiorario di 30 sullo schermo: (-26, +15)
    assert abs(cx + 30 * math.cos(math.radians(30))) < 0.3
    assert abs(cy - 30 * math.sin(math.radians(30))) < 0.3


def test_the_panels_are_project_panels_own():
    f = _f(rot=30.0, cols=3, rows=2)
    centri = project_panels.panel_centers(f, 1.2, 0.8)
    sullo_schermo = [project_panels.unshift(_f(), *c) for c in centri]
    for angoli, centro in zip(panels(f, 1.2, 0.8), sullo_schermo, strict=True):
        assert centro is not None
        cx = sum(x for x, _ in angoli) / 4
        cy = sum(y for _, y in angoli) / 4
        assert abs(cx - centro[0] * 60) < 0.05 and abs(cy - centro[1] * 60) < 0.05


ORE = [
    {"at": "2026-12-07T20:00:00+01:00", "seeing_arcsec": 3.0},
    {"at": "2026-12-07T21:00:00+01:00", "seeing_arcsec": 1.0},
    {"at": "2026-12-07T22:00:00+01:00", "seeing_arcsec": None},
    {"at": "2026-12-07T23:00:00+01:00", "seeing_arcsec": 2.0},
    {"at": "2026-12-08T00:00:00+01:00", "seeing_arcsec": 9.0},
]


def test_the_seeing_is_the_mean_of_the_visible_hours_as_in_meteo():
    """Un'ora vale per la mezz'ora attorno al suo istante, come in Progetti; i vuoti si saltano.
    Ore 1, 1, 4": la media 2 come Meteo (meteo.md), non la mediana 1 (#141)."""
    finestra = ("2026-12-07T20:40:00+01:00", "2026-12-07T23:10:00+01:00")
    assert seeing(ORE, [finestra]) == pytest.approx(1.5)  # 1 e 2; le 20 e le 24 fuori
    ore = [
        {"at": f"2026-12-07T2{i}:00:00+01:00", "seeing_arcsec": s} for i, s in enumerate((1, 1, 4))
    ]
    assert seeing(ore, [("2026-12-07T20:00:00+01:00", "2026-12-07T22:00:00+01:00")]) == 2.0


def test_a_short_window_takes_the_hour_around_it():
    finestra = ("2026-12-07T21:10:00+01:00", "2026-12-07T21:20:00+01:00")
    assert seeing(ORE, [finestra]) == pytest.approx(1.0)


def test_two_stretches_leave_out_the_hours_between_them():
    """Dietro un tetto dalle 21:30 alle 22:30: le 21 e le 23 contano, chi tocca solo il bordo no."""
    tratti = [
        ("2026-12-07T20:30:00+01:00", "2026-12-07T21:30:00+01:00"),
        ("2026-12-07T22:30:00+01:00", "2026-12-07T23:30:00+01:00"),
    ]
    assert seeing(ORE, tratti) == pytest.approx(1.5)
    piene = [{**h, "seeing_arcsec": 9.0 if "T22" in h["at"] else h["seeing_arcsec"]} for h in ORE]
    assert seeing(piene, tratti) == pytest.approx(1.5)


def test_no_seeing_in_the_visible_hours_is_none():
    finestra = ("2026-12-07T21:45:00+01:00", "2026-12-07T22:15:00+01:00")
    assert seeing(ORE[2:3], [finestra]) is None
