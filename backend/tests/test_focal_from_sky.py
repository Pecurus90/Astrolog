"""La focale di un frame si misura dal cielo, e l'header e' il ripiego (ADR 0016).

Dopo una soluzione la focale e' `206,265 x pixel / scala`: e' quella vera del treno ottico, col
riduttore dentro, che `FOCALLEN` spesso non dice. Il setup nasce dall'header prima del cielo;
il cielo lo corregge quando la misura non e' quella del setup. La soluzione la scrive la pipeline
(`pipeline_solutions`, con `measured_focal_mm` se la scheda dice il pixel); qui si scrive a mano
(`sky_solved`) e si guarda cosa ne fa `normalize`.
"""

import threading

from astrolog.api import instrument_answer
from astrolog.db.connect import connect
from astrolog.spine import gear, gear_create
from astrolog.spine import run as run_mod
from astrolog.spine.normalize import normalize_frames
from astrolog.spine.stages import StageName
from astrolog.units import focal_from_scale
from astrolog.vocab.instruments import InstrumentKind
from conftest import scan, sky_solved, write_light

PIXEL = 3.76


def _scala(focal_mm, pixel_um=PIXEL):
    """La scala che ASTAP misura per un treno ottico a quella focale, in secondi d'arco."""
    return 206.265 * pixel_um / focal_mm


def _cielo(conn, focal_mm, pixel_um=PIXEL, *, card_pixel=None):
    """Ogni frame risolto a quella focale; `card_pixel` e' il pixel della scheda (`XPIXSZ`), da
    cui la pipeline scrive la focale misurata accanto alla soluzione."""
    scala = _scala(focal_mm, pixel_um)
    misurata = focal_from_scale(card_pixel, scala)
    for (frame_id,) in conn.execute("SELECT id FROM frames ORDER BY id").fetchall():
        sky_solved(conn, frame_id, 10.5, 41.2, scale=scala, focal=misurata)


def _archivio(tmp_path, n=3, **header):
    root = tmp_path / "lib"
    for i in range(n):
        write_light(
            root / f"{i}.fits", date=f"2024-05-17T2{i}:00:00", INSTRUME="ZWO ASI2600MM", **header
        )
    return root


def _gira(conn, root, misurata, *, card_pixel=PIXEL):
    scan(conn, root)
    list(normalize_frames(conn))
    _cielo(conn, misurata, card_pixel=card_pixel)
    list(normalize_frames(conn))  # la soluzione lo rimanda qui (schema `asks_type_sky_in`)


def _focali(conn):
    sql = "SELECT r.focal_mm FROM frames f JOIN rigs r ON r.id = f.rig_id ORDER BY f.id"
    return [r[0] for r in conn.execute(sql)]


def _da_rifare(conn):
    return conn.execute(
        "SELECT COUNT(*) FROM frame_stages WHERE stage = 'normalize' AND status != 'done'"
    ).fetchone()[0]


def test_the_focal_is_the_pixel_over_the_scale():
    """206,265 x 3,76 / 1,3849 = 560 mm, arrotondata al millimetro; senza pixel o scala, niente."""
    assert focal_from_scale(PIXEL, 206.265 * PIXEL / 560.4) == 560
    assert focal_from_scale(None, 1.38) is None
    assert focal_from_scale(PIXEL, None) is None


def test_the_sky_writes_the_measured_focal_next_to_the_solution(db_path, tmp_path):
    conn = connect(db_path)
    _gira(conn, _archivio(tmp_path, FOCALLEN=560.0, XPIXSZ=PIXEL), 562.3)
    assert [r[0] for r in conn.execute("SELECT measured_focal_mm FROM frame_sky")] == [562] * 3


def test_a_reducer_the_header_does_not_say_moves_the_frames_to_the_true_focal(db_path, tmp_path):
    """L'header dice la focale nativa, 700; col riduttore 0,8x il cielo misura 560: i frame
    vanno al setup della focale vera, e quello dell'header non ha piu' frame."""
    conn = connect(db_path)
    _gira(conn, _archivio(tmp_path, FOCALLEN=700.0, XPIXSZ=PIXEL), 560.0)
    assert _focali(conn) == [560] * 3
    vuoti = conn.execute(
        "SELECT COUNT(*) FROM rigs r"
        " WHERE NOT EXISTS (SELECT 1 FROM frames f WHERE f.rig_id = r.id)"
    ).fetchone()[0]
    assert vuoti == 0


def test_the_frames_the_sky_sends_back_are_redone_in_the_same_run(db_path, tmp_path):
    """Dopo il giro del solve `normalize` gira sul thread della pipeline (`run.after_the_sky`): il
    frame rimandato si rifa' nello stesso giro, non al prossimo avvio, e `identify` lo trova
    pronto."""
    conn = connect(db_path)
    scan(conn, _archivio(tmp_path, FOCALLEN=700.0, XPIXSZ=PIXEL))
    list(normalize_frames(conn))
    _cielo(conn, 560.0, card_pixel=PIXEL)
    run_mod.after_the_sky(conn, threading.Event())
    assert (_da_rifare(conn), _focali(conn)) == (0, [560] * 3)


def test_a_measure_within_the_tolerance_keeps_the_rig_and_redoes_nothing(db_path, tmp_path):
    """Header 560, cielo 562: e' lo stesso setup. Il giro che la soluzione rimanda a `normalize`
    non sposta niente e non ne chiede un altro."""
    conn = connect(db_path)
    root = _archivio(tmp_path, FOCALLEN=560.0, XPIXSZ=PIXEL)
    scan(conn, root)
    list(normalize_frames(conn))
    prima = _focali(conn)
    setup = conn.execute("SELECT COUNT(*) FROM rigs").fetchone()[0]
    _cielo(conn, 562.0, card_pixel=PIXEL)
    list(normalize_frames(conn))
    assert (_da_rifare(conn), _focali(conn)) == (0, prima)
    assert conn.execute("SELECT COUNT(*) FROM rigs").fetchone()[0] == setup


def test_without_a_pixel_the_header_focal_stays(db_path, tmp_path):
    """Senza `XPIXSZ` ne' pixel della camera la focale non si misura: resta quella dell'header."""
    conn = connect(db_path)
    _gira(conn, _archivio(tmp_path, FOCALLEN=700.0), 560.0, card_pixel=None)
    assert (
        conn.execute(
            "SELECT COUNT(*) FROM frame_sky WHERE measured_focal_mm IS NOT NULL"
        ).fetchone()[0]
        == 0
    )
    assert _focali(conn) == [700] * 3


def test_a_frame_without_a_header_focal_takes_the_measured_one(db_path, tmp_path):
    """L'header non dice la focale: il setup nasce senza, e il cielo gliela da'."""
    conn = connect(db_path)
    _gira(conn, _archivio(tmp_path, XPIXSZ=PIXEL), 560.0)
    assert _focali(conn) == [560] * 3


def test_without_xpixsz_the_camera_card_pixel_times_the_binning_measures(db_path, tmp_path):
    """L'header non dice il pixel ma la scheda della camera si': il pixel fisico per il binning
    (2 x 3,76) da' la focale vera; senza il binning la misura uscirebbe la meta'. La misura la fa
    `normalize` dalla scala, perche' la pipeline senza pixel non scrive una focale."""
    conn = connect(db_path)
    root = _archivio(tmp_path, FOCALLEN=700.0, XBINNING=2)
    scan(conn, root)
    list(normalize_frames(conn))
    conn.execute("UPDATE instruments SET pixel_size_um = ? WHERE kind = 'camera'", (PIXEL,))
    _cielo(conn, 560.0, pixel_um=2 * PIXEL)
    list(normalize_frames(conn))
    assert _focali(conn) == [560] * 3


def test_merged_into_a_camera_with_another_pixel_the_frames_measure_with_it(db_path, tmp_path):
    """Unita la camera dei frame a una dal pixel 3,9, la coda che la rotta fa ripartire li
    riaggancia al setup e misura la focale col 3,9 (Issue #64)."""
    conn = connect(db_path)
    scan(conn, _archivio(tmp_path, FOCALLEN=700.0, XBINNING=1))
    list(normalize_frames(conn))
    grafia = conn.execute("SELECT id FROM instruments WHERE kind = 'camera'").fetchone()[0]
    gear.declare_instrument(conn, grafia, {"pixel_size_um": PIXEL})
    _cielo(conn, 560.0, pixel_um=3.9)  # il cielo c'era gia': la scala e' quella del 3,9
    list(normalize_frames(conn))
    now = "2024-06-01T12:00:00+00:00"
    tenuta = gear_create.instrument(conn, InstrumentKind.CAMERA, "ASI 2600", now, detected=False)
    gear.declare_instrument(conn, tenuta, {"pixel_size_um": 3.9})
    assert instrument_answer.merge(conn, grafia, tenuta, now)
    conn.commit()
    for _, factory in run_mod.queue(db_path, [StageName.NORMALIZE]):  # come `api/gear_write`
        list(factory())
    assert _focali(conn) == [560] * 3


def test_the_pixel_you_write_on_the_camera_measures_too(db_path, tmp_path):
    """Il pixel scritto in Attrezzatura sta fra le dichiarazioni, non nella colonna dei file:
    `normalize` lo legge come la pagina, la tua parola sopra i file (Issue #62)."""
    conn = connect(db_path)
    root = _archivio(tmp_path, FOCALLEN=700.0, XBINNING=1)
    scan(conn, root)
    list(normalize_frames(conn))
    camera = conn.execute("SELECT id FROM instruments WHERE kind = 'camera'").fetchone()[0]
    gear.declare_instrument(conn, camera, {"pixel_size_um": PIXEL})
    _cielo(conn, 560.0)
    list(normalize_frames(conn))
    assert _focali(conn) == [560] * 3
