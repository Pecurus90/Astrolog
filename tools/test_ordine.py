"""Order checks with a list that only shrinks (tools/ordine.py)."""

import json
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import catalogo_codice
import catalogo_css
import ordine
import voce

ROOT = str(ordine.ROOT)


def _line(tool, files, text):
    return ordine.Entry(tool, files, text).line()


def test_a_path_from_any_tool_becomes_repo_relative_posix():
    assert (
        ordine.relative("\\\\?\\" + ROOT + "\\backend\\astrolog\\x.py") == "backend/astrolog/x.py"
    )
    assert ordine.relative(ROOT + "/frontend/src/A.tsx") == "frontend/src/A.tsx"
    assert ordine.relative("backend\\astrolog\\x.py") == "backend/astrolog/x.py"


def test_a_jscpd_clone_is_the_sorted_pair_without_lines():
    clone = {
        "format": "tsx",
        "firstFile": {"name": ROOT + "/frontend/src/B.tsx", "start": 9},
        "secondFile": {"name": ROOT + "/frontend/src/A.tsx", "start": 3},
    }
    [entry] = ordine.parse_jscpd({"duplicates": [clone]})
    assert entry.line() == "jscpd\tfrontend/src/A.tsx | frontend/src/B.tsx\ttsx"


def test_every_knip_kind_is_read():
    issue = {
        "file": "src/A.tsx",
        "exports": [{"name": "uno"}],
        "types": [{"name": "Due"}],
        "files": [{"name": "src/A.tsx"}],
        "devDependencies": [],
        "owners": "not a list",
    }
    lines = {e.line() for e in ordine.parse_knip({"issues": [issue]})}
    assert lines == {
        "knip\tfrontend/src/A.tsx\texports uno",
        "knip\tfrontend/src/A.tsx\ttypes Due",
        "knip\tfrontend/src/A.tsx\tfiles src/A.tsx",
    }


def test_vulture_keeps_code_and_drops_fields():
    output = (
        "backend\\astrolog\\a.py:3: unused function 'f' (60% confidence)\n"
        "backend\\astrolog\\a.py:9: unused variable 'campo' (60% confidence)\n"
        "backend\\astrolog\\a.py:12: unused attribute 'row_factory' (60% confidence)\n"
        "backend\\astrolog\\b.py:1: unused class 'K' (60% confidence)\n"
    )
    assert [e.line() for e in ordine.parse_vulture(output)] == [
        "vulture\tbackend/astrolog/a.py\tfunction f",
        "vulture\tbackend/astrolog/b.py\tclass K",
    ]


def test_a_style_is_its_object_text_on_one_line(tmp_path, monkeypatch):
    monkeypatch.setattr(voce, "ROOT", tmp_path)
    source = tmp_path / "A.tsx"
    source.write_text('x\n  <p style={{\n    gap: 2,\n    color: "red" }} />\n', encoding="utf-8")
    message = {
        "ruleId": "no-restricted-syntax",
        "message": "stile: style= solo con --proprieta'.",
        "line": 2,
        "column": 13,
        "endLine": 4,
        "endColumn": 19,
    }
    [entry] = ordine.parse_eslint([{"filePath": str(source), "messages": [message]}])
    assert entry.line() == 'stile\tA.tsx\t{ gap: 2, color: "red" }'


def test_a_sum_is_its_call_head_a_limit_its_rule_without_numbers(tmp_path, monkeypatch):
    monkeypatch.setattr(voce, "ROOT", tmp_path)
    source = tmp_path / "A.tsx"
    source.write_text("const n = righe.reduce((a, r) => a + r.ore * 60 + r.minuti, 0) + 1\n")
    at = {"line": 1, "column": 11, "endLine": 1, "endColumn": 64}
    sum_ = {"ruleId": "no-restricted-syntax", "message": "conti: un conto.", **at}
    limit = {
        "ruleId": "complexity",
        "message": "Function 'Grafico' has a complexity of 45. Maximum allowed is 10.",
        **at,
    }
    entries = ordine.parse_eslint([{"filePath": str(source), "messages": [sum_, limit]}])
    assert [e.line() for e in entries] == [
        "conti\tA.tsx\trighe.reduce((a, r) => a + r.ore * 60 + r.minuti, 0)",
        "limiti\tA.tsx\tcomplexity Function 'Grafico' has a complexity of N",
    ]


def test_a_board_copy_found_by_jscpd_maps_back_to_the_board_in_any_path_form(tmp_path):
    """Nightly #151: jscpd writes the resolved temp path (/private/var on Mac, long names on
    Windows); the copy path in another form must still map back."""
    board = tmp_path / "tavole" / "handoff" / "desktop" / "pagine" / "A.dc.html"
    board.parent.mkdir(parents=True)
    board.write_text("x", encoding="utf-8")
    copy = tmp_path / "altro" / ".." / "tavole"
    report = {"duplicates": [{"format": "markup", "firstFile": {"name": str(board)},
                              "secondFile": {"name": "\\\\?\\" + str(board)}}]}  # fmt: skip
    ordine.back_to_boards(report, copy)
    expected = str(ordine.ROOT / "handoff" / "desktop" / "pagine" / "A.dc.html")
    clone = report["duplicates"][0]
    assert (clone["firstFile"]["name"], clone["secondFile"]["name"]) == (expected, expected)


def test_a_broken_eslint_run_is_not_a_finding(tmp_path):
    source = tmp_path / "A.tsx"
    source.write_text("x\n", encoding="utf-8")
    message = {"ruleId": None, "message": "Parsing error", "line": 1}
    try:
        ordine.parse_eslint([{"filePath": str(source), "messages": [message]}])
    except RuntimeError as error:
        assert "Parsing error" in str(error)
    else:
        raise AssertionError("a parsing error passed as clean")


def _lint(source, name="src/Prova.tsx"):
    """Messages of eslint.ordine.config.js on `source`, read as the file `name` of frontend."""
    command = ordine.node("eslint/bin/eslint.js", "-c", "eslint.ordine.config.js")
    command += ["--no-inline-config", "--format", "json", "--stdin", "--stdin-filename", name]
    done = subprocess.run(
        command, cwd=ordine.FRONTEND, input=source, capture_output=True, encoding="utf-8"
    )
    return [
        (m["ruleId"], m["message"].split(":")[0]) for m in json.loads(done.stdout)[0]["messages"]
    ]


def test_each_frontend_rule_is_red_on_a_new_violation():
    """**La prova che conta.** Ogni controllo nuovo dell'ESLint dell'ordine prende una violazione
    scritta apposta, e lascia passare cio' che la regola permette."""
    allowed = (
        "export function A({ p }: { p: number }) {\n"
        '  return <p style={{ "--peso": p } as React.CSSProperties}>{p}</p>\n}\n'
    )
    assert _lint(allowed) == []
    for style in ("{{ gap: 2 }}", '{{ "--n": 1, width: w }}', "{fatto(r)}", "{{ ...VIA }}"):
        assert _lint(f"export const B = () => <p style={style} />\n") == [
            ("no-restricted-syntax", "stile")
        ], style
    for sum_ in ("r.reduce((a, b) => a + b, 0)", "r.toSorted()", "Math.max(...r)", "s / r.length"):
        assert _lint(f"export const C = () => <p>{{{sum_}}}</p>\n") == [
            ("no-restricted-syntax", "conti")
        ], sum_
    branches = "".join(f"  if (a === {i}) return {i}\n" for i in range(11))
    assert _lint(f"export function d(a: number) {{\n{branches}  return 0\n}}\n", "src/d.ts") == [
        ("complexity", "Function 'd' has a complexity of 12. Maximum allowed is 10.")
    ]
    assert _lint("export function e(a, b, c, d, f, g) { return a }\n", "src/e.ts") == [
        ("max-params", "Function 'e' has too many parameters (6). Maximum allowed is 5.")
    ]


SHEET_APP = "frontend/src/stili/app.css"


def test_an_app_rule_like_another_of_two_declarations_is_listed_one_is_not():
    design = "frontend/src/stili/consegna/astrolog.css"
    rules = [
        *catalogo_css.rules(SHEET_APP, ".a { gap: 0; color: red }\n.u { display: none }"),
        *catalogo_css.rules(design, ".b { color: red; gap: 0 }\n.v { display: none }"),
        *catalogo_css.rules(design, ".c { color: red; gap: 0 }"),
    ]
    assert [e.line() for e in ordine.same_rules(rules)] == [
        f"regole\t{SHEET_APP}\t.a = {design} .b",
        f"regole\t{SHEET_APP}\t.a = {design} .c",
    ]


def test_a_hand_written_type_with_a_backend_class_fields_is_listed():
    item = catalogo_codice.Item
    kind = catalogo_codice.Kind
    model = item("backend/astrolog/m.py", "Row", kind.CLASS, "R.", "", frozenset({"a", "b_c"}))
    copy = item("frontend/src/A.tsx", "Riga", kind.TYPE, "R.", "", frozenset({"a", "bC"}))
    more = item("frontend/src/A.tsx", "Altro", kind.TYPE, "R.", "", frozenset({"a", "bC", "d"}))
    entries = ordine.same_shapes([model, copy, more])
    assert [e.line() for e in entries] == [
        "forme\tfrontend/src/A.tsx\tRiga = backend/astrolog/m.py Row"
    ]


def test_a_first_measure_adds_a_new_tool_once(tmp_path, monkeypatch):
    path = tmp_path / "elenco.txt"
    path.write_text("# intestazione\nknip\ta.ts\texports x\n", encoding="utf-8")
    entry = ordine.Entry("fogli", ("b.css",), "foglio")
    monkeypatch.setitem(ordine.TOOLS, "fogli", lambda: [entry])
    assert ordine.first_measure("fogli", path) == 1
    assert path.read_text(encoding="utf-8").splitlines() == [
        "# intestazione",
        "fogli\tb.css\tfoglio",
        "knip\ta.ts\texports x",
    ]
    assert ordine.first_measure("fogli", path) == -1, "listed once: the list only shrinks"
    assert ordine.first_measure("knip", path) == -1
    assert ordine.first_measure("nessuno", path) == -1


def test_stylelint_drops_the_line_reference():
    warning = {
        "rule": "no-duplicate-selectors",
        "text": 'Unexpected duplicate selector ".a", first used at line 4',
    }
    [entry] = ordine.parse_stylelint(
        [{"source": ROOT + "/frontend/src/stili/app.css", "warnings": [warning]}]
    )
    assert entry.text == 'no-duplicate-selectors Unexpected duplicate selector ".a"'


def test_a_stylelint_finding_has_no_line_and_no_scoped_form():
    text = (
        'Expected selector ".a" (":where(:scope) .a") to come before selector'
        ' "[data-x="y"] .a" (":where(:scope) [data-x="y"] .a"), at line 443'
        " (no-descending-specificity)"
    )
    warning = {"rule": "no-descending-specificity", "text": text}
    [entry] = ordine.parse_stylelint(
        [{"source": ROOT + "/frontend/src/stili/app.css", "warnings": [warning]}]
    )
    assert entry.text == (
        'no-descending-specificity Expected selector ".a" to come before selector'
        ' "[data-x="y"] .a" (no-descending-specificity)'
    )


def test_a_style_on_a_board_names_its_text_without_the_line():
    board = "handoff/desktop/pagine/componenti/SezioneCrediti.dc.html"
    line = (Path(ROOT) / board).read_text(encoding="utf-8").splitlines()[0]
    column = line.find("<") + 1
    message = {"ruleId": "no-inline-style", "line": 1, "column": column, "size": 5}
    [entry] = ordine.parse_html_validate([{"filePath": ROOT + "/" + board, "messages": [message]}])
    assert entry == ordine.Entry(
        "tavole-stili", (board,), "no-inline-style " + line[column - 1 :][:5]
    )


def test_board_code_keeps_a_colour_and_drops_a_limit_s_numbers(tmp_path, monkeypatch):
    # the boards hold no colour any more: a board of its own
    board = tmp_path / "x.js"
    board.write_text("const a = 1;\nconst c = '#e9a23b';\n", encoding="utf-8")
    monkeypatch.setattr(ordine, "relative", str)
    colour = {"ruleId": "no-restricted-syntax", "line": 2, "column": 11}
    colour |= {"endLine": 2, "endColumn": 20, "message": "colore: x"}
    limit = {"ruleId": "complexity", "message": "Function 'f' has a complexity of 12. Maximum 10."}
    entries = ordine.parse_board_code([{"filePath": str(board), "messages": [colour, limit]}])
    assert [entry.text for entry in entries] == [
        "colore '#e9a23b'",
        "complexity Function 'f' has a complexity of N",
    ]


def test_a_new_entry_and_a_gone_one_are_both_red():
    baseline = Counter(
        [_line("knip", ("a.ts",), "exports x"), _line("knip", ("a.ts",), "exports y")]
    )
    found = Counter([_line("knip", ("a.ts",), "exports y"), _line("knip", ("a.ts",), "exports z")])
    new, gone = ordine.compare(found, baseline, None, ["knip"])
    assert new == [_line("knip", ("a.ts",), "exports z")]
    assert gone == [_line("knip", ("a.ts",), "exports x")]


def test_a_second_copy_of_a_known_entry_is_new():
    entry = _line("stile", ("a.tsx",), "{ gap: 2 }")
    new, gone = ordine.compare(Counter([entry, entry]), Counter([entry]), None, ["stile"])
    assert (new, gone) == ([entry], [])


def test_the_glossary_touched_compares_every_quantity_entry():
    mine = _line("grandezze", ("backend/astrolog/a.py", "backend/astrolog/b.py"), "dark_s in f")
    assert ordine.scope(["docs/domini/glossario.md"])[1] == ["grandezze", "contratti"]
    glossary = {"docs/domini/glossario.md"}
    new, gone = ordine.compare(Counter([mine]), Counter(), glossary, ["grandezze"])
    assert (new, gone) == ([mine], [])


def test_the_twins_test_touched_compares_every_twin_entry():
    pair = ("backend/astrolog/api/models_site.py", "backend/astrolog/place.py")
    mine = _line("gemelle", pair, "PlaceOut = Place")
    twins_test = "backend/tests/test_models_match_dataclasses.py"
    assert ordine.scope([twins_test])[1] == ["gemelle"]
    new, gone = ordine.compare(Counter([mine]), Counter(), {twins_test}, ["gemelle"])
    assert (new, gone) == ([mine], [])


def test_with_files_only_their_entries_compare():
    other = _line("jscpd", ("b.py", "c.py"), "python")
    mine = _line("jscpd", ("a.py", "c.py"), "python")
    new, gone = ordine.compare(Counter([mine]), Counter([other]), {"a.py"}, ["jscpd"])
    assert (new, gone) == ([mine], [])
    new, gone = ordine.compare(Counter(), Counter([mine]), {"c.py"}, ["jscpd"])
    assert gone == [mine]


def test_a_touched_file_picks_its_tools():
    touched, tools = ordine.scope(["frontend\\src\\stili\\app.css"])
    assert touched == {"frontend/src/stili/app.css"}
    assert tools == ["fogli-severi", "jscpd", "stylelint", "fogli", "classi", "regole"]
    assert ordine.scope(["backend/astrolog/x.py"])[1] == [
        "jscpd",
        "vulture",
        "forme",
        "grandezze",
        "gemelle",
        "costanti",
        "contratti",
    ]
    assert ordine.scope(["frontend/src/A.tsx"])[1] == [
        "jscpd",
        "knip",
        "stile",
        "conti",
        "limiti",
        "fogli",
        "classi",
        "forme",
        "grandezze",
        "costanti",
        "testi",
    ]
    assert ordine.scope(["frontend/src/a.ts"])[1] == [
        "jscpd",
        "knip",
        "limiti",
        "fogli",
        "classi",
        "forme",
        "grandezze",
        "costanti",
        "testi",
    ]
    assert ordine.scope([".claude/skills/x/SKILL.md"])[1] == ["metodo"]
    assert ordine.scope(["docs/piano.json"])[1] == []


def test_a_backend_file_touched_compares_every_contract_entry():
    stale = _line("contratti", ("docs/domini/notti.md",), "`counts.hours_of`: nessun nome")
    code = {"backend/astrolog/spine/counts.py"}
    new, gone = ordine.compare(Counter([stale]), Counter(), code, ["contratti"])
    assert (new, gone) == ([stale], []), "a rename in the code reddens the contract that names it"


def test_the_list_or_a_tool_config_runs_everything():
    for file in ["tools/ordine_elenco.txt", "frontend/knip.jsonc", "frontend/package.json"]:
        assert ordine.scope(["frontend/src/A.tsx", file]) == (None, list(ordine.TOOLS))
    assert ordine.scope([]) == (None, list(ordine.TOOLS))


def test_design_sheets_are_never_compared():
    touched, tools = ordine.scope(["frontend/src/stili/consegna/astrolog.css"])
    assert touched == set() and tools == []


def test_the_board_sheet_takes_only_scale_steps(tmp_path, monkeypatch):
    monkeypatch.setattr(voce, "ROOT", tmp_path)
    monkeypatch.setattr(ordine, "ROOT", tmp_path)
    sheet = tmp_path / "a.css"
    sheet.write_text(
        ".a { padding: var(--s-2) var(--s-4); border-radius: var(--r-5);"
        " box-shadow: inset 0 0 0 var(--z-1) var(--linea), var(--ombra-2); }\n"
        ".b { margin: var(--z-6); border-radius: var(--r-6); font-size: var(--t-micro);"
        " box-shadow: 0 var(--s-3) var(--s-6) var(--nero-30); background: var(--accento)22; }\n"
        ".c { padding: calc(13px + var(--s-2)); gap: min(var(--z-14), 100%);"
        " box-shadow: var(--ombra-su);"
        " margin: max(var(--s-6), calc((100% - var(--z-1360)) / 2)); }\n",
        encoding="utf-8",
    )
    found = ordine.strict_sheets(str(sheet), "tavole-foglio", "stylelint.tavole.json")
    said = " ".join(e.text for e in found)
    for off in ("var(--z-6)", "var(--r-6)", "var(--t-micro)", "var(--nero-30)", "var(--accento)22"):
        assert off in said
    assert "13px" in said and "var(--z-14)" in said
    for kept in ("var(--r-5)", "ombra-2", "var(--s-4)", "ombra-su", "var(--z-1360)"):
        assert kept not in said


def test_rewrite_drops_gone_lines_and_never_adds(tmp_path):
    path = tmp_path / "elenco.txt"
    kept, gone, new = (_line("vulture", ("a.py",), f"function {n}") for n in "kgn")
    path.write_text(f"# testa\n{kept}\n{gone}\n", encoding="utf-8")
    assert ordine.rewrite(Counter([kept, new]), path) == 1
    assert path.read_text(encoding="utf-8") == f"# testa\n{kept}\n"


def test_a_board_page_shell_is_blank_lines_its_markup_and_code_stay():
    page = "<!DOCTYPE html>\n<html>\n<body>\n<x-dc>\n<b>x</b>\n</x-dc>\n<script>s</script>"
    assert ordine.shell_blanked(page) == "\n\n\n\n<b>x</b>\n\n<script>s</script>"
    assert ordine.shell_blanked("a {}") == "a {}"
    head = "<x-dc>\n<helmet>\n<link href='a.css'>\n</helmet>\n<b>x</b>"
    assert ordine.shell_blanked(head) == "\n\n\n\n<b>x</b>"


def test_a_board_s_tail_up_to_the_runtime_s_class_line_is_shell_too():
    page = '<x-dc>\n<b>x</b>\n</x-dc>\n<script type="text/x-dc" data-dc-script data-props="{}">\n'
    page += "class Component extends ALstati(DCLogic) {\n  renderVals() {}\n}\n</script>"
    blank = "\n<b>x</b>\n\n\n\n  renderVals() {}\n}\n"
    assert ordine.shell_blanked(page) == blank


def test_a_board_s_closing_lines_and_runtime_prologue_are_no_copy_as_in_purezza():
    page = "<x-dc>\n<b>x</b>\n</div></sc-if>\n  </dc-import>\n</x-dc>\n<script>\n  renderVals() {\n"
    page += "    if (!ALpronto(this)) return { pronto: false };\n    const a = 1;\n</script>"
    blank = "\n<b>x</b>\n\n\n\n<script>\n\n\n    const a = 1;\n"
    assert ordine.shell_blanked(page) == blank


def test_the_generated_runtime_and_a_minified_library_are_not_boards():
    assert ordine.board_file(Path("pagine/A.dc.html"))
    assert ordine.board_file(Path("pagine/componenti/tema.js"))
    assert ordine.board_file(Path("pagine/astrolog.css"))
    assert not ordine.board_file(Path("pagine/support.js"))
    assert not ordine.board_file(Path("pagine/componenti/support.js"))
    assert not ordine.board_file(Path("pagine/leaflet.min.js"))
    assert not ordine.board_file(Path("pagine/caratteri.woff2"))
