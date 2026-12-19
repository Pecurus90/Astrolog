"""Il controllo dei simili (piano 44.3.2.2), visto rosso.

Una funzione nuova che rifa' cio' che ne fa gia' un'altra con parole diverse sfugge a jscpd: qui si
prova che lo strumento la mette in cima ai simili per nome, descrizione e corpo, e che riconosce
come nuove solo le funzioni che il catalogo di partenza non aveva.
"""

import dataclasses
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


def _shaped(item, fields):
    return dataclasses.replace(item, fields=frozenset(fields))


MODELS = "backend/astrolog/api/models.py"
MODEL = _shaped(
    _fn(
        "ArchiveRow",
        "One confirmed object of the archive.",
        "class ArchiveRow(BaseModel):\n    name: str\n    hours: float\n    filters: list[str]\n"
        "    finished: bool\n    start_time: str",
        file=MODELS,
        kind=cc.Kind.CLASS,
    ),
    {"name", "hours", "filters", "finished", "start_time"},
)


def test_a_copied_type_with_other_words_is_owed_by_its_fields(capsys):
    """**La prova che conta.** Un tipo scritto a mano con i campi di una risposta dell'API, parole
    e nomi diversi: per testo non e' fra i 5, per campi si', e senza risposta e' rosso."""
    fields = "name hours filters finished startTime"
    decoys = [
        _fn(f"VoceElenco{i}", "Riga della tabella.", f"type VoceElenco{i} = {{ {fields} }}")
        for i in range(6)
    ]
    copy = _shaped(
        _fn(
            "VoceElenco",
            "Riga della tabella.",
            "type VoceElenco = {\n  name: string\n  hours: number\n  filters: string[]\n"
            "  finished: boolean\n  startTime: string\n}",
            file="frontend/src/Elenco.tsx",
            kind=cc.Kind.TYPE,
        ),
        {"name", "hours", "filters", "finished", "startTime"},
    )
    ranked = simili.rank([copy], [*decoys, MODEL])
    closest = [item for _, item in ranked[copy]]
    assert MODEL not in closest[:5], "not among the five by text"
    assert closest[-1] == MODEL, "after the five by text, by its fields"
    owed = simili.check(ranked, {})
    assert f"frontend/src/Elenco.tsx VoceElenco -> {MODEL.file} ArchiveRow: " in owed
    assert "campi in comune: 5 su 5" in capsys.readouterr().out


def test_few_or_far_fields_are_no_similar():
    """Un campo solo (`name`) o meno di meta' dei campi in comune non e' una forma copiata."""
    one = _shaped(_fn("Named", "Has a name.", "", kind=cc.Kind.CLASS), {"name"})
    far = _shaped(_fn("Far", "Far.", "", kind=cc.Kind.TYPE), {"name", "hours", "a", "b", "c", "d"})
    assert simili.by_fields(one, [MODEL]) == []
    assert simili.by_fields(far, [MODEL]) == []
    near = _shaped(_fn("Near", "Near.", "", kind=cc.Kind.TYPE), {"name", "hours", "filters"})
    assert simili.by_fields(near, [MODEL, far]) == [(0.6, MODEL)]


def test_a_method_is_touched_when_its_code_changes_not_its_docstring():
    """Il corpo di un metodo e' rientrato: il confronto lo legge dentro la sua classe."""
    body = (
        '    def go(self):\n        """{}"""\n        sql = """\nSELECT {}\n"""\n        return sql'
    )
    base = [_fn("A.go", "Old.", body.format("Old.", 1), kind=cc.Kind.METHOD)]
    same = [_fn("A.go", "New.", body.format("New.", 1), kind=cc.Kind.METHOD)]
    other = [_fn("A.go", "Old.", body.format("Old.", 2), kind=cc.Kind.METHOD)]
    assert simili.touched(same, base) == []
    assert [i.name for i in simili.touched(other, base)] == ["A.go"]


def test_a_docstring_in_place_of_pass_or_ellipsis_is_no_rewrite():
    """Dare la descrizione a un metodo di Protocol (`...`) o a un'eccezione (`pass`) non cambia
    il codice: il commit delle descrizioni chiedeva risposte per cinque voci intatte."""
    base = [
        _fn("P.get", "", "    def get(self, key): ...", kind=cc.Kind.METHOD),
        _fn("Oops", "", "class Oops(Exception):\n    pass", kind=cc.Kind.CLASS),
    ]
    current = [
        _fn("P.get", "Key.", '    def get(self, key):\n        """Key."""', kind=cc.Kind.METHOD),
        _fn("Oops", "Raised.", 'class Oops(Exception):\n    """Raised."""', kind=cc.Kind.CLASS),
    ]
    assert simili.touched(current, base) == []


def test_a_type_and_a_function_of_one_name_are_two_items():
    """In TS tipo e valore hanno nomi separati: `type Via` e `function Via` nello stesso file non
    si coprono, e il file intatto non chiede risposte per il tipo."""
    file = "frontend/src/Siti.tsx"
    items = [
        _fn("Via", "Row.", "type Via = { name: string }", file=file, kind=cc.Kind.TYPE),
        _fn("Via", "Row.", "function Via() { return null }", file=file, kind=cc.Kind.COMPONENT),
    ]
    assert simili.touched(items, items) == []


APP_SHEET = "frontend/src/stili/app.css"
DESIGN_SHEET = (
    "/* Card of a row. */\n.al-riga { display: flex; gap: 8px; padding: 4px 8px; color: red }\n"
    "/* Hours of the Moon. */\n.al-luna { white-space: nowrap; font-size: 9px }\n"
)


def test_a_rule_copied_under_another_selector_is_owed_and_meets_only_rules(capsys):
    """**La prova che conta.** Una regola nuova del foglio dell'app che rifa' una regola della
    consegna con un altro selettore e quasi le stesse dichiarazioni: e' fra le simili, e senza
    risposta e' rosso; funzioni e tipi non entrano nel confronto delle regole."""
    design = cc.css_items("frontend/src/stili/consegna/astrolog.css", DESIGN_SHEET)
    sheet = "/* A list line. */\n.app-voce { display: flex; gap: 8px; padding: 4px 8px }\n"
    [new] = cc.css_items(APP_SHEET, sheet)
    ranked = simili.rank([new], [*design, *CATALOGUE, MODEL])
    closest = [item for _, item in ranked[new]]
    assert closest[0].name == ".al-riga"
    assert all(item.kind == cc.Kind.RULE for item in closest)
    assert simili.by_fields(new, [*design, MODEL])[0] == (0.75, design[0])
    owed = simili.check(ranked, {})
    assert f"{APP_SHEET} .app-voce -> frontend/src/stili/consegna/astrolog.css .al-riga: " in owed
    assert "campi in comune: 3 su 4" in capsys.readouterr().out


def test_a_rule_is_touched_by_its_declarations_not_by_its_comment_or_spaces():
    before = cc.css_items(APP_SHEET, "/* Old. */\n.a { gap: 0; color: red }\n")
    reworded = cc.css_items(APP_SHEET, "/* New words. */\n.a {\n  color:  red;\n  gap: 0;\n}\n")
    changed = cc.css_items(APP_SHEET, "/* Old. */\n.a { gap: 1px; color: red }\n")
    assert simili.touched(reworded, before) == []
    assert simili.touched(changed, before) == changed


def test_an_answer_names_a_selector_with_spaces_and_colons():
    line = (
        f"{APP_SHEET} :where(.a) > .b c -> frontend/src/stili/consegna/astrolog.css .x:hover y: "
        "diversa perche' altro stato"
    )
    assert simili.read_answers(line) == {
        (
            f"{APP_SHEET} :where(.a) > .b c",
            "frontend/src/stili/consegna/astrolog.css .x:hover y",
        ): "diversa perche' altro stato"
    }


def test_an_owed_line_with_greek_letters_prints_on_a_windows_pipe(monkeypatch):
    """A cp1252 stdout (Windows pipe) does not stop the check on a description with alpha."""
    import io

    out = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
    monkeypatch.setattr(sys, "stdout", out)
    monkeypatch.setattr(simili, "_git", lambda *a: subprocess_result())
    monkeypatch.setattr(simili.cc, "collect", lambda: [])
    monkeypatch.setattr(simili, "touched", lambda *a: ["x"])
    monkeypatch.setattr(simili, "base_items", lambda *a: [])
    monkeypatch.setattr(simili, "rank", lambda *a: [])
    monkeypatch.setattr(simili, "check", lambda *a: ["bandeScritte -- Hα + OIII: "])
    assert simili.main([]) == 1
    out.flush()
    assert "Hα" in out.buffer.getvalue().decode("utf-8")


def subprocess_result():
    """A git diff that names no file."""
    return dataclasses.make_dataclass("R", [("stdout", str)])("")
