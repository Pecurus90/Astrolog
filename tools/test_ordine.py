"""Order checks with a list that only shrinks (tools/ordine.py)."""

import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import ordine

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
    monkeypatch.setattr(ordine, "ROOT", tmp_path)
    source = tmp_path / "A.tsx"
    source.write_text('x\n  <p style={{\n    gap: 2,\n    color: "red" }} />\n', encoding="utf-8")
    message = {
        "ruleId": "no-restricted-syntax",
        "line": 2,
        "column": 13,
        "endLine": 4,
        "endColumn": 19,
    }
    [entry] = ordine.parse_style([{"filePath": str(source), "messages": [message]}])
    assert entry.text == '{ gap: 2, color: "red" }'


def test_a_broken_style_run_is_not_a_finding(tmp_path):
    source = tmp_path / "A.tsx"
    source.write_text("x\n", encoding="utf-8")
    message = {"ruleId": None, "message": "Parsing error", "line": 1}
    try:
        ordine.parse_style([{"filePath": str(source), "messages": [message]}])
    except RuntimeError as error:
        assert "Parsing error" in str(error)
    else:
        raise AssertionError("a parsing error passed as clean")


def test_stylelint_drops_the_line_reference():
    warning = {
        "rule": "no-duplicate-selectors",
        "text": 'Unexpected duplicate selector ".a", first used at line 4',
    }
    [entry] = ordine.parse_stylelint(
        [{"source": ROOT + "/frontend/src/stili/app.css", "warnings": [warning]}]
    )
    assert entry.text == 'no-duplicate-selectors Unexpected duplicate selector ".a"'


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


def test_with_files_only_their_entries_compare():
    other = _line("jscpd", ("b.py", "c.py"), "python")
    mine = _line("jscpd", ("a.py", "c.py"), "python")
    new, gone = ordine.compare(Counter([mine]), Counter([other]), {"a.py"}, ["jscpd"])
    assert (new, gone) == ([mine], [])
    new, gone = ordine.compare(Counter(), Counter([mine]), {"c.py"}, ["jscpd"])
    assert gone == [mine]


def test_a_touched_file_picks_its_tools():
    touched, tools = ordine.scope(["frontend\\src\\stili\\app.css"])
    assert touched == {"frontend/src/stili/app.css"} and tools == ["jscpd", "stylelint"]
    assert ordine.scope(["backend/astrolog/x.py"])[1] == ["jscpd", "vulture"]
    assert ordine.scope(["frontend/src/A.tsx"])[1] == ["jscpd", "knip", "stile"]
    assert ordine.scope(["docs/piano.json"])[1] == []


def test_the_list_or_a_tool_config_runs_everything():
    for file in ["tools/ordine_elenco.txt", "frontend/knip.jsonc", "frontend/package.json"]:
        assert ordine.scope(["frontend/src/A.tsx", file]) == (None, list(ordine.TOOLS))
    assert ordine.scope([]) == (None, list(ordine.TOOLS))


def test_design_sheets_are_never_compared():
    touched, tools = ordine.scope(["frontend/src/stili/consegna/astrolog.css"])
    assert touched == set() and tools == []


def test_rewrite_drops_gone_lines_and_never_adds(tmp_path):
    path = tmp_path / "elenco.txt"
    kept, gone, new = (_line("vulture", ("a.py",), f"function {n}") for n in "kgn")
    path.write_text(f"# testa\n{kept}\n{gone}\n", encoding="utf-8")
    assert ordine.rewrite(Counter([kept, new]), path) == 1
    assert path.read_text(encoding="utf-8") == f"# testa\n{kept}\n"
