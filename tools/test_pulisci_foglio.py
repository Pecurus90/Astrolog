"""The desktop sheet cleaned by tool (piano 44.3.2.8): tokens for written values, merged rules."""

import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import aspetto
import pulisci_foglio as pf
from ordine import ROOT

TOKENS = (
    ":root {\n  --s-3: 8px; --r-2: 8px; --t-nota: 12px; --raggio-pillola: 999px;"
    " --nero: #000000;\n}\n"
)
SPEC = ROOT / "tools" / "fattorizza.mjs"


def _tokenized(rule: str) -> str:
    text = TOKENS + rule
    found, at = [], len(TOKENS)
    for value, kind in _values(rule):
        start = text.index(value, at)
        found.append(pf.Written(start, start + len(value), value, kind))
        at = start + len(value)
    return pf.tokenize(text, found)


def _values(rule: str) -> list[tuple[str, str]]:
    found = []
    for word in rule.replace(";", " ").replace("}", " ").split():
        if word.endswith("px"):
            found.append((word, "length"))
        elif word.startswith(("#", "rgba(")):
            found.append((word, "color"))
    return found


def test_a_length_takes_the_scale_of_its_property():
    out = _tokenized(".a { padding: 8px; border-radius: 8px; font-size: 12px; }")
    assert ".a { padding: var(--s-3); border-radius: var(--r-2); font-size: var(--t-nota); }" in out


def test_a_pill_corner_takes_its_named_token():
    assert "border-radius: var(--raggio-pillola)" in _tokenized(".a { border-radius: 999px; }")


def test_a_length_off_the_scale_gets_a_token_named_by_its_value_in_root():
    out = _tokenized(".a { width: 260px; margin: -8px; }")
    assert ".a { width: var(--d-260); margin: calc(-1 * var(--s-3)); }" in out
    assert "--d-260: 260px;" in out.split(".a {")[0]


def test_a_new_token_lands_inside_a_root_written_on_one_line():
    text = ":root { --s-3: 8px; }\n@layer pezzi {\n.b { color: red; }\n}\n"
    out = pf._add_tokens(text, {"--d-260": "260px"})
    assert out.startswith(":root { --s-3: 8px; ")
    assert out.split("}")[0].endswith("--d-260: 260px; ")


def test_a_colour_takes_a_fixed_token_of_the_same_colour_or_black_with_its_alpha():
    out = _tokenized(".a { color: #000; background: rgba(0,0,0,.35); }")
    assert ".a { color: var(--nero); background: var(--nero-35); }" in out
    assert "--nero-35: rgba(0,0,0,0.35);" in out


def test_a_themed_token_is_never_borrowed_for_a_written_colour():
    text = TOKENS + '[data-modo="chiaro"] { --nero: #111; }\n.a { color: #000; }'
    out = pf.tokenize(
        text, [pf.Written(text.rindex("#000"), text.rindex("#000") + 4, "#000", "color")]
    )
    assert "color: var(--nero-100)" in out


def test_a_token_set_by_one_class_moves_to_root_the_phone_keeps_its_own():
    text = TOKENS + '.a { gap: 0; --pad: 24px 28px; }\n.a[data-formato="telefono"] { --pad: 20px; }'
    out, moved = pf.rooted(text)
    assert moved == 1
    assert ".a { gap: 0; }" in out
    assert "--pad: 24px 28px;\n}" in out
    assert '.a[data-formato="telefono"] { --pad: 20px; }' in out


def test_a_token_two_classes_set_stays_where_it_is():
    text = TOKENS + ".a { --pad: 2px; }\n.b { --pad: 4px; }"
    assert pf.rooted(text) == (text, 0)


def _factored(
    tmp_path: Path,
    sheet: str,
    meetings: list[list[int]] | None = None,
    pages: list[list[str]] | None = None,
    hidden: list[list[str]] | None = None,
) -> str:
    source = tmp_path / "a.css"
    source.write_text(sheet, encoding="utf-8")
    listed = tmp_path / "sel.json"
    subprocess.run(["node", str(SPEC), "selettori", str(source), str(listed)], check=True)
    met = tmp_path / "met.json"
    met.write_text(json.dumps(meetings or []), encoding="utf-8")
    out = tmp_path / "b.css"
    command = ["node", str(SPEC), "scrivi", str(source), str(met), str(listed), str(out)]
    if pages is not None:
        worn, held = tmp_path / "worn.json", tmp_path / "pages.json"
        worn.write_text("{}", encoding="utf-8")
        held.write_text(json.dumps({"pagine": pages, "nascosti": hidden or []}), encoding="utf-8")
        command += [str(worn), str(held)]
    subprocess.run(command, check=True, capture_output=True)
    return out.read_text(encoding="utf-8")


def test_flex_and_border_do_not_override_direction_and_corners(tmp_path):
    # Flexbox 7.1: flex sets grow, shrink, basis; Backgrounds 3: border leaves the corners
    sheet = ".a { flex-direction: column; border-radius: 2px; }\n"
    sheet += ".x { flex: 1; border-top: 0; }\n"
    sheet += ".c { flex-direction: column; border-radius: 2px; }\n"
    out = _factored(tmp_path, sheet, [[0, 2], [1, 2]])  # .a, .c, .x in order, .x meets both
    assert out.count("flex-direction: column") == 1
    assert out.count("border-radius: 2px") == 1


def test_selectors_no_board_holds_together_do_not_meet(tmp_path):
    # .v in two pages: .p .v and .q .v are never on one page, so .x cannot part them
    sheet = ".p .v { color: red; }\n.x .v { color: blue; }\n.q .v { color: red; }\n"
    apart = _factored(tmp_path, sheet, pages=[["p", "v", "x"], ["q", "v"]])
    assert apart.count("color: red") == 1
    together = _factored(tmp_path, sheet, pages=[["p", "q", "v", "x"]])
    assert together.count("color: red") == 2


def test_classes_worn_together_only_in_the_source_still_meet(tmp_path):
    # a closed menu wears .m and .k: no board shows it open, its order must hold
    sheet = ".m { gap: 0; }\n.k { gap: 8px; }\n.z { gap: 0; }\n"
    pages = [["k", "m", "z"]]
    merged = _factored(tmp_path, sheet, pages=pages)
    assert merged.count("gap: 0") == 1
    kept = _factored(tmp_path, sheet, pages=pages, hidden=[["k", "z"]])
    assert kept.index("gap: 8px") < kept.rindex("gap: 0")


def test_a_dead_declaration_leaves_only_its_selector(tmp_path):
    source, dead, out = tmp_path / "a.css", tmp_path / "dead.json", tmp_path / "b.css"
    source.write_text(".a, .b { gap: 0; color: red; }\n.c { gap: 0; }\n", encoding="utf-8")
    dead.write_text(json.dumps([{"s": ".b", "p": "gap"}, {"s": ".c", "p": "gap"}]))
    subprocess.run(["node", str(SPEC), "togli", str(source), str(dead), str(out)], check=True)
    assert out.read_text(encoding="utf-8") == ".a { gap: 0; color: red; }\n.b { color: red; }\n"


def test_rules_sharing_a_declaration_write_it_once(tmp_path):
    out = _factored(tmp_path, ".a { display: flex; color: red; }\n.b { display: flex; }\n")
    assert out.count("display: flex") == 1
    assert ".a, .b { display: flex; }" in out


def test_an_override_between_two_rules_keeps_them_apart(tmp_path):
    # .x on the same element as .a: moving .c's colour before .x would change who wins
    sheet = ".a { color: red; }\n.x { color: blue; }\n.c { color: red; }\n"
    out = _factored(tmp_path, sheet, [[0, 2], [1, 2]])  # .a, .c, .x in order
    assert out.index(".x {") < out.rindex("color: red")


def test_a_shorthand_keeps_its_place_against_its_longhand_not_against_others(tmp_path):
    sheet = ".a { padding: 0; gap: 1px; }\n.x { padding-left: 4px; justify-content: end; }\n"
    sheet += ".c { padding: 0; gap: 1px; align-items: center; }\n"
    met = [[0, 2], [1, 2]]  # .a, .c, .x in order, .x meets both
    out = _factored(tmp_path, sheet, met)
    assert out.index(".x {") < out.rindex("padding: 0")
    assert out.count("gap: 1px") == 1


def test_a_block_beside_its_modifier_leaves_a_selector_too_specific(tmp_path):
    out = _factored(tmp_path, ".a.a--m.p .q { color: red; }\n.z { gap: 0; }\n")
    assert ".a--m.p .q { color: red; }" in out


def test_a_lighter_selector_that_would_lose_keeps_its_old_form(tmp_path):
    # .r.s div.q (0,3,1) would beat .a--m.p .q (0,3,0) once the block is gone: they meet
    sheet = ".a.a--m.p .q { color: red; }\n.r.s div.q { color: blue; }\n"
    out = _factored(tmp_path, sheet, [[0, 1]])
    assert ".a.a--m.p .q { color: red; }" in out


def test_a_theme_home_stays_whole_with_its_comments(tmp_path):
    out = _factored(tmp_path, ":root { --a: 1px; /* nota */ }\n.a { gap: var(--a); }\n")
    assert ":root { --a: 1px; /* nota */ }" in out


def _layer_of(out: str, text: str) -> str:
    at = out.index(text)
    return out[:at].rsplit("@layer ", 1)[1].split(" ", 1)[0]


def test_a_page_class_sits_above_the_pieces_and_drops_their_classes(tmp_path):
    # Cascade 5, 6.4: a later layer wins whatever the specificity, the block can go
    sheet = ".b--m { min-width: 2px; }\n.b.b--m.al-plan__c-1 { min-width: 4px; }\n"
    out = _factored(tmp_path, sheet, [[0, 1]])
    assert out.startswith("@layer tavola, pezzi, pagine, telefono;")
    assert _layer_of(out, "min-width: 4px") == "pagine"
    assert ".b--m.al-plan__c-1 { min-width: 4px; }" in out


def test_a_sheet_with_its_own_layers_keeps_them_and_what_stands_outside(tmp_path):
    # revert-layer reads the layer below: a rule moved to another layer changes its value
    sheet = "/* fuori */\n@media (prefers-reduced-motion: reduce) { * { transition: none; } }\n"
    sheet += "@layer tavola, pezzi, pagine, ritocchi;\n@layer tavola { a { color: inherit; } }\n"
    sheet += "@layer pagine { .al-plan__c-1 { min-height: 4px; } .x { gap: 0; } }\n"
    sheet += "@layer ritocchi { .al-plan__c-1 { min-height: var(--h, revert-layer); } }\n"
    out = _factored(tmp_path, sheet)
    assert out.startswith(
        "/* fuori */\n@media (prefers-reduced-motion: reduce) { * { transition: none; } }"
    )
    assert "@layer tavola, pezzi, pagine, ritocchi;" in out
    assert _layer_of(out, "color: inherit") == "tavola"
    assert _layer_of(out, "min-height: var(--h, revert-layer)") == "ritocchi"
    assert _layer_of(out, "min-height: 4px") == "pagine"


def test_a_piece_that_beat_a_page_climbs_to_its_layer(tmp_path):
    # .t comes later at equal weight: it wins in the source and must still win
    sheet = ".al-plan__c-1 { white-space: nowrap; }\n.t { text-wrap: pretty; color: red; }\n"
    out = _factored(tmp_path, sheet, [[0, 1]])
    assert _layer_of(out, "text-wrap: pretty") == "pagine"
    assert _layer_of(out, "color: red") == "pezzi"


def test_two_tags_never_meet_and_two_numbered_classes_are_two_elements(tmp_path):
    sheet = "select.t { color: red; }\n.s > span { color: blue; }\nselect.t--x { color: red; }\n"
    assert _factored(tmp_path, sheet, pages=[["t", "t--x", "s"]]).count("color: red") == 1
    sheet = ".b.al-plan__c-1 { gap: 0; }\n.b.al-plan__c-2 { gap: 1px; }\n"
    sheet += ".b.al-plan__c-3 { gap: 0; }\n"
    page = ["b", "al-plan__c-1", "al-plan__c-2", "al-plan__c-3"]
    out = _factored(tmp_path, sheet, pages=[page])
    assert out.count("gap: 0") == 1


def test_a_board_style_goes_under_the_sheet_once(tmp_path):
    # html and body stay out, against the runtime's styles; a board without the sheet is left
    board, plain = tmp_path / "t.dc.html", tmp_path / "m.html"
    text = '<link href="astrolog.css"><style>html,body{margin:0}a{color:inherit}</style>'
    board.write_text(text, encoding="utf-8")
    plain.write_text("<style>a{color:red}</style>", encoding="utf-8")
    piece = tmp_path / "componenti" / "p.dc.html"
    piece.parent.mkdir()
    runtime = f'<link href="astrolog.css"><style>{pf.RUNTIME_STYLE}</style>'
    piece.write_text(runtime, encoding="utf-8")
    assert pf.layer_boards(tmp_path) == 1
    assert piece.read_text(encoding="utf-8") == runtime
    assert pf.layer_boards(tmp_path) == 0
    layered = "<style>html,body{margin:0}@layer tavola{a{color:inherit}}</style>"
    assert board.read_text(encoding="utf-8") == '<link href="astrolog.css">' + layered
    assert plain.read_text(encoding="utf-8") == "<style>a{color:red}</style>"


def test_a_style_is_the_same_only_when_every_property_is():
    before = {"t": {"scuro": {"/a": "color:red;gap:0||||"}, "chiaro": {}}}
    after = {"t": {"scuro": {"/a": "color:blue;gap:0||||"}, "chiaro": {}}}
    assert aspetto.compare(before, before) == []
    assert aspetto.compare(before, after) == ["t scuro /a: color 'red' -> 'blue' (+0)"]


def test_a_page_class_on_a_piece_keeps_its_place_and_loses_its_look(tmp_path):
    sheet = tmp_path / "a.css"
    sheet.write_text(
        ".al-dash__x { color: red; width: 10px; }\n"
        ".al-dash__y { color: red; }\n"
        ".al-dash__x::after { color: red; }\n"
        ".al-bottone, .al-dash__x { padding: 0; }\n",
        encoding="utf-8",
    )
    worn = tmp_path / "w.json"
    worn.write_text(json.dumps({"al-dash__x": ["al-bottone"], "al-dash__y": []}), encoding="utf-8")
    out = tmp_path / "b.css"
    subprocess.run(["node", str(ROOT / "tools" / "spoglia.mjs"), sheet, worn, out], check=True)
    text = out.read_text(encoding="utf-8")
    assert ".al-dash__x { width: 10px; }" in text
    assert ".al-dash__y { color: red; }" in text
    assert ".al-dash__x::after { color: red; }" in text
    assert ".al-bottone { padding: 0; }" in text


def test_a_selector_naming_a_class_no_board_wears_leaves_the_sheet(tmp_path):
    (tmp_path / "pagine" / "componenti").mkdir(parents=True)
    sheet = tmp_path / "pagine" / "astrolog.css"
    sheet.write_text(
        "@layer pezzi {\n"
        ".al-a, .al-via { color: red; }\n"
        ".al-via .al-a { gap: 0; }\n"
        ".al-a:not(.al-via) { width: 0; }\n"
        "@media (min-width: 1px) { .al-via { color: blue; } }\n"
        ".al-x--tel { color: red; }\n"
        "}\n",
        encoding="utf-8",
    )
    board = '<x-dc><div class="al-a">{{ x }}</div></x-dc>'
    (tmp_path / "pagine" / "A NINA.dc.html").write_text(board, encoding="utf-8")
    report = pf.orphans(sheet)
    text = sheet.read_text(encoding="utf-8")
    assert ".al-a { color: red; }" in text
    assert ".al-via .al-a" not in text
    assert ".al-a:not(.al-via) { width: 0; }" in text
    assert "@media" not in text
    assert ".al-x--tel" in text
    assert report == "orfane: 1 classi senza tavola, 3 selettori tolti\n"


def test_a_rebuilt_component_starts_from_an_empty_sheet(tmp_path):
    sheet = tmp_path / "astrolog.css"
    sheet.write_text(
        ".al-c-x__a, .al-b { color: red; }\n.al-c-x--riga .al-c-xy { gap: 0; }\n", encoding="utf-8"
    )
    assert pf.cleared(sheet, "al-c-x") == "azzera: 2 classi di al-c-x, 2 selettori tolti\n"
    assert sheet.read_text(encoding="utf-8") == ".al-b { color: red; }\n"


def test_two_rules_left_with_one_selector_list_join_when_nothing_between_says_otherwise(tmp_path):
    (tmp_path / "pagine").mkdir()
    sheet = tmp_path / "pagine" / "astrolog.css"
    sheet.write_text(
        ".al-a, .al-via { color: red; }\n"
        ".al-b { width: 0; }\n"
        ".al-a { gap: 0; }\n"
        ".al-b, .al-via2 { color: blue; }\n"
        ".al-a { color: green; }\n"
        ".al-b { color: red; }\n",
        encoding="utf-8",
    )
    (tmp_path / "pagine" / "A.dc.html").write_text(
        '<x-dc><i class="al-a al-b"></i></x-dc>', encoding="utf-8"
    )
    pf.orphans(sheet)
    text = sheet.read_text(encoding="utf-8")
    assert text == (
        ".al-a { color: red; gap: 0; }\n"
        ".al-b { width: 0; color: blue; }\n"
        ".al-a { color: green; }\n"
        ".al-b { color: red; }\n"
    )


def _ordered(tmp_path: Path, sheet: str, elements: list[list[str]] | None = None) -> str:
    source, out = tmp_path / "a.css", tmp_path / "b.css"
    source.write_text(sheet, encoding="utf-8")
    command = ["node", str(ROOT / "tools" / "ordina_foglio.mjs"), str(source), str(out)]
    if elements is not None:
        worn = tmp_path / "elements.json"
        worn.write_text(json.dumps(elements), encoding="utf-8")
        command.append(str(worn))
    said = subprocess.run(command, check=True, capture_output=True, text=True).stdout
    (tmp_path / "said.txt").write_text(said, encoding="utf-8")
    return out.read_text(encoding="utf-8")


def test_items_under_two_variants_no_element_wears_together_never_hold_each_other(tmp_path):
    # one block is never nested in itself: .v under .s--a is never .v under .s--b
    sheet = ".s--a .v { gap: 0; }\n.s--b .v { gap: 2px; }\n.p .s--a .v { color: blue; }\n"
    sheet += ".s--a .v, .p .q .r .z { gap: 4px; }\n"
    worn = [["s--a"], ["s--b"], ["v"], ["p"], ["q"], ["r"], ["z"]]
    assert _ordered(tmp_path, sheet, worn).startswith(".s--a .v { gap: 4px; }\n")


def test_a_class_set_by_the_board_code_counts_as_written(tmp_path):
    board = tmp_path / "a.html"
    board.write_text(
        "<div class=\"al-x {{ on ? 'al-y' : '' }}\"></div>"
        "<script>ce('span', { className: 'al-c-t__badge al-z' })</script>",
        encoding="utf-8",
    )
    assert aspetto._written(board) == [{"al-x", "al-y"}, {"al-c-t__badge", "al-z"}]


def test_rules_whose_classes_no_element_wears_together_never_hold_each_other(tmp_path):
    sheet = ".b { gap: 0; }\n.c { gap: 2px; }\n.p .b { color: blue; }\n"
    sheet += ".b, .p .q .r { gap: 4px; }\n"
    out = _ordered(tmp_path, sheet, [["b"], ["c"], ["p"], ["q"], ["r"]])
    assert out.startswith(".b { gap: 4px; }\n")
    assert "0 doppi uniti a forza" in (tmp_path / "said.txt").read_text(encoding="utf-8")
    _ordered(tmp_path, sheet, [["b", "c"]])
    assert "1 doppi uniti a forza" in (tmp_path / "said.txt").read_text(encoding="utf-8")


def test_a_lighter_selector_moves_before_a_heavier_one_on_the_same_element(tmp_path):
    # stylelint no-descending-specificity: .p .a before .a; specificity wins, order free
    out = _ordered(tmp_path, "@layer x {\n.p .a { color: red; }\n.a { color: blue; }\n}\n")
    assert out.index(".a { color: blue; }") < out.index(".p .a")


def test_equal_selectors_setting_one_property_keep_their_order(tmp_path):
    # .b after .p .a would put .a before .p .a, but .b and .a of equal weight both set margin
    sheet = ".p .a { gap: 0; }\n.b { margin-top: 0; }\n.a { margin: 4px; }\n"
    out = _ordered(tmp_path, sheet)
    assert out.index(".b {") < out.index(".a {") < out.index(".p .a")


def test_a_list_splits_by_weight_and_a_comment_moves_with_its_rule(tmp_path):
    sheet = ".p .a { color: red; }\n/* why */\n.a, .p .q .z { color: blue; }\n"
    out = _ordered(tmp_path, sheet)
    assert out.index("/* why */\n.a { color: blue; }") < out.index(".p .a {")
    assert ".p .q .z { color: blue; }" in out


def test_a_split_list_repeating_a_rule_joins_it_when_nothing_between_must_precede(tmp_path):
    # stylelint no-duplicate-selectors: .b of the list joins the earlier .b, its gap after
    sheet = ".b { gap: 0; }\n.p .b { color: blue; }\n.b, .p .q .r { gap: 4px; }\n"
    out = _ordered(tmp_path, sheet)
    assert out.startswith(".b { gap: 4px; }\n")
    assert "\n.b {" not in out
    blocked = ".b { gap: 0; }\n.c { gap: 2px; }\n.p .b { color: blue; }\n"
    blocked += ".b, .p .q .r { gap: 4px; }\n"
    # Marco 14/12: blocked both ways, it joins all the same and the report names what it loses to
    assert _ordered(tmp_path, blocked).startswith(".b { gap: 4px; }\n.c { gap: 2px; }")
    assert "1 doppi uniti a forza, ora prima di\n  .b: .c\n" in (tmp_path / "said.txt").read_text(
        encoding="utf-8"
    )


def test_a_selector_over_three_classes_wraps_its_first_parts_in_where(tmp_path):
    # stylelint selector-max-specificity 0,3,0: :where() weighs nothing, matches the same
    out = _ordered(tmp_path, '.p.q .r .s[x="1"][y] { color: red; }\n')
    assert ':where(.p):where(.q) :where(.r) .s[x="1"][y] { color: red; }' in out  # 0,6,0


def test_a_lightened_selector_goes_after_the_equals_it_used_to_beat(tmp_path):
    out = _ordered(tmp_path, ".p.q .r .s { color: red; }\n.y .z .s { color: blue; }\n")
    assert out.index(".y .z .s") < out.index(":where(.p).q .r .s")


def test_a_size_goes_to_the_nearest_step_strokes_apart_layouts_kept():
    assert pf.snapped("42px") == "44px"  # tie between 40 and 44: the bigger
    assert pf.snapped("76px") == "80px"
    assert pf.snapped("1.25px") == "1.5px"
    assert pf.snapped("1312px") == "1312px"
    assert pf.snapped(".02em") == ".02em"


def test_old_sizes_leave_for_the_scale_and_a_space_step_is_reused():
    sheet = (
        ":root {\n  --s-3: 8px;\n  --d-7: 7px;\n  --d-9: 9px;\n  --d-76: 76px;\n}\n"
        ".a { width: var(--d-7); height: var(--d-9); }\n.b { width: var(--d-76); }\n"
    )
    text, before, after = pf.to_scale(sheet)
    assert (before, after) == (3, 2)
    assert "--d-" not in text
    assert ".a { width: var(--s-3); height: var(--z-10); }" in text
    assert "--z-80: 80px;" in text and "--z-10: 10px;" in text


def test_a_size_step_already_on_the_scale_is_not_written_twice():
    sheet = ":root { --z-10: 10px; --d-9: 9px; }\n.a { width: var(--d-9); }\n"
    text, _, after = pf.to_scale(sheet)
    assert after == 0 and text.count("--z-10:") == 1
    assert ".a { width: var(--z-10); }" in text


FEW = (
    ":root { --s-1: 2px; --s-3: 8px; --s-6: 24px; --s-9: 64px; --z-1: 1px; --z-3: 3px;"
    " --z-20: 20px; --z-40: 40px; --r-6: 28px; --raggio-carta: 28px; --t-micro: 11px;"
    " --nero-30: rgba(0,0,0,0.3); --c-ece6d6-85: rgba(236,230,214,0.85); }\n"
)


def test_merged_tokens_leave_their_definitions_and_their_uses_take_the_kept_one():
    text = pf.reduced(FEW + ".a { border-radius: var(--raggio-carta); font-size: var(--t-micro); }")
    assert "--raggio-carta" not in text and "--t-micro" not in text and "--r-6" not in text
    assert ".a { border-radius: var(--r-5); font-size: var(--t-nota); }" in text
    assert "--r-5: 28px;" in text and "--r-pillola: 999px;" in text


def test_a_colour_off_the_palette_becomes_a_palette_colour_mixed():
    text = pf.reduced(FEW + ".a { background: var(--c-ece6d6-85); }")
    assert ".a { background: color-mix(in srgb, var(--luna-chiara) 85%, transparent); }" in text
    assert "--c-ece6d6" not in text


def test_a_drop_shadow_goes_to_its_level_by_blur_and_a_ring_stays():
    rule = (
        ".a { box-shadow: inset 0 0 0 var(--z-1) var(--linea), 0 var(--z-3) var(--z-20)"
        " var(--nero-30); }\n.b { box-shadow: 0 var(--s-6) var(--s-9) var(--nero-30); }"
    )
    text = pf.reduced(FEW + rule)
    assert ".a { box-shadow: inset 0 0 0 var(--z-1) var(--linea), var(--ombra-1); }" in text
    assert ".b { box-shadow: var(--ombra-3); }" in text
    assert "--ombra-2: 0 var(--s-5) var(--z-40) var(--nero-35);" in text
    up = pf.reduced(FEW + ".d { box-shadow: 0 calc(-1 * var(--z-3)) var(--z-40) var(--nero-30); }")
    assert ".d { box-shadow: var(--ombra-su); }" in up
    ring = pf.reduced(FEW + ".c { box-shadow: inset 0 0 0 1px var(--voce, var(--testo)); }")
    assert ".c { box-shadow: inset 0 0 0 var(--z-1) var(--voce, var(--testo)); }" in ring


def test_a_hairline_space_goes_to_the_first_space_step_and_a_hairline_corner_to_none():
    rule = ".a { margin: calc(-1 * var(--z-1)) 0; border-radius: var(--z-1); width: var(--z-1); }"
    text = pf.reduced(FEW + rule)
    assert ".a { margin: calc(-1 * var(--s-1)) 0; border-radius: 0; width: var(--z-1); }" in text
    space = pf.reduced(FEW + ".b { padding: calc(var(--z-20) + 1em) var(--z-3); }")
    assert ".b { padding: calc(var(--s-6) + 1em) var(--s-1); }" in space


def test_a_type_size_or_corner_on_a_space_step_takes_the_nearest_of_its_own_scale():
    scales = ":root { --r-1: 4px; --r-4: 18px; --t-nota: 12px; --t-numero: 34px; }\n"
    rule = ".a { font-size: var(--s-3); border-radius: var(--z-20) var(--s-1); }"
    text = pf.reduced(FEW + scales + rule)
    assert ".a { font-size: var(--t-nota); border-radius: var(--r-4) var(--r-1); }" in text


def test_reducing_twice_changes_nothing_more():
    once = pf.reduced(FEW + ".a { border-radius: var(--r-6); }")
    assert pf.reduced(once) == once


def test_a_hex_alpha_glued_to_a_token_becomes_its_alpha_token():
    assert "var(--accento-14)" in pf.reduced(FEW + ".a { background: var(--accento)22; }")


def test_boards_take_the_kept_token_names(tmp_path):
    board = tmp_path / "Pagina.dc.html"
    board.write_text('<div style="font-size: var(--t-micro)"></div>', encoding="utf-8")
    assert pf.rename_in_boards(tmp_path) == 1
    assert "var(--t-nota)" in board.read_text(encoding="utf-8")
