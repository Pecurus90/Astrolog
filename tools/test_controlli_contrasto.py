"""The contrast of the delivery's colours, measured on the real sheet and seen red on a fake one."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import controlli_contrasto as cc
import controlli_veste

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SHEET = (
    ":root { --s-1: 4px; }\n"
    '[data-modo="scuro"], :root { --carta: #18181c; --testo: #f4f4f6; /* 16.1:1 su carta */'
    " --velo: rgba(244,244,246,.5); /* 4.9:1 su carta */ }\n"
    '[data-modo="chiaro"] { --carta: #ffffff; --testo: #17181c; /* 17.7:1 su carta */ }\n'
    '[data-modo="chiaro"][data-accento="corallo"] { --testo: #8f3a22; /* 7.5:1 su carta */ }\n'
)


def _root(tmp_path, text):
    path = tmp_path / "frontend" / "src" / "stili" / "consegna"
    path.mkdir(parents=True)
    (path / "astrolog.css").write_text(text, encoding="utf-8")
    return str(tmp_path)


def test_black_on_white_is_the_highest_contrast_there_is():
    assert round(cc.contrast("#000000", "#ffffff"), 2) == 21.0


def test_a_colour_with_transparency_is_composed_on_its_background():
    # half white on black is a grey, not white: measured as white it would always pass
    assert cc.colour("rgba(255,255,255,.5)", on="#000000") == (128, 128, 128)
    assert cc.contrast("rgba(255,255,255,.5)", "#000000") < 21 / 2


def test_every_declared_pair_is_above_its_threshold():
    assert cc.below(ROOT) == []


def test_the_real_sheet_declares_pairs_in_both_modes_and_every_accent():
    # a guard that finds no pair is green for the wrong reason
    every = cc.themes(cc.read_sheet(ROOT))
    assert {m for m, _ in every} == {"scuro", "chiaro"}
    assert len(every) == 10, sorted(every)
    for mode in cc.MODES:
        assert cc.DECLARED.findall(every[(mode, "ambra")][1]), mode


def test_the_two_themes_are_really_two():
    every = cc.themes(cc.read_sheet(ROOT))
    assert every[("scuro", "ambra")][0]["--carta"] != every[("chiaro", "ambra")][0]["--carta"]


def test_an_accent_inherits_its_mode_and_overrides_only_what_it_writes(tmp_path):
    every = cc.themes(SHEET)
    tokens = every[("chiaro", "corallo")][0]
    assert tokens["--carta"] == "#ffffff"
    assert tokens["--testo"] == "#8f3a22"


def test_a_sheet_whose_light_block_cannot_be_found_is_refused(tmp_path):
    root = _root(tmp_path, SHEET.replace('[data-modo="chiaro"] {', ".chiaro {"))
    assert cc.below(root) == [
        "il blocco del modo chiaro non si trova: il foglio ha cambiato selettore"
    ]


def test_that_refusal_reaches_the_gate_as_a_line_not_a_traceback(tmp_path):
    root = _root(tmp_path, "body { color: red; }\n")
    assert all(isinstance(f, str) for f in cc.below(root))


def test_a_colour_pushed_below_the_threshold_is_caught(tmp_path):
    # **the guard seen red**: the text pushed to grey on the dark card
    root = _root(
        tmp_path, SHEET.replace("--testo: #f4f4f6; /* 16.1:1", "--testo: #44444a; /* 1.8:1")
    )
    faults = cc.below(root)
    assert len(faults) == 1, faults
    assert faults[0].startswith("scuro/ambra: --testo su --carta = ")
    assert faults[0].endswith("serve 4.5:1")


def test_a_comment_that_no_longer_says_the_truth_is_caught(tmp_path):
    # the token changed, its comment did not: the sheet promises a contrast it no longer has
    root = _root(
        tmp_path, SHEET.replace("--testo: #17181c; /* 17.7:1", "--testo: #3a3b40; /* 17.7:1")
    )
    faults = cc.below(root)
    assert len(faults) == 1, faults
    assert faults[0].endswith("il foglio dice 17.7:1")


def test_a_shape_needs_three_and_text_four_and_a_half(tmp_path):
    bar = SHEET.replace("/* 4.9:1 su carta */", "/* barra selezionata: 3.1:1 su carta */")
    bar = bar.replace("rgba(244,244,246,.5)", "rgba(244,244,246,.36)")
    faults = cc.below(_root(tmp_path, bar))
    assert faults == [], faults


def test_a_comment_with_two_grounds_measures_both(tmp_path):
    # the real sheet writes `--x: ...; /* 5.2:1 su carta, 4.7:1 su carta-2 */`
    two = SHEET.replace("/* 7.5:1 su carta */", "/* 9.9:1 su carta, 7.5:1 su carta */")
    faults = cc.below(_root(tmp_path, two))
    assert any("il foglio dice 9.9:1" in fault for fault in faults), faults


def test_a_ratio_written_in_a_form_not_read_is_said_not_skipped(tmp_path):
    odd = SHEET.replace("/* 7.5:1 su carta */", "/* 7.5:1 su carta (WCAG 1.4.3) */")
    faults = cc.below(_root(tmp_path, odd))
    assert any("non si legge" in fault for fault in faults), faults


def test_a_ratio_with_another_verb_is_said_not_skipped(tmp_path):
    # the old guard read only `su`: any other verb left the pair out in silence
    odd = SHEET.replace("/* 7.5:1 su carta */", "/* 7.5:1 sopra carta */")
    faults = cc.below(_root(tmp_path, odd))
    assert any("non si legge" in fault for fault in faults), faults


def test_a_ground_declared_with_the_text_is_measured_under_the_text(tmp_path):
    # the real sheet writes `--accento-14: rgba(..); /* riga accesa: ..., 12.6:1 col testo */`
    row = SHEET.replace(
        ' }\n[data-modo="chiaro"] {',
        " --riga: rgba(233,162,59,.14); /* riga accesa: fondo del testo, 9.9:1 col testo */"
        ' }\n[data-modo="chiaro"] {',
        1,
    )
    assert row != SHEET
    faults = cc.below(_root(tmp_path, row))
    assert faults == ["scuro/ambra: --riga col --testo = 12.60:1, il foglio dice 9.9:1"], faults


def test_the_selected_bar_is_measured_like_every_pair(tmp_path):
    with open(os.path.join(ROOT, *cc.STILI, cc.FOGLIO), encoding="utf-8") as f:
        real = f.read()
    # the delivery's own value (v139), 2.4:1 in light mode with the green accent
    faded = real.replace("rgba(31,92,61,.65)", "rgba(31,92,61,.5)")
    assert faded != real
    faults = cc.below(_root(tmp_path, faded))
    assert any("--accento-50" in fault for fault in faults), faults


def test_a_missing_sheet_is_said_not_ignored(tmp_path):
    assert cc.below(str(tmp_path)) == [
        "frontend/src/stili/consegna/astrolog.css: non c'e', e allora non si e' misurato niente"
    ]


def test_the_contrast_is_one_of_the_sheet_guards():
    assert any("contrasto" in what for what, _ in controlli_veste.tutti(ROOT))
