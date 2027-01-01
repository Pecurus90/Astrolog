"""Qn di Rousseeuw e Croux e la soglia relativa che ne nasce (ADR 0039): la costante e i fattori di
piccolo campione citati, la selezione esatta contro il conto ingenuo, la resistenza agli outlier."""

import math

import numpy as np
import pytest

from astrolog import robust
from astrolog.robust import qn


def _naive(values: list[float]) -> float:
    """Qn senza correzione per n: il k-esimo scarto fra tutte le coppie, contato a mano."""
    x = np.asarray(values, dtype=float)
    i, j = np.triu_indices(len(x), k=1)
    gaps = np.sort(np.abs(x[i] - x[j]))
    h = len(x) // 2 + 1
    return float(gaps[math.comb(h, 2) - 1])


def test_the_constant_is_the_corrected_one():
    """1/(sqrt 2 Phi^-1(5/8)) = 2.219144: il 2.2219 dei primi lavori e' un refuso (robustbase)."""
    from statistics import NormalDist

    exact = 1 / (math.sqrt(2) * NormalDist().inv_cdf(5 / 8))
    assert pytest.approx(exact, abs=1e-5) == robust.QN_CONSTANT
    assert pytest.approx(2.21914) == robust.QN_CONSTANT


def test_the_small_sample_factors_are_robustbase():
    """Fino a 12 la tavola di robustbase 0.99-7, oltre il suo polinomio in 1/n (dispari e pari)."""
    assert robust.small_sample_factor(2) == pytest.approx(0.399356)
    assert robust.small_sample_factor(9) == pytest.approx(0.87344)
    assert robust.small_sample_factor(12) == pytest.approx(0.75743)
    odd = 1 + (1.60188 + (-2.1284 - 5.172 / 13) / 13) / 13
    assert robust.small_sample_factor(13) == pytest.approx(1 / odd)
    even = 1 + (3.67561 + (1.9654 + (6.987 - 77 / 40) / 40) / 40) / 40
    assert robust.small_sample_factor(40) == pytest.approx(1 / even)


@pytest.mark.parametrize("n", [3, 10, 11, 25, 200])
def test_the_selection_matches_every_pair(n: int):
    """La bisezione da' lo stesso scarto del conto su tutte le coppie, anche coi valori ripetuti."""
    rng = np.random.default_rng(n)
    values = np.round(rng.normal(0, 3, n), 1).tolist()
    expected = _naive(values) * robust.QN_CONSTANT * robust.small_sample_factor(n)
    assert qn(values) == pytest.approx(expected, rel=1e-12)


@pytest.mark.parametrize("n", [5, 10, 11, 50])
def test_qn_is_a_sigma_on_a_normal(n: int):
    """Con la correzione per n la media su campioni normali e' sigma, entro 4 errori standard."""
    rng = np.random.default_rng(1993)
    draws = [qn(rng.normal(0, 1, n).tolist()) or 0.0 for _ in range(4000)]
    mean = float(np.mean(draws))
    assert abs(mean - 1) < 4 * float(np.std(draws)) / math.sqrt(len(draws))


def test_outliers_do_not_move_qn():
    """Il 30% di valori assurdi non porta Qn lontano: il punto di rottura e' al 50%."""
    rng = np.random.default_rng(7)
    clean = rng.normal(0, 1, 70).tolist()
    assert qn(clean + [1e6] * 30) == pytest.approx(qn(clean), rel=0.6)


def test_qn_needs_two_values():
    """Uno o nessun valore: nessuna scala. Tutti uguali: scala zero."""
    assert qn([]) is None
    assert qn([4.0]) is None
    assert qn([2.0, 2.0, 2.0]) == 0.0


def test_the_largest_pair_is_counted_despite_rounding():
    """Con -0.5 e 0.1, -0.5 + (0.1 + 0.5) scende sotto 0.1: la coppia piu' larga va contata."""
    assert qn([-0.5, 0.1]) == pytest.approx(0.6 * robust.QN_CONSTANT * 0.399356)
    rng = np.random.default_rng(2)
    for _ in range(2000):
        values = rng.normal(size=int(rng.integers(2, 6))).tolist()
        expected = _naive(values) * robust.QN_CONSTANT * robust.small_sample_factor(len(values))
        assert qn(values) == pytest.approx(expected, rel=1e-12)


def test_the_biweight_fit_of_an_exact_surface_is_the_surface():
    """Residuals all zero, MAD zero: the ordinary fit stands."""
    x = np.linspace(-1.0, 1.0, 50)
    design = np.column_stack([np.ones_like(x), x, x * x])
    assert robust.biweight_fit(design, 1 + 2 * x + 3 * x * x) == pytest.approx([1, 2, 3])


def test_residuals_at_rounding_leave_the_ordinary_fit_alone():
    """A surface met to the last bits: a scale of 1e-16 would weigh rounding as outliers and,
    with every weight at zero, give back zeros. The ordinary fit stands, bit for bit."""
    x = np.linspace(-1.0, 1.0, 32)
    design = np.column_stack([np.ones_like(x), x, x * x])
    y = 3.0 + np.random.default_rng(10).normal(0.0, 1e-15, x.size)
    ordinary = np.linalg.lstsq(design, y, rcond=None)[0]
    assert robust.biweight_fit(design, y).tolist() == ordinary.tolist()


def _chauvenet_one_pass_at_a_time(values: np.ndarray) -> np.ndarray:
    """The definition, a full median and sort each pass: what the run-wise stage must give."""
    x = np.asarray(values, dtype=float)
    kept = np.ones(len(x), dtype=bool)
    for centre, scale, (a, b) in (
        (np.median, robust._deviation_683, robust.MEDIAN_CORRECTION),
        (np.mean, robust._standard_deviation, robust.MEAN_CORRECTION),
    ):
        while (n := int(kept.sum())) > robust.CHAUVENET_MIN:
            here = x[kept]
            mu = float(centre(here))
            sigma = scale(here - mu) / (1 - a * n**-b)
            if sigma <= 0:
                break
            z = np.where(kept, np.abs(x - mu) / sigma, -1.0)
            worst = int(np.argmax(z))
            if n * math.erfc(z[worst] / math.sqrt(2)) >= robust.CHAUVENET_EXPECTED:
                break
            kept[worst] = False
    return kept


def test_robust_chauvenet_keeps_what_the_pass_by_pass_definition_keeps():
    rng = np.random.default_rng(683)
    cases = [rng.lognormal(0, 1.5, 3000), rng.standard_cauchy(2000), rng.normal(0, 1, 7),
             rng.integers(0, 6, 400).astype(float),  # ties everywhere, both ends
             np.concatenate([np.full(50, 3.0), rng.normal(3, 1, 50), [40.0, -34.0]]),  # equidistant
             np.array([1.0, 1.0, 1.0, 1.0, 9.0]), np.array([2.0, 5.0]), np.array([]),
             np.array([1.0, np.nan, 3.0, 4.0, 100.0])]  # fmt: skip
    for values in cases:
        want = _chauvenet_one_pass_at_a_time(values)
        assert np.array_equal(robust.robust_chauvenet(values), want)
