"""Sesame del CDS (passo 41.5): un nome che il catalogo non conosce, cercato online a richiesta.

Portati da old/backend/tests/test_sesame.py coi loro XML; in piu' tre risposte vere del 3/12/2026
(cds.unistra.fr, rimandato al mirror del CfA)."""

import urllib.error

import pytest

from astrolog import net
from astrolog.catalog import family, sesame
from sesame_bench import REAL_M31_CACHED, REAL_NOTHING, REAL_SH2_129, asks

# Da old: SIMBAD vuoto, NED risponde.
CASCADE_NED = """<?xml version="1.0" encoding="UTF-8"?>
<Sesame>
<Target option="SNV">
<name>Some Galaxy</name>
<Resolver name="S=Simbad">
<INFO>***  Nothing found ***</INFO>
</Resolver>
<Resolver name="N=NED">
<otype>Gal</otype>
<jradeg>180.0</jradeg>
<jdedeg>10.0</jdedeg>
</Resolver>
</Target>
</Sesame>
"""

# Da old: ogni fonte risponde, nessuna conosce il nome.
NOT_FOUND_EVERYWHERE = """<?xml version="1.0" encoding="UTF-8"?>
<Sesame>
<Target option="SNV">
<name>XYZ_NOT_A_REAL_NAME</name>
<Resolver name="S=Simbad"><INFO>***  Nothing found ***</INFO></Resolver>
<Resolver name="N=NED"><INFO>***  Nothing found ***</INFO></Resolver>
<Resolver name="V=VizieR"><INFO>***  Nothing found ***</INFO></Resolver>
</Target>
</Sesame>
"""

# Da old: SIMBAD senza coordinate si salta, NED le ha.
SIMBAD_WITHOUT_COORDINATES = """<?xml version="1.0" encoding="UTF-8"?>
<Sesame>
<Target option="SNV">
<name>Edge case</name>
<Resolver name="S=Simbad"><otype>HII</otype></Resolver>
<Resolver name="N=NED"><otype>EmN</otype><jradeg>300.0</jradeg><jdedeg>40.0</jdedeg></Resolver>
</Target>
</Sesame>
"""

UNKNOWN_RESOLVER_FIRST = """<?xml version="1.0" encoding="UTF-8"?>
<Sesame>
<Target option="SNV">
<name>Edge case</name>
<Resolver name="X=Altro"><otype>G</otype><jradeg>1.0</jradeg><jdedeg>2.0</jdedeg></Resolver>
<Resolver name="V=VizieR"><jradeg>3.0</jradeg><jdedeg>4.0</jdedeg></Resolver>
</Target>
</Sesame>
"""


def test_a_name_simbad_knows_comes_back_with_its_coordinates_and_type():
    fetch = asks(REAL_SH2_129)
    found = sesame.resolve("Sh2-129", fetch)
    assert found == sesame.Found(
        oname="SH 2-129",
        ra_deg=317.95,
        dec_deg=59.95,
        type_code="HII_REGION",
        resolver=sesame.Resolver.SIMBAD,
    )
    assert fetch.calls == ["https://cds.unistra.fr/cgi-bin/nph-sesame/-oxp/SNV?Sh2-129"]


def test_the_name_travels_quoted_and_trimmed():
    fetch = asks(REAL_NOTHING)
    sesame.resolve("  Sh 2-129 &x ", fetch)
    assert fetch.calls == ["https://cds.unistra.fr/cgi-bin/nph-sesame/-oxp/SNV?Sh%202-129%20%26x"]


def test_the_cds_cache_label_is_still_simbad():
    found = sesame.resolve("M31", asks(REAL_M31_CACHED))
    assert isinstance(found, sesame.Found)
    assert (found.resolver, found.oname, found.type_code) == (
        sesame.Resolver.SIMBAD,
        "M 31",
        "GALAXY",
    )


def test_nobody_knows_the_name():
    assert sesame.resolve("Nessun Oggetto Cosi", asks(REAL_NOTHING)) is None
    assert sesame.resolve("XYZ", asks(NOT_FOUND_EVERYWHERE)) is None


def test_the_cascade_falls_to_ned_whose_types_are_not_simbad_s():
    found = sesame.resolve("Some Galaxy", asks(CASCADE_NED))
    assert found == sesame.Found(
        oname="Some Galaxy",  # NED senza `oname`: il nome chiesto
        ra_deg=180.0,
        dec_deg=10.0,
        type_code=None,
        resolver=sesame.Resolver.NED,
    )


def test_a_source_without_coordinates_is_skipped():
    found = sesame.resolve("Edge case", asks(SIMBAD_WITHOUT_COORDINATES))
    assert isinstance(found, sesame.Found)
    assert (found.resolver, found.ra_deg, found.dec_deg) == (sesame.Resolver.NED, 300.0, 40.0)


def test_an_unknown_source_is_skipped_and_vizier_counts():
    found = sesame.resolve("Edge case", asks(UNKNOWN_RESOLVER_FIRST))
    assert isinstance(found, sesame.Found)
    assert (found.resolver, found.ra_deg, found.dec_deg) == (sesame.Resolver.VIZIER, 3.0, 4.0)


@pytest.mark.parametrize("name", [None, "", "   "])
def test_an_empty_name_never_goes_out(name):
    fetch = asks(REAL_SH2_129)
    assert sesame.resolve(name, fetch) is None
    assert fetch.calls == []


@pytest.mark.parametrize(
    "fault",
    [
        urllib.error.URLError(TimeoutError("timed out")),
        urllib.error.URLError("no route"),
        urllib.error.HTTPError("u", 503, "down", {}, None),  # type: ignore[arg-type]
    ],
)
def test_a_network_fault_says_so(fault):
    assert sesame.resolve("Sh2-129", asks(fault)) is net.Failure.UNREACHABLE


@pytest.mark.parametrize("body", ["<Sesame><Target>", "", {"json": 1}, 42])
def test_an_answer_that_is_not_sesame_xml_is_a_fault(body):
    assert sesame.resolve("Sh2-129", asks(body)) is net.Failure.UNREACHABLE


def test_no_target_is_nobody_knows():
    xml = '<?xml version="1.0"?><Sesame></Sesame>'
    assert sesame.resolve("Sh2-129", asks(xml)) is None


def test_the_watched_timeout_by_default(monkeypatch):
    seen = []
    monkeypatch.setattr(sesame, "_fetch", lambda url, timeout_s: seen.append((url, timeout_s)))
    sesame.resolve("Sh2-129")
    assert seen == [(f"{sesame.URL}?Sh2-129", net.WATCHED_TIMEOUT_S)]


@pytest.mark.parametrize(
    "resolver",
    [
        "<Resolver><jradeg>1.0</jradeg><jdedeg>2.0</jdedeg></Resolver>",  # senza nome
        '<Resolver name="S=Simbad"><jradeg>1.0</jradeg></Resolver>',  # senza declinazione
        '<Resolver name="S=Simbad"><jdedeg>2.0</jdedeg></Resolver>',  # senza ascensione retta
        '<Resolver name="S=Simbad"><jradeg>uno</jradeg><jdedeg>2.0</jdedeg></Resolver>',
    ],
)
def test_a_source_that_does_not_say_who_or_where_is_skipped(resolver):
    xml = f"<Sesame><Target>{resolver}</Target></Sesame>"
    assert sesame.resolve("Edge case", asks(xml)) is None


def test_every_type_is_one_the_catalog_has():
    assert set(sesame._TYPES.values()) <= set(family.TYPE_FAMILY)


@pytest.mark.parametrize(
    ("otype", "code"),
    [
        ("HII", "HII_REGION"),
        ("GNe", "NEBULA"),
        ("RNe", "REFLECTION_NEBULA"),
        ("DNe", "DARK_NEBULA"),
        ("PN", "PLANETARY_NEBULA"),
        ("SNR", "SUPERNOVA_REMNANT"),
        ("OpC", "OPEN_CLUSTER"),
        ("GlC", "GLOBULAR_CLUSTER"),
        ("Cl*", "STAR_CLUSTER"),
        ("G", "GALAXY"),
        ("Sy2", "GALAXY"),
        ("GiP", "GALAXY"),
        ("GrG", "GALAXY_GROUP"),
        ("CGG", "GALAXY_GROUP"),
        ("ClG", "GALAXY_CLUSTER"),
        ("*", "STAR"),
        ("**", "DOUBLE_STAR"),
        ("WR*", "NOVA_WR"),
        ("No*", "NOVA_WR"),
        ("MoC", None),  # una nube molecolare: nessuno dei nostri codici
        (None, None),
    ],
)
def test_simbad_types_in_the_catalog_s_codes(otype, code):
    assert sesame.type_code_of(otype) == code
