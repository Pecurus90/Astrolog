"""Il backup delle risposte (ADR 0017): un file accanto al database, riscritto dopo ogni scrittura
dell'utente, proposto a un database nuovo. Dentro solo cio' che l'utente ha detto, per chiavi che
sopravvivono a un database ricreato: nomi, percorsi, impronte; mai un id."""

import json
import os
import threading

from fastapi.testclient import TestClient

from astrolog.api.app import create_app
from astrolog.db import config
from astrolog.db.connect import connect, create_database
from astrolog.pipeline import recognise, roots
from astrolog.pipeline.scanner import scan_file
from astrolog.spine import backup, typeless
from astrolog.spine.declarations import TypeAnswer
from conftest import (
    add_folder,
    files_gone,
    insert_frame,
    move_folder,
    put_file,
    scan_folder,
    write_light,
)


def _file(db_path):
    return backup.path_for(db_path)


def _app(db_path):
    return TestClient(create_app(db_path), base_url="http://localhost")


def _risposte(c):
    """Una risposta di ogni via: impostazioni, chiave segreta, sito, cartella, strumento e filtro
    scritti a mano, risposta sul tipo di file."""
    assert c.patch("/api/v1/settings", json={"values": {"user_name": "Marco"}}).status_code == 200
    conn = connect(c.app.state.db_path)
    try:
        config.write(conn, "meteoblue_key", "segreta")
        conn.commit()
    finally:
        conn.close()
    sito = {"name": "Casa", "latitude": 45.6, "longitude": 11.7, "elevation_m": 120.0}
    assert c.post("/api/v1/sites", json=sito).status_code == 201
    pezzo = {"kind": "optics", "name": "Askar 103", "focal_mm": 700.0}
    assert c.post("/api/v1/gear/instruments", json=pezzo).status_code == 201
    filtro = {"name": "Ha Antlia", "bands": [{"band": "HA", "width_nm": 3.0}]}
    assert c.post("/api/v1/gear/filters", json=filtro).status_code == 201


def _dichiarato(db_path):
    conn = connect(db_path)
    try:
        data = backup.collect(conn, this_machine=True)
    finally:
        conn.close()
    data.pop("written_at")
    return data


def test_every_write_of_the_user_rewrites_the_file_and_a_new_database_gets_it_back(
    tmp_path, offline
):
    db = tmp_path / "astrolog.db"
    with _app(db) as c:
        assert not _file(db).exists()
        _risposte(c)
    prima = _dichiarato(db)
    assert json.loads(_file(db).read_text(encoding="utf-8"))["config"]["user_name"] == "Marco"

    db.unlink()  # il database perso: il file accanto resta
    with _app(db) as c:
        stato = c.get("/api/v1/backup").json()
        assert stato["offer"] == "found"
        assert (stato["last"]["sites"], stato["last"]["instruments"]) == (1, 1)
        assert c.post("/api/v1/backup/restore").json()["offer"] == "none"
    assert _dichiarato(db) == prima


def test_the_status_says_the_size_and_the_day_of_the_file(tmp_path, offline):
    """«oggi, 07:14 · 46 KB» (tavola v82, Backup): il giorno dall'orologio del sito predefinito."""
    db = tmp_path / "astrolog.db"
    with _app(db) as c:
        mai = c.get("/api/v1/backup").json()
        assert (mai["size_bytes"], mai["written_day"]) == (None, None)
        _risposte(c)
        stato = c.get("/api/v1/backup").json()
    assert stato["size_bytes"] == _file(db).stat().st_size > 0
    assert stato["written_day"] == "today"


def test_a_sky_key_written_rewrites_the_file(tmp_path, offline, monkeypatch):
    """La chiave del servizio del cielo e' una risposta: torna da sola dopo un database perso."""
    from astrolog import place

    monkeypatch.setattr(place, "_fetch", lambda url: "0.12")
    db = tmp_path / "astrolog.db"
    with _app(db) as c:
        assert c.put("/api/v1/services/sky-key", json={"key": "chiave"}).status_code == 200
    assert json.loads(_file(db).read_text(encoding="utf-8"))["config"]["sky_service_key"] == (
        "chiave"
    )


def test_a_database_recreated_before_start_is_offered_the_file(tmp_path, offline):
    """`tools/reset_db.py` ricrea il database prima dell'avvio: senza risposte dentro, il file
    accanto si propone."""
    db = tmp_path / "astrolog.db"
    with _app(db) as c:
        _risposte(c)
    db.unlink()
    create_database(db)
    with _app(db) as c:
        assert c.get("/api/v1/backup").json()["offer"] == "found"


def test_a_database_in_use_is_not_offered_and_cannot_be_overwritten(tmp_path, offline):
    db = tmp_path / "astrolog.db"
    with _app(db) as c:
        _risposte(c)
    with _app(db) as c:  # lo stesso database riaperto: il file e' il suo
        assert c.get("/api/v1/backup").json()["offer"] == "none"
        r = c.post("/api/v1/backup/restore")
        assert (r.status_code, r.json()["detail"]["code"]) == (409, "no_backup_offered")


def test_declining_starts_from_scratch(tmp_path, offline):
    db = tmp_path / "astrolog.db"
    with _app(db) as c:
        _risposte(c)
    db.unlink()
    with _app(db) as c:
        assert c.post("/api/v1/backup/decline").json()["offer"] == "none"
        assert c.post("/api/v1/backup/restore").status_code == 409
    assert _dichiarato(db)["sites"] == []


def test_a_scan_writes_the_file_only_for_a_new_sample(db_path, tmp_path):
    """Il file e' cio' che hai detto, piu' i file-campione che riconoscono le cartelle su un'altra
    macchina: la prima scansione ce li mette (Marco, 25/10/2026). Una scansione che non cambia il
    campione non lo tocca."""
    write_light(tmp_path / "lib" / "a.fits")
    with _app(db_path) as c:
        folder = c.post("/api/v1/folders", json={"root_path": str(tmp_path / "lib")}).json()
        scan_folder(c, folder["id"])
        c.app.state.board.join(10.0)
        dentro = backup.read(_file(db_path))
        assert dentro is not None and [f["sample"] for f in dentro["folders"]] != [[]]
        scritto = _file(db_path).stat().st_mtime_ns
        scan_folder(c, folder["id"])
        c.app.state.board.join(10.0)
    assert _file(db_path).stat().st_mtime_ns == scritto


def test_a_scan_reading_before_an_answer_cannot_write_after_it(db_path, monkeypatch):
    """La scansione legge il database, l'utente risponde e scrive il file, poi la scansione
    scrive: senza un solo scrittore alla volta il file perdeva quella risposta."""
    conn = connect(db_path, check_same_thread=False)
    cartella = add_folder(conn, "D:/Astro")
    backup.write(conn, db_path)
    vera, letto, via = backup.collect, threading.Event(), threading.Event()

    def lenta(c, **k):
        dati = vera(c, **k)
        letto.set()
        via.wait(10.0)
        return dati

    def risponde():
        c = connect(db_path)
        c.execute(
            "INSERT INTO header_aliases(kind, header_value, target_key, created_at)"
            " VALUES('camera', 'atr', 'ATR2600M', 'ora')"
        )
        backup.write(c, db_path)
        c.close()

    monkeypatch.setattr(backup, "collect", lenta)
    scansione = threading.Thread(target=backup.write_if_new_sample, args=(conn, db_path))
    # un file letto dopo l'ultimo backup: il campione e' nuovo, e la scansione scrive
    frame = insert_frame(conn, "h1")
    put_file(conn, frame, cartella, "a.fits")
    scansione.start()
    assert letto.wait(10.0)
    monkeypatch.setattr(backup, "collect", vera)
    utente = threading.Thread(target=risponde)
    utente.start()
    # senza un solo scrittore la risposta finisce qui; con, aspetta la scansione
    utente.join(1.0)
    via.set()
    scansione.join(10.0)
    utente.join(10.0)
    dati = backup.read(backup.path_for(db_path))
    assert dati is not None and len(dati["header_aliases"]) == 1


def test_the_export_carries_no_service_key_and_no_solver_path(tmp_path, offline):
    db = tmp_path / "astrolog.db"
    with _app(db) as c:
        _risposte(c)
        astap = tmp_path / "astap_cli.exe"
        astap.write_bytes(b"")
        scelto = {"values": {"astap_path": str(astap)}}
        assert c.patch("/api/v1/settings", json=scelto).status_code == 200
        esportato = c.get("/api/v1/backup/export")
    assert "attachment" in esportato.headers["content-disposition"]
    assert "meteoblue_key" not in esportato.json()["config"]
    assert "astap_path" not in esportato.json()["config"]
    automatico = json.loads(_file(db).read_text(encoding="utf-8"))["config"]
    assert automatico["meteoblue_key"] == "segreta"
    assert automatico["astap_path"] == str(astap)


def test_an_export_imported_elsewhere_adds_without_deleting(tmp_path, offline):
    a, b = tmp_path / "a" / "astrolog.db", tmp_path / "b" / "astrolog.db"
    a.parent.mkdir()
    b.parent.mkdir()
    with _app(a) as c:
        _risposte(c)
        esportato = c.get("/api/v1/backup/export").json()
    with _app(b) as c:
        c.post("/api/v1/sites", json={"name": "Montagna", "latitude": 46.5, "longitude": 12.1})
        assert c.post("/api/v1/backup/import", json=esportato).status_code == 200
        nomi = sorted(s["name"] for s in c.get("/api/v1/sites").json()["items"])
    assert nomi == ["Casa", "Montagna"]


def test_a_file_that_is_not_a_backup_is_refused(client_vuoto):
    r = client_vuoto.post("/api/v1/backup/import", json={"version": 99})
    assert (r.status_code, r.json()["detail"]["code"]) == (422, "not_a_backup")


def test_the_sample_names_the_shot_on_disk_when_an_older_one_came_back(conn):
    """X sparito, Y al suo posto e poi sparito, X rimesso: la scansione riporta presente la riga
    di X, piu' vecchia di quella di Y. Il campione dice X, o l'altra macchina non la riconosce."""
    folder_id = add_folder(conn, "D:/Astro")
    for impronta in ("impronta-x", "impronta-y"):
        insert_frame(conn, impronta)
    riga_x = put_file(conn, 1, folder_id, "a.fits")
    files_gone(conn)
    put_file(conn, 2, folder_id, "a.fits")
    files_gone(conn)
    conn.execute(
        "UPDATE pipeline_files SET state = 'present', gone_scan_id = NULL WHERE id = ?", (riga_x,)
    )
    data = backup.collect(conn, this_machine=True)
    assert data["folders"][0]["sample"] == [["a.fits", "impronta-x"]]


def test_the_answers_keep_their_keys_and_the_folder_its_sample(conn, tmp_path):
    """Le risposte di Da confermare tornano con la loro chiave; la cartella col campione di file
    che la riconosce sull'altra macchina."""
    folder_id = add_folder(conn, "D:/Astro")
    insert_frame(conn, "impronta-1", image_type="unknown")
    put_file(conn, 1, folder_id, "dark/a.fits")
    typeless.declare(conn, "D:/Astro/dark", TypeAnswer.CALIBRATION)
    data = backup.collect(conn, this_machine=True)
    assert data["folders"][0]["sample"] == [["dark/a.fits", "impronta-1"]]
    assert any(d["entity_key"] == "D:/Astro/dark" for d in data["declarations"])

    create_database(tmp_path / "nuovo.db")
    altro = connect(tmp_path / "nuovo.db")
    backup.restore(altro, data)
    assert typeless.answer(altro, "D:/Astro/dark") == TypeAnswer.CALIBRATION
    campione = altro.execute("SELECT sample_json FROM pipeline_roots").fetchone()[0]
    assert json.loads(campione) == [["dark/a.fits", "impronta-1"]]


def test_an_answer_no_longer_asked_does_not_stop_the_others(conn):
    """Lo Scarta a mano di prima (ADR 0059) si salta; le altre risposte tornano."""
    di_prima = {"entity_type": "frame", "entity_key": "impronta-1", "created_at": "ora"}
    data = {
        "declarations": [
            di_prima | {"field": "choice", "value": "discard"},
            di_prima | {"field": "hours", "value": "keep"},
        ]
    }
    backup.restore(conn, data)
    righe = conn.execute("SELECT field, value FROM declarations").fetchall()
    assert [tuple(r) for r in righe] == [("hours", "keep")]


def test_a_restored_folder_keeps_its_name_and_its_retirement(conn, tmp_path, caplog, monkeypatch):
    """Una cartella torna col nome che le hai dato e, se l'avevi tolta, tolta; una che qui non si
    puo' scrivere (un nome non testo, da un sistema vecchio) resta fuori, e il log lo dice."""
    fid = add_folder(conn, "D:/Astro")
    conn.execute(
        "UPDATE pipeline_roots SET name = 'Casa', retired_at = '2026-11-01T10:00:00.000Z'"
        " WHERE id = ?",
        (fid,),
    )
    data = backup.collect(conn, this_machine=True)
    storta = {"root_path": "D:/storta", "name": None, "retired_at": None, "sample": []}
    data["folders"].append(storta)
    create_database(tmp_path / "nuovo.db")
    altro = connect(tmp_path / "nuovo.db")
    vera = roots.restore  # the log carries the path: a surrogate would break xdist, so faked
    monkeypatch.setattr(
        roots, "restore", lambda c, d, now: None if d.path == "D:/storta" else vera(c, d, now)
    )
    with caplog.at_level("WARNING", logger=backup.log.name):
        backup.restore(altro, data)
    righe = altro.execute("SELECT name, retired_at FROM pipeline_roots").fetchall()
    assert [tuple(r) for r in righe] == [("Casa", "2026-11-01T10:00:00.000Z")]
    detti = [r.getMessage() for r in caplog.records if r.name == backup.log.name]
    assert detti == ["backup: folder D:/storta not usable here, left out"]


def test_a_scan_rewrites_the_file_only_when_it_is_one_and_a_sample_changed(conn, db_path):
    """Dopo una scansione il file si riscrive solo se c'e', e' un file di risposte, e il campione
    di una cartella non e' il suo -- anche un file che le cartelle non le ha ancora."""
    add_folder(conn, "D:/Astro")
    assert backup.write_if_new_sample(conn, db_path) is False  # nessun file: resta cosi'
    assert not _file(db_path).exists()
    _file(db_path).write_text("non e' un file di risposte", encoding="utf-8")
    assert backup.write_if_new_sample(conn, db_path) is False
    assert _file(db_path).read_text(encoding="utf-8") == "non e' un file di risposte"
    _file(db_path).write_text(json.dumps({"version": backup.VERSION}), encoding="utf-8")
    assert backup.write_if_new_sample(conn, db_path) is True
    assert [f["root_path"] for f in backup.read(_file(db_path))["folders"]] == ["D:/Astro"]
    assert backup.write_if_new_sample(conn, db_path) is False


def test_a_restored_folder_without_frames_is_recognised_by_its_sample(tmp_path):
    """Sull'altra macchina la cartella torna senza frame: lo spostamento la riconosce dal campione,
    e le risposte seguono il percorso nuovo."""
    nuovo = tmp_path / "E" / "Astro"
    write_light(nuovo / "dark" / "a.fits")
    db = tmp_path / "astrolog.db"
    with _app(db) as c:
        sonda = c.post("/api/v1/folders/probe", json={"root_path": str(nuovo)}).json()
        assert sonda["moved_check"] == "none"
    conn = connect(db)
    dark = nuovo / "dark" / "a.fits"
    impronta = scan_file(dark, dark.stat().st_size).fingerprint  # come la scansione
    backup.restore(
        conn,
        {
            "version": backup.VERSION,
            "folders": [
                {
                    "root_path": "D:/Astro",
                    "name": None,
                    "retired_at": None,
                    "sample": [["dark/a.fits", impronta]],
                }
            ],  # fmt: skip
            "declarations": [
                {
                    "entity_type": "folder",
                    "entity_key": "D:/Astro/dark",
                    "field": "image_type",
                    "value": "calibration",
                    "created_at": "ora",
                }  # fmt: skip
            ],
        },
    )
    vecchia = conn.execute("SELECT id FROM pipeline_roots").fetchone()[0]
    assert recognise.same_files(conn, vecchia, str(nuovo), [str(nuovo / "dark" / "a.fits")])
    move_folder(conn, vecchia, str(nuovo))
    assert typeless.answer(conn, f"{nuovo.as_posix()}/dark") == TypeAnswer.CALIBRATION


def test_a_folder_restored_without_a_sample_is_recognised_by_nothing(tmp_path):
    """Un file senza campione per la cartella: torna con un campione vuoto, e un posto con dei
    file non e' lei spostata, invece di un errore."""
    nuovo = tmp_path / "E" / "Astro"
    write_light(nuovo / "a.fits")
    create_database(tmp_path / "nuovo.db")
    conn = connect(tmp_path / "nuovo.db")
    folder = {"root_path": "D:/Astro", "name": None, "retired_at": None}
    backup.restore(conn, {"version": backup.VERSION, "folders": [folder]})
    vecchia = conn.execute("SELECT id FROM pipeline_roots").fetchone()[0]
    assert conn.execute("SELECT sample_json FROM pipeline_roots").fetchone()[0] == "[]"
    assert recognise.same_files(conn, vecchia, str(nuovo), [str(nuovo / "a.fits")]) is False


def test_the_file_s_no_filter_and_standard_row_take_the_place_of_the_ones_here(conn):
    """Un "nessun filtro" e una riga della lista sola per archivio: quelli del file vincono, e i
    filtri di qui restano filtri tuoi, col loro nome. Un filtro senza bande nel file torna senza."""
    from astrolog.spine.gear_create import create_filter

    create_filter(conn, "Senza", "NO_FILTER", "prima", is_none=True)
    create_filter(conn, "Lum", "L", "prima", standard="l")
    create_filter(conn, "Ha 7nm", "HA", "prima")
    conn.execute("INSERT INTO filter_bands(filter_id, band, width_nm) VALUES(3, 'HA', 7)")
    filtro = {"brand": None, "model": None, "color": None, "standard": None, "is_none": 0}
    backup.restore(
        conn,
        {
            "version": backup.VERSION,
            "filters": [
                {**filtro, "name": "Nessun filtro", "passband": "NO_FILTER", "is_none": 1},
                {**filtro, "name": "L", "passband": "L", "standard": "l", "bands": []},
                {**filtro, "name": "Ha 7nm", "passband": "HA"},  # an older file: no bands
            ],
        },
    )

    righe = conn.execute("SELECT name, is_none, standard FROM filters ORDER BY name").fetchall()
    assert [tuple(r) for r in righe] == [
        ("Ha 7nm", 0, None), ("L", 0, "l"), ("Lum", 0, None),
        ("Nessun filtro", 1, None), ("Senza", 0, None),
    ]  # fmt: skip
    assert conn.execute("SELECT COUNT(*) FROM filter_bands").fetchone()[0] == 0


def test_the_header_spellings_come_back_and_the_file_wins(conn, monkeypatch):
    """Una grafia imparata torna col suo pezzo o con la riga standard; se qui dice altro, vince il
    file; la data e' quella del ripristino."""
    monkeypatch.setattr(backup, "now_iso", lambda: "2026-12-22T20:00:00.000Z")
    conn.execute(
        "INSERT INTO header_aliases(kind, header_value, standard, created_at)"
        " VALUES('filter', 'lum', 'r', 'prima')"
    )
    grafie = [
        {"kind": "camera", "header_value": "asi2600", "target_key": "ASI2600MM"},
        {"kind": "filter", "header_value": "lum", "target_key": None, "standard": "l"},
    ]
    backup.restore(conn, {"version": backup.VERSION, "header_aliases": grafie})
    righe = conn.execute(
        "SELECT kind, header_value, target_key, standard, created_at FROM header_aliases"
        " ORDER BY kind"
    )
    assert [tuple(r) for r in righe] == [
        ("camera", "asi2600", "ASI2600MM", None, "2026-12-22T20:00:00.000Z"),
        ("filter", "lum", None, "l", "prima"),
    ]


def test_no_row_id_goes_in_the_file(conn):
    """Due database con le stesse risposte danno lo stesso file: un id di riga lo cambierebbe."""
    conn.execute("INSERT INTO filters(name, passband, created_at) VALUES('Ha Antlia', 'HA', 'ora')")
    data = backup.collect(conn, this_machine=True)
    assert "id" not in data["filters"][0]


def test_a_file_with_broken_entries_is_refused_not_a_crash(client_vuoto):
    r = client_vuoto.post(
        "/api/v1/backup/import", json={"version": backup.VERSION, "sites": [{"name": "x"}]}
    )
    assert (r.status_code, r.json()["detail"]["code"]) == (422, "not_a_backup")


def test_a_solver_path_that_is_not_on_this_machine_is_not_restored(conn, tmp_path):
    """Un percorso di Windows dentro Docker fermerebbe la ricerca di ASTAP: resta fuori."""
    backup.restore(
        conn, {"version": backup.VERSION, "config": {"astap_path": "C:/nonce/astap.exe"}}
    )
    assert config.read(conn).astap_path is None
    vero = tmp_path / "astap.exe"
    vero.write_bytes(b"")
    backup.restore(conn, {"version": backup.VERSION, "config": {"astap_path": str(vero)}})
    assert config.read(conn).astap_path == str(vero)


def test_an_import_obeys_the_rules_of_the_settings_page(client_vuoto):
    """Un file scritto a mano non vale piu' della pagina: un numero fuori scala renderebbe buone
    tutte le notti, o nessuna."""
    fuori = {"version": backup.VERSION, "config": {"moon_good_pct": "500"}}
    r = client_vuoto.post("/api/v1/backup/import", json=fuori)
    assert (r.status_code, r.json()["detail"]["code"]) == (422, "not_a_backup")
    impostazioni = client_vuoto.get("/api/v1/settings").json()
    assert "500" not in json.dumps(impostazioni)


def test_an_import_with_the_moon_marginal_under_good_is_refused(client_vuoto):
    """La regola della Luna come la pagina: 'al limite' mai sotto 'buona'."""
    rovescia = {"moon_good_pct": "70", "moon_limit_pct": "50"}
    r = client_vuoto.post(
        "/api/v1/backup/import", json={"version": backup.VERSION, "config": rovescia}
    )
    assert (r.status_code, r.json()["detail"]["code"]) == (422, "not_a_backup")
    assert client_vuoto.get("/api/v1/settings").json()["values"]["moon_good_pct"] == 25


def test_an_import_brings_no_key_and_no_solver_path(client_vuoto, tmp_path):
    """Cio' che l'export non porta non entra dall'import: la chiave Meteoblue si scrive solo dopo
    la prova sull'account, e un solver dichiarato da un file scelto da altri si eseguirebbe."""
    eseguibile = tmp_path / "qualcosa.exe"
    eseguibile.write_bytes(b"")
    portato = {
        "meteoblue_key": "mai-provata",
        "sky_service_key": "x",
        "astap_path": str(eseguibile),
    }
    r = client_vuoto.post(
        "/api/v1/backup/import", json={"version": backup.VERSION, "config": portato}
    )
    assert r.status_code == 200
    conn = connect(client_vuoto.app.state.db_path)
    try:
        letto = config.read(conn)
    finally:
        conn.close()
    assert (letto.meteoblue_key, letto.sky_service_key, letto.astap_path) == (None, None, None)


def test_an_import_on_the_nas_keeps_folders_inside_the_data_root(tmp_path, db_path):
    """Una cartella che c'e' qui ma fuori dalla radice dei dati non entra; una che qui non c'e'
    torna per lo spostamento (ADR 0017); una dentro entra nella forma che l'aggiunta scriverebbe."""
    radice = tmp_path / "library"
    (radice / "M31").mkdir(parents=True)
    fuori = tmp_path / "privata"
    fuori.mkdir()
    altrove = tmp_path / "altro-computer" / "foto"
    cartella = lambda p: {"root_path": str(p), "name": p.name, "retired_at": None, "sample": []}  # noqa: E731
    app = create_app(db_path, data_root=os.path.realpath(radice))
    with TestClient(app, base_url="http://localhost") as c:
        r = c.post(
            "/api/v1/backup/import",
            json={
                "version": backup.VERSION,
                "folders": [cartella(radice / "M31"), cartella(fuori)],
            },
        )
        assert (r.status_code, r.json()["detail"]["code"]) == (422, "path_outside_data_root")
        assert c.get("/api/v1/folders").json()["total"] == 0
        r = c.post(
            "/api/v1/backup/import",
            json={
                "version": backup.VERSION,
                "folders": [cartella(radice / "M31"), cartella(altrove)],
            },
        )
        assert r.status_code == 200, r.text
        percorsi = sorted(f["root_path"] for f in c.get("/api/v1/folders").json()["items"])
    assert percorsi == sorted([os.path.realpath(radice / "M31"), str(altrove)])
