"""Quanto e' servito ogni strumento lo scrive chi lavora i frame, e l'Attrezzatura lo legge e basta.

Marco, 22/9/2026: una lettura non calcola mai. I conti si fanno a fine giro di ogni stadio che
cambia i frame (`spine/gear_usage.py`) e si scrivono in `gear_usage`; la pagina li legge
(`spine/inventory.py`). I numeri stessi -- copie, frame senza tempo, montatura -- hanno le loro
prove in `test_api_gear.py`.
"""

import re
import sqlite3
import threading
from dataclasses import replace

import pytest

from astrolog.spine import (
    gear_usage,
    group,
    identify,
    normalize,
    stages,
    typeless,
    typeless_answer,
    typeless_folders,
)
from astrolog.spine.chain import after_the_sky
from astrolog.spine.declarations import TypeAnswer
from astrolog.spine.group import group_frames
from astrolog.spine.identify import identify_frames
from conftest import add_folder, by_name, db, gear, run_normalize, sky_solved
from test_typeless import _frame

CAMERA = "ATR2600M(USB2.0)"


def _pose(client):
    return by_name(gear(client)["instruments"], CAMERA)["frames"]


def test_the_page_reads_what_was_written_not_the_frames(client):
    """Un frame che cambia senza che nessuno stadio giri non sposta la pagina: la pagina non conta.
    Riscritto l'uso, come a fine giro, la pagina lo dice."""
    prima = _pose(client)
    with db(client) as conn:
        conn.execute(
            "UPDATE frames SET copy_of = (SELECT MIN(id) FROM frames) WHERE id = ("
            " SELECT f.id FROM frames f JOIN rigs g ON g.id = f.rig_id"
            " JOIN instruments c ON c.id = g.camera_id WHERE c.name = ?"
            " ORDER BY f.id DESC LIMIT 1)",
            (CAMERA,),
        )
    assert _pose(client) == prima
    with db(client) as conn:
        gear_usage.write(conn)
    assert _pose(client) == prima - 1


def test_a_frame_set_aside_is_not_used_gear(client):
    """Selezione, "Le ore": un frame eliminato non conta nell'uso della camera."""
    prima = _pose(client)
    with db(client) as conn:
        conn.execute(
            "UPDATE frames SET set_aside = 'deleted' WHERE id = ("
            " SELECT f.id FROM frames f JOIN rigs g ON g.id = f.rig_id"
            " JOIN instruments c ON c.id = g.camera_id WHERE c.name = ? AND f.copy_of IS NULL"
            " ORDER BY f.id DESC LIMIT 1)",
            (CAMERA,),
        )
        gear_usage.write(conn)
    assert _pose(client) == prima - 1


def _normalize(conn, pose, tmp_path):
    stages.invalidate(conn, pose, "normalize")
    run_normalize(conn)


def _solve(conn, pose, tmp_path):
    for frame_id in pose:  # il cielo della pipeline, poi la fine del suo giro
        sky_solved(conn, frame_id)
    after_the_sky(conn, threading.Event())


def _identify(conn, pose, tmp_path):
    stages.invalidate(conn, pose, "identify")
    list(identify_frames(conn))


def _group(conn, pose, tmp_path):
    stages.invalidate(conn, pose, "group")
    list(group_frames(conn))


@pytest.mark.parametrize("stadio", [_normalize, _solve, _identify, _group])
def test_every_stage_that_moves_poses_writes_the_usage_at_the_end(client, tmp_path, stadio):
    """Setup e filtro (normalize), cielo (solve), oggetto (identify), notte (group): ognuno
    cambia un numero della pagina, e ognuno lo riscrive a fine giro."""
    with db(client) as conn:
        pose = [r[0] for r in conn.execute("SELECT id FROM frames")]
        conn.execute("DELETE FROM gear_usage")
        stadio(conn, pose, tmp_path)
        scritte = conn.execute("SELECT COUNT(*) FROM gear_usage").fetchone()[0]
    assert scritte > 0


def test_only_rigs_carry_the_counters_order(client):
    """La pagina ordina i setup dal piu' usato, gli strumenti per tipo e nome, i filtri per banda:
    una posizione scritta per strumenti e filtri nessuno la leggerebbe."""
    with db(client) as conn:
        gear_usage.write(conn)
        gear_usage.add_piece(conn, 1, "reducer")
        posti = conn.execute(
            "SELECT subject, COUNT(*) AS n, COUNT(position) AS posti FROM gear_usage"
            " GROUP BY subject ORDER BY subject"
        ).fetchall()
    contati = {r["subject"]: (r["n"], r["posti"]) for r in posti}
    assert contati["filter"][1] == contati["instrument"][1] == 0
    assert contati["rig"][1] == contati["rig"][0] > 1


def test_a_piece_not_yet_counted_says_so_and_not_that_the_files_are_silent(client):
    """Uno strumento nato a meta' di un giro -- alla prima scansione, per minuti -- non ha ancora la
    sua riga: la pagina dice che non e' ancora contato. "L'app non puo' saperlo" e' un'altra cosa,
    ed e' una riga scritta coi conteggi vuoti, come per un riduttore che nessun frame porta."""
    with db(client) as conn:
        conn.execute(
            "INSERT INTO instruments(kind, name, created_at) VALUES('camera', 'Appena nata', 'ora')"
        )
        conn.execute("INSERT INTO rigs(focal_mm, created_at) VALUES(333.0, 'ora')")
    pagina = gear(client)
    nata = by_name(pagina["instruments"], "Appena nata")
    assert (nata["counted"], nata["frames"]) == (False, None)
    setup = next(r for r in pagina["rigs"] if r["focal_mm"] == 333.0)
    assert (setup["counted"], setup["integration_s"]) == (False, None)
    scritto = client.post("/api/v1/gear/instruments", json={"kind": "reducer", "name": "0.8x"})
    assert scritto.status_code == 201, scritto.text
    riduttore = by_name(gear(client)["instruments"], "0.8x")
    assert (riduttore["counted"], riduttore["frames"]) == (True, None)


def test_the_rewrite_is_all_or_nothing(client, monkeypatch):
    """Chi apre la pagina a meta' riscrittura non vede la tabella vuota, e una riscrittura che cade
    lascia quella di prima invece che mezza."""
    with db(client) as conn:
        prima = conn.execute("SELECT COUNT(*) FROM gear_usage").fetchone()[0]
        assert prima > 0
        storta = [replace(r, subject="x") for r in gear_usage._filters(conn)][:1]
        monkeypatch.setattr(gear_usage, "_filters", lambda conn: storta)
        with pytest.raises(sqlite3.IntegrityError):
            gear_usage.write(conn)
        assert conn.execute("SELECT COUNT(*) FROM gear_usage").fetchone()[0] == prima


_STADI = {
    "normalize": lambda conn, tmp: normalize.normalize_frames(conn),
    "identify": lambda conn, tmp: identify.identify_frames(conn),
    "group": lambda conn, tmp: group.group_frames(conn),
}


@pytest.mark.parametrize("nome", list(_STADI))
def test_a_stopped_round_writes_what_it_did(client, tmp_path, nome):
    """Una corsa fermata a meta' ha gia' spostato dei frame: l'uso si riscrive anche li'."""
    with db(client) as conn:
        pose = [r[0] for r in conn.execute("SELECT id FROM frames")]
        stages.invalidate(conn, pose, nome)
        conn.execute("DELETE FROM gear_usage")
        corsa = _STADI[nome](conn, tmp_path)
        next(corsa)
        corsa.close()
        assert conn.execute("SELECT COUNT(*) FROM gear_usage").fetchone()[0] > 0


@pytest.mark.parametrize("nome", list(_STADI))
def test_a_round_that_breaks_writes_what_it_did(client, tmp_path, monkeypatch, nome):
    """E una corsa che si rompe dopo aver lavorato qualche frame, lo stesso."""
    modulo = {"normalize": normalize, "identify": identify, "group": group}[nome]
    vero = modulo.frame_safely
    chiamate = []

    def una_e_poi_rotto(*args, **kwargs):
        chiamate.append(1)
        if len(chiamate) > 1:
            raise RuntimeError("guasto finto")
        return vero(*args, **kwargs)

    monkeypatch.setattr(modulo, "frame_safely", una_e_poi_rotto)
    with db(client) as conn:
        pose = [r[0] for r in conn.execute("SELECT id FROM frames")]
        stages.invalidate(conn, pose, nome)
        conn.execute("DELETE FROM gear_usage")
        with pytest.raises(RuntimeError):
            list(_STADI[nome](conn, tmp_path))
        assert conn.execute("SELECT COUNT(*) FROM gear_usage").fetchone()[0] > 0


@pytest.mark.parametrize("nome", list(_STADI))
def test_a_stage_with_nothing_to_do_does_not_count_again(client, tmp_path, monkeypatch, nome):
    """Contare tutto costa, su un archivio grande: uno stadio che non ha lavorato nessun frame non
    ha spostato niente, e non riconta."""
    chiamate = []
    monkeypatch.setattr(gear_usage, "write", lambda conn: chiamate.append(1))
    with db(client) as conn:
        list(_STADI[nome](conn, tmp_path))  # svuota cio' che il banco aveva lasciato in coda
        chiamate.clear()
        list(_STADI[nome](conn, tmp_path))
        assert chiamate == []
        pose = [r[0] for r in conn.execute("SELECT id FROM frames")]
        stages.invalidate(conn, pose, nome)
        list(_STADI[nome](conn, tmp_path))
    assert chiamate == [1]


def test_normalize_closes_each_round_once(client, monkeypatch):
    """La pulizia di fine giro della normalizzazione e' cara: una volta per giro lavorato, e mai
    su una corsa che non ha niente da fare."""
    calls = []
    monkeypatch.setattr(normalize, "_at_round_end", lambda *_: calls.append(1))
    with db(client) as conn:
        list(normalize.normalize_frames(conn))  # svuota cio' che il banco aveva lasciato in coda
        calls.clear()
        list(normalize.normalize_frames(conn))
        assert calls == []
        stages.invalidate(conn, [r[0] for r in conn.execute("SELECT id FROM frames")], "normalize")
        list(normalize.normalize_frames(conn))
    assert calls == [1]


@pytest.mark.parametrize(("voci", "attese"), [(22080, [1]), (0, [])])
def test_a_new_catalog_rewrites_the_names_it_gives_and_not_the_gear(
    db_path, monkeypatch, voci, attese
):
    """I candidati delle domande nominano oggetti del catalogo: se all'avvio ne entra uno nuovo si
    riscrivono, se era gia' quello niente. L'uso dell'attrezzatura dice solo ore, nessun nome:
    non si riconta."""
    from astrolog.api import app
    from astrolog.catalog import load as catalog_load
    from astrolog.spine import object_candidates

    chiamate, contati = [], []
    monkeypatch.setattr(catalog_load, "load_catalog", lambda conn: voci)
    monkeypatch.setattr(object_candidates, "write", lambda conn: chiamate.append(1))
    monkeypatch.setattr(gear_usage, "write", lambda conn: contati.append(1))
    app._load_catalog(db_path)
    assert (chiamate, contati) == (attese, [])


def test_calibration_answered_takes_its_sky_off_the_gear(conn):
    """ "Sono file di calibrazione" nasconde il cielo di quei frame, e nessuno stadio li lavora
    dopo: l'uso si riscrive nella risposta stessa, o l'Attrezzatura resterebbe a dire la scala di
    un dark."""
    radice = add_folder(conn, "D:/Astro")
    setup = conn.execute("INSERT INTO rigs(focal_mm, created_at) VALUES(500.0, 'ora')").lastrowid
    oggetto = conn.execute(
        "INSERT INTO objects(catalog_slug, created_at) VALUES('m-1', 'ora')"
    ).lastrowid
    sito = conn.execute(
        "INSERT INTO sites(name, latitude, longitude, created_at) VALUES('Casa', 45, 11, 'ora')"
    ).lastrowid
    notte = conn.execute(
        "INSERT INTO nights(site_id, night_date, created_at) VALUES(?, '2024-05-18', 'ora')",
        (sito,),
    ).lastrowid
    frame_id = _frame(conn, radice, "dark/a.fits", sky="done")
    conn.execute(
        "UPDATE frames SET rig_id = ?, object_id = ?, night_id = ? WHERE id = ?",
        (setup, oggetto, notte, frame_id),
    )
    gear_usage.write(conn)

    def uso():
        return conn.execute(
            "SELECT scale_arcsec_px FROM gear_usage WHERE subject = 'rig'"
        ).fetchone()[0]

    assert uso() is not None
    typeless.declare(conn, "D:/Astro/dark", TypeAnswer.CALIBRATION)
    typeless_folders.write(conn)  # come a fine stadio: risolta dal cielo, chiede solo se risposta
    typeless_answer.apply_answer(conn, typeless.row_of(conn, "D:/Astro/dark"))
    assert uso() is None


@pytest.mark.parametrize(
    ("query", "indice"),
    [(gear_usage._RIGS, "frames_rig"), (gear_usage._FILTERS, "frames_filter")],
    ids=["setup", "filtri"],
)
def test_gear_usage_counts_rigs_and_filters_from_the_index_alone(conn, query, indice):
    """Chi scrive l'uso dell'Attrezzatura a fine giro conta i frame di ogni setup e di ogni filtro
    dall'indice, senza la tabella: un indice sulla sola colonna gli farebbe leggere comunque la riga
    di ogni frame."""
    piano = " ".join(r[3] for r in conn.execute("EXPLAIN QUERY PLAN " + query))
    assert re.search(rf"COVERING INDEX {indice}\b", piano), piano


def test_a_derived_table_that_fails_does_not_say_the_catalog_failed(db_path, monkeypatch, caplog):
    """Il catalogo entrato e una tabella che ne deriva caduta sono due fatti: il diario dice quale,
    o chi cerca il guasto lo cerca nel catalogo, che e' a posto."""
    from astrolog.api import app
    from astrolog.catalog import load as catalog_load
    from astrolog.spine import object_candidates

    def rotta(conn):
        raise RuntimeError("candidati")

    monkeypatch.setattr(catalog_load, "load_catalog", lambda conn: 22080)
    monkeypatch.setattr(object_candidates, "write", rotta)
    with caplog.at_level("ERROR"):
        app._load_catalog(db_path)
    assert "catalogo: non si e' potuto caricare" not in caplog.text
    assert "catalogo caricato, ma i criteri e i candidati" in caplog.text
