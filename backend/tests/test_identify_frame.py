"""Lo stadio `identify` su un frame solo: cosa scrive accanto all'oggetto (il cono vuoto, la chiave
di cio' che si e' trovato, l'ora del passo) e cosa passa alla decisione."""

import logging
from dataclasses import asdict, replace

from astrolog.catalog import load
from astrolog.catalog.lookup import by_slug as store_entry
from astrolog.db.connect import connect
from astrolog.spine import identify, identify_link
from astrolog.spine import identify_geometry as geometry
from astrolog.spine import identify_store as store
from astrolog.spine import object_answer as risposta
from astrolog.spine.identify_decide import (
    Branch,
    Decision,
    IdentityConfidence,
    IdentityMethod,
)
from astrolog.spine.identify_score import Candidate
from astrolog.spine.stages import StageName, invalidate
from conftest import real_bundle
from identify_bench import M31, corri, nomi_di, occupante, oggetto_di, posa

ADESSO = "2001-02-03T04:05:06.000Z"


def _colonne(conn, frame_id):
    return conn.execute(
        "SELECT empty_cone, found_key FROM frames WHERE id = ?", (frame_id,)
    ).fetchone()


def _ora(conn, frame_id):
    return conn.execute(
        "SELECT updated_at FROM frame_stages WHERE frame_id = ? AND stage = 'identify'",
        (frame_id,),
    ).fetchone()[0]


def test_the_cone_is_empty_only_where_there_is_a_sky_to_look_in(archivio):
    col_cielo = posa(archivio, obj="M 31", cielo=M31, hash_="a")
    senza = posa(archivio, obj="M 31", hash_="b")
    corri(archivio)
    assert _colonne(archivio, col_cielo)["empty_cone"] == 0
    assert _colonne(archivio, senza)["empty_cone"] is None


def test_the_step_is_stamped_with_the_stage_own_hour(archivio, monkeypatch):
    monkeypatch.setattr(identify, "now_iso", lambda: ADESSO)
    trovato = posa(archivio, obj="M 31", cielo=M31, hash_="a")
    nulla = posa(archivio, solve="failed", hash_="b")
    corri(archivio)
    assert (_ora(archivio, trovato), _ora(archivio, nulla)) == (ADESSO, ADESSO)


def test_each_frame_says_where_the_round_is(archivio, caplog):
    posa(archivio, obj="M 31", cielo=M31, hash_="a")
    posa(archivio, obj="M 31", cielo=M31, hash_="b")
    with caplog.at_level(logging.INFO):
        eventi = list(identify.identify_frames(archivio))
    assert [(e["current"], e["total"]) for e in eventi[:-1]] == [(1, 2), (2, 2)]
    assert "identify: inizio" in caplog.messages


def test_a_frame_that_breaks_is_failed_and_the_others_go_on(archivio, monkeypatch):
    rotto = posa(archivio, obj="M 31", cielo=M31, hash_="a")
    buono = posa(archivio, obj="M 31", cielo=M31, hash_="b")
    vero = identify._one_frame

    def uno(conn, frame_id, counts, sky):
        if frame_id == rotto:
            raise RuntimeError("rotto")
        return vero(conn, frame_id, counts, sky)

    monkeypatch.setattr(identify, "_one_frame", uno)
    ricevuta = corri(archivio)
    assert (ricevuta["linked"], ricevuta["errors"]) == (1, 1)
    stato = archivio.execute(
        "SELECT status FROM frame_stages WHERE frame_id = ? AND stage = 'identify'", (rotto,)
    ).fetchone()[0]
    assert stato == "failed"
    assert oggetto_di(archivio, buono)["catalog_slug"] == "m-31"


def test_a_frame_sent_back_mid_round_is_not_linked(archivio):
    """Togliere una cartella a meta' giro rimanda un frame gia' in lista: non si lavora."""
    primo = posa(archivio, obj="M 31", cielo=M31, hash_="a")
    tolto = posa(archivio, obj="M 31", cielo=M31, hash_="b")
    terzo = posa(archivio, obj="M 31", cielo=M31, hash_="c")
    giro = identify.identify_frames(archivio)
    next(giro)
    invalidate(archivio, [tolto], StageName.NORMALIZE)
    *_, ricevuta = giro
    assert ricevuta["linked"] == 2
    assert oggetto_di(archivio, tolto) is None
    assert {oggetto_di(archivio, f)["catalog_slug"] for f in (primo, terzo)} == {"m-31"}


def test_a_body_key_takes_no_catalog_entry_and_a_candidate_is_taken_from_hand(archivio):
    m31 = store_entry(archivio, "m-31")
    assert m31 is not None
    luna = Candidate(**{**asdict(m31), "slug": "body:moon"}, sep_deg=0.0, score=1.0, in_frame=True)
    assert identify_link.entry_for(archivio, "body:moon", None, [luna]) is None
    candidato = Candidate(**asdict(m31), sep_deg=0.1, score=1.0, in_frame=True)
    assert identify_link.entry_for(archivio, "m-31", None, [candidato]) is candidato


def test_hanging_counts_on_top_and_restates_with_its_hour(archivio, caplog):
    conti = {"name_taken": 2, "new_objects": 0}
    alto = Decision(
        Branch.FREE_NAME_ONLY,
        name="Nebulosa",
        method=IdentityMethod.EXACT_NAME,
        confidence=IdentityConfidence.HIGH,
    )
    oggetto, _ = identify_link.hang(archivio, alto, "Nebulosa", None, ADESSO, conti)
    assert conti == {"name_taken": 2, "new_objects": 1}
    basso = replace(alto, confidence=IdentityConfidence.LOW)  # un dubbio resta
    dopo = "2001-02-04T04:05:06.000Z"
    occupante(archivio, 900, ["Altro Nome"])
    with caplog.at_level(logging.INFO):
        identify_link.hang(archivio, basso, "Altro Nome", None, dopo, conti)
    riga = archivio.execute("SELECT * FROM objects WHERE id = ?", (oggetto,)).fetchone()
    assert (riga["identity_confidence"], riga["identified_at"]) == ("low", dopo)
    assert conti["name_taken"] == 3
    [preso] = [r for r in caplog.records if r.name == identify_link.log.name]
    assert preso.getMessage() == "identify: nome gia' di un altro oggetto"
    assert (preso.nome, preso.obj) == ("Altro Nome", oggetto)


def test_an_object_born_with_every_name_taken_is_logged(archivio, caplog):
    occupante(archivio, 901, ["M 31", "Andromeda Galaxy"])
    conti = {"name_taken": 0, "new_objects": 0}
    cielo = Decision(Branch.SKY_ONLY, slug="m-31", method=IdentityMethod.COORD_CONFIRMED,
                     confidence=IdentityConfidence.CERTAIN)  # fmt: skip
    with caplog.at_level(logging.WARNING):
        oggetto, _ = identify_link.hang(
            archivio, cielo, None, store_entry(archivio, "m-31"), ADESSO, conti
        )
    assert conti == {"name_taken": 2, "new_objects": 1}
    [senza] = [r for r in caplog.records if r.name == identify_link.log.name]
    assert (senza.getMessage(), senza.obj) == ("identify: oggetto senza nomi propri", oggetto)


def test_every_frame_linked_is_counted(archivio):
    posa(archivio, obj="M 31", cielo=M31, hash_="a")
    posa(archivio, obj="M 31", cielo=M31, hash_="b")
    assert corri(archivio)["linked"] == 2


def test_the_decision_weighs_the_sky_with_the_field_of_the_frame(archivio, monkeypatch):
    campi = []
    vera = identify.rule.decide

    def decide(**kw):
        campi.append(kw["fov_radius_deg"])
        return vera(**kw)

    monkeypatch.setattr(identify.rule, "decide", decide)
    frame = posa(archivio, obj="M 31", cielo=M31)
    corri(archivio)
    assert campi == [geometry.frame_radius_deg(store.wcs(archivio, frame))]


def test_the_entry_named_in_the_header_is_taken_from_hand(archivio, monkeypatch):
    colpi = []
    vera = identify_link.entry_for

    def entry_for(conn, slug, hit, cands):
        colpi.append(hit.slug if hit else None)
        return vera(conn, slug, hit, cands)

    monkeypatch.setattr(identify.link, "entry_for", entry_for)
    posa(archivio, obj="M 31", cielo=M31)
    corri(archivio)
    assert colpi == ["m-31"]


def test_changing_ones_mind_clears_the_key_of_what_was_put_out(archivio):
    frame = posa(archivio, obj="M 31", cielo=M31)
    corri(archivio)
    risposta.declare_not_an_object(archivio, "m-31")
    corri(archivio)
    assert _colonne(archivio, frame)["found_key"] == "m-31"
    risposta.declare_found(archivio, "m-31", slug="m-31")
    corri(archivio)
    assert _colonne(archivio, frame)["found_key"] is None


def test_a_frame_put_out_keeps_the_key_the_catalog_gives_it_later(db_path):
    conn = connect(db_path)
    frame = posa(conn, obj="M 31", cielo=M31)
    corri(conn)
    risposta.declare_not_an_object(conn, "M 31")
    corri(conn)
    assert load.load_catalog(conn, real_bundle()) > 20000
    invalidate(conn, [frame], StageName.IDENTIFY)
    corri(conn)
    assert _colonne(conn, frame)["found_key"] == "m-31"


def test_a_correction_towards_a_slug_the_catalog_lacks_is_logged_and_left(archivio, caplog):
    frame = posa(archivio, obj="M 31", cielo=M31)
    risposta.correct_object(archivio, "m-31", slug="xyz-999")
    with caplog.at_level(logging.WARNING):
        corri(archivio)
    assert oggetto_di(archivio, frame)["catalog_slug"] == "m-31"
    [riga] = [r for r in caplog.records if r.name == identify.log.name]
    assert riga.getMessage() == "identify: la parola dell'utente punta a uno slug che non c'e'"
    assert riga.a == "xyz-999"


def test_a_catalog_target_is_read_as_a_slug_never_as_a_designation(archivio):
    """La sigla M 83 il catalogo la conosce, ma non e' uno slug: un bersaglio `catalog:` che non
    trova il suo slug resta dov'e', come quello sparito."""
    frame = posa(archivio, obj="M 31", cielo=M31)
    risposta.correct_object(archivio, "m-31", slug="M 83")
    corri(archivio)
    assert oggetto_di(archivio, frame)["catalog_slug"] == "m-31"


def test_a_decision_moved_to_a_catalog_entry_carries_no_free_name(archivio):
    """Uno slug o un nome, mai tutti e due (`Decision`)."""
    prima = Decision(Branch.FREE_NAME_ONLY, name="Andromeda")
    dopo = identify._towards(archivio, prima, "M 31", risposta.TargetKind.NAME)
    assert (dopo.slug, dopo.name) == ("m-31", None)
    luna = identify._towards(archivio, prima, "body:moon", risposta.TargetKind.CATALOG)
    assert (luna.slug, luna.name) == ("body:moon", None)


def test_a_free_name_corrected_to_a_catalog_entry_drops_the_free_name(archivio):
    frame = posa(archivio, obj="Andromeda", solve="failed")
    corri(archivio)
    risposta.correct_object(archivio, "Andromeda", slug="m-31")
    invalidate(archivio, [frame], StageName.IDENTIFY)
    corri(archivio)
    obj = oggetto_di(archivio, frame)
    assert obj["catalog_slug"] == "m-31"
    assert set(nomi_di(archivio, obj["id"])) == {"M 31", "Andromeda Galaxy", "Andromeda"}
