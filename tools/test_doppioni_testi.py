"""One fact, one home outside the code (tools/doppioni_testi.py, piano 44.3.2.2.2)."""

import json
import os
import sys
import textwrap

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import doppioni_testi as dt


def _write(root, rel, text):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(text), encoding="utf-8")


def _manifests(root, frontend, backend, dev=()):
    package = {"dependencies": dict.fromkeys(frontend, "1"), "devDependencies": {"vite": "1"}}
    _write(root, "frontend/package.json", json.dumps(package))
    lines = "".join(f'  "{name}>=1",  # why\n' for name in backend)
    devs = "".join(f'  "{name}>=1",\n' for name in dev)
    _write(
        root,
        "backend/pyproject.toml",
        f"[project]\nname = 'x'\ndependencies = [\n{lines}]\n"
        f"[project.optional-dependencies]\ndev = [\n{devs}]\n",
    )


def test_two_libraries_of_one_trade_in_one_manifest_are_an_entry(tmp_path):
    _manifests(tmp_path, ["react", "dayjs", "date-fns"], ["skyfield", "pyerfa", "numpy"])
    assert [e.line() for e in dt.libraries(tmp_path)] == [
        "librerie\tbackend/pyproject.toml\teffemeridi: pyerfa, skyfield",
        "librerie\tfrontend/package.json\tdate: date-fns, dayjs",
    ]


def test_one_text_of_three_words_under_two_keys_is_one_entry(tmp_path):
    _write(
        tmp_path,
        "frontend/src/i18n/it.ts",
        'export const it = {\n  "action.retry": "Riprova",\n'
        '  "state.down": "AstroLog non risponde, riprova.",\n}\n',
    )
    _write(
        tmp_path,
        "frontend/src/i18n/it-notti.ts",
        'export const itNotti = {\n  "nights.retry": "Riprova",\n'
        '  "nights.down": "AstroLog  non risponde, riprova.",\n'
        '  "nights.title": "Notti",\n}\n',
    )
    _write(
        tmp_path, "frontend/src/i18n/en.ts", 'export const en = {\n  "a": "AstroLog is down",\n}\n'
    )
    assert [e.line() for e in dt.texts(tmp_path)] == [
        "testi\tfrontend/src/i18n/it-notti.ts | frontend/src/i18n/it.ts"
        "\t'AstroLog non risponde, riprova.': nights.down = state.down",
    ]


def test_a_number_of_the_method_said_in_two_homes_is_an_entry(tmp_path):
    _write(tmp_path, "CLAUDE.md", "File sotto 1000 righe. Commenti al massimo 2 righe.\n")
    _write(tmp_path, ".pre-commit-config.yaml", "args: [--max-module-lines=1000]\n")
    _write(tmp_path, ".claude/agents/revisore.md", "Un commento di 2 righe al massimo.\n")
    _write(tmp_path, ".claude/skills/x/SKILL.md", "CI sotto 10 minuti.\n")
    _write(tmp_path, "frontend/eslint.config.js", '"max-lines": ["error", 1000],\n')
    assert [e.line() for e in dt.method(tmp_path)] == [
        "metodo\t.claude/agents/revisore.md | CLAUDE.md\t2 righe",
        "metodo\t.pre-commit-config.yaml | CLAUDE.md | frontend/eslint.config.js\t1000 righe",
    ]


def test_an_oracle_of_the_tests_is_no_second_library(tmp_path):
    _manifests(tmp_path, ["react"], ["skyfield"], dev=["astropy", "pytest"])
    assert dt.libraries(tmp_path) == []
