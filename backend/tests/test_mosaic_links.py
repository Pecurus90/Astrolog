"""Chi lega chi, quando qualcosa cambia: il pannello ponte che sparisce, il pannello che non conta,
quello che comincia a contare (Issue #16, passo 40.10). Il legame si rivede solo nel mosaico dove
un pannello e' sparito, ha smesso o ha cominciato a contare (Marco, 29/11/2026). Il banco e' quello
di `test_mosaic.py`.
"""

from astrolog.spine import declarations as decl
from astrolog.spine import mosaic, typeless_answer
from test_mosaic import SI, A, B, C, D, E, chiave_di, posa, prepara, proposti


def pannello(conn, cielo, n):
    return [posa(conn, cielo) for _ in range(n)]


def forme(conn):
    return sorted((m["panels"], m["frames"], m["answer"]) for m in proposti(conn))


def togli(conn, frame_ids):
    typeless_answer.detach(conn, frame_ids)
    mosaic.place(conn, [])


def test_a_mosaic_that_loses_its_bridge_is_two_mosaics(archivio):
    """Una striscia di cinque pannelli: tolto quello di mezzo, A-B e D-E non si toccano piu'."""
    prepara(archivio)
    for cielo in (A, B, D, E):
        pannello(archivio, cielo, 2)
    ponte = pannello(archivio, C, 2)
    assert forme(archivio) == [(5, 10, None)]

    togli(archivio, ponte)

    assert forme(archivio) == [(2, 4, None), (2, 4, None)]


def test_a_confirmed_mosaic_that_splits_keeps_its_answer_on_the_longer_part(archivio):
    """**Marco, 29/11/2026**: la parte con piu' lavoro tiene chiave e risposta, l'altra torna una
    domanda, e i suoi frame tornano ai loro oggetti."""
    prepara(archivio)
    lunghi = pannello(archivio, A, 3) + pannello(archivio, B, 3)
    corti = pannello(archivio, D, 2) + pannello(archivio, E, 2)
    ponte = pannello(archivio, C, 3)
    (riga,) = proposti(archivio)
    mosaic.write_answer(archivio, riga["key"], SI)

    togli(archivio, ponte)

    assert forme(archivio) == [(2, 4, None), (2, 6, decl.MosaicAnswer.YES)]
    assert {chiave_di(archivio, f) for f in lunghi} == {riga["key"]}
    assert {chiave_di(archivio, f) for f in corti} == {None}


def test_a_few_poses_beside_two_mosaics_do_not_join_them(archivio):
    """Un frame solo su C tocca B e D: con un quinto del lavoro di un pannello non conta, e un
    pannello che non conta non lega."""
    prepara(archivio)
    for cielo in (A, B, D, E):
        pannello(archivio, cielo, 5)

    posa(archivio, C)

    assert forme(archivio) == [(2, 10, None), (2, 10, None)]


def test_a_panel_that_grows_to_count_joins_the_mosaics_it_touches(archivio):
    """Lo stesso C, ripreso ancora: col 40% del lavoro conta, e lega."""
    prepara(archivio)
    for cielo in (A, B, D, E):
        pannello(archivio, cielo, 5)

    pannello(archivio, C, 2)

    assert forme(archivio) == [(5, 22, None)]


def test_an_answer_does_not_pass_to_the_mosaic_a_stray_pose_touches(archivio):
    """A-B confermato e corto, D-E lungo e senza risposta: un frame su C che non conta non fonde
    D-E dentro la risposta data ad A-B."""
    prepara(archivio)
    pannello(archivio, A, 1)
    pannello(archivio, B, 1)
    (riga,) = proposti(archivio)
    mosaic.write_answer(archivio, riga["key"], SI)
    pannello(archivio, D, 5)
    pannello(archivio, E, 5)

    posa(archivio, C)

    assert forme(archivio) == [(2, 2, decl.MosaicAnswer.YES), (2, 10, None)]


def test_a_panel_that_grows_does_not_merge_through_a_bridge_that_would_stop_counting(archivio):
    """A-B confermato (4+1), D-E lungo (8+8): C arriva a contare in D-E, ma nell'unione B non
    conterebbe piu', e la fusione si disferebbe nello stesso giro portando via la risposta."""
    prepara(archivio)
    confermati = pannello(archivio, A, 4) + pannello(archivio, B, 1)
    (riga,) = proposti(archivio)
    mosaic.write_answer(archivio, riga["key"], SI)
    pannello(archivio, D, 8)
    pannello(archivio, E, 8)

    pannello(archivio, C, 2)

    assert forme(archivio) == [(2, 5, decl.MosaicAnswer.YES), (3, 18, None)]
    assert {chiave_di(archivio, f) for f in confermati} == {riga["key"]}


def test_a_panel_that_starts_counting_is_not_bound_by_a_bridge_that_does_not(archivio):
    """A-B-C, poi A ripreso a lungo: B e C smettono di contare. Quando C torna a contare, A e C
    non si toccano e B, che non conta, non li lega: l'esito non dipende dall'ordine dei frame."""
    prepara(archivio)
    for cielo in (A, B, C):
        pannello(archivio, cielo, 2)
    pannello(archivio, A, 8)

    pannello(archivio, C, 8)

    assert forme(archivio) == []


def test_a_part_whose_frames_all_hold_live_keys_gets_a_key_of_its_own(archivio):
    """Il frame piu' vecchio di A ha dato la chiave al mosaico: staccato A, la chiave resta alla
    parte lunga, e A ne prende una che nessun mosaico vivo ha."""
    prepara(archivio)
    (vecchio,) = pannello(archivio, A, 1)
    ponte = pannello(archivio, B, 1)
    for cielo in (C, D, E):
        pannello(archivio, cielo, 2)
    (riga,) = proposti(archivio)

    togli(archivio, ponte)

    assert forme(archivio) == [(3, 6, None)]
    assert proposti(archivio)[0]["key"] == riga["key"]
    chiavi = archivio.execute("SELECT key FROM mosaics ORDER BY key").fetchall()
    assert len({k for (k,) in chiavi}) == len(chiavi) == 2
    assert chiave_di(archivio, vecchio) is None
