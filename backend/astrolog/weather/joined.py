"""What the nights (`view`) and the Sun's days (`day_view`) share: each model's hours joined with
the sky sources, an hour as the page reads it, the models' agreement."""

import json
import sqlite3
from collections.abc import Collection, Iterator, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from ..levels import MoonRule
from ..site_of import Site
from . import dew, judge, openmeteo, score, verdict
from .fetches import Source
from .forecast import source_of

SKY_SOURCES = (Source.CAMS, Source.METEOBLUE)  # sources of the sky aloft joined to each hour
# What the sky sources may bring: every hour carries them, `None` where no source gave a value.
SKY_FIELDS = ("seeing_arcsec", "aerosol_optical_depth", "dust_ugm3")

# Source names of the forecast models' rows, `open-meteo/<model>` for each model in MODELS.
_MODEL_SOURCES = tuple(source_of(m) for m in openmeteo.MODELS)
_IN_MODELS = ", ".join("?" * len(_MODEL_SOURCES))  # segnaposto-ok: the models, constants
_IN_SKY = ", ".join("?" * len(SKY_SOURCES))  # segnaposto-ok: the sources, constants
# A site's forecast nights, or days, of every model: hours as written, with source and fetch time.
_MODEL_ROWS = (
    "SELECT night_date, source, fetched_at, hourly_json FROM weather_nights"  # noqa: S608
    f" WHERE site_id = ? AND kind = ? AND source IN ({_IN_MODELS})"
)
# A site's forecast hours from the sky sources.
_SKY_ROWS = (
    "SELECT hourly_json FROM weather_nights"  # noqa: S608
    f" WHERE site_id = ? AND kind = ? AND source IN ({_IN_SKY})"
)

# The keys of a written hour that are not its quantities.
_NOT_VALUES = ("at", "sky", "dark", "nautical", "down")


def model_rows(conn: sqlite3.Connection, site_id: int, kind: str) -> list[sqlite3.Row]:
    """Every model's nights (`forecast.KIND`) or days (`forecast.DAY`) of a site, as written."""
    return conn.execute(_MODEL_ROWS, (site_id, kind, *_MODEL_SOURCES)).fetchall()


def model_of(row: sqlite3.Row) -> str:
    """The model a row comes from, without the service's name."""
    return row["source"].removeprefix(source_of(""))


def _sky_by_hour(conn: sqlite3.Connection, site_id: int, kind: str) -> dict[str, dict[str, Any]]:
    """Every sky source's known values by local instant; an hour a source does not give is
    absent, never filled in."""
    by_hour: dict[str, dict[str, Any]] = {}
    for r in conn.execute(_SKY_ROWS, (site_id, kind, *SKY_SOURCES)):
        for o in json.loads(r["hourly_json"]):
            by_hour.setdefault(o["at"], {}).update(
                {k: v for k, v in o.items() if k != "at" and v is not None}
            )
    return by_hour


def hours_of(
    conn: sqlite3.Connection,
    site: Site,
    kind: str,
    rows: Sequence[sqlite3.Row],
    lit: Mapping[str, int | None],
) -> Iterator[tuple[sqlite3.Row, list[verdict.Hour]]]:
    """Each row with its hours, the sky sources and the dew threshold in; `lit` is the Moon's
    percentage by instant, where it counts."""
    sky = _sky_by_hour(conn, site.id, kind)
    for r in rows:
        yield (
            r,
            [
                verdict.Hour(
                    at=o["at"],
                    sky=o["sky"],
                    dark=o.get("dark"),
                    down=o.get("down"),
                    nautical=o.get("nautical"),
                    values={
                        **{k: v for k, v in o.items() if k not in _NOT_VALUES},
                        **dict.fromkeys(SKY_FIELDS),
                        **sky.get(o["at"], {}),
                        "moon_illumination_pct": lit.get(o["at"]),
                        "dew_threshold_c": dew.threshold_c(
                            o.get("dew_point_c"),
                            o.get("cloud_total_pct"),
                            o.get("wind_kmh"),
                            site.elevation_m,
                        ),
                    },
                )
                for o in json.loads(r["hourly_json"])
            ],
        )


def light(h: verdict.Hour) -> dict[str, Any]:
    """The hour's Transparency in tenths and its word, judged on the number written."""
    clear = score.transparency(h)
    t = None if clear is None else round(clear, 1)
    return {"transparency": t, "verdict": score.verdict_of(t)}


@dataclass(frozen=True, slots=True)
class Marks:
    """The hours, by instant, the page draws, those judged, those the summary counts as clear, and
    the exposure each gives (the night's alone)."""

    shown: Collection[str]
    judged: Collection[str]
    clear: Collection[str]
    exposure: Mapping[str, int]


def hours_json(hours: Sequence[verdict.Hour], rule: MoonRule, marks: Marks) -> str:
    """Each hour with its values as shown, its words and its marks."""
    return json.dumps(
        [
            {
                **h.row(),
                **judge.shown_values({**h.values, "dew_spread_c": judge.spread(h)}),
                "dew_threshold_c": dew.shown_threshold(
                    judge.spread(h), h.values.get("dew_threshold_c")
                ),
                "levels": judge.hour_levels(h, rule),
                **light(h),
                "exposure_s": marks.exposure.get(h.at),
                "shown": h.at in marks.shown,
                "judged": h.at in marks.judged,
                "clear": h.at in marks.clear,
            }
            for h in hours
        ]
    )


def agreement(said: Sequence[verdict.Verdict | None]) -> dict[str, int]:
    """How many models say go, marginal, nogo or do not know; a model that wrote nothing that
    night does not know, it is not one model fewer."""
    total = len(openmeteo.MODELS)
    counts: dict[str, int] = {**dict.fromkeys(verdict.Verdict, 0), "unknown": 0}
    for v in [*said, *[None] * (total - len(said))]:
        counts[v or "unknown"] += 1
    return {**counts, "total": total}
