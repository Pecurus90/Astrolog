"""Mutants of the functions a push changed (ADR 0054 point 2): the right functions, the right tests,
and a survivor fails unless it is written down as equivalent with its function unchanged."""

import io
import os
import sys
import tomllib
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mutanti_diff import (
    changed_lines,
    check,
    configure,
    function_hash,
    importing_tests,
    plan,
    targets,
    touched,
)

DIFF = """diff --git a/backend/astrolog/x/mod.py b/backend/astrolog/x/mod.py
--- a/backend/astrolog/x/mod.py
+++ b/backend/astrolog/x/mod.py
@@ -3,0 +4,2 @@ def f():
+    a = 1
+    b = 2
@@ -20 +21 @@ class C:
-        return 1
+        return 2
@@ -30,2 +31,0 @@ def g():
-    gone = 1
-    also = 2
diff --git a/backend/astrolog/x/old.py b/backend/astrolog/x/old.py
deleted file mode 100644
--- a/backend/astrolog/x/old.py
+++ /dev/null
@@ -1,2 +0,0 @@
-def h():
-    pass
"""

SOURCE = """import functools


def f():
    def inner():
        return 1
    return inner()


@functools.cache
def cached():
    return 1


class C:
    @staticmethod
    def s():
        return 1

    @property
    def p(self):
        return 1

    def m(self):
        return 1


def untouched():
    return 1
"""


def test_the_diff_gives_the_new_lines_and_a_deletion_its_place():
    lines = changed_lines(DIFF)
    assert lines == {"backend/astrolog/x/mod.py": {4, 5, 21, 31}}


def test_the_touched_functions_are_those_mutmut_mutates():
    # mutmut 3.8.1 file_mutation.py:342: decorated functions are left alone, bar the two
    assert touched(SOURCE, {6}) == ["x_f"]
    assert touched(SOURCE, {12}) == []
    assert touched(SOURCE, {18}) == ["xǁCǁs"]
    assert touched(SOURCE, {22}) == []
    assert touched(SOURCE, {25}) == ["xǁCǁm"]
    assert touched(SOURCE, {1, 2, 14}) == []


DOCUMENTED = '''class Row:
    def folder(self):
        """Where the frame is."""
        return self.root


def count():
    """How many
    there are."""
    return 2
'''


def test_a_docstring_added_or_changed_is_no_code_to_mutate():
    """Run 48981391785: docstrings added to two methods asked for mutants and a test of a
    module only the API reaches; no mutant lives in a docstring."""
    assert touched(DOCUMENTED, {3}) == []
    assert touched(DOCUMENTED, {8, 9}) == []
    assert touched(DOCUMENTED, {3, 4}) == ["xǁRowǁfolder"]
    assert touched(DOCUMENTED, {2}) == ["xǁRowǁfolder"]


def _package(root: Path) -> Path:
    module = root / "backend" / "astrolog" / "x" / "mod.py"
    module.parent.mkdir(parents=True)
    (module.parent / "__init__.py").write_text("", encoding="utf-8")
    module.write_text(SOURCE, encoding="utf-8")
    return module


def test_the_targets_are_mutmut_names_of_the_changed_files(tmp_path):
    _package(tmp_path)
    changes = {"backend/astrolog/x/mod.py": {6, 25}, "backend/tests/test_mod.py": {1}}
    patterns, files = targets(changes, tmp_path)
    assert patterns == [
        "astrolog.x.mod.x_f__mutmut_*",
        "astrolog.x.mod.xǁCǁm__mutmut_*",
    ]
    assert files == ["astrolog/x/mod.py"]


def test_the_tests_are_those_importing_the_module(tmp_path):
    tests = tmp_path / "tests"
    tests.mkdir()
    (tests / "test_a.py").write_text("from astrolog.x import mod\n", encoding="utf-8")
    (tests / "test_b.py").write_text("from astrolog.x.mod import f\n", encoding="utf-8")
    (tests / "test_c.py").write_text("import astrolog.x.mod as m\n", encoding="utf-8")
    (tests / "test_d.py").write_text("from astrolog.x import other\n", encoding="utf-8")
    (tests / "helper.py").write_text("from astrolog.x import mod\n", encoding="utf-8")
    found = importing_tests({"astrolog.x.mod"}, tests)
    assert found == ["tests/test_a.py", "tests/test_b.py", "tests/test_c.py"]


def test_the_config_goes_into_the_mutmut_section_once(tmp_path):
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text('[tool.mutmut]\npaths_to_mutate = ["astrolog/"]\n', encoding="utf-8")
    assert configure(pyproject, ["astrolog/x/mod.py"], ["tests/test_a.py"]) == 0
    mutmut = tomllib.loads(pyproject.read_text(encoding="utf-8"))["tool"]["mutmut"]
    assert mutmut["only_mutate"] == ["astrolog/x/mod.py"]
    assert mutmut["pytest_add_cli_args_test_selection"] == ["tests/test_a.py"]
    assert configure(pyproject, ["astrolog/x/mod.py"], ["tests/test_a.py"]) == 1


def test_a_changed_module_no_test_imports_is_refused(tmp_path):
    _package(tmp_path)
    (tmp_path / "backend" / "tests").mkdir()
    pyproject = tmp_path / "backend" / "pyproject.toml"
    pyproject.write_text("[tool.mutmut]\n", encoding="utf-8")
    out = tmp_path / "patterns.txt"
    err = io.StringIO()
    code = plan({"backend/astrolog/x/mod.py": {6}}, tmp_path, pyproject, out, err)
    assert code == 1
    assert "astrolog.x.mod" in err.getvalue()


def test_a_plan_writes_the_patterns_and_the_config(tmp_path):
    _package(tmp_path)
    tests = tmp_path / "backend" / "tests"
    tests.mkdir()
    (tests / "test_mod.py").write_text("from astrolog.x import mod\n", encoding="utf-8")
    pyproject = tmp_path / "backend" / "pyproject.toml"
    pyproject.write_text("[tool.mutmut]\n", encoding="utf-8")
    out = tmp_path / "patterns.txt"
    assert plan({"backend/astrolog/x/mod.py": {6}}, tmp_path, pyproject, out, io.StringIO()) == 0
    assert out.read_text(encoding="utf-8").splitlines() == ["astrolog.x.mod.x_f__mutmut_*"]
    mutmut = tomllib.loads(pyproject.read_text(encoding="utf-8"))["tool"]["mutmut"]
    assert mutmut["pytest_add_cli_args_test_selection"] == ["tests/test_mod.py"]


def test_nothing_changed_writes_no_pattern_and_leaves_the_config(tmp_path):
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text("[tool.mutmut]\n", encoding="utf-8")
    out = tmp_path / "patterns.txt"
    assert plan({"docs/x.md": {1}}, tmp_path, pyproject, out, io.StringIO()) == 0
    assert out.read_text(encoding="utf-8") == ""
    assert pyproject.read_text(encoding="utf-8") == "[tool.mutmut]\n"


RESULTS = """\
    astrolog.x.mod.x_f__mutmut_1: killed
    astrolog.x.mod.x_f__mutmut_2: survived
    astrolog.x.mod.x_f__mutmut_3: no tests
    astrolog.x.mod.x_f__mutmut_4: not checked
    astrolog.x.mod.x_untouched__mutmut_1: survived
"""


def test_a_survivor_or_a_mutant_without_tests_fails(tmp_path):
    module = _package(tmp_path)
    err = io.StringIO()
    code = check(io.StringIO(RESULTS), ["astrolog.x.mod.x_f__mutmut_*"], [], tmp_path, err)
    assert code == 1
    said = err.getvalue()
    assert "x_f__mutmut_2: survived" in said and "x_f__mutmut_3: no tests" in said
    assert "x_untouched" not in said
    assert "1 not run" in said
    assert module.exists()


def test_an_equivalent_with_its_function_unchanged_passes(tmp_path):
    _package(tmp_path)
    digest = function_hash(tmp_path, "astrolog.x.mod.x_f")
    equivalents = [
        f"astrolog.x.mod.x_f__mutmut_2 {digest} the default equals the value",
        f"astrolog.x.mod.x_f__mutmut_3 {digest} reached only through a thread",
    ]
    err = io.StringIO()
    code = check(io.StringIO(RESULTS), ["astrolog.x.mod.x_f__mutmut_*"], equivalents, tmp_path, err)
    assert code == 0, err.getvalue()


def test_an_equivalent_of_a_changed_function_no_longer_counts(tmp_path):
    _package(tmp_path)
    equivalents = [
        "astrolog.x.mod.x_f__mutmut_2 0000000000 written for another body",
        "astrolog.x.mod.x_f__mutmut_3 0000000000 written for another body",
    ]
    err = io.StringIO()
    code = check(io.StringIO(RESULTS), ["astrolog.x.mod.x_f__mutmut_*"], equivalents, tmp_path, err)
    assert code == 1
    assert "changed since" in err.getvalue()


def test_an_equivalent_without_its_reason_is_refused(tmp_path):
    _package(tmp_path)
    digest = function_hash(tmp_path, "astrolog.x.mod.x_f")
    err = io.StringIO()
    lines = [f"astrolog.x.mod.x_f__mutmut_2 {digest}"]
    assert check(io.StringIO(RESULTS), ["astrolog.x.mod.x_f__mutmut_*"], lines, tmp_path, err) == 2


def test_a_method_hash_reads_its_class():
    root = Path(__file__).resolve().parent.parent
    digest = function_hash(root, "astrolog.api.folders.xǁ_Probeǁ__init__")
    assert len(digest) == 10
