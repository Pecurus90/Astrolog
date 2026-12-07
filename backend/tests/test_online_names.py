"""Un nome che il catalogo non ha, cercato online (passo 41.5): ogni clic chiede a Sesame, la
risposta resta scritta per la pagina; se Sesame lo porta a una voce del catalogo, la proposta e'
quella voce, mai un secondo oggetto (catalogo.md, "Le mie ore non si sparpagliano")."""

import urllib.error

import pytest

from astrolog import net
from astrolog.catalog import sesame
from astrolog.spine import online_names
from sesame_bench import REAL_NOTHING, REAL_PGC_2557, REAL_SH2_129, REAL_UGC_12158, asks

ORA = "2026-12-03T09:00:00Z"
DOPO = "2026-12-04T09:00:00Z"


@pytest.mark.parametrize(
    ("name", "key"),
    [
        ("Sh2-129", "SH2|129"),  # una sigla: la chiave del catalogo
        ("Sh2 129", "SH2|129"),
        ("UGC 12158", "ugc 12158"),
        ("  North   America Nebula ", "north america nebula"),
        ("SH  2-129", "SH2|129"),  # la grafia di SIMBAD e' la stessa sigla
    ],
)
def test_one_key_for_every_spelling_the_catalog_or_the_header_unites(name, key):
    assert online_names.key_of(name) == key


def test_a_name_only_sesame_knows_is_proposed_with_its_coordinates(archivio):
    out = online_names.ask(archivio, "UGC 12158", ORA, asks(REAL_UGC_12158))
    assert out == online_names.Lookup(
        key="ugc 12158",
        name="UGC 12158",
        found=True,
        oname="Z 452-45",
        ra_deg=340.54386908,
        dec_deg=19.99691312,
        type_code="GALAXY",
        resolver=sesame.Resolver.SIMBAD,
        slug=None,
        asked_at=ORA,
    )
    assert online_names.read(archivio) == {"ugc 12158": out}


def test_a_name_sesame_gives_a_catalog_name_for_is_that_entry(archivio):
    out = online_names.ask(archivio, "PGC 2557", ORA, asks(REAL_PGC_2557))
    assert isinstance(out, online_names.Lookup)
    assert (out.found, out.oname, out.slug) == (True, "M 31", "m-31")
    assert online_names.read(archivio)["pgc 2557"] == out


def test_a_spelling_the_catalog_does_not_parse_lands_on_the_entry_by_its_place(archivio):
    # `SH 2-129` non e' una sigla per il catalogo: la posizione di Sesame cade nella voce sh2-129
    out = online_names.ask(archivio, "SH 2-129", ORA, asks(REAL_SH2_129))
    assert isinstance(out, online_names.Lookup)
    assert out.slug == "sh2-129"


def _somewhere(ra: float, dec: float) -> str:
    """UGC 12158 spostata: un nome che il catalogo non ha, in un punto scelto."""
    return REAL_UGC_12158.replace("340.54386908", str(ra)).replace("19.99691312", str(dec))


@pytest.mark.parametrize(
    ("ra", "dec", "slug"),
    [
        (283.395875, 33.028583 + 0.99 / 60, "m-57"),  # 1,27': conta il minuto d'arco di portata
        (283.395875, 33.028583 + 1.13 / 60, None),  # appena fuori, e IC 1296 a 3,6'
        (339.266708, 34.415528 + 4.4 / 60, "ngc-7331"),  # dentro il semiasse di 4,6'
        (339.266708, 34.415528 + 5.1 / 60, None),  # fuori; NGC 7336 a 3,9' e' piccola
        (81.867157, -3.965235 - 9.9, "sh2-276"),  # a 594' dal centro, dentro i suoi 600'
    ],
)
def test_a_place_lands_on_an_entry_only_within_its_reach(archivio, ra, dec, slug):
    out = online_names.ask(archivio, "UGC 12158", ORA, asks(_somewhere(ra, dec)))
    assert isinstance(out, online_names.Lookup)
    assert out.slug == slug


def test_sesame_s_own_name_wins_over_its_place(archivio):
    # Sesame dice M 31 ma con una posizione lontana: vale la sigla, come per l'header
    altrove = REAL_PGC_2557.replace("41.26875", "-30.0")
    out = online_names.ask(archivio, "PGC 2557", ORA, asks(altrove))
    assert isinstance(out, online_names.Lookup)
    assert out.slug == "m-31"


def test_nobody_knows_the_name_and_that_is_written_too(archivio):
    out = online_names.ask(archivio, "Nessun Oggetto Cosi", ORA, asks(REAL_NOTHING))
    assert isinstance(out, online_names.Lookup)
    assert (out.found, out.oname, out.ra_deg, out.slug) == (False, None, None, None)
    assert online_names.read(archivio)["nessun oggetto cosi"].found is False


def test_without_network_nothing_is_written_and_the_old_answer_stays(archivio):
    online_names.ask(archivio, "UGC 12158", ORA, asks(REAL_UGC_12158))
    out = online_names.ask(archivio, "UGC 12158", DOPO, asks(urllib.error.URLError("giu'")))
    assert out is net.Failure.UNREACHABLE
    assert online_names.read(archivio)["ugc 12158"].asked_at == ORA


def test_every_click_asks_again_and_the_new_answer_replaces_the_old(archivio):
    online_names.ask(archivio, "UGC 12158", ORA, asks(REAL_NOTHING))
    fetch = asks(REAL_UGC_12158)
    out = online_names.ask(archivio, "UGC 12158", DOPO, fetch)
    assert len(fetch.calls) == 1
    assert isinstance(out, online_names.Lookup)
    assert online_names.read(archivio)["ugc 12158"] == out
    assert (out.found, out.asked_at) == (True, DOPO)
