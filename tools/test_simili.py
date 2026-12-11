"""Il controllo dei simili (piano 44.3.2.2), visto rosso.

Una funzione nuova che rifa' cio' che ne fa gia' un'altra con parole diverse sfugge a jscpd: qui si
prova che lo strumento la mette in cima ai simili per nome, descrizione e corpo, e che riconosce
come nuove solo le funzioni che il catalogo di partenza non aveva.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import catalogo_codice as cc
import simili


def _fn(name, description, body, file="backend/astrolog/a.py", kind=cc.Kind.FUNCTION):
    return cc.Item(file, name, kind, description, body)


CATALOGUE = [
    _fn(
        "format_exposure",
        "Exposure time as minutes and seconds.",
        "def format_exposure(seconds):\n    minutes = seconds // 60\n    return f'{minutes}m'",
    ),
    _fn(
        "moon_phase",
        "Illuminated fraction of the Moon.",
        "def moon_phase(when):\n    return illumination(sun_at(when), moon_at(when))",
    ),
    _fn(
        "parse_filter",
        "Filter name normalised to the vocabulary.",
        "def parse_filter(raw):\n    return VOCABULARY.get(raw.strip().lower())",
    ),
    _fn("SKY", "Sky constant.", "SKY = 1", kind=cc.Kind.CONSTANT),
    _fn(
        "durataPosa",
        "Exposure duration in minutes and seconds.",
        "export function durataPosa(seconds) {\n  const minutes = seconds / 60;\n}",
        file="frontend/src/Durata.tsx",
    ),
]


def test_words_split_snake_and_camel_case_and_drop_noise():
    assert simili.words("formatExposure_time HTTPServer") == [
        "format",
        "exposure",
        "time",
        "http",
        "server",
    ]
    assert "return" not in simili.words("return the value")


def test_a_rewrite_with_other_words_comes_first():
    """**La prova che conta.** La stessa cosa riscritta nell'altra lingua e' la prima dei simili."""
    new = CATALOGUE[4]
    ranked = simili.similar(new, CATALOGUE)
    assert ranked[0][1].name == "format_exposure"
    assert all(item.name != new.name for _, item in ranked)
    assert all(item.kind != cc.Kind.CONSTANT for _, item in ranked)
    assert ranked[0][0] > ranked[1][0]


def test_a_same_body_under_another_name_and_no_description_comes_first():
    """Caduta vista sul codice vero: con la media di nome, descrizione e corpo una copia esatta
    di una funzione senza descrizione restava fuori dai 5. Un documento solo per voce la tiene."""
    body = (
        "def {}(text):\n    if not text:\n        return None\n"
        '    return parse(text.replace("Z", "+00:00"))'
    )
    original = _fn("parse_iso", "", body.format("parse_iso"), file="backend/astrolog/clock.py")
    copy = _fn("read_instant", "An instant read back.", body.format("read_instant"))
    ranked = simili.similar(copy, [*CATALOGUE, original])
    assert ranked[0][1] == original


def test_at_most_five_similar():
    many = [
        _fn(f"f{i}", "Does it.", f"def f{i}(): pass", file=f"backend/astrolog/m{i}.py")
        for i in range(9)
    ]
    assert len(simili.similar(many[0], many)) == 5


def test_new_and_rewritten_functions_are_touched_a_new_docstring_or_format_is_not():
    """Una funzione riscritta passa dai simili come una nuova; una che ha solo guadagnato la
    descrizione o un a capo no: il commit delle descrizioni chiederebbe migliaia di risposte."""
    base = [
        _fn("same", "", "def same(x):\n    return x + 1"),
        _fn("rewritten", "Old.", 'def rewritten(x):\n    """Old."""\n    return x'),
        _fn("Same", "", "export function Same() {\n  return 1;\n}", file="frontend/src/S.tsx"),
    ]
    current = [
        _fn("same", "Plus one.", 'def same(x):\n    """Plus one."""\n    return (x\n        + 1)'),
        _fn("rewritten", "Old.", 'def rewritten(x):\n    """Old."""\n    return 2 * x'),
        _fn(
            "Same",
            "One.",
            "// One.\nexport function Same() { return 1 }",
            file="frontend/src/S.tsx",
        ),
        CATALOGUE[4],
    ]
    assert [i.name for i in simili.touched(current, base)] == ["rewritten", "durataPosa"]


def test_a_renamed_text_key_is_not_a_rewrite_a_changed_call_is():
    """Un testo spostato in un'altra chiave non cambia il codice: il gruppo 11 della #141 avrebbe
    chiesto 779 risposte per sole chiavi. Cambiare cosa si passa a `t` resta una riscrittura."""
    tsx = "frontend/src/K.tsx"
    base = [
        _fn("Key", "", 'export function Key() {\n  return t("page.retry")\n}', file=tsx),
        _fn("Args", "", 'export function Args(n) {\n  return t("page.n", { n })\n}', file=tsx),
        _fn(
            "Map",
            "",
            'export function Map(a) {\n  return t(a ? "page.on" : "page.no")\n}',
            file=tsx,
        ),
    ]
    current = [
        _fn("Key", "", 'export function Key() {\n  return t("action.retry")\n}', file=tsx),
        _fn(
            "Args", "", 'export function Args(n) {\n  return t("unit.n", { n: n + 1 })\n}', file=tsx
        ),
        _fn(
            "Map",
            "",
            'export function Map(a) {\n  return t(a ? "unit.on" : "state.no")\n}',
            file=tsx,
        ),
    ]
    assert [i.name for i in simili.touched(current, base)] == ["Args"]


def _ranked():
    return simili.rank([CATALOGUE[4]], CATALOGUE)


NEW = "frontend/src/Durata.tsx durataPosa"


def test_every_similar_without_an_answer_is_owed(capsys):
    """**La prova che conta.** Senza risposta il commit si ferma, da qualunque ricetta arrivi."""
    owed = simili.check(_ranked(), {})
    assert len(owed) == 3, "the three other functions; constants are never similar"
    assert f"{NEW} -> backend/astrolog/a.py format_exposure: " in owed
    assert "nuova: frontend/src/Durata.tsx durataPosa" in capsys.readouterr().out


def test_answered_different_passes_reuse_or_an_empty_reason_does_not():
    others = [other for _, other in _ranked()[CATALOGUE[4]]]
    text = "\n".join(f"{NEW} -> {o.file} {o.name}: diversa perche' altro conto" for o in others)
    assert simili.check(_ranked(), simili.read_answers(text)) == []
    reuse = text.replace("diversa perche' altro conto", "si usa quella", 1)
    assert "la nuova va tolta" in simili.check(_ranked(), simili.read_answers(reuse))[0]
    empty = text.replace("diversa perche' altro conto", "diversa perche'", 1)
    assert len(simili.check(_ranked(), simili.read_answers(empty))) == 1
