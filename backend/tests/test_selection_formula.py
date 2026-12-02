"""La formula della Selezione dei frame (tavola v36.3 e v63, `formula()` della pagina): grammatica
chiusa, gli stessi errori della tavola, la misura che manca non tocca il frame."""

import inspect
import sys

import pytest

from astrolog.selection.formula import (
    ExpressionError,
    GroupStat,
    Measure,
    Problem,
    parse,
)

FRAME = {Measure.FWHM: 3.0, Measure.SNR: 200.0, Measure.STARS: 800.0, Measure.ECCENTRICITY: 0.5}
GROUP = {(Measure.FWHM, GroupStat.MEDIAN): 2.5, (Measure.FWHM, GroupStat.DISPERSION): 0.2}


def _lookup(measure: Measure, stat: GroupStat | None) -> float | None:
    if stat is None:
        return FRAME.get(measure)
    return GROUP.get((measure, stat))


def _value(text: str) -> bool | None:
    return parse(text).evaluate(_lookup)


def _problem(text: str) -> Problem:
    with pytest.raises(ExpressionError) as caught:
        parse(text)
    return caught.value.problem


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("FWHM > 2", True),
        ("FWHM < 2", False),
        ("FWHM >= 3", True),
        ("FWHM ≥ 3", True),
        ("FWHM <= 2,9", False),
        ("FWHM / SNR > 0,012", True),  # 0.015
        ("FWHM ÷ SNR > 0.02", False),
        ("FWHM × 2 − 1 > 4,5", True),  # 5
        ("-FWHM < -2", True),
        ("FWHM > FWHM_mediana + 2 * FWHM_dispersione", True),  # 2.9
        ("FWHM > FWHM_mediana + 3 * FWHM_mad", False),  # 3.1, _mad e' sinonimo
        ("FWHM > 2 e SNR < 100", False),
        ("FWHM > 2 o SNR < 100", True),
        ("FWHM > 2 && SNR < 100", False),
        ("FWHM > 2 || SNR < 100", True),
        # «e» prima di «o»: True o (False e False)
        ("FWHM > 2 o SNR < 100 e Stelle < 10", True),
        ("(FWHM > 2 o SNR < 100) e Stelle < 10", False),
        ("Eccentricità > 0,4", True),
        ("eccentricita > 0,6", False),
        ("PSFSignalWeight > 0", None),  # misura che il frame non ha
        ("FWHM / 0 > 1", None),  # divisione per zero: non vale
        ("Fondo > 1 o FWHM > 2", None),  # una misura che manca: la formula non tocca il frame
        ("Fondo + 1 > 0", None),
        ("-Fondo < 0", None),
        ("FWHM - 1 < 2,5", True),  # 2
        ("FWHM > 3", False),  # sul bordo: solo con l'uguale
        ("FWHM < 3", False),
        ("FWHM ≤ 3", True),
        ("FWHM ≥ 3,5", False),
        ("FWHM>=3", True),  # due segni attaccati al numero
        ("FWHM > 2 and SNR < 100", False),
        ("FWHM > 2 OR SNR < 100", True),
    ],
)
def test_the_formula_says_whether_the_frame_goes(text: str, expected: bool | None):
    assert _value(text) is expected


def test_the_formula_names_the_frame_measures_it_uses():
    """Una misura del gruppo (`_mediana`) non e' una misura del frame che manca."""
    assert parse("FWHM / SNR > FWHM_mediana").uses == frozenset({Measure.FWHM, Measure.SNR})


def test_a_group_measure_alone_is_no_frame_measure_used():
    assert parse("SNR > FWHM_mediana").uses == frozenset({Measure.SNR})


def test_the_formula_keeps_its_text_without_the_spaces_around():
    assert parse("  FWHM > 2 ").text == "FWHM > 2"


def test_the_error_reads_problem_and_word():
    with pytest.raises(ExpressionError) as caught:
        parse("xyz > 3")
    assert str(caught.value) == "unknown_measure: xyz"


def test_subframe_selector_names_are_the_same_measures():
    assert parse("SkyRate > 1").uses == parse("Fondoalsecondo > 1").uses == {Measure.SKY_RATE}


@pytest.mark.parametrize(
    ("text", "problem", "word"),
    [
        ("", Problem.EMPTY, ""),
        ("   ", Problem.EMPTY, ""),
        ("xyz > 3", Problem.UNKNOWN_MEASURE, "xyz"),
        ("FWHM_media > 3", Problem.BAD_SUFFIX, "FWHM"),
        ("FWHM > 3 ; SNR", Problem.BAD_SIGN, ";"),
        ("FWHM >", Problem.ENDS_EARLY, ""),
        ("> 3", Problem.MISSING_OPERAND, ">"),
        ("(FWHM > 3", Problem.MISSING_PARENTHESIS, ""),
        ("FWHM > 3 > 2", Problem.TRAILING, ""),
        ("(FWHM > 3) > 2", Problem.ONE_COMPARISON, ""),
        ("(FWHM > 3) + 1 > 2", Problem.ONE_COMPARISON, ""),
        ("FWHM e SNR < 3", Problem.LOGIC_NEEDS_COMPARISONS, "e"),
        ("FWHM > 3 o 2", Problem.LOGIC_NEEDS_COMPARISONS, "o"),
        ("FWHM + 3", Problem.MISSING_COMPARISON, ""),
        ("FWHM 3 > 2", Problem.TRAILING, ""),
    ],
)
def test_a_wrong_formula_says_what_is_wrong(text: str, problem: Problem, word: str):
    with pytest.raises(ExpressionError) as caught:
        parse(text)
    assert caught.value.problem is problem
    assert caught.value.word == word


@pytest.mark.parametrize(
    "text",
    ["(" * 100 + "FWHM" + ")" * 100 + " > 3", "-" * 1000 + "FWHM > 3", "(" * 5000 + "FWHM"],
)
def test_a_formula_nested_too_deep_says_so_and_does_not_break(text: str):
    assert _problem(text) is Problem.TOO_DEEP


@pytest.mark.parametrize("text", ["(" * 100 + "FWHM" + ")" * 100 + " > 3", "-" * 1000 + "FWHM > 3"])
def test_a_formula_too_deep_says_so_even_on_a_short_stack(text: str):
    # mutmut and debuggers add frames to every call: the verdict must not spend the stack
    limit = sys.getrecursionlimit()
    sys.setrecursionlimit(len(inspect.stack()) + 60)
    try:
        assert _problem(text) is Problem.TOO_DEEP
    finally:
        sys.setrecursionlimit(limit)


def test_a_formula_nested_as_deep_as_allowed_still_reads():
    # mutmut wraps each call in 3+ frames: only under it the stack grows, plain runs prove ~90 holds
    limit = sys.getrecursionlimit()
    if "mutmut" in sys.modules:
        sys.setrecursionlimit(limit * 4)
    try:
        assert _value("(" * 40 + "FWHM" + ")" * 40 + " > 2") is True
    finally:
        sys.setrecursionlimit(limit)


@pytest.mark.parametrize(
    "text",
    [
        "-" * 50 + "FWHM < 3",  # fifty signs: the limit itself
        "FWHM > " + "-" * 50 + "3",  # the count starts again after a measure and a sign
        "FWHM - " + "-" * 50 + "1 > 0",  # a minus after a measure takes away, it is no sign
        "(FWHM) - " + "-" * 50 + "1 > 0",  # nor after a closed parenthesis
        " + ".join(["(1)"] * 60) + " > 0",  # a closed parenthesis is no longer open
    ],
)
def test_a_formula_at_the_depth_allowed_reads(text: str):
    parse(text)


@pytest.mark.parametrize(
    "text",
    [
        "-" * 51 + "FWHM < 3",
        "(" * 25 + "FWHM + " + "-" * 26 + "1",  # open parentheses stay open past a measure
    ],
)
def test_a_formula_one_past_the_depth_is_too_deep(text: str):
    assert _problem(text) is Problem.TOO_DEEP


def test_times_and_divide_close_a_word_without_spaces():
    """× e ÷ stanno fra le lettere accentate di Latin-1: la tavola li leggeva dentro la misura."""
    assert _value("FWHM×2 > 5") is True
    assert _value("FWHM÷2 > 5") is False


def test_a_number_with_two_decimal_marks_is_not_read_as_one():
    assert _problem("FWHM > 1,2,3") is Problem.BAD_SIGN
