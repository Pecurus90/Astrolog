"""La rotazione che l'header dice (`fits/header_wcs.py`): convenzione CROTA2 in [0, 360), due
decimali, dalla matrice CD (CROTA2 = atan2(-CD1_2, CD2_2)) o, senza, da CROTA2 e poi CROTA1."""

import math

from astrolog.fits.header_keys import first
from astrolog.fits.header_wcs import wcs_rotation_deg


def _matrice(gradi):
    r = math.radians(gradi)
    return {"CD1_1": math.cos(r), "CD1_2": -math.sin(r), "CD2_1": math.sin(r), "CD2_2": math.cos(r)}


def test_a_negative_angle_of_the_matrix_comes_back_in_range():
    assert wcs_rotation_deg(_matrice(-30.0)) == 330.0


def test_the_angle_of_the_matrix_keeps_two_decimals():
    assert wcs_rotation_deg(_matrice(12.3456)) == 12.35


def test_the_angle_of_crota2_keeps_two_decimals_in_range():
    assert wcs_rotation_deg({"CROTA2": 12.3456}) == 12.35
    assert wcs_rotation_deg({"CROTA2": -0.5}) == 359.5


def test_a_blank_crota2_gives_way_to_crota1():
    assert wcs_rotation_deg({"CROTA2": "  ", "CROTA1": 45.0}) == 45.0


def test_first_skips_blanks_and_takes_the_first_with_a_value():
    assert first({"A": " ", "B": "x", "C": "y"}, "A", "B", "C") == "x"
    assert first({"A": "z"}, "A", "B") == "z"
