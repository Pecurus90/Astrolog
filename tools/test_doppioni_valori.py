"""The same value in two places (tools/doppioni_valori.py, piano 44.3.2.2.2)."""

import os
import sys
import textwrap

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import doppioni_valori as dv

QUERY = (
    'def q(db):\n    return db.execute("SELECT * FROM frames f WHERE f.copy_of IS NULL '
    "AND f.frame_type = 'light' AND f.id = ?\", (1,))\n"
)


def _write(root, rel, text):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(text), encoding="utf-8")


def _lines(root):
    return [e.line() for e in dv.constants(root)]


def test_one_distinctive_value_named_in_two_files_is_an_entry(tmp_path):
    _write(tmp_path, "backend/astrolog/scan.py", "SCAN_PAGE = 200\nTRIES = 3\nNAME = 'x'\n")
    _write(tmp_path, "backend/astrolog/api/history.py", "PAGE: int = 200\nTRIES = 3\n")
    _write(
        tmp_path, "frontend/src/Scansioni.tsx", "export const PAGE_ROWS = 200\nconst ALTRO = 3\n"
    )
    _write(tmp_path, "frontend/src/Altro.tsx", "export const PAUSA_MS = 200\n")
    assert _lines(tmp_path) == [
        "costanti\tbackend/astrolog/api/history.py | backend/astrolog/scan.py"
        " | frontend/src/Scansioni.tsx\t200: PAGE = PAGE_ROWS = SCAN_PAGE",
    ]


def test_the_same_value_by_chance_is_no_entry_a_unit_value_copied_is(tmp_path):
    _write(tmp_path, "backend/astrolog/units.py", "SECONDS_PER_HOUR = 3600\n")
    _write(tmp_path, "backend/astrolog/astap.py", "ZENITH_DEG = 90\n")
    _write(tmp_path, "backend/astrolog/many.py", "WRAP_HOURS = 90\n")
    _write(tmp_path, "frontend/src/NottiDati.ts", "const ORA_S = 3600\n")
    assert _lines(tmp_path) == [
        "costanti\tbackend/astrolog/units.py | frontend/src/NottiDati.ts"
        "\t3600: ORA_S = SECONDS_PER_HOUR",
    ]


def test_a_long_string_twice_is_an_entry_a_short_one_is_not(tmp_path):
    _write(tmp_path, "backend/astrolog/a.py", 'WHERE_OK = "copy_of IS NULL AND x"\nK = "light"\n')
    _write(tmp_path, "backend/astrolog/b.py", 'COUNTED = "copy_of IS NULL AND x"\nL = "light"\n')
    assert _lines(tmp_path) == [
        "costanti\tbackend/astrolog/a.py | backend/astrolog/b.py"
        "\t'copy_of IS NULL AND x': COUNTED = WHERE_OK",
    ]


def test_a_unit_value_written_by_hand_is_an_entry(tmp_path):
    _write(
        tmp_path,
        "backend/astrolog/units.py",
        "SECONDS_PER_HOUR = 3600\nARCSEC_PER_DEG = 3600\nHALF = 2\n",
    )
    _write(tmp_path, "backend/astrolog/levels.py", "MOON_BRIGHT_PCT = 65.0\n")
    _write(
        tmp_path,
        "backend/astrolog/weather/score.py",
        """\
        def assess(dark, lit, items):
            hours = dark / 3600
            bright = lit >= 65
            half = dark / 2
            return hours, bright, half, len(items) == 3600
        """,
    )
    _write(tmp_path, "frontend/src/Luna.tsx", "const ore = (s: number) => s / 3600\n")
    assert _lines(tmp_path) == [
        "costanti\tbackend/astrolog/weather/score.py"
        "\t3600 a mano: units.ARCSEC_PER_DEG, units.SECONDS_PER_HOUR",
        "costanti\tbackend/astrolog/weather/score.py\t65 a mano: levels.MOON_BRIGHT_PCT",
        "costanti\tfrontend/src/Luna.tsx"
        "\t3600 a mano: units.ARCSEC_PER_DEG, units.SECONDS_PER_HOUR",
    ]


def test_an_sql_condition_in_three_files_is_an_entry_on_each(tmp_path):
    for name in ("a", "b", "c"):
        _write(tmp_path, f"backend/astrolog/{name}.py", QUERY)
    _write(
        tmp_path,
        "backend/astrolog/d.py",
        'Q = "SELECT 1 FROM t WHERE id = ? AND copy_of IS NULL"\n',
    )
    _write(tmp_path, "backend/astrolog/counts.py", 'COUNTED = "f.copy_of IS NULL"\n')
    for name in ("e", "f", "g"):
        join = f'J = "SELECT {name} FROM a JOIN b ON b.id = a.b_id"\n'  # noqa: S608 - a file to read
        _write(tmp_path, f"backend/astrolog/{name}.py", join)
    found = _lines(tmp_path)
    assert "costanti\tbackend/astrolog/a.py\tSQL a mano: copy_of IS NULL" in found
    assert "costanti\tbackend/astrolog/c.py\tSQL a mano: frame_type = 'light'" in found
    assert not [line for line in found if "id = ?" in line]
    assert "costanti\tbackend/astrolog/d.py\tSQL a mano: copy_of IS NULL" in found
    assert not [line for line in found if "counts.py" in line or "b_id" in line]
    assert len(found) == 7


def test_a_docstring_or_lowercase_prose_is_no_sql(tmp_path):
    for name in ("a", "b", "c"):
        text = (
            'def f():\n    """Where the total is 0, and the sum IS NULL."""\n'
            '    return "or kind = 1"\n'
        )
        _write(tmp_path, f"backend/astrolog/{name}.py", text)
    assert dv.constants(tmp_path) == []
