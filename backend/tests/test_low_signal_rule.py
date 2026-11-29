"""Nuvole dentro il gruppo e la regola del terzo (passo 40.7, metodo citato dal manuale di DSPX,
pre-processing.html, tabella 9.2.4 e righe sotto; software-ok: la fonte, mai il codice)."""

import pytest

from astrolog.pipeline.setup_rules import LOW_SIGNAL_SHARE, low_signal_outliers, too_many_to_say


def _group(weights, stars=None):
    return list(weights), list(stars if stars is not None else [400] * len(weights))


def test_a_psf_signal_weight_under_half_the_median_is_low_signal():
    weights, stars = _group([10.0] * 11 + [4.9])
    assert LOW_SIGNAL_SHARE == 0.5
    assert low_signal_outliers(weights, stars) == {11}


def test_half_the_median_exactly_is_not_low_signal():
    weights, stars = _group([10.0] * 11 + [5.0])
    assert low_signal_outliers(weights, stars) == set()


def test_a_frame_without_weight_is_low_signal_by_its_few_stars():
    """Il frame piu' nuvoloso non ha peso (meno di 5 stelle): lo prende l'altra meta', le stelle
    ben sotto la mediana, letta come la soglia relativa del progetto (ADR 0039, una coda)."""
    stars = [400, 410, 420, 430, 440, 450, 460, 470, 480, 490, 500, 3]
    weights = [10.0] * 11 + [None]
    assert low_signal_outliers(weights, stars) == {11}


def test_more_stars_than_usual_is_never_low_signal():
    stars = [400, 410, 420, 430, 440, 450, 460, 470, 480, 490, 500, 5000]
    assert low_signal_outliers([10.0] * 12, stars) == set()


def test_under_ten_frames_the_rule_is_silent():
    weights, stars = _group([10.0] * 8 + [1.0])
    assert low_signal_outliers(weights, stars) == set()


def test_ten_frames_are_enough_and_ten_weights_are_enough():
    """Dieci frame bastano alla regola; dieci pesi bastano alla mediana anche se altri frame non
    ne hanno. Con nove pesi resta la sola soglia delle stelle."""
    assert low_signal_outliers(*_group([10.0] * 9 + [1.0])) == {9}
    assert low_signal_outliers(*_group([10.0] * 9 + [1.0, None, None])) == {9}
    assert low_signal_outliers(*_group([10.0] * 8 + [1.0, None, None, None])) == set()


def test_a_weight_and_a_star_count_go_with_their_own_frame():
    with pytest.raises(ValueError, match="zip"):
        low_signal_outliers([10.0] * 12, [400] * 11)


def test_more_than_a_third_of_the_group_is_the_group_not_accidents():
    assert too_many_to_say(4, 12) is False
    assert too_many_to_say(5, 12) is True
    assert too_many_to_say(0, 0) is False
