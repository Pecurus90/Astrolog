"""Part two of the catalogue: what each look of the boards becomes (piano 44.3.2.8.1)."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import catalogo_aspetti as ca


def look(sig: str, family: str = "pezzo", match: dict | None = None) -> dict:
    return {"sig": f"{family}|al-x|{sig}", "family": family, "match": match or {}}


def test_kept_look_and_data_colour_and_retouch() -> None:
    kept = look("color:red;padding-top:8px")
    assert "tieni" in ca.verdict(kept, kept)
    assert "colore dai dati" in ca.verdict(look("color:blue;padding-top:8px"), kept)
    other = ca.verdict(look("color:red;padding-top:8px;font-weight:700"), kept)
    assert "variante o ritocco?" in other and "font-weight" in other
    card = ca.verdict(look("color:red;padding-top:12px"), kept, one_size=True)
    assert "ritocco: diventa" in card and "padding-top" in card


def test_bare_control_becomes_the_nearest_button_or_its_family_piece() -> None:
    small = look("height:36px", "pulsanti", {"testo": 3, "pieno": 1})
    small["classes"] = {"(a)": 4}
    assert ca.bare_into(small) == "Come un collegamento"
    assert ca.bare_into(look("", "scelte", {"pieno": 5})) == "voce di una Scelta"


def test_height_alone_is_the_content_not_a_look() -> None:
    kept = look("color:red;height:40px")
    assert "altezza dal contenuto" in ca.verdict(look("color:red;height:90px"), kept)


def test_a_bare_link_only_resembles_a_button_for_marco_to_decide() -> None:
    small = look("height:36px", "pulsanti", {"tenue": 2})
    small["classes"] = {"(button)": 2}
    assert "somiglia a Terza: da decidere" in ca.bare_verdict(small)
    assert "diventa voce di una Scelta" in ca.bare_verdict(look("", "scelte"))


def test_an_image_or_a_tile_is_no_simple_control() -> None:
    tall = look("height:150px", "pulsanti", {"pieno": 1})
    tall["classes"] = {"(a)": 1}
    assert ca.bare_into(tall) == ""
    figure = look("height:30px", "pulsanti", {"pieno": 1})
    figure["classes"] = {"(figure)": 1}
    assert ca.bare_into(figure) == ""
