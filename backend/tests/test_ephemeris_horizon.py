"""L'orizzonte del sito letto come lo legge N.I.N.A. (planner.md, "L'orizzonte del sito").

La fonte e' il sorgente di N.I.N.A., `NINA.Core/Model/CustomHorizon.cs` (ramo develop, MPL-2.0,
letto il 6/12/2026): `FromReader_Standard` legge le righe, `GroomHorizonData` chiude i bordi a 0 e
360 gradi, `GetAltitude` interpola in linea retta. Dove N.I.N.A. lascia passare un numero che non
e' un'altezza (NaN, 400 gradi) qui la riga si salta: l'app regge un file sbagliato a mani vuote.
"""

import math

import pytest

from astrolog.ephemeris.horizon import HorizonError, altitude_at, parse_hrz


def test_the_example_in_the_nina_source_reads_as_written():
    letto = parse_hrz("# File Example\n0 10\n90 20\n180 30\n270 20\n360 10\n")

    assert letto.read == 5
    assert letto.points == ((0.0, 10.0), (90.0, 20.0), (180.0, 30.0), (270.0, 20.0), (360.0, 10.0))


def test_between_two_points_the_altitude_is_on_the_straight_line():
    punti = parse_hrz("0 10\n90 20\n180 30\n270 20\n360 10").points

    assert altitude_at(punti, 45) == pytest.approx(15)
    assert altitude_at(punti, 135) == pytest.approx(25)
    assert altitude_at(punti, 90) == pytest.approx(20)


def test_an_azimuth_past_a_turn_reads_as_its_remainder():
    punti = parse_hrz("0 10\n90 20\n180 30\n270 20\n360 10").points

    assert altitude_at(punti, 405) == pytest.approx(15)
    assert altitude_at(punti, -45) == pytest.approx(15)


@pytest.mark.parametrize("riga", ["45 12", "45\t12", "45,12", "45;12", "  45 ,  12  ", "45 ; 12"])
def test_tab_space_comma_and_semicolon_all_separate(riga):
    letto = parse_hrz(f"0 5\n{riga}\n")

    assert (45.0, 12.0) in letto.points


def test_a_comma_is_never_a_decimal_point():
    """N.I.N.A. separa sulla virgola: «45,5 12» sono tre colonne, e la riga si salta."""
    letto = parse_hrz("0 5\n45,5 12\n90 7\n")

    assert letto.read == 2
    assert all(az != 45.5 for az, _ in letto.points)


def test_comments_blank_lines_and_lines_without_two_numbers_are_skipped():
    testo = "# Cima\n\n   \n# 10 80\n0 5\nN 12\n30 abc\n10 20 30\n90 7\n"

    assert parse_hrz(testo).read == 2


def test_the_same_azimuth_twice_keeps_the_last():
    assert (90.0, 40.0) in parse_hrz("0 5\n90 7\n90 40\n").points


def test_fewer_than_two_pairs_is_unreadable():
    with pytest.raises(HorizonError):
        parse_hrz("# solo un punto\n120 15\n")
    with pytest.raises(HorizonError):
        parse_hrz("")
    with pytest.raises(HorizonError):
        parse_hrz("120 15\n120 18\n")


def test_without_zero_and_360_the_point_nearest_an_edge_closes_both():
    """Archi da 33 a 89 gradi: 33 e' piu' vicino a 0 che 89 a 360, il suo valore va ai bordi."""
    letto = parse_hrz("33 10\n60 25\n89 18\n")

    assert letto.read == 3
    assert letto.points[0] == (0.0, 10.0)
    assert letto.points[-1] == (360.0, 10.0)
    assert altitude_at(letto.points, 10) == pytest.approx(10)
    assert altitude_at(letto.points, 224.5) == pytest.approx(14)


def test_the_nearer_edge_wins_from_the_high_side_too():
    punti = parse_hrz("100 10\n350 30\n").points

    assert punti[0] == (0.0, 30.0)
    assert punti[-1] == (360.0, 30.0)


def test_at_the_same_distance_from_the_edges_the_first_point_closes_them():
    punti = parse_hrz("100 10\n260 30\n").points
    assert (punti[0], punti[-1]) == ((0.0, 10.0), (360.0, 10.0))


def test_zero_and_360_both_written_stay_as_written():
    assert parse_hrz("0 8\n360 20\n").points == ((0.0, 8.0), (360.0, 20.0))


def test_the_nadir_and_the_zenith_are_altitudes():
    assert parse_hrz("0 -90\n360 90\n45 -90.5").points == ((0.0, -90.0), (360.0, 90.0))


def test_only_zero_gives_360_and_only_360_gives_zero():
    assert parse_hrz("0 8\n180 20\n").points[-1] == (360.0, 8.0)
    assert parse_hrz("180 20\n360 9\n").points[0] == (0.0, 9.0)


@pytest.mark.parametrize(
    "riga",
    ["nan 10", "45 nan", "inf 10", "45 -inf", "1e999 5", "4_5 5", "٤٥ 5", "-10 5",
     "361 5", "45 91"],
)  # fmt: skip
def test_a_number_that_is_not_a_direction_or_an_altitude_is_skipped(riga):
    letto = parse_hrz(f"0 5\n{riga}\n90 7\n")

    assert letto.read == 2
    assert all(math.isfinite(a) for _, a in letto.points)


def test_a_byte_order_mark_and_windows_line_ends_read_as_text():
    assert parse_hrz("﻿0 5\r\n90 7\r\n").read == 2
