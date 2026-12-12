"""A contract that says what the code no longer does (tools/doppioni_contratti.py, 44.3.2.2.2)."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import doppioni_contratti as dc


def _write(root, rel, text):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _tree(root):
    _write(root, "backend/astrolog/spine/counts.py", "def counts_on(db):\n    return 1\n")
    _write(root, "backend/astrolog/levels.py", "MOON_FLOOR_DEG = 25\nGOOD_SQM = 21.5\n")
    _write(root, "backend/astrolog/schema.sql", "CREATE TABLE frames (\n  id INTEGER\n) STRICT;\n")
    _write(root, "frontend/src/Notti.tsx", "export const x = 1\n")
    _write(root, "docs/domini/glossario.md", "# Glossario\n")


def test_a_term_of_the_code_that_is_gone_is_an_entry(tmp_path):
    _tree(tmp_path)
    _write(
        tmp_path,
        "docs/domini/notti.md",
        "Le ore le conta `spine/counts.py` con `counts.counts_on`, non `counts.hours_of`.\n"
        "La pagina e' `Notti.tsx`, il vecchio `spine/nights.py` no; `frames.found_key` neppure,\n"
        "`frames.id` si'. `notte.fine` e' una chiave, `glossario.md` un documento.\n",
    )
    assert [e.line() for e in dc.contracts(tmp_path)] == [
        "contratti\tdocs/domini/notti.md\t`counts.hours_of`: nessun nome",
        "contratti\tdocs/domini/notti.md\t`frames.found_key`: nessuna colonna",
        "contratti\tdocs/domini/notti.md\t`spine/nights.py`: nessun file",
    ]


def test_a_constant_said_with_another_number_is_an_entry(tmp_path):
    _tree(tmp_path)
    _write(
        tmp_path,
        "docs/domini/sito.md",
        "La Luna sotto `MOON_FLOOR_DEG` (30 gradi) non conta. Un cielo buono da `GOOD_SQM`,\n"
        "21,5 mag. `MOON_FLOOR_DEG` vale 25. Il cielo buono e' sopra 22 (`GOOD_SQM`).\n",
    )
    assert [e.line() for e in dc.contracts(tmp_path)] == [
        "contratti\tdocs/domini/sito.md\t`GOOD_SQM` 22: nel codice 21.5",
        "contratti\tdocs/domini/sito.md\t`MOON_FLOOR_DEG` 30: nel codice 25",
    ]


def test_a_backend_module_is_read_before_a_namesake_of_the_tools(tmp_path):
    _tree(tmp_path)
    _write(tmp_path, "tools/counts.py", "def hours_of():\n    return 1\n")
    _write(tmp_path, "frontend/src/i18n/it.ts", 'export const it = {\n  "review.inHand": "x",\n}\n')
    _write(tmp_path, "docs/domini/notti.md", "`counts.hours_of`, la chiave `review.inHand`.\n")
    assert [e.line() for e in dc.contracts(tmp_path)] == [
        "contratti\tdocs/domini/notti.md\t`counts.hours_of`: nessun nome",
    ]
