"""I pannelli di un progetto come li fa il Framing Assistant di N.I.N.A. (planner.md, "Mosaico").

`FramingAssistantVM.cs` mette i pannelli sulla griglia dell'immagine, riga per riga dall'alto a
sinistra, a passo `lato x (1 - sovrapposizione)`, e porta ogni spostamento sul cielo con
`Coordinates.Shift`, che di partenza e' **stereografica** (`ShiftStenographic`, Coordinates.cs).
Qui si prova la stessa geometria e il suo inverso: un centro risolto cade nel pannello giusto.
"""

import math

import pytest

from astrolog.spine.project_panels import Framing, panel_centers, panel_of


def _distanza(a, b):
    (ra1, de1), (ra2, de2) = ((math.radians(x), math.radians(y)) for x, y in (a, b))
    c = math.sin(de1) * math.sin(de2) + math.cos(de1) * math.cos(de2) * math.cos(ra1 - ra2)
    return math.degrees(math.acos(min(1.0, c)))


def test_a_single_field_holds_its_centre_and_not_what_is_past_its_edge():
    """Un campo solo, Nord in alto: dentro fino a mezzo lato, fuori appena oltre."""
    campo = Framing(10.0, 41.0, 0.0, 1, 1, 20.0)
    w, h = 1.0, 0.7
    passo_ra = 0.49 / math.cos(math.radians(41.0))

    assert panel_of(campo, w, h, 10.0, 41.0) == 1
    assert panel_of(campo, w, h, 10.0 + passo_ra, 41.0) == 1
    assert panel_of(campo, w, h, 10.0, 41.34) == 1
    assert panel_of(campo, w, h, 10.0 + 0.52 / math.cos(math.radians(41.0)), 41.0) is None
    assert panel_of(campo, w, h, 10.0, 41.36) is None


def test_panels_are_numbered_row_by_row_from_the_top_left_with_east_on_the_left():
    """Angolo 0: Nord in alto, Est a sinistra (planner.md, "Rotazione"). Pannello 1 in alto a
    sinistra, quindi a Nord-Est; il 2 a Nord-Ovest; poi la riga sotto."""
    m = Framing(180.0, 0.0, 0.0, 2, 2, 0.0)
    w = h = 1.0

    assert panel_of(m, w, h, 180.4, 0.4) == 1
    assert panel_of(m, w, h, 179.6, 0.4) == 2
    assert panel_of(m, w, h, 180.4, -0.4) == 3
    assert panel_of(m, w, h, 179.6, -0.4) == 4


def test_turned_ninety_degrees_the_panel_on_the_right_lies_north():
    """L'angolo va dal Nord verso Est: a 90 gradi l'alto dell'immagine guarda a Est, e il pannello
    a destra della riga sta a Nord (in N.I.N.A. la rotazione e' oraria: la sua e' 360 - angolo)."""
    m = Framing(180.0, 0.0, 90.0, 2, 1, 0.0)

    centri = panel_centers(m, 1.0, 1.0)

    assert centri[1][1] == pytest.approx(0.5, abs=1e-3)
    assert centri[0][1] == pytest.approx(-0.5, abs=1e-3)
    assert centri[0][0] == pytest.approx(180.0, abs=1e-9)


def test_a_shift_goes_as_far_as_the_stereographic_projection_says():
    """`ShiftStenographic` legge lo spostamento come coordinata stereografica: d sul piano e'
    2 atan(d / 2) sulla sfera. Tre pannelli di 2 gradi senza sovrapposizione all'equatore."""
    m = Framing(100.0, 0.0, 0.0, 3, 1, 0.0)

    est, mezzo, ovest = panel_centers(m, 2.0, 1.0)

    atteso = math.degrees(2 * math.atan(math.radians(2.0) / 2))
    assert _distanza(mezzo, (100.0, 0.0)) == pytest.approx(0.0, abs=1e-12)
    assert est[0] == pytest.approx(100.0 + atteso, abs=1e-9)
    assert ovest[0] == pytest.approx(100.0 - atteso, abs=1e-9)
    assert est[1] == ovest[1] == pytest.approx(0.0, abs=1e-12)


def test_the_overlap_shortens_the_step_between_panels():
    """Passo = lato x (1 - sovrapposizione), come `panelOverlapWidth` del Framing Assistant."""
    m = Framing(100.0, 0.0, 0.0, 2, 1, 20.0)

    a, b = panel_centers(m, 2.0, 1.0)

    meta = math.degrees(2 * math.atan(math.radians(0.8) / 2))  # ognuno a mezzo passo dal centro
    assert _distanza(a, b) == pytest.approx(2 * meta)


@pytest.mark.parametrize(
    ("ra", "dec", "angolo"),
    [(83.8, -5.4, 0.0), (359.9, 30.0, 37.0), (0.1, -60.0, 151.0), (210.0, 86.0, 300.0)],
)
def test_each_panel_centre_falls_back_in_its_own_panel(ra, dec, angolo):
    """L'andata e il ritorno: ogni centro di pannello torna nel suo, anche a cavallo delle 0h e
    vicino al Polo."""
    m = Framing(ra, dec, angolo, 3, 2, 20.0)

    centri = panel_centers(m, 1.2, 0.8)

    assert [panel_of(m, 1.2, 0.8, r, d) for r, d in centri] == [1, 2, 3, 4, 5, 6]


def test_in_the_overlap_the_nearer_panel_centre_wins():
    """Due pannelli si coprono per il 20%: un centro nella striscia comune va al centro piu'
    vicino, non al primo numero."""
    m = Framing(100.0, 0.0, 0.0, 2, 1, 20.0)

    assert panel_of(m, 2.0, 1.0, 100.0 + 0.05, 0.0) == 1
    assert panel_of(m, 2.0, 1.0, 100.0 - 0.05, 0.0) == 2


def test_the_far_side_of_the_sky_is_in_no_panel():
    """Il punto agli antipodi non ha proiezione: fuori, non un errore."""
    m = Framing(100.0, 10.0, 0.0, 1, 1, 20.0)

    assert panel_of(m, 1.0, 1.0, 280.0, -10.0) is None
