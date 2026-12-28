"""I nomi che si usano davvero (piano 45.0.1.4): le planetarie che il catalogo sapeva solo per PK,
gli oggetti esotici, e le grafie corte che vogliono dire due cose. Sul catalogo vero, con le
coordinate vere."""

import pytest

from astrolog.api import review_page
from astrolog.catalog import designation, lookup
from astrolog.spine import identify, object_answer, object_candidates, planner_search
from identify_bench import M31, M45, corri, oggetto_di, posa

# La planetaria Abell 31, nel Cancro: l'ammasso di galassie Abell 31 e' in Andromeda.
ABELL_31 = (133.554781, 8.899652)
AMMASSO_31 = (6.77862, 22.626612)
# La Fish Hook Nebula, la quinta di Mandel e Wilson.
MW_5 = (94.5, 64.466667)
VUOTO = (0.0, 40.0)  # nel catalogo niente entro un campo di 0,3 gradi


@pytest.mark.parametrize(
    ("scritta", "letta"),
    [
        ("PuWe 1", ("PuWe", "1")),
        ("puwe1", ("PuWe", "1")),
        ("PN PuWe 1", ("PuWe", "1")),  # come lo scrive SIMBAD
        ("Purgathofer-Weinberger 1", ("PuWe", "1")),
        ("Jones 1", ("Jn", "1")),
        ("Jn 1", ("Jn", "1")),
        ("Jones-Emberson 1", ("JnEr", "1")),
        ("HFG1", ("HFG", "1")),
        ("DeHt 5", ("DeHt", "5")),
        ("He 2-10", ("He", "2-10")),
        ("Hen 2- 010", ("He", "2-10")),
        ("K 3-92", None),  # la K da sola non basta
        ("Kohoutek 3-92", ("PN K", "3-92")),
        ("Minkowski 1-92", ("PN M", "1-92")),
        ("PN M 1-92", ("PN M", "1-92")),
        ("He 2-10a", ("He", "2-10A")),
        ("Sh 2-155a", ("Sh2", "155A")),
        ("PN A66 31", ("PN Abell", "31")),
        ("PN Abell 31", ("PN Abell", "31")),
        ("Abell 31", ("Abell", "31")),
        ("DWB 111", ("DWB", "111")),
        ("Simeis 57", ("Simeis", "57")),
        ("Simeiz 57", ("Simeis", "57")),
        ("Gum 38a", ("Gum", "38A")),
        ("Mandel-Wilson 5", ("Mandel-Wilson", "5")),
        ("Mandel Wilson 5", ("Mandel-Wilson", "5")),
        ("VRO 42.05.01", ("VRO", "42.05.01")),
        ("VRO 42", None),
        ("MW 5", None),
        ("PN", None),
        ("He", None),
    ],
)
def test_the_names_people_write_are_read(scritta, letta):
    assert designation.parse(scritta) == letta


@pytest.mark.parametrize(
    ("scritta", "altre"),
    [
        ("Abell 31", ["PN ABELL|31"]),
        ("A31", ["PN ABELL|31"]),
        ("M 1-92", ["PN M|1-92"]),
        ("Hb 5", ["PN HB|5"]),
        ("St 5", ["PN ST|5"]),
        ("MW5", ["MANDEL-WILSON|5"]),
        ("mw 5", ["MANDEL-WILSON|5"]),
        ("PN Abell 31", []),
        ("PuWe 1", []),
        ("NGC 7000", []),
        ("Milky Way", []),
        ("", []),
        (None, []),
    ],
)
def test_a_short_form_says_what_else_it_may_mean(scritta, altre):
    assert designation.other_keys(scritta) == altre


@pytest.mark.parametrize(
    ("cercato", "sigla", "nome"),
    [
        ("Ou 4", "Ou 4", "Giant Squid Nebula"),
        ("squid nebula", "Ou 4", "Giant Squid Nebula"),
        ("Simeis 57", "DWB 111", "Propeller Nebula"),
        ("DWB 119", "DWB 111", "Propeller Nebula"),
        ("Propeller Nebula", "DWB 111", "Propeller Nebula"),
        ("Pa 30", "Pa 30", None),
        ("PuWe 1", "PuWe 1", None),
        ("Jones 1", "Jn 1", None),
        ("HFG 1", "HFG 1", None),
        ("DeHt 5", "DeHt 5", None),
        ("EGB 6", "EGB 6", None),
        ("Abell 31", "PN Abell 31", None),
        ("A31", "PN Abell 31", None),
        ("M 2-9", "PN M 2-9", "Minkowski's Butterfly"),
        ("PK 219+31.1", "PN Abell 31", None),
        ("Simeis 147", "LBN 822", "Spaghetti Nebula"),
        ("Simeis 22", "LBN 633", None),
        ("VRO 42.05.01", "LBN 769", None),
        ("SNR G166.0+4.3", "LBN 769", None),
        ("Gum 12", "Gum 12", "Gum Nebula"),
        ("Gum 4", "NGC 2359", "Thor's Helmet"),
        ("MW 3", "Mandel-Wilson 3", "Volcano Nebula"),
        ("Mandel-Wilson 9", "Mandel-Wilson 9", None),
        ("DWB 87", "DWB 87", None),
    ],
)
def test_each_one_is_the_first_found_in_the_planner(archivio, cercato, sigla, nome):
    prima = planner_search.find(archivio, cercato, limit=7).rows[0]
    assert (prima.primary, prima.common_name) == (sigla, nome)


def test_both_abell_31_are_found_and_told_apart(archivio):
    righe = planner_search.find(archivio, "Abell 31", limit=7).rows
    esatte = [(r.name, r.type_code) for r in righe if r.match == planner_search.Match.DESIGNATION]
    assert esatte == [("PN Abell 31", "PLANETARY_NEBULA"), ("Abell 31", "GALAXY_CLUSTER")]


def test_a_remnant_and_its_sharpless_are_one_object_as_large_as_the_remnant(archivio):
    resto = lookup.by_designation(archivio, "Sh2 224")
    assert resto is not None
    assert resto.slug == lookup.by_designation(archivio, "G166.0+4.3").slug
    assert (resto.type_code, resto.size_major_arcmin) == ("SUPERNOVA_REMNANT", 55.0)


def test_the_sky_says_which_abell_31(archivio):
    """Con l'ammasso il cielo smentiva il nome e la pagina chiedeva."""
    sopra = posa(archivio, obj="Abell 31", cielo=ABELL_31, hash_="a")
    corta = posa(archivio, obj="A31", cielo=ABELL_31, hash_="b")
    dal_file = posa(archivio, dal_file="A31", cielo=ABELL_31, hash_="c")
    corri(archivio)
    for frame in (sopra, corta, dal_file):
        o = oggetto_di(archivio, frame)
        assert (o["catalog_slug"], o["identity_confidence"]) == ("pk-219p31-1", "certain")


def test_without_a_sky_a_name_of_two_objects_is_asked(archivio):
    frame = posa(archivio, obj="Abell 31", solve="failed", hash_="a")
    solo = posa(archivio, obj="Abell 2151", solve="failed", hash_="b")
    corri(archivio)
    o = oggetto_di(archivio, frame)
    assert (o["catalog_slug"], o["identity_confidence"]) == (None, "low")
    # un solo Abell 2151: le planetarie di Abell finiscono molto prima
    assert oggetto_di(archivio, solo)["catalog_slug"] == "abell-2151"


def test_a_name_of_two_objects_written_by_hand_picks_neither(archivio):
    """Riscrivere `Abell 31` nella scheda prendeva l'ammasso in silenzio, e la regola lo dava anche
    ai frame dopo. La sigla piena sceglie."""
    primo = posa(archivio, obj="Abell 31", solve="failed", hash_="a")
    corri(archivio)
    object_answer.declare_found(archivio, "Abell 31", name="Abell 31")
    dopo = posa(archivio, obj="Abell 31", solve="failed", hash_="b")
    corri(archivio)
    assert [oggetto_di(archivio, f)["catalog_slug"] for f in (primo, dopo)] == [None, None]
    object_answer.declare_found(archivio, "Abell 31", name="PN Abell 31")
    corri(archivio)
    assert [oggetto_di(archivio, f)["catalog_slug"] for f in (primo, dopo)] == ["pk-219p31-1"] * 2


DUE = [("abell-31", "GALAXY_CLUSTER", "name"), ("pk-219p31-1", "PLANETARY_NEBULA", "name")]


def _proposte(conn):
    return {
        chiave: [(c.slug, c.type_code, c.source) for c in voci]
        for chiave, voci in review_page._candidates(conn).items()
    }


def test_the_card_of_a_name_of_two_objects_offers_both(archivio):
    frame = posa(archivio, obj="Abell 31", solve="failed", hash_="a")
    posa(archivio, obj="Il mio campo", solve="failed", hash_="b")
    posa(archivio, obj="M 2-9", solve="failed", hash_="c")
    corri(archivio)
    proposte = _proposte(archivio)
    assert proposte["Abell 31"] == DUE
    assert [slug for slug, _, _ in proposte["M 2-9"]] == [
        lookup.by_designation(archivio, "PN M 2-9").slug
    ]
    assert "Il mio campo" not in proposte
    object_answer.declare_found(archivio, "Abell 31", slug="abell-31")
    corri(archivio)
    assert oggetto_di(archivio, frame)["catalog_slug"] == "abell-31"


@pytest.mark.parametrize("prima_il_cielo", [True, False])
def test_the_frame_the_sky_solved_speaks_for_the_others_of_its_name(archivio, prima_il_cielo):
    """Una serie con una posa non risolta: nei due ordini lo stesso oggetto certo, senza domande."""
    cieli = [ABELL_31, None] if prima_il_cielo else [None, ABELL_31]
    pose = [
        posa(archivio, obj="Abell 31", cielo=c, solve="done" if c else "failed", hash_=str(i))
        for i, c in enumerate(cieli)
    ]
    corri(archivio)
    oggetti = [oggetto_di(archivio, f) for f in pose]
    assert [(o["catalog_slug"], o["identity_confidence"]) for o in oggetti] == [
        ("pk-219p31-1", "certain")
    ] * 2
    assert _proposte(archivio) == {}


def test_with_both_in_the_archive_the_name_is_asked_again(archivio):
    """Le due zone di cielo sono gia' state riprese: nessuna decide da sola."""
    posa(archivio, cielo=ABELL_31, hash_="a")
    posa(archivio, cielo=AMMASSO_31, hash_="b")
    assert identify.catalog_entry_of_name(archivio, "Abell 31") is None
    dubbio = posa(archivio, obj="Abell 31", solve="failed", hash_="c")
    corri(archivio)
    assert oggetto_di(archivio, dubbio)["identity_confidence"] == "low"


def test_an_empty_patch_of_sky_still_offers_the_meanings(archivio):
    posa(archivio, obj="Abell 31", cielo=VUOTO, campo=(0.3, 0.2))
    corri(archivio)
    assert _proposte(archivio)["Abell 31"] == DUE


@pytest.mark.parametrize(
    ("scritta", "voce"),
    [("Abell 31", None), ("abell-31", "abell-31"), ("Abell 2151", "abell-2151"), ("M 31", "m-31")],
)
def test_only_a_name_of_one_object_goes_to_its_entry(archivio, scritta, voce):
    entry = object_answer.catalog_entry(archivio, scritta)
    assert (entry and entry.slug) == voce


def test_a_short_form_is_believed_only_where_the_sky_sees_it(archivio):
    """`MW 5` puo' essere la quinta foto della Via Lattea."""
    via_lattea = posa(archivio, obj="MW 5", cielo=M31, hash_="a")
    fishhook = posa(archivio, obj="MW 5", cielo=MW_5, hash_="b")
    corri(archivio)
    assert oggetto_di(archivio, via_lattea)["catalog_slug"] == "m-31"
    assert oggetto_di(archivio, fishhook)["catalog_slug"] == "mandel-wilson-5"


def test_the_pattern_of_a_list_takes_each_form_with_or_without_separators():
    letto = designation._pattern(("Wolf-Rayet", "WR"))
    for scritta in ("Wolf-Rayet 136", "wolf rayet136", "WolfRayet-136", "wr 0136"):
        trovato = letto.match(scritta)
        assert trovato is not None and trovato.group(1) == "136", scritta
    assert letto.match("xWR 136") is None and letto.match("Wolf 136") is None
    assert designation._pattern(("He",), designation._PARTS).match("He 2-10").group(2) == "10"


def test_a_card_reads_every_field_of_its_candidates(archivio):
    """Le schede dei frame detti "non e' un oggetto" portano il cielo che avevano."""
    fuori = posa(archivio, obj="M 31", cielo=M31, hash_="a")
    corri(archivio)
    object_answer.declare_not_an_object(archivio, "m-31")
    corri(archivio)
    assert oggetto_di(archivio, fuori) is None
    prima = review_page._candidates(archivio)["m-31"][0]
    assert prima.model_dump() == {
        "slug": "m-31", "name": "M 31", "common_name": "Andromeda Galaxy", "in_frame": True,
        "type_code": "GALAXY", "source": "sky",
    }  # fmt: skip
    sotto = {c.in_frame for voci in review_page._candidates(archivio).values() for c in voci}
    assert None not in sotto


def test_a_doubted_body_is_the_first_answer_and_the_sky_follows(archivio):
    luna = posa(archivio, obj="M 45", cielo=M45, hash_="a")
    corri(archivio)
    archivio.execute(
        "UPDATE objects SET catalog_slug = 'body:moon', identity_confidence = 'low'"
        " WHERE id = (SELECT object_id FROM frames WHERE id = ?)",
        (luna,),
    )
    object_candidates.write(archivio)
    righe = archivio.execute(
        "SELECT rank, slug, in_frame FROM object_candidates WHERE object_key = 'body:moon'"
        " ORDER BY rank"
    ).fetchall()
    assert tuple(righe[0]) == (0, "body:moon", 1)
    assert [r["rank"] for r in righe] == list(range(len(righe)))
    assert "m-45" in [r["slug"] for r in righe[1:]]


def test_an_entry_found_online_is_one_to_click(archivio):
    voce = review_page._entry(archivio, "pk-104-29-1")
    assert voce.model_dump() == {
        "slug": "pk-104-29-1", "name": "Jn 1", "common_name": None, "in_frame": None,
        "type_code": "PLANETARY_NEBULA", "source": "online",
    }  # fmt: skip
    assert review_page._entry(archivio, "m-31").common_name == "Andromeda Galaxy"
    assert review_page._entry(archivio, "non-c-e") is None


def test_a_file_name_is_kept_if_it_moves_or_the_sky_sees_it(archivio):
    visti = identify.candidates(archivio, _cielo(*ABELL_31), limit=None)
    planetaria = lookup.by_designation(archivio, "PN Abell 31")
    assert identify._file_name_kept(archivio, "Abell 31 LRGB", visti) == ("Abell 31", planetaria)
    assert identify._file_name_kept(archivio, "12P", visti) == ("12P", None)
    assert identify._file_name_kept(archivio, "M 31", visti) is None
    assert identify._file_name_kept(archivio, None, visti) is None


def test_a_short_form_alone_names_nothing_without_a_sky(archivio):
    frame = posa(archivio, obj="MW 5", solve="failed")
    corri(archivio)
    assert oggetto_di(archivio, frame)["catalog_slug"] is None


def test_the_plain_reading_comes_first_when_the_sky_sees_it(archivio):
    m31 = lookup.by_designation(archivio, "M 31")
    visti = identify.candidates(archivio, _cielo(*M31), limit=None)
    assert identify._seen_reading(archivio, "M 31", visti) == m31
    assert identify._seen_reading(archivio, "Abell 31", visti) is None
    assert identify._seen_reading(archivio, None, visti) is None


def _cielo(ra, dec):
    return {"ra_deg": ra, "dec_deg": dec, "width_deg": 1.5, "height_deg": 1.0,
            "rotation_deg": 0.0, "width_px": 2700,
            "height_px": 1800, "scale_arcsec": 2.0}  # fmt: skip
