"""Projects, read: their rows as `project_frames`, `project_hours`, `project_ahead`,
`project_seasons` and `project_measures` wrote them. Sums and names only."""

import math
import sqlite3
from collections import defaultdict
from collections.abc import Mapping
from typing import Any

from ..db import config
from ..vocab.bodies import ADDED_SLUG
from . import project_offers, rigs
from .announced_hours import Hours
from .declarations import answer_key
from .nights import shooting_of
from .project_ahead import Group
from .project_frames import FRAMING_COLUMNS, LAST_NIGHTS
from .project_write import UNANSWERED

# its name: the object's primary, else the catalog's, else the added object's
_OBJECT_NAME = """COALESCE(
         (SELECT n.name FROM objects o JOIN object_names n ON n.object_id = o.id
           WHERE o.catalog_slug = p.catalog_slug AND n.is_primary = 1),
         c.name, a.name, p.catalog_slug) AS object_name"""
# Joins naming a project's object: its catalog entry or its added object.
_NAMES = """LEFT JOIN catalog_entries c ON c.slug = p.catalog_slug
LEFT JOIN added_objects a ON :added || a.key = p.catalog_slug"""
# Every project with its object's names, its ahead row and its tonight row.
_PROJECTS = f"""
SELECT p.*, {_OBJECT_NAME},
       c.common_name, h.grp, h.back_month, h.stalled_since, h.stalled_first, h.stalled_last,
       h.stalled_for_months, h.next_night, h.next_visible_s, h.shooting, h.window_until,
       t.night_date AS t_night, t.state AS t_state, t.transit AS t_transit,
       t.moon_deg AS t_moon_deg, t.visible_s AS t_visible_s, t.exposure_s AS t_exposure_s
FROM projects p {_NAMES}
LEFT JOIN project_ahead h ON h.project_id = p.id
LEFT JOIN project_tonight t ON t.project_id = p.id
"""  # noqa: S608 - constant fragments of this file
# Columns of a project's tonight row, read with a `t_` prefix.
_TONIGHT = ("state", "transit", "moon_deg", "visible_s", "exposure_s")
# Columns of a project's written measures.
_MEASURES = ("frames", "fwhm_arcsec", "fwhm_px", "eccentricity", "sqm", "sampling")
# A project's nights as `project_frames` wrote them (#141), with site, dark and Moon; newest first.
_NIGHTS = """
SELECT n.id, n.night_date, s.name AS site, m.dark_s, m.moonless_dark_s, m.illumination_pct,
       pn.frames, pn.integration_s, pn.untimed
FROM project_nights pn JOIN nights n ON n.id = pn.night_id JOIN sites s ON s.id = n.site_id
LEFT JOIN night_moons m ON m.night_id = n.id
WHERE pn.project_id = ?
ORDER BY n.night_date DESC, n.id DESC
"""
# module level: mutmut upper-cases SQL in functions, and SQLite ignores case; rows are read
# as dicts for the same reason, `sqlite3.Row` ignores a key's case too

# A project still being shot: the condition every reader of open projects composes.
OPEN = "finished_at IS NULL"
_FILTERS = "SELECT name, passband FROM filters"  # Every filter's name and band.
_HOURS = "SELECT * FROM project_hours WHERE {}"  # Projects' hours per filter, `{}` a condition.
_GOALS = "SELECT * FROM project_goals WHERE role = 'light' AND {}"  # stars have no goal
# Projects' announced hours no scan has read, per filter and night.
_ANNOUNCED = "SELECT * FROM project_announced WHERE {} ORDER BY night_date"
# A project's whole plan: every goal, by role, panel and filter.
_PLAN = "SELECT * FROM project_goals WHERE project_id = ? ORDER BY role, panel, filter_key"
_ONE = "project_id = ?"  # Condition: one project.
_ALL = "1"  # Condition: every project.
_BY_ID = " WHERE p.id = :id"  # Narrows the projects read to one.
# Alta, Media, Bassa first (planner.md, "Crea"), then the order of creation
_IN_ORDER = " ORDER BY CASE p.priority WHEN 'high' THEN 0 WHEN 'medium' THEN 1 ELSE 2 END, p.id"
# A project's visible seconds per month, and whether the month is good.
_SEASONS = "SELECT month, visible_s, good FROM project_seasons WHERE project_id = ? ORDER BY month"
# A project's measure medians.
_MEASURED = f"SELECT {', '.join(_MEASURES)} FROM project_measures WHERE project_id = ?"  # noqa: S608
_OFFER_HOURS = "SELECT * FROM project_offer_hours WHERE {}"  # Hours of the offered pairs.
_OF_SLUG = "catalog_slug = ?"  # Condition: one object.
# How many asked project offers wait for an answer.
_WAITING = f"SELECT COUNT(*) FROM ({UNANSWERED})"  # noqa: S608 - constant fragments


def _filters(conn: sqlite3.Connection) -> dict[str, tuple[str, str]]:
    """filter key -> (Gear's name, passband)."""
    return {answer_key("filter", r[0]): (r[0], r[1]) for r in conn.execute(_FILTERS)}


def _dicts(cursor: sqlite3.Cursor) -> list[dict[str, Any]]:
    """A query's rows as plain dicts, keys case-sensitive."""
    return [dict(r) for r in cursor]


def _hours(conn: sqlite3.Connection, where: str, args: tuple[Any, ...]) -> dict[int, list[dict]]:
    """Done, announced and goals per (panel, filter), one list per project: a goal without frames
    shows."""
    rows: dict[int, dict[tuple[int, str], dict]] = defaultdict(dict)

    def slot(r: dict[str, Any]) -> dict:
        """The row's place, empty the first time."""
        bare = {
            "panel": r["panel"], "filter_key": r["filter_key"], "done_s": 0.0, "frames": 0,
            "untimed": 0, "goal_s": None, "exposure_s": None, "provisional_s": 0.0,
            "not_found_s": 0.0,
        }  # fmt: skip
        return rows[r["project_id"]].setdefault((r["panel"], r["filter_key"]), bare)

    for r in _dicts(conn.execute(_HOURS.format(where), args)):
        slot(r).update(done_s=r["integration_s"], frames=r["frames"], untimed=r["untimed"])
    for r in _dicts(conn.execute(_GOALS.format(where), args)):
        slot(r).update(goal_s=r["goal_s"], exposure_s=r["exposure_s"])
    for r in _dicts(conn.execute(_ANNOUNCED.format(where), args)):
        slot(r)[f"{r['state']}_s"] += r["integration_s"]
    names = _filters(conn)
    out: dict[int, list[dict]] = {}
    for pid, slots in rows.items():
        for s in slots.values():
            s["filter_name"], s["passband"] = names.get(s["filter_key"], (None, None))
        out[pid] = sorted(slots.values(), key=lambda s: (s["panel"], s["filter_key"]))
    return out


def slots_by_project(conn: sqlite3.Connection) -> dict[int, list[dict]]:
    """Every project's done and goals per (panel, filter), with the filter's name and band."""
    return _hours(conn, _ALL, ())


def filter_names(conn: sqlite3.Connection) -> dict[str, tuple[str, str]]:
    """filter key -> (Gear's name, passband)."""
    return _filters(conn)


def planned_filters(conn: sqlite3.Connection, project_id: int) -> list[str]:
    """The filter keys of a project's light rows, each once."""
    rows = _dicts(conn.execute(_GOALS.format(_ONE), (project_id,)))
    return sorted({r["filter_key"] for r in rows})


def goal_rows(slots: list[dict], panels: int) -> list[dict]:
    """A mosaic's panel goals replace the whole only when every panel has one (planner.md)."""
    with_goal = [s for s in slots if s.get("goal_s")]
    by_panel = {s["panel"] for s in with_goal if s["panel"] > 0}
    if panels > 1 and by_panel == set(range(1, panels + 1)):
        return [s for s in with_goal if s["panel"] > 0]
    return [s for s in with_goal if s["panel"] == 0]


def goal_of(slots: list[dict], panels: int) -> float | None:
    """A project's goal in seconds, summed over the rows that count; None without one."""
    rows = goal_rows(slots, panels)
    return sum(s["goal_s"] for s in rows) if rows else None


def _framing(r: dict[str, Any]) -> dict | None:
    """A row's framing (centre, angle, grid, overlap), None without a centre."""
    if r["ra_deg"] is None:
        return None
    return {k: r[k] for k in FRAMING_COLUMNS}


def panels_of(r: Mapping[str, Any]) -> int:
    """A project's panel count: its grid's cells with a framing, else 1."""
    return r["cols"] * r["rows"] if r["ra_deg"] is not None else 1


def done_by_filter(conn: sqlite3.Connection, project_id: int) -> dict[str, float]:
    """A project's seconds done per filter key, every panel; a filter only with frames."""
    done: dict[str, float] = {}
    for s in _hours(conn, _ONE, (project_id,)).get(project_id, []):
        if s["frames"]:
            done[s["filter_key"]] = done.get(s["filter_key"], 0.0) + s["done_s"]
    return done


def announced_by_filter(
    conn: sqlite3.Connection, project_id: int, state: Hours
) -> dict[str, float]:
    """A project's announced seconds of one state per filter key, every panel."""
    found: dict[str, float] = {}
    for r in _dicts(conn.execute(_ANNOUNCED.format(_ONE), (project_id,))):
        if r["state"] == state:
            found[r["filter_key"]] = found.get(r["filter_key"], 0.0) + r["integration_s"]
    return found


def not_found(conn: sqlite3.Connection, project_id: int) -> list[dict]:
    """The nights whose announced frames no scan found, oldest first, with their filters' names;
    a filter Gear lost by its key."""
    names = _filters(conn)
    nights: dict[str, list[dict]] = defaultdict(list)
    for r in _dicts(conn.execute(_ANNOUNCED.format(_ONE), (project_id,))):
        if r["state"] != Hours.NOT_FOUND:
            continue
        name, passband = names.get(r["filter_key"], (r["filter_key"] or None, None))
        said = {"filter_name": name, "passband": passband}
        if said not in nights[r["night_date"]]:  # a mosaic's panels say the filter once
            nights[r["night_date"]].append(said)
    return [{"night_date": night or None, "filters": said} for night, said in nights.items()]


def to_shoot_s(goal: float, done: float, provisional: float, margin_pct: float) -> float:
    """What is left to shoot of a filter, never below zero (notte-col-plugin.md par. 2): the margin
    covers the frames announced too, still to be discarded."""
    return max(0.0, (goal - done) * (1 + margin_pct / 100) - provisional)


def done_pct(done: float, goal: float | None) -> int | None:
    """Rounded, but never 100 before the goal: the ring's tick and the number agree."""
    if not goal:
        return None
    pct = round(done / goal * 100)
    return min(pct, 99) if done < goal else pct


def _agreed_exposure(rows: list[dict]) -> float | None:
    """The one exposure the plan rows give, None when they disagree or none says."""
    values = {r.get("exposure_s") for r in rows if r.get("exposure_s") or r.get("goal_s")}
    return values.pop() if len(values) == 1 else None


def _bar(slots: list[dict], panels: int) -> list[dict]:
    """Every panel of a filter together; its goal from the rows the project's goal counts; frames,
    and the plan's exposure when its rows agree (tavola Progetti v139)."""
    by: dict[str, dict] = {}
    for s in slots:
        b = by.setdefault(s["filter_key"], {
            "filter_key": s["filter_key"], "filter_name": s["filter_name"],
            "passband": s["passband"], "done_s": 0.0, "untimed": 0, "goal_s": None,
            "frames": 0,
        })  # fmt: skip
        b["done_s"] += s["done_s"]
        b["untimed"] += s["untimed"]
        b["frames"] += s["frames"]
    for s in goal_rows(slots, panels):
        b = by[s["filter_key"]]
        b["goal_s"] = (b["goal_s"] or 0) + s["goal_s"]
    for key, b in by.items():
        plan = [s for s in slots if s["filter_key"] == key]
        b["done_pct"] = done_pct(b["done_s"], b["goal_s"])
        b["exposure_s"] = _agreed_exposure(plan)
        b["goal_frames"] = (
            math.ceil(b["goal_s"] / b["exposure_s"]) if b["goal_s"] and b["exposure_s"] else None
        )
    return sorted(by.values(), key=lambda b: (-b["done_s"], b["filter_key"]))


def shares_field(slots: list[dict]) -> bool:
    """No panel has a goal of its own: each panel takes an even share of the field's."""
    return not any(s.get("goal_s") and s["panel"] > 0 for s in slots)


def panels(slots: list[dict], count: int) -> list[dict]:
    """Panels 1..count. With no panel goal at all each takes an even share of the whole
    field's (tavola Progetti); else each its own, null where it has none."""
    if count <= 1:
        return []
    own = {p for s in slots if s.get("goal_s") and (p := s["panel"]) > 0}
    whole = sum(s["goal_s"] for s in slots if s["panel"] == 0 and s.get("goal_s")) or None
    share = whole / count if shares_field(slots) and whole is not None else None
    out = []
    for p in range(1, count + 1):
        mine = [s for s in slots if s["panel"] == p]
        goal = sum(s["goal_s"] for s in mine if s.get("goal_s")) if p in own else share
        done = sum(s["done_s"] for s in mine)
        out.append({
            "panel": p, "done_s": done, "frames": sum(s["frames"] for s in mine),
            "untimed": sum(s["untimed"] for s in mine),
            "goal_s": goal, "done_pct": done_pct(done, goal),
        })  # fmt: skip
    return out


def _stalled(r: dict[str, Any]) -> dict:
    """A stalled project's since date, first and last empty month, and months stalled."""
    return {
        "since": r["stalled_since"], "first_month": r["stalled_first"],
        "last_month": r["stalled_last"], "for_months": r["stalled_for_months"],
    }  # fmt: skip


def _row(
    r: dict[str, Any], slots: list[dict], rig: tuple[int | None, str | None], last: str | None
) -> dict:
    """A Progetti row: names, rig, group, hours done and goal, bar, nights, panels, tonight."""
    done = sum(s["done_s"] for s in slots)
    count = panels_of(r)
    goal = goal_of(slots, count)
    bar = _bar(slots, count)
    # Per filter as Crea counts (#141): one filter's extra does not cover another's missing hours.
    toward = sum(min(b["done_s"], b["goal_s"]) for b in bar if b["goal_s"] is not None)
    missing = None if goal is None else goal - toward
    group = r["grp"] or (Group.FINISHED if r["finished_at"] else Group.RUNNING)
    nxt = None
    if r["next_night"]:
        nxt = {"night_date": r["next_night"], "visible_s": r["next_visible_s"]}
    return {
        "id": r["id"], "catalog_slug": r["catalog_slug"], "name": r["name"],
        "object_name": r["object_name"], "common_name": r["common_name"], "rig_id": rig[0],
        "rig_title": rig[1], "group": group, "done_s": done, "goal_s": goal,
        "untimed": sum(s["untimed"] for s in slots),
        "provisional_s": sum(s["provisional_s"] for s in slots),
        "not_found_s": sum(s["not_found_s"] for s in slots),
        "missing_s": missing, "over_s": done - goal if missing == 0 and goal is not None else 0.0,
        "done_pct": done_pct(done if missing == 0 else toward, goal), "goal_reached": missing == 0,
        "bar": bar,
        "last_night": last, "next_night": nxt, "back_month": r["back_month"],
        "stalled": _stalled(r) if group == Group.STALLED else None,
        "finished_at": r["finished_at"], "origin": r["origin"], "priority": r["priority"],
        "framing": _framing(r),
        "kind": "mosaic" if count > 1 else r["shooting"], "panel_count": count,
        "panels": panels(slots, count), "window_until_month": r["window_until"],
        "tonight": _tonight(r),
    }  # fmt: skip


def _tonight(r: dict[str, Any]) -> dict | None:
    """A project's written tonight: state, transit, Moon, visible s, exposure; None if unwritten."""
    if r["t_state"] is None:
        return None
    return {"night_date": r["t_night"], **{k: r[f"t_{k}"] for k in _TONIGHT}}


def _rigs(conn: sqlite3.Connection) -> dict[str, tuple[int, str]]:
    """Rig key -> (rig id, its title)."""
    titles = rigs.titles(conn)
    return {key: (r["id"], titles[r["id"]]) for key, r in rigs.rigs_with_keys(conn)}


def rows(conn: sqlite3.Connection, project_id: int | None = None) -> list[dict]:
    """Progetti rows, all or one project's, by priority then creation."""
    where, args = (_ONE, (project_id,)) if project_id is not None else (_ALL, ())
    hours = _hours(conn, where, args)
    by_key = _rigs(conn)
    last = dict(conn.execute(LAST_NIGHTS).fetchall())
    sql = _PROJECTS + (_BY_ID if project_id is not None else "") + _IN_ORDER
    return [
        _row(r, hours.get(r["id"], []), by_key.get(r["rig_key"], (None, None)), last.get(r["id"]))
        for r in _dicts(conn.execute(sql, {"added": ADDED_SLUG, "id": project_id}))
    ]


def detail(conn: sqlite3.Connection, project_id: int) -> dict | None:
    """A project's row with its filters, nights, saved plan, months and measures; None if gone."""
    found = rows(conn, project_id)
    if not found:
        return None
    out = found[0]
    out["filters"] = _hours(conn, _ONE, (project_id,)).get(project_id, [])
    unplaced = sum(s["frames"] for s in out["filters"] if s["panel"] == 0)
    out["unplaced_frames"] = unplaced if out["panel_count"] > 1 else 0
    out["nights"] = _nights(conn, project_id)
    out["not_found"] = not_found(conn, project_id)
    out["plan"] = _plan(conn, project_id)
    out["months"] = [
        {"month": r[0], "visible_s": r[1], "good": bool(r[2])}
        for r in conn.execute(_SEASONS, (project_id,))
    ]
    m = conn.execute(_MEASURED, (project_id,)).fetchone()
    out["measures"] = None if m is None else dict(zip(_MEASURES, m, strict=True))
    return out


def _plan(conn: sqlite3.Connection, project_id: int) -> list[dict]:
    """Crea's rows as saved, light first, with Gear's name of each filter."""
    names = _filters(conn)
    out = []
    for r in _dicts(conn.execute(_PLAN, (project_id,))):
        r.pop("project_id")
        r["filter_name"], r["passband"] = names.get(r["filter_key"], (None, None))
        out.append(r)
    return out


def _nights(conn: sqlite3.Connection, project_id: int) -> list[dict]:
    """The night's kind of shooting, by the Nights page's own rule (`nights.shooting_of`)."""
    rule = config.moon_rule(config.read(conn))
    read = conn.execute(_NIGHTS, (project_id,)).fetchall()
    found = [dict(r) for r in read]
    kinds = shooting_of(read, rule)
    return [
        {
            "night_id": r["id"],
            "night_date": r["night_date"],
            "site": r["site"],
            "integration_s": r["integration_s"],
            "frames": r["frames"],
            "untimed": r["untimed"],
            "shooting": kinds.get(r["id"], {}).get("kind"),
        }  # fmt: skip
        for r in found
    ]


# The first reading's question (`project_offers`): the pairs no answer closed, most recent first.
_OFFERS = f"""
SELECT p.*, {_OBJECT_NAME}, c.common_name FROM project_offers p {_NAMES}
WHERE p.asked = 1 AND NOT EXISTS (SELECT 1 FROM project_offer_answers x
                  WHERE x.catalog_slug = p.catalog_slug AND x.rig_key = p.rig_key)
ORDER BY p.last_night IS NULL, p.last_night DESC, object_name
"""  # noqa: S608 - constant fragments of this file
# Every pair of one object, most hours first (the Planner's "your frames").
_FOUND = "SELECT * FROM project_offers WHERE catalog_slug = ? ORDER BY integration_s DESC, rig_key"


def _offer_hours(
    conn: sqlite3.Connection, slug: str | None = None
) -> dict[tuple[str, str], list[dict]]:
    """Hours per filter of each (object, rig) with frames and no project, most done first."""
    names = _filters(conn)
    hours: dict[tuple[str, str], list[dict]] = defaultdict(list)
    where, args = (_ALL, ()) if slug is None else (_OF_SLUG, (slug,))
    for h in _dicts(conn.execute(_OFFER_HOURS.format(where), args)):
        name, band = names.get(h["filter_key"], (None, None))
        hours[(h["catalog_slug"], h["rig_key"])].append({
            "filter_key": h["filter_key"], "filter_name": name, "passband": band,
            "done_s": h["integration_s"], "frames": h["frames"], "untimed": h["untimed"],
        })  # fmt: skip
    for slots in hours.values():
        slots.sort(key=lambda h: (-h["done_s"], h["filter_key"]))  # most done first
    return hours


def offers(conn: sqlite3.Connection) -> list[dict]:
    """Each pair still asked with its hours per filter; empty until the question is asked."""
    if not project_offers.asked(conn):
        return []
    hours = _offer_hours(conn)
    titles = rigs.titles(conn)
    return [
        {
            "catalog_slug": r["catalog_slug"],
            "rig_key": r["rig_key"],
            "object_name": r["object_name"],
            "common_name": r["common_name"],
            "rig_title": titles.get(r["rig_id"]),
            "done_s": r["integration_s"],
            "frames": r["frames"],
            "last_night": r["last_night"],
            "filters": hours[(r["catalog_slug"], r["rig_key"])],
        }  # fmt: skip
        for r in _dicts(conn.execute(_OFFERS, {"added": ADDED_SLUG}))
    ]


def found(conn: sqlite3.Connection, slug: str) -> list[dict]:
    """Each rig with frames of this object and no project, as written now: not waiting for the
    question, the frames still being read move it. A rig with a project is in `rows`."""
    hours = _offer_hours(conn, slug)
    titles = rigs.titles(conn)
    return [
        {
            "rig_id": r["rig_id"],
            "rig_key": r["rig_key"],
            "rig_title": titles.get(r["rig_id"]),
            "frames": r["frames"],
            "nights": r["nights"],
            "done_s": r["integration_s"],
            "last_night": r["last_night"],
            "filters": hours[(slug, r["rig_key"])],
            "framing": _framing(r),
        }  # fmt: skip
        for r in _dicts(conn.execute(_FOUND, (slug,)))
    ]


def offers_state(conn: sqlite3.Connection) -> dict[str, Any]:
    """How many pairs wait, and whether "Decido dopo" hid the cards."""
    waiting = conn.execute(_WAITING).fetchone()[0]
    asked = waiting if waiting and project_offers.asked(conn) else 0
    return {"asked": asked, "later": config.read(conn).offers_later_at is not None}
