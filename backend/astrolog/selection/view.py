"""The selection page for the nights the user picks (selezione.md, C4): sums of rows `rewrite`
and the gestures wrote, per object and setup and per filter tab. No bound, no state redone."""

import json
import sqlite3
from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..vocab.filters import DISPLAY_ORDER, Passband
from . import project, read
from .aside import SetAside
from .files import FOLDER
from .rewrite import DISCARD_STATES

HAND_STATES = frozenset({"discard_by_hand"})  # frame states the user's hand sent to discard

# Every evening with an applied selection frame, and how many frames it has.
_NIGHTS = """
SELECT n.night_date AS date, COUNT(DISTINCT s.frame_id) AS frames
FROM selection_frames AS s JOIN frames AS f ON f.id = s.frame_id
JOIN nights AS n ON n.id = f.night_id
WHERE s.draft = 0 GROUP BY n.night_date ORDER BY n.night_date
"""
# Applied selection frames of the given nights: state, group, seconds, bytes, folder, past folder.
_ROWS = """
SELECT s.frame_id, s.state, s.group_id, f.exposure_s, f.set_aside,
       (SELECT COALESCE(SUM(x.size), 0) FROM pipeline_files AS x
        WHERE x.frame_id = f.id AND x.state = 'present') AS size,
       r.path AS root, pf.rel_dir, mv.was_rel_path AS was
FROM selection_frames AS s JOIN frames AS f ON f.id = s.frame_id
JOIN nights AS n ON n.id = f.night_id
LEFT JOIN pipeline_files AS pf ON pf.id = (SELECT MIN(y.id) FROM pipeline_files AS y
                                            WHERE y.frame_id = f.id AND y.state = 'present')
LEFT JOIN pipeline_roots AS r ON r.id = pf.root_id
LEFT JOIN selection_moves AS mv ON mv.file_id = pf.id
WHERE s.draft = 0 AND n.night_date IN ({marks})
ORDER BY f.date_obs, f.id
"""
_BANDS = "SELECT id, passband FROM filters"  # each filter's passband, by id


@dataclass(frozen=True)
class _Row:
    """One frame of a selection tab: state, group, exposure, size, set-aside flag and folders."""

    frame_id: int
    state: str
    group_id: int
    seconds: float
    size: int
    aside: bool
    root: str | None
    rel_dir: str | None
    was: str | None

    @property
    def discard(self) -> bool:
        """Whether the frame is to discard and not yet set aside."""
        return not self.aside and self.state in DISCARD_STATES

    @property
    def kept(self) -> bool:
        """Whether the frame is kept and not set aside."""
        return not self.aside and self.state not in DISCARD_STATES

    def folder(self) -> str | None:
        """The frame's folder on the disk now, or None without a root."""
        return None if self.root is None else str(Path(self.root) / (self.rel_dir or ""))

    def came_from(self) -> str | None:
        """The folder the frame was moved from, or None if the app did not move it."""
        if self.root is None or self.was is None:
            return None
        return str(Path(self.root) / Path(self.was).parent)


def nights(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    """Every evening with a frame of the selection, for the calendar."""
    return [dict(r) for r in conn.execute(_NIGHTS)]


def chosen(conn: sqlite3.Connection, asked: Sequence[str]) -> list[str]:
    """The nights asked, in order; none asked: the last one with frames (the board's start)."""
    if asked:
        return sorted(set(asked))
    found = nights(conn)
    return [found[-1]["date"]] if found else []


def _scope(
    conn: sqlite3.Connection, asked: Sequence[str], project_id: int | None
) -> tuple[list[str], set[int] | None] | None:
    """The nights and, from a project, its frames (every night it was shot in); None: no such
    project. From the nights the frames are all of theirs (None)."""
    if project_id is None:
        return chosen(conn, asked), None
    ids = project.frame_ids(conn, project_id)
    if ids is None:
        return None
    return project.nights(conn, ids), ids


def _rows(conn: sqlite3.Connection, dates: Sequence[str]) -> list[_Row]:
    """The applied selection frames of the given nights, in shooting order."""
    if not dates:
        return []
    sql = _ROWS.format(marks=", ".join("?" * len(dates)))  # segnaposto-ok: dates
    return [
        _Row(frame_id, state, group_id, exposure_s or 0.0, size, set_aside == SetAside.MOVED,
             root, rel_dir, was)
        for frame_id, state, group_id, exposure_s, set_aside, size, root, rel_dir, was
        in conn.execute(sql, tuple(dates))
    ]  # fmt: skip


def tab_key(group: read.GroupRow) -> str:
    """One tab: filter, exposure, gain, offset, binning (ADR 0050 without the object and setup)."""
    r = group.row
    return json.dumps([r["filter_key"], r["exposure_ms"], r["gain"], r["offset"], r["binning"]])


_RANK = {band: i for i, band in enumerate(DISPLAY_ORDER)}  # a passband's place in the tab order


def _order(group: read.GroupRow, passband: str | None) -> tuple[Any, ...]:
    """Sort key of a tab: passband order, then filter name, then longest exposure first."""
    band = Passband(passband) if passband in _RANK else Passband.UNKNOWN
    r = group.row
    return (_RANK[band], (r["filter_name"] or "").lower(), -(r["exposure_ms"] or 0))


@dataclass
class _Tab:
    """Frames of one tab, over one or more groups."""

    groups: list[read.GroupRow]
    rows: list[_Row]

    @property
    def first(self) -> read.GroupRow:
        """The tab's first group."""
        return self.groups[0]


# A tab's flag and the group column it shows when tabs of one filter differ in it.
_VARIES = (("shows_exposure", "exposure_ms"), ("shows_gain", "gain"),
           ("shows_offset", "offset"), ("shows_binning", "binning"))  # fmt: skip


def _flags(tabs: Iterable[_Tab]) -> dict[str, dict[str, bool]]:
    """Per tab: which of exposure, gain, offset, binning tell it from a tab of the same filter."""
    by_filter: dict[Any, list[_Tab]] = defaultdict(list)
    for tab in tabs:
        by_filter[tab.first.row["filter_key"]].append(tab)
    out: dict[str, dict[str, bool]] = {}
    for same in by_filter.values():
        for tab in same:
            out[tab_key(tab.first)] = {
                flag: len({t.first.row[col] for t in same}) > 1 for flag, col in _VARIES
            }
    return out


def _tabs(groups: list[read.GroupRow], rows: list[_Row], bands: dict[int, str]) -> list[_Tab]:
    """Groups with frames in the nights, gathered into filter tabs, in tab order."""
    by_group: dict[int, list[_Row]] = defaultdict(list)
    for r in rows:
        by_group[r.group_id].append(r)
    tabs: dict[str, _Tab] = {}
    for g in groups:
        if not by_group[g.row["id"]]:
            continue
        tab = tabs.setdefault(tab_key(g), _Tab([], []))
        tab.groups.append(g)
        tab.rows.extend(by_group[g.row["id"]])
    return sorted(tabs.values(), key=lambda t: _order(t.first, bands.get(t.first.row["filter_id"])))


def _count(rows: Sequence[_Row]) -> dict[str, Any]:
    """Beside `_tab_out`, which says the frames."""
    kept = [r for r in rows if r.kept]
    return {"kept": len(kept), "kept_s": sum(r.seconds for r in kept),
            "total_s": sum(r.seconds for r in rows)}  # fmt: skip


def _tab_out(tab: _Tab, flags: dict[str, bool], band: str | None) -> dict[str, Any]:
    """A tab for the page: filter, passband, exposure s, gain, offset, binning, frames, groups."""
    head = tab.first.summary()
    return {
        "key": tab_key(tab.first), "filter_name": head["filter_name"], "passband": band,
        "exposure_s": head["exposure_s"], "gain": head["gain"], "offset": head["offset"],
        "binning": head["binning"], "frames": len(tab.rows), **flags,
        "groups": [g.summary()["key"] for g in tab.groups],
    }  # fmt: skip


def _blocks(tabs: list[_Tab], bands: dict[int, str]) -> list[dict[str, Any]]:
    """Per object and setup (their ids: two names can be alike), a row per filter tab; the flags of
    the block's own tabs."""
    cells: dict[tuple[int, int], list[tuple[read.GroupRow, list[_Row]]]] = defaultdict(list)
    for tab in tabs:
        for g in tab.groups:
            mine = [r for r in tab.rows if r.group_id == g.row["id"]]
            cells[g.row["object_id"], g.row["rig_id"]].append((g, mine))
    out = []
    for parts in cells.values():
        own = [_Tab([g], rows) for g, rows in parts]
        flags = _flags(own)
        head = parts[0][0].summary()
        out.append({
            "object_name": head["object_name"], "object_key": head["object_key"],
            "setup_name": head["setup_name"],
            "rows": [_tab_out(t, flags[tab_key(t.first)], bands.get(t.first.row["filter_id"]))
                     | _count(t.rows) for t in own],
        })  # fmt: skip
    return out


def _folders(rows: Iterable[_Row], aside: bool) -> list[dict[str, Any]]:
    """Discard: the folder and where it goes; aside: the folder in "scartate" and where it was."""
    by: dict[tuple[str | None, str | None], list[_Row]] = defaultdict(list)
    for r in rows:
        key = (r.folder(), r.came_from()) if aside else (r.folder(), _target(r))
        by[key].append(r)
    return [
        {"path": path, ("came_from" if aside else "to"): other, "frames": len(rs),
         "size_bytes": sum(r.size for r in rs), "frame_ids": [r.frame_id for r in rs]}
        for (path, other), rs in by.items()
    ]  # fmt: skip


def _target(r: _Row) -> str | None:
    """Where Sposta takes a frame's folder: the same path under "scartate" on its root."""
    if r.root is None:
        return None
    return str(Path(r.root) / FOLDER / (r.rel_dir or ""))


def _progress(
    conn: sqlite3.Connection, project_id: int, groups: list[read.GroupRow], rows: list[_Row]
) -> dict[str, Any]:
    """A project's ring: its kept seconds per filter key, against every frame of it."""
    keys = {g.row["id"]: g.row["filter_key"] for g in groups}
    kept: dict[str, float] = defaultdict(float)
    for r in rows:
        if r.kept:
            kept[keys[r.group_id]] += r.seconds
    total = sum(r.seconds for r in rows)
    return project.progress(conn, project_id, kept, total, sum(1 for r in rows if not r.kept))


def view(
    conn: sqlite3.Connection, asked: Sequence[str], project_id: int | None = None
) -> dict[str, Any] | None:
    """Selection page for the chosen nights or a project's frames in all its nights: blocks,
    what goes and remains, what is set aside, filter tabs; None: no such project."""
    scope = _scope(conn, asked, project_id)
    if scope is None:
        return None
    dates, ids = scope
    groups = read.groups(conn, dates)
    rows = [r for r in _rows(conn, dates) if ids is None or r.frame_id in ids]
    bands = dict(conn.execute(_BANDS).fetchall())
    tabs = _tabs(groups, rows, bands)
    found = _blocks(tabs, bands)
    flags = _flags(tabs)
    discard = [r for r in rows if r.discard]
    kept = [r for r in rows if r.kept]
    aside = [r for r in rows if r.aside]
    by_filter: dict[str | None, int] = defaultdict(int)
    names = {g.row["id"]: g.row["filter_name"] for g in groups}
    for r in discard:
        by_filter[names.get(r.group_id)] += 1
    not_measured = sum(1 for r in kept if r.state == "not_measured")
    return {
        "nights": nights(conn), "chosen": dates, "projects": project.running(conn),
        "project": None if project_id is None else _progress(conn, project_id, groups, rows),
        "blocks": found if ids is None else project.blocks(found),
        "discard": {
            "frames": len(discard), "seconds": sum(r.seconds for r in discard),
            "size_bytes": sum(r.size for r in discard),
            "by_hand": sum(1 for r in discard if r.state in HAND_STATES),
            "by_filter": [{"filter_name": k, "frames": n} for k, n in by_filter.items()],
            "frame_ids": [r.frame_id for r in discard],
            "folders": _folders(discard, aside=False),
        },
        "remain": {"frames": len(kept), "seconds": sum(r.seconds for r in kept),
                   "total_s": sum(r.seconds for r in rows), "total_frames": len(rows),
                   "not_measured": not_measured},
        "aside": {"frames": len(aside), "size_bytes": sum(r.size for r in aside),
                  "frame_ids": [r.frame_id for r in aside], "folders": _folders(aside, aside=True)},
        "tabs": [_tab_out(t, flags[tab_key(t.first)], bands.get(t.first.row["filter_id"]))
                   for t in tabs],
    }  # fmt: skip


def chart(
    conn: sqlite3.Connection, asked: Sequence[str], tab: str, project_id: int | None = None
) -> dict[str, Any] | None:
    """The frames of one tab in the chosen nights or of a project, each with its group; None: no
    such tab or project."""
    scope = _scope(conn, asked, project_id)
    if scope is None:
        return None
    dates, ids = scope
    wanted = set(dates)
    groups, frames = [], []
    for g in (g for g in read.groups(conn, dates) if tab_key(g) == tab):
        key = g.summary()["key"]
        mine = [f | {"group": key} for f in read.frames(conn, g)
                if f["night"] in wanted and (ids is None or f["id"] in ids)]  # fmt: skip
        if ids is None or mine:
            groups.append(g)
            frames += mine
    if not groups:
        return None
    frames.sort(key=lambda f: (f["start_utc"] or "", f["id"]))
    return {
        "groups": [g.summary() | {"rules": read.rules(conn, g)} for g in groups],
        "frames": frames,
    }
