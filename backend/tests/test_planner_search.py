"""Trova per nome nel Planner: tutto il catalogo e gli oggetti aggiunti, mai i Criteri
(planner.md, "Trova"; tavola v84 Planner:749-761)."""

import json

import pytest

from astrolog.catalog import load
from astrolog.catalog.fuzzy import loose, within_one_edit
from astrolog.spine import planner_search
from astrolog.spine.online_names import key_of
from astrolog.spine.planner_search import Match

VOCI = [
    {"slug": "m-31", "name": "M 31", "common_name": "Andromeda Galaxy", "ra": 10.68,
     "dec": 41.27, "constellation": "And", "type_code": "GALAXY", "kind": "galaxy",
     "magnitude": 3.44, "magnitude_band": "V", "n": [["M", "31"], ["NGC", "224"]]},
    {"slug": "m-3", "name": "M 3", "ra": 205.5, "dec": 28.4, "constellation": "CVn",
     "type_code": "GLOBULAR_CLUSTER", "kind": "star_cluster", "magnitude": 6.2,
     "magnitude_band": "V", "n": [["M", "3"], ["NGC", "5272"]]},
    {"slug": "m-33", "name": "M 33", "common_name": "Triangulum Galaxy", "ra": 23.46,
     "dec": 30.66, "constellation": "Tri", "type_code": "GALAXY", "kind": "galaxy",
     "n": [["M", "33"], ["NGC", "598"]]},
    {"slug": "ngc-7000", "name": "NGC 7000", "common_name": "North America Nebula",
     "ra": 314.7, "dec": 44.3, "constellation": "Cyg", "type_code": "EMISSION_NEBULA",
     "kind": "emission", "n": [["NGC", "7000"], ["C", "20"]]},
    {"slug": "ngc-6960", "name": "NGC 6960", "common_name": "Western Veil Nebula",
     "ra": 311.4, "dec": 30.7, "constellation": "Cyg", "type_code": "SUPERNOVA_REMNANT",
     "kind": "supernova_remnant", "n": [["NGC", "6960"]]},
    {"slug": "wr-145a", "name": "WR 145a", "ra": 304.0, "dec": 40.0, "constellation": "Cyg",
     "type_code": "NOVA_WR", "kind": "other", "n": [["WR", "145a"]]},
    {"slug": "ngc-1499", "name": "NGC 1499", "common_name": "California Nebula",
     "ra": 60.2, "dec": 36.4, "constellation": "Per", "type_code": "EMISSION_NEBULA",
     "kind": "emission", "n": [["NGC", "1499"]]},
]  # fmt: skip


@pytest.fixture
def catalogo(conn, tmp_path):
    file = tmp_path / "catalogo-prova-1.json"
    file.write_text(json.dumps({"version": "prova-1", "objects": VOCI}), encoding="utf-8")
    load.load_catalog(conn, file)
    return conn


def _keys(found):
    return [r.key for r in found.rows]


def test_a_designation_finds_its_object_however_written(catalogo):
    for q in ("M 31", "m31", "Messier 31", "  m   31 "):
        found = planner_search.find(catalogo, q, limit=7)
        assert found.rows[0].key == "m-31"
        assert found.rows[0].match == Match.DESIGNATION


def test_an_alias_shows_the_designation_written(catalogo):
    """Who searched NGC 224 sees NGC 224, M 31 beside it (old lookup.py:167-178)."""
    row = planner_search.find(catalogo, "ngc224", limit=7).rows[0]
    assert (row.key, row.name, row.primary) == ("m-31", "NGC 224", "M 31")


def test_a_designation_the_parser_does_not_know_is_found_raw(catalogo):
    assert _keys(planner_search.find(catalogo, "wr 145A", limit=7)) == ["wr-145a"]


def test_a_designation_start_lists_the_shorter_first(catalogo):
    """Type-ahead: M 3 first, then M 31 and M 33 (tavola cupola.js:86-98)."""
    found = planner_search.find(catalogo, "M 3", limit=7)
    assert _keys(found) == ["m-3", "m-31", "m-33"]
    assert [r.match for r in found.rows] == [
        Match.DESIGNATION,
        Match.DESIGNATION_START,
        Match.DESIGNATION_START,
    ]


def test_a_common_name_exact_start_word_and_inside(catalogo):
    assert planner_search.find(catalogo, "andromeda galaxy", limit=7).rows[0].match == Match.NAME
    assert planner_search.find(catalogo, "Andro", limit=7).rows[0].match == Match.NAME_START
    veil = planner_search.find(catalogo, "veil", limit=7).rows[0]
    assert (veil.key, veil.match) == ("ngc-6960", Match.WORD_START)
    assert planner_search.find(catalogo, "merica", limit=7).rows[0].match == Match.INSIDE


def test_the_strongest_match_wins_and_comes_first(catalogo):
    """The word galaxy is inside two names: both, each once."""
    found = planner_search.find(catalogo, "galaxy", limit=7)
    assert sorted(_keys(found)) == ["m-31", "m-33"] and found.total == 2


def test_the_total_counts_beyond_the_limit(catalogo):
    found = planner_search.find(catalogo, "nebula", limit=2)
    assert found.total == 3 and len(found.rows) == 2


def test_one_letter_off_is_offered_only_when_nothing_else_is_found(catalogo):
    row = planner_search.find(catalogo, "Californa Nebula", limit=7).rows[0]
    assert (row.key, row.match) == ("ngc-1499", Match.MISSPELT)
    assert _keys(planner_search.find(catalogo, "Calfornia", limit=7)) == ["ngc-1499"]
    assert planner_search.find(catalogo, "Nebul", limit=7).rows[0].match != Match.MISSPELT
    assert planner_search.find(catalogo, "Califx", limit=7).total == 0


def test_nothing_misspelt_beside_a_designation_found(catalogo):
    catalogo.execute(
        "INSERT INTO added_objects VALUES ('X', 'X', 'M 30', 1.0, 2.0, NULL, 'simbad', 'ora')"
    )
    assert _keys(planner_search.find(catalogo, "M 31", limit=7)) == ["m-31"]


def test_like_wildcards_are_letters(catalogo):
    assert planner_search.find(catalogo, "%", limit=7).total == 0
    assert planner_search.find(catalogo, "_", limit=7).total == 0


def test_an_empty_query_finds_nothing(catalogo):
    assert planner_search.find(catalogo, "   ", limit=7).total == 0


def test_an_added_object_is_found_by_name_and_key(catalogo):
    key = key_of("UGC 12158")
    catalogo.execute(
        "INSERT INTO added_objects VALUES (?, 'UGC 12158', 'Z 452-45', 340.3, 20.0,"
        " 'GALAXY', 'simbad', '2026-12-06T10:00:00Z')",
        (key,),
    )
    row = planner_search.find(catalogo, "ugc 12158", limit=7).rows[0]
    assert (row.key, row.name, row.match) == (f"added:{key}", "UGC 12158", Match.DESIGNATION)
    assert row.constellation is None
    assert _keys(planner_search.find(catalogo, "452", limit=7)) == [f"added:{key}"]
    # by key while other designations answer: not lost with the misspelt names
    assert f"added:{key}" in _keys(planner_search.find(catalogo, "UGC  12158", limit=7))


def test_an_object_in_the_archive_comes_first_among_equals(catalogo):
    catalogo.execute(
        "INSERT INTO archive_rows (row_key, catalog_slug, frames) VALUES ('o:1', 'm-33', 10)"
    )
    found = planner_search.find(catalogo, "galaxy", limit=7)
    assert _keys(found) == ["m-33", "m-31"]
    assert [r.in_archive for r in found.rows] == [True, False]


def test_loose_folds_case_accents_and_spaces():
    assert loose("  Andromède   Galaxy ") == "andromede galaxy"
    assert loose(None) == ""


@pytest.mark.parametrize(
    ("a", "b", "near"),
    [
        ("andromeda", "andromeda", True),
        ("andromeda", "andromida", True),
        ("andromda", "andromeda", True),
        ("andromeda", "andromda", True),
        ("orion", "arion", True),
        ("andromeda", "andromidx", False),
        ("abc", "abcde", False),
    ],
)
def test_within_one_edit(a, b, near):
    assert within_one_edit(a, b) is near
