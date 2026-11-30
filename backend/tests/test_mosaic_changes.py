"""I mosaici scritti, dopo: cosa succede quando i frame cambiano camera, perdono il cielo, o un
pannello nuovo lega due mosaici. Il banco e' quello di `test_mosaic.py`; le regole stanno in
`spine/mosaic.py` e nel contratto `docs/domini/mosaico.md`.
"""

import pytest

from astrolog.spine import declarations as decl
from astrolog.spine import mosaic, rigs, typeless_answer
from test_mosaic import (
    ALTRA_NOTTE,
    NOTTE,
    SI,
    A,
    B,
    C,
    D,
    E,
    chiave_di,
    posa,
    prepara,
    proposti,
    rispondi,
)


def test_a_pose_changing_camera_stays_in_its_mosaic(archivio):
    """Si dice di che camera sono i frame (*Frame senza camera*), i frame ripassano da `group`, e
    il mosaico resta com'era: la sua chiave non porta la camera."""
    prepara(archivio)
    pose = [posa(archivio, A, setup=None), posa(archivio, B, setup=None)]
    riga = rispondi(archivio, SI)

    archivio.execute("UPDATE frames SET rig_id = 1")
    mosaic.place(archivio, pose)

    assert [chiave_di(archivio, p) for p in pose] == [riga["key"]] * 2
    nuovo = posa(archivio, C, setup=1)
    assert chiave_di(archivio, nuovo) == riga["key"]


def test_merging_two_spellings_of_a_camera_joins_the_confirmed_mosaic(archivio):
    """Due grafie della stessa camera hanno ripreso la stessa regione, e solo una ha la risposta:
    unite, i frame dell'altra entrano nel mosaico confermato invece di restare una domanda
    sovrapposta."""
    prepara(archivio)
    posa(archivio, A, setup=1)
    posa(archivio, B, setup=1)
    altre = [posa(archivio, A, setup=2), posa(archivio, B, setup=2)]
    riga = next(m for m in proposti(archivio) if m["frames"] == 2)
    mosaic.write_answer(archivio, riga["key"], SI)
    confermato = chiave_di(archivio, 1) or chiave_di(archivio, altre[0])

    archivio.execute("UPDATE frames SET rig_id = 1")
    mosaic.place(archivio, altre)

    assert [(m["panels"], m["frames"], m["answer"]) for m in proposti(archivio)] == [
        (2, 4, decl.MosaicAnswer.YES)
    ]
    assert [chiave_di(archivio, p) for p in altre] == [confermato] * 2


def test_merging_into_the_spelling_without_the_answer_takes_its_question(archivio):
    """La risposta e' sulla grafia tolta: i suoi frame restano nel mosaico confermato, che col
    setup tenuto si prende la domanda sovrapposta (#16) invece di lasciarla accanto."""
    prepara(archivio)
    tenute = [posa(archivio, A, setup=1), posa(archivio, B, setup=1)]
    tolte = [posa(archivio, A, setup=2), posa(archivio, B, setup=2)]
    riga = next(m for m in proposti(archivio) if m["key"] == chiave_nuova(archivio, tolte[0]))
    mosaic.write_answer(archivio, riga["key"], SI)

    archivio.execute("UPDATE frames SET rig_id = 1")
    mosaic.place(archivio, tolte)

    assert [(m["panels"], m["frames"], m["answer"]) for m in proposti(archivio)] == [
        (2, 4, decl.MosaicAnswer.YES)
    ]
    assert {chiave_di(archivio, p) for p in tenute + tolte} == {riga["key"]}


def test_merging_two_spellings_with_two_answers_keeps_both(archivio):
    """Due risposte non si fondono mai, nemmeno quando le due grafie diventano una camera."""
    prepara(archivio)
    posa(archivio, A, setup=1)
    posa(archivio, B, setup=1)
    tolte = [posa(archivio, A, setup=2), posa(archivio, B, setup=2)]
    for riga in proposti(archivio):
        mosaic.write_answer(archivio, riga["key"], SI)

    archivio.execute("UPDATE frames SET rig_id = 1")
    mosaic.place(archivio, tolte)

    assert [m["answer"] for m in proposti(archivio)] == [decl.MosaicAnswer.YES] * 2


def chiave_nuova(conn, frame_id):
    """La chiave del mosaico del frame, prima della risposta (`mosaic_key` la porta solo il si')."""
    return conn.execute(
        "SELECT m.key FROM frames f JOIN panels p ON p.id = f.panel_id"
        " JOIN mosaics m ON m.id = p.mosaic_id WHERE f.id = ?",
        (frame_id,),
    ).fetchone()[0]


def test_a_pose_told_its_camera_later_joins_the_confirmed_mosaic(archivio):
    """Un frame arrivato senza camera apre un pannello suo; detta la camera, entra nel pannello
    del setup vero, e con lui nel mosaico gia' confermato."""
    prepara(archivio)
    posa(archivio, A)
    posa(archivio, B)
    riga = rispondi(archivio, SI)
    tardi = posa(archivio, A, setup=None)

    archivio.execute("UPDATE frames SET rig_id = 1 WHERE id = ?", (tardi,))
    mosaic.place(archivio, [tardi])

    assert chiave_di(archivio, tardi) == riga["key"]
    assert [m["panels"] for m in proposti(archivio)] == [2]


def test_a_pose_that_loses_its_sky_leaves_the_mosaic(archivio):
    """Un frame dichiarato file di calibrazione perde il cielo: esce dal suo pannello e dal
    mosaico, con le sue ore, e un pannello rimasto vuoto non lega piu' i vicini."""
    prepara(archivio)
    posa(archivio, A)
    posa(archivio, B)
    ponte = posa(archivio, C)
    rispondi(archivio, SI)

    typeless_answer.detach(archivio, [ponte])
    mosaic.place(archivio, [])

    (riga,) = proposti(archivio)
    assert (riga["panels"], riga["frames"]) == (2, 2)
    assert chiave_di(archivio, ponte) is None


def test_an_emptied_panel_does_not_link_its_neighbours(archivio):
    """Il pannello di B resta vuoto quando il suo frame perde il cielo: un frame nuovo su C, che
    toccherebbe solo B, non finisce nel mosaico di A."""
    prepara(archivio)
    posa(archivio, A)
    b = posa(archivio, B)
    typeless_answer.detach(archivio, [b])
    mosaic.place(archivio, [])

    posa(archivio, C)

    assert proposti(archivio) == []


def test_a_mosaic_never_mixes_two_rigs(archivio):
    """Il frame piu' vecchio di un mosaico senza risposta cambia setup e ne apre uno nuovo: la
    chiave nata da lei non puo' riportarla nel mosaico vecchio, che vive ancora nell'altro."""
    prepara(archivio)
    vecchia = posa(archivio, A, setup=None, quando=NOTTE)
    posa(archivio, B, setup=None, quando=ALTRA_NOTTE)
    archivio.execute("UPDATE frames SET rig_id = 1 WHERE id = ?", (vecchia,))
    mosaic.place(archivio, [vecchia])

    posa(archivio, B, setup=1)

    setups = archivio.execute(
        "SELECT mosaic_id, COUNT(DISTINCT COALESCE(rig_id, -1)) FROM panels"
        " WHERE mosaic_id IS NOT NULL GROUP BY mosaic_id"
    ).fetchall()
    assert setups and all(quanti == 1 for _, quanti in setups)


def test_a_confirmed_mosaic_left_with_one_panel_is_not_a_mosaic(archivio):
    """Il pannello di A perde il suo frame: quello che resta e' un soggetto ripreso normalmente, e
    i suoi frame tornano al loro oggetto invece di fare un mosaico di un pannello."""
    prepara(archivio)
    a = posa(archivio, A)
    b = posa(archivio, B)
    rispondi(archivio, SI)

    typeless_answer.detach(archivio, [a])
    mosaic.place(archivio, [])

    assert chiave_di(archivio, b) is None


def test_an_answer_from_an_old_page_on_a_single_panel_is_refused(archivio):
    """La pagina vecchia mostrava A+B; poi B perde il cielo e resta un pannello solo. Rispondere
    da quella pagina e' rispondere a un mosaico che non c'e' piu', e si dice."""
    prepara(archivio)
    posa(archivio, A)
    b = posa(archivio, B)
    (vecchia,) = proposti(archivio)
    typeless_answer.detach(archivio, [b])
    mosaic.place(archivio, [])

    with pytest.raises(LookupError):
        mosaic.write_answer(archivio, vecchia["key"], SI)


def test_a_panel_keeps_its_rig_while_some_of_its_poses_are_still_there(archivio):
    """Uno solo dei due frame di un pannello cambia camera: il pannello resta del setup degli
    altri, o un frame nuovo di quel setup nello stesso punto ne aprirebbe un terzo."""
    prepara(archivio)
    prima = posa(archivio, A)
    posa(archivio, A)
    posa(archivio, B)
    rispondi(archivio, SI)
    archivio.execute("UPDATE frames SET rig_id = 2 WHERE id = ?", (prima,))
    mosaic.place(archivio, [prima])

    posa(archivio, A)

    (riga,) = proposti(archivio)
    assert (riga["panels"], riga["frames"]) == (2, 4), "il frame spostato resta nel suo pannello"
    assert chiave_di(archivio, prima) == riga["key"]


def test_the_centre_does_not_break_across_ra_zero(archivio):
    """Due pannelli ai due lati di RA 0: il centro sta fra loro, non dall'altra parte del cielo."""
    prepara(archivio)
    posa(archivio, (359.75, 10.0))
    posa(archivio, (0.25, 10.0))
    (riga,) = proposti(archivio)
    assert min(riga["ra_deg"], 360 - riga["ra_deg"]) < 0.1


def test_a_panel_joining_two_questions_makes_one(archivio):
    """Un pannello in mezzo lega due mosaici senza risposta: diventano uno."""
    prepara(archivio)
    for cielo in (A, B, D, E):
        posa(archivio, cielo)
    assert [m["panels"] for m in proposti(archivio)] == [2, 2]
    posa(archivio, C)
    assert [m["panels"] for m in proposti(archivio)] == [5]


def test_a_panel_joining_an_answer_and_a_question_takes_the_answer(archivio):
    """Uno dei due ha una risposta: l'altro entra in lui, e la risposta vale per tutti."""
    prepara(archivio)
    for cielo in (A, B, D, E):
        posa(archivio, cielo)
    rispondi(archivio, SI, riga=1)
    posa(archivio, C)
    (riga,) = proposti(archivio)
    assert (riga["panels"], riga["answer"]) == (5, decl.MosaicAnswer.YES)


def test_a_panel_joining_two_answers_does_not_merge_them(archivio):
    """Due risposte dell'utente non si fondono in silenzio: il pannello entra nel piu' vecchio."""
    prepara(archivio)
    for cielo in (A, B, D, E):
        posa(archivio, cielo)
    rispondi(archivio, SI, riga=0)
    rispondi(archivio, decl.MosaicAnswer.NO, riga=1)
    posa(archivio, C)
    assert [(m["panels"], m["answer"]) for m in proposti(archivio)] == [
        (3, decl.MosaicAnswer.YES),
        (2, decl.MosaicAnswer.NO),
    ]


def _setup(conn, rig_id, ottica, camera):
    """I due pezzi del setup, col nome e la marca."""
    ids = []
    for kind, (nome, marca) in (("optics", ottica), ("camera", camera)):
        ids.append(
            conn.execute(
                "INSERT INTO instruments(kind, name, brand, created_at) VALUES(?, ?, ?, 'ora')"
                " RETURNING id",
                (kind, nome, marca),
            ).fetchone()[0]
        )
    conn.execute("UPDATE rigs SET optics_id = ?, camera_id = ? WHERE id = ?", (*ids, rig_id))


def test_two_setups_on_the_same_panels_say_which_setup(archivio):
    """**#15**: due setup sugli stessi pannelli sono due mosaici, e la domanda dice di quale
    setup e' ciascuno, come lo titola Attrezzatura (Marco, 29/11/2026)."""
    prepara(archivio)
    _setup(archivio, 1, ("William Optics RedCat 51", "William Optics"), ("ZWO ASI2600MC", "ZWO"))
    _setup(archivio, 2, ("Sky-Watcher Esprit 100", "Sky-Watcher"), ("ZWO ASI2600MM", "ZWO"))
    rigs.declare_rig(archivio, 2, "Il grande")
    for setup in (1, 2, None):
        posa(archivio, A, setup=setup)
        posa(archivio, B, setup=setup)

    assert sorted((m["rig"] or "") for m in proposti(archivio)) == [
        "",
        "Il grande",
        "RedCat 51 · ASI2600MC",  # glifo-ok: board sep
    ]


def test_a_mosaic_whose_panels_have_two_setups_says_the_one_of_its_longest_panel(archivio):
    """Detta la camera solo per i frame di un pannello, il mosaico confermato ha pannelli di due
    setup: la domanda dice quello del pannello con piu' tempo."""
    prepara(archivio)
    _setup(archivio, 1, ("William Optics RedCat 51", "William Optics"), ("ZWO ASI2600MC", "ZWO"))
    corte = [posa(archivio, A, setup=None)]
    lunghe = [posa(archivio, B, setup=None) for _ in range(3)]
    rispondi(archivio, SI)

    archivio.execute("UPDATE frames SET rig_id = 1 WHERE id IN (?, ?, ?)", tuple(lunghe))
    mosaic.place(archivio, lunghe)

    (riga,) = proposti(archivio)
    atteso = ("RedCat 51 · ASI2600MC", len(corte + lunghe))  # glifo-ok: board sep
    assert (riga["rig"], riga["frames"]) == atteso
