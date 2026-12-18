"""Le regole dei fogli (piano 44.3.2.2.1), viste rosse.

Ogni selettore entra nel catalogo col commento che ha sopra e le sue dichiarazioni: se il lettore
sbaglia una graffa o attacca un commento alla regola sbagliata, il catalogo dice il falso e il
confronto dei simili non trova la regola copiata.
"""

import os
import sys
import textwrap

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import catalogo_css as css

SHEET = textwrap.dedent(
    """\
    @import url("caratteri.css");
    /* ==================== */
    html, body { margin: 0; height: 100%; }

    /* The page card. */
    .carta { display: flex;
      /* inner note */ GAP: 4px }
    .carta--piena { display: flex; gap: 4px; }

    /* Lays the phone. */
    @media (max-width: 600px) {
      /* Narrow card. */
      .carta { display: block; }
    }
    @keyframes gira { from { opacity: 0 } to { opacity: 1 } }
    .citato::after { content: "}"; color: red; }
    """
)


def _by_name(text=SHEET):
    return {r.name: r for r in css.rules("frontend/src/stili/app.css", text)}


def test_every_rule_with_its_context_and_no_keyframes():
    assert list(_by_name()) == [
        "html, body",
        ".carta",
        ".carta--piena",
        ".carta @media (max-width: 600px)",
        ".citato::after",
    ]


def test_a_rule_inside_a_scope_keeps_its_name_and_the_contexts_within():
    text = "@scope (.v) {\n  /* Card. */\n  .a { gap: 0 }\n  @media (x) { .b { gap: 0 } }\n}\n"
    rules = {r.name: r for r in css.rules("frontend/src/stili/app.css", text)}
    assert list(rules) == [".a", ".b @media (x)"]
    assert rules[".a"].comment == "Card."


def test_the_comment_right_above_describes_the_rule_and_only_the_first():
    rules = _by_name()
    assert rules[".carta"].comment == "The page card."
    assert rules[".carta--piena"].comment == ""
    assert rules[".carta @media (max-width: 600px)"].comment == "Narrow card."


def test_a_comment_inside_the_selector_describes_nothing():
    [rule] = css.rules("x.css", "/* Card. */\n.a /* inner */ .b { color: red }")
    assert (rule.name, rule.comment) == (".a .b", "Card.")
    [rule] = css.rules("x.css", ".a /* inner */ .b { color: red }")
    assert rule.comment == ""


def test_a_banner_is_no_description():
    rules = _by_name()
    assert rules["html, body"].comment.startswith("=")
    assert not css.described(rules["html, body"])
    assert css.described(rules[".carta"])


def test_declarations_ignore_comments_spaces_and_the_name_case():
    rules = _by_name()
    assert rules[".carta"].declarations == {"display:flex", "gap:4px"}
    assert rules[".citato::after"].declarations == {'content:"}"', "color:red"}


def test_same_declarations_under_the_same_context_are_a_group():
    groups = css.identical(list(_by_name().values()))
    assert [[r.name for r in g] for g in groups] == [[".carta", ".carta--piena"]]


def test_near_pairs_share_three_quarters():
    text = (
        ".a { a: 1; b: 2; c: 3; d: 4 }\n.b { a: 1; b: 2; c: 3; d: 4; e: 5 }\n"
        ".c { a: 1; z: 9; y: 8 }"
    )
    pairs = css.near(css.rules("x.css", text))
    assert [(a.name, b.name) for a, b in pairs] == [(".a", ".b")]


def test_design_sheets_are_told_apart():
    assert css.is_design("frontend/src/stili/consegna/astrolog.css")
    assert css.is_design("frontend/src/stili/astrolog.css")
    assert not css.is_design("frontend/src/stili/app.css")
