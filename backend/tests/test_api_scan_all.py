"""Leggere TUTTE le cartelle con un gesto solo: e' cio' che fa il pulsante in barra.

La scansione di una cartella sola sta in `test_api_scan.py`, con la sua meccanica (lock,
ricevuta, verbo del pulsante). Qui c'e' quello che cambia quando le cartelle sono piu' d'una:
una corsa sola, una ricevuta per cartella, e cio' che non si e' potuto leggere detto invece
che taciuto.
"""

import contextlib
import shutil
import threading
import time
from unittest import mock

import pytest
from fastapi.testclient import TestClient

from astrolog.api import pipeline
from astrolog.api import scan as scan_api
from astrolog.api.app import create_app
from astrolog.clock import now_iso
from astrolog.db.connect import connect
from astrolog.pipeline import reading
from astrolog.pipeline import scan as pipeline_scan
from astrolog.pipeline.board import Stage, WorkerBusyError
from astrolog.pipeline.changes import open_receipt
from astrolog.pipeline.receipts import COUNTS, ScanStatus, finish_run
from astrolog.spine import chain
from astrolog.spine.stages import mark_pending
from conftest import add_folder, insert_frame, receipts, settle, wait_until, write_light


@contextlib.contextmanager
def _being_read(client, *folder_ids):
    """Folders a user's scan holds on Behind's thread (`Behind.scanning`), as while it reads."""
    behind = client.app.state.behind
    with behind._lock:
        behind._scanning.update(folder_ids)
    try:
        yield
    finally:
        with behind._lock:
            behind._scanning.difference_update(folder_ids)


@pytest.fixture
def app(db_path, tmp_path):
    """Due cartelle vere, tre frame in una e due nell'altra: i conti si distinguono."""
    prima, seconda = tmp_path / "prima", tmp_path / "seconda"
    for i in range(3):
        write_light(prima / f"a{i}.fits", obj=f"M {i + 1}")
    for i in range(2):
        write_light(seconda / f"b{i}.fits", obj=f"NGC {i + 1}")
    with TestClient(create_app(db_path), base_url="http://localhost") as c:
        uno = c.post("/api/v1/folders", json={"root_path": str(prima)}).json()["id"]
        due = c.post("/api/v1/folders", json={"root_path": str(seconda)}).json()["id"]
        yield c, uno, due


def _rows(client):
    """Le ricevute dell'utente, una per cartella di ogni gesto (`pipeline_scans`)."""
    with connect(client.app.state.db_path) as conn:
        return [dict(r) for r in receipts(conn)]


def scan_all(client):
    """Il gesto della barra. Asserisce il 202: un helper che accettasse anche il rifiuto
    lascerebbe passare in silenzio i test che dopo guardano l'archivio."""
    r = client.post("/api/v1/scan")
    assert r.status_code == 202, r.text
    return r


def status(client):
    return client.get("/api/v1/pipeline/status").json()


def test_one_gesture_reads_every_folder(app):
    """Il pulsante in barra non chiede QUALE cartella: le legge tutte. Una corsa sola -- il
    worker ne accetta una per volta -- con una ricevuta per cartella, perche' una ricevuta e'
    il racconto di una cartella e i suoi numeri non si sommano con quelli di un'altra."""
    client, uno, due = app
    r = scan_all(client)
    assert r.status_code == 202
    avviate = {c["folder_id"]: c["run_id"] for c in r.json()["started"]}
    assert set(avviate) == {uno, due}, "una cartella non e' stata letta"
    assert len(set(avviate.values())) == 2, "due cartelle, due ricevute"

    client.app.state.board.join(30.0)
    ricevute = _rows(client)
    per_cartella = {r["root_id"]: r for r in ricevute}
    assert per_cartella[uno]["found"] == 3
    assert per_cartella[due]["found"] == 2
    assert all(r["status"] == "ok" for r in ricevute)
    # lo stato segue la cartella che si legge: a corsa finita, l'ultima
    assert client.app.state.last_scan == (due, avviate[due])


def test_the_path_of_a_folder_that_is_not_there_is_not_known(conn):
    """Lo stato chiede il percorso di una cartella che non c'e': non lo sa, non si rompe."""
    assert pipeline._folder_path(conn, 999) is None
    assert pipeline._folder_path(conn, add_folder(conn, "D:/Astro")) == "D:/Astro"


def test_the_frames_of_every_folder_are_in_the_archive(app):
    """La prova che conta per chi usa l'app: dopo un gesto solo, i frame di **tutte** le
    cartelle sono dentro l'archivio. Guardare le ricevute non basta -- direbbero che la scansione
    e' partita, non che l'archivio e' cresciuto.

    Si contano i **frame** e non gli oggetti: un oggetto nasce due stadi piu' a valle, e nella
    suite il solver non parte (il recinto di `conftest.py` e' il caso "ASTAP non c'e' ancora",
    che e' anche il primo avvio di chiunque). Contare gli oggetti farebbe fallire questa prova
    per una ragione che non c'entra niente con le due cartelle."""
    client, uno, due = app
    scan_all(client)
    client.app.state.board.join(30.0)
    assert wait_until(lambda: status(client)["worker"]["state"] != "running")

    per_cartella = _frames_per_folder(client)
    assert per_cartella == {uno: 3, due: 2}, "un gesto, e i frame di tutte e due le cartelle"


def test_the_stage_numbers_are_the_sum_of_the_folders(app):
    """La riga dello stadio a schermo e' **una**, e i suoi numeri sono la somma delle cartelle:
    3 + 2 = 5 trovati. Si sommano solo i conteggi veri (`pipeline/receipts.COUNTS`): sommare ogni
    intero prenderebbe anche `done`, che in Python **e'** un intero, e lo stadio direbbe di
    aver finito due volte invece di aver finito."""
    client, _, _ = app
    scan_all(client)
    client.app.state.board.join(30.0)

    stadio = next(
        s
        for s in client.get("/api/v1/pipeline/status").json()["worker"]["stages"]
        if s["name"] == "scan"
    )
    assert stadio["tally"]["found"] == 5 and stadio["tally"]["new"] == 5


def test_the_last_scan_says_when_how_many_new_and_how_many_not_read(app, db_path):
    """Il menu dell'ingranaggio (Telaio v76): «ultima scansione oggi, 07:12 · 214 file nuovi,
    nessun problema». Sono i conti del **gesto** intero, non dell'ultima cartella; il gesto dopo
    conta solo i suoi; e restano dopo un riavvio, perche' stanno nelle ricevute."""
    client, _, _ = app
    assert status(client)["last_scan"] is None

    scan_all(client)
    client.app.state.board.join(30.0)
    assert wait_until(lambda: status(client)["last_scan"] is not None)
    primo = status(client)["last_scan"]
    assert (primo["new"], primo["not_read"]) == (5, 0)
    ricevute = _rows(client)
    assert primo["ended_at"] == max(r["ended_at"] for r in ricevute)

    scan_all(client)
    client.app.state.board.join(30.0)
    assert wait_until(lambda: status(client)["last_scan"]["ended_at"] != primo["ended_at"])
    assert status(client)["last_scan"]["new"] == 0

    with TestClient(create_app(db_path), base_url="http://localhost") as dopo:
        assert status(dopo)["last_scan"]["new"] == 0


def test_the_last_scan_receipt_sums_the_gesture_and_says_each_folder(app, tmp_path):
    """La ricevuta dell'ultima scansione (Menu v139): i totali del gesto e una riga per cartella,
    nell'ordine in cui il gesto le ha lette; una cartella ritirata dopo lo dice. Un file uguale a
    uno gia' letto e' un duplicato, non un frame nuovo."""
    client, uno, due = app
    shutil.copy2(tmp_path / "prima" / "a0.fits", tmp_path / "seconda" / "copia.fits")
    scan_all(client)
    client.app.state.board.join(30.0)
    assert wait_until(lambda: status(client)["last_scan"] is not None)

    ultima = status(client)["last_scan"]
    conti = ("found", "new", "unchanged", "duplicates", "missing", "skipped", "not_read")
    assert {k: ultima[k] for k in conti} == dict(zip(conti, (6, 5, 0, 1, 0, 0, 0), strict=True))
    cartelle = [(c["path"], c["new"], c["duplicates"], c["retired"]) for c in ultima["folders"]]
    assert cartelle == [
        (str(tmp_path / "prima"), 3, 0, False),
        (str(tmp_path / "seconda"), 2, 1, False),
    ]

    client.delete(f"/api/v1/folders/{due}")
    assert [c["retired"] for c in status(client)["last_scan"]["folders"]] == [False, True]


def test_each_folder_line_of_the_receipt_carries_its_own_counts(conn):
    """Ogni conto di una cartella arriva al suo campo: numeri tutti diversi, cosi' due campi
    scambiati o uno perso si vedono."""
    prima = open_receipt(conn, add_folder(conn, "D:/Astro"), "2026-11-29T12:00:00.000Z")
    finish_run(conn, prima, prima, ScanStatus.OK, None,
               {"found": 50, "born": 2, "duplicates": 3, "errors": 5}, {"rewritten": 7},
               [], "2026-11-29T12:05:00.000Z")  # fmt: skip
    conn.execute("UPDATE pipeline_scans SET gone = 11 WHERE id = ?", (prima,))

    ultima = pipeline._last_scan(conn, None)

    assert ultima is not None
    riga = ultima.folders[0].model_dump()
    assert riga == {"path": "D:/Astro", "retired": False, "new": 2, "duplicates": 3,
                    "missing": 11, "skipped": 7, "not_read": 5}  # fmt: skip


def test_the_receipt_says_today_by_the_zone_it_is_given(conn):
    """«oggi, 07:12» della ricevuta: il giorno relativo viene da `ended_at` nel fuso dato; senza
    fuso tace, e la pagina scrive la data."""
    prima = open_receipt(conn, add_folder(conn, "D:/Astro"), now_iso())
    finita = now_iso()
    finish_run(conn, prima, prima, ScanStatus.OK, None, {"found": 1}, {}, [], finita)

    oggi = pipeline._last_scan(conn, "Europe/Rome")

    assert oggi is not None
    assert (oggi.ended_at, oggi.ended_day) == (finita, "today")
    assert pipeline._last_scan(conn, None).ended_day is None  # type: ignore[union-attr]


def test_a_gesture_still_open_leaves_the_last_closed_one_said(app, db_path):
    """Mentre un gesto legge, o se il processo e' morto a meta', il menu dice ancora l'ultimo
    gesto finito invece di tacere."""
    client, uno, _ = app
    scan_all(client)
    client.app.state.board.join(30.0)
    assert wait_until(lambda: status(client)["last_scan"] is not None)
    chiuso = status(client)["last_scan"]

    with connect(db_path) as conn:
        open_receipt(conn, uno, "2026-11-10T09:00:00.000Z")

    assert status(client)["last_scan"] == chiuso


def test_a_stage_with_its_numbers_says_how_far_in_percent(app):
    """La barra del menu (19 %) arriva fatta: il frontend non divide. Finito, lo stadio non ha
    piu' i suoi numeri, e la percentuale tace invece di dire zero."""
    client, _, _ = app
    scan_all(client)
    client.app.state.board.join(30.0)

    stadio = next(s for s in status(client)["worker"]["stages"] if s["name"] == "scan")
    assert stadio["total"] is None and stadio["pct"] is None
    assert (pipeline._pct(3412, 18430), pipeline._pct(1, 3), pipeline._pct(0, 0)) == (19, 33, None)


def test_the_end_of_the_run_is_not_a_number(db_path, tmp_path):
    """`done` dice "ho finito", non "quante": in Python **e' un intero** (`True`), quindi una
    somma che prendesse ogni intero lo conterebbe, e la riga finale direbbe `done: 2` con due
    cartelle. Si guarda l'**evento** e non il riassunto dello stadio: quello toglie `done` per
    conto suo (`pipeline/board.py`), quindi li' l'errore non si vedrebbe mai."""
    root = tmp_path / "lib"
    write_light(root / "a.fits", obj="M 1")
    with connect(db_path) as conn:
        uno = add_folder(conn, root)
        due = add_folder(conn, tmp_path)
        gesto = open_receipt(conn, uno, "2026-09-16T10:00:00.000Z")
        corse = [(uno, gesto), (due, open_receipt(conn, due, "2026-09-16T10:00:01.000Z", gesto))]
        # solo lo stadio della lettura: gli altri della catena hanno i loro numeri, e l'ultimo
        # evento della corsa sarebbe quello delle notti
        lettura = reading.direct(db_path)
        nome, fabbrica = chain.queue_folders(
            db_path, corse, lambda c, f, r: reading.scan_events(c, f, r, lettura)
        )[0]
        assert nome == "scan"
        fine = list(fabbrica())[-1]
    assert fine["done"] is True, f"il segnale di fine e' diventato un numero: {fine['done']!r}"
    interi = {k for k, v in fine.items() if isinstance(v, int) and not isinstance(v, bool)}
    assert interi == set(COUNTS), "nella somma e' entrato qualcosa che non e' un conteggio"


def test_the_scan_waits_for_the_worker_after_each_file(db_path, tmp_path):
    """La lettura gira in un thread suo, ma non corre avanti: dopo un file aspetta che il worker
    abbia preso l'evento. Senza, uno Stop premuto al primo file arriva a cartella gia' letta
    (CI su Linux, 26/11/2026) e la ricevuta dice "ok" a chi aveva fermato."""
    root = tmp_path / "lib"
    for i in range(3):
        write_light(root / f"a{i}.fits", obj=f"M {i + 1}")
    vero, letti, secondo = pipeline_scan.scan_file, [], threading.Event()

    def conta(path, *rest):
        letti.append(path)
        if len(letti) == 2:
            secondo.set()
        return vero(path, *rest)

    with connect(db_path) as conn, mock.patch.object(pipeline_scan, "scan_file", conta):
        uno = add_folder(conn, root)
        corsa = open_receipt(conn, uno, "2026-09-16T10:00:00.000Z")
        eventi = reading.scan_events(conn, uno, corsa, reading.direct(db_path))
        assert next(eventi)["current"] == 1
        assert not secondo.wait(0.5), "la lettura e' andata avanti senza aspettare il worker"
        eventi.close()
        (stato,) = [r["status"] for r in receipts(conn, "gesture = ?", (corsa,))]
    assert (len(letti), stato) == (1, "stopped")


def test_a_folder_lost_while_reading_does_not_look_like_a_clean_run(app, tmp_path):
    """Una cartella che muore **mentre** la si legge -- il NAS che si spegne, non quello gia'
    spento all'avvio -- non passa dal pre-controllo e non finisce fra le saltate. Se anche lo
    stadio dicesse "tutto bene", l'utente leggerebbe *fatto* con una cartella non letta: finche'
    non c'e' la pagina Cartelle, questa e' l'unica cosa che glielo dice."""
    client, uno, due = app
    with mock.patch.object(scan_api, "scan_events", _cade(tmp_path, "seconda", due)):
        scan_all(client)
        client.app.state.board.join(30.0)

    stadio = next(
        s
        for s in client.get("/api/v1/pipeline/status").json()["worker"]["stages"]
        if s["name"] == "scan"
    )
    assert stadio["state"] != "completed", (
        "una cartella persa e lo schermo dice che e' andato tutto bene"
    )
    with connect(client.app.state.db_path) as conn:
        righe = {r["root_id"]: r["status"] for r in receipts(conn)}
    assert righe[uno] == "ok", "le altre cartelle si leggono lo stesso"


def _cade(tmp_path, cartella, quale):
    """`scan_api.scan_events` che fa sparire la radice di `quale` appena comincia a leggerla."""
    vero = scan_api.scan_events

    def cade_la_radice(conn, folder_id, *a, **k):
        if folder_id == quale:
            for f in (tmp_path / cartella).iterdir():
                f.unlink()
            (tmp_path / cartella).rmdir()
        yield from vero(conn, folder_id, *a, **k)

    return cade_la_radice


@pytest.mark.parametrize("prima_fa_altro", [False, True], ids=["subito", "dopo un altro lavoro"])
@pytest.mark.parametrize(
    "guasto, esito",
    [
        ("cartella persa", "error"),
        ("file illeggibile", "completed_with_errors"),
        ("nessuno", "completed"),
    ],
)
def test_the_first_folder_is_not_covered_by_the_last(app, tmp_path, prima_fa_altro, guasto, esito):
    """Com'e' andata una scansione di piu' cartelle lo dicono le ricevute di TUTTE, dalla peggiore:
    un guasto nella prima non lo copre l'ultima letta bene, e resta detto quando il worker passa
    a un altro lavoro -- e' da questo stato che la pagina accende l'avviso della cartella persa."""
    client, uno, _ = app
    lettura = scan_api.scan_events
    if guasto == "cartella persa":
        lettura = _cade(tmp_path, "prima", uno)
    elif guasto == "file illeggibile":
        (tmp_path / "prima" / "rotto.fits").write_bytes(b"non e' un FITS" * 50)
        settle(tmp_path / "prima" / "rotto.fits")
    with mock.patch.object(scan_api, "scan_events", lettura):
        scan_all(client)
        client.app.state.board.join(30.0)
    if prima_fa_altro:  # un lavoro che finisce bene, o lo stato del worker direbbe gia' `error`
        client.app.state.board.start([Stage("normalize", _un_lavoro_finito)])
        client.app.state.board.join(5.0)
        assert client.app.state.board.snapshot().state == "completed"
    assert status(client)["scan"]["state"] == esito


def _un_lavoro_finito():
    yield {"done": True, "total": 0}


def test_a_reading_that_falls_before_the_first_folder_still_answers(app):
    """Una corsa che cade prima di cominciare la prima cartella butta tutte le sue ricevute: lo
    stato risponde lo stesso, col guasto del worker, invece di cadere a ogni interrogazione."""
    client, _, _ = app
    with mock.patch.object(chain, "connect", side_effect=OSError("disco staccato")):
        scan_all(client)
        client.app.state.board.join(10.0)
    r = client.get("/api/v1/pipeline/status")
    assert r.status_code == 200, r.text
    assert r.json()["scan"]["state"] == "error"
    # the exception's words are the log's, not the page's: they are English and technical
    assert "disco staccato" not in r.text


def test_while_the_reading_is_being_settled_the_state_is_still_the_workers(app):
    """Chiusa l'ultima ricevuta, lo stadio lavora ancora (lo stacco di chi torna ad aspettare):
    finche' non ha finito lo stato e' quello del worker."""
    client, _, _ = app
    gate, dentro = threading.Event(), threading.Event()
    vero = chain._detach_waiting

    def lento(conn):
        dentro.set()
        gate.wait(10.0)
        vero(conn)

    try:
        with mock.patch.object(chain, "_detach_waiting", lento):
            scan_all(client)
            assert dentro.wait(10.0)
            scan = status(client)["scan"]
    finally:
        gate.set()
        client.app.state.board.join(30.0)
    assert scan["state"] == "running"


def test_a_folder_that_cannot_be_read_does_not_stop_the_others(app, tmp_path):
    """Una cartella su un disco staccato non ferma le altre: si leggono quelle che si possono
    leggere, e quella saltata **si dice**, col suo motivo. Fallire tutto perche' un NAS e'
    spento vorrebbe dire non scansionare piu' niente finche' non lo si riattacca."""
    client, uno, _ = app
    sparita = tmp_path / "sparita"
    sparita.mkdir()
    terza = client.post("/api/v1/folders", json={"root_path": str(sparita)}).json()["id"]
    sparita.rmdir()

    r = scan_all(client)
    assert r.status_code == 202
    assert terza not in {c["folder_id"] for c in r.json()["started"]}
    saltate = {c["folder_id"]: (c["reason"], c["root_path"]) for c in r.json()["skipped"]}
    assert saltate == {terza: ("root_unreachable", str(sparita))}, (
        "la cartella saltata porta il suo percorso: e' cio' che l'utente riconosce"
    )
    assert uno in {c["folder_id"] for c in r.json()["started"]}


def test_a_folder_that_did_not_answer_blocks_the_scan_card(app, tmp_path):
    """Impostazioni › Scansioni: la cartella saltata e' nella carta del gesto, che e' bloccata col
    motivo e quella cartella, non «completata» con una cartella sola."""
    client, _, _ = app
    sparita = tmp_path / "sparita"
    sparita.mkdir()
    client.post("/api/v1/folders", json={"root_path": str(sparita)})
    sparita.rmdir()
    scan_all(client)
    client.app.state.board.join(30.0)
    card = client.get("/api/v1/scans").json()["items"][0]
    assert (card["outcome"], card["reason"]) == ("blocked", "root_unreachable")
    assert card["reason_folder"] == str(sparita)
    assert len(card["folders"]) == 3 and card["new"] == 5


def test_with_nothing_to_read_it_says_so_instead_of_starting(db_path):
    """A mani vuote -- nessuna cartella indicata -- il pulsante non finge una corsa: risponde
    che non c'e' niente da leggere. Una corsa a vuoto lascerebbe una ricevuta che racconta
    zero file e un utente convinto di aver scansionato qualcosa."""
    with TestClient(create_app(db_path), base_url="http://localhost") as client:
        r = client.post("/api/v1/scan")
        assert r.status_code == 409
        assert r.json()["detail"]["code"] == "no_folders"
        assert _rows(client) == []


def test_a_stop_does_not_leave_receipts_open_forever(app):
    """Una corsa fermata a meta' non lascia dietro ricevute di cartelle che nessuno ha letto.

    Le righe si aprono tutte subito (la risposta le deve gia' portare), ma se lo Stop arriva
    alla prima cartella la seconda non verra' mai letta: senza buttarla, `GET /scans`
    mostrerebbe per sempre una corsa "mai finita" su una cartella intatta, e ogni gesto ne
    aggiungerebbe un'altra.

    Lo Stop si chiede **da dentro la prima cartella**, non subito dopo il 202: chiesto da fuori
    puo' arrivare a lettura gia' finita, e allora la prova resterebbe verde anche cancellando
    la riparazione -- una guardia che non morde."""
    client, uno, due = app
    with _stops_while_reading(client, uno):
        scan_all(client)
        client.app.state.board.join(30.0)

    assert client.get("/api/v1/pipeline/status").json()["worker"]["state"] == "stopped"
    with connect(client.app.state.db_path) as conn:
        righe = {r["root_id"]: r["status"] for r in receipts(conn)}
    assert righe.get(uno) == "stopped", "la cartella letta a meta' racconta di essere stata fermata"
    assert due not in righe, "ricevuta orfana su una cartella che nessuno ha letto"


def test_resume_after_a_stop_reads_the_files_that_were_left(app):
    """**Riprendi deve riprendere davvero.** Gli stadi si chiedono per residuo, ma un file mai
    letto non lascia niente in coda: senza una riga apposta, Riprendi riportava il worker a
    "completato" **senza leggere niente**, e chi aveva fermato a meta' restava con l'archivio
    incompleto e la parola "fatto" a schermo. Misurato prima della riparazione: 7 frame su 9
    fuori, e nessuna traccia.

    E' il difetto peggiore di tutta la fetta, perche' l'app **dice** una parola e ne fa un'altra:
    trovato eseguendo, non leggendo."""
    client, uno, due = app
    with _stops_while_reading(client, uno):
        scan_all(client)
        client.app.state.board.join(30.0)
    assert client.get("/api/v1/pipeline/status").json()["action"] == "resume"

    client.post("/api/v1/pipeline/run")
    client.app.state.board.join(30.0)
    per_cartella = _frames_per_folder(client)
    assert per_cartella == {uno: 3, due: 2}, "Riprendi ha detto fatto senza leggere i file rimasti"


def test_resume_that_reads_again_says_the_folders_it_skipped(app, tmp_path):
    """Riprendi rilegge le cartelle come il gesto della barra, e come lui dice quelle saltate:
    un disco staccato fra lo Stop e Riprendi non deve sparire dalla risposta."""
    client, uno, due = app
    sparita = tmp_path / "sparita"
    sparita.mkdir()
    write_light(sparita / "c0.fits", obj="M 42")
    terza = client.post("/api/v1/folders", json={"root_path": str(sparita)}).json()["id"]
    with _stops_while_reading(client, uno):
        scan_all(client)
        client.app.state.board.join(30.0)
    (sparita / "c0.fits").unlink()
    sparita.rmdir()

    r = client.post("/api/v1/pipeline/run")
    client.app.state.board.join(30.0)
    assert r.status_code == 200, r.text
    assert [(c["folder_id"], c["reason"]) for c in r.json()["skipped"]] == [
        (terza, "root_unreachable")
    ]


def _stops_while_reading(client, folder_id):
    """`scan_api.scan_events` che preme Stop appena ha letto un file di `folder_id`: da dentro la
    lettura, perche' chiesto da fuori lo Stop puo' arrivare a lettura gia' finita."""
    vero = scan_api.scan_events

    def ferma_appena_legge(conn, fid, *a, **k):
        for evento in vero(conn, fid, *a, **k):
            yield evento
            if fid == folder_id and not evento.get("done"):
                client.post("/api/v1/pipeline/stop")

    return mock.patch.object(scan_api, "scan_events", ferma_appena_legge)


def _holding(stage):
    """Sostituisce `stage` di `chain` con uno che aspetta la porta: si guarda o si ferma la corsa
    mentre aspetta. Torna la sostituzione, la porta e l'elenco che dice se e' cominciato."""
    porta, visto = threading.Event(), []
    vero = getattr(chain, stage)

    def lenta(conn):
        visto.append(1)
        porta.wait(10.0)
        yield from vero(conn)

    return mock.patch.object(chain, stage, lenta), porta, visto


def _frames_per_folder(client):
    with connect(client.app.state.db_path) as conn:
        return dict(
            conn.execute(
                "SELECT p.root_id, COUNT(DISTINCT f.id) FROM frames f"
                " JOIN pipeline_files p ON p.frame_id = f.id GROUP BY p.root_id"
            )
        )


def test_resume_reads_even_when_the_stop_came_before_the_first_folder(app):
    """Fermata prima di cominciare la prima cartella, la scansione non lascia nessuna ricevuta
    `stopped` -- quelle mai iniziate si buttano -- ma e' ferma lo stesso: Riprendi rilegge,
    invece di restare su Riprendi senza fare niente."""
    client, uno, due = app
    worker = client.app.state.board
    # lo Stop arriva fra l'avvio e il primo passo: `start` azzera uno Stop premuto prima
    worker._stop_requested = lambda: True
    try:
        scan_all(client)
        worker.join(30.0)
    finally:
        del worker._stop_requested
    assert status(client)["action"] == "resume"
    assert _frames_per_folder(client) == {}

    client.post("/api/v1/pipeline/run")
    worker.join(30.0)
    assert _frames_per_folder(client) == {uno: 3, due: 2}


def test_every_folder_stays_locked_until_the_whole_run_ends(app):
    """Finche' la CORSA non e' finita, non solo la lettura: mentre la catena lavora su quei
    frame, chiedere di nuovo il gesto sente "occupato" -- il worker e' uno, e una seconda corsa
    passerebbe sopra frame che la prima sta ancora normalizzando. Finita, nessuna cartella resta
    tenuta (passo 40.4: il lucchetto e' la scansione di Behind, `Behind.scanning`)."""
    client, uno, due = app
    blocco, porta, visto = _holding("normalize_frames")
    with blocco:
        scan_all(client)
        assert wait_until(lambda: visto != [])
        r = client.post("/api/v1/scan")
        assert r.status_code == 409 and r.json()["detail"]["code"] == "worker_busy"
        porta.set()
        client.app.state.board.join(30.0)
    behind = client.app.state.behind
    assert not behind.scanning(uno) and not behind.scanning(due), "cartelle tenute per sempre"


def test_resume_does_not_re_read_when_the_reading_had_finished(app):
    """Riprendi rilegge le cartelle **solo** se l'ultima scansione non era arrivata in fondo. Finita
    quella, e fermato il lavoro a valle -- la normalizzazione chiesta da Da confermare, il cielo --
    rileggere i file sarebbe una passata su tutto l'archivio che nessuno ha chiesto, e sul NAS si
    sente."""
    client, _, _ = app
    scan_all(client)
    client.app.state.board.join(30.0)
    prima = len(_rows(client))

    blocco, porta, visto = _holding("identify_frames")
    with blocco:
        client.post("/api/v1/review/apply", json={})  # rimette in coda il lavoro a valle
        client.post("/api/v1/pipeline/run")
        assert wait_until(lambda: visto != [])
        client.post("/api/v1/pipeline/stop")
        porta.set()
        client.app.state.board.join(30.0)

    client.post("/api/v1/pipeline/run")
    client.app.state.board.join(30.0)
    assert len(_rows(client)) == prima, (
        "Riprendi ha riletto le cartelle per un lavoro che non era una scansione"
    )


def test_resume_after_a_stop_in_the_same_run_after_the_reading_does_not_re_read(app):
    """La lettura e' finita e lo Stop colpisce la normalizzazione della stessa corsa: le ricevute
    sono tutte chiuse bene, e Riprendi fa girare il resto senza rileggere le cartelle."""
    client, _, _ = app
    blocco, porta, visto = _holding("normalize_frames")
    with blocco:
        scan_all(client)
        assert wait_until(lambda: visto != [])
        client.post("/api/v1/pipeline/stop")
        porta.set()
        client.app.state.board.join(30.0)
    prima = len(_rows(client))
    client.post("/api/v1/pipeline/run")
    client.app.state.board.join(30.0)
    assert len(_rows(client)) == prima


def test_resume_reads_a_stopped_reading_even_after_another_stopped_job(app):
    """Una scansione fermata a meta', poi un altro lavoro fermato anche lui (quello che rimette in
    coda Da confermare): Riprendi torna sulle cartelle che la scansione non aveva finito."""
    client, uno, due = app
    with _stops_while_reading(client, uno):
        scan_all(client)
        client.app.state.board.join(30.0)
    porta = threading.Event()

    def un_altro_lavoro():
        porta.wait(10.0)
        yield {"current": 1, "total": 1}
        yield {"done": True, "total": 1}

    worker = client.app.state.board
    worker.start([Stage("normalize", un_altro_lavoro)])
    worker.stop()
    porta.set()
    worker.join(10.0)
    assert status(client)["action"] == "resume"
    client.post("/api/v1/pipeline/run")
    client.app.state.board.join(30.0)
    assert _frames_per_folder(client) == {uno: 3, due: 2}


def test_resume_without_any_scan_behind_does_not_look_for_one(db_path, tmp_path):
    """Riprendi dopo uno Stop **senza che ci sia mai stata una scansione**: il lavoro a valle
    puo' essere fermato anche da solo (lo rimette in coda una risposta in Da confermare), e li'
    non c'e' nessuna corsa a cui tornare. Senza la guardia si andrebbe a cercare la ricevuta di
    una scansione che non esiste, e Riprendi risponderebbe con un guasto."""
    with TestClient(create_app(db_path), base_url="http://localhost") as client:
        with connect(db_path) as conn:
            frame_id = insert_frame(conn, "a-mano", created_at="2026-09-16T00:00:00Z")
            mark_pending(conn, frame_id, "2026-09-16T00:00:00Z")

        blocco, porta, visto = _holding("normalize_frames")
        with blocco:
            client.post("/api/v1/pipeline/run")
            assert wait_until(lambda: visto != [])
            client.post("/api/v1/pipeline/stop")
            porta.set()
            client.app.state.board.join(30.0)

        r = client.post("/api/v1/pipeline/run")
        assert r.status_code == 200, r.text
        assert _rows(client) == [], "ha cercato una scansione da riprendere che non c'e' mai stata"


def test_a_folder_already_being_read_is_skipped_and_said(app):
    """Se una cartella e' gia' sotto le mani di un'altra corsa non si legge due volte, e il
    perche' si dice: e' il secondo motivo che il contratto dichiara, accanto al disco staccato."""
    client, uno, due = app
    with _being_read(client, uno):
        try:
            r = scan_all(client)
            assert {c["folder_id"] for c in r.json()["started"]} == {due}
            saltata = r.json()["skipped"]
            assert [(s["folder_id"], s["reason"]) for s in saltata] == [(uno, "scan_running")]
            assert saltata[0]["root_path"]
        finally:
            client.app.state.board.join(30.0)


def test_when_no_folder_can_be_read_it_says_which_ones(app, tmp_path):
    """Se **nessuna** cartella si riesce a leggere non si avvia niente, e la risposta porta
    l'elenco di quelle saltate: "non ho potuto" con le ragioni, invece di una corsa a vuoto."""
    client, uno, due = app
    for nome in ("prima", "seconda"):
        for f in (tmp_path / nome).iterdir():
            f.unlink()
        (tmp_path / nome).rmdir()

    r = client.post("/api/v1/scan")
    assert r.status_code == 409
    detail = r.json()["detail"]
    assert detail["code"] == "no_readable_folders"
    assert {s["folder_id"] for s in detail["skipped"]} == {uno, due}
    with connect(client.app.state.db_path) as conn:
        assert receipts(conn) == []


def test_the_work_left_names_only_the_stages_that_run(app):
    """`measure` sta nel grafo ma non gira ancora: contato nel residuo, resterebbe "da fare"
    per sempre e la pagina direbbe lavoro che nessuno fara'."""
    client, _, _ = app
    scan_all(client)
    client.app.state.board.join(30.0)
    assert "measure" not in status(client)["pending"]


def test_a_second_press_while_every_folder_is_being_read_says_busy(app):
    """Un doppio clic su Scansiona: le cartelle si stanno leggendo, non sono irraggiungibili."""
    client, uno, due = app
    with _being_read(client, uno, due):
        r = client.post("/api/v1/scan")
    assert r.status_code == 409
    assert r.json()["detail"]["code"] == "worker_busy"
    assert {s["reason"] for s in r.json()["detail"]["skipped"]} == {"scan_running"}


def test_a_busy_worker_leaves_no_folder_locked(app):
    """Il worker occupato rifiuta il gesto, e non deve lasciare **niente** dietro: una cartella
    chiusa a chiave da una corsa mai partita non si riaprirebbe fino al riavvio dell'app, e le
    ricevute aperte racconterebbero corse che non esistono."""
    client, _, _ = app
    with mock.patch.object(client.app.state.board, "start", side_effect=WorkerBusyError("gia")):
        r = client.post("/api/v1/scan")
    assert r.status_code == 409 and r.json()["detail"]["code"] == "worker_busy"
    with connect(client.app.state.db_path) as conn:
        assert receipts(conn) == []


def _stopped_while_reading(client, folder_id):
    """Una scansione fermata a meta': e' il solo caso in cui Riprendi rilegge le cartelle."""
    with _stops_while_reading(client, folder_id):
        scan_all(client)
        client.app.state.board.join(30.0)
    assert status(client)["action"] == "resume"


def test_resume_with_no_active_folder_left_says_no_folders(app):
    """Fermata la scansione e ritirate tutte le cartelle, Riprendi non ha niente da rileggere."""
    client, uno, _ = app
    _stopped_while_reading(client, uno)
    # a mano: il DELETE puo' avviare il lavoro a valle e togliere lo stato fermo
    with connect(client.app.state.db_path) as conn:
        conn.execute("UPDATE pipeline_roots SET retired_at = 'ora'")
    r = client.post("/api/v1/pipeline/run")
    assert r.status_code == 409, r.text
    assert r.json()["detail"]["code"] == "no_folders"


def test_resume_with_no_readable_folder_says_which_ones(app, tmp_path):
    """Fermata la scansione e staccati i dischi, Riprendi dice quali cartelle non ha letto."""
    client, uno, due = app
    _stopped_while_reading(client, uno)
    for nome in ("prima", "seconda"):
        shutil.rmtree(tmp_path / nome)
    r = client.post("/api/v1/pipeline/run")
    assert r.status_code == 409, r.text
    detail = r.json()["detail"]
    assert detail["code"] == "no_readable_folders"
    assert {(s["folder_id"], s["reason"]) for s in detail["skipped"]} == {
        (uno, "root_unreachable"),
        (due, "root_unreachable"),
    }


def test_resume_while_every_folder_is_being_read_says_busy(app):
    """Riprendi su cartelle che un'altra corsa sta gia' leggendo: occupato, non irraggiungibile."""
    client, uno, due = app
    _stopped_while_reading(client, uno)
    with _being_read(client, uno, due):
        r = client.post("/api/v1/pipeline/run")
    assert r.status_code == 409, r.text
    assert r.json()["detail"]["code"] == "worker_busy"
    assert {s["reason"] for s in r.json()["detail"]["skipped"]} == {"scan_running"}


def _held_job(worker):
    """Un lavoro qualsiasi che tiene il worker occupato finche' non si apre la porta."""
    porta = threading.Event()

    def aspetta():
        porta.wait(10.0)
        yield {"done": True, "total": 0}

    worker.start([Stage("normalize", aspetta)])
    return porta


def test_run_with_work_waiting_while_a_job_runs_says_busy(db_path):
    """C'e' lavoro da avviare ma il worker sta gia' facendo altro: 409, non un secondo avvio."""
    with TestClient(create_app(db_path), base_url="http://localhost") as client:
        with connect(db_path) as conn:
            frame_id = insert_frame(conn, "a-mano", created_at="2026-09-16T00:00:00Z")
            mark_pending(conn, frame_id, "2026-09-16T00:00:00Z")
        porta = _held_job(client.app.state.board)
        try:
            r = client.post("/api/v1/pipeline/run")
        finally:
            porta.set()
            client.app.state.board.join(10.0)
    assert r.status_code == 409, r.text
    assert r.json()["detail"]["code"] == "worker_busy"


@pytest.mark.parametrize("a_meta_corsa", [False, True], ids=["fermo", "a meta' corsa"])
def test_run_with_nothing_to_do_returns_the_snapshot_and_starts_nothing(db_path, a_meta_corsa):
    """Niente da fare: 200 con lo stato com'e', anche a meta' corsa (la cadenza del NAS non salta
    un giro), e nessun lavoro avviato."""
    with TestClient(create_app(db_path), base_url="http://localhost") as client:
        worker = client.app.state.board
        porta = _held_job(worker) if a_meta_corsa else None
        try:
            prima = worker.snapshot()
            r = client.post("/api/v1/pipeline/run")
            dopo = worker.snapshot()
        finally:
            if porta is not None:
                porta.set()
            worker.join(10.0)
    assert r.status_code == 200, r.text
    assert r.json()["worker"]["state"] == ("running" if a_meta_corsa else "idle")
    assert [s.name for s in dopo.stages] == [s.name for s in prima.stages]
    assert r.json()["skipped"] == []


def test_status_after_a_stop_before_the_first_folder_has_no_receipt(app):
    """Fermata prima della prima cartella non resta ricevuta: `receipt` e' `null` e lo stato e'
    quello del worker."""
    client, _, _ = app
    worker = client.app.state.board
    worker._stop_requested = lambda: True
    try:
        scan_all(client)
        worker.join(30.0)
    finally:
        del worker._stop_requested
    r = client.get("/api/v1/pipeline/status")
    assert r.status_code == 200, r.text
    scan = r.json()["scan"]
    lettura = next(s for s in r.json()["worker"]["stages"] if s["name"] == "scan")
    assert (_rows(client), scan["state"]) == ([], lettura["state"])
    # lo stadio non e' mai partito: il worker e' fermo, la sua riga di lettura no
    assert (scan["state"], r.json()["worker"]["state"]) == ("not_run", "stopped")


def test_a_retired_folder_is_not_read(app):
    """Una cartella ritirata resta fuori: ritirarla vuol dire "non guardarla piu'", e i suoi
    frame restano in archivio. Senza questa riga il gesto in barra la riporterebbe dentro."""
    client, uno, due = app
    client.delete(f"/api/v1/folders/{due}")
    r = scan_all(client)
    assert {c["folder_id"] for c in r.json()["started"]} == {uno}


def test_closing_the_app_stops_its_job_before_it_ends(db_path):
    """Un lavoro vivo dopo la chiusura gira senza il recinto dei test e trova l'ASTAP vero
    (Issue #14): l'app chiusa lo ferma al prossimo passo e lo aspetta."""
    passi = threading.Event()

    def senza_fine():
        while True:
            passi.set()
            time.sleep(0.01)
            yield {"current": 0, "total": 1}

    with TestClient(create_app(db_path), base_url="http://localhost") as client:
        worker = client.app.state.board
        worker.start([Stage("solve", senza_fine)])
        assert passi.wait(10.0)
    assert not worker.is_running()
