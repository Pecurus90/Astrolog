"""The Nights' calendar (`docs/domini/notti.md`): a month of nights, one sign per night with the
verdict of its sky, and the month's totals; from the first month with nights to tonight's."""

import datetime as dt
import sqlite3
from typing import Any

from ..db.night_weather import OF_THE_NIGHT
from ..levels import Verdict
from . import counts, nights

# Shown nights of a month with site, sky verdict and frame counts.
_MONTH = f"""
SELECT n.id, n.night_date, s.name AS site,
       json_extract(w.summary_json, '$.verdict') AS verdict,
       {counts.counts_on(counts.Subject.NIGHT)}
FROM nights n JOIN sites s ON s.id = n.site_id
LEFT JOIN weather_nights w ON {OF_THE_NIGHT}
WHERE n.night_date >= ? AND n.night_date < ? AND {counts.SHOWN_NIGHT}
ORDER BY n.night_date, s.name COLLATE NOCASE, n.id
"""  # noqa: S608 - constant fragments of the spine

# Month (YYYY-MM) of the oldest shown night.
_FIRST = f"SELECT substr(MIN(n.night_date), 1, 7) FROM nights n WHERE {counts.SHOWN_NIGHT}"  # noqa: S608
# Month (YYYY-MM) of the newest shown night.
_LAST = f"SELECT substr(MAX(n.night_date), 1, 7) FROM nights n WHERE {counts.SHOWN_NIGHT}"  # noqa: S608


def newest_month(conn: sqlite3.Connection, tonight: dt.date) -> dt.date:
    """First day of the newest night's month; without nights, tonight's."""
    last: str | None = conn.execute(_LAST).fetchone()[0]
    return dt.date.fromisoformat(f"{last}-01") if last else tonight.replace(day=1)


# Shown nights between two dates, any site, with their frame counts.
_SHOTS = f"""
SELECT n.id, n.night_date, s.name AS site, {counts.counts_on(counts.Subject.NIGHT)}
FROM nights n JOIN sites s ON s.id = n.site_id
WHERE n.night_date BETWEEN ? AND ? AND {counts.SHOWN_NIGHT}
ORDER BY n.night_date, s.name COLLATE NOCASE, n.id
"""  # noqa: S608 - constant fragments of the spine


def shots(conn: sqlite3.Connection, first: str, last: str) -> dict[str, list[dict[str, Any]]]:
    """`{night date: [night]}` from any site, for the Moon calendar's star: where, which objects,
    how many frames and how long."""
    rows = conn.execute(_SHOTS, (first, last)).fetchall()
    names = nights.objects_of(conn, [r["id"] for r in rows])
    out: dict[str, list[dict[str, Any]]] = {}
    for r in rows:
        out.setdefault(r["night_date"], []).append(
            {
                "night_id": r["id"],
                "site": r["site"],
                # an object with no name breaks spina-identify invariant 3: left out, not shown
                "objects": [o["name"] for o in names.get(r["id"], []) if o["name"]],
                "frames": r["frames"],
                "integration_s": round(r["integration_s"]),
                "untimed": r["untimed"],
            }
        )
    return out


def _next(month: dt.date) -> dt.date:
    """First day of the following month."""
    return (month.replace(day=28) + dt.timedelta(days=4)).replace(day=1)


def month(
    conn: sqlite3.Connection, first_day: dt.date, kind: str, tonight: dt.date
) -> dict[str, Any]:
    """Days in order, each with its nights (two sites, two signs); `good` counts the go ones."""
    rows = conn.execute(
        _MONTH, (kind, first_day.isoformat(), _next(first_day).isoformat())
    ).fetchall()
    days: dict[int, list[dict[str, Any]]] = {}
    for r in rows:
        day = int(r["night_date"][8:10])
        days.setdefault(day, []).append({"id": r["id"], "site": r["site"], "verdict": r["verdict"]})
    return {
        "month": first_day.isoformat()[:7],
        "days": [{"day": d, "verdict": _best(ns), "nights": ns} for d, ns in days.items()],
        "nights": len(rows),
        "good": sum(r["verdict"] == Verdict.GO for r in rows),
        "integration_s": float(sum(r["integration_s"] for r in rows)),
        "untimed": sum(r["untimed"] for r in rows),
        "first_month": conn.execute(_FIRST).fetchone()[0],
        "last_month": tonight.isoformat()[:7],
        "tonight": tonight.isoformat(),
    }


# Night verdicts from best to worst.
_RANK = [Verdict.GO, Verdict.MARGINAL, Verdict.NOGO]


def _best(nights: list[dict[str, Any]]) -> str | None:
    """The day's colour: its best night's verdict, as the sheet paints it."""
    said = [n["verdict"] for n in nights if n["verdict"] in _RANK]
    return min(said, key=_RANK.index) if said else None
