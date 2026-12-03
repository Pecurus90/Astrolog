"""**La Luna e i pianeti nel campo** (passo 41.3, ADR 0026): un corpo il cui centro cade nel
campo risolto all'ora del frame e' l'oggetto, salvo un nome dell'header che il cielo conferma
(Marco, 2/12/2026). Il nome del corpo e' nella lingua dell'app; la chiave no.

Il cielo dei test e' vero: la Luna sulle Pleiadi la sera del 1/4/2025 da Vicenza (0,18 gradi), Giove
dove le effemeridi lo mettono. Un cielo inventato proverebbe l'aritmetica, non la decisione.
"""

import datetime as dt
import math

import pytest
from fastapi.testclient import TestClient

from astrolog.api.app import create_app
from astrolog.db import config
from astrolog.db.connect import connect
from astrolog.ephemeris import in_field
from astrolog.spine import body_names as nomi_dei_corpi
from astrolog.spine import declarations as decl
from astrolog.spine import identify, object_answer
from astrolog.spine import identify_bodies as corpi
from astrolog.spine import identify_decide as decide
from astrolog.spine.declarations import UnknownTargetError
from astrolog.vocab import bodies as nomi_corpi
from group_bench import luogo
from identify_bench import M45, corri, nomi_di, oggetto_di, posa
from test_identify_decide import sigla, voce

CASA = (45.5455, 11.5354)
LUNA_SULLE_PLEIADI = "2025-04-01T22:00:00"
SERA_DI_GIOVE = "2025-01-10T21:00:00"


def _dove(corpo: str, quando: str, sito=CASA) -> tuple[float, float]:
    istante = in_field.mid_instant(quando, None)
    (visti,) = in_field.bodies_seen([istante], [sito])
    b = next(x for x in visti if x.body == corpo)
    return b.ra_deg, b.dec_deg


def _sul_sito(conn, frame_id, sito=CASA):
    conn.execute("UPDATE frames SET site_lat = ?, site_lon = ? WHERE id = ?", (*sito, frame_id))


def _casa(conn, sito=CASA):
    luogo(conn, ("Casa", *sito, "Europe/Rome"))


# --- il vocabolario: i nomi dei corpi ----------------------------------------------------


@pytest.mark.parametrize(
    ("scritto", "corpo"),
    [("Moon", "moon"), ("luna", "moon"), ("JUPITER", "jupiter"), ("Giove", "jupiter"),
     (" Nettuno ", "neptune"), ("Saturn Nebula", None), ("M 45", None), ("", None), (None, None)],
)  # fmt: skip
def test_a_header_name_is_a_body_only_when_it_is_the_whole_name(scritto, corpo):
    assert nomi_corpi.body_named(scritto) == corpo


def test_every_body_has_its_name_in_every_language_of_the_app():
    for corpo in in_field.FIELD_BODIES:
        for lingua in config.LANGUAGES:
            assert nomi_corpi.name_in(corpo, lingua)


def test_the_key_of_a_body_is_its_own_and_reads_back():
    chiave = nomi_corpi.slug_of("moon")
    assert chiave == "body:moon"
    assert nomi_corpi.body_of_slug(chiave) == "moon"
    assert nomi_corpi.body_of_slug("m-45") is None


# --- la decisione, pura ------------------------------------------------------------------


def _visto(corpo="jupiter", sicuro=True):
    return corpi.InField(corpo, sure=sicuro)


def test_a_body_alone_in_the_field_is_the_object_with_certainty():
    d = decide.decide(raw_name=None, hit=None, cands=[], fov_radius_deg=0.9, body=_visto())
    assert d.branch == decide.Branch.BODY
    assert d.slug == "body:jupiter"
    assert (d.method, d.confidence, d.review) == ("ephemeris", "certain", False)


def test_a_moon_placed_from_a_borrowed_site_is_the_object_but_asks():
    d = decide.decide(raw_name=None, hit=None, cands=[], fov_radius_deg=0.9,
                      body=_visto("moon", sicuro=False))  # fmt: skip
    assert (d.branch, d.confidence, d.review) == (decide.Branch.BODY, "low", True)


def test_a_comet_designation_does_not_beat_the_body_in_the_field():
    d = decide.decide(raw_name="12P/Pons-Brooks", hit=None, cands=[], fov_radius_deg=0.9,
                      body=_visto())  # fmt: skip
    assert d.branch == decide.Branch.BODY


def test_a_field_of_unknown_size_places_no_body():
    """Senza lati il campo sarebbe mezzo cielo: Giove a 40 gradi dal centro non e' l'oggetto."""
    giove = in_field.BodySeen("jupiter", 40.0, 10.0)
    senza_lati = {"ra_deg": 0.0, "dec_deg": 10.0, "rotation_deg": None}
    assert corpi.in_the_field(senza_lati, [giove], site_said=True) is None
    con_lati = {**senza_lati, "ra_deg": 40.0, "width_deg": 1.0, "height_deg": 1.0}
    assert corpi.in_the_field(con_lati, [giove], site_said=True) == corpi.InField("jupiter", True)


def test_a_header_name_the_sky_confirms_beats_the_moon_in_front():
    """Il nome dell'header confermato dal cielo, anche unico candidato, vince il corpo."""
    d = decide.decide(raw_name="M 45", hit=sigla("m-45"), cands=[voce("m-45")],
                      fov_radius_deg=0.9, body=_visto("moon"))  # fmt: skip
    assert (d.branch, d.slug) == (decide.Branch.NAME_AND_SKY_AGREE, "m-45")


def _luna_nel_campo(monkeypatch, frame):
    """Il corpo da solo, senza candidati del catalogo: il cono ne porta sempre qualcuno, anche
    fuori campo, quindi il frame non ha cielo e la Luna gliela si da' a mano."""
    monkeypatch.setattr(identify, "_bodies_placed",
                        lambda _c, _ids: ({frame: corpi.InField("moon", True)}, {}))  # fmt: skip


def test_a_body_in_the_field_speaks_before_the_group_and_the_learned_rule(archivio, monkeypatch):
    """Il corpo e' cielo che parla: il gruppo senza nome non si consulta, e la regola imparata
    (che vale solo senza cielo) non si applica. Senza corpo diventerebbero parola dell'utente."""
    muto = posa(archivio, solve="failed", hash_="muto")
    _luna_nel_campo(monkeypatch, muto)
    monkeypatch.setattr(identify.unnamed, "assign", lambda _c, _f: "gruppo")
    monkeypatch.setattr(identify.unnamed, "named_by_group", lambda _c, _k: ("M 31", None))
    corri(archivio)
    o = oggetto_di(archivio, muto)
    assert (o["catalog_slug"], o["identity_method"]) == ("body:moon", "ephemeris")
    decl.learn(archivio, "object", "Pippo", "M 31")
    pippo = posa(archivio, obj="Pippo", solve="failed", hash_="pippo")
    _luna_nel_campo(monkeypatch, pippo)
    corri(archivio)
    o = oggetto_di(archivio, pippo)
    assert (o["catalog_slug"], o["identity_method"]) == ("body:moon", "ephemeris")


def test_of_two_bodies_inside_the_nearest_to_the_centre_is_the_object():
    """Una congiunzione: due centri nel campo, vince il piu' vicino al centro, in ogni ordine."""
    campo = {"ra_deg": 40.0, "dec_deg": 10.0, "width_deg": 2.0, "height_deg": 2.0,
             "rotation_deg": 0.0}  # fmt: skip
    lontano = in_field.BodySeen("saturn", 40.3, 10.5)
    vicino = in_field.BodySeen("jupiter", 40.2, 10.1)
    for visti in ([lontano, vicino], [vicino, lontano]):
        assert corpi.in_the_field(campo, visti, site_said=True) == corpi.InField("jupiter", True)


def test_the_distance_from_the_centre_is_the_square_of_both_offsets():
    """Sul piano tangente, est e nord insieme; dall'altra parte del cielo, infinita."""
    campo = {"ra_deg": 40.0, "dec_deg": 10.0}
    corpo = in_field.BodySeen("jupiter", 40.3, 10.2)
    est, nord = corpi.geometry.tangent_offset_deg(40.0, 10.0, 40.3, 10.2)
    assert corpi._off_centre(campo, corpo) == pytest.approx(est**2 + nord**2)
    dietro = in_field.BodySeen("jupiter", 220.0, -10.0)
    assert corpi._off_centre(campo, dietro) == math.inf


def test_a_header_body_name_without_the_sky_goes_to_the_body():
    d = decide.decide(raw_name="Moon", hit=None, cands=[], fov_radius_deg=None)
    assert d.branch == decide.Branch.BODY
    assert d.slug == "body:moon"
    assert (d.method, d.confidence, d.review) == ("exact_name", "high", False)


# --- lo stadio, sul database vero ---------------------------------------------------------


def test_a_solved_frame_with_jupiter_inside_becomes_jupiter(archivio):
    frame = posa(archivio, cielo=_dove("jupiter", SERA_DI_GIOVE), quando=SERA_DI_GIOVE)
    _sul_sito(archivio, frame)
    corri(archivio)
    obj = oggetto_di(archivio, frame)
    assert obj["catalog_slug"] == "body:jupiter"
    assert (obj["identity_method"], obj["identity_confidence"]) == ("ephemeris", "certain")
    assert nomi_di(archivio, obj["id"]) == {"Giove": ("catalog", 1)}


def test_jupiter_just_outside_the_field_is_not_the_object(archivio):
    ra, dec = _dove("jupiter", SERA_DI_GIOVE)
    frame = posa(archivio, cielo=(ra + 1.0, dec), quando=SERA_DI_GIOVE)  # campo largo 1,5
    _sul_sito(archivio, frame)
    corri(archivio)
    obj = oggetto_di(archivio, frame)
    assert obj is None or obj["catalog_slug"] != "body:jupiter"


def test_two_nights_of_jupiter_make_one_object(archivio):
    altra = "2025-02-10T20:00:00"
    a = posa(archivio, cielo=_dove("jupiter", SERA_DI_GIOVE), quando=SERA_DI_GIOVE, hash_="a")
    b = posa(archivio, cielo=_dove("jupiter", altra), quando=altra, hash_="b")
    for f in (a, b):
        _sul_sito(archivio, f)
    corri(archivio)
    assert oggetto_di(archivio, a)["id"] == oggetto_di(archivio, b)["id"]


def test_the_moon_on_the_pleiades_without_a_name_is_the_moon_but_asks(archivio):
    """M 45 e la Luna nello stesso campo, l'header muto: vince il corpo, e lo si chiede."""
    frame = posa(archivio, cielo=M45, quando=LUNA_SULLE_PLEIADI)
    _sul_sito(archivio, frame)
    ricevuta = corri(archivio)
    obj = oggetto_di(archivio, frame)
    assert obj["catalog_slug"] == "body:moon"
    assert obj["identity_confidence"] == "low"
    assert ricevuta["review"] == 1


def test_the_moon_is_sure_only_from_the_site_the_frame_says(archivio, monkeypatch):
    """Il sito dell'header fa la Luna sicura; quello di casa no, e mezzo sito non e' un sito. Un
    corpo per ogni frame."""
    detto = posa(archivio, cielo=M45, quando=LUNA_SULLE_PLEIADI, hash_="detto")
    _sul_sito(archivio, detto)
    prestato = posa(archivio, cielo=M45, quando=LUNA_SULLE_PLEIADI, hash_="prestato")
    mezzo = posa(archivio, cielo=M45, quando=LUNA_SULLE_PLEIADI, hash_="mezzo")
    archivio.execute("UPDATE frames SET site_lat = 45.0 WHERE id = ?", (mezzo,))
    _casa(archivio)
    luna = in_field.BodySeen("moon", *M45)
    monkeypatch.setattr(identify.in_field, "bodies_seen", lambda istanti, siti: [[luna]] * 3)
    piazzati, _ = identify._bodies_placed(archivio, [detto, prestato, mezzo])
    assert piazzati == {
        detto: corpi.InField("moon", True),
        prestato: corpi.InField("moon", False),
        mezzo: corpi.InField("moon", False),
    }
    monkeypatch.setattr(identify.in_field, "bodies_seen", lambda istanti, siti: [[luna]])
    with pytest.raises(ValueError, match="zip"):
        identify._bodies_placed(archivio, [detto, prestato])


def test_the_moon_in_doubt_offers_the_moon_first_on_its_card(archivio):
    frame = posa(archivio, cielo=M45, quando=LUNA_SULLE_PLEIADI)
    _sul_sito(archivio, frame)
    corri(archivio)
    righe = archivio.execute(
        "SELECT slug, name, in_frame FROM object_candidates WHERE object_key = 'body:moon'"
        " ORDER BY rank"
    ).fetchall()
    assert tuple(righe[0]) == ("body:moon", "Luna", 1)
    assert "m-45" in [r["slug"] for r in righe[1:]]


def test_confirming_the_moon_keeps_its_key_and_its_name_follows_the_language(archivio):
    """La risposta "e' la Luna" non fa un nome libero: resta `body:moon`, dell'utente."""
    frame = posa(archivio, cielo=M45, quando=LUNA_SULLE_PLEIADI)
    _sul_sito(archivio, frame)
    corri(archivio)
    object_answer.declare_found(archivio, "body:moon", slug="body:moon")
    corri(archivio)
    obj = oggetto_di(archivio, frame)
    assert obj["catalog_slug"] == "body:moon"
    assert (obj["identity_method"], obj["identity_confidence"]) == ("user", "user")
    config.write(archivio, "language", "en")
    nomi_dei_corpi.follow_language(archivio)
    assert nomi_di(archivio, obj["id"])["Moon"] == ("catalog", 1)


def test_an_answer_naming_a_body_that_is_not_one_is_refused(archivio):
    frame = posa(archivio, cielo=M45, quando=LUNA_SULLE_PLEIADI)
    _sul_sito(archivio, frame)
    corri(archivio)
    with pytest.raises(UnknownTargetError):
        object_answer.declare_found(archivio, "body:moon", slug="body:pluto")


def test_the_pleiades_named_and_seen_stay_the_pleiades_with_the_moon_in_front(archivio):
    frame = posa(archivio, obj="M 45", cielo=M45, quando=LUNA_SULLE_PLEIADI)
    _sul_sito(archivio, frame)
    corri(archivio)
    assert oggetto_di(archivio, frame)["catalog_slug"] == "m-45"


def test_the_moon_from_the_home_site_is_the_moon_but_asks(archivio):
    _casa(archivio)
    frame = posa(
        archivio, cielo=_dove("moon", SERA_DI_GIOVE), quando=SERA_DI_GIOVE, campo=(0.6, 0.4)
    )
    corri(archivio)
    obj = oggetto_di(archivio, frame)
    assert obj["catalog_slug"] == "body:moon"
    assert obj["identity_confidence"] == "low"


def test_without_any_site_the_moon_is_never_guessed(archivio):
    frame = posa(
        archivio, cielo=_dove("moon", SERA_DI_GIOVE), quando=SERA_DI_GIOVE, campo=(0.6, 0.4)
    )
    corri(archivio)
    obj = oggetto_di(archivio, frame)
    assert obj is None or obj["catalog_slug"] != "body:moon"


def test_a_wrong_clock_places_no_body(archivio):
    frame = posa(archivio, cielo=_dove("jupiter", SERA_DI_GIOVE), quando="2099-01-10T21:00:00")
    _sul_sito(archivio, frame)
    corri(archivio)
    obj = oggetto_di(archivio, frame)
    assert obj is None or obj["catalog_slug"] != "body:jupiter"


def test_a_comet_named_frame_with_jupiter_inside_does_not_name_jupiter_after_the_comet(archivio):
    frame = posa(archivio, obj="12P/Pons-Brooks", cielo=_dove("jupiter", SERA_DI_GIOVE),
                 quando=SERA_DI_GIOVE)  # fmt: skip
    _sul_sito(archivio, frame)
    corri(archivio)
    obj = oggetto_di(archivio, frame)
    assert obj["catalog_slug"] == "body:jupiter"
    assert "12P/Pons-Brooks" not in nomi_di(archivio, obj["id"])


@pytest.mark.parametrize("ordine", ["prima_il_nome", "prima_il_cielo"])
def test_an_unsolved_moon_and_a_solved_one_are_one_moon_in_any_order(archivio, ordine):
    def col_nome():
        return posa(archivio, obj="Moon", hash_="n")

    def col_cielo():
        f = posa(archivio, cielo=M45, quando=LUNA_SULLE_PLEIADI, campo=(0.6, 0.4), hash_="c")
        _sul_sito(archivio, f)
        return f

    a, b = (col_nome(), col_cielo()) if ordine == "prima_il_nome" else (col_cielo(), col_nome())
    corri(archivio)
    assert oggetto_di(archivio, a)["id"] == oggetto_di(archivio, b)["id"]
    obj = oggetto_di(archivio, a)
    assert obj["catalog_slug"] == "body:moon"
    nomi = nomi_di(archivio, obj["id"])
    assert nomi["Luna"] == ("catalog", 1)


def test_the_body_name_follows_the_language_and_its_key_does_not(archivio):
    frame = posa(archivio, cielo=_dove("jupiter", SERA_DI_GIOVE), quando=SERA_DI_GIOVE)
    _sul_sito(archivio, frame)
    corri(archivio)
    config.write(archivio, "language", "en")
    nomi_dei_corpi.follow_language(archivio)
    obj = oggetto_di(archivio, frame)
    assert obj["catalog_slug"] == "body:jupiter"
    assert nomi_di(archivio, obj["id"])["Jupiter"] == ("catalog", 1)
    config.write(archivio, "language", "it")
    nomi_dei_corpi.follow_language(archivio)
    assert nomi_di(archivio, obj["id"])["Giove"] == ("catalog", 1)
    assert nomi_di(archivio, obj["id"])["Jupiter"] == ("catalog", 0)


def test_changing_the_language_in_the_settings_renames_the_body_at_once(db_path_col_catalogo):
    conn = connect(db_path_col_catalogo)
    try:
        frame = posa(conn, cielo=_dove("jupiter", SERA_DI_GIOVE), quando=SERA_DI_GIOVE)
        _sul_sito(conn, frame)
        corri(conn)
        conn.commit()
    finally:
        conn.close()
    with TestClient(create_app(db_path_col_catalogo), base_url="http://localhost") as client:
        r = client.patch("/api/v1/settings", json={"values": {"language": "en"}})
        assert r.status_code == 200
    conn = connect(db_path_col_catalogo)
    try:
        assert nomi_di(conn, oggetto_di(conn, frame)["id"])["Jupiter"] == ("catalog", 1)
    finally:
        conn.close()


def test_changing_the_language_renames_the_moon_on_its_card_too(db_path_col_catalogo):
    """La scheda in inglese non dice "Moon" nel titolo e "Luna" nella prima risposta."""
    conn = connect(db_path_col_catalogo)
    try:
        _sul_sito(conn, posa(conn, cielo=M45, quando=LUNA_SULLE_PLEIADI))
        corri(conn)
        conn.commit()
    finally:
        conn.close()
    with TestClient(create_app(db_path_col_catalogo), base_url="http://localhost") as client:
        assert client.patch("/api/v1/settings", json={"values": {"language": "en"}}).is_success
    conn = connect(db_path_col_catalogo)
    try:
        prima = conn.execute(
            "SELECT name FROM object_candidates WHERE object_key = 'body:moon' AND rank = 0"
        ).fetchone()
        assert prima["name"] == "Moon"
    finally:
        conn.close()


def test_a_body_born_while_the_app_speaks_english_is_named_in_english(archivio):
    config.write(archivio, "language", "en")
    frame = posa(archivio, cielo=_dove("jupiter", SERA_DI_GIOVE), quando=SERA_DI_GIOVE)
    _sul_sito(archivio, frame)
    corri(archivio)
    assert nomi_di(archivio, oggetto_di(archivio, frame)["id"]) == {"Jupiter": ("catalog", 1)}


def test_the_mid_exposure_places_the_moon(archivio):
    """La Luna corre di mezzo grado l'ora: l'istante e' la meta' posa, non l'inizio."""
    inizio = dt.datetime.fromisoformat(LUNA_SULLE_PLEIADI) - dt.timedelta(minutes=30)
    centro = _dove("moon", LUNA_SULLE_PLEIADI)
    frame = posa(archivio, cielo=centro, quando=inizio.isoformat(), campo=(0.3, 0.2))
    archivio.execute("UPDATE frames SET exposure_s = 3600 WHERE id = ?", (frame,))
    _sul_sito(archivio, frame)
    corri(archivio)
    assert oggetto_di(archivio, frame)["catalog_slug"] == "body:moon"
