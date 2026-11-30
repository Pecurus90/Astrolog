"""Quanto pesa un pannello e cosa ne segue: il frame che apre un pannello accanto a un mosaico, il
pannello che cresce, il verdetto riscritto, il mosaico che si divide (`spine/mosaic.py`,
`mosaic_weight.py`, `mosaic_split.py`). Il banco e' quello di `test_mosaic.py`.
"""

from astrolog.spine import declarations as decl
from astrolog.spine import mosaic, mosaic_split
from astrolog.spine import mosaic_weight as weight
from test_mosaic import (
    ACCANTO_A_LONTANO,
    ALTRA_NOTTE,
    LONTANO,
    NOTTE,
    A,
    B,
    C,
    D,
    E,
    posa,
    prepara,
    proposti,
)


def pannello(conn, cielo, n, **kw):
    return [posa(conn, cielo, **kw) for _ in range(n)]


def forme(conn):
    return sorted((m["panels"], m["frames"]) for m in proposti(conn))


def pannello_di(conn, frame_id):
    return conn.execute("SELECT panel_id FROM frames WHERE id = ?", (frame_id,)).fetchone()[0]


def mosaico_di(conn, frame_id):
    return conn.execute(
        "SELECT p.mosaic_id FROM frames f JOIN panels p ON p.id = f.panel_id WHERE f.id = ?",
        (frame_id,),
    ).fetchone()[0]


def _strisce(conn, n, **kw):
    for cielo in (A, B, D, E):
        pannello(conn, cielo, n, **kw)


# --- il frame che apre un pannello accanto ---------------------------------------------------


def test_one_long_pose_beside_two_mosaics_counts_by_its_seconds(archivio):
    """Un frame solo su C, ma lungo quanto due e mezzo: per tempo conta, e lega."""
    prepara(archivio)
    _strisce(archivio, 5)
    posa(archivio, C, tempo=300.0)
    assert forme(archivio) == [(5, 21)]


def test_one_untimed_pose_weighs_as_one_frame(archivio):
    """Un frame che non dice il suo tempo si pesa a frame: uno contro due conta."""
    prepara(archivio)
    _strisce(archivio, 2)
    posa(archivio, C, tempo=None)
    assert forme(archivio) == [(5, 9)]


def test_one_untimed_pose_beside_long_panels_stays_out(archivio):
    """Uno contro cinque no: resta accanto, e non lega i due mosaici."""
    prepara(archivio)
    _strisce(archivio, 5)
    posa(archivio, C, tempo=None)
    assert forme(archivio) == [(2, 10), (2, 10)]


def test_a_pose_without_a_sky_does_not_stop_the_others_of_the_run(archivio):
    prepara(archivio)
    senza = posa(archivio, None)
    con = posa(archivio, A)
    archivio.execute("UPDATE frames SET panel_id = NULL")
    mosaic.place(archivio, [senza, con])
    assert pannello_di(archivio, senza) is None
    assert pannello_di(archivio, con) is not None


# --- il pannello che cresce --------------------------------------------------------------------


def test_a_panel_that_grows_binds_only_the_mosaics_it_touches(archivio):
    """Un altro mosaico alla stessa declinazione, lontano in ascensione retta, resta com'e', con la
    sua chiave: unito e diviso di nuovo la prenderebbe dal frame piu' vecchio, ripreso dopo."""
    prepara(archivio)
    _strisce(archivio, 5)
    (primo, *_) = pannello(archivio, LONTANO, 5, quando=ALTRA_NOTTE)
    pannello(archivio, ACCANTO_A_LONTANO, 5, quando=NOTTE)
    pannello(archivio, C, 2)
    assert forme(archivio) == [(2, 10), (5, 22)]
    chiave, impronta = archivio.execute(
        "SELECT m.key, s.fingerprint FROM frames f JOIN panels p ON p.id = f.panel_id"
        " JOIN mosaics m ON m.id = p.mosaic_id JOIN pipeline_frames s ON s.id = f.id"
        " WHERE f.id = ?",
        (primo,),
    ).fetchone()
    assert chiave == impronta


# --- il verdetto riscritto ---------------------------------------------------------------------


def test_a_panel_that_starts_counting_is_the_only_one_said_up(archivio):
    prepara(archivio)
    a = pannello(archivio, A, 2)
    b = pannello(archivio, B, 2)
    mosaico = mosaico_di(archivio, a[0])
    archivio.execute(
        "UPDATE panels SET counts_in_mosaic = 0 WHERE id = ?", (pannello_di(archivio, b[0]),)
    )
    flips = weight.weigh(archivio, [mosaico])
    assert flips == weight.Flips(up={pannello_di(archivio, b[0])})


def test_a_panel_that_stops_counting_is_the_only_one_said_down(archivio):
    prepara(archivio)
    a = pannello(archivio, A, 2)
    b = pannello(archivio, B, 2)
    mosaico = mosaico_di(archivio, a[0])
    archivio.execute("UPDATE frames SET exposure_s = 1 WHERE id IN (?, ?)", tuple(b))
    flips = weight.weigh(archivio, [mosaico])
    assert flips == weight.Flips(down={pannello_di(archivio, b[0])}, down_mosaics={mosaico})


# --- il mosaico che si divide ------------------------------------------------------------------


def _striscia_con_ponte(conn):
    """A-B e D-E legati da C; torna i pannelli in ordine e il mosaico."""
    prepara(conn)
    frames = [pannello(conn, cielo, 2)[0] for cielo in (A, B, C, D, E)]
    (mosaico,) = {mosaico_di(conn, f) for f in frames}
    return [pannello_di(conn, f) for f in frames], mosaico


def test_a_panel_that_does_not_count_goes_with_the_longest_panel(archivio, monkeypatch):
    """A-B ha piu' lavoro e tiene la riga; il pannello piu' lungo sta in D-E, e C, che non conta,
    va con lui."""
    (pa, pb, pc, pd, pe), mosaico = _striscia_con_ponte(archivio)
    archivio.execute("UPDATE panels SET counts_in_mosaic = 0 WHERE id = ?", (pc,))
    pesi = {pa: 0.25, pb: 0.25, pc: 0.05, pd: 0.3, pe: 0.15}
    monkeypatch.setattr(mosaic_split.mosaic_weight, "shares", lambda _works: pesi)
    (nuovo,) = mosaic_split.split(archivio, mosaico, {})
    righe = archivio.execute("SELECT id, mosaic_id FROM panels").fetchall()
    assert dict(righe) == {pa: mosaico, pb: mosaico, pc: nuovo, pd: nuovo, pe: nuovo}


def test_a_panel_without_a_weight_does_not_make_its_part_the_longest(archivio, monkeypatch):
    """D senza peso pesa zero: il pannello piu' lungo e' in A-B, e C resta con la riga."""
    (pa, pb, pc, pd, pe), mosaico = _striscia_con_ponte(archivio)
    archivio.execute("UPDATE panels SET counts_in_mosaic = 0 WHERE id = ?", (pc,))
    pesi = {pa: 0.25, pb: 0.25, pc: 0.05, pe: 0.15}
    monkeypatch.setattr(mosaic_split.mosaic_weight, "shares", lambda _works: pesi)
    (nuovo,) = mosaic_split.split(archivio, mosaico, {})
    righe = archivio.execute("SELECT id, mosaic_id FROM panels").fetchall()
    assert dict(righe) == {pa: mosaico, pb: mosaico, pc: mosaico, pd: nuovo, pe: nuovo}


def test_split_leaves_the_row_to_the_part_with_its_own_work(archivio, monkeypatch):
    """D-E ha piu' lavoro ma e' nato in questo giro: la riga resta ad A-B, D-E e' nuovo, e C va
    col pannello piu' lungo, D."""
    (pa, pb, pc, pd, pe), mosaico = _striscia_con_ponte(archivio)
    archivio.execute("UPDATE panels SET counts_in_mosaic = 0 WHERE id = ?", (pc,))
    pesi = {pa: 0.1, pb: 0.1, pc: 0.05, pd: 0.4, pe: 0.35}
    monkeypatch.setattr(mosaic_split.mosaic_weight, "shares", lambda _works: pesi)
    (nuovo,) = mosaic_split.split(archivio, mosaico, {pd: None, pe: None})
    righe = archivio.execute("SELECT id, mosaic_id FROM panels").fetchall()
    assert dict(righe) == {pa: mosaico, pb: mosaico, pc: nuovo, pd: nuovo, pe: nuovo}


def test_the_part_with_more_of_its_own_work_keeps_the_row(archivio):
    (pa, pb, _, pd, pe), mosaico = _striscia_con_ponte(archivio)
    pesi = {pa: 1.5, pd: 1.0}  # un pannello senza peso pesa zero
    assert mosaic_split._keeper(archivio, mosaico, [{pd, pe}, {pa}], pesi, {}) == {pa}


def test_work_a_merge_of_the_run_brought_is_not_the_mosaic_own(archivio):
    (pa, pb, _, pd, pe), mosaico = _striscia_con_ponte(archivio)
    pesi = {pa: 1.0, pb: 1.0, pd: 1.0, pe: 1.0}
    origine = {pa: mosaico + 1, pb: None}
    assert mosaic_split._keeper(archivio, mosaico, [{pa, pb}, {pd, pe}], pesi, origine) == {pd, pe}


def test_even_work_goes_to_the_part_holding_the_key_frame(archivio):
    """La chiave e' il frame piu' vecchio, su A."""
    (pa, pb, _, pd, pe), mosaico = _striscia_con_ponte(archivio)
    pesi = {pa: 1.0, pb: 1.0, pd: 1.0, pe: 1.0}
    assert mosaic_split._keeper(archivio, mosaico, [{pd, pe}, {pa, pb}], pesi, {}) == {pa, pb}


def test_a_part_whose_keys_are_all_taken_counts_up_from_two(archivio):
    (pa, *_), _ = _striscia_con_ponte(archivio)
    (impronta,) = archivio.execute(
        "SELECT s.fingerprint FROM frames f JOIN pipeline_frames s ON s.id = f.id"
        " WHERE f.panel_id = ? ORDER BY f.id LIMIT 1",
        (pa,),
    ).fetchone()
    for (altra,) in archivio.execute(
        "SELECT s.fingerprint FROM frames f JOIN pipeline_frames s ON s.id = f.id"
        " WHERE f.panel_id = ?",
        (pa,),
    ).fetchall():
        if altra != impronta:
            archivio.execute(
                "INSERT INTO mosaics(key, ra_deg, dec_deg, proposed) VALUES(?, 0, 0, '')", (altra,)
            )
    assert mosaic_split._fresh_key(archivio, [pa]) == f"{impronta}:2"
    decl.write_declaration(
        archivio, decl.EntityType.MOSAIC, f"{impronta}:2", decl.MOSAIC_FIELD, decl.MosaicAnswer.NO
    )
    assert mosaic_split._fresh_key(archivio, [pa]) == f"{impronta}:3"
    archivio.execute(
        "INSERT INTO mosaics(key, ra_deg, dec_deg, proposed) VALUES(?, 0, 0, '')",
        (f"{impronta}:3",),
    )
    decl.write_declaration(
        archivio, decl.EntityType.MOSAIC, f"{impronta}:3", decl.MOSAIC_FIELD, decl.MosaicAnswer.NO
    )
    assert mosaic_split._fresh_key(archivio, [pa]) == f"{impronta}:4"
