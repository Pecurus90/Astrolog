"""Un mosaico confermato e' una coppia sola (passo 44.3, C4c2a).

I pannelli di un mosaico sono oggetti diversi (archivio.md, i quattro di IC 405): con la risposta
`catalog:<slug>` i loro frame vanno nella coppia (quello slug, setup), per progetto e Planner.
Nessuna ora si perde: un progetto gia' sull'oggetto del pannello tiene i suoi frame; un frame
fuori dal progetto del mosaico torna al suo oggetto.
"""

import pytest

from astrolog.clock import now_iso
from astrolog.spine import gear_usage
from conftest import insert_frame, rows, sky_solved
from group_bench import attrezzo, prepara

CHIAVE = "Askar 103Apo|ASI2600MM|560.0"
M31 = (10.6847, 41.2690)
CAMPO = (1.6, 1.07)
LONTANO = (M31[0] + 5.0, M31[1])

_n = iter(range(10_000))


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
    conn.execute(
        "INSERT INTO catalog_entries"
        "(slug, name, ra_deg, dec_deg, x, y, z, constellation, type_code)"
        " VALUES('ic-405', 'IC 405', 79.0, 34.3, 0.15, 0.80, 0.56, 'Aur', 'NEB')"
    )
    return conn, rig


def _risposta(conn, valore, chiave="mk"):
    conn.execute(
        "INSERT INTO declarations (entity_type, entity_key, field, value, created_at)"
        " VALUES ('mosaic', ?, 'answer', ?, ?)",
        (chiave, valore, now_iso()),
    )


def _frame(conn, rig, *, oggetto: int | None = 1, cielo=M31, mosaico="mk"):
    f = insert_frame(
        conn, f"fp-{next(_n)}", object_id=oggetto, rig_id=rig, exposure_s=300.0,
        mosaic_key=mosaico,
    )  # fmt: skip
    sky_solved(conn, f, *cielo, width=CAMPO[0], height=CAMPO[1])
    return f


def _offerte(conn):
    return {
        r["catalog_slug"]: r["frames"]
        for r in rows(conn, "SELECT * FROM project_offers WHERE rig_key = ?", (CHIAVE,))
    }


def _progetto(conn, slug, framing=None):
    sky = framing or (None, None, None)
    return conn.execute(
        "INSERT INTO projects (catalog_slug, rig_key, ra_deg, dec_deg, rotation_deg, created_at)"
        " VALUES (?, ?, ?, ?, ?, 'ora')",
        (slug, CHIAVE, *sky),
    ).lastrowid


def _di(conn, progetto):
    return {
        r["frame_id"]
        for r in rows(conn, "SELECT frame_id FROM project_frames WHERE project_id = ?", (progetto,))
    }


def test_a_confirmed_mosaic_is_one_pair_of_its_answer(banco):
    """Due pannelli identificati come m-31 e m-45, risposta IC 405: una riga, le ore di tutti."""
    conn, rig = banco
    _risposta(conn, "catalog:ic-405")
    _frame(conn, rig, oggetto=1)
    _frame(conn, rig, oggetto=2)

    gear_usage.write(conn)

    assert _offerte(conn) == {"ic-405": 2}


def test_a_mosaic_frame_without_an_object_counts_in_the_mosaic(banco):
    """La chiave sta su ogni frame del pannello, anche senza oggetto: l'Archivio lo conta."""
    conn, rig = banco
    _risposta(conn, "catalog:ic-405")
    _frame(conn, rig, oggetto=1)
    _frame(conn, rig, oggetto=None)

    gear_usage.write(conn)

    assert _offerte(conn) == {"ic-405": 2}


@pytest.mark.parametrize(
    "valore", ["name:Il mio mosaico", "catalog:sh2-999", None], ids=["nome", "sparito", "nessuna"]
)
def test_without_a_catalog_answer_the_panels_keep_their_objects(banco, valore):
    """Un nome scritto non fa un progetto (`projects.catalog_slug`); uno slug che il catalogo non ha
    piu' aprirebbe un Planner vuoto: i frame restano coi loro oggetti, come prima."""
    conn, rig = banco
    if valore is not None:
        _risposta(conn, valore)
    _frame(conn, rig, oggetto=1)
    _frame(conn, rig, oggetto=2)

    gear_usage.write(conn)

    assert _offerte(conn) == {"m-31": 1, "m-45": 1}


def test_a_project_on_a_panel_object_keeps_its_frames(banco):
    """Nato da «In corso» prima del si' al mosaico: il si' non lo svuota."""
    conn, rig = banco
    _risposta(conn, "catalog:ic-405")
    _frame(conn, rig, oggetto=1)
    suo = _frame(conn, rig, oggetto=2)
    progetto = _progetto(conn, "m-45")

    gear_usage.write(conn)

    assert _di(conn, progetto) == {suo}
    assert _offerte(conn) == {"ic-405": 1}


def test_the_mosaic_project_takes_the_panels_inside_its_field(banco):
    """Il progetto del mosaico prende i frame dei pannelli; senza inquadratura, tutti."""
    conn, rig = banco
    _risposta(conn, "catalog:ic-405")
    a = _frame(conn, rig, oggetto=1)
    b = _frame(conn, rig, oggetto=2, cielo=LONTANO)
    progetto = _progetto(conn, "ic-405")

    gear_usage.write(conn)

    assert _di(conn, progetto) == {a, b}
    assert _offerte(conn) == {}


def test_a_frame_outside_the_mosaic_project_goes_back_to_its_object(banco):
    """Un progetto del mosaico 1x1 su un pannello solo: l'altro pannello non si perde."""
    conn, rig = banco
    _risposta(conn, "catalog:ic-405")
    dentro = _frame(conn, rig, oggetto=1)
    _frame(conn, rig, oggetto=2, cielo=LONTANO)
    progetto = _progetto(conn, "ic-405", (*M31, 0.0))

    gear_usage.write(conn)

    assert _di(conn, progetto) == {dentro}
    assert _offerte(conn) == {"m-45": 1}


def test_a_frame_outside_the_mosaic_project_without_an_object_is_not_counted(banco):
    """Senza oggetto non ha una coppia sua: resta nella riga del mosaico in Archivio."""
    conn, rig = banco
    _risposta(conn, "catalog:ic-405")
    _frame(conn, rig, oggetto=None, cielo=LONTANO)
    progetto = _progetto(conn, "ic-405", (*M31, 0.0))

    gear_usage.write(conn)

    assert _di(conn, progetto) == set()
    assert _offerte(conn) == {}
