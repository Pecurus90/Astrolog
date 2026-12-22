"""Each purity check finds its case (piano 44.3.2.7): a clean case, then one broken per check."""

import json
import os
import subprocess
import sys
import time

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import purezza
import purezza_css
import purezza_frontend
import purezza_tavole
from voce import Entry

SHEET = """:root { --s: 4px; --c: #fff; }
[data-modo="scuro"][data-accento="ambra"] { --c: #000; }
.al-bottone { gap: var(--s); color: var(--c); }
.al-bottone--pieno { background: var(--c); }
"""


def _tools(text: str) -> set[str]:
    return {e.tool for e in purezza_css.sheet("f.css", text)}


def test_a_clean_sheet_has_no_finding():
    assert purezza_css.sheet("f.css", SHEET) == []


def test_two_rules_with_the_same_declarations_are_one_rule():
    found = purezza_css.same(purezza_css.desktop("f.css", ".a { gap: 0 } .b { gap: 0 }"))
    assert [e.text for e in found] == [".a = .b"]


def test_rules_the_specificity_order_keeps_apart_are_not_one_rule():
    # one place: .a after the heavier .v .a, or .u .w .a before the lighter .v .a
    text = ".a { gap: 0 } .v .a { color: red } .u .w .a { gap: 0 }"
    assert purezza_css.same(purezza_css.desktop("f.css", text)) == []
    free = ".a { gap: 0 } .v .b { color: red } .u .w .a { gap: 0 }"
    assert len(purezza_css.same(purezza_css.desktop("f.css", free))) == 1
    # a pseudo-element stays in the compared compound, as in stylelint
    before = ".a::before { gap: 0 } .v .a { color: red } .u .w .a::before { gap: 0 }"
    assert len(purezza_css.same(purezza_css.desktop("f.css", before))) == 1


def test_rules_a_same_block_rule_between_would_overturn_are_not_one_rule():
    # .a--y between, same weight, block and property: either move changes who wins
    down = ".a--x { gap: 0 } .a--y { gap: 1px } .a--z { gap: 0 }"
    assert purezza_css.same(purezza_css.desktop("f.css", down)) == []
    other_block = ".a--x { gap: 0 } .c--y { gap: 1px } .a--z { gap: 0 }"
    assert len(purezza_css.same(purezza_css.desktop("f.css", other_block))) == 1
    other_property = ".a--x { gap: 0 } .a--y { color: red } .a--z { gap: 0 }"
    assert len(purezza_css.same(purezza_css.desktop("f.css", other_property))) == 1


def test_a_rule_adding_to_one_lone_declaration_is_no_base_and_variant():
    text = ".a { color: inherit } .b .c { color: inherit; opacity: .72 }"
    assert purezza_css.alike(purezza_css.desktop("f.css", text)) == []


def test_rules_three_quarters_alike_are_base_and_variant():
    text = ".a { a: 1; b: 2; c: 3; d: 4 } .b { a: 1; b: 2; c: 3; d: 4; e: 5 }"
    assert [e.text for e in purezza_css.alike(purezza_css.desktop("f.css", text))] == [
        ".a ~ .b: - -> e:5"
    ]


def test_small_rules_alike_but_one_property_are_caught_too():
    # one shared of three: Jaccard misses it, "all but one property" does not
    text = ".a { gap: 0; color: red } .b { gap: 0; color: blue }"
    [found] = purezza_css.alike(purezza_css.desktop("f.css", text))
    assert found.text == ".a ~ .b: color:red -> color:blue"


def test_two_declarations_together_in_three_rules_are_a_base_not_written():
    text = ".a { x: 1; y: 2 } .b { x: 1; y: 2; z: 3 } .c { x: 1; y: 2; w: 4 }"
    [found] = purezza_css.repeated(purezza_css.desktop("f.css", text))
    assert found.text == "x:1; y:2 in 3: .a, .b, .c"


def test_a_token_set_outside_the_root_and_the_themes_is_a_token_in_disguise():
    found = purezza_css.stray_tokens(purezza_css.desktop("f.css", ".a { --w: 13px }" + SHEET))
    assert [e.text for e in found] == [".a: --w:13px"]


def test_a_selector_past_block_variant_and_state_is_too_specific():
    assert purezza_css.specificity('[data-modo="scuro"] .a.a--b:hover') == 3
    assert purezza_css.specificity(".a:nth-child(2) .b:not(.c)") == 4
    assert "specificita" in _tools(".a.a--b.a--c:hover { gap: 0 }")


def test_a_sheet_heavier_than_the_web_is_said():
    text = "".join(f".r{n} {{ order: {n} }}" for n in range(purezza_css.MAX_RULES + 1))
    pool = purezza_css.desktop("f.css", text)
    assert [e.tool for e in purezza_css.weight("f.css", text, pool)] == ["peso"]


def test_phone_rules_are_not_judged():
    text = '[data-formato="telefono"] .a { gap: 0 } .b-tel { gap: 0 } '
    text += "@media (max-width: 9px) { .c { gap: 0 } }"
    assert purezza_css.desktop("f.css", text) == []
    assert purezza_css.phone_lines(".a { gap: 0 }\n.x-tel {\n gap: 0 }\n") == {2, 3}


def _board(markup: str = "", code: str = "", file: str = "P.dc.html") -> purezza_tavole.Board:
    return purezza_tavole.Board(file, markup, code)


def test_classes_used_without_a_rule_unused_or_glued_are_said():
    pool = [_board('<b class="al-bottone al-nuova {{ x }}"></b>', "const k = 'al-pillola--' + t")]
    texts = sorted(
        e.text for e in purezza_tavole.classes(SHEET + ".al-pillola--a {}", pool, "f.css")
    )
    assert texts == [
        "al-bottone--pieno: vestita, nessuna tavola la usa",
        "al-nuova: usata, il foglio non la veste",
        "al-pillola--: classe composta nel codice, scrivila intera",
    ]


def test_a_class_on_the_board_page_outside_its_markup_counts_as_used(tmp_path):
    page = '<html class="al-tavola">\n<body class="al-tavola">\n<x-dc><b></b></x-dc></body></html>'
    (tmp_path / "P.dc.html").write_text(page, encoding="utf-8")
    board = purezza_tavole.boards(tmp_path)[0]
    assert purezza_tavole.used_classes(board)[0] == {"al-tavola"}


def test_only_custom_properties_fed_by_data_stay_inline():
    pool = [
        _board(
            '<b style="--x:{{ v }}"></b><b style="width:{{ w }}; --y:3px"></b><style>a{b:c}</style>'
        )
    ]
    assert [e.text for e in purezza_tavole.inline_styles(pool)] == [
        "width:{{ w }}",
        "--y:3px",
        "<style> fuori dal foglio: a{b:c}",
    ]
    runtime = _board(f"<style>{purezza_tavole.RUNTIME_STYLE}</style>")
    assert purezza_tavole.inline_styles([runtime]) == []


def test_colours_and_pixels_written_in_the_script_are_found():
    code = "const a = { bg: '#e9a23b', bd: '1.5px dashed ' + t.muted, c: AL.rgba(t.x, .4) };"
    code += " const q = 'hsl(222 14% ' + l + '%)', u = 'hsl(from var(--x) h s ' + l + '%)';"
    code += " const s = 'rgb(' + r + ')', h = '#ico-luna', w = 12, p = 'var(--s-3)', z = '0px';"
    assert [e.text for e in purezza_tavole.script_values([_board(code=code)])] == [
        "'#e9a23b'",
        "'1.5px dashed '",
        "'hsl(222 14% '",
    ]


def test_classes_the_catalogue_replaces_are_found_on_the_boards():
    changes = {"al-p__tondo-3": "Segno", "al-pezzo__voce": "Pezzo"}
    board = _board(markup='<b class="al-p__tondo-3 al-testo"></b><i class="al-pezzo__voce"></i>')
    drawn = {"al-p__tondo-3", "al-pezzo__voce"}
    found = purezza_tavole.replaced(changes, {"al-pezzo__voce"}, drawn, [board])
    assert [e.text for e in found] == ["al-p__tondo-3: la sostituisce Segno"]
    # kept beside the piece only for layout: no look of its own, nothing to replace
    assert purezza_tavole.replaced(changes, set(), set(), [board]) == []


def test_the_catalogue_changes_name_only_the_classes_before_what_they_become():
    change = "oggi: al-p__tondo-3 e al-q__x diventa al-segno al-s__y; al-r__z diventa Pillola"
    rows = [{"title": "Segno", "cambi": [change]}]
    assert purezza_tavole.catalogue_changes(rows) == {
        "al-p__tondo-3": "Segno",
        "al-q__x": "Segno",
        "al-r__z": "Segno",
    }


def test_the_catalogue_changes_read_a_colon_a_shared_verb_and_a_short_sibling():
    changes = [
        "Notti: tasto (al-n__tondo-1, 44 px): Pulsante",
        "A al-a__tondo-3; B al-b__tondo-8: diventano il pallino",
        "Dashboard: al-d__pillola-3 e -4 (12 px): diventano Pillola",
        "misura: da 10 a 8 px",
        "segni: al-g__x-3, disegno suo: restano",
        "Mesi: campioni (al-m__c, l'anno): resta",
        "la testa (al-p__t: in riga, 18)",
        "pillola (al-r__p, 72 px): e' impaginazione, resta",
    ]
    rows = [{"title": "Pezzo", "cambi": changes}]
    assert sorted(purezza_tavole.catalogue_changes(rows)) == [
        "al-a__tondo-3",
        "al-b__tondo-8",
        "al-d__pillola-3",
        "al-d__pillola-4",
        "al-n__tondo-1",
    ]


def test_a_root_margin_is_no_written_style():
    code = "new IntersectionObserver(f, { rootMargin: '300px' }); const b = '2px solid';"
    assert [e.text for e in purezza_tavole.script_values([_board(code=code)])] == ["'2px solid'"]


def test_page_classes_drawing_a_look_are_those_with_visual_declarations():
    sheet = ".al-p__a { margin: 0 } .al-p__b, .x .al-p__c { background: red } .al-p__d { gap: 0 }"
    sheet += " .al-p__e { background: var(--p-background, revert-layer); }"
    sheet += " .al-p__f { color-scheme: dark; }"
    assert purezza_tavole.drawn_classes(sheet) == {"al-p__b", "al-p__c"}


def test_the_script_writes_only_custom_properties():
    code = (
        "h('b', { style: { width: w + 'px', '--x': v, background: f({ a: 1 }) } });"
        "el.style.cursor = 'grab'; el.style.setProperty('--y', y);"
        "el.style.setProperty('opacity', 1); el.style.cssText = 'top:0';"
    )
    assert [e.text for e in purezza_tavole.script_styles([_board(code=code)])] == [
        "dallo script: style width",
        "dallo script: style background",
        "dallo script: .style.cursor",
        "dallo script: .style.setProperty('opacity')",
        "dallo script: .style.cssText",
    ]
    assert purezza_tavole.script_styles([_board(code="el.style.setProperty('--z', 1)")]) == []
    html = "e.innerHTML = '<b style=\"top:' + y + 'px\"></b><i style=\"--x:1\"></i>';"
    assert [e.text for e in purezza_tavole.script_styles([_board(code=html)])] == [
        "dallo script: style= nel markup scritto, top:' + y + 'px"
    ]


def test_a_script_tag_in_capitals_is_code_too(tmp_path):
    (tmp_path / "P.dc.html").write_text("<b></b><SCRIPT>let a = 1</SCRIPT>", encoding="utf-8")
    (board,) = purezza_tavole.boards(tmp_path)
    assert "let a" in board.code and "let a" not in board.markup


def test_a_minified_library_is_not_a_board(tmp_path):
    (tmp_path / "componenti").mkdir()
    (tmp_path / "componenti" / "lib.min.js").write_text("a.style.top=0", encoding="utf-8")
    assert purezza_tavole.boards(tmp_path) == []


def test_a_copy_across_lines_that_only_close_tags_is_still_a_copy():
    block = "".join(
        f'<div class="al-riga al-spazio-{n}"><span class="al-testo al-testo--{w}">{w} {n}</span>\n'
        "</div>\n"
        for n, w in ((2, "piccolo"), (3, "medio"), (4, "forte"), (5, "enorme"))
    )
    pool = [purezza_tavole.Board(n, f"<p>{n}</p>\n{block}", "") for n in ("a", "b")]
    found = purezza._board_copies(pool, {"a": "a", "b": "b"})
    assert [e.text for e in found] == ["markup, 7 righe"]


def test_a_block_s_end_and_the_next_one_s_start_are_no_copy():
    # the same wrapper closed, then the same card opened: nesting, not content (Notti, v139)
    end = 'modo="{{ modo }}" accento="{{ accento }}" hint-size="100%,{}px"></dc-import>\n'
    opener = (
        '<sc-if value="{{ S.list }}" hint-placeholder-val="{{ true }}">'
        '<dc-import name="componenti/Carta" formato="desktop" etichetta="{}">\n'
    )
    page = (
        f'<b>uno</b><dc-import name="a" {end.format(420)}{"</div>\n" * 4}{opener.format("A")}'
        f'<i>due</i><dc-import name="b" {end.format(520)}{"</div>\n" * 2}{opener.format("B")}'
    )
    pool = [purezza_tavole.Board("a.dc.html", page, "")]
    assert purezza._board_copies(pool, {"a.dc.html": "a.dc.html"}) == []


def test_the_render_head_reading_props_state_and_theme_is_the_runtime_frame():
    head = "    const p = this.props, s = this.state, set = o => this.setState(o), "
    theme = "modo = p.modo || 'scuro', accento = p.accento, t = AL.tema(modo, accento);"
    own = head + "fP = AL.formatoScelto(p.formato);"
    code = f"{head}{theme}\n{own}\n"
    # only the common line goes: a line with the board's own logic after the head stays
    assert purezza.PROLOGUE.sub("", code) == f"\n{own}\n"


def test_boards_come_in_the_same_order_on_every_system(tmp_path):
    # jscpd reports by the order it reads: Windows paths sort case-blind, the CI's do not
    for name in ("a.dc.html", "B.dc.html"):
        (tmp_path / name).write_text("<x-dc><p>x</p></x-dc>", encoding="utf-8")
    assert [b.file for b in purezza_tavole.boards(tmp_path)] == ["B.dc.html", "a.dc.html"]


def test_a_control_without_a_standard_piece_is_bare():
    markup = '<button class="al-bottone x"></button><a class="al-p__link"></a><input>'
    found = purezza_tavole.bare_controls(SHEET, [_board(markup)])
    assert [e.text for e in found] == ["<a> al-p__link", "<input> senza classe"]
    assert purezza_tavole.bare_controls(SHEET, [_board(markup, file="componenti/C.dc.html")]) == []


def test_a_link_in_a_sentence_wears_the_sheet_base_link():
    markup = '<span>Vedi <a href="Impostazioni.dc.html">Impostazioni</a>.</span><button></button>'
    found = purezza_tavole.bare_controls(SHEET, [_board(markup)])
    assert [e.text for e in found] == ["<button> senza classe"]


def test_the_item_of_a_piece_is_a_standard_control_a_page_element_is_not():
    sheet = "@layer pezzi {\n.al-scelta { gap: 0; }\n.al-scelta__voce { gap: 0; }\n}\n"
    sheet += "@layer pagine {\n.al-crediti { gap: 0; }\n.al-crediti__voce { gap: 0; }\n}\n"
    markup = '<a class="al-scelta__voce"></a><a class="al-crediti__voce"></a>'
    found = purezza_tavole.bare_controls(sheet, [_board(markup)])
    assert [e.text for e in found] == ["<a> al-crediti__voce"]


def test_a_string_never_closed_after_many_backslashes_reads_in_linear_time():
    # CodeQL py/redos: time doubled at each backslash before.
    started = time.perf_counter()
    found = purezza_tavole.used_classes(_board("", "'al-a' \"" + "\\" * 40))
    assert found == ({"al-a"}, set())
    assert time.perf_counter() - started < 1


def test_a_board_reads_markup_and_code_apart_nina_counted(tmp_path):
    (tmp_path / "P.dc.html").write_text(
        '<x-dc><b class="al-a"></b><!-- <b class="al-z"> --></x-dc>'
        '<script type="text/x-dc" data-dc-script>// "al-q"\nconst s = "al-b"</script>',
        encoding="utf-8",
    )
    (tmp_path / "Stanotte NINA.dc.html").write_text("<x-dc></x-dc>", encoding="utf-8")
    board, nina = purezza_tavole.boards(tmp_path)
    assert nina.file == "Stanotte NINA.dc.html"
    assert purezza_tavole.used_classes(board) == ({"al-a", "al-b"}, set())


def test_properties_set_in_markup_the_script_builds_are_known():
    code = "e.innerHTML = '<i style=\"--anello-d:' + d + 'px;--anello-c:' + c + '\"></i>';"
    known = purezza._custom_properties_set([_board("", code)])
    assert "--anello-d: 0;" in known and "--anello-c: 0;" in known


def test_classes_in_markup_the_script_builds_are_used():
    code = "e.innerHTML = '<b class=\"al-c al-d\">' + n + '</b><i class=\"al-e--' + k + '\"></i>';"
    board = _board("", code)
    assert purezza_tavole.used_classes(board) == ({"al-c", "al-d"}, {"al-e--"})


def test_a_plain_page_script_is_code_not_markup(tmp_path):
    page = (
        '<html><body class="al-p"><div id="m"></div>'
        '<script src="lib.js"></script>'
        "<script>d.style.setProperty('--fr-angolo', a + 'deg');</script></body></html>"
    )
    (tmp_path / "Mappa.html").write_text(page, encoding="utf-8")
    board = purezza_tavole.boards(tmp_path)[0]
    assert "setProperty" in board.code and "setProperty" not in board.markup
    assert "--fr-angolo: 0;" in purezza._custom_properties_set([board])


def test_texts_equal_or_near_under_two_keys_are_said():
    found = purezza_frontend.texts(
        [
            ("it.ts", "a", "Filtri"),
            ("it.ts", "b", "filtri"),
            ("it.ts", "c", "Nessuna notte ripresa ancora"),
            ("it.ts", "d", "Nessuna notte ripresa ancora."),
            ("it.ts", "e", "Altro"),
        ]
    )
    assert [e.text for e in found] == [
        "a = b: 'Filtri'",
        "c ~ d: 'Nessuna notte ripresa ancora' ~ 'Nessuna notte ripresa ancora.'",
    ]


def test_a_plural_form_and_a_pair_kept_apart_on_purpose_are_not_said():
    found = purezza_frontend.texts(
        [
            ("it.ts", "x.one", "1 frame senza data, fuori da ogni notte"),
            ("it.ts", "x", "{n} frame senza data, fuori da ogni notte"),
            ("it.ts", "planner.save.undo", "Annulla"),
            ("it.ts", "action.cancel", "Annulla"),
            ("it.ts", "ui.word.other", "altro"),
            ("it.ts", "nuova.chiave", "Altro"),
        ]
    )
    assert [e.text for e in found] == ["ui.word.other = nuova.chiave: 'altro'"]
    assert all(why.strip() for why in purezza_frontend.APART.values())


def test_stylelint_finds_values_without_tokens_and_ignores_disable_comments(tmp_path):
    sheet = tmp_path / "s.css"
    sheet.write_text(
        "/* stylelint-disable */\n:root { --s: 4px; }\n.a { gap: 12px; margin: var(--s); }\n"
        ".b { color: var(--nessuno) !important; }\n",
        encoding="utf-8",
    )
    found = purezza.stylelint([sheet], purezza.FRONTEND, [sheet])
    rules = sorted(e.text.rsplit("(", 1)[1].rstrip(")") for e in found)
    assert rules == [
        "declaration-no-important",
        "no-unknown-custom-properties",
        "value-type-custom-property-required-list",
    ]


def test_jscpd_finds_a_block_copied_twice(tmp_path):
    block = "".join(f"<div class='a{n}'><span>{n}</span></div>\n" for n in range(12))
    for name in ("a.html", "b.html"):
        (tmp_path / name).write_text(block, encoding="utf-8")
    found = purezza.copies(sorted(tmp_path.iterdir()), tmp_path)
    assert [e.tool for e in found] == ["copie"]


def test_two_modules_importing_the_same_names_are_no_copy(tmp_path):
    imports = "".join(f'import {{ uno{n}, due{n} }} from "./modulo{n}"\n' for n in range(8))
    for name in ("a.ts", "b.ts"):
        body = f"export const {name[0]} = {name[0]!r}\n"
        (tmp_path / name).write_text(imports + body, encoding="utf-8")
    assert purezza.copies(sorted(tmp_path.iterdir()), tmp_path) == []


def test_an_import_word_in_a_comment_hides_no_copy_down_to_a_later_from(tmp_path):
    # the skip is one import statement: a comment saying "import " must not open it
    block = "".join(f"export const v{n} = [{n}, {n + 1}, {n + 2}, {n + 3}]\n" for n in range(12))
    for name in ("a.ts", "b.ts"):
        text = f'// import the values\n{block}export {{ x }} from "./{name[0]}x"\n'
        (tmp_path / name).write_text(text, encoding="utf-8")
    found = purezza.copies(sorted(tmp_path.iterdir()), tmp_path)
    assert [e.tool for e in found] == ["copie"]


def test_the_runtime_helmet_of_two_boards_is_never_a_copy():
    helmet = "<html><body>\n<helmet>\n" + "".join(
        f'<link href="f{n}.css" rel="stylesheet">\n' for n in range(9)
    )
    pool = [
        purezza_tavole.Board(name, f"{helmet}</helmet>\n<p>{name}</p>", "") for name in ("a", "b")
    ]
    assert purezza._board_copies(pool, {"a": "a", "b": "b"}) == []


def test_closing_tags_and_the_runtime_prologue_are_never_a_copy():
    closing = "</p></div></span>\n  </b></i></a></sc-if>\n" * 8
    prologue = "class Component extends DCLogic {\n  renderVals() {\n"
    prologue += "    if (!ALpronto(this, ['g.js'])) return { pronto: false };\n"
    pool = [purezza_tavole.Board(n, f"<x{n}>{closing}", prologue * 4 + n) for n in ("a", "b")]
    assert purezza._board_copies(pool, {"a": "a", "b": "b"}) == []


def test_a_broken_tool_is_an_error_not_a_clean_result(tmp_path, monkeypatch):
    monkeypatch.setattr(purezza, "STYLELINT_CONFIG", tmp_path / "manca.json")
    sheet = tmp_path / "s.css"
    sheet.write_text(".a { gap: 12px }", encoding="utf-8")
    with pytest.raises(RuntimeError):
        purezza.stylelint([sheet], purezza.FRONTEND, [])


def _bare(source: str, name: str = "src/Prova.tsx") -> int:
    """How many controls eslint.purezza.config.js finds bare in `source`, read as `name`."""
    command = purezza.node("eslint/bin/eslint.js", "-c", "eslint.purezza.config.js")
    command += ["--no-inline-config", "--format", "json", "--stdin", "--stdin-filename", name]
    env = {**os.environ, "PUREZZA_BASI": "al-bottone|al-campo"}
    done = subprocess.run(
        command, cwd=purezza.FRONTEND, input=source, capture_output=True, encoding="utf-8", env=env
    )
    messages = json.loads(done.stdout)[0]["messages"]
    return sum(1 for m in messages if m["ruleId"] == "no-restricted-syntax")


def test_a_bare_control_in_a_page_is_red_and_a_dressed_one_passes():
    dressed = 'export const A = () => <><button className="al-bottone x" />'
    dressed += '<input className="al-campo" /><a className={`al-bottone ${p}`} /></>\n'
    bare = 'export const B = () => <><button className="al-p__b" /><a href="x" /></>\n'
    assert _bare(dressed) == 0
    assert _bare(bare) == 2
    assert _bare(bare, "src/componenti/Prova.tsx") == 0


def test_a_frontend_sheet_not_byte_for_byte_the_delivery_is_said(tmp_path):
    delivered, copy = tmp_path / "pagine", tmp_path / "consegna"
    delivered.mkdir()
    copy.mkdir()
    (delivered / "astrolog.css").write_text(".a{}", encoding="utf-8")
    (copy / "astrolog.css").write_text(".a{}", encoding="utf-8")
    assert purezza.copied(delivered, copy) == []
    (copy / "astrolog.css").write_text(".b{}", encoding="utf-8")
    assert [e.tool for e in purezza.copied(delivered, copy)] == ["copia"]


def test_a_control_is_dressed_by_a_piece_or_its_item_as_in_the_boards():
    sheet = "@layer pezzi {\n.al-scelta{}\n.al-scelta__voce{}\n.al-scelta--x{}\n}\n.al-p__b{}\n"
    assert purezza_frontend.control_classes(sheet) == {"al-scelta", "al-scelta__voce"}


def test_the_icons_sprite_is_the_delivery_components_one(tmp_path):
    delivered, copy = tmp_path / "pagine", tmp_path / "consegna"
    (delivered / "componenti").mkdir(parents=True)
    copy.mkdir()
    (delivered / "componenti" / "icone.js").write_text("a", encoding="utf-8")
    (copy / "icone.js").write_text("a", encoding="utf-8")
    assert purezza.copied(delivered, copy) == []
    (copy / "icone.js").write_text("b", encoding="utf-8")
    assert [e.tool for e in purezza.copied(delivered, copy)] == ["copia"]


def test_the_moved_list_skips_comments_and_blank_lines(tmp_path):
    listed = tmp_path / "rifatti.txt"
    listed.write_text("# why\n\nfrontend/src/A.tsx\n  frontend/src/B.tsx  \n", encoding="utf-8")
    assert purezza_frontend.moved(listed) == {"frontend/src/A.tsx", "frontend/src/B.tsx"}


def test_only_findings_on_moved_files_count_and_a_class_outside_the_delivery_is_said(tmp_path):
    sheet = tmp_path / "astrolog.css"
    sheet.write_text(".al-carta { gap: 0 }\n", encoding="utf-8")
    page = tmp_path / "frontend" / "src" / "A.tsx"
    page.parent.mkdir(parents=True)
    page.write_text('export const A = () => <div className="al-carta al-vecchia" />\n', "utf-8")
    found = [
        Entry("stile-in-linea", ("frontend/src/A.tsx",), "riga 1"),
        Entry("stile-in-linea", ("frontend/src/B.tsx",), "riga 1"),
        Entry("copie", ("frontend/src/B.tsx", "frontend/src/A.tsx"), "righe 1-9"),
    ]
    kept = purezza_frontend.on_moved(found, {"frontend/src/A.tsx"}, tmp_path, sheet)
    assert [(e.tool, e.files[0]) for e in kept] == [
        ("stile-in-linea", "frontend/src/A.tsx"),
        ("copie", "frontend/src/B.tsx"),
        ("classi", "frontend/src/A.tsx"),
    ]
    assert kept[-1].text.startswith("al-vecchia:")


def test_the_phone_files_are_out_of_the_count_and_every_other_file_is_in():
    # Marco 20/12: the phone keeps the v58 copy until step 48; a finding on any other file counts
    found = [
        Entry("nudi", ("frontend/src/NottiTelefono.tsx",), "riga 1"),
        Entry("stylelint", ("frontend/src/stili/vecchio/telefono.css",), "riga 1"),
        Entry("nudi", ("frontend/src/Notti.tsx",), "riga 1"),
        Entry("copie", ("frontend/src/NottiTelefono.tsx", "frontend/src/Notti.tsx"), "righe 1-9"),
    ]
    kept = purezza_frontend.outside_phone(found)
    assert [e.files for e in kept] == [("frontend/src/Notti.tsx",)]


def test_a_copy_with_one_side_on_the_phone_waits_for_step_48_and_one_on_the_desktop_counts():
    # the phone's side is v76 markup redone at step 48: its copy of a desktop piece goes with it
    phone = Entry("copie", ("frontend/src/NottiTelefono.tsx:3", "frontend/src/Notti.tsx:9"), "")
    desktop = Entry("copie", ("frontend/src/Archivio.tsx:3", "frontend/src/Notti.tsx:9"), "")
    assert purezza_frontend.outside_phone([phone, desktop]) == [desktop]


def test_a_copy_between_two_phone_files_is_out_of_the_count_like_any_phone_finding():
    # jscpd names each side with its line: the file is what is on the phone, not the line
    found = [
        Entry(
            "copie", ("frontend/src/NottiTelefono.tsx:3", "frontend/src/TelaioTelefono.tsx:9"), ""
        ),
        Entry("nudi", ("frontend/src/NottiTelefono.tsx:3",), ""),
    ]
    assert purezza_frontend.outside_phone(found) == []


def test_the_delivery_sheets_are_stylelint_references_not_sheets_to_lint():
    # byte for byte from Design: a finding there has no local remedy (purezza consegna checks it)
    own = purezza_frontend.own_sheets()
    assert own, "no sheet of ours: the check looks at nothing"
    assert all("consegna" not in p.parts for p in own)


def test_copies_are_looked_for_in_our_code_and_the_delivery_not_in_a_translation():
    # a translation repeats its source's keys by rule; the delivery is read to find our copies of it
    scope = {p.relative_to(purezza_frontend.SRC).as_posix() for p in purezza_frontend.own_code()}
    assert "Notti.tsx" in scope and "stili/vecchio/telefono.css" in scope
    assert "i18n/index.ts" in scope
    assert {"stili/consegna/astrolog.css", "stili/consegna/caratteri.css"} <= scope
    assert not {"i18n/it-meteo.ts", "i18n/en-meteo.ts", "api/schema.d.ts"} & scope


def test_a_copy_inside_the_delivery_is_design_s_and_one_of_it_in_our_sheet_is_ours():
    # Design's bytes are checked by purezza consegna; a rule of ours copying one of them counts
    inside = Entry(
        "copie",
        (
            "frontend/src/stili/consegna/astrolog.css:3",
            "frontend/src/stili/consegna/astrolog.css:9",
        ),
        "",
    )
    ours = Entry(
        "copie",
        ("frontend/src/stili/consegna/astrolog.css:3", "frontend/src/stili/nostro.css:1"),
        "",
    )
    assert purezza_frontend.outside_delivery([inside, ours]) == [ours]


def test_the_phone_list_names_every_phone_file_and_only_files_that_exist():
    # the list is explicit: a new phone file goes in by hand, a removed one comes out
    src = purezza_frontend.SRC
    on_disk = {
        p.relative_to(purezza_frontend.ROOT).as_posix()
        for p in src.rglob("*")
        if "Telefono" in p.name or p.parent.name == "vecchio"
    }
    assert set(purezza_frontend.TELEFONO) == on_disk


def test_a_failing_run_prints_where_its_findings_sit(monkeypatch, capsys):
    # the CI keeps no report: a red hook must say what it found, not only how many
    clone = Entry("copie", ("Notti.dc.html:12", "Archivio.dc.html:40"), "markup, 9 righe")
    monkeypatch.setattr(purezza, "delivery", lambda _root: [clone])
    monkeypatch.setattr(purezza, "copied", lambda: [])
    assert purezza.main(["consegna"]) == 1
    assert "Notti.dc.html:12 | Archivio.dc.html:40" in capsys.readouterr().out


def test_the_report_says_each_rule_once_then_its_findings():
    found = purezza_css.same(purezza_css.desktop("f.css", ".a { gap: 0 } .b { gap: 0 }"))
    text = purezza.report(found, "consegna")
    assert "## identiche (1)" in text
    assert "- `f.css` .a = .b" in text
