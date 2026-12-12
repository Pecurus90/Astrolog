"""The same fact in two tables of the schema or two routes of the API (piano 44.3.2.2.2).

Two tools of `tools/ordine.py`, whose list only shrinks:
  colonne  two tables of `schema.sql` with the same key (foreign keys followed to the natural key
           of what they point at) and a non-key column of the same name: one fact for one thing,
           written twice. A quantity summed at another grain (`integration_s` per row, per
           production, per setup) is a different fact: the coherence test of the routes
           wants the same number where the grain is the same.
  rotte    two GET routes whose answer is the same model, or two models with the same fields.
Out, on purpose: the columns that say how or when a row was written (`SERVICE`), and a derived
column beside its source: `test_schema_labels.py` already wants every table to say RILEVATO.
"""

import itertools
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import simili
from voce import ROOT, Entry

SCHEMA = "backend/astrolog/schema.sql"
TABLE = re.compile(r"^CREATE TABLE (\w+) \((.*?)^\)", re.MULTILINE | re.DOTALL)
COLUMN = re.compile(r'^\s+"?(\w+)"?\s+(INTEGER|TEXT|REAL|BLOB|NUMERIC|ANY)\b(.*)$', re.MULTILINE)
REFERENCE = re.compile(r"REFERENCES (\w+)")
TABLE_KEY = re.compile(r"^\s+(?:PRIMARY KEY|UNIQUE)\s*\(([^)]*)\)", re.MULTILINE)
# Columns that say how, where or when a row was written, not the fact it holds [T].
SERVICE = frozenset(
    {"id", "name", "kind", "version", "basis", "created_at", "updated_at", "latitude"}
    | {"longitude", "timezone", "computed_at", "written_at", "fetched_at"}
    # a stage's receipt: which file, how it went, how long; each stage its own
    | {"file_id", "outcome", "duration_s"}
)


@dataclass(frozen=True)
class Table:
    """A table of the schema: its natural key (foreign keys followed) and its other columns."""

    name: str
    key: frozenset[str]
    columns: tuple[str, ...]


@dataclass(frozen=True)
class Route:
    """A GET route: its path, the file of its function, its answer's model and fields."""

    path: str
    file: str
    model: str
    fields: tuple[str, ...]


def raw(text: str) -> dict[str, tuple[list[str], dict[str, str], set[str]]]:
    """Per table: columns, foreign keys (column -> table), the key as written."""
    found = {}
    for name, body in TABLE.findall(text):
        columns, refs, key, unique = [], {}, set(), []
        for column, _, rest in COLUMN.findall(body):
            columns.append(column)
            if ref := REFERENCE.search(rest):
                refs[column] = ref.group(1)
            if "PRIMARY KEY" in rest:
                key.add(column)
            if "UNIQUE" in rest:
                unique.append({column})
        unique += [{c.strip() for c in listed.split(",")} for listed in TABLE_KEY.findall(body)]
        for candidate in unique:
            if key == {"id"} or not key:
                key = candidate
        found[name] = (columns, refs, key)
    return found


def parse_schema(text: str) -> dict[str, Table]:
    """Tables with their natural key: a surrogate `id` gives way to a UNIQUE (on the column or the
    table), a foreign key in the key to the natural key of the table it points at."""
    tables_raw = raw(text)
    resolved: dict[str, set[str]] = {}

    def natural_key(name: str, seen: frozenset[str]) -> set[str]:
        if name not in resolved:
            _, refs, key = tables_raw[name]
            natural: set[str] = set()
            for column in key:
                # chain followed to its end: sqm -> sky -> fingerprint of the frames
                target = refs.get(column, "")
                inner = set()
                if target in tables_raw and target not in seen:
                    inner = natural_key(target, seen | {name})
                natural |= inner or {column}
            resolved[name] = set() if natural == {"id"} else natural
        return resolved[name]

    tables = {}
    for name, (columns, _, key) in tables_raw.items():
        natural = natural_key(name, frozenset())
        rest = tuple(c for c in columns if c not in key and c not in natural)
        tables[name] = Table(name, frozenset(natural), rest)
    return tables


def same_columns(tables: dict[str, Table]) -> list[Entry]:
    """Pairs of tables keyed alike sharing a fact."""
    entries = []
    for a, b in itertools.combinations(sorted(tables), 2):
        ta, tb = tables[a], tables[b]
        shared = sorted((set(ta.columns) & set(tb.columns)) - SERVICE)
        if ta.key and ta.key == tb.key and shared:
            entries.append(Entry("colonne", (SCHEMA,), f"{a} = {b}: {', '.join(shared)}"))
    return entries


def columns(root: Path = ROOT) -> list[Entry]:
    return same_columns(parse_schema((root / SCHEMA).read_text(encoding="utf-8")))


def same_routes(routes: list[Route]) -> list[Entry]:
    """GET routes answering the same model, or models with the same fields."""
    entries = []
    for a, b in itertools.combinations(sorted(routes, key=lambda r: r.path), 2):
        keys_a = frozenset(map(simili.field_key, a.fields))
        same_fields = len(a.fields) >= simili.MIN_FIELDS and keys_a == frozenset(
            map(simili.field_key, b.fields)
        )
        if a.model != b.model and not same_fields:
            continue
        files = tuple(sorted({a.file, b.file}))
        models = a.model if a.model == b.model else " = ".join(sorted({a.model, b.model}))
        entries.append(Entry("rotte", files, f"GET {a.path} = GET {b.path}: {models}"))
    return sorted(entries, key=Entry.line)


def _model_of(annotation: Any) -> Any:
    """The model of a response: `X`, or the item of `list[X]`."""
    args = getattr(annotation, "__args__", None)
    candidate = args[0] if args else annotation
    return candidate if hasattr(candidate, "model_fields") else None


def _api_routes(routes: list[Any]) -> list[Any]:
    """API routes, those of the included routers too (FastAPI wraps each one)."""
    from fastapi.routing import APIRoute

    found = []
    for route in routes:
        if isinstance(route, APIRoute):
            found.append(route)
        elif inner := getattr(route, "original_router", None):
            found += _api_routes(inner.routes)
    return found


def app_routes() -> list[Route]:
    """The GET routes of the app, built on a throwaway database as `tools/openapi.py` does."""
    import tempfile

    import openapi  # noqa: F401 - puts backend/ on the path
    from astrolog.api.app import create_app

    with tempfile.TemporaryDirectory() as tmp:
        app = create_app(Path(tmp) / "schema.db", data_root=tmp)
    found = []
    for route in _api_routes(app.routes):
        if "GET" not in (route.methods or set()):
            continue
        model = _model_of(route.response_model)
        if model is None:
            continue
        module = route.endpoint.__module__.replace(".", "/")
        # a field with its type: two envelopes {items, total} of different rows are no twins
        fields = tuple(f"{n}: {f.annotation}" for n, f in model.model_fields.items())
        # module and name: two models called alike in two modules are two models
        name = f"{model.__module__.rsplit('.', 1)[-1]}.{model.__name__}"
        found.append(Route(route.path, f"backend/{module}.py", name, fields))
    return found


def routes() -> list[Entry]:
    return same_routes(app_routes())
