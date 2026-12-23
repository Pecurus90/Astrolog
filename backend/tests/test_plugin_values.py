"""I valori che manda il plugin N.I.N.A. (notte-col-plugin.md par. 8): cio' che non si legge e'
null, un testo sconosciuto resta, e una riga con lo stesso id si tiene una volta."""

import sqlite3
from dataclasses import dataclass

import pytest
from pydantic import TypeAdapter, ValidationError

from astrolog.api.models_night_events import SentEvent
from astrolog.api.plugin_values import Id, Instant, Number, Positive, Text, Whole
from astrolog.db.keep_once import keep_once


@pytest.mark.parametrize(
    ("tipo", "mandato", "letto"),
    [
        (Text, "  M 31 ", "M 31"), (Text, "   ", None), (Text, 7, None), (Text, "a\ud800b", "a?b"),
        (Number, -1.5, -1.5), (Number, True, None), (Number, "3", None),
        (Number, float("nan"), None), (Number, float("inf"), None), (Number, 1e15, None),
        (Number, -1e15, None), (Number, 9e14, 9e14),
        (Whole, 3.0, 3), (Whole, -2, -2), (Whole, 1.5, None), (Whole, None, None),
        (Positive, 0, 0), (Positive, 0.5, 0.5), (Positive, -0.1, None), (Positive, "x", None),
        (Instant, "2026-12-23T09:16:39.208+01:00", "2026-12-23T08:16:39.208Z"),
        (Instant, "2026-12-23T08:16:39.208", None), (Instant, "ieri", None),
        (Instant, "0001-01-01T00:00:00+05:00", None),
    ],
)  # fmt: skip
def test_what_cannot_be_read_is_null(tipo, mandato, letto):
    assert TypeAdapter(tipo).validate_python(mandato) == letto


@pytest.mark.parametrize("mandato", [None, "", 7])
def test_only_the_id_refuses(mandato):
    assert TypeAdapter(Id).validate_python(" a ") == "a"
    with pytest.raises(ValidationError):
        TypeAdapter(Id).validate_python(mandato)


def test_the_body_becomes_its_row_with_the_plan_s_night():
    evento = SentEvent.model_validate(
        {"id": "a", "night_id": "2026-12-23", "progetto_id": 4, "tipo": "sicuro"}
    ).event()
    assert (evento.id, evento.night_date, evento.project_id, evento.kind) == (
        "a", "2026-12-23", 4, "sicuro")  # fmt: skip
    assert evento.arrived_at.endswith("Z")


def test_a_row_is_kept_once_by_its_id():
    @dataclass
    class Riga:
        id: str
        offset: int

    conn = sqlite3.connect(":memory:")
    conn.execute('CREATE TABLE prova (id TEXT PRIMARY KEY, "offset" INTEGER)')  # ddl-ok: di prova
    assert keep_once(conn, "prova", Riga("a", 1)) is True
    assert keep_once(conn, "prova", Riga("a", 2)) is False
    assert conn.execute("SELECT * FROM prova").fetchall() == [("a", 1)]
    conn.close()
