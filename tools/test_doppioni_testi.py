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


def test_an_oracle_of_the_tests_is_no_second_library(tmp_path):
    _manifests(tmp_path, ["react"], ["skyfield"], dev=["astropy", "pytest"])
    assert dt.libraries(tmp_path) == []
