"""Quali oggetti si vedono sulla foto del cielo e quando (carta.md, "Cosa c'e' qui"): il gruppo e la
sigla di una voce, chi viene prima, e quanto lontano sta da chi gli sta davanti."""

import json
import math

import pytest

from astrolog.catalog import bundle, load
from astrolog.catalog.sky_labels import WHOLE_SKY_DEG, SkyGroup, label_of, labels

vero = bundle.path


def _voce(slug, *sigle, ra=0.0, dec=0.0, **altro):
    return {"slug": slug, "name": slug, "ra": ra, "dec": dec, "constellation": "And",
            "type_code": "GALAXY", "n": [list(s) for s in sigle], **altro}  # fmt: skip


@pytest.mark.parametrize(
    ("sigle", "gruppo", "sigla"),
    [
        ([("NGC", "224"), ("M", "31")], SkyGroup.MESSIER, "M 31"),
        ([("NGC", "7000"), ("C", "20")], SkyGroup.NGC, "NGC 7000"),
        ([("LBN", "1"), ("IC", "434")], SkyGroup.IC, "IC 434"),
        ([("C", "9"), ("Sh2", "155")], SkyGroup.SHARPLESS, "Sh2 155"),
        ([("LBN", "9"), ("RCW", "3"), ("Sh2", "7")], SkyGroup.SHARPLESS, "Sh2 7"),
        ([("RCW", "36")], SkyGroup.SHARPLESS, "RCW 36"),
        ([("Ced", "2"), ("LBN", "5")], SkyGroup.LBN, "LBN 5"),
        ([("Ced", "2"), ("vdB", "5")], SkyGroup.VDB, "vdB 5"),
        ([("LDN", "2"), ("B", "33")], SkyGroup.DARK, "B 33"),
        ([("LDN", "1622")], SkyGroup.DARK, "LDN 1622"),
        ([("Abell", "39")], SkyGroup.OTHER, "x"),
        ([], SkyGroup.OTHER, "x"),
    ],
)
def test_an_object_takes_the_first_catalogue_of_the_list(sigle, gruppo, sigla):
    assert label_of(_voce("x", *sigle)) == (gruppo, sigla)


@pytest.mark.parametrize(
    "fonte",
    ["ledu2022", "fesen2024", "drechsler2023", "corradi2014", "fesen2023", "mandel2005"],
)
def test_a_new_discovery_is_a_group_of_its_own(fonte):
    assert label_of(_voce("StDr 1", ("StDr", "1"), src={"_": fonte})) == (
        SkyGroup.RECENT,
        "StDr 1",
    )


def test_an_old_remnant_is_no_discovery_and_a_known_catalogue_comes_first():
    assert label_of(_voce("x", ("SNR", "G1.0-0.1"), src={"_": "green2024"}))[0] is SkyGroup.OTHER
    assert label_of(_voce("x", ("Sh2", "1"), src={"_": "ledu2022"}))[0] is SkyGroup.SHARPLESS


def _distanze(voci):
    return {v["slug"]: d for v, (_, _, d) in zip(voci, labels(voci), strict=True)}


def test_the_first_of_a_group_is_always_there_the_next_waits_for_its_room():
    """Il piu' grande e luminoso ha tutto il cielo; un altro la distanza dal piu' vicino davanti."""
    d = _distanze([
        _voce("debole", ("NGC", "2"), ra=3, size_major_arcmin=5, magnitude=12),
        _voce("primo", ("NGC", "1"), ra=0, size_major_arcmin=90, magnitude=4),
        _voce("medio", ("NGC", "3"), ra=10, size_major_arcmin=20, magnitude=9),
    ])  # fmt: skip
    assert d["primo"] == WHOLE_SKY_DEG
    assert d["medio"] == pytest.approx(10)
    assert d["debole"] == pytest.approx(3)


def test_groups_do_not_push_each_other_away():
    d = _distanze([
        _voce("m", ("M", "1"), size_major_arcmin=90, magnitude=4),
        _voce("n", ("NGC", "1"), ra=0.1, size_major_arcmin=1, magnitude=15),
    ])  # fmt: skip
    assert d == {"m": WHOLE_SKY_DEG, "n": WHOLE_SKY_DEG}


def test_without_a_magnitude_the_size_decides_alone():
    """Una nebulosa oscura non ha magnitudine: non per questo sta in fondo."""
    d = _distanze([
        _voce("grande", ("LDN", "1"), size_major_arcmin=100),
        _voce("piccola", ("LDN", "2"), ra=5, size_major_arcmin=10),
        _voce("ignota", ("LDN", "3"), ra=5.5),
    ])  # fmt: skip
    assert d["grande"] == WHOLE_SKY_DEG
    assert d["piccola"] == pytest.approx(5)
    assert d["ignota"] == pytest.approx(0.5)


def test_size_and_brightness_count_the_same():
    """La piu' grande e' la piu' debole: conta la media, l'ordine di nessuna delle due."""
    d = _distanze([
        _voce("grande", ("NGC", "1"), ra=10, size_major_arcmin=100, magnitude=10),
        _voce("media", ("NGC", "2"), ra=0, size_major_arcmin=50, magnitude=4),
        _voce("piccola", ("NGC", "3"), ra=12, size_major_arcmin=10, magnitude=5),
    ])  # fmt: skip
    assert d["media"] == WHOLE_SKY_DEG
    assert d["grande"] == pytest.approx(10) and d["piccola"] == pytest.approx(2)


def test_with_and_without_a_magnitude_share_one_scale():
    """Posti: prima 0,625, senza magnitudine 0,5, debole 0,125."""
    d = _distanze([
        _voce("debole", ("NGC", "3"), ra=30, size_major_arcmin=20, magnitude=12, common_name="D"),
        _voce("senza", ("NGC", "2"), ra=10, size_major_arcmin=30, common_name="S"),
        _voce("prima", ("NGC", "1"), ra=0, size_major_arcmin=40, magnitude=5),
        _voce("ultima", ("NGC", "4"), ra=100, size_major_arcmin=10),
    ])  # fmt: skip
    assert d["prima"] == WHOLE_SKY_DEG
    assert d["senza"] == pytest.approx(10) and d["debole"] == pytest.approx(20)


def test_a_tiny_known_size_goes_before_an_unknown_one():
    d = _distanze([
        _voce("ignota", ("LDN", "1")),
        _voce("minuscola", ("LDN", "2"), ra=1, size_major_arcmin=0.5),
    ])  # fmt: skip
    assert d["minuscola"] == WHOLE_SKY_DEG


def test_at_equal_rank_a_common_name_goes_first():
    d = _distanze([
        _voce("sigla", ("IC", "1")),
        _voce("noto", ("IC", "2"), ra=1, common_name="Flaming Star"),
    ])  # fmt: skip
    assert d["noto"] == WHOLE_SKY_DEG and d["sigla"] == pytest.approx(1)


def test_the_distance_crosses_the_zero_of_right_ascension():
    d = _distanze([
        _voce("a", ("IC", "1"), ra=359.5, size_major_arcmin=9),
        _voce("b", ("IC", "2"), ra=0.5, size_major_arcmin=2),
    ])  # fmt: skip
    assert d["b"] == pytest.approx(1)


def test_an_empty_catalogue_has_no_labels():
    assert labels([]) == []


def test_the_load_writes_them(conn, tmp_path):
    voci = [_voce("m-31", ("NGC", "224"), ("M", "31"), size_major_arcmin=190, magnitude=3.4,
                  magnitude_band="V")]  # fmt: skip
    file = tmp_path / "catalogo-prova-1.json"
    file.write_text(json.dumps({"version": "p", "objects": voci}), encoding="utf-8")
    load.load_catalog(conn, file)
    riga = conn.execute("SELECT * FROM catalog_labels").fetchone()
    assert tuple(riga) == ("m-31", "messier", "M 31", WHOLE_SKY_DEG)


def test_on_the_real_catalogue_every_view_has_a_few_of_each_group():
    """Il catalogo vero: a 7,5 gradi di posto (60 di vista) e a 0,75 (6), nessun gruppo affolla."""
    file = vero()
    if file is None:
        pytest.skip("catalogo non impacchettato")
    _, voci = bundle.read(file)
    trovate = labels(voci)
    versori = [load.unit_vector(v["ra"], v["dec"]) for v in voci]
    for centro in ((314.75, 44.37), (83.8, -5.4), (187.7, 12.4), (10.7, 41.3)):
        qui = load.unit_vector(*centro)
        for vista in (60, 20, 6):
            vicino = math.cos(math.radians(vista / 2))
            conto: dict[str, int] = {}
            for (gruppo, _, posto), u in zip(trovate, versori, strict=True):
                if posto >= vista / 8 and math.sumprod(qui, u) >= vicino:
                    conto[gruppo] = conto.get(gruppo, 0) + 1
            assert conto and max(conto.values()) <= 60  # 8 x 8 posti, in un cerchio
    # Andromeda c'e' da lontano, le sue due compagne solo da vicino
    d = {v["slug"]: posto for v, (_, _, posto) in zip(voci, trovate, strict=True)}
    assert d["m-31"] > 10 > 1 > d["m-32"]
