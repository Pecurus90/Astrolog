"""Una cartella spostata resta la stessa: stesso id, percorso nuovo, e le risposte "che file sono"
la seguono. Si sposta solo verso un posto che ha gli stessi file, e l'app lo riconosce da sola
quando si guarda dentro il posto nuovo."""

import os
import shutil
import sqlite3
import threading
import time
from types import SimpleNamespace

from fastapi.testclient import TestClient

from astrolog.api import folders
from astrolog.api.app import create_app
from astrolog.db.connect import connect
from astrolog.pipeline import recognise
from astrolog.pipeline import walk as pipeline_walk
from astrolog.pipeline.walk import walk_dir
from astrolog.spine import typeless, typeless_folders
from astrolog.spine.declarations import TypeAnswer
from conftest import (
    add_folder,
    insert_frame,
    move_folder,
    put_file,
    sky_tried,
    write_fits,
    write_light,
)


def _frame(conn: sqlite3.Connection, folder_id: int, rel_path: str) -> int:
    """Un frame senza tipo che il cielo non sa dire, con la sua posizione: senza FITS."""
    frame_id = insert_frame(conn, f"{folder_id}:{rel_path}", image_type="unknown")
    put_file(conn, frame_id, folder_id, rel_path)
    sky_tried(conn, frame_id)
    return frame_id


def _still(conn):
    frames = [tuple(r) for r in conn.execute("SELECT * FROM frames ORDER BY id")]
    places = [tuple(r) for r in conn.execute("SELECT * FROM pipeline_files ORDER BY id")]
    return frames, places


def test_a_moved_folder_takes_its_answer_and_its_frames_stay(conn):
    """La cartella risposta "calibrazione" su D:/Astro/dark, spostata a E:/Astro: la risposta vale
    per E:/Astro/dark, la pagina la elenca li', e i frame non si muovono."""
    folder_id = add_folder(conn, "D:/Astro")
    _frame(conn, folder_id, "dark/a.fits")
    typeless.declare(conn, "D:/Astro/dark", TypeAnswer.CALIBRATION)
    typeless_folders.write(conn)
    frames, _ = _still(conn)

    move_folder(conn, folder_id, "E:/Astro")

    root = conn.execute("SELECT path FROM pipeline_roots WHERE id = ?", (folder_id,)).fetchone()
    assert root[0] == "E:/Astro"
    assert typeless.answer(conn, "E:/Astro/dark") == TypeAnswer.CALIBRATION
    assert typeless.answer(conn, "D:/Astro/dark") is None
    assert [r["key"] for r in typeless.by_folder(conn)] == ["E:/Astro/dark"]
    assert _still(conn)[0] == frames


def test_the_root_and_every_subfolder_move_and_a_neighbour_does_not(conn):
    """La radice, una sottocartella e una sotto-sottocartella passano al prefisso nuovo, nella forma
    delle chiavi (barre in avanti, niente barra in coda); D:/Astro2 non e' dentro D:/Astro."""
    folder_id = add_folder(conn, "D:\\Astro\\")
    add_folder(conn, "D:/Astro2")
    for key in ("D:/Astro", "D:/Astro/dark", "D:/Astro/a/b", "D:/Astro2/dark"):
        typeless.declare(conn, key, TypeAnswer.LIGHT)

    move_folder(conn, folder_id, "\\\\NAS\\Foto\\")

    keys = sorted(r[0] for r in conn.execute("SELECT entity_key FROM declarations"))
    assert keys == ["//NAS/Foto", "//NAS/Foto/a/b", "//NAS/Foto/dark", "D:/Astro2/dark"]


def test_a_folder_registered_inside_the_moved_one_keeps_its_answers(conn):
    """D:/Astro/sub e' una cartella registrata a parte: spostando D:/Astro, le risposte di
    sub restano sue, perche' lei non si e' mossa."""
    folder_id = add_folder(conn, "D:/Astro")
    add_folder(conn, "D:/Astro/sub")
    for key in ("D:/Astro/x", "D:/Astro/sub/dark"):
        typeless.declare(conn, key, TypeAnswer.LIGHT)

    move_folder(conn, folder_id, "//NAS/Foto")

    keys = sorted(r[0] for r in conn.execute("SELECT entity_key FROM declarations"))
    assert keys == ["//NAS/Foto/x", "D:/Astro/sub/dark"]


def test_a_retired_folder_inside_the_moved_one_holds_back_nothing(conn):
    """Ritirata, la cartella dentro non possiede piu' niente: le risposte seguono la madre."""
    folder_id = add_folder(conn, "D:/Astro")
    sub = add_folder(conn, "D:/Astro/sub")
    conn.execute("UPDATE pipeline_roots SET retired_at = 'ora' WHERE id = ?", (sub,))
    typeless.declare(conn, "D:/Astro/sub/dark", TypeAnswer.CALIBRATION)

    move_folder(conn, folder_id, "//NAS/Foto")

    keys = [r[0] for r in conn.execute("SELECT entity_key FROM declarations")]
    assert keys == ["//NAS/Foto/sub/dark"]


def _client_folder(client, root):
    r = client.post("/api/v1/folders", json={"root_path": str(root)})
    assert r.status_code == 201, r.text
    return r.json()


def _scanned(client, folder_id):
    assert client.post(f"/api/v1/folders/{folder_id}/scan").status_code == 202
    client.app.state.board.join(10.0)


def _archive(root):
    """Un dark che la scansione salta, primo in ordine di percorso: il campione non lo conta."""
    write_fits(root / "0calib" / "d.fits", {"IMAGETYP": "Dark Frame"})
    write_light(root / "a.fits")
    write_light(root / "dark" / "b.fits", obj="M 2")
    write_light(root / "notte" / "M51" / "c.fits", obj="M 51")


def _count(db_path, sql):
    c = connect(db_path)
    try:
        return c.execute(sql).fetchone()[0]
    finally:
        c.close()


def test_moving_to_the_same_files_keeps_everything_and_a_scan_adds_nothing(
    client_vuoto, tmp_path, db_path
):
    old, new = tmp_path / "D" / "Astro", tmp_path / "E" / "Astro"
    _archive(old)
    f = _client_folder(client_vuoto, old)
    _scanned(client_vuoto, f["id"])
    c = connect(db_path)
    typeless.declare(c, f["root_path"].replace("\\", "/") + "/dark", TypeAnswer.CALIBRATION)
    c.close()
    frames = _count(db_path, "SELECT COUNT(*) FROM frames")
    shutil.copytree(old, new)
    shutil.rmtree(old)

    r = client_vuoto.post(f"/api/v1/folders/{f['id']}/move", json={"root_path": str(new)})

    assert r.status_code == 200, r.text
    assert (r.json()["id"], r.json()["root_path"]) == (f["id"], os.path.realpath(new))
    c = connect(db_path)
    new_key = os.path.realpath(new).replace("\\", "/")
    assert typeless.answer(c, new_key + "/dark") == TypeAnswer.CALIBRATION
    c.close()
    _scanned(client_vuoto, f["id"])
    assert _count(db_path, "SELECT COUNT(*) FROM frames") == frames
    di_frame = "FROM pipeline_files WHERE frame_id IN (SELECT id FROM frames)"
    assert _count(db_path, f"SELECT COUNT(DISTINCT rel_path) {di_frame}") == frames
    assert _count(db_path, f"SELECT COUNT(*) {di_frame} AND state <> 'present'") == 0


def test_checking_a_move_says_same_files_and_writes_nothing(client_vuoto, tmp_path, db_path):
    """Verifica di Sposta (tavola Impostazioni v82): stessi file, ma il percorso cambia solo con
    Usa questo percorso. Un posto con altri file ha lo stesso rifiuto dello spostamento."""
    old, new, other = tmp_path / "D", tmp_path / "E", tmp_path / "vuota"
    _archive(old)
    other.mkdir()
    f = _client_folder(client_vuoto, old)
    _scanned(client_vuoto, f["id"])
    shutil.copytree(old, new)

    r = client_vuoto.post(f"/api/v1/folders/{f['id']}/move/check", json={"root_path": str(new)})

    assert r.status_code == 200, r.text
    assert r.json() == {"root_path": os.path.realpath(new)}
    assert _count(db_path, "SELECT path FROM pipeline_roots") == f["root_path"]
    r = client_vuoto.post(f"/api/v1/folders/{f['id']}/move/check", json={"root_path": str(other)})
    assert (r.status_code, r.json()["detail"]["code"]) == (409, "not_the_same_folder")
    r = client_vuoto.post("/api/v1/folders/99999/move/check", json={"root_path": str(new)})
    assert r.status_code == 404


def test_one_file_in_common_is_not_a_move(client_vuoto, tmp_path):
    """Una cartella di cinque file e un posto che ne ha uno solo di quelli: non e' lei spostata,
    e' un file copiato altrove. Il campione chiede tutti i file che puo' chiedere."""
    old, other = tmp_path / "F", tmp_path / "G"
    for i in range(5):
        write_light(old / f"a{i}.fits", obj=f"M {i + 1}")
    f = _client_folder(client_vuoto, old)
    _scanned(client_vuoto, f["id"])
    other.mkdir()
    shutil.copy2(old / "a0.fits", other / "a0.fits")
    r = client_vuoto.post(f"/api/v1/folders/{f['id']}/move", json={"root_path": str(other)})
    assert r.status_code == 409, r.text
    assert r.json()["detail"]["code"] == "not_the_same_folder"


def test_a_folder_of_two_files_and_a_place_with_one_is_not_a_move(client_vuoto, tmp_path):
    """Due file, il posto nuovo ne ha uno: il campione chiede tutti e due, uno solo non basta."""
    old, other = tmp_path / "F", tmp_path / "G"
    for i in range(2):
        write_light(old / f"a{i}.fits", obj=f"M {i + 1}")
    f = _client_folder(client_vuoto, old)
    _scanned(client_vuoto, f["id"])
    other.mkdir()
    shutil.copy2(old / "a0.fits", other / "a0.fits")
    r = client_vuoto.post(f"/api/v1/folders/{f['id']}/move", json={"root_path": str(other)})
    assert r.status_code == 409, r.text
    assert r.json()["detail"]["code"] == "not_the_same_folder"


def test_a_file_that_cannot_be_read_proves_nothing(client_vuoto, tmp_path, db_path):
    """Stessi nomi, ma il primo file del posto nuovo non si legge: non e' una prova, non e' lei."""
    old, new = tmp_path / "vecchia", tmp_path / "nuova"
    _archive(old)
    f = _client_folder(client_vuoto, old)
    _scanned(client_vuoto, f["id"])
    shutil.copytree(old, new)
    (new / "a.fits").write_bytes(b"non un FITS")
    c = connect(db_path)
    try:
        assert recognise.same_files(c, f["id"], str(new), walk_dir(str(new)).found) is False
    finally:
        c.close()


def test_a_small_folder_with_a_deleted_file_is_still_recognised(client_vuoto, tmp_path):
    """Tolto un frame brutto, poi spostato tutto: il file che non c'e' piu' non si chiede."""
    old, new = tmp_path / "H", tmp_path / "I"
    for i in range(3):
        write_light(old / f"a{i}.fits", obj=f"M {i + 1}")
    f = _client_folder(client_vuoto, old)
    _scanned(client_vuoto, f["id"])
    (old / "a2.fits").unlink()
    _scanned(client_vuoto, f["id"])
    shutil.copytree(old, new)
    r = client_vuoto.post(f"/api/v1/folders/{f['id']}/move", json={"root_path": str(new)})
    assert r.status_code == 200, r.text


def test_a_place_with_other_files_is_refused_and_nothing_changes(client_vuoto, tmp_path, db_path):
    """Stessi nomi, pixel diversi: non e' la stessa cartella. E nemmeno un posto vuoto."""
    old, other, empty = tmp_path / "D", tmp_path / "E", tmp_path / "vuota"
    write_light(old / "a.fits")
    write_light(other / "a.fits")  # i pixel vengono dal percorso: un altro file
    empty.mkdir()
    f = _client_folder(client_vuoto, old)
    _scanned(client_vuoto, f["id"])
    c = connect(db_path)
    typeless.declare(c, f["root_path"].replace("\\", "/"), TypeAnswer.LIGHT)
    c.close()

    for where in (other, empty):
        r = client_vuoto.post(f"/api/v1/folders/{f['id']}/move", json={"root_path": str(where)})
        assert r.status_code == 409, r.text
        assert r.json()["detail"]["code"] == "not_the_same_folder"
    c = connect(db_path)
    assert c.execute("SELECT path FROM pipeline_roots").fetchone()[0] == f["root_path"]
    assert typeless.answer(c, f["root_path"].replace("\\", "/")) == TypeAnswer.LIGHT
    c.close()


def test_moving_onto_a_registered_folder_is_409(client_vuoto, tmp_path):
    a, b, gone = tmp_path / "a", tmp_path / "b", tmp_path / "ritirata"
    for p in (a, b, gone):
        p.mkdir()
    fa = _client_folder(client_vuoto, a)
    fb = _client_folder(client_vuoto, b)
    fg = _client_folder(client_vuoto, gone)
    client_vuoto.delete(f"/api/v1/folders/{fg['id']}")
    for target, owner in ((b, fb), (gone, fg)):
        r = client_vuoto.post(f"/api/v1/folders/{fa['id']}/move", json={"root_path": str(target)})
        assert r.status_code == 409
        assert r.json()["detail"] == {"code": "folder_exists", "folder_id": owner["id"]}
    r = client_vuoto.post("/api/v1/folders/99999/move", json={"root_path": str(b)})
    assert r.status_code == 404


def test_a_place_that_does_not_answer_or_is_outside_the_data_root_is_refused(tmp_path, db_path):
    """NAS: Sposta verso una cartella sparita dice che non risponde, col percorso; fuori dalla
    radice dei dati e' rifiutata prima di guardarci. Verifica e Usa danno lo stesso rifiuto."""
    radice = tmp_path / "library"
    (radice / "D").mkdir(parents=True)
    confinata = os.path.realpath(radice)
    sparita = os.path.join(confinata, "sparita")
    fuori = tmp_path / "altrove"
    fuori.mkdir()
    with TestClient(create_app(db_path, data_root=confinata), base_url="http://localhost") as c:
        f = _client_folder(c, os.path.join(confinata, "D"))
        for action in ("move/check", "move"):
            url = f"/api/v1/folders/{f['id']}/{action}"
            r = c.post(url, json={"root_path": sparita})
            assert r.status_code == 409, r.text
            assert r.json()["detail"] == {"code": "root_unreachable", "path": sparita}
            r = c.post(url, json={"root_path": str(fuori)})
            assert r.status_code == 422, r.text
            assert r.json()["detail"]["code"] == "path_outside_data_root"


def _probe(client, root):
    return client.post("/api/v1/folders/probe", json={"root_path": str(root)}).json()


def test_the_probe_recognises_an_unreachable_folder_moved_here(client_vuoto, tmp_path):
    old, new = tmp_path / "D" / "Astro", tmp_path / "E" / "Astro"
    _archive(old)
    f = _client_folder(client_vuoto, old)
    _scanned(client_vuoto, f["id"])
    new.parent.mkdir()
    os.rename(old, new)

    p = _probe(client_vuoto, new)

    assert p["moved_check"] == "found"
    assert p["moved_from"] == {"id": f["id"], "root_path": f["root_path"]}


def test_the_probe_recognises_a_retired_folder_and_moving_it_brings_it_back(client_vuoto, tmp_path):
    old, new = tmp_path / "vecchia", tmp_path / "nuova"
    _archive(old)
    f = _client_folder(client_vuoto, old)
    _scanned(client_vuoto, f["id"])
    client_vuoto.delete(f"/api/v1/folders/{f['id']}")
    shutil.copytree(old, new)

    p = _probe(client_vuoto, new)
    assert (p["moved_check"], p["moved_from"]["id"]) == ("found", f["id"])

    r = client_vuoto.post(f"/api/v1/folders/{f['id']}/move", json={"root_path": str(new)})
    assert r.status_code == 200, r.text
    assert r.json()["reactivated"] is True
    listed = client_vuoto.get("/api/v1/folders").json()["items"]
    assert [(x["id"], x["root_path"]) for x in listed] == [(f["id"], os.path.realpath(new))]


def test_a_copy_of_a_reachable_folder_is_not_a_move(client_vuoto, tmp_path):
    old, copy = tmp_path / "vecchia", tmp_path / "copia"
    _archive(old)
    f = _client_folder(client_vuoto, old)
    _scanned(client_vuoto, f["id"])
    shutil.copytree(old, copy)

    p = _probe(client_vuoto, copy)

    assert (p["moved_check"], p["moved_from"]) == ("none", None)


def test_recognising_stops_reading_headers_at_the_deadline(
    client_vuoto, tmp_path, db_path, monkeypatch
):
    """Ogni lettura costa un secondo finto: con 1.5 secondi se ne fanno due, poi "non so"."""
    old = tmp_path / "vecchia"
    _archive(old)
    f = _client_folder(client_vuoto, old)
    _scanned(client_vuoto, f["id"])
    clock = [0.0]
    reads = []
    real = recognise.scan_file

    def slow(path, size):
        reads.append(path)
        clock[0] += 1.0
        return real(path, size)

    monkeypatch.setattr(recognise, "scan_file", slow)
    monkeypatch.setattr(recognise, "time", SimpleNamespace(monotonic=lambda: clock[0]))
    found = walk_dir(f["root_path"]).found
    c = connect(db_path)
    try:
        assert recognise.same_files(c, f["id"], f["root_path"], found, deadline=1.5) is None
    finally:
        c.close()
    assert len(reads) == 2


def test_at_the_deadline_no_header_is_read(client_vuoto, tmp_path, db_path, monkeypatch):
    """Il tempo finito proprio adesso e' gia' finito: "non so" senza leggere nulla."""
    old = tmp_path / "vecchia"
    _archive(old)
    f = _client_folder(client_vuoto, old)
    _scanned(client_vuoto, f["id"])
    reads = []
    real = recognise.scan_file
    monkeypatch.setattr(
        recognise, "scan_file", lambda path, size: reads.append(path) or real(path, size)
    )
    monkeypatch.setattr(recognise, "time", SimpleNamespace(monotonic=lambda: 7.0))
    c = connect(db_path)
    try:
        found = walk_dir(f["root_path"]).found
        assert recognise.same_files(c, f["id"], f["root_path"], found, deadline=7.0) is None
    finally:
        c.close()
    assert reads == []


def test_a_folder_that_has_not_said_whether_it_answers_is_not_skipped_as_gone(
    client_vuoto, tmp_path, monkeypatch
):
    """La cartella vecchia risponde, ma tardi: il tempo della sonda finisce prima. Non sapere se si
    raggiunge non e' "non si raggiunge", e la copia non diventa uno spostamento. L'orologio fermo
    fa la gara in cui il join torna prima che l'orologio dica scaduto."""
    old, copy = tmp_path / "vecchia", tmp_path / "copia"
    _archive(old)
    f = _client_folder(client_vuoto, old)
    _scanned(client_vuoto, f["id"])
    shutil.copytree(old, copy)
    late = threading.Event()
    real = folders.root_readable

    def slow(root):
        if root == f["root_path"]:
            late.wait(5)
        return real(root)

    t0 = time.monotonic()
    still = SimpleNamespace(monotonic=lambda: t0)
    monkeypatch.setattr(folders, "root_readable", slow)
    monkeypatch.setattr(folders, "PROBE_SECONDS", 0.3)
    monkeypatch.setattr(folders, "time", still)
    monkeypatch.setattr(recognise, "time", still)
    # the walk too: on a slow runner 0.3 s of real time ended it before the probe looked
    monkeypatch.setattr(pipeline_walk, "time", still)
    try:
        p = _probe(client_vuoto, copy)
    finally:
        late.set()

    assert (p["moved_check"], p["moved_from"]) == ("out_of_time", None)


def test_a_silent_unrelated_folder_does_not_hide_a_move(client_vuoto, tmp_path, monkeypatch):
    """Una condivisione che tace, con altri file, non ferma il riconoscimento delle altre: la
    cartella spostata si riconosce lo stesso. Stessa gara a orologio fermo del test sopra."""
    silent, old, new = tmp_path / "nas", tmp_path / "D" / "Astro", tmp_path / "E" / "Astro"
    silent.mkdir()
    s = _client_folder(client_vuoto, silent)
    _archive(old)
    f = _client_folder(client_vuoto, old)
    _scanned(client_vuoto, f["id"])
    new.parent.mkdir()
    os.rename(old, new)
    late = threading.Event()
    real = folders.root_readable

    def slow(root):
        if root == s["root_path"]:
            late.wait(5)
        return real(root)

    t0 = time.monotonic()
    still = SimpleNamespace(monotonic=lambda: t0)
    monkeypatch.setattr(folders, "root_readable", slow)
    monkeypatch.setattr(folders, "PROBE_SECONDS", 0.3)
    monkeypatch.setattr(folders, "time", still)
    monkeypatch.setattr(recognise, "time", still)
    monkeypatch.setattr(pipeline_walk, "time", still)
    try:
        p = _probe(client_vuoto, new)
    finally:
        late.set()

    assert (p["moved_check"], p["moved_from"]) == (
        "found",
        {"id": f["id"], "root_path": f["root_path"]},
    )


def test_a_name_with_a_trailing_dot_is_recognised_as_the_scan_wrote_it(tmp_path):
    """#144: `night.` (fatta su Mac o Linux) resta `night.` come nel `rel_path` della scansione;
    su Windows `relpath` toglieva il punto e la cartella spostata non si riconosceva."""
    root = str(tmp_path / "nuova")
    posa = os.path.join(root, "night.", "a.fits")
    assert pipeline_walk.relative(posa, root) == "night./a.fits"


def test_the_probe_of_a_place_it_cannot_reach_does_not_look_for_a_move(client_vuoto, tmp_path):
    p = _probe(client_vuoto, tmp_path / "non-ce")
    assert (p["moved_check"], p["moved_from"]) == ("place_unreachable", None)
