"""Le cartelle: si registrano nella forma che l'utente ritrova, si ritirano senza perdere niente,
raccontano quanti frame hanno dato senza far aspettare, e "Verifica ora" e' un gesto."""

import os
import threading
import time
from pathlib import Path

from fastapi.testclient import TestClient

import astrolog
from astrolog.api import folders as folders_api
from astrolog.api import paths
from astrolog.api.app import create_app
from astrolog.db.connect import connect
from astrolog.pipeline import walk
from astrolog.pipeline.receipts import SELECT_RUN
from conftest import online_only, settle, unreadable_dir, write_light


def add(client_vuoto, path):
    r = client_vuoto.post("/api/v1/folders", json={"root_path": str(path)})
    assert r.status_code == 201, r.text
    return r.json()


def folders(client_vuoto):
    return client_vuoto.get("/api/v1/folders").json()["items"]


def test_a_share_that_does_not_answer_does_not_hold_the_list(client_vuoto, tmp_path, monkeypatch):
    """Every folder is asked at once, under one deadline: four dead shares answer "not reachable"
    when time is up, together, instead of one after the other."""
    slow = [tmp_path / f"slow{i}" for i in range(4)]
    fast = tmp_path / "fast"
    for folder in [*slow, fast]:
        folder.mkdir()
    ids = [add(client_vuoto, folder)["id"] for folder in slow]
    f = add(client_vuoto, fast)
    real = folders_api.root_readable

    def hangs_on_slow(root):
        if "slow" in os.path.basename(root):
            time.sleep(3.0)
        return real(root)

    monkeypatch.setattr(folders_api, "root_readable", hangs_on_slow)
    monkeypatch.setattr(folders_api, "PROBE_SECONDS", 0.5)
    start = time.monotonic()
    rows = {r["id"]: r["reachable"] for r in folders(client_vuoto)}
    # one wait for all, not one per folder (four would be 2 s)
    assert time.monotonic() - start < 1.5
    assert rows == {**dict.fromkeys(ids, False), f["id"]: True}


def test_a_silent_share_is_asked_once_and_logged(client_vuoto, tmp_path, monkeypatch, caplog):
    """Asking again a share still silent from the last call would pile up one thread per call:
    the one already asking is enough. Time running out is said in the log."""
    slow = tmp_path / "slow"
    slow.mkdir()
    add(client_vuoto, slow)
    real, asked, gate = folders_api.root_readable, [], threading.Event()

    def hangs(root):
        asked.append(root)
        gate.wait(10.0)
        return real(root)

    monkeypatch.setattr(folders_api, "root_readable", hangs)
    monkeypatch.setattr(folders_api, "PROBE_SECONDS", 0.2)
    try:
        with caplog.at_level("WARNING"):
            for _ in range(3):
                folders(client_vuoto)
    finally:
        gate.set()
    assert len(asked) == 1
    assert "did not answer" in caplog.text and str(slow.name) in caplog.text


def test_create_list_and_reachability(client_vuoto, tmp_path):
    root = tmp_path / "astro"
    root.mkdir()
    f = add(client_vuoto, root)
    assert f["root_path"] == os.path.realpath(str(root)) and f["reachable"] is True
    rows = folders(client_vuoto)
    assert rows[0]["id"] == f["id"] and rows[0]["frames"] == 0
    gone = tmp_path / "sparita"
    gone.mkdir()
    g = add(client_vuoto, gone)
    gone.rmdir()
    rows = {r["id"]: r for r in folders(client_vuoto)}
    assert rows[g["id"]]["reachable"] is False and rows[f["id"]]["reachable"] is True


def test_validation_rejects_relative_and_system_paths(client_vuoto, tmp_path):
    assert client_vuoto.post("/api/v1/folders", json={"root_path": "relativa/x"}).status_code == 422
    assert client_vuoto.post("/api/v1/folders", json={"root_path": ""}).status_code == 422
    if os.name == "nt":
        system_root = os.environ.get("SYSTEMROOT", r"C:\Windows")
        assert (
            client_vuoto.post("/api/v1/folders", json={"root_path": system_root}).status_code == 422
        )
    else:
        assert client_vuoto.post("/api/v1/folders", json={"root_path": "/etc"}).status_code == 422


def test_duplicate_is_409_and_retire_reactivate_keep_data(client_vuoto, tmp_path, db_path):
    root = tmp_path / "astro"
    write_light(root / "a.fits")
    f = add(client_vuoto, root)
    assert client_vuoto.post("/api/v1/folders", json={"root_path": str(root)}).status_code == 409
    assert client_vuoto.post(f"/api/v1/folders/{f['id']}/scan").status_code == 202
    client_vuoto.app.state.board.join(10.0)
    assert folders(client_vuoto)[0]["frames"] == 1
    r = client_vuoto.delete(f"/api/v1/folders/{f['id']}")
    assert r.json() == {"folder_id": f["id"], "retired": True, "kept_frames": 1}
    assert folders(client_vuoto) == []
    # **E le sue scansioni restano leggibili**, col percorso dentro: togliere una cartella e' un
    # ritiro, la sua riga non sparisce, e la ricevuta esce da una giunzione **interna**
    # (`pipeline/receipts.SELECT_RUN`). Che la riga non possa sparire lo tiene fermo lo schema --
    # `pipeline_scans.root_id` la riferisce, e provato: sostituendo il ritiro con una cancellazione
    # vera si prende `FOREIGN KEY constraint failed`, non uno storico perso in silenzio.
    letture = client_vuoto.get("/api/v1/scans").json()["items"]
    assert [riga["folders"] for riga in letture] == [[str(root)]]
    c = connect(db_path)
    # A receipt says its folder is retired: otherwise the page shows a path that never updates.
    assert [
        r["folder_retired"] for r in c.execute(SELECT_RUN + " WHERE r.gesture IS NOT NULL")
    ] == [1]
    assert c.execute("SELECT COUNT(*) FROM frames").fetchone()[0] == 1
    assert client_vuoto.post(f"/api/v1/folders/{f['id']}/scan").status_code == 409
    again = add(client_vuoto, root)
    assert again["id"] == f["id"] and again["reactivated"] is True
    assert [
        r["folder_retired"] for r in c.execute(SELECT_RUN + " WHERE r.gesture IS NOT NULL")
    ] == [0]
    c.close()
    assert client_vuoto.delete("/api/v1/folders/99999").status_code == 404
    client_vuoto.delete(f"/api/v1/folders/{f['id']}")
    assert client_vuoto.delete(f"/api/v1/folders/{f['id']}").json()["retired"] is False


def test_a_light_written_again_as_a_dark_leaves_the_folder_count(client_vuoto, tmp_path, db_path):
    root = tmp_path / "astro"
    write_light(root / "a.fits")
    write_light(root / "b.fits")
    f = add(client_vuoto, root)
    client_vuoto.post(f"/api/v1/folders/{f['id']}/scan")
    client_vuoto.app.state.board.join(10.0)
    assert folders(client_vuoto)[0]["frames"] == 2
    c = connect(db_path)
    born = c.execute("SELECT id FROM frames WHERE id IN (SELECT frame_id FROM pipeline_files"
                     " WHERE rel_path = 'a.fits')").fetchone()[0]  # fmt: skip
    write_light(root / "a.fits", IMAGETYP="DARK")  # same pixels: same frame, now a dark
    settle(root / "a.fits", age_s=300)
    client_vuoto.post(f"/api/v1/folders/{f['id']}/scan")
    client_vuoto.app.state.board.join(10.0)
    assert c.execute("SELECT COUNT(*) FROM frames WHERE id = ?", (born,)).fetchone()[0] == 0
    c.close()
    assert folders(client_vuoto)[0]["frames"] == 1


def test_the_first_registration_is_not_a_reactivation(client_vuoto, tmp_path):
    root = tmp_path / "astro"
    root.mkdir()
    assert add(client_vuoto, root)["reactivated"] is False


def test_a_folder_already_registered_is_409_with_its_id(client_vuoto, tmp_path):
    """Il 409 porta l'id della cartella gia' registrata: la pagina ci porta li'."""
    root = tmp_path / "astro"
    root.mkdir()
    f = add(client_vuoto, root)
    r = client_vuoto.post("/api/v1/folders", json={"root_path": str(root)})
    assert r.status_code == 409, r.text
    assert r.json()["detail"] == {"code": "folder_exists", "folder_id": f["id"]}


def test_an_unknown_folder_is_404_with_its_code(client_vuoto, tmp_path):
    """Ritiro, spostamento e scansione di una cartella che non c'e'."""
    altrove = tmp_path / "altrove"
    altrove.mkdir()
    for r in (
        client_vuoto.delete("/api/v1/folders/99999"),
        client_vuoto.post("/api/v1/folders/99999/move", json={"root_path": str(altrove)}),
        client_vuoto.post("/api/v1/folders/99999/scan"),
    ):
        assert r.status_code == 404, r.text
        assert r.json()["detail"]["code"] == "folder_not_found"


def test_reading_a_retired_folder_is_409_with_its_code(client_vuoto, tmp_path):
    root = tmp_path / "astro"
    root.mkdir()
    f = add(client_vuoto, root)
    client_vuoto.delete(f"/api/v1/folders/{f['id']}")
    r = client_vuoto.post(f"/api/v1/folders/{f['id']}/scan")
    assert r.status_code == 409, r.text
    assert r.json()["detail"]["code"] == "folder_retired"


def test_probe(client_vuoto, tmp_path):
    root = tmp_path / "astro"
    write_light(root / "a.fits")
    write_light(root / "b.fits", obj="M 2")
    p = client_vuoto.post("/api/v1/folders/probe", json={"root_path": str(root)}).json()
    assert p["reachable"] is True and p["fits_count"] == 2 and p["complete"] is True
    for x in root.iterdir():
        x.unlink()
    root.rmdir()
    p = client_vuoto.post("/api/v1/folders/probe", json={"root_path": str(root)}).json()
    assert (p["reachable"], p["fits_count"], p["complete"]) == (False, None, None)


def test_probe_counts_what_the_scan_reads(client_vuoto, tmp_path):
    """Issue #141: il conteggio del selettore e' quello della scansione. Un `.fts` e un `.fits.fz`
    entrano; il cestino del NAS (`#recycle`) no. Prima il selettore diceva 2 invece di 3."""
    root = tmp_path / "nas"
    write_light(root / "a.fits")
    write_light(root / "b.fts", obj="M 2")
    (root / "c.fits.fz").write_bytes(b"")
    write_light(root / "#recycle" / "d.fits", obj="M 3")
    p = client_vuoto.post("/api/v1/folders/probe", json={"root_path": str(root)}).json()
    assert p["fits_count"] == 3


def test_probe_counts_the_online_only_files_too(client_vuoto, tmp_path, monkeypatch):
    """Chi ha l'archivio sotto OneDrive non deve leggere "0 FITS" sulla cartella che ha appena
    scelto: i file solo online ci sono, anche se non sul disco."""
    root = tmp_path / "nuvola"
    write_light(root / "a.fits")
    write_light(root / "b.fits", obj="M 2")
    online_only(monkeypatch, root / "a.fits", root / "b.fits")
    p = client_vuoto.post("/api/v1/folders/probe", json={"root_path": str(root)}).json()
    assert p["fits_count"] == 2


def test_probe_stops_at_its_time_limit_and_says_so(client_vuoto, tmp_path, monkeypatch):
    """Su un archivio enorme o un NAS lento il conteggio non tiene ferma la pagina: si ferma al
    tetto e dice che sono "piu' di" quelli contati."""
    root = tmp_path / "grande"
    write_light(root / "sub" / "a.fits")
    monkeypatch.setattr(folders_api, "PROBE_SECONDS", -1)  # scaduto prima di cominciare
    p = client_vuoto.post("/api/v1/folders/probe", json={"root_path": str(root)}).json()
    assert (p["reachable"], p["complete"]) == (True, False)


def test_a_subfolder_that_does_not_answer_makes_the_count_partial(
    client_vuoto, tmp_path, monkeypatch
):
    """Sottocartella del NAS che non si apre: prima saltata in silenzio, conteggio 'completo'."""
    root = tmp_path / "nas"
    write_light(root / "a.fits")
    write_light(root / "night" / "b.fits", obj="M 2")
    unreadable_dir(monkeypatch, walk, root / "night")
    p = client_vuoto.post("/api/v1/folders/probe", json={"root_path": str(root)}).json()
    assert (p["reachable"], p["fits_count"], p["complete"]) == (True, 1, False)


def test_a_network_folder_is_accepted(client_vuoto, monkeypatch):
    """Una cartella di rete si registra. Niente rete vera nei test: il percorso non si risolve e
    la cartella risulta non raggiungibile, che la registrazione accetta."""
    rete = r"\\nas\astro\foto" if os.name == "nt" else "/mnt/nas/astro/foto"
    monkeypatch.setattr(paths.os.path, "realpath", lambda p: p)
    monkeypatch.setattr(folders_api, "root_readable", lambda p: False)
    r = client_vuoto.post("/api/v1/folders", json={"root_path": rete})
    assert r.status_code == 201, r.text
    assert (r.json()["root_path"], r.json()["reachable"]) == (rete, False)


def test_the_nas_folder_is_chosen_from_a_list(tmp_path, db_path):
    """Sul NAS in Docker l'utente non sa quale percorso ha la cartella dentro il container:
    l'app elenca le sottocartelle della radice dei dati, e si sceglie. Le nascoste non si
    propongono, e fuori dalla radice non si guarda."""
    radice = tmp_path / "library"
    for sotto in ("M31", "Notti/2024", ".cestino"):
        (radice / sotto).mkdir(parents=True)
    confinata = os.path.realpath(radice)
    app = create_app(db_path, data_root=confinata)
    with TestClient(app, base_url="http://localhost") as c:
        cima = c.get("/api/v1/folders/browse").json()
        assert (cima["path"], cima["parent"]) == (confinata, None)
        assert [f["name"] for f in cima["folders"]] == ["M31", "Notti"]
        notti = c.get("/api/v1/folders/browse", params={"path": cima["folders"][1]["path"]})
        assert [f["name"] for f in notti.json()["folders"]] == ["2024"]
        assert notti.json()["parent"] == confinata
        fuori = c.get("/api/v1/folders/browse", params={"path": str(tmp_path)})
        assert fuori.status_code == 422
        assert fuori.json()["detail"]["code"] == "path_outside_data_root"


def test_the_nas_data_root_comes_from_the_environment(tmp_path, db_path, monkeypatch):
    """Il container dichiara la radice in ASTROLOG_DATA_ROOT: l'app la prende da li', senza
    che chi la avvia la passi."""
    radice = tmp_path / "library"
    radice.mkdir()
    monkeypatch.setenv("ASTROLOG_DATA_ROOT", str(radice))
    with TestClient(create_app(db_path), base_url="http://localhost") as c:
        r = c.get("/api/v1/folders/browse")
    assert r.status_code == 200, r.text
    assert r.json()["path"] == os.path.realpath(radice)


def test_without_a_data_root_there_is_no_list(client_vuoto):
    """Sul desktop non c'e' una radice dei dati: la cartella si sceglie dal sistema, e l'app non
    elenca le cartelle della macchina a chi glielo chiede."""
    r = client_vuoto.get("/api/v1/folders/browse")
    assert r.status_code == 409 and r.json()["detail"]["code"] == "no_data_root"


def test_a_subfolder_that_cannot_be_listed_says_root_unreachable(tmp_path, db_path):
    """Una sottocartella sparita nella radice dei dati: 409 col percorso, non una lista vuota."""
    radice = tmp_path / "library"
    radice.mkdir()
    confinata = os.path.realpath(radice)
    sparita = os.path.join(confinata, "sparita")
    with TestClient(create_app(db_path, data_root=confinata), base_url="http://localhost") as c:
        r = c.get("/api/v1/folders/browse", params={"path": sparita})
    assert r.status_code == 409, r.text
    assert r.json()["detail"] == {"code": "root_unreachable", "path": sparita}


def test_path_info_and_health(client_vuoto):
    info = client_vuoto.get("/api/v1/folders/path-info").json()
    assert info["family"] in ("windows", "posix") and "data_root" in info
    h = client_vuoto.get("/api/health").json()
    assert h["status"] == "ok" and h["api_version"]

    # Le tabelle contate sono le NOSTRE, quelle di `schema.sql`: SQLite si tiene le sue
    # (`sqlite_sequence`, che nasce con AUTOINCREMENT) e a schermo darebbero un numero che non
    # torna con lo schema. Il conto si rifa' dal file invece di scriverlo qui: un numero che una
    # macchina puo' contare non si congela in un test.
    schema = (Path(astrolog.__file__).parent / "schema.sql").read_text(encoding="utf-8")
    apertura = "CREATE TABLE "  # ddl-ok: si CONTANO le tabelle dello schema, non se ne crea nessuna
    nostre = sum(1 for riga in schema.splitlines() if riga.startswith(apertura))
    assert h["schema_tables"] == nostre, "contate anche le tabelle che SQLite si tiene per se'"
