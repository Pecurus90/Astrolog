"""La domanda della prima lettura (planner.md, "Progetti dall'archivio", passo 44.1).

Dopo la prima lettura si chiede una volta quali oggetti gia' ripresi sono progetti finiti: una
riga per oggetto e setup senza progetto, con un frame letto in quella lettura. Le scrive chi
scrive i frame dei progetti (`project_frames.write`), con le ore per filtro e l'inquadratura del
progetto che nascerebbe da «In corso».
"""

import pytest

from astrolog.clock import now_iso
from astrolog.spine import gear_usage, project_offers
from astrolog.spine.project_offers import Sky, framing_of
from conftest import folder_read, insert_frame, one, rows, sky_solved
from group_bench import attrezzo, filtro, prepara

CHIAVE = "Askar 103Apo|ASI2600MM|560.0"
M31 = (10.6847, 41.2690)
CAMPO = (1.6, 1.07)
PRIMA, DOPO = "2026-10-01T10:00:00Z", "2026-11-01T10:00:00Z"
FINE = "2026-10-01T12:00:00Z"


def test_the_framing_sits_on_the_median_centre_turned_as_the_frames():
    """Centro mediano e angolo del progetto = meno l'angolo del WCS, modulo 180 (misurato sugli
    spigoli di 3 frame veri di 2 setup): CROTA2 46,68 diventa 133,32."""
    cieli = [Sky(10.68, 41.27, 46.68, False), Sky(10.70, 41.26, 46.70, False)]
    f = framing_of([*cieli, Sky(10.69, 41.28, 46.66, False)], CAMPO)
    assert f is not None
    assert (round(f.ra_deg, 2), round(f.dec_deg, 2)) == (10.69, 41.27)
    assert f.rotation_deg == pytest.approx(133.32, abs=0.01)
    assert (f.cols, f.rows, f.overlap_pct) == (1, 1, 20.0)


def test_angles_either_side_of_zero_average_to_zero_not_ninety():
    """Media assiale (Mardia & Jupp 9.3): 179 e 1 sono lo stesso campo girato di 2 gradi."""
    f = framing_of([Sky(10.68, 41.27, 1.0, False), Sky(10.68, 41.27, 179.0, False)], CAMPO)
    assert f is not None and f.rotation_deg == pytest.approx(0.0, abs=0.01)


def test_right_ascension_wraps_around_zero():
    f = framing_of([Sky(359.9, 10.0, 0.0, False), Sky(0.1, 10.0, 0.0, False)], CAMPO)
    assert f is not None and min(f.ra_deg, 360 - f.ra_deg) == pytest.approx(0.0, abs=1e-6)


@pytest.mark.parametrize(
    ("cieli", "campo"),
    [
        ([], CAMPO),
        ([Sky(*M31, 0.0, False)], None),
        ([Sky(*M31, 0.0, True)], CAMPO),
        ([Sky(*M31, None, False)], CAMPO),
        ([Sky(*M31, 0.0, False), Sky(M31[0] + 3.0, M31[1], 0.0, False)], CAMPO),
    ],
    ids=["nessun cielo", "campo ignoto", "specchiato", "senza angolo", "uno fuori dal campo"],
)
def test_without_a_field_that_holds_every_frame_there_is_no_framing(cieli, campo):
    """Senza inquadratura i frame contano per nome: nessuna ora fatta si perde nel passaggio."""
    assert framing_of(cieli, campo) is None


def _lettura(conn, fine=FINE, gesto=1, aperta=False):
    folder_read(conn, fine, gesture=gesto, still_open=aperta)


_n = iter(range(10_000))


def _frame(conn, rig, *, oggetto=1, filtro_id=None, posa=300.0, cielo=M31, letto=PRIMA, **altro):
    f = insert_frame(
        conn, f"fp-{next(_n)}", object_id=oggetto, rig_id=rig, filter_id=filtro_id,
        exposure_s=posa, created_at=letto, **altro,
    )  # fmt: skip
    if cielo is not None:
        sky_solved(conn, f, *cielo, width=CAMPO[0], height=CAMPO[1])
    return f


def _offerte(conn):
    return {
        (r["catalog_slug"], r["rig_key"]): r for r in rows(conn, "SELECT * FROM project_offers")
    }


def _ore(conn):
    return {
        r["filter_key"]: (r["frames"], r["integration_s"])
        for r in rows(conn, "SELECT * FROM project_offer_hours")
    }


@pytest.fixture
def banco(conn):
    prepara(conn)
    o = attrezzo(conn, "optics", "Askar 103Apo")
    c = attrezzo(conn, "camera", "ASI2600MM")
    rig = conn.execute(
        "INSERT INTO rigs(optics_id, camera_id, focal_mm, detected, created_at)"
        " VALUES(?, ?, 560.0, 1, ?)",
        (o, c, now_iso()),
    ).lastrowid
    return conn, rig


def test_the_first_reading_ends_when_every_folder_of_its_gesture_closed(conn):
    assert project_offers.first_reading_end(conn) is None
    _lettura(conn, fine="2026-10-01T11:00:00Z")
    _lettura(conn, aperta=True)
    assert project_offers.first_reading_end(conn) is None  # la seconda cartella legge ancora
    conn.execute(
        "UPDATE pipeline_scans SET ended_at = ?, status = 'ok' WHERE ended_at IS NULL", (FINE,)
    )
    assert project_offers.first_reading_end(conn) == FINE
    _lettura(conn, fine="2026-12-01T00:00:00Z", gesto=2)  # un gesto dopo non la sposta
    assert project_offers.first_reading_end(conn) == FINE


def test_a_pair_read_in_the_first_reading_is_asked_with_its_hours_and_framing(banco):
    """Ore per filtro come quelle di un progetto: lo scartato e' fuori dalle ore."""
    conn, rig = banco
    _lettura(conn)
    ha, oiii = filtro(conn, "Ha"), filtro(conn, "OIII")
    _frame(conn, rig, filtro_id=ha, local_night="2026-09-20")
    _frame(conn, rig, filtro_id=ha, local_night="2026-09-27")
    _frame(conn, rig, filtro_id=oiii, posa=600.0, local_night="2026-09-21")
    _frame(conn, rig, filtro_id=oiii, set_aside="deleted", local_night="2026-09-30")

    gear_usage.write(conn)

    o = _offerte(conn)[("m-31", CHIAVE)]
    assert (o["rig_id"], o["frames"], o["integration_s"], o["last_night"], o["asked"]) == (
        rig, 3, 1200.0, "2026-09-27", 1,
    )  # fmt: skip
    assert (o["ra_deg"], o["dec_deg"]) == pytest.approx(M31)
    assert o["rotation_deg"] == 0.0
    assert _ore(conn) == {"ha": (2, 600.0), "oiii": (1, 600.0)}


@pytest.mark.parametrize("caso", ["con progetto", "tutti scartati"])
def test_these_pairs_have_no_row(banco, caso):
    """Ha gia' un progetto (le ore sono sue); nessun frame che conta."""
    conn, rig = banco
    _lettura(conn)
    _frame(conn, rig, set_aside="deleted" if caso == "tutti scartati" else None)
    if caso == "con progetto":
        conn.execute(
            "INSERT INTO projects (catalog_slug, rig_key, created_at) VALUES ('m-31', ?, 'ora')",
            (CHIAVE,),
        )

    gear_usage.write(conn)

    assert _offerte(conn) == {}


@pytest.mark.parametrize("caso", ["letto dopo", "mosaico", "lettura aperta"])
def test_these_pairs_are_written_but_not_asked(banco, caso):
    """Il Planner aperto dall'Archivio le legge (44.3); la domanda no: nessun frame della prima
    lettura, un mosaico (un campo solo ne dividerebbe i pannelli), la prima lettura aperta."""
    conn, rig = banco
    _lettura(conn, aperta=caso == "lettura aperta")
    _frame(
        conn, rig,
        letto=DOPO if caso == "letto dopo" else PRIMA,
        mosaic_key="mk" if caso == "mosaico" else None,
    )  # fmt: skip

    gear_usage.write(conn)

    o = _offerte(conn)[("m-31", CHIAVE)]
    assert (o["asked"], o["frames"]) == (0, 1)
    assert (o["ra_deg"] is None) == (caso == "mosaico")


def test_nights_are_the_distinct_nights_of_the_frames_that_count(banco):
    """Lo scartato non porta la sua notte; nessuna notte nota: NULL, mai «in 0 notti»."""
    conn, rig = banco
    _lettura(conn)
    _frame(conn, rig, local_night="2026-09-20")
    _frame(conn, rig, local_night="2026-09-20")
    _frame(conn, rig, local_night="2026-09-21")
    _frame(conn, rig, local_night="2026-09-22", set_aside="deleted")
    _frame(conn, rig, oggetto=2)

    gear_usage.write(conn)

    offerte = _offerte(conn)
    assert offerte[("m-31", CHIAVE)]["nights"] == 2
    assert [o["nights"] for k, o in offerte.items() if k[0] != "m-31"] == [None]


def test_a_frame_set_aside_does_not_move_the_framing(banco):
    """Messo da parte (magari perche' puntato male): ne' il centro ne' il campo lo seguono."""
    conn, rig = banco
    _lettura(conn)
    _frame(conn, rig)
    _frame(conn, rig, cielo=(M31[0] + 3.0, M31[1]), set_aside="deleted")

    gear_usage.write(conn)

    o = _offerte(conn)[("m-31", CHIAVE)]
    assert (o["ra_deg"], o["dec_deg"]) == pytest.approx(M31)


def test_a_pair_with_one_frame_from_the_first_reading_brings_all_its_hours(banco):
    """Chi entra lo decide la prima lettura; le ore sono tutte, come le conterebbe il progetto."""
    conn, rig = banco
    _lettura(conn)
    _frame(conn, rig)
    _frame(conn, rig, letto=DOPO)

    gear_usage.write(conn)

    assert _offerte(conn)[("m-31", CHIAVE)]["frames"] == 2


def test_a_body_is_not_asked(banco):
    """Un corpo mobile non ha un progetto fisso (planner.md, Sistema solare)."""
    conn, rig = banco
    _lettura(conn)
    conn.execute("UPDATE objects SET catalog_slug = 'body:moon' WHERE id = 1")
    _frame(conn, rig)

    gear_usage.write(conn)

    assert _offerte(conn) == {}


def test_the_question_waits_for_the_sky(banco):
    """Finche' ASTAP o i passi dopo hanno frame da fare, gli oggetti si stanno ancora nominando."""
    conn, rig = banco
    _lettura(conn)
    f = _frame(conn, rig)
    gear_usage.write(conn)
    assert project_offers.asked(conn)

    conn.execute(
        "INSERT INTO frame_stages (frame_id, stage, status, updated_at)"
        " VALUES (?, 'identify', 'pending', 'ora')",
        (f,),
    )
    assert not project_offers.asked(conn)
    assert one(conn, "SELECT COUNT(*) FROM project_offers") == 1
