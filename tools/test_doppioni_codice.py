"""One fact, one home in the code (tools/doppioni_codice.py, piano 44.3.2.2.2)."""

import os
import sys
import textwrap
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import doppioni_codice as dc

GLOSSARY = textwrap.dedent(
    """\
    | cosa e' | nel codice | a schermo (it) | non si dice | casa |
    |---|---|---|---|---|
    | ore di buio | `dark_s` | ore di buio | notte | `astrolog.sun.night_dark` |
    | un frame | `frame` | frame | posa | -- |
    """
)
WITH_PIXEL = GLOSSARY + (
    "| il pixel | `instruments.pixel_size_um` | pixel | -- | `astrolog.gear.pixel` |\n"
)


def _write(root, rel, text):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(text), encoding="utf-8")


def test_a_row_with_a_home_gives_its_code_names_and_the_home():
    homes = dc.homes(WITH_PIXEL)
    assert [(h.names, h.home) for h in homes] == [
        (("dark_s",), "astrolog.sun.night_dark"),
        (("pixel_size_um",), "astrolog.gear.pixel"),
    ]


def test_a_quantity_computed_outside_its_home_is_an_entry(tmp_path):
    _write(
        tmp_path,
        "backend/astrolog/sun.py",
        """\
        def night_dark(a, b):
            dark_s = b - a
            return dark_s
        """,
    )
    _write(
        tmp_path,
        "backend/astrolog/api/tonight.py",
        """\
        def page(row, spans):
            again = {"dark_s": round(sum(spans))}
            out = Out(dark_s=row["dark_s"] or 0)
            copy = int(row.dark_s)
            out.dark_s = spans[1] - spans[0]
            return again, out, copy
        """,
    )
    found = [e.line() for e in dc.quantities(tmp_path, dc.homes(GLOSSARY))]
    assert found == [
        "grandezze\tbackend/astrolog/api/tonight.py | backend/astrolog/sun.py\tdark_s in page",
    ]


def test_a_read_or_a_call_of_the_home_is_no_entry(tmp_path):
    _write(tmp_path, "backend/astrolog/sun.py", "def night_dark(a, b):\n    return b - a\n")
    _write(
        tmp_path,
        "backend/astrolog/api/tonight.py",
        """\
        from ..sun import night_dark

        def page(row, a, b):
            first = Out(dark_s=night_dark(a, b))
            second = Out(dark_s=row.dark_s if row else None)
            third = {"dark_s": float(row["dark_s"])}
            return first, second, third
        """,
    )
    assert dc.quantities(tmp_path, dc.homes(GLOSSARY)) == []


def test_a_function_with_the_home_name_from_another_module_is_no_read(tmp_path):
    _write(tmp_path, "backend/astrolog/sun.py", "def night_dark(a, b):\n    return b - a\n")
    _write(
        tmp_path,
        "backend/astrolog/api/tonight.py",
        """\
        from .. import sun
        from ..other import night_dark

        def page(a, b):
            return Out(dark_s=sun.night_dark(a, b)), Out(dark_s=night_dark(a, b))
        """,
    )
    [entry] = dc.quantities(tmp_path, dc.homes(GLOSSARY))
    assert entry.text == "dark_s in page"


def test_a_home_passed_on_by_another_module_is_a_read(tmp_path):
    _write(tmp_path, "backend/astrolog/sun.py", "def night_dark(a, b):\n    return b - a\n")
    _write(tmp_path, "backend/astrolog/pipe/rules.py", "from ..sun import night_dark\n")
    _write(
        tmp_path,
        "backend/astrolog/pipe/measure.py",
        "from .rules import night_dark\n\ndef row(a, b):\n"
        "    return {'dark_s': night_dark(a, b)}\n",
    )
    assert dc.quantities(tmp_path, dc.homes(GLOSSARY)) == []


def test_a_file_name_in_the_code_cell_is_no_code_name():
    row = "| vento | `wind_700hpa_tenths`, `position.py` | x | -- | `astrolog.weather.position.f` |"
    assert dc.homes(GLOSSARY + row + "\n")[1].names == ("wind_700hpa_tenths",)


def test_a_nested_function_counts_as_its_parent(tmp_path):
    _write(tmp_path, "backend/astrolog/sun.py", "def night_dark(a, b):\n    return b - a\n")
    _write(
        tmp_path,
        "backend/astrolog/moon.py",
        """\
        class Calendar:
            def nights(self, spans):
                def inner():
                    return {"dark_s": spans[1] - spans[0]}
                return inner()
        """,
    )
    [entry] = dc.quantities(tmp_path, dc.homes(GLOSSARY))
    assert entry.text == "dark_s in Calendar.nights"


def test_a_home_that_does_not_exist_is_an_entry_on_the_glossary_and_its_file(tmp_path):
    _write(tmp_path, "backend/astrolog/sun.py", "def other():\n    return 1\n")
    found = [e.line() for e in dc.quantities(tmp_path, dc.homes(WITH_PIXEL))]
    assert found == [
        "grandezze\tbackend/astrolog/gear.py | docs/domini/glossario.md"
        "\tcasa astrolog.gear.pixel di pixel_size_um non esiste",
        "grandezze\tbackend/astrolog/sun.py | docs/domini/glossario.md"
        "\tcasa astrolog.sun.night_dark di dark_s non esiste",
    ]


def test_a_frontend_file_computing_a_quantity_is_an_entry(tmp_path):
    _write(tmp_path, "backend/astrolog/sun.py", "def night_dark(a, b):\n    return b - a\n")
    _write(
        tmp_path,
        "frontend/src/MeteoDati.ts",
        """\
        const riga = { dark_s: fine - inizio, altro: 1 }
        const letta = { dark_s: notte.dark_s }
        const tipo: { dark_s: number } = letta
        const scelta = { dark_s: notte?.dark_s ?? 0 }
        const formati = { dark_s: (v: number) => `${v} s` }
        // dark_s = fine - inizio, in un commento
        /* dark_s: a - b */
        """,
    )
    found = [e.line() for e in dc.quantities(tmp_path, dc.homes(GLOSSARY))]
    assert found == [
        "grandezze\tbackend/astrolog/sun.py | frontend/src/MeteoDati.ts\tdark_s = fine - inizio",
    ]


def test_a_positional_field_of_a_class_is_a_write_of_its_name(tmp_path):
    _write(tmp_path, "backend/astrolog/sun.py", "def night_dark(a, b):\n    return b - a\n")
    _write(
        tmp_path,
        "backend/astrolog/moon.py",
        """\
        from dataclasses import dataclass

        @dataclass
        class Night:
            date: str
            dark_s: int

        def nights(a, b):
            return [Night("x", b - a), Night("y", a)]
        """,
    )
    [entry] = dc.quantities(tmp_path, dc.homes(GLOSSARY))
    assert entry.text == "dark_s in nights"


def test_an_sql_alias_computed_outside_the_home_module_is_an_entry(tmp_path):
    _write(
        tmp_path,
        "backend/astrolog/sun.py",
        """\
        AGGREGATE = "SUM(b - a) AS dark_s"

        def night_dark(a, b):
            return b - a

        def helper(a, b):
            return {"dark_s": b - a}
        """,
    )
    _write(
        tmp_path,
        "backend/astrolog/spine/nights.py",
        """\
        AGAIN = "SELECT SUM(end_at - start_at) AS dark_s FROM spans"
        READ = "SELECT n.dark_s AS dark_s, x AS y FROM nights n"

        def rows(db):
            return db.execute("SELECT COALESCE(SUM(s), 0) AS dark_s FROM t")
        """,
    )
    found = [e.text for e in dc.quantities(tmp_path, dc.homes(GLOSSARY))]
    assert found == ["dark_s in modulo", "dark_s in rows"]


def test_two_classes_with_the_same_fields_in_two_files_are_an_entry(tmp_path):
    _write(
        tmp_path,
        "backend/astrolog/ephemeris/moon.py",
        "class Phase:\n    phase_key: str\n    illumination_pct: int\n",
    )
    _write(
        tmp_path,
        "backend/astrolog/api/models.py",
        "class PhaseOut(BaseModel):\n    illumination_pct: int\n    phase_key: str\n"
        "class Other:\n    phase_key: str\n    altitude_deg: float\n"
        "class One:\n    phase_key: str\n",
    )
    assert [e.line() for e in dc.twins(tmp_path)] == [
        "gemelle\tbackend/astrolog/api/models.py | backend/astrolog/ephemeris/moon.py"
        "\tPhaseOut = Phase",
    ]
    _write(
        tmp_path,
        "backend/tests/test_models_match_dataclasses.py",
        "TWINS = [\n    (models.PhaseOut, moon.Phase, frozenset()),\n]\n",
    )
    assert dc.twins(tmp_path) == []
    _write(
        tmp_path,
        "backend/tests/test_models_match_dataclasses.py",
        "TWINS = [\n    (models_other.PhaseOut, sun.Phase, frozenset()),\n]\n",
    )
    assert len(dc.twins(tmp_path)) == 1


def test_a_newtype_built_outside_its_home_is_an_entry(tmp_path):
    _write(
        tmp_path,
        "backend/astrolog/sun.py",
        """\
        from typing import NewType
        DarkSeconds = NewType("DarkSeconds", int)

        def night_dark(a, b):
            return DarkSeconds(b - a)
        """,
    )
    _write(
        tmp_path,
        "backend/astrolog/api/tonight.py",
        """\
        from ..sun import DarkSeconds

        def page(a):
            return DarkSeconds(a * 2)
        """,
    )
    found = [e.line() for e in dc.quantities(tmp_path, dc.homes(GLOSSARY))]
    assert found == [
        "grandezze\tbackend/astrolog/api/tonight.py | backend/astrolog/sun.py"
        "\tDarkSeconds costruito in page",
    ]


def test_an_sql_string_of_many_brackets_without_alias_reads_in_linear_time():
    # CodeQL py/redos: a bracket read two ways, time doubled at each one before.
    started = time.perf_counter()
    found = dc.SQL_ALIAS.findall("SELECT " + "(x)" * 24 + ", SUM(a, b) AS dark_s")
    assert found == [("SUM(a, b)", "dark_s")]
    assert time.perf_counter() - started < 1
