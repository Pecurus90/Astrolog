"""Impostazioni › Scansioni (tavola v82, `SezioneServizi`): una scansione e' un gesto, con le sue
cartelle, cosa e' entrato, cosa e' rimasto fuori e perche'. Le ricevute si scrivono a mano: la
regola e' sul raggruppamento, non sulla lettura dei file."""

import json
from types import SimpleNamespace

from astrolog.api import scan_history as route
from astrolog.clock import now_iso
from astrolog.db.connect import connect
from astrolog.pipeline import scan_history
from astrolog.pipeline.board import StageRecord
from astrolog.pipeline.board import State as WorkerState
from astrolog.spine.stages import StageName
from conftest import add_folder

T0 = "2026-11-15T21:05:00+00:00"


def _folder(conn, path):
    return add_folder(conn, path)


def _run(conn, folder_id, *, gesture=None, ended=True, status="ok", reason=None, **counts):
    """Una ricevuta letta (`reachable` 1) del gesto `gesture`; None: la prima del suo gesto."""
    errors_detail = counts.pop("errors_detail", None)
    if gesture is None:  # the row's own id: status needs a gesture already at the insert
        gesture = conn.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM pipeline_scans").fetchone()[0]
    left_out = {
        "unreachable": counts.pop("unreadable_dirs", []),
        "hidden": counts.pop("hidden_dirs", []),
    }
    cols = {
        "root_id": folder_id,
        "gesture": gesture,
        "scanned_at": T0,
        "reachable": 1,
        "volume_changed": 0,
        "new": 0,
        "changed": 0,
        "reread": 0,
        "unchanged": counts.pop("unchanged", 0),
        "gone": 0,
        "skipped": "{}",
        "unknown_keys": "{}",
        "unknown_more": 0,
        "left_out": json.dumps(left_out),
        "left_out_more": "{}",
        "not_fits": "{}",
        "finished": 1,
        "ended_at": "2026-11-15T21:08:40+00:00" if ended else None,
        "status": status if ended else None,
        "reason": reason,
        "skipped_by_reason": json.dumps(counts.pop("skipped_by_reason", {})),
        "errors_detail": None if errors_detail is None else json.dumps(errors_detail),
        **counts,
    }
    names = ", ".join(cols)
    marks = ", ".join("?" for _ in cols)
    cur = conn.execute(
        f"INSERT INTO pipeline_scans({names}) VALUES({marks})",
        tuple(cols.values()),
    )
    conn.commit()
    return cur.lastrowid


def _scans(client):
    r = client.get("/api/v1/scans")
    assert r.status_code == 200, r.text
    return r.json()


def test_scansiona_on_two_folders_is_one_scan(client_vuoto, db_path):
    """Il gesto e' uno: le due cartelle in una carta, i conti sommati."""
    conn = connect(db_path)
    a, b = _folder(conn, "D:/Astro/2026"), _folder(conn, "E:/Sole")
    first = _run(conn, a, born=120, unchanged=3, duplicates=2)
    _run(conn, b, gesture=first, born=66, duplicates=2, skipped_by_reason={"calibration": 4})
    conn.close()
    body = _scans(client_vuoto)
    assert body["total"] == 1
    scan = body["items"][0]
    assert scan["id"] == first and scan["folders"] == ["D:/Astro/2026", "E:/Sole"]
    assert scan["outcome"] == "completed" and scan["new"] == 186
    assert scan["duration_s"] == 220
    assert scan["left_out"] == [
        {"reason": "unchanged", "count": 3},
        {"reason": "duplicates", "count": 4},
        {"reason": "calibration", "count": 4},
    ]


def test_the_card_says_the_files_no_longer_there_moves_aside(client_vuoto, db_path):
    conn = connect(db_path)
    a = _folder(conn, "D:/Astro")
    scan = _run(conn, a, gone=3)
    conn.execute("INSERT INTO pipeline_moves VALUES (?, 'a.fits', 'b/a.fits')", (scan,))
    conn.commit()
    assert _scans(client_vuoto)["items"][0]["gone"] == 2
    state = SimpleNamespace(board=Tabellone(WorkerState.IDLE))
    gesture = scan_history.one(conn, scan, None)
    conn.close()
    assert gesture is not None
    card = route._out(state, gesture, None, newest=True)
    assert (card.gone, card.can_retry) == (2, False)  # completed: nothing to try again


def test_the_newest_scan_comes_first(client_vuoto, db_path):
    conn = connect(db_path)
    a = _folder(conn, "D:/Astro")
    old = _run(conn, a)
    new = _run(conn, a)
    conn.close()
    assert [s["id"] for s in _scans(client_vuoto)["items"]] == [new, old]


def test_a_stop_is_said_and_a_fault_is_worse(client_vuoto, db_path):
    """Interrotta a mano su una cartella, bloccata sull'altra: la carta dice bloccata, col perche'
    e la cartella; Riprova solo sulla piu' recente."""
    conn = connect(db_path)
    a, b = _folder(conn, "D:/Astro"), _folder(conn, "E:/Esterno")
    stopped = _run(conn, a, status="stopped", reason="stop_requested")
    first = _run(conn, a, status="stopped", reason="stop_requested")
    _run(conn, b, gesture=first, status="aborted", reason="root_unreachable")
    conn.close()
    newest, older = _scans(client_vuoto)["items"]
    assert newest["outcome"] == "blocked" and newest["reason"] == "root_unreachable"
    assert newest["reason_folder"] == "E:/Esterno" and newest["can_retry"] is True
    assert older["id"] == stopped and older["outcome"] == "stopped" and older["reason"] is None
    assert older["can_retry"] is False


def test_a_receipt_left_open_without_the_worker_is_blocked(client_vuoto, db_path):
    """Un processo morto lascia la ricevuta aperta: non e' «in corso» per sempre."""
    conn = connect(db_path)
    _run(conn, _folder(conn, "D:/Astro"), ended=False)
    conn.close()
    scan = _scans(client_vuoto)["items"][0]
    assert (scan["outcome"], scan["reason"], scan["duration_s"]) == ("blocked", "left_open", None)


def test_unread_files_the_first_five_then_all(client_vuoto, db_path):
    conn = connect(db_path)
    detail = [{"file": f"M31/L_{i:04}.fits", "reason": "header_unreadable"} for i in range(7)]
    sid = _run(conn, _folder(conn, "D:/Astro"), errors=7, errors_detail=detail,
               unreadable_dirs=["D:/Astro/privata"])  # fmt: skip
    conn.close()
    scan = _scans(client_vuoto)["items"][0]
    assert scan["unread"] == 7 and scan["unread_kept"] is True
    assert scan["unread_files"] == detail[:5]
    assert scan["dirs_left_out"] == [{"path": "D:/Astro/privata", "why": "unreadable"}]
    tutti = client_vuoto.get(f"/api/v1/scans/{sid}/unread").json()
    assert (tutti["total"], tutti["items"]) == (7, detail)


def test_an_unread_list_no_longer_kept_says_so(client_vuoto, db_path):
    conn = connect(db_path)
    sid = _run(conn, _folder(conn, "D:/Astro"), errors=3)  # list dropped by a newer scan
    conn.close()
    scan = _scans(client_vuoto)["items"][0]
    assert scan["unread"] == 3 and scan["unread_kept"] is False and scan["unread_files"] == []
    r = client_vuoto.get(f"/api/v1/scans/{sid}/unread")
    assert r.status_code == 410 and r.json()["detail"]["code"] == "errors_not_kept"
    r = client_vuoto.get("/api/v1/scans/9999/unread")
    assert r.status_code == 404 and r.json()["detail"]["code"] == "scan_not_found"


class Tabellone:
    """Il tabellone del lavoro: in corso o fermo, col record della scansione che dice."""

    def __init__(self, stato, record=None) -> None:
        self.stato, self.record = stato, record

    def snapshot(self):
        return SimpleNamespace(state=self.stato)

    def stage_record(self, name):
        return self.record if name == StageName.SCAN else None


def _casa(conn) -> None:
    conn.execute(
        "INSERT INTO sites (name, latitude, longitude, timezone, is_default, created_at)"
        " VALUES ('Casa', 45.0, 9.0, 'Europe/Rome', 1, ?)",
        (T0,),
    )
    conn.commit()


def test_the_scan_still_read_says_how_far_it_is(client_vuoto, db_path):
    """Il gesto che il lavoro sta leggendo e' in corso, col punto a cui e' e il giorno di casa;
    quello piu' vecchio no. Fermo il lavoro, la ricevuta aperta e' bloccata."""
    conn = connect(db_path)
    _casa(conn)
    a = _folder(conn, "D:/Astro")
    vecchio = _run(conn, a)
    corsa = _run(conn, a, ended=False, scanned_at=now_iso())
    conn.close()
    stato = client_vuoto.app.state  # pyright: ignore[reportAttributeAccessIssue]
    vero = (stato.board, stato.gesture)  # lo chiude l'app, alla fine
    stato.gesture = corsa
    record = StageRecord(StageName.SCAN, current=3, total=4)
    try:
        stato.board = Tabellone(WorkerState.RUNNING, record)
        nuova, prima = _scans(client_vuoto)["items"]
        assert (nuova["id"], nuova["outcome"], nuova["started_day"]) == (corsa, "running", "today")
        assert nuova["progress"] == {"read": 3, "total": 4, "pct": 75}
        assert nuova["can_retry"] is False  # in corso, non si riprova
        assert (prima["id"], prima["progress"]) == (vecchio, None)
        for senza in (StageRecord(StageName.SCAN, total=3), StageRecord(StageName.SCAN, current=0)):
            stato.board = Tabellone(WorkerState.RUNNING, senza)
            assert _scans(client_vuoto)["items"][0]["progress"] is None
        stato.board = Tabellone(WorkerState.IDLE, record)
        nuova = _scans(client_vuoto)["items"][0]
        assert (nuova["outcome"], nuova["progress"]) == ("blocked", None)
    finally:
        stato.board, stato.gesture = vero


def test_no_scan_yet(client_vuoto):
    assert _scans(client_vuoto) == {"items": [], "total": 0, "limit": 20, "offset": 0}
