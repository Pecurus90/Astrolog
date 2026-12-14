"""Inline styles of the boards become classes (piano 44.3.2.8.1): same cascade, data as --vars."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pulisci_tavole as pt


def test_declarations_split_outside_templates_and_parens() -> None:
    written = "color:red; background:url(a;b);width:{{ a ? 'x;y' : z }}"
    assert pt.declarations(written) == [
        ("color", "red"),
        ("background", "url(a;b)"),
        ("width", "{{ a ? 'x;y' : z }}"),
    ]


def test_role_from_layout() -> None:
    assert pt.role([("display", "grid")]) == "griglia"
    assert pt.role([("display", "flex"), ("flex-direction", "column")]) == "colonna"
    assert pt.role([("display", "flex")]) == "riga"
    assert pt.role([("position", "absolute"), ("left", "0")]) == "strato"
    assert pt.role([("font-size", "12px"), ("color", "red")]) == "testo"
    assert pt.role([("width", "4px")]) == "blocco"


def test_static_into_rule_data_into_custom_property() -> None:
    style = pt.split("display:flex;left:{{ g.x }}px;--n:{{ n }}", "stat")
    assert style.rule == ("display: flex", "left: var(--stat-left, revert-layer)")
    assert style.kept == "--stat-left:{{ g.x }}px;--n:{{ n }}"


def test_class_added_to_tag_or_written_new() -> None:
    names = pt.Names("al-stat", set())
    markup = '<div class="al-a" style="display:grid"></div><span style="color:red">x</span>'
    out, rules = pt.rewrite(markup, names, "stat")
    first, second = '<div class="al-a al-stat__griglia-1">', '<span class="al-stat__testo-1">'
    assert out == f"{first}</div>{second}x</span>"
    assert rules == {"al-stat__griglia-1": ("display: grid",), "al-stat__testo-1": ("color: red",)}


def test_same_declarations_share_one_class_and_taken_names_skipped() -> None:
    names = pt.Names("al-stat", {"al-stat__testo-1"})
    markup = '<b style="color:red"></b><i style="color:red"></i>'
    out, rules = pt.rewrite(markup, names, "stat")
    assert out == '<b class="al-stat__testo-2"></b><i class="al-stat__testo-2"></i>'
    assert list(rules) == ["al-stat__testo-2"]


def test_style_left_with_only_data_custom_properties() -> None:
    names = pt.Names("al-stat", set())
    out, rules = pt.rewrite('<i style="--n:{{ n }}"></i>', names, "stat")
    assert out == '<i style="--n:{{ n }}"></i>'
    assert rules == {}


def test_layer_appended_last() -> None:
    sheet = "@layer tavola, pezzi;\n@layer pezzi { .a { color: red; } }\n"
    out = pt.with_layer(sheet, {"al-x__testo-1": ("color: red",)})
    assert out.startswith("@layer tavola, pezzi, ritocchi;\n")
    assert out.endswith("@layer ritocchi {\n.al-x__testo-1 { color: red; }\n}\n")
