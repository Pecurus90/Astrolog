"""Gli oggetti aggiunti (passo 41.5, planner.md "Oggetti aggiunti"): un nome che il catalogo non ha,
accettato dalla risposta di Sesame, si riconosce come una voce di catalogo: senza cielo per nome,
col cielo solo se il suo centro cade nel campo (ADR 0026: il cielo decide)."""

from astrolog.catalog import sesame
from astrolog.spine import added_objects, online_names
from identify_bench import M31, corri, nomi_di, oggetto_di, posa

UGC_12158 = (340.54386908, 19.99691312)
ORA = "2026-12-03T09:00:00Z"
TROVATO = online_names.Lookup(
    key="ugc 12158",
    name="UGC 12158",
    found=True,
    oname="Z 452-45",
    ra_deg=UGC_12158[0],
    dec_deg=UGC_12158[1],
    type_code="GALAXY",
    resolver=sesame.Resolver.SIMBAD,
    slug=None,
    asked_at=ORA,
)


def _aggiunto(conn):
    return added_objects.add(conn, TROVATO, ORA)


def test_the_added_object_has_its_own_key_and_the_header_s_name(archivio):
    assert _aggiunto(archivio) == "added:ugc 12158"
    assert added_objects.name_of(archivio, "added:ugc 12158") == "UGC 12158"
    assert added_objects.name_of(archivio, "added:altro") is None


def test_without_sky_the_name_finds_it_with_no_question(archivio):
    _aggiunto(archivio)
    frame = posa(archivio, obj="UGC 12158", solve="failed")
    ricevuta = corri(archivio)
    o = oggetto_di(archivio, frame)
    assert (o["catalog_slug"], o["identity_method"], o["identity_confidence"]) == (
        "added:ugc 12158",
        "exact_name",
        "high",
    )
    assert ricevuta["review"] == 0
    assert "UGC 12158" in nomi_di(archivio, o["id"])


def test_another_spelling_of_the_same_key_finds_it_too(archivio):
    _aggiunto(archivio)
    frame = posa(archivio, obj="ugc  12158", solve="failed")
    corri(archivio)
    assert oggetto_di(archivio, frame)["catalog_slug"] == "added:ugc 12158"


def test_a_sky_that_holds_it_confirms_it(archivio):
    _aggiunto(archivio)
    frame = posa(archivio, obj="UGC 12158", cielo=UGC_12158)
    corri(archivio)
    o = oggetto_di(archivio, frame)
    assert (o["catalog_slug"], o["identity_method"], o["identity_confidence"]) == (
        "added:ugc 12158",
        "coord_confirmed",
        "certain",
    )


def test_a_sky_elsewhere_asks_as_for_a_catalog_name(archivio):
    _aggiunto(archivio)
    frame = posa(archivio, obj="UGC 12158", cielo=M31)
    ricevuta = corri(archivio)
    o = oggetto_di(archivio, frame)
    assert (o["catalog_slug"], o["identity_method"], o["identity_confidence"]) == (
        "added:ugc 12158",
        "coord_review",
        "low",
    )
    assert ricevuta["review"] == 1


def test_without_the_added_object_the_name_stays_a_question(archivio):
    frame = posa(archivio, obj="UGC 12158", solve="failed")
    corri(archivio)
    o = oggetto_di(archivio, frame)
    assert (o["catalog_slug"], o["identity_confidence"]) == (None, "low")


def test_adding_twice_keeps_one_row_with_the_last_answer(archivio):
    _aggiunto(archivio)
    added_objects.add(archivio, TROVATO, "2026-12-04T09:00:00Z")
    rows = archivio.execute("SELECT key, added_at FROM added_objects").fetchall()
    assert [tuple(r) for r in rows] == [("ugc 12158", "2026-12-04T09:00:00Z")]
