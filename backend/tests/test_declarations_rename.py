"""Rinominare o dimenticare un filtro rilegge le grafie scritte, con l'ora del gesto; rinominare
un altro pezzo no (`spine/declarations.py`, `rename` e `forget_filter`)."""

from astrolog.spine import declarations as decl

ADESSO = "2001-02-03T04:05:06.000Z"


def _spia(monkeypatch):
    chiamate = []
    monkeypatch.setattr(decl, "filters_changed", lambda conn, now=None: chiamate.append(now))
    return chiamate


def test_renaming_a_filter_reads_the_spellings_again_at_its_hour(conn, monkeypatch):
    chiamate = _spia(monkeypatch)
    decl.rename(conn, "filter", "Filtro1", "Mio Ha", ADESSO)
    assert chiamate == [ADESSO, ADESSO]  # la regola imparata, poi il nome
    (ora,) = conn.execute(
        "SELECT created_at FROM header_aliases WHERE kind = 'filter' AND target_key = 'Mio Ha'"
    ).fetchone()
    assert ora == ADESSO


def test_renaming_a_camera_reads_no_filter_spelling(conn, monkeypatch):
    chiamate = _spia(monkeypatch)
    decl.rename(conn, "camera", "ASI 2600", "ASI2600MM", ADESSO)
    assert chiamate == []


def test_forgetting_a_filter_reads_the_spellings_again_at_its_hour(conn, monkeypatch):
    chiamate = _spia(monkeypatch)
    decl.forget_filter(conn, "Ha", ADESSO)
    assert chiamate == [ADESSO]
