"""The answers' backup (ADR 0017): the file is rewritten after every write of the user's, and a
database with no answer is offered the one it finds beside it."""

import os
import re
import sqlite3
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Body, Depends, HTTPException, Request
from fastapi.responses import Response

from ..clock import relative_day
from ..db import config
from ..db.connect import connect
from ..db.transaction import transaction
from ..site_of import home_timezone
from ..spine import backup, previews
from . import tonight_sky
from .camera_bias import declare_restored
from .deps import get_db
from .models_site import BackupCounts, BackupStatus
from .paths import validate_root
from .scan import sky_follows
from .settings import forecast_follows, moon_rule_follows

router = APIRouter(prefix="/api/v1", tags=["settings"])

# What the user says, not what the app does on its own: scans, the pipeline, the weather
# refresh and the probe are left out. A rule, not a list of routes, as `access._is_open`.
_USER_WRITES = re.compile(
    r"^/api/v1/(review/apply|gear/.+|settings|settings/wizard-done|settings/nina/cameras"
    r"|settings/nina/computers(/\d+(/key)?)?|notifications/devices(/\d+)?"
    r"|settings/phones/\d+|phones/pair"
    r"|weather/meteoblue-key"
    r"|services/sky-key"
    r"|research/campaigns-key|research/register/objects/\d+/words"
    r"|research/report/(template|issue)"
    r"|sites(/\d+(/default|/sky/use|/sky/dismiss|/horizon(/points|/point|/margin)?|/mpc-code)?)?|folders|folders/\d+(/move)?|projects(/\d+|/offers/(finished|later))?|solar-projects(/\d+)?"
    r"|backup/(restore|import)|archive/preview"
    r"|selection/frames/\d+/choice|selection/group/(draft|apply|rules))$"
)


def is_user_write(method: str, path: str) -> bool:
    """Whether a request writes one of the user's answers, so the backup file must follow."""
    return method != "GET" and _USER_WRITES.match(path) is not None


def rewrite(db_path: str) -> None:
    """Its own connection: the request's is closed by the time the answer is out."""
    conn = connect(db_path)
    try:
        backup.write_quietly(conn, db_path)
    finally:
        conn.close()


def _status(request: Request) -> BackupStatus:
    """The answers' file state: offer, last counts, readability, path, size and written day."""
    path = backup.path_for(request.app.state.db_path)
    try:
        data = backup.read(path)
        unreadable = False
    except backup.BackupError:
        data, unreadable = None, True
    offered = request.app.state.backup_offer and data is not None
    last = BackupCounts(**backup.summary(data)) if data else None
    return BackupStatus(
        offer="found" if offered else "none",
        last=last,
        unreadable=unreadable,
        path=str(path),
        size_bytes=path.stat().st_size if data else None,
        written_day=relative_day(last.written_at, _home_zone(request)) if last else None,
    )


def _home_zone(request: Request) -> str | None:
    """Time zone of the home site, on a connection of its own; None without a home site."""
    conn = connect(request.app.state.db_path)
    try:
        return home_timezone(conn)
    finally:
        conn.close()


@router.get("/backup", response_model=BackupStatus)
def backup_status(request: Request) -> BackupStatus:
    """The answers' file next to the database: when it was last written and what it carries.

    `offer` is `found` when the database holds no answer (new, or recreated) and the file is
    there: the page asks whether to put the answers back. It stays
    `found` until `POST /backup/restore` or `POST /backup/decline`."""
    return _status(request)


def _moon_follows(conn: sqlite3.Connection, data: dict[str, Any]) -> None:
    """A Moon rule or a planner altitude from the file judges at once, as from the settings page."""
    keys = data.get("config", {}).keys()
    if config.MOON_KEYS & keys:
        with transaction(conn):
            moon_rule_follows(conn)
    elif config.VIEW_KEYS & keys:
        with transaction(conn):
            forecast_follows(conn)


@router.post("/backup/restore", response_model=BackupStatus)
def restore_backup(request: Request, conn: sqlite3.Connection = Depends(get_db)) -> BackupStatus:
    """Puts back the answers of the file beside the database: settings, sites, folders, the
    pieces and filters written by hand, the names learnt and every answer of Da confermare.
    Nothing derived is in the file: the next scan rebuilds frames, rigs and nights.

    409 `no_backup_offered` unless the database held no answer at start and the file is there."""
    if _status(request).offer != "found":
        raise HTTPException(status_code=409, detail={"code": "no_backup_offered"})
    data = backup.read(backup.path_for(request.app.state.db_path))
    assert data is not None  # the status just said found
    backup.restore(conn, data, db_path=request.app.state.db_path)
    declare_restored(conn, data)
    _moon_follows(conn, data)
    tonight_sky.follows(conn)
    sky_follows(request)
    request.app.state.backup_offer = False
    return _status(request)


@router.post("/backup/decline", response_model=BackupStatus)
def decline_backup(request: Request) -> BackupStatus:
    """Starts from scratch: the offer is not made again while the app runs, and the first answer
    rewrites the file, after which a database with answers is never offered one."""
    request.app.state.backup_offer = False
    return _status(request)


@router.get("/backup/export")
def export_backup(request: Request, conn: sqlite3.Connection = Depends(get_db)) -> Response:
    """The answers as a file to take to another computer, **without the service keys**: whoever
    has the file does not get them; nor the solver path, wrong on another computer. The
    productions' previews travel inside it, the photos too (ADR 0017). Import it there
    with `POST /backup/import`."""
    photos = previews.folder_of(request.app.state.db_path)
    body = backup.json_text(backup.collect(conn, this_machine=False, photos=photos))
    return Response(
        content=body,
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="{backup.FILE_NAME}"'},
    )


@router.post("/backup/import", response_model=BackupStatus)
def import_backup(
    request: Request,
    content: dict[str, Any] = Body(...),
    conn: sqlite3.Connection = Depends(get_db),
) -> BackupStatus:
    """Puts back the answers of a file exported elsewhere, sent as its JSON content: adds and
    updates, deletes nothing, so it is safe on a database already in use.

    422 `not_a_backup` when the content is not an answers' file of this version; 422 with the
    reason as its code, as when adding it, for a folder that is on this machine and is refused."""
    try:
        data = backup.checked(content)
    except backup.BackupError as e:
        raise HTTPException(status_code=422, detail={"code": "not_a_backup"}) from e
    try:
        data = {**data, "folders": _folders_here(data, request.app.state.data_root)}
        backup.restore(conn, data, this_machine=False, db_path=request.app.state.db_path)
        declare_restored(conn, data)
        _moon_follows(conn, data)
    except (KeyError, TypeError, ValueError, sqlite3.Error) as e:
        raise HTTPException(status_code=422, detail={"code": "not_a_backup"}) from e
    tonight_sky.follows(conn)
    sky_follows(request)
    request.app.state.backup_offer = False
    return _status(request)


def _folders_here(data: dict[str, Any], data_root: str | None) -> list[dict[str, Any]]:
    """Each path as adding it would store it. One refused but not here comes back anyway: a path
    of the other machine, kept for the move (ADR 0017)."""
    folders = []
    for folder in data.get("folders", []):
        try:
            root = validate_root(folder["root_path"], data_root)
        except HTTPException:
            if os.path.exists(folder["root_path"]):
                raise
            root = folder["root_path"]
        folders.append({**folder, "root_path": root})
    return folders


def offered_on_start(db_path: str | Path) -> bool:
    """Offered while the database holds no answer: new, or recreated by `tools/reset_db.py`
    before the app started. On one with answers the file is its own."""
    if not backup.path_for(db_path).exists():
        return False
    conn = connect(db_path)
    try:
        return not backup.has_answers(backup.collect(conn, this_machine=True))
    finally:
        conn.close()
