"""Catalogue of the standard pieces (piano 44.3.2.8.1): kept variants, what each look becomes."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import catalogo_pezzi as cp

BUTTONS = cp.family("pulsanti")


def test_modifiers_of_a_class_set() -> None:
    assert cp.modifiers("al-bottone al-bottone--icona al-bottone--tenue", "al-bottone") == (
        "icona",
        "tenue",
    )
    assert cp.modifiers("(a)", "al-bottone") == ()


def test_layout_modifiers_leave_the_look() -> None:
    cls = "al-bottone al-bottone--a-sinistra al-bottone--blocco al-bottone--contorno"
    assert cp.target(BUTTONS, cls) == ("contorno",)


def test_shape_modifiers_keep_the_kind_marco_14_12() -> None:
    assert cp.target(BUTTONS, "al-bottone al-bottone--icona al-bottone--tenue") == ("tenue",)
    assert cp.target(BUTTONS, "al-bottone al-bottone--copia") == ("tenue",)
    pills = cp.family("pillole")
    assert cp.target(pills, "al-pillola al-pillola--mancante") == ("neutra",)


def test_a_fused_variant_becomes_its_target() -> None:
    assert cp.target(BUTTONS, "al-bottone al-bottone--rovescio al-bottone--tenue") == ("tenue",)
    pills = cp.family("pillole")
    cls = "al-pillola al-pillola--buona al-pillola--micro al-pillola--su-carta"
    assert cp.target(pills, cls) == ("buona", "piccola")


def test_a_piece_without_variant_becomes_its_kept_variant() -> None:
    assert cp.target(BUTTONS, "al-bottone") == ("testo",)
    assert cp.target(cp.family("tendine"), "al-tendina al-tendina--piena") == ("freccia",)


def test_a_bare_control_has_no_target() -> None:
    assert cp.target(BUTTONS, "(a)") is None


def test_every_target_is_a_kept_variant() -> None:
    for fam in cp.FAMILIES:
        kept = {v.mods for v in fam.variants if v.into is None}
        for v in fam.variants:
            if v.into is not None and v.into:
                assert v.into in kept, (fam.key, v.mods)


def test_page_lists_each_family_and_the_counts() -> None:
    looks = [{"family": "pulsanti", "count": 5, "classes": {"al-bottone al-bottone--pieno": 5}}]
    page = cp.page(looks)
    assert "Pulsanti" in page and "Pillole" in page
    assert "5 elementi" in page
