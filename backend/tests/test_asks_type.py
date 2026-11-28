"""Chi aspetta una risposta sul tipo e' scritto sul frame (`frames.asks_type`), e lo scritto e'
cio' che la regola direbbe dopo ogni strada che cambia un suo ingresso: lo riscrivono i trigger di
`schema.sql`, non chi scrive.

La regola (la vista `frame_waits`) guarda il tipo del file, la risposta della cartella della sua
prima posizione viva e lo stato del cielo. Chi legge -- il residuo, `ready`, Da confermare, lo
stacco -- legge il segno. Un segno rimasto a 0 su un frame che la regola ferma e' il caso
pericoloso: `identify` la prenderebbe, e un dark diventerebbe ore. Per questo ogni prova di una
strada che cambia un ingresso confronta TUTTI i frame con la regola. Poi le cartelle della domanda,
scritte a fine stadio, e i piani di chi legge.
"""

import re
import threading

from astrolog.fits.frame_type import FrameType
from astrolog.spine import declarations as decl
from astrolog.spine import typeless, typeless_answer
from astrolog.spine.declarations import TypeAnswer
from astrolog.spine.normalize import normalize_frames
from astrolog.spine.run import after_the_sky
from astrolog.spine.stages import FOLDER_SAYS, WAITING_STAGES, mark_pending, waiting_sql
from conftest import add_folder, file_present, put_file, scan, sky_solved, sky_tried, write_fits


def _posa(conn, folder_id, rel_path, image_type="unknown"):
    """Un frame con la sua posizione e i suoi stadi da fare, come lo fa la scansione: prima il
    frame, poi la posizione."""
    frame_id = conn.execute(
        "INSERT INTO frames(frame_hash, image_type, header_json, created_at)"
        " VALUES(?, ?, '[]', 'ora')",
        (f"{folder_id}:{rel_path}", image_type),
    ).lastrowid
    mark_pending(conn, frame_id, "ora")
    put_file(conn, frame_id, folder_id, rel_path)
    return frame_id


# La regola composta dalle costanti della spina, non letta dallo schema: se la vista e le costanti
# (chiave della cartella, parole della risposta) si separano, il confronto lo vede.
_CIELO_RISOLTO = """EXISTS (SELECT 1 FROM pipeline_solutions sv WHERE sv.frame_id = f.id
  AND sv.outcome = 'solved')"""
# senza cartella viva, un "calibration" detto a una cartella di un suo file tiene
_FERMATO_SENZA_CARTELLA = f"""(NOT EXISTS (SELECT 1 FROM pipeline_files p4
  JOIN pipeline_roots d4 ON d4.id = p4.root_id WHERE p4.frame_id = f.id
  AND p4.state = 'present' AND d4.retired_at IS NULL)
  AND EXISTS (SELECT 1 FROM pipeline_files p3 JOIN file_folders pf3 ON pf3.file_id = p3.id
  JOIN declarations dc3 ON dc3.entity_type = '{decl.EntityType.FOLDER}'
  AND dc3.field = '{decl.FOLDER_TYPE}' AND dc3.entity_key = pf3.folder_key
  AND dc3.value = '{decl.TypeAnswer.CALIBRATION}' WHERE p3.frame_id = f.id))"""  # noqa: S608
REGOLA = f"""
f.image_type = '{FrameType.UNKNOWN}' AND CASE {FOLDER_SAYS}
  WHEN '{decl.TypeAnswer.LIGHT}' THEN 0 WHEN '{decl.TypeAnswer.CALIBRATION}' THEN 1
  ELSE {_FERMATO_SENZA_CARTELLA} OR NOT {_CIELO_RISOLTO} END
"""


def _scritto(conn, frame_id):
    return conn.execute("SELECT asks_type FROM frames WHERE id = ?", (frame_id,)).fetchone()[0]


def _come_la_regola(conn):
    """Nessun frame ha un segno diverso da cio' che la regola dice adesso."""
    sql = f"SELECT f.id, f.asks_type, ({REGOLA}) AS regola FROM frames f"  # noqa: S608 - costante
    storte = [(r["id"], r["asks_type"], r["regola"]) for r in conn.execute(sql)]
    assert [s for s in storte if s[1] != s[2]] == []


def test_a_new_frame_without_type_waits_from_the_start(conn):
    """Appena entrato, un frame senza tipo aspetta: il cielo non l'ha ancora guardato. Uno che dice
    di essere un light no."""
    radice = add_folder(conn, "D:/Astro")
    muta = _posa(conn, radice, "M51/a.fits")
    detta = _posa(conn, radice, "M51/b.fits", image_type="light")
    assert (_scritto(conn, muta), _scritto(conn, detta)) == (1, 0)
    _come_la_regola(conn)


def test_a_frame_that_enters_a_folder_answered_light_does_not_wait(conn):
    """La risposta vale anche per i file che arrivano dopo: il segno lo riscrive la posizione."""
    radice = add_folder(conn, "D:/Astro")
    typeless.declare(conn, "D:/Astro/M51", TypeAnswer.LIGHT)
    posa = _posa(conn, radice, "M51/a.fits")
    assert _scritto(conn, posa) == 0
    _come_la_regola(conn)


def test_the_sky_moves_the_mark_both_ways(conn):
    """Risolto, il frame e' una foto e non aspetta; tolta la soluzione, torna ad aspettare, e
    provato senza soluzione aspetta ancora."""
    radice = add_folder(conn, "D:/Astro")
    posa = _posa(conn, radice, "M51/a.fits")
    sky_solved(conn, posa)
    assert _scritto(conn, posa) == 0
    conn.execute("DELETE FROM pipeline_solutions WHERE frame_id = ?", (posa,))
    assert _scritto(conn, posa) == 1
    sky_tried(conn, posa)
    assert _scritto(conn, posa) == 1
    _come_la_regola(conn)


def test_an_answer_moves_the_mark_of_every_frame_of_its_folder(conn):
    """Una risposta "calibrazione" ferma anche un frame risolto; "foto del cielo" lascia andare
    anche una che il cielo non sa dire. Le altre cartelle non si muovono."""
    radice = add_folder(conn, "D:/Astro")
    risolta = _posa(conn, radice, "dark/a.fits")
    sky_solved(conn, risolta)
    muta = _posa(conn, radice, "flat/b.fits")
    altrove = _posa(conn, radice, "M51/c.fits")
    typeless.declare(conn, "D:/Astro/dark", TypeAnswer.CALIBRATION)
    typeless.declare(conn, "D:/Astro/flat", TypeAnswer.LIGHT)
    assert [_scritto(conn, p) for p in (risolta, muta, altrove)] == [1, 0, 1]
    _come_la_regola(conn)


def test_an_answer_rewrites_only_the_frames_of_its_folder(conn):
    """Cento risposte su 21.000 frame costavano 8,5 s perche' ognuna riscriveva tutti i frame senza
    tipo. I frame di un'altra cartella, o della radice, non si toccano; quelli della cartella si."""
    radice = add_folder(conn, "D:/Astro")
    altre = [_posa(conn, radice, f"M51/{i}.fits") for i in range(5)]
    altre += [_posa(conn, radice, f"{i}.fits") for i in range(5)]
    dark = [_posa(conn, radice, f"dark/{i}.fits") for i in range(2)]
    prima = conn.total_changes
    typeless.declare(conn, "D:/Astro/dark", TypeAnswer.CALIBRATION)
    assert conn.total_changes - prima <= 1 + len(dark)
    assert [_scritto(conn, p) for p in dark] == [1, 1]
    prima = conn.total_changes
    typeless.declare(conn, "D:/Astro", TypeAnswer.LIGHT)
    assert conn.total_changes - prima <= 1 + 5
    assert [_scritto(conn, p) for p in altre] == [1] * 5 + [0] * 5
    _come_la_regola(conn)


def test_a_frame_whose_folder_changes_takes_the_answer_of_the_new_one(conn):
    """Il file sparito dalla cartella detta "foto" resta solo in una che non ha risposto: torna ad
    aspettare. Ricompare, e torna a non aspettare. La cartella e' quella della prima posizione
    viva."""
    radice = add_folder(conn, "D:/Astro")
    typeless.declare(conn, "D:/Astro/luci", TypeAnswer.LIGHT)
    posa = _posa(conn, radice, "luci/a.fits")
    put_file(conn, posa, radice, "copie/a.fits")
    assert _scritto(conn, posa) == 0
    file_present(conn, radice, "luci/a.fits", False)
    assert _scritto(conn, posa) == 1

    file_present(conn, radice, "luci/a.fits", True)
    assert _scritto(conn, posa) == 0
    _come_la_regola(conn)


def test_a_position_that_changes_file_moves_both_marks(conn):
    """Lo stesso percorso con un file diverso: la posizione passa all'altro frame, e quello di
    prima, rimasto senza cartella, non ha piu' la risposta che lo lasciava andare."""
    radice = add_folder(conn, "D:/Astro")
    typeless.declare(conn, "D:/Astro/luci", TypeAnswer.LIGHT)
    vecchio = _posa(conn, radice, "luci/a.fits")
    nuovo = conn.execute(
        "INSERT INTO frames(frame_hash, image_type, header_json, created_at)"
        " VALUES('nuovo', 'unknown', '[]', 'ora')"
    ).lastrowid
    mark_pending(conn, nuovo, "ora")
    put_file(conn, nuovo, radice, "luci/a.fits")
    assert (_scritto(conn, vecchio), _scritto(conn, nuovo)) == (1, 0)
    _come_la_regola(conn)


def test_any_write_to_an_input_moves_the_mark_without_a_helper(conn):
    """Il segno lo tiene SQLite, non chi scrive: una risposta tolta, una cartella ritirata e il
    cielo cancellato a mano lo muovono come le strade dell'app."""
    radice = add_folder(conn, "D:/Astro")
    typeless.declare(conn, "D:/Astro/luci", TypeAnswer.LIGHT)
    posa = _posa(conn, radice, "luci/a.fits")
    assert _scritto(conn, posa) == 0
    decl.forget(conn, decl.EntityType.FOLDER, "D:/Astro/luci", decl.FOLDER_TYPE)
    assert _scritto(conn, posa) == 1
    sky_solved(conn, posa)
    assert _scritto(conn, posa) == 0
    conn.execute("DELETE FROM pipeline_solutions WHERE frame_id = ?", (posa,))
    assert _scritto(conn, posa) == 1
    typeless.declare(conn, "D:/Astro/luci", TypeAnswer.LIGHT)
    conn.execute("UPDATE pipeline_roots SET retired_at = 'ora' WHERE id = ?", (radice,))
    assert _scritto(conn, posa) == 1
    _come_la_regola(conn)


def _muto(path, **header):
    """Un file che non dice `IMAGETYP`, con cio' che serve alla normalizzazione e al cielo."""
    card = {"INSTRUME": "ASI2600MM", "FILTER": "Ha", "EXPTIME": 300.0, "OBJECT": "M 51"}
    return write_fits(path, {**card, "DATE-OBS": "2024-05-17T21:00:00", **header})


def test_the_end_of_the_normalization_writes_the_folders(conn, tmp_path):
    """Le cartelle della domanda le riscrive la normalizzazione, perche' puo' ripartire da sola
    dopo una risposta senza che il cielo giri dopo di lei. Il calibrato resta fuori (ADR 0029)."""
    _muto(tmp_path / "lib" / "notte" / "raw.fits")
    _muto(tmp_path / "lib" / "notte" / "cal.fits", CALSTAT="BDF")
    scan(conn, tmp_path / "lib")
    for (frame_id,) in conn.execute("SELECT id FROM frames").fetchall():  # il cielo non sa dire
        sky_tried(conn, frame_id)
    assert typeless.by_folder(conn) == []  # ne' la scansione ne' uno stato la scrivono
    list(normalize_frames(conn))
    assert [g["frames"] for g in typeless.by_folder(conn)] == [1]


def test_the_end_of_the_sky_writes_the_folders_it_cannot_tell(conn, tmp_path):
    """Il cielo decide chi non sa dire: a fine giro (`run.after_the_sky`) le cartelle si
    riscrivono, e quella dei file che non ha risolto diventa una domanda."""
    for i in range(2):
        _muto(tmp_path / "lib" / "dark" / f"{i}.fits")
    scan(conn, tmp_path / "lib")
    list(normalize_frames(conn))
    assert typeless.by_folder(conn) == []
    for (frame_id,) in conn.execute("SELECT id FROM frames").fetchall():
        sky_tried(conn, frame_id)  # nessuna soluzione: il cielo non sa dire
    assert typeless.by_folder(conn) == []  # la prova non le scrive
    after_the_sky(conn, threading.Event())
    assert [g["frames"] for g in typeless.by_folder(conn)] == [2]


def _piano(conn, query, args=()):
    return " ".join(r[3] for r in conn.execute("EXPLAIN QUERY PLAN " + query, args))


def test_the_readers_start_from_the_frames_that_wait(conn):
    """Il residuo e lo stacco partono dai frame segnati: un archivio che scrive il tipo non ne ha
    nessuna, e chi non lo scrive paga solo quelle che aspettano davvero -- non tutte quelle senza
    tipo, e non lo stadio `measure`, che ha in fila ogni frame."""
    queries = [(waiting_sql(s), (s,)) for s in WAITING_STAGES]
    for query, args in [*queries, (typeless_answer._WAITING_AND_ATTACHED, ())]:
        piano = _piano(conn, query, args)
        assert re.match(r"(SCAN|SEARCH) f USING (COVERING )?INDEX frames_asks_type\b", piano), piano
        assert "frame_stages_pending" not in piano, piano


def test_the_type_question_reads_the_written_folders(conn):
    """La domanda sul tipo in Da confermare legge la tabella scritta, non i frame."""
    piano = _piano(conn, typeless._WRITTEN)
    assert re.findall(r"(?:SCAN|SEARCH) (\w+)", piano) == ["t", "dc"], piano
