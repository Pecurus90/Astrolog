"""Il cielo fisso della cupola: cosa entra dalle sorgenti e dove finisce. Righe finte, come le
scrive HYG; i file veri li prova `backend/tests/test_api_dome.py`."""

import numpy as np
import pytest

import cielo_cupola as cielo


def _stella(id_, hip, ra_h, dec, mag, **altro):
    return {"id": str(id_), "hip": str(hip), "hd": "", "ra": str(ra_h), "dec": str(dec),
            "mag": str(mag), "ci": "0.5", "proper": "", **altro}  # fmt: skip


def test_the_sun_and_the_faint_stars_stay_out():
    righe = [_stella(0, "", 0, 0, -26.7, proper="Sol"), _stella(1, 1, 1, 10, 6.5),
             _stella(2, 2, 2, 10, 6.51),
             _stella(3, 3, 3, -5, 1.0, proper="Prima", ci="")]  # fmt: skip
    s = cielo.stars(righe)
    assert s["ra_deg"] == [45.0, 15.0]  # hours to degrees, the brightest first
    assert s["magnitude"] == [1.0, 6.5]
    assert s["color_bv"] == [None, 0.5]
    assert s["names"] == [{"star": 0, "name": "Prima"}]


@pytest.mark.parametrize(
    ("nome", "vero"),
    [("Alula Australis", True), ("Alula Australis B", False), ("96 G. Psc", False), ("", False)],
)
def test_what_counts_as_a_star_s_name(nome, vero):
    assert cielo.is_name(nome) is vero


def test_the_middle_crosses_zero_hours_and_the_pole():
    assert cielo.middle([(350, 0), (10, 0)]) == pytest.approx((0, 0), abs=0.01)
    assert cielo.middle([(0, 80), (120, 80), (240, 80)])[1] == 90


def test_a_figure_in_two_pieces_is_named_on_the_larger():
    assert cielo.largest_piece([[1, 2], [8, 9], [3, 4], [2, 3]]) == {1, 2, 3, 4}


def test_a_figure_takes_its_stars_from_hyg_the_unnumbered_one_too():
    """Xi dell'Orsa Maggiore in HYG non ha il numero Hipparcos che la figura chiede."""
    righe = [_stella(1, 10, 1, 0, 3.0), _stella(2, 11, 2, 0, 2.0),
             _stella(3, "", 11.3, 31.5, 4.3, hd="98231")]  # fmt: skip
    figure = [{"id": "CON modern_iau UMa", "lines": [[10, 11], [11, 55203]]}]
    (c,) = cielo.constellations(figure, righe)
    assert (c["code"], c["brightest"]) == ("UMa", 2.0)
    assert c["lines"] == [[(15.0, 0.0), (30.0, 0.0)], [(30.0, 0.0), (169.5, 31.5)]]


def test_the_picture_turns_so_that_right_ascension_grows_to_the_right():
    """La mappa della NASA ha le 0 ore in mezzo e cresce verso sinistra: un punto a 90 gradi."""
    mappa = np.zeros((cielo.HEIGHT * 2, cielo.WIDTH * 2))
    mappa[0:60, cielo.WIDTH // 2 - 60 : cielo.WIDTH // 2] = 1.0  # a quarter from the left: 90 deg
    grigi = cielo.milky_way(mappa)
    righe, colonne = np.nonzero(grigi)
    assert grigi.shape == (cielo.HEIGHT, cielo.WIDTH)
    assert (righe.min(), righe.max()) == (0, 29)
    assert (colonne.min(), colonne.max()) == (cielo.WIDTH // 4, cielo.WIDTH // 4 + 29)
    assert grigi.max() == 255
