"""The same fact in two tables or two routes (tools/doppioni_dati.py, piano 44.3.2.2.2)."""

import os
import sys
import textwrap

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import doppioni_dati as dd

SCHEMA = textwrap.dedent(
    """\
    CREATE TABLE sites (
      id   INTEGER PRIMARY KEY,
      name TEXT NOT NULL
    ) STRICT;
    CREATE TABLE nights (
      id          INTEGER PRIMARY KEY,
      site_id     INTEGER NOT NULL REFERENCES sites (id),
      night_date  TEXT NOT NULL,
      created_at  TEXT NOT NULL,
      UNIQUE (site_id, night_date)
    ) STRICT;
    CREATE TABLE moon_nights (
      site_id     INTEGER NOT NULL REFERENCES sites (id) ON DELETE CASCADE,
      night_date  TEXT NOT NULL,                  -- YYYY-MM-DD
      latitude    REAL NOT NULL,
      dark_s      INTEGER NOT NULL,               -- buio
      "rows"      INTEGER NOT NULL,
      PRIMARY KEY (site_id, night_date)
    ) STRICT;
    CREATE TABLE night_moons (
      night_id    INTEGER PRIMARY KEY REFERENCES nights (id) ON DELETE CASCADE,
      latitude    REAL NOT NULL,
      dark_s      INTEGER,
      "rows"      INTEGER,
      CHECK (dark_s >= 0)
    ) STRICT;
    CREATE TABLE tonight_sky (
      site_id     INTEGER NOT NULL REFERENCES sites (id),
      night_date  TEXT NOT NULL,
      latitude    REAL NOT NULL,
      sky_json    TEXT NOT NULL,
      PRIMARY KEY (site_id, night_date)
    ) STRICT;
    CREATE TABLE frames (
      id          INTEGER PRIMARY KEY,
      name        TEXT NOT NULL,
      dark_s      INTEGER
    ) STRICT;
    """
)


def test_two_tables_with_one_key_and_one_column_hold_one_fact_twice():
    tables = dd.parse_schema(SCHEMA)
    assert tables["night_moons"].key == frozenset({"site_id", "night_date"})
    assert [e.line() for e in dd.same_columns(tables)] == [
        "colonne\tbackend/astrolog/schema.sql\tmoon_nights = night_moons: dark_s, rows",
    ]


def test_a_unique_on_the_column_replaces_the_surrogate_id():
    tables = dd.parse_schema(
        "CREATE TABLE mosaics (\n  id INTEGER PRIMARY KEY,\n  key TEXT NOT NULL UNIQUE,\n"
        "  ra_deg REAL NOT NULL\n) STRICT;\n"
        "CREATE TABLE online_lookups (\n  key TEXT PRIMARY KEY,\n  ra_deg REAL\n) STRICT;\n"
    )
    assert tables["mosaics"].key == frozenset({"key"})
    assert [e.text for e in dd.same_columns(tables)] == ["mosaics = online_lookups: ra_deg"]


def test_a_chain_of_foreign_keys_is_followed_to_the_natural_key():
    tables = dd.parse_schema(
        "CREATE TABLE pframes (\n  id INTEGER PRIMARY KEY,\n  fingerprint TEXT NOT NULL,\n"
        "  UNIQUE (fingerprint)\n) STRICT;\n"
        "CREATE TABLE sky (\n  frame_id INTEGER PRIMARY KEY REFERENCES pframes (id)\n) STRICT;\n"
        "CREATE TABLE a (\n  frame_id INTEGER PRIMARY KEY REFERENCES sky (frame_id),\n"
        "  curve TEXT\n) STRICT;\n"
        "CREATE TABLE b (\n  frame_id INTEGER PRIMARY KEY REFERENCES pframes (id),\n"
        "  curve TEXT\n) STRICT;\n"
    )
    assert tables["a"].key == frozenset({"fingerprint"})
    assert [e.text for e in dd.same_columns(tables)] == ["a = b: curve"]


def test_two_get_routes_with_one_shape_are_an_entry():
    routes = [
        dd.Route("/sites", "backend/astrolog/api/sites.py", "SiteOut", ("id", "name")),
        dd.Route("/sites/{id}", "backend/astrolog/api/sites.py", "SiteOut", ("id", "name")),
        dd.Route("/nights", "backend/astrolog/api/nights.py", "NightsOut", ("rows", "total")),
        dd.Route("/archive", "backend/astrolog/api/archive.py", "ArchiveOut", ("total", "rows")),
        dd.Route("/one", "backend/astrolog/api/one.py", "One", ("x",)),
        dd.Route("/two", "backend/astrolog/api/two.py", "Two", ("x",)),
    ]
    assert [e.line() for e in dd.same_routes(routes)] == [
        "rotte\tbackend/astrolog/api/archive.py | backend/astrolog/api/nights.py"
        "\tGET /archive = GET /nights: ArchiveOut = NightsOut",
        "rotte\tbackend/astrolog/api/sites.py\tGET /sites = GET /sites/{id}: SiteOut",
    ]
