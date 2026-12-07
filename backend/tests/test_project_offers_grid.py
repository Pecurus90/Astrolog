"""La griglia di un mosaico dai suoi frame (passo 44.3, C4c2b; DECISIONI v83 riga 43 (c)).

I pannelli si leggono dai frame: un centro per pannello (`panel_id`), le colonne e le righe dai
centri allineati sul piano del mosaico, il passo dalla distanza fra pannelli vicini, la
sovrapposizione = 1 - passo/lato (N.I.N.A., `FramingAssistantVM.cs`). Se i frame non reggono una
griglia sola non c'e' griglia: i frame contano per nome, nessuna ora si perde.
"""

import pytest

from astrolog.clock import now_iso
from astrolog.spine import gear_usage
from astrolog.spine.project_offers import Sky, mosaic_framing
from astrolog.spine.project_panels import Framing, panel_centers, shift
from conftest import insert_frame, rows, sky_solved
from group_bench import attrezzo, prepara

CAMPO = (1.6, 1.07)
CENTRO = (79.0, 34.3)
CHIAVE = "Askar 103Apo|ASI2600MM|560.0"


def _cieli(cols, rows_, overlap=20.0, rotation=30.0, *, mancano=(), angolo=None):
    """Due frame per pannello, sul centro che N.I.N.A. darebbe; CROTA2 = meno la rotazione."""
    f = Framing(*CENTRO, rotation, cols, rows_, overlap)
    crota = -rotation % 180 if angolo is None else angolo
    return [
        Sky(ra + d, dec, crota, False, panel=n)
        for n, (ra, dec) in enumerate(panel_centers(f, *CAMPO), start=1)
        if n not in mancano
        for d in (0.0, 0.01)
    ]


@pytest.mark.parametrize(("cols", "rows_", "overlap"), [(2, 2, 20.0), (3, 1, 15.0), (1, 2, 30.0)])
def test_the_grid_comes_back_from_its_panels(cols, rows_, overlap):
    f = mosaic_framing(_cieli(cols, rows_, overlap), CAMPO)
    assert f is not None
    assert (f.cols, f.rows, f.overlap_pct) == (cols, rows_, overlap)
    assert (f.ra_deg, f.dec_deg) == pytest.approx(CENTRO, abs=0.01)
    assert f.rotation_deg == pytest.approx(30.0, abs=0.01)


def test_one_panel_is_the_field_of_its_frames():
    """Un mosaico confermato con un pannello solo: 1 x 1 sul centro mediano, come senza mosaico."""
    f = mosaic_framing(_cieli(1, 1), CAMPO)
    assert f is not None and (f.cols, f.rows) == (1, 1)


def test_a_missing_corner_keeps_the_grid():
    """2 x 2 senza un angolo: colonne e righe le dicono gli altri tre."""
    f = mosaic_framing(_cieli(2, 2, mancano=(4,)), CAMPO)
    assert f is not None and (f.cols, f.rows) == (2, 2)


def test_a_frame_without_a_panel_outside_does_not_cancel_the_grid():
    """Un frame fuori dal mosaico (senza pannello) torna al suo oggetto al momento del progetto."""
    lontano = Sky(CENTRO[0] + 8.0, CENTRO[1], -30.0 % 180, False)
    f = mosaic_framing([*_cieli(2, 1), lontano], CAMPO)
    assert f is not None and (f.cols, f.rows) == (2, 1)


@pytest.mark.parametrize(
    ("cieli", "campo"),
    [
        (_cieli(2, 2), None),
        (_cieli(2, 2, angolo=None)[:3] + [Sky(*CENTRO, None, False, panel=1)], CAMPO),
        ([*_cieli(2, 1), Sky(*CENTRO, -30.0 % 180, True, panel=1)], CAMPO),
        (_cieli(2, 1) + [Sky(*CENTRO, (-30.0 + 5.0) % 180, False, panel=1)], CAMPO),
        (_cieli(3, 1, mancano=(2,)), CAMPO),
        (_cieli(7, 1, overlap=10.0), CAMPO),
        ([Sky(*CENTRO, 150.0, False)], CAMPO),
    ],
    ids=[
        "campo ignoto",
        "senza angolo",
        "specchiato",
        "girato di 5 gradi",
        "due a due passi",
        "oltre il tetto",
        "nessun pannello",
    ],
)
def test_no_grid_when_the_frames_cannot_hold_one(cieli, campo):
    """Rotazione: tolleranza 1 grado (N.I.N.A. `rotationTolerance`); due pannelli a due passi non
    dicono il passo; oltre 6 per lato il tetto delle rotte."""
    assert mosaic_framing(cieli, campo) is None


def test_two_axes_that_disagree_have_no_grid():
    """Sovrapposizione 10% in larghezza e 40% in altezza: non e' una griglia di N.I.N.A."""
    f = Framing(*CENTRO, 30.0, 1, 1, 20.0)
    passi = [(0.0, 0.0), (CAMPO[0] * 0.9, 0.0), (0.0, CAMPO[1] * 0.6)]
    cieli = [Sky(*shift(f, x, y), 150.0, False, panel=n) for n, (x, y) in enumerate(passi)]
    assert mosaic_framing(cieli, CAMPO) is None


# -- la coppia scritta ----------------------------------------------------------------------------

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
    conn.execute(
        "INSERT INTO declarations (entity_type, entity_key, field, value, created_at)"
        " VALUES ('mosaic', 'mk', 'answer', 'catalog:ic-405', ?)",
        (now_iso(),),
    )
    return conn, rig


def _pannello(conn, ra, dec):
    return conn.execute(
        "INSERT INTO panels (ra_deg, dec_deg, radius_deg) VALUES (?, ?, 1.0)", (ra, dec)
    ).lastrowid


def _mosaico(conn, rig, cols, rows_):
    """Un frame per pannello, ognuno di un oggetto diverso, chiave e pannello del mosaico."""
    f = Framing(*CENTRO, 30.0, cols, rows_, 20.0)
    for n, (ra, dec) in enumerate(panel_centers(f, *CAMPO), start=1):
        fid = insert_frame(
            conn, f"fp-{next(_n)}", object_id=1 + n % 2, rig_id=rig, exposure_s=300.0,
            mosaic_key="mk", panel_id=_pannello(conn, ra, dec),
        )  # fmt: skip
        sky_solved(conn, fid, ra, dec, rotation=150.0, width=CAMPO[0], height=CAMPO[1])


def test_the_offer_of_a_confirmed_mosaic_carries_its_grid(banco):
    conn, rig = banco
    _mosaico(conn, rig, 2, 2)

    gear_usage.write(conn)

    (o,) = rows(conn, "SELECT * FROM project_offers WHERE rig_key = ?", (CHIAVE,))
    assert (o["catalog_slug"], o["frames"]) == ("ic-405", 4)
    assert (o["cols"], o["rows"], o["overlap_pct"]) == (2, 2, 20.0)
    assert (o["ra_deg"], o["dec_deg"]) == pytest.approx(CENTRO, abs=0.01)
    assert o["rotation_deg"] == pytest.approx(30.0, abs=0.01)


def test_a_mosaic_answered_with_a_name_has_no_grid(banco):
    """Risposta `name:`: i frame tornano ai loro oggetti, ognuno senza inquadratura (come prima)."""
    conn, rig = banco
    conn.execute("UPDATE declarations SET value = 'name:Testa' WHERE entity_key = 'mk'")
    _mosaico(conn, rig, 2, 2)

    gear_usage.write(conn)

    offerte = rows(conn, "SELECT * FROM project_offers WHERE rig_key = ?", (CHIAVE,))
    assert len(offerte) == 2
    assert all(o["ra_deg"] is None and (o["cols"], o["rows"]) == (1, 1) for o in offerte)


def test_an_offer_without_a_grid_is_one_panel(banco):
    """Il default dello schema: senza inquadratura 1 x 1 al 20% (come `projects`)."""
    conn, rig = banco
    fid = insert_frame(conn, "fp-solo", object_id=1, rig_id=rig, exposure_s=300.0, mosaic_key="mk")
    sky_solved(conn, fid, *CENTRO, width=CAMPO[0], height=CAMPO[1])

    gear_usage.write(conn)

    (o,) = rows(conn, "SELECT * FROM project_offers WHERE rig_key = ?", (CHIAVE,))
    assert (o["ra_deg"], o["cols"], o["rows"], o["overlap_pct"]) == (None, 1, 1, 20.0)
