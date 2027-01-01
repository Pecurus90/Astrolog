"""L'orologio di N.I.N.A. contro cio' che ogni blocco della Ricerca chiede (notte-col-plugin.md,
passo 46.13.7)."""

import pytest

from astrolog.spine.asked_plan import AskedBlock
from astrolog.spine.night_clock import Measure, most_s, unreliable


def _blocco(tipo, nome, inizio):
    return AskedBlock(tipo, nome, inizio, "z", None, (), ())


@pytest.mark.parametrize(
    "tipo, scala, attesa",
    [
        ("transito", None, 1.0),
        ("minimo", 9.0, 1.0),
        ("variabile", None, 1.0),
        ("campagna", None, 1.0),
        ("supernova", None, 1.0),
        ("neo", None, 0.2),
        ("cometa", 1.38, pytest.approx(0.276)),
        ("neo", 8.0, 1.0),
        ("oggetto", 1.0, None),
        ("di_domani", None, None),
    ],
)
def test_how_far_the_clock_may_be(tipo, scala, attesa):
    assert most_s(tipo, scala) == attesa


def test_each_block_takes_the_last_measure_before_it_or_the_first():
    tardi, presto = Measure("20", -3.0, 0.0), Measure("18", 2.0, 0.1)
    blocchi = [_blocco("minimo", "A", "17"), _blocco("minimo", "B", "18"),
               _blocco("minimo", "C", "20"), _blocco("minimo", "A", "19")]  # fmt: skip
    assert unreliable([tardi, presto], blocchi, None) == {presto: ["A", "B"], tardi: ["C"]}
    assert unreliable([], blocchi, None) == {}


def test_one_block_at_ease_does_not_hide_the_next():
    m = Measure("18", 0.25, 0.0)
    blocchi = [_blocco("minimo", "A", "19"), _blocco("neo", "B", "20")]
    assert unreliable([m], blocchi, 1.0) == {m: ["B"]}  # un decimo di pixel: 0,2 s
    assert unreliable([m], blocchi, 1.6) == {}  # 0,32 s


@pytest.mark.parametrize("errore, precisione, male", [(-0.9, 0.1, False), (-0.9, 0.11, True)])
def test_the_error_counts_with_how_sure_it_is(errore, precisione, male):
    m = Measure("18", errore, precisione)
    assert bool(unreliable([m], [_blocco("minimo", "A", "19")], None)) is male
