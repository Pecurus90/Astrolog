"""La fine di un giro della pipeline (`pipeline/behind.py`, `_end_of_round`): sei lavori sui
setup e sulle camere, ognuno per conto suo. Uno che cade lo dice nel log, e gli altri girano."""

import logging

import pytest

from astrolog.pipeline import (
    behind,
    frame_judgments,
    frame_suggestions,
    setup_gusts,
    sqm_measure,
)
from astrolog.selection import rewrite as selection_rewrite
from astrolog.spine import guide_limit

ADESSO = "2001-02-03T04:05:06.000Z"
LAVORI = [
    (sqm_measure, "inherit_biases", "bias delle grafie nuove non dati"),
    (frame_suggestions, "rebuild", "regole fra frame non riscritte"),
    (frame_judgments, "rebuild", "giudizi di gruppo non riscritti"),
    (selection_rewrite, "rewrite", "selezione dei frame non riscritta"),
    (setup_gusts, "rebuild", "raffiche dei setup non riscritte"),
    (guide_limit, "rebuild", "guida dei setup non riscritta"),
]


def test_each_work_gets_the_connection_and_the_biases_the_hour(conn, monkeypatch):
    chiamate = []
    for modulo, nome, _ in LAVORI:
        monkeypatch.setattr(modulo, nome, lambda *a, _n=modulo.__name__: chiamate.append((_n, a)))
    behind._end_of_round(conn, ADESSO)
    assert chiamate == [
        (sqm_measure.__name__, (conn, ADESSO)),
        *[(m.__name__, (conn,)) for m, _, _ in LAVORI[1:]],
    ]


@pytest.mark.parametrize(("modulo", "nome", "detto"), LAVORI)
def test_a_work_that_falls_says_which_and_the_others_run(
    conn, monkeypatch, caplog, modulo, nome, detto
):
    girati = []

    def cade(*_):
        raise RuntimeError("giu'")

    for altro, n, _ in LAVORI:
        monkeypatch.setattr(altro, n, lambda *_, _m=altro: girati.append(_m))
    monkeypatch.setattr(modulo, nome, cade)
    with caplog.at_level(logging.WARNING, logger=behind.log.name):
        behind._end_of_round(conn, ADESSO)
    assert len(girati) == len(LAVORI) - 1
    [riga] = [r for r in caplog.records if r.name == behind.log.name]
    assert riga.getMessage() == f"pipeline nuova: {detto}"
    assert riga.exc_info is not None and riga.exc_info[0] is RuntimeError
