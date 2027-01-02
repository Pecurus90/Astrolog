"""Registering is permissive: a folder may not answer now (a NAS switched off). `frames` comes
from the database, never the disk: counting on disk is the wizard's explicit `probe`."""

import logging
import os
import sqlite3
import threading
import time
from typing import Final

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from starlette.datastructures import State

from ..clock import now_iso
from ..db.transaction import transaction
from ..pipeline import recognise, roots
from ..pipeline.walk import subfolders, walk_dir
from ..spine import folder_move, typeless_answer
from ..spine.stages import StageName, count_pending
from . import work
from .deps import get_db
from .models import (
    BrowseOut,
    FolderCreate,
    FolderEntry,
    FolderList,
    FolderMove,
    FolderOut,
    MoveCheck,
    MoveChecked,
    MovedFrom,
    Overlapping,
    PathInfo,
    PathProbe,
    ProbeOut,
    RetireOut,
)
from .paths import root_readable, same_folder, validate_root

router = APIRouter(prefix="/api/v1", tags=["folders"])
log = logging.getLogger(__name__)

# "10 seconds is about the limit for keeping the user's attention focused on the dialogue"
# (Nielsen, *Response Times: The 3 Important Limits*, 1993); checked between folders.
PROBE_SECONDS: Final = 10  # [C Nielsen 1993: 10 s attention limit]

# Registered folders with their id, name, root path, creation time and frame count.
_SELECT = (
    "SELECT f.id, f.name, f.path AS root_path, f.created_at,"
    " (SELECT frames FROM root_frames r WHERE r.root_id = f.id) AS frames FROM pipeline_roots f"
)


class _Probe(threading.Thread):
    """One question to one root; the answer stays on the thread that got it."""

    def __init__(self, root: str) -> None:
        """A daemon thread for `root`, its answer None until `run` has asked."""
        super().__init__(daemon=True)
        self.root = root
        self.answer: bool | None = None

    def run(self) -> None:
        """Asks whether the root can be read, and keeps the answer on the thread."""
        self.answer = root_readable(self.root)


# One probe per root still asking from an earlier call: a silent share is not asked again.
_asking: dict[str, _Probe] = {}
_asking_lock = threading.Lock()


def _reachable(roots: list[str], deadline: float | None = None) -> dict[str, bool | None]:
    """Every folder asked at once under one deadline: one that has not answered when time is up is
    `None`, and its thread is left behind instead of holding the answer; the next call joins it."""
    threads: dict[str, _Probe] = {}
    with _asking_lock:
        for root in set(roots):
            if (old := _asking.get(root)) is None or not old.is_alive():
                _asking[root] = _Probe(root)
                _asking[root].start()
            threads[root] = _asking[root]
    if deadline is None:
        deadline = time.monotonic() + PROBE_SECONDS
    for root, thread in threads.items():
        thread.join(max(0.0, deadline - time.monotonic()))
        if thread.is_alive():
            log.warning("folder %s did not answer within the deadline", root)
    return {root: None if threads[root].is_alive() else threads[root].answer for root in roots}


def is_away(conn: sqlite3.Connection, root: str) -> bool:
    """One folder of the archive cannot be read now, under the same deadline; one taken off the
    archive is not away."""
    in_use = any(r["path"] == root for r in roots.active(conn))
    return in_use and _reachable([root])[root] is not True


def _out(row: sqlite3.Row, *, reactivated: bool = False) -> FolderOut:
    """A folder row for the API, with whether its root answers now."""
    return FolderOut(
        **dict(row), reachable=root_readable(row["root_path"]), reactivated=reactivated
    )


@router.get("/folders/path-info", response_model=PathInfo)
def path_info(request: Request) -> PathInfo:
    """How paths are shaped on THIS machine, and whether there is a confined data root."""
    return PathInfo(
        family="windows" if os.name == "nt" else "posix", data_root=request.app.state.data_root
    )


@router.post("/folders/probe", response_model=ProbeOut)
def probe(
    body: PathProbe, request: Request, conn: sqlite3.Connection = Depends(get_db)
) -> ProbeOut:
    """Looks at a path without registering it. It also counts the online-only FITS: they are
    there, even if not on the disk, and whoever keeps the archive under OneDrive must not read "0"
    on the folder they have just chosen.

    `moved_from` is the registered folder these files belonged to, when the place is one moved here
    (`moved_check` says why it is missing). Count and recognition share `PROBE_SECONDS`. `inside`
    and `holds` are the registered folders it overlaps, from the database: what adding it does.

    422 when the path is refused, with the reason as its code."""
    canonical = validate_root(body.root_path, request.app.state.data_root)
    outer, held = _overlaps(conn, canonical)
    inside = None if outer is None else _overlapping(conn, outer)
    holds = [_overlapping(conn, r) for r in held]
    listed = _listed(conn, canonical)
    if not root_readable(canonical):
        return ProbeOut(
            root_path=canonical,
            inside=inside,
            holds=holds,
            listed=listed,
            reachable=False,
            fits_count=None,
            complete=None,
            moved_from=None,
            moved_check=MoveCheck.PLACE_UNREACHABLE,
        )
    deadline = time.monotonic() + PROBE_SECONDS
    seen = walk_dir(canonical, deadline=deadline)
    moved_from, check = _moved_here(conn, canonical, seen.found, deadline)
    return ProbeOut(
        root_path=canonical,
        inside=inside,
        holds=holds,
        listed=listed,
        reachable=True,
        fits_count=len(seen.found) + len(seen.online_only),
        complete=not (seen.unvisited or seen.unreachable),
        moved_from=moved_from,
        moved_check=check,
    )


def _listed(conn: sqlite3.Connection, root: str) -> bool:
    """Whether `root` is an active folder already. A file there: no."""
    try:
        return roots.listed(conn, root)
    except NotADirectoryError:
        return False


def _overlaps(conn: sqlite3.Connection, root: str) -> tuple[roots.Root | None, list[roots.Root]]:
    """Active roots `root` sits inside, and those it holds. A file there: none."""
    try:
        return roots.holder(conn, root), roots.held(conn, root)
    except NotADirectoryError:
        return None, []


def _overlapping(conn: sqlite3.Connection, root: roots.Root) -> Overlapping:
    """A registered folder that overlaps the new path: its id, root path and frame count."""
    return Overlapping(id=root.id, root_path=root.path, frames=folder_move.frames(conn, root.id))


def _moved_here(
    conn: sqlite3.Connection, root: str, found: list[str], deadline: float
) -> tuple[MovedFrom | None, MoveCheck]:
    """Only a folder that is gone (retired, or not answering) can have moved: one still reachable
    holding the same files is a copy."""
    rows = conn.execute(
        "SELECT id, path AS root_path, retired_at FROM pipeline_roots ORDER BY id"
    ).fetchall()
    if any(r["root_path"] == root for r in rows):
        return None, MoveCheck.NONE  # already registered: adding it says so
    reach = _reachable([r["root_path"] for r in rows if r["retired_at"] is None], deadline)
    for row in rows:
        # A silent folder with these files may be the original, this its copy: no proposal.
        if row["retired_at"] is None and reach[row["root_path"]] is None:
            same = recognise.same_files(conn, row["id"], root, found, deadline)
            if same is None or same:
                return None, MoveCheck.OUT_OF_TIME
    for row in rows:
        if row["retired_at"] is None and reach[row["root_path"]] is not False:
            continue
        if time.monotonic() >= deadline:
            return None, MoveCheck.OUT_OF_TIME
        same = recognise.same_files(conn, row["id"], root, found, deadline)
        if same is None:
            return None, MoveCheck.OUT_OF_TIME
        if same:
            return MovedFrom(id=row["id"], root_path=row["root_path"]), MoveCheck.FOUND
    return None, MoveCheck.NONE


@router.get("/folders/browse", response_model=BrowseOut)
def browse(request: Request, path: str | None = None) -> BrowseOut:
    """The subfolders to choose from inside the data root: on a NAS in Docker the user does not
    know which path the folder has inside the container, and picks it instead of typing it.
    Without a root (the desktop) nothing is listed: 409 `no_data_root`. No pages: these are the
    subfolders of a single folder, not the archive.

    409 `root_unreachable` with the `path` when it cannot be listed; 422 when the path is refused,
    with the reason as its code."""
    root = request.app.state.data_root
    if root is None:
        raise HTTPException(status_code=409, detail={"code": "no_data_root"})
    where = validate_root(path or root, root)
    try:
        names = subfolders(where)
    except OSError as err:
        raise HTTPException(
            status_code=409, detail={"code": "root_unreachable", "path": where}
        ) from err
    return BrowseOut(
        path=where,
        parent=None if same_folder(os.path.realpath(where), root) else os.path.dirname(where),
        folders=[FolderEntry(name=n, path=os.path.join(where, n)) for n in names],
    )


@router.get("/folders", response_model=FolderList)
def list_folders(
    limit: int = Query(100, ge=1, le=1000),  # [T]
    offset: int = Query(0, ge=0),
    conn: sqlite3.Connection = Depends(get_db),
) -> FolderList:
    """The active folders (the retired ones do not appear). All are asked at once whether they
    answer, under one deadline of `PROBE_SECONDS`: one that has not answered by then is
    `reachable: false`, so a dead network share cannot hold the list."""
    total = conn.execute("SELECT COUNT(*) FROM pipeline_roots WHERE retired_at IS NULL").fetchone()[
        0
    ]
    rows = conn.execute(
        _SELECT + " WHERE f.retired_at IS NULL ORDER BY f.id LIMIT ? OFFSET ?", (limit, offset)
    ).fetchall()
    reach = _reachable([r["root_path"] for r in rows])
    items = [FolderOut(**dict(r), reachable=reach[r["root_path"]] is True) for r in rows]
    return FolderList(items=items, total=total, limit=limit, offset=offset)


# [C RFC 9110 15.3.2: 201 Created]
@router.post("/folders", response_model=FolderOut, status_code=201)
def create_folder(
    body: FolderCreate, request: Request, conn: sqlite3.Connection = Depends(get_db)
) -> FolderOut:
    """Registers a folder; registering a retired one again reactivates it. One holding registered
    folders replaces them only when `replaces` names exactly those: their frames, files and
    answers pass to it (`folder_move.absorb`), so a scan reads only the files outside them.

    409 `folder_exists` with its `folder_id` if it is already active; 409 `folder_inside` with the
    `folder_id` and `root_path` of the active folder holding it; 409 `folder_contains` with the
    `folders` it holds (`id`, `root_path`, `frames`) while `replaces` is not that list; 422 when
    the path is refused, with the reason as its code."""
    canonical = validate_root(body.root_path, request.app.state.data_root)
    _refuse_overlap(conn, canonical, body.replaces)
    now = now_iso()
    before = {r[0] for r in conn.execute("SELECT id FROM pipeline_roots")}
    with transaction(conn):
        folder_id = _register(conn, canonical, now, body.name)
        # same folder written another way, retired too: that row
        existing = conn.execute(
            "SELECT retired_at FROM pipeline_roots WHERE id = ?", (folder_id,)
        ).fetchone()
        if folder_id in before and existing["retired_at"] is None:
            raise HTTPException(
                status_code=409, detail={"code": "folder_exists", "folder_id": folder_id}
            )
        if folder_id in before:
            roots.absorb(conn, folder_id, now)
        folder_move.absorb(conn)
    if folder_id in before:
        _move(conn, request.app.state, folder_id, None)
    row = conn.execute(_SELECT + " WHERE f.id = ?", (folder_id,)).fetchone()
    return _out(row, reactivated=folder_id in before)


def _register(conn: sqlite3.Connection, root: str, now: str, name: str | None) -> int:
    """Overlap seen only on disk (link, share and letter): refused as the one written is."""
    try:
        return roots.register(conn, root, now, name)
    except NotADirectoryError as err:
        raise HTTPException(status_code=422, detail={"code": "path_invalid", "path": root}) from err
    except roots.RootOverlapError as err:
        other = roots.Root(err.other_id, err.other)
        raise (_inside(other) if err.inside else _contains(conn, [other])) from err


def _refuse_overlap(conn: sqlite3.Connection, root: str, replaces: list[int]) -> None:
    """Inside an active folder: refused. Around some: asked, until the answer names them all."""
    outer, held = _overlaps(conn, root)
    if outer is not None:
        raise _inside(outer)
    if held and sorted(replaces) != [r.id for r in held]:
        raise _contains(conn, held)


def _inside(outer: roots.Root) -> HTTPException:
    """The 409 `folder_inside` refusal: the path lies inside an already registered folder."""
    detail = {"code": "folder_inside", "folder_id": outer.id, "root_path": outer.path}
    return HTTPException(status_code=409, detail=detail)


def _contains(conn: sqlite3.Connection, held: list[roots.Root]) -> HTTPException:
    """The 409 `folder_contains` refusal, listing the registered folders the path would hold."""
    folders = [_overlapping(conn, r).model_dump() for r in held]
    return HTTPException(status_code=409, detail={"code": "folder_contains", "folders": folders})


def _same_folder_at(
    conn: sqlite3.Connection, folder_id: int, root_path: str, request: Request
) -> tuple[sqlite3.Row, str]:
    """The folder's row and the canonical `root_path`, if its files are there; else the refusal."""
    row = conn.execute(
        "SELECT id, path, retired_at FROM pipeline_roots WHERE id = ?", (folder_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail={"code": "folder_not_found"})
    canonical = validate_root(root_path, request.app.state.data_root)
    existing = conn.execute("SELECT id FROM pipeline_roots WHERE path = ?", (canonical,)).fetchone()
    if existing is not None:
        raise HTTPException(
            status_code=409, detail={"code": "folder_exists", "folder_id": existing["id"]}
        )
    if not root_readable(canonical):
        raise HTTPException(status_code=409, detail={"code": "root_unreachable", "path": canonical})
    found = walk_dir(canonical, deadline=time.monotonic() + PROBE_SECONDS).found
    if not recognise.same_files(conn, folder_id, canonical, found):
        raise HTTPException(status_code=409, detail={"code": "not_the_same_folder"})
    return row, canonical


@router.post("/folders/{folder_id}/move/check", response_model=MoveChecked)
def check_move(
    folder_id: int, body: FolderMove, request: Request, conn: sqlite3.Connection = Depends(get_db)
) -> MoveChecked:
    """Would `move` take this place? Same answer and refusals as `move`, nothing written: the
    settings' Verifica, before Usa questo percorso."""
    _, canonical = _same_folder_at(conn, folder_id, body.root_path, request)
    return MoveChecked(root_path=canonical)


@router.post("/folders/{folder_id}/move", response_model=FolderOut)
def move_folder(
    folder_id: int, body: FolderMove, request: Request, conn: sqlite3.Connection = Depends(get_db)
) -> FolderOut:
    """The folder's files are now at `root_path`: same folder, so frames, scans and the answers
    on its folders follow it. Only to a place with the same files
    (`pipeline/recognise.same_files`); a retired folder comes back (`reactivated`).

    404 `folder_not_found`; 409 `folder_exists` with its `folder_id` if the path is registered,
    active or retired; 409 `root_unreachable` with the `path`; 409 `not_the_same_folder`; 422 when
    the path is refused, with the reason as its code."""
    row, canonical = _same_folder_at(conn, folder_id, body.root_path, request)
    with transaction(conn):  # root first: answer triggers match its new key
        try:
            roots.move(conn, folder_id, canonical)
        except roots.RootTakenError as err:  # same folder through a link: that row
            raise HTTPException(
                status_code=409, detail={"code": "folder_exists", "folder_id": err.other_id}
            ) from err
        folder_move.follow_answers(conn, folder_id, row["path"])
    retired = row["retired_at"] is not None
    if retired:
        _move(conn, request.app.state, folder_id, None)
    return _out(
        conn.execute(_SELECT + " WHERE f.id = ?", (folder_id,)).fetchone(), reactivated=retired
    )


@router.delete("/folders/{folder_id}", response_model=RetireOut)
def retire_folder(
    folder_id: int, request: Request, conn: sqlite3.Connection = Depends(get_db)
) -> RetireOut:
    """Retires: the app stops looking there. The frames stay. Idempotent.

    404 `folder_not_found` if it is unknown."""
    row = conn.execute(
        "SELECT id, retired_at FROM pipeline_roots WHERE id = ?", (folder_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail={"code": "folder_not_found"})
    kept = conn.execute(
        "SELECT COUNT(DISTINCT rel_path) FROM pipeline_files"
        " WHERE root_id = ? AND frame_id IN (SELECT id FROM frames)",
        (folder_id,),
    ).fetchone()[0]
    if row["retired_at"] is not None:
        return RetireOut(folder_id=folder_id, retired=False, kept_frames=kept)
    _move(conn, request.app.state, folder_id, now_iso())
    return RetireOut(folder_id=folder_id, retired=True, kept_frames=kept)


def _move(conn: sqlite3.Connection, state: State, folder_id: int, retired_at: str | None) -> None:
    """Waiting marks are rewritten in the retirement's transaction: one written with stale marks
    cannot be repaired by repeating it, which returns early as already retired."""
    # Not refused while the worker runs: re-adding goes through Add, used while scanning, and
    # removing must always work; `identify` and `group` recheck every frame before working it.
    with transaction(conn):
        roots.retire(conn, folder_id, retired_at)
        detached = typeless_answer.detach_waiting(conn)
    # even with nothing detached: a restored folder can make the waiting frames ready again
    if detached or count_pending(conn, StageName.IDENTIFY):
        work.after(state, [StageName.IDENTIFY])
