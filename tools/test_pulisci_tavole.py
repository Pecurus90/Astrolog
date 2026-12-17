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


def test_a_data_value_on_a_scaled_property_keeps_the_style_whole() -> None:
    assert pt.split("display:flex;gap:{{ L.gap }}", "stat").rule == ()
    assert pt.split("color:red;font-size:{{ L.h2 }}", "stat").rule == ()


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


def test_board_style_leaves_whole_and_a_framed_board_takes_its_class() -> None:
    frame = "<style>html,body{margin:0;background:var(--tavola-fondo)}</style>\n"
    text = f"<html>\n<body>\n<x-dc>\n<helmet>\n{frame}</helmet>\n</x-dc></body></html>"
    out = pt.unstyled(text)
    assert out.startswith('<html class="al-tavola">\n<body class="al-tavola">')
    assert "<style>" not in out
    runtime = '<x-dc><helmet><style>[data-sc-name^="componenti/"]{display:contents}</style>'
    assert pt.unstyled(runtime + "</helmet></x-dc>") == "<x-dc></x-dc>"


def test_nina_boards_are_left_as_they_are(tmp_path) -> None:
    (tmp_path / "astrolog.css").write_text("@layer tavola;\n", encoding="utf-8")
    board = "<html><body><x-dc><helmet><style>p{color:red}</style></helmet>"
    board += '<b style="color:red">x</b></x-dc></body></html>'
    (tmp_path / "Opzioni NINA.dc.html").write_text(board, encoding="utf-8")
    assert pt.clean(tmp_path) == (0, 0)
    assert pt.unstyle(tmp_path) == 0
    assert (tmp_path / "Opzioni NINA.dc.html").read_text(encoding="utf-8") == board


def test_layer_appended_last() -> None:
    sheet = "@layer tavola, pezzi;\n@layer pezzi { .a { color: red; } }\n"
    out = pt.with_layer(sheet, {"al-x__testo-1": ("color: red",)})
    assert out.startswith("@layer tavola, pezzi, ritocchi;\n")
    assert out.endswith("@layer ritocchi {\n.al-x__testo-1 { color: red; }\n}\n")
