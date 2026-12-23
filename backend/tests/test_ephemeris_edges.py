"""La finestra del sito: la tabella dei punti col bordo basso e alto, unita al `.hrz`
(planner.md, "L'orizzonte del sito"). Bordo basso il piu' alto dei due; bordo alto solo dai
punti; margine sopra il basso e sotto l'alto.
"""

import numpy as np
import pytest

from astrolog.ephemeris import edges
from astrolog.ephemeris.edges import FREE_DEG, Edge, EdgePoint
from astrolog.ephemeris.horizon import HorizonError, altitude_at

BASSO, ALTO = Edge.LOW, Edge.HIGH
TERRAZZO = "azimut;altezza;bordo\n90;10;basso\n180;20;basso\n100;60;alto\n140;50;alto\n170;60;alto"


def _finestra(testo, margine=0.0, hrz=None):
    return edges.window(hrz, edges.parse_table(testo), margine)


def _alto(finestra, az):
    assert finestra.ceiling is not None
    return altitude_at(finestra.ceiling, az)


def _basso(finestra, az):
    assert finestra.floor is not None
    return altitude_at(finestra.floor, az)


# -- la tabella ---------------------------------------------------------------------------------


def test_a_table_reads_one_point_per_line_and_skips_the_heading():
    assert edges.parse_table(TERRAZZO) == (
        EdgePoint(90, 10, BASSO),
        EdgePoint(100, 60, ALTO),
        EdgePoint(140, 50, ALTO),
        EdgePoint(170, 60, ALTO),
        EdgePoint(180, 20, BASSO),
    )


@pytest.mark.parametrize(
    "riga",
    ["120,5;14,2;basso", "120,5\t14,2\tbasso", "120.5;14.2;Basso", "120.5, 14.2, basso",
     "120.5,14.2,basso", '"120.5","14.2","basso"',
     "120.5 14.2 b", "120,5 14,2 basso", "120.5;14.2;low", "120.5;14.2;L",
     " 120.5 ; 14.2 ; basso ; nota", "120,5;14,2;basso;;", '"120,5";"14,2";"basso"'],
)  # fmt: skip
def test_the_separators_and_the_words_of_a_spreadsheet_all_read(riga):
    """Excel italiano salva `;` e la virgola decimale; senza `;` ne' tab la virgola separa."""
    assert EdgePoint(120.5, 14.2, BASSO) in edges.parse_table(f"{riga}\n0;5;basso")


@pytest.mark.parametrize("parola", ["alto", "ALTO", "a", "high", "h"])
def test_the_words_of_the_high_edge(parola):
    letti = edges.parse_table(f"10;50;{parola}\n20;60;{parola}")
    assert {p.edge for p in letti} == {ALTO}


@pytest.mark.parametrize("testo", ["90 10 60\n180 20 90\n", "90;10;60\n180;20;90;;\n"])
def test_three_numbers_are_azimuth_lowest_and_highest(testo):
    """La terza colonna proposta per il `.hrz` (Target Scheduler PR 6): az min max."""
    assert edges.parse_table(testo) == (
        EdgePoint(90, 10, BASSO),
        EdgePoint(90, 60, ALTO),
        EdgePoint(180, 20, BASSO),
        EdgePoint(180, 90, ALTO),
    )


def test_the_same_azimuth_and_edge_twice_keeps_the_last():
    letti = edges.parse_table("90;10;basso\n90;15;basso\n90;60;alto\n120;60;alto\n180;5;basso")
    assert EdgePoint(90, 15, BASSO) in letti
    assert EdgePoint(90, 10, BASSO) not in letti
    assert EdgePoint(90, 60, ALTO) in letti


def test_a_byte_order_mark_does_not_eat_the_first_point():
    letti = edges.parse_table("﻿90;-90;basso\n180;5;basso")
    assert letti == (EdgePoint(90, -90, BASSO), EdgePoint(180, 5, BASSO))


def test_360_is_north():
    assert EdgePoint(0, 7, BASSO) in edges.parse_table("360;7;basso\n90;7;basso")


@pytest.mark.parametrize(
    "riga", ["361;5;basso", "-1;5;basso", "50;91;alto", "50;-91;basso", "nan;5;basso", "50;x;alto",
             "50;5;mezzo", "50;5", "# 50;5;basso", "50,5 30", "50,5,30,2,basso", "50 10 60 8",
             "50;10;60;X"],
)  # fmt: skip
def test_a_line_that_is_not_a_point_is_skipped(riga):
    """«50,5 30» e' un `.hrz` con la virgola decimale, non un tetto a 30 gradi."""
    assert len(edges.parse_table(f"0;5;basso\n{riga}\n90;7;basso")) == 2


@pytest.mark.parametrize(
    "testo", ["", "90 10\n180 20", "90;10;basso", "90;10;basso\n100;50;alto\n120;50;alto"]
)
def test_an_edge_with_one_point_or_no_edge_at_all_is_unreadable(testo):
    with pytest.raises(HorizonError):
        edges.parse_table(testo)


# -- il bordo basso -----------------------------------------------------------------------------


def test_the_low_edge_of_the_points_goes_straight_from_point_to_point_through_north():
    f = _finestra("330;20;basso\n30;10;basso\n180;30;basso")
    assert _basso(f, 105) == pytest.approx(20)
    assert _basso(f, 0) == _basso(f, 360) == pytest.approx(15)
    assert _basso(f, 345) == pytest.approx(17.5)
    assert _basso(f, 15) == pytest.approx(12.5)
    assert f.ceiling is None


def test_the_jambs_of_a_window_wall_off_everything_behind():
    """Finestra a est, davanzale a 20: gli stipiti sono punti bassi a 90, e dietro e' muro."""
    f = _finestra("59;90;basso\n60;20;basso\n120;20;basso\n121;90;basso")
    assert _basso(f, 90) == 20
    for dietro in (0, 58, 122, 180, 270):
        assert _basso(f, dietro) == 90


PIATTO = ((0.0, 5.0), (360.0, 5.0))


@pytest.mark.parametrize("hrz", [None, PIATTO])
def test_the_low_edge_goes_on_past_its_points_with_a_file_or_without(hrz):
    """Come N.I.N.A. col `.hrz`: gli stipiti a 90 valgono anche con un file accanto."""
    assert _basso(_finestra("60;20;basso\n120;20;basso", hrz=hrz), 270) == 20
    stipiti = "59;90;basso\n60;20;basso\n120;20;basso\n121;90;basso"
    assert _basso(_finestra(stipiti, hrz=hrz), 270) == 90


def test_a_parapet_beside_a_file_ends_with_two_points_at_zero():
    f = _finestra("79;0;basso\n80;45;basso\n100;45;basso\n101;0;basso", hrz=PIATTO)
    assert _basso(f, 90) == _basso(f, 80) == _basso(f, 100) == 45
    for fuori in (0, 79, 101, 270):
        assert _basso(f, fuori) == 5


def test_file_and_points_join_the_higher_of_the_two_wins_everywhere():
    """Si incrociano fra i punti: la spezzata unita passa dall'incrocio, non lo taglia."""
    hrz = ((0.0, 0.0), (180.0, 40.0), (360.0, 0.0))
    f = _finestra("0;20;basso\n120;20;basso\n240;20;basso", hrz=hrz)
    for az in np.arange(0, 360, 0.5):
        assert _basso(f, float(az)) == pytest.approx(max(altitude_at(hrz, float(az)), 20.0))


def test_the_file_alone_has_no_high_edge():
    f = edges.window(((0.0, 5.0), (360.0, 5.0)), (), 0)
    assert f.floor == ((0.0, 5.0), (360.0, 5.0))
    assert f.ceiling is None


def test_only_high_points_leave_no_low_edge():
    assert _finestra("10;50;alto\n30;50;alto").floor is None


@pytest.mark.parametrize(
    ("testo", "linea"),
    [
        ("0;10;b\n90;20;b\n180;10;b", ((0, 10), (90, 20), (180, 10), (360, 10))),
        ("0.5;10;b\n90;10;b\n180;10;b", ((0, 10), (0.5, 10), (90, 10), (180, 10), (360, 10))),
    ],
)
def test_the_line_goes_from_0_to_360_with_each_point_once(testo, linea):
    assert _finestra(testo).floor == linea


@pytest.mark.parametrize(
    ("hrz", "linea"),
    [
        # si toccano in un punto, stanno insieme, corrono a mezzo grado: nessun incrocio in piu'
        (((0.0, 5.0), (90.0, 5.0), (180.0, 9.0), (360.0, 5.0)), {0: 5, 90: 5, 180: 9, 360: 5}),
        (((0.0, 5.0), (360.0, 5.0)), {0: 5, 90: 5, 180: 5, 360: 5}),
        (((0.0, 5.5), (360.0, 5.5)), {0: 5.5, 90: 5.5, 180: 5.5, 360: 5.5}),
    ],
)
def test_two_lines_that_do_not_cross_keep_only_their_points(hrz, linea):
    f = _finestra("0;5;b\n90;5;b\n180;5;b", hrz=hrz)
    assert f.floor == tuple(linea.items())


# -- il bordo alto ------------------------------------------------------------------------------


def test_the_high_edge_holds_between_its_points_and_outside_the_sky_is_free():
    f = _finestra(TERRAZZO)
    assert _alto(f, 100) == 60
    assert _alto(f, 120) == pytest.approx(55)
    assert _alto(f, 170) == 60
    for fuori in (99, 171, 0, 300):
        assert _alto(f, fuori) == FREE_DEG


def test_a_window_across_north_joins_through_north():
    f = _finestra("340;50;alto\n0;40;alto\n20;60;alto")
    assert _alto(f, 350) == pytest.approx(45)
    assert _alto(f, 10) == _alto(f, 370) == pytest.approx(50)
    assert _alto(f, 180) == FREE_DEG


def test_a_courtyard_measured_all_round_has_no_hole():
    """Otto punti ogni 45 gradi: anche fra l'ultimo e il primo c'e' la gronda."""
    f = _finestra("\n".join(f"{az};60;alto" for az in range(0, 360, 45)))
    assert {_alto(f, az) for az in range(360)} == {60}


def test_a_balcony_wider_than_half_a_turn_keeps_its_roof():
    f = _finestra("90;60;alto\n180;60;alto\n300;60;alto")
    assert {_alto(f, az) for az in range(90, 301)} == {60}


def test_points_exactly_half_a_turn_apart_are_joined():
    f = _finestra("60;50;alto\n240;50;alto")
    assert {_alto(f, az) for az in range(360)} == {50}


def test_a_free_direction_inside_the_points_is_a_point_at_the_zenith():
    f = _finestra("0;50;alto\n90;50;alto\n91;90;alto\n180;90;alto\n269;90;alto\n270;50;alto")
    assert _alto(f, 45) == 50
    assert _alto(f, 180) == FREE_DEG


# -- il margine ---------------------------------------------------------------------------------


def test_the_margin_raises_the_low_edge_and_lowers_the_high_one():
    f = _finestra(TERRAZZO, margine=3)
    assert _basso(f, 90) == 13
    assert _alto(f, 140) == 47
    assert _alto(f, 0) == FREE_DEG


def test_the_margin_counts_on_the_file_too():
    f = edges.window(((0.0, 5.0), (360.0, 5.0)), edges.parse_table("80;45;b\n100;45;b"), 3)
    assert (_basso(f, 90), _basso(f, 270)) == (48, 48)
    solo = edges.window(((0.0, 5.0), (360.0, 5.0)), (), 3)
    assert _basso(solo, 270) == 8


def test_the_zenith_is_free_whatever_the_margin():
    f = _finestra("90 10 90\n180 20 90\n", margine=3)
    assert _alto(f, 120) == FREE_DEG


# -- i profili della pagina ---------------------------------------------------------------------


def test_the_profiles_say_each_degree_with_and_without_the_margin():
    p = edges.profiles(None, edges.parse_table(TERRAZZO), 2)
    low, high, da, a = (p[k] for k in ("low_deg", "high_deg", "from_deg", "to_deg"))
    assert low is not None and high is not None and da is not None and a is not None
    assert len(low) == len(high) == 360
    assert (low[135], da[135]) == (15, 17)
    assert (high[120], a[120]) == (55, 53)
    assert (high[99], a[99]) == (None, None)


def test_the_profiles_keep_hundredths_of_a_degree():
    low = edges.profiles(None, edges.parse_table("0;0;b\n90;10;b\n180;0;b"), 0)["low_deg"]
    assert low is not None
    assert low[:3] == [0, 0.11, 0.22]


def test_a_high_edge_at_the_zenith_is_drawn_as_free():
    p = edges.profiles(None, edges.parse_table("0 10 90\n180 10 50"), 2)
    high, a = p["high_deg"], p["to_deg"]
    assert high is not None and a is not None
    assert (high[0], a[0]) == (None, None)
    assert (high[180], a[180]) == (50, 48)


def test_without_an_edge_its_profiles_are_none():
    p = edges.profiles(((0.0, 5.0), (360.0, 5.0)), (), 2)
    assert p["high_deg"] is None and p["to_deg"] is None
    assert p["low_deg"] == [5] * 360 and p["from_deg"] == [7] * 360
