"""L'attrezzatura comune dei test: il recinto, i DB di prova, i FITS veri, il banco della pagina.

I FITS di prova si fabbricano con astropy in una cartella temporanea (mai FITS finti di sole
card ASCII: astropy non li legge). Il DB nasce dallo schema unico e da nient'altro.
"""

import functools
import hashlib
import json
import os
import shutil
import socket
import sqlite3
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest
from astropy.io import fits
from astropy.utils import iers
from fastapi import HTTPException
from fastapi.testclient import TestClient

import porta
from astrolog import astap, place, sky_maps, solar_activity, sun_pictures
from astrolog.api import scan as api_scan
from astrolog.api.app import create_app
from astrolog.catalog import bundle, load, sesame
from astrolog.db.connect import connect, create_database
from astrolog.db.transaction import transaction
from astrolog.notify import push
from astrolog.orbits import fetch as orbits_fetch
from astrolog.orbits import satellites as orbits_satellites
from astrolog.pipeline import roots
from astrolog.pipeline.scanner import Extracted, Skipped, scan_file
from astrolog.research import (
    binaries,
    campaigns,
    circulars,
    elements,
    exoplanets,
    moving,
    others,
    published,
    ranking,
    residuals,
    supernovae,
    variables,
)
from astrolog.spine import folder_move
from astrolog.weather import climate, forecast, history, meteoblue, sky
from recinto import SQL_SEEN, SuiteInRete, sql_off_style, unwatched, watch_sql

real_bundle = bundle.path  # catturato prima del recinto della suite

# Chi chiama nei test, se non lo dice, e' un dispositivo di casa: `testclient`, il valore di
# Starlette, non e' un indirizzo, e per la porta (`access.caller`) sarebbe Internet.
_client = functools.partialmethod(TestClient.__init__, client=("192.168.1.50", 50000))
TestClient.__init__ = _client  # pyright: ignore[reportAttributeAccessIssue]
watch_sql()

# astropy solo nei test (oracolo, FITS di prova): mai il download dei dati della Terra, per ogni
# test anche raccolto da solo; senza, una data futura solleva invece di usare la tabella interna.
iers.conf.auto_download = False
iers.conf.auto_max_age = None


# I moduli che scaricano, ognuno col suo `_fetch` che le prove sostituiscono. Che l'elenco sia
# completo lo tiene `test_place.test_every_module_that_downloads_is_fenced`, dai sorgenti.
SCARICANO = (
    place,
    climate,
    forecast,
    history,
    meteoblue,
    sky,
    orbits_fetch,
    orbits_satellites,
    sesame,
    binaries,
    campaigns,
    supernovae,
    others,
    published,
    residuals,
    exoplanets,
    variables,
    moving,
    ranking,
    elements,
    circulars,
    sky_maps,
    solar_activity,
    sun_pictures,
)


@pytest.fixture(autouse=True)
def sql_in_stile(request, monkeypatch):
    """Parole chiave in maiuscolo, nomi in minuscolo, chiavi di riga esatte (`recinto`): SQLite
    non distingue le maiuscole, cosi' un mutante che le cambia muore qui. Non nei `lento`, che
    misurano i tempi del programma (e mutmut non li gira)."""
    if request.node.get_closest_marker("lento"):
        unwatched(monkeypatch)
    SQL_SEEN.clear()
    yield
    fuori = {sql: sql_off_style(sql) for sql in SQL_SEEN}
    SQL_SEEN.clear()
    assert not fuori, f"SQL fuori stile: {fuori}"


def porte_di(modulo) -> list[str]:
    """Da dove esce un modulo: `_fetch` per una risposta, `_download` per un file (le orbite), o
    tutte e due (il Sole di oggi)."""
    return [p for p in ("_download", "_fetch") if hasattr(modulo, p)]


@pytest.fixture(autouse=True)
def dentro_il_recinto(monkeypatch, tmp_path):
    r"""La suite non esce di casa: **non lancia ASTAP**, **non scrive nella cartella dati vera**
    e **non apre la rete**.

    Vale per tutti i test, non per quelli del solver: e' una rotta dell'API che ha portato il
    solve dentro la suite (`run.queue` lo accoda), e li' nessuno inietta niente. Senza questo
    recinto la suite lanciava il solver installato sulla macchina di chi sviluppa -- ricerche
    cieche da 60 s di tetto -- e gli faceva scrivere in `%LOCALAPPDATA%\AstroLog`, cioe' nella
    cartella dati dell'utente. Le due ricerche tornano "niente": e' il caso "ASTAP non c'e'
    ancora", che e' anche il primo avvio vero di chiunque. **Sono due** perche' una dice il
    percorso e l'altra anche il canale, e guardano tutte e due il disco e il PATH: sostituirne una
    sola lascerebbe l'altra a leggere la macchina di chi sviluppa. Che questa riga serva lo tiene
    fermo `test_at_empty_hands_the_route_says_nothing_found` -- **su una macchina con ASTAP
    installato**, dove senza la riga diventa rosso. Su una pulita, e in CI, resta verde: quella
    meta' e' dichiarata invece che nascosta, perche' il recinto promette piu' della sua guardia."""
    monkeypatch.setenv("ASTROLOG_DATA_DIR", str(tmp_path / "dati"))
    # E nemmeno il catalogo vero: 22.080 voci per ogni `create_app` sono diciotto secondi
    # regalati alla suite, e il cancello ha un tetto. Chi lo vuole lo passa a mano
    # (`test_catalog`) o cattura la funzione vera all'import (`test_perf_catalog`).
    monkeypatch.setattr(bundle, "path", lambda: None)
    monkeypatch.setattr(astap, "find_exe", lambda *a, **k: None)
    monkeypatch.setattr(astap, "where_exe", lambda *a, **k: (None, None))
    monkeypatch.delenv(astap.ENV_EXE, raising=False)

    def boom(cmd, timeout_s):
        raise AssertionError(f"la suite ha lanciato ASTAP davvero: {cmd}")

    monkeypatch.setattr(astap, "_run", boom)
    monkeypatch.setattr(astap, "_spawn", lambda cmd: boom(cmd, None))  # astap.Launcher
    # Ne' la pipeline nuova dietro le scansioni: un thread suo che un client senza `with` non
    # ferma mai, e scrive mentre il test legge. Chi la prova cattura la funzione vera all'import.
    monkeypatch.setattr(api_scan, "_feed_behind", lambda state, folder_ids: None)

    # **E nemmeno la rete.** L'app gira su un NAS in una casa senza collegamento e su un portatile
    # in montagna: cio' che scarica non e' lento, e' rotto. Senza questo recinto un download
    # nascosto (astropy coi dati della Terra, Skyfield con un Loader) passerebbe lasciando la suite
    # verde, perche' la macchina di chi sviluppa la rete ce l'ha. Il recinto sta qui e non nel file
    # di chi l'ha introdotta:
    # chi lo mette li' protegge se stesso e lascia scoperti gli altri.
    # **Il giro di casa resta aperto, e non e' rete.** Su Windows `asyncio` sveglia il proprio
    # ciclo con una coppia di socket verso 127.0.0.1, perche' li' non esiste una pipe che il
    # selettore sappia guardare (`proactor_events._make_self_pipe` -> `socket.socketpair`).
    # Chiuderlo fermerebbe ogni prova che monta l'app.
    # **I due recinti di rete alzano un errore che non e' un `Exception`, ed e' voluto**: l'app
    # cattura qualunque guasto per dire "servizio non raggiungibile" (`net.ask_why`), e un
    # `AssertionError` ci finiva dentro -- la prova restava verde e muta. Cosi' l'attraversa.
    def niente_rete(self, indirizzo, *resto):
        dove = indirizzo[0] if isinstance(indirizzo, tuple) else indirizzo
        if dove in ("127.0.0.1", "::1"):
            return vero_connect(self, indirizzo, *resto)
        raise SuiteInRete(f"la suite ha aperto la rete davvero: {indirizzo}")

    vero_connect = socket.socket.connect
    monkeypatch.setattr(socket.socket, "connect", niente_rete)

    # **Chi scarica si ferma prima di cercare il nome del servizio**: il recinto dei socket
    # ferma la connessione, ma la risoluzione del nome esce lo stesso. Chi collauda lo
    # scaricamento vero lo rimette da se', con `urlopen` finto (`test_place.py`).
    def niente_scaricamento(url, *resto, **chiavi):
        raise SuiteInRete(f"la suite ha chiamato la rete: {url}")

    for modulo in SCARICANO:
        for uscita in porte_di(modulo):
            monkeypatch.setattr(modulo, uscita, niente_scaricamento)
    monkeypatch.setattr(push, "_fetch", niente_scaricamento)  # le notifiche: non chiedono, mandano
    # Il freno di una ricerca al secondo non rallenta la suite: chi lo prova lo rimette.
    monkeypatch.setattr(place, "SEARCH_MIN_INTERVAL_S", 0)
    monkeypatch.setattr(place, "_last_search", 0.0)


_ROOT_FRAMES_WRONG = (
    "SELECT r.root_id, r.frames, (SELECT COUNT(*) FROM pipeline_files p WHERE p.root_id = r.root_id"
    "  AND p.state = 'present' AND p.frame_id IN (SELECT id FROM frames)) AS counted"
    " FROM root_frames r WHERE frames <> counted"
)


_RIG_FRAMES_WRONG = (
    "SELECT r.id, h.frames, (SELECT COUNT(*) FROM frames f WHERE f.rig_id = r.id) AS counted"
    " FROM rigs r LEFT JOIN rig_frames h ON h.rig_id = r.id WHERE h.frames IS NOT counted"
)


_PROOFS_COUNTED = (
    "SELECT object_id, local_night, rig_id, COUNT(*),"
    " COALESCE(SUM(CAST(round(exposure_s * 1e6) AS INTEGER)), 0), COUNT(*) - COUNT(exposure_s)"
    " FROM frames WHERE object_id IS NOT NULL AND copy_of IS NULL AND set_aside IS NULL"
    " GROUP BY object_id, local_night, rig_id"
)
_PROOFS_WRITTEN = "SELECT object_id, night, rig_id, frames, exposure_us, untimed FROM object_proofs"
# nei due versi: una riga che manca e una in piu' sono due errori diversi
_OBJECT_PROOFS_WRONG = (
    f"{_PROOFS_COUNTED} EXCEPT {_PROOFS_WRITTEN}",
    f"{_PROOFS_WRITTEN} EXCEPT {_PROOFS_COUNTED}",
)


def _root_frames_hold(path):
    """`root_frames`, `rig_frames` e `object_proofs` li tengono i trigger: a fine test valgono
    il conto dalle tabelle vere (#16)."""
    if not path.exists():
        return
    conn = connect(path)
    try:
        wrong = conn.execute(_ROOT_FRAMES_WRONG).fetchall()
        rigs_wrong = conn.execute(_RIG_FRAMES_WRONG).fetchall()
        proofs_wrong = [r for sql in _OBJECT_PROOFS_WRONG for r in conn.execute(sql)]
    except sqlite3.DatabaseError:
        return  # chi rompe il file apposta
    finally:
        conn.close()
    assert not wrong, f"root_frames diverge dal conto: {[tuple(r) for r in wrong]}"
    assert not rigs_wrong, f"rig_frames diverge dal conto: {[tuple(r) for r in rigs_wrong]}"
    assert not proofs_wrong, f"object_proofs diverge: {[tuple(r) for r in proofs_wrong]}"


@pytest.fixture
def db_path(tmp_path):
    path = tmp_path / "astrolog.db"
    create_database(path)
    yield path
    _root_frames_hold(path)


@pytest.fixture(scope="session")
def _catalog_template(tmp_path_factory):
    """Un DB col catalogo vero dentro, costruito **una volta** per tutta la suite.

    Le 22.080 voci costano 0,27 s a caricarle, e a chiederle sono decine di test: ricaricarle
    per ognuno vuol dire una dozzina di secondi su un cancello che ne ha sessanta in tutto
    (misurato: la suite passa da 53 a 35 secondi). I test non se lo passano, lo **copiano**
    (`db_path_col_catalogo`): qui si scrive, e due test che si passassero le righe scritte non
    sarebbero piu' due test."""
    path = tmp_path_factory.mktemp("catalogo") / "modello.db"
    create_database(path)
    conn = connect(path)
    try:
        assert load.load_catalog(conn, real_bundle()) > 20000
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")  # tutto nel .db: e' un file che si copia
    finally:
        conn.close()
    return path


@pytest.fixture
def db_path_col_catalogo(tmp_path, _catalog_template):
    """Un DB tutto suo col catalogo gia' dentro: una copia di file, non un caricamento."""
    # un nome diverso da quello di `db_path`: chiederli tutti e due nello stesso test farebbe
    # esplodere `create_database` su un file che c'e' gia', e l'errore non direbbe perche'
    path = tmp_path / "astrolog_col_catalogo.db"
    shutil.copy(_catalog_template, path)
    yield path
    _root_frames_hold(path)


@pytest.fixture
def archivio(db_path_col_catalogo):
    """Un DB col catalogo vero dentro. La connessione e' di funzione e il DB e' una copia sua:
    qui si SCRIVE, e due test che si passassero le righe scritte non sarebbero piu' due test."""
    conn = connect(db_path_col_catalogo)
    yield conn
    conn.close()


@pytest.fixture
def conn(db_path):
    c = connect(db_path)
    yield c
    c.close()


def populate(db_path, root):
    """Scansiona, normalizza e identifica fuori dall'app: la pagina si guarda su un archivio
    gia' fatto. Chi vuole anche il catalogo parte da `db_path_col_catalogo`."""
    conn = connect(db_path)
    try:
        porta.fill(conn, add_folder(conn, root), porta.Upto.IDENTIFIED)
    finally:
        conn.close()


@pytest.fixture
def client_vuoto(db_path):
    """L'app a mani vuote: database nuovo, nessuna cartella, nessun frame. E' il primo avvio
    vero di chiunque."""
    with TestClient(create_app(db_path), base_url="http://localhost") as c:
        yield c


def rete_giu(monkeypatch):
    """Da qui in poi nessun servizio risponde: e' il caso del sito buio senza rete. Una funzione e
    non solo una fixture perche' c'e' chi la stacca a meta' prova."""

    def down(url, *resto, **chiavi):
        raise TimeoutError("rete assente")

    for modulo in SCARICANO:
        for uscita in porte_di(modulo):
            monkeypatch.setattr(modulo, uscita, down)


@pytest.fixture
def offline(monkeypatch):
    rete_giu(monkeypatch)


@pytest.fixture
def client(db_path, tmp_path):
    # l'import sta qui dentro perche' `synthetic` importa `write_fits` da questo file: in testa
    # sarebbe un giro chiuso, e nessuno dei due modulo si caricherebbe
    from synthetic import build_archive

    build_archive(tmp_path / "lib")
    populate(db_path, tmp_path / "lib")
    with TestClient(create_app(db_path), base_url="http://localhost") as c:
        yield c


def rows(conn, sql, args=()):
    return [dict(r) for r in conn.execute(sql, args)]


# Cio' che un attacco scriverebbe al posto di una chiave: lo usa chi prova che un valore
# arrivato da fuori non diventa mai un pezzo di SQL. Sta qui e non nei due file di prova
# perche' la marca che lo dichiara voluto vale sulla riga, e due righe sono due case.
ORDINE_OSTILE = "o.id; DROP TABLE objects"  # ddl-ok: input ostile, non SQL nostro


def one(conn, sql, args=()):
    r = conn.execute(sql, args).fetchone()
    return None if r is None else r[0]


def frame_by_file(conn, name):
    return conn.execute(
        "SELECT f.* FROM frames f JOIN pipeline_files p ON p.frame_id = f.id"
        " WHERE p.rel_path LIKE ?",
        (f"%{name}",),
    ).fetchone()


def scan_of(conn, root_id):
    """Una ricevuta della nuova per la radice, la prima: i file di prova la citano."""
    row = conn.execute(
        "SELECT id FROM pipeline_scans WHERE root_id = ? ORDER BY id LIMIT 1", (root_id,)
    ).fetchone()
    if row is not None:
        return row[0]
    return conn.execute(
        "INSERT INTO pipeline_scans (root_id, scanned_at, reachable, volume_changed, new,"
        " changed, reread, unchanged, gone, skipped, unknown_keys, unknown_more, finished)"
        " VALUES (?, 'ora', 0, 0, 0, 0, 0, 0, 0, '{}', '{}', 0, 1)",
        (root_id,),
    ).lastrowid


_folders = iter(range(100_000))


def folder_read(conn, ended_at="2026-10-01T12:00:00Z", *, gesture=1, still_open=False):
    """Una cartella nuova letta dal gesto dell'utente: ricevuta chiusa ok a `ended_at`, o ancora
    aperta. Il primo gesto chiuso cosi' e' la prima lettura (`project_offers`)."""
    path = f"C:/lettura-{next(_folders)}"
    root = conn.execute(
        "INSERT INTO pipeline_roots (path, written_key, real_key, ancestors, created_at)"
        " VALUES (?, ?, ?, '[]', 'ora')",
        (path, path, path),
    ).lastrowid
    conn.execute(
        "INSERT INTO pipeline_scans (root_id, gesture, scanned_at, reachable, volume_changed, new,"
        " changed, reread, unchanged, gone, skipped, unknown_keys, unknown_more, finished,"
        " ended_at, status) VALUES (?, ?, 'ora', 0, 0, 0, 0, 0, 0, 0, '{}', '{}', 0, 1, ?, ?)",
        (root, gesture, None if still_open else ended_at, None if still_open else "ok"),
    )
    return root


def receipts(conn, where="1", args=()):
    """Le ricevute dell'utente (gesture non NULL), dalla piu' vecchia; `where` le sceglie."""
    return conn.execute(
        "SELECT * FROM pipeline_scans WHERE gesture IS NOT NULL"  # noqa: S608
        f" AND ({where}) ORDER BY id",
        args,
    ).fetchall()


def insert_frame(conn, fingerprint, *, created_at="ora", **columns):
    """Un frame scritto a mano con la sua posa, come la scansione: prima `pipeline_frames` con
    l'impronta, poi la riga di `frames` allo stesso id. Light se non si dice."""
    frame_id = conn.execute(
        "INSERT INTO pipeline_frames (id, fingerprint, created_at) VALUES (?, ?, ?)",
        (columns.pop("id", None), fingerprint, created_at),
    ).lastrowid
    row = {"id": frame_id, "image_type": "light", "created_at": created_at, **columns}
    conn.execute(
        f"INSERT INTO frames ({', '.join(row)}) VALUES ({', '.join('?' * len(row))})",  # noqa: S608
        tuple(row.values()),
    )
    return frame_id


def put_file(conn, frame_id, root_id, rel_path):
    """Il file di un frame in una cartella, presente, come lo scrive la scansione: un file diverso
    allo stesso percorso prende il posto."""
    scan = scan_of(conn, root_id)
    return conn.execute(
        "INSERT INTO pipeline_files (root_id, rel_path, size, mtime_ns, state, seen_scan_id,"
        " frame_id, arrived_scan_id) VALUES (?, ?, 1, 1000000000, 'present', ?, ?, ?)"
        " ON CONFLICT (root_id, rel_path) WHERE state = 'present'"
        " DO UPDATE SET frame_id = excluded.frame_id",
        (root_id, rel_path, scan, frame_id, scan),
    ).lastrowid


def file_present(conn, root_id, rel_path, present):
    """Il file sparito o ritrovato, come lo segna la scansione: l'ultimo a quel percorso."""
    conn.execute(
        "UPDATE pipeline_files SET state = ?, gone_scan_id = ? WHERE id = (SELECT MAX(id)"
        " FROM pipeline_files WHERE root_id = ? AND rel_path = ?)",
        (
            "present" if present else "gone",
            None if present else scan_of(conn, root_id),
            root_id,
            rel_path,
        ),
    )


def files_gone(conn, where="1", args=()):
    """I file presenti che `where` sceglie, spariti come li segna la scansione."""
    conn.execute(
        "UPDATE pipeline_files SET state = 'gone', gone_scan_id = seen_scan_id"  # noqa: S608
        f" WHERE state = 'present' AND ({where})",
        args,
    )


def best_of(times, run):
    """Seconds of the best of `times` runs of `run`; skipped among other processes, where a
    timing measures the load and not the code."""
    if os.environ.get("PYTEST_XDIST_WORKER"):
        pytest.skip("una misura di tempo gira da sola, non sotto -n")
    return min(run() for _ in range(times))


def scan(conn, root):
    return porta.fill(conn, add_folder(conn, root), porta.Upto.SCANNED)


def run_normalize(conn):
    return porta.fill(conn, None, porta.Upto.NORMALIZED)


@pytest.fixture
def archive(conn, tmp_path):
    """L'archivio sintetico, scansionato e normalizzato: la ricevuta di `normalize`.

    Sta qui e non in un file di test perche' lo chiedono in due -- le prove dello stadio e
    quelle dell'attrezzatura -- e copiarlo vorrebbe dire due banchi che possono divergere."""
    from synthetic import build_archive

    build_archive(tmp_path / "lib")
    return porta.fill(conn, add_folder(conn, tmp_path / "lib"), porta.Upto.NORMALIZED)


def review(client):
    r = client.get("/api/v1/review")
    assert r.status_code == 200, r.text
    return r.json()


def to_confirm_without(pagina, sezione):
    """Quanto conta la pagina di Da confermare tolta una sezione, ricomposto dai suoi campi: e' un
    oracolo scritto dalla pagina, non dal codice che conta, e un numero a memoria invecchierebbe."""
    gruppi = ("typeless", "undated", "mosaics")
    conti = {
        "lookalikes": len(pagina["lookalikes"]),
        "filters": len(pagina["filters"]),
        # a group, or a doubt, counts until answered (ADR 0014, S4)
        "objects": sum(
            1
            for o in pagina["objects"]
            if o["answer"] is None and (o["group"] is not None or o["confidence"] == "low")
        ),
        "unclear": sum(1 for p in pagina["unclear"] if p["site"] is None),
        "gear": sum(1 for g in pagina["gear"] if not g["complete"]),
        **{g: sum(1 for r in pagina[g] if r["answer"] is None) for g in gruppi},
    }
    assert sezione in conti, sezione
    return sum(n for nome, n in conti.items() if nome != sezione)


def unnamed_cards(pagina):
    """The cards of frames with no name and no sky: those with a `group`."""
    return [o for o in pagina["objects"] if o["group"] is not None]


def apply(client, **body):
    r = client.post("/api/v1/review/apply", json=body)
    assert r.status_code == 200, r.text
    client.app.state.board.join(10.0)
    return r.json()


def by_name(items, name):
    return next(i for i in items if i["name"] == name)


def settled(client, limit=100):
    """Gli oggetti gia' visti, che la pagina non elenca: tutti, pagina dopo pagina."""
    out, offset = [], 0
    while True:
        r = client.get(f"/api/v1/review/objects/settled?limit={limit}&offset={offset}")
        assert r.status_code == 200, r.text
        corpo = r.json()
        out += corpo["items"]
        offset += limit
        if offset >= corpo["total"]:
            return out


def all_objects(client):
    """Tutti gli oggetti come Da confermare li mostra: quelli in pagina e i gia' visti."""
    return review(client)["objects"] + settled(client)


def gear(client):
    r = client.get("/api/v1/gear")
    assert r.status_code == 200, r.text
    return r.json()


def correct(client, instrument_id, **body):
    """La scheda di uno strumento corretta dall'Attrezzatura: e' li' che si scrive, non piu' in Da
    confermare."""
    r = client.patch(f"/api/v1/gear/instruments/{instrument_id}", json=body)
    client.app.state.board.join(10.0)
    return r


def senza_soggetti(gruppo):
    """Un gruppo di Da confermare senza cio' che il cielo ha trovato: chi prova la domanda lo
    confronta cosi', e i soggetti hanno le loro prove (`test_review_subjects.py`)."""
    return {k: v for k, v in gruppo.items() if k != "subjects"}


def da_rivedere(client):
    """Quanti frame l'ultima normalizzazione ha lasciato da rivedere: e' il numero che dice se un
    frame e' a posto o se gli manca ancora qualcosa, e senza guardarlo un filtro dato male e un
    filtro dato bene si assomigliano troppo."""
    stadi = client.app.state.board.snapshot().stages
    return next(s for s in stadi if s.name == "normalize").tally["to_review"]


@pytest.fixture
def client_banco(db_path_col_catalogo):
    """Il banco misto, tre oggetti scelti uno per uno: un oggetto **sicuro** col suo cielo
    (M 31), uno **dubbio** col cielo (l'header dice M 45, il cielo dice M 31), e -- perche' il
    secondo trovera' la sigla e il nome comune di M 45 gia' presi da un orfano -- un oggetto di
    catalogo **senza nomi propri**, che e' il caso in cui il nome si legge dal catalogo."""
    from identify_bench import M31, occupante, posa

    conn = connect(db_path_col_catalogo)
    try:
        occupante(conn, 9, ["M 45", "Pleiades"])
        posa(conn, obj="M 31", cielo=M31, hash_="sicuro")
        posa(conn, obj="M 45", cielo=M31, hash_="dubbio")
        porta.identify(conn)
        conn.commit()
    finally:
        conn.close()
    with TestClient(create_app(db_path_col_catalogo), base_url="http://localhost") as c:
        yield c


def db(client):
    return connect(client.app.state.db_path)


@dataclass
class ScanReply:
    """What the folder route answered: status and body, as `TestClient` gives them."""

    status_code: int
    body: dict[str, Any]

    def json(self) -> dict[str, Any]:
        return self.body

    @property
    def text(self) -> str:
        return json.dumps(self.body)


def scan_folder(client: TestClient, folder_id: int) -> ScanReply:
    """One folder scanned through the app's own door (`start_scan`): 202 with the
    `run_id`, or the error with its `detail` as FastAPI gives it."""
    conn = connect(client.app.state.db_path)
    try:
        run_id = api_scan.start_scan(client.app.state, conn, folder_id)
    except HTTPException as e:
        return ScanReply(e.status_code, {"detail": e.detail})
    finally:
        conn.close()
    return ScanReply(202, {"run_id": run_id, "folder_id": folder_id})


NINA = "N.I.N.A. 3.1.2.9001 (x64)"


def write_fits(path, header=None, shape=(3, 4), dtype=np.int16, age_s=600):
    """Scrive un FITS REALE con le card date (astropy aggiunge SIMPLE/BITPIX/NAXIS*), con
    un mtime di `age_s` secondi fa: un file appena scritto la scansione lo salta apposta.
    I pixel sono rumore deterministico seminato dal percorso: ogni file scritto e' un frame
    a se'; una copia e' una copia perche' ha gli stessi byte (`shutil.copy`), come nel vero."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    h = fits.Header()
    header = dict(header or {})
    if not {"SWCREATE", "CREATOR"} & header.keys():  # the app reads N.I.N.A. and ASIAIR only
        header["SWCREATE"] = NINA  # (ADR 0029): a file that says no program is N.I.N.A.'s
    for k, v in header.items():
        if v is not None:
            h[k] = v
    seed = int(hashlib.sha256(str(path).encode()).hexdigest()[:8], 16)
    data = np.random.default_rng(seed).integers(0, 1000, size=shape).astype(dtype)
    fits.PrimaryHDU(data=data, header=h).writeto(path, overwrite=True)
    settle(path, age_s)
    return str(path)


def write_light(path, obj="M 31", filt="Ha", date="2024-05-17T21:00:00", **extra):
    """Un frame light minimo ma completo: tipo, oggetto, filtro, esposizione, data."""
    header = {
        "IMAGETYP": "LIGHT",
        "OBJECT": obj,
        "FILTER": filt,
        "EXPTIME": 300.0,
        "DATE-OBS": date,
        **extra,
    }
    return write_fits(path, header, shape=(8, 8))


def settle(path, age_s=600):
    """Il file risulta scritto `age_s` secondi fa: la scansione salta i file freschi."""
    past = time.time() - age_s
    os.utime(path, (past, past))


def _key(root):
    """Chiave dal testo, in minuscolo dove il disco ignora le maiuscole, come le scrive l'app."""
    key = os.path.normcase(os.path.normpath(str(root)))
    return key.casefold() if roots.ignores_case(key) else key


def add_folder(conn, root):
    """Una cartella registrata nel DB di prova, percorso com'e' scritto (anche finto, 'D:/Astro'
    su Linux), chiavi dal testo; torna il suo id. La porta vera e' POST /folders."""
    key = _key(root)
    return conn.execute(
        "INSERT INTO pipeline_roots (path, written_key, real_key, ancestors, created_at)"
        " VALUES (?, ?, ?, '[]', 'now')",
        (str(root), key, key),
    ).lastrowid


def absorb_folder(conn, outer_id):
    """La sostituzione come la fa POST /folders: la radice prende i file, poi le cartelle senza
    tipo si riscrivono."""
    with transaction(conn):
        roots.absorb(conn, outer_id, "ora")
        folder_move.absorb(conn)


def move_folder(conn, folder_id, new_root):
    """Lo spostamento come lo fa POST /folders/{id}/move, percorso com'e' scritto (anche finto):
    prima la riga della radice, poi le risposte che la seguono."""
    old = conn.execute("SELECT path FROM pipeline_roots WHERE id = ?", (folder_id,)).fetchone()[0]
    key = _key(new_root)
    with transaction(conn):
        conn.execute(
            "UPDATE pipeline_roots SET path = ?, written_key = ?, real_key = ? WHERE id = ?",
            (str(new_root), key, key, folder_id),
        )
        folder_move.follow_answers(conn, folder_id, old)


def sky_solved(
    conn,
    frame_id,
    ra=202.47,
    dec=47.2,
    *,
    scale=1.0,
    rotation=0.0,
    width=1.0,
    height=0.7,
    focal=None,
):
    """Cio' che la pipeline scrive di un frame risolto, senza lanciare ASTAP (`pipeline/solve.py`):
    una riga `solved` di `pipeline_solutions`. Scritta di nuovo, la sostituisce."""
    conn.execute(
        "INSERT INTO pipeline_solutions (frame_id, outcome, ra_deg, dec_deg, scale_arcsec_px,"
        " rotation_deg, width_deg, height_deg, measured_focal_mm, tried_at)"
        " VALUES (?, 'solved', ?, ?, ?, ?, ?, ?, ?, '2026-03-15T00:00:00Z')"
        " ON CONFLICT (frame_id) DO UPDATE SET outcome = 'solved', ra_deg = excluded.ra_deg,"
        " dec_deg = excluded.dec_deg, scale_arcsec_px = excluded.scale_arcsec_px,"
        " rotation_deg = excluded.rotation_deg, width_deg = excluded.width_deg,"
        " height_deg = excluded.height_deg, measured_focal_mm = excluded.measured_focal_mm",
        (frame_id, ra, dec, scale, rotation, width, height, focal),
    )


def sky_tried(conn, frame_id, outcome="no_solution"):
    """Un frame che la pipeline ha provato senza trovargli il cielo."""
    conn.execute(
        "INSERT INTO pipeline_solutions (frame_id, outcome, tried_at)"
        " VALUES (?, ?, '2026-03-15T00:00:00Z')",
        (frame_id, outcome),
    )


def wait_until(pred, timeout=30.0):
    """Aspetta che `pred()` sia vero, senza dormire piu' del necessario. Il tetto e' largo perche'
    costa solo quando il test fallisce, e la CI Windows in parallelo e' lenta."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        if pred():
            return True
        time.sleep(0.01)
    return False


def blocking_reader(real, gate, seen, at=2):
    """Una lettura (`pipeline.scan.scan_file`) che alla numero `at` aspetta `gate`: cosi' un test
    puo' fermare la scansione in un punto noto."""

    def read(path, *rest):
        seen.append(path)
        if len(seen) == at:
            gate.wait(10.0)
        return real(path, *rest)

    return read


def unreadable_dir(monkeypatch, module, folder):
    """Fa fallire `os.scandir` su `folder` dentro `module` (permessi negati, mount caduto)."""
    real = os.scandir

    def fake(p):
        if os.path.normpath(str(p)) == os.path.normpath(str(folder)):
            raise OSError("permessi negati (mock)")
        return real(p)

    monkeypatch.setattr(module.os, "scandir", fake)


def breaking_dir(monkeypatch, module, folder):
    """`folder` si apre, da' la prima voce e poi cade (NAS perso, Windows errore 64)."""
    real = os.scandir

    class Breaks(ScanFinta):
        def __iter__(self):
            yield self[0]
            raise OSError(64, "The specified network name is no longer available")

    def fake(p):
        with real(p) as entries:
            listed = list(entries)
        breaking = os.path.normpath(str(p)) == os.path.normpath(str(folder))
        return Breaks(listed) if breaking else ScanFinta(listed)

    monkeypatch.setattr(module.os, "scandir", fake)


class ScanFinta(list):
    """Cio' che `os.scandir` restituisce: un iteratore che si CHIUDE, come gestore di contesto e
    con `close()`. Serve ai test che fingono una voce -- un collegamento, una cartella nascosta,
    un file solo online -- perche' una lista non basta."""

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def close(self):
        pass


class VoceFinta:
    """Una voce d'elenco finta: un file normale, se non si dice altro. I test la specializzano
    per fingere cio' che il sistema dice di una voce, senza toccare il disco."""

    name = ""

    def is_dir(self, follow_symlinks=True) -> bool:
        return False

    def is_symlink(self) -> bool:
        return False

    def is_junction(self) -> bool:
        return False


class VoceAvvolta(VoceFinta):
    """Una voce vera con qualcosa di finto sopra: tutto cio' che non si finge lo dice lei."""

    def __init__(self, vera):
        self._vera, self.name = vera, vera.name

    def is_dir(self, follow_symlinks=True):
        return self._vera.is_dir(follow_symlinks=follow_symlinks)

    def is_symlink(self):
        return self._vera.is_symlink()

    def is_junction(self):
        return self._vera.is_junction()

    def stat(self, follow_symlinks=True):
        return self._vera.stat(follow_symlinks=follow_symlinks)


class CartellaLegata(VoceAvvolta):
    """Una sottocartella raggiunta da un collegamento (`junction=False`) o da una giunzione di
    Windows, come la vede `os.scandir` (i dettagli in `pipeline/walk._kind`)."""

    def __init__(self, vera, junction):
        super().__init__(vera)
        self._junction = junction

    def is_dir(self, follow_symlinks=True):
        return self._junction or follow_symlinks

    def is_symlink(self):
        return not self._junction

    def is_junction(self):
        return self._junction


def online_only(monkeypatch, *paths):
    """I file `paths` risultano "solo online" quando il walk elenca la loro cartella: il segno
    arriva con l'elenco, come su un disco vero. Si finge Windows, cosi' il test gira uguale su
    tutti e tre i sistemi; il resto della cartella resta com'e'."""
    from astrolog.pipeline import walk

    monkeypatch.setattr(walk, "PLATFORM", "win32")
    # `realpath` da tutte e due le parti: chi elenca puo' avere il percorso gia' risolto (la sonda
    # di Aggiungi cartella lo fa), e su Windows un nome breve non combacerebbe col suo nome lungo
    segnati = {os.path.normcase(os.path.realpath(str(p))) for p in paths}

    class _SoloOnline(VoceAvvolta):
        def stat(self, follow_symlinks=True):
            return SimpleNamespace(
                st_file_attributes=walk.FILE_ATTRIBUTE_RECALL_ON_DATA_ACCESS, st_flags=0
            )

    def change(cartella, voce):
        percorso = os.path.normcase(os.path.realpath(os.path.join(cartella, voce.name)))
        return _SoloOnline(voce) if percorso in segnati else voce

    fake_entries(monkeypatch, change)


def fake_entries(monkeypatch, change):
    """Ogni voce che il walk elenca passa da `change(cartella, voce)`, che la restituisce com'e'
    o finta: il modo di fingere cio' che il sistema dice di un file senza toccare il disco. Vale
    per ogni walk, vecchio e nuovo: si finge `os.scandir` stesso."""
    real = os.scandir

    def fake(p):
        with real(p) as vere:
            return ScanFinta(change(str(p), v) for v in vere)

    monkeypatch.setattr(os, "scandir", fake)


@pytest.fixture
def make_fits(tmp_path):
    def _make(name, header=None, **kw):
        return write_fits(tmp_path / name, header, **kw)

    return _make


# New pipeline tests: scan times, real headers, folder links, a N.I.N.A. light.
NOW = "2026-10-22T20:00:00+00:00"
LATER = "2026-10-23T20:00:00+00:00"
THEN = "2026-10-24T20:00:00+00:00"
HEADER_CORPUS = Path(__file__).with_name("header")


def corpus_lines(name: str) -> list[str]:
    """Card lines of real header in `tests/header/`, no blanks nor `#` notes."""
    lines = (HEADER_CORPUS / name).read_text(encoding="utf-8").splitlines()
    return [line for line in lines if line.strip() and not line.startswith("#")]


def fits_bytes(lines: list[str], end: bool = True) -> bytes:
    """Lines to 80-char cards, END, blanks to whole 2880 block; no pixels."""
    head = "".join(line.ljust(80)[:80] for line in lines)
    if end:
        head += "END".ljust(80)
    return (head + " " * (-len(head) % 2880)).encode("latin-1")


def scan_whole(path: Path) -> Extracted | Skipped:
    """scan_file with file's size as scan stats it."""
    return scan_file(path, path.stat().st_size)


def folder_link(target: str | os.PathLike[str], link: str | os.PathLike[str]) -> None:
    """Folder link: junction on Windows (no privilege needed), symlink elsewhere."""
    if sys.platform == "win32":
        import _winapi

        _winapi.CreateJunction(str(target), str(link))
    else:
        os.symlink(target, link, target_is_directory=True)


def nina_light(path: Path, seed: int, extra: tuple[str, ...] = (), imagetyp: str = "LIGHT") -> Path:
    """Small N.I.N.A. light with own pixels: `seed` makes different frame, `extra` cards
    different header on same frame. First card wins: other type via `imagetyp`."""
    lines = [
        "SIMPLE  =                    T",
        "BITPIX  =                   16",
        "NAXIS   =                    2",
        "NAXIS1  =                   16",
        "NAXIS2  =                   16",
        f"IMAGETYP= '{imagetyp}'",
        "SWCREATE= 'N.I.N.A. 3.2.0.9001 (x64)'",
        *extra,
    ]
    data = bytes((seed + i) % 256 for i in range(512))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(fits_bytes(lines) + data + b"\0" * (2880 - 512))
    settle(path)  # the app's scan waits for young files
    return path
