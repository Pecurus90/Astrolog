"""Crea del Planner, la proposta (planner.md, "Crea"; tavola v84 Planner:916-993): schemi dal tipo
e dai filtri del setup, ore divise coi pesi a mezz'ore, righe del progetto in corso, stelle."""

import pytest

from astrolog.db import config
from astrolog.spine.planner_create import (
    Ask,
    Filter,
    RowAsk,
    Saved,
    Scheme,
    Setup,
    pick,
    propose,
    split,
    star_filters,
    star_title,
    suggested,
    trial_filters,
)
from astrolog.vocab.filters import Passband

P = Passband

LRGBHA = [
    Filter("L", P.L),
    Filter("R", P.R),
    Filter("G", P.G),
    Filter("B", P.B),
    Filter("Ha", P.HA),
]
PREFS = config.Preferences(**config.defaults())


def _setup(filters=LRGBHA, mono=True, **altro):
    return Setup(filters=filters, owned=filters, mono=mono, **altro)


def test_split_by_largest_remainder_keeps_the_sum():
    """10 h LRGB 4:1:1:1 in mezz'ore: 330/90/90/90 e la somma resta 600 (la tavola arrotonda
    ogni filtro e sbaglia la somma)."""
    assert split(600, [4, 1, 1, 1], 30) == [330, 90, 90, 90]
    assert sum(split(600, [4, 3, 3], 30)) == 600


def test_split_gives_each_filter_its_minimum_and_the_sum_grows():
    """Meno mezz'ore che filtri: il minimo di 30 min vince, la somma sale (V10)."""
    assert split(30, [4, 1, 1, 1], 30) == [30, 30, 30, 30]
    assert split(60, [1, 1, 1], 1) == [20, 20, 20]


@pytest.mark.parametrize(
    ("tipo", "mono", "atteso"),
    [
        ("HII_REGION", True, Scheme.SHO),
        ("CLUSTER_NEBULA", True, Scheme.SHO),
        ("CLUSTER_NEBULA", False, Scheme.MULTIBAND),
        ("EMISSION_NEBULA", True, Scheme.SHO),
        ("PLANETARY_NEBULA", True, Scheme.HOO),
        ("SUPERNOVA_REMNANT", True, Scheme.HOO),
        ("GALAXY", True, Scheme.LRGB),
        (None, True, Scheme.LRGB),
        ("EMISSION_NEBULA", False, Scheme.MULTIBAND),
        ("GALAXY", False, Scheme.NO_FILTER),
    ],
)
def test_the_scheme_follows_the_type_when_every_filter_is_there(tipo, mono, atteso):
    filtri = [*LRGBHA, Filter("O3", P.OIII), Filter("S2", P.SII), Filter("Duo", P.DUO_HAOIII),
              Filter("None", P.NO_FILTER)]  # fmt: skip
    assert suggested(tipo, mono, filtri) == atteso


def test_a_scheme_the_setup_cannot_do_is_skipped():
    """Nebulosa a emissione, mono con LRGB e solo Ha: niente SHO ne' HOO completi, LRGB."""
    assert suggested("EMISSION_NEBULA", True, LRGBHA) == Scheme.LRGB


def test_no_complete_scheme_suggests_the_first_of_the_order():
    assert suggested("EMISSION_NEBULA", True, [Filter("Ha", P.HA)]) == Scheme.SHO


def test_pick_takes_the_first_filter_of_a_band_in_the_setup_order():
    filtri = [Filter("Ha 7nm", P.HA), Filter("Ha 3nm", P.HA), Filter("O3", P.OIII)]
    assert [f.name for f, _ in pick(Scheme.HOO, filtri)] == ["Ha 7nm", "O3"]


def test_pick_without_any_band_of_the_scheme_puts_everything_on_the_first_filter():
    (solo,) = pick(Scheme.SHO, LRGBHA[:4])
    assert solo[0].name == "L" and solo[1] is None
    assert pick(Scheme.SHO, []) == []


def test_stars_mono_are_r_g_b_or_none():
    """Tavola v93.2 Planner:965-969: senza R, G e B «Stelle · mancano R, G, B», nessuna riga."""
    assert [f.name for f in star_filters(True, LRGBHA)] == ["R", "G", "B"]
    assert star_filters(True, [LRGBHA[0], LRGBHA[1], LRGBHA[4]]) == []
    assert star_filters(True, [Filter("Ha", P.HA)]) == []


def test_colour_stars_take_the_project_broad_filter_before_the_setup_one():
    """DECISIONI v93.2: «a colori il filtro a banda larga del progetto o del setup»."""
    fs = [Filter("UV/IR Cut", P.OSC_UVIR), Filter("L-Pro", P.OSC_UVIR), Filter("Duo", P.DUO_HAOIII)]
    progetto = _setup(fs, mono=False, saved={fs[1].key: Saved(3600, 120, None)})
    p = propose(progetto, "GALAXY", Ask(stars=True), PREFS)
    assert [r.filter_name for r in p.star_rows] == ["L-Pro"]
    solo_duo = _setup(fs, mono=False, saved={fs[2].key: Saved(3600, 300, None)})
    p = propose(solo_duo, "GALAXY", Ask(stars=True), PREFS)
    assert [r.filter_name for r in p.star_rows] == ["UV/IR Cut"]


def test_a_mono_setup_without_r_g_b_keeps_stars_on_and_says_they_are_missing():
    p = propose(_setup([LRGBHA[0], LRGBHA[4]]), "GALAXY", Ask(stars=True), PREFS)
    assert (p.stars, p.star_rows, p.stars_missing) == (True, [], ["R", "G", "B"])
    assert not propose(_setup(), "GALAXY", Ask(stars=True), PREFS).stars_missing


def test_a_mono_setup_with_r_only_says_g_and_b_are_missing():
    """#136: Lum, R, N, X: mancano G e B, non R, G, B."""
    p = propose(_setup(LRGBHA[:2]), "GALAXY", Ask(stars=True), PREFS)
    assert (p.star_rows, p.stars_missing) == ([], ["G", "B"])


@pytest.mark.parametrize(
    ("nomi", "titolo"),
    [
        (["Baader R", "Baader G", "Baader B"], "Baader R, G, B"),
        (["R", "G", "B"], "R, G, B"),
        (["Astronomik R", "Baader G", "Baader B"], "Astronomik R, Baader G, Baader B"),
        (["Baader UV/IR Cut"], "Baader UV/IR Cut"),
        ([""], None),
        ([], None),
    ],
)
def test_star_title_writes_the_common_brand_once(nomi, titolo):
    """Tavola v93.2 Planner:966: «Stelle · Baader R, G, B», «Stelle · senza filtro»."""
    assert star_title(nomi) == titolo


def test_stars_colour_are_the_first_filter_not_narrow():
    filtri = [Filter("Duo", P.DUO_HAOIII), Filter("L-Pro", P.OSC_UVIR)]
    assert [f.name for f in star_filters(False, filtri)] == ["L-Pro"]


def test_stars_colour_without_a_broad_filter_take_the_row_without_a_filter():
    for filtri in ([], [Filter("Duo", P.DUO_HAOIII)]):
        p = propose(_setup(filtri, mono=False), "GALAXY", Ask(stars=True), PREFS)
        assert p.stars and [(r.filter_key, r.goal_s, r.exposure_s) for r in p.star_rows] == [
            ("", 600, 30)
        ]


def test_a_new_project_gets_the_start_hours_split_and_the_poses_by_band():
    p = propose(_setup(), "GALAXY", Ask(), PREFS)
    assert p.scheme == Scheme.LRGB
    assert [(r.filter_name, r.goal_s, r.exposure_s, r.band) for r in p.rows] == [
        ("L", 19800, 120, "broad"), ("R", 5400, 120, "broad"),
        ("G", 5400, 120, "broad"), ("B", 5400, 120, "broad"),
    ]  # fmt: skip
    assert p.total_s == 36000 and p.left_s == 36000 and p.reason is None
    assert p.to_shoot_s == 45000  # 10 h col margine del 25%
    assert p.rows[0].frames_left == 207  # 5,5 h x 1,25 di pose da 120 s, in su


def test_narrowband_takes_the_narrow_pose_and_the_camera_start_values():
    s = _setup(starts={"narrow": 1, "broad": 2})
    p = propose(s, "HII_REGION", Ask(scheme=Scheme.HOO), PREFS)
    (ha,) = p.rows
    assert (ha.filter_name, ha.exposure_s, ha.binning) == ("Ha", 300, 1)


def test_a_mosaic_counts_the_hours_per_panel():
    p = propose(_setup(), "GALAXY", Ask(panels=4), PREFS)
    assert p.total_s == 4 * 36000 and p.rows[1].frames_left == 225  # 4 x 45 x 1,25


def test_what_is_missing_counts_every_panel_and_no_filter_covers_another():
    saved = {"ha": Saved(3600, 600, None), "r": Saved(3600, 60, None)}
    p = propose(_setup(saved=saved, done={"ha": 99999.0, "l": 60.0}), "HII_REGION",
                Ask(panels=3), PREFS)  # fmt: skip
    assert (p.total_s, p.left_s, p.to_shoot_s) == (6 * 3600, 3 * 3600, 3 * 3600 * 1.25)


def test_the_schemes_follow_the_type_and_the_camera_and_off_stars_miss_nothing():
    ha = [Filter("Ha", P.HA)]
    p = propose(_setup(filters=ha), "EMISSION_NEBULA", Ask(), PREFS)
    assert [s for s, _ in p.schemes] == [Scheme.SHO, Scheme.HOO, Scheme.LRGB]
    assert (p.stars, p.stars_missing) == (False, [])


def test_the_announced_hours_leave_what_is_to_shoot_never_what_is_missing():
    """10 h, 4 h fatte, 2 h annunciate: mancano 6 h, se ne riprendono 5 h 30 (contratto, par. 2);
    le non trovate non contano, le stelle non hanno margine ne' annunci."""
    ore = 3600.0
    s = _setup(
        saved={"ha": Saved(10 * ore, 600, None), "r": Saved(ore, 60, None)},
        saved_stars={"r": Saved(600, 30, None)},
        done={"ha": 4 * ore}, provisional={"ha": 2 * ore, "r": 2 * ore}, not_found={"ha": ore},
    )  # fmt: skip
    p = propose(s, "EMISSION_NEBULA", Ask(), PREFS)
    righe = {r.filter_key: r for r in p.rows}
    ha = righe["ha"]
    assert (ha.provisional_s, ha.not_found_s, ha.to_shoot_s) == (2 * ore, ore, 5.5 * ore)
    assert (ha.frames_left, righe["r"].to_shoot_s, righe["r"].frames_left) == (33, 0.0, 0)
    assert (p.left_s, p.provisional_s, p.to_shoot_s) == (7 * ore, 4 * ore, 5.5 * ore)
    (stelle,) = p.star_rows
    assert (stelle.provisional_s, stelle.to_shoot_s, stelle.frames_left) == (0.0, 600, 20)


def test_a_running_project_shows_its_saved_rows_and_what_is_done():
    saved = {"ha": Saved(7200, 600, 2), "r": Saved(3600, 60, None)}
    s = _setup(saved=saved, done={"ha": 3600.0, "l": 1800.0})
    p = propose(s, "EMISSION_NEBULA", Ask(), PREFS)
    righe = [(r.filter_name, r.goal_s, r.exposure_s, r.done_s, r.binning) for r in p.rows]
    assert righe == [
        ("R", 3600, 60, 0, None),
        ("Ha", 7200, 600, 3600, 2),
        ("L", None, 120, 1800, None),
    ]
    assert p.total_s == 10800 and p.done_s == 5400 and p.left_s == 7200


def test_a_saved_project_comes_back_in_the_order_of_its_scheme_not_of_gear():
    """Collaudo 8/12: un'Attrezzatura con L R B G salvava LRGB e lo rileggeva L R B G; la proposta
    e la tavola (v84:916) vanno nell'ordine dello schema, e la pagina riconosce il salvato."""
    ruota = [Filter("L", P.L), Filter("R", P.R), Filter("B", P.B), Filter("G", P.G)]
    nuovo = propose(_setup(filters=ruota), "GALAXY", Ask(), PREFS)
    saved = {r.filter_key: Saved(r.goal_s, r.exposure_s, None) for r in nuovo.rows}
    letto = propose(_setup(filters=ruota, saved=saved), "GALAXY", Ask(), PREFS)
    assert [r.filter_name for r in nuovo.rows] == ["L", "R", "G", "B"]
    assert [r.filter_name for r in letto.rows] == ["L", "R", "G", "B"]


def test_a_running_project_changing_scheme_keeps_its_goals_and_proposes_none():
    """Obiettivo Ha 10 h, fatte 4 h: lo schema SHO aggiunge O3 e S2 senza obiettivo, lo scrive
    l'utente (#141, obiettivo di partenza: niente proposta calcolata)."""
    filtri = [Filter("Ha", P.HA), Filter("O3", P.OIII), Filter("S2", P.SII)]
    s = _setup(filters=filtri, saved={"ha": Saved(36000, 300, None)},
               done={"ha": 14400.0})  # fmt: skip
    p = propose(s, "EMISSION_NEBULA", Ask(scheme=Scheme.SHO), PREFS)
    assert [(r.filter_name, r.goal_s) for r in p.rows] == [
        ("Ha", 36000),
        ("O3", None),
        ("S2", None),
    ]


def test_frames_without_a_goal_ask_to_write_it():
    """Ore fatte senza obiettivo: i filtri dello schema e quelli fatti, l'obiettivo da scrivere."""
    p = propose(_setup(done={"r": 3600.0, "ha": 600.0}), "GALAXY", Ask(), PREFS)
    assert [(r.filter_name, r.goal_s, r.done_s) for r in p.rows] == [
        ("L", None, 0),
        ("R", None, 3600),
        ("G", None, 0),
        ("B", None, 0),
        ("Ha", None, 600),
    ]
    assert p.total_s is None and p.reason == "no_goal" and not p.can_save


def test_rows_sent_by_the_page_win_and_a_filter_outside_the_scheme_is_by_hand():
    ask = Ask(rows=[RowAsk("L", 3600, 180), RowAsk("Ha", 1800, None)])
    p = propose(_setup(), "GALAXY", ask, PREFS)
    assert [(r.filter_name, r.exposure_s, r.added_by_hand) for r in p.rows] == [
        ("L", 180, False),
        ("Ha", 300, True),
    ]
    assert [f.name for f in p.addable] == ["R", "G", "B"]


def test_a_filter_not_owned_is_refused():
    with pytest.raises(LookupError):
        propose(_setup(), "GALAXY", Ask(rows=[RowAsk("Sconosciuto", 3600, None)]), PREFS)


def test_stars_start_at_twenty_frames_each():
    """Tavola v93 Planner:964-966: 20 frame per filtro da 30 s, R, G e B in parti uguali."""
    p = propose(_setup(), "GALAXY", Ask(stars=True), PREFS)
    assert [(r.filter_name, r.goal_s, r.exposure_s, r.frames_left) for r in p.star_rows] == [
        ("R", 600, 30, 20),
        ("G", 600, 30, 20),
        ("B", 600, 30, 20),
    ]
    assert p.total_s == 36000  # le stelle stanno fuori dall'obiettivo


def test_star_rows_sent_in_frames_take_frames_times_the_pose():
    rows = [RowAsk("R", None, 60, frames=25), RowAsk("G", 9, 60, frames=25)]
    p = propose(_setup(), "GALAXY", Ask(stars=True, star_rows=rows), PREFS)
    assert [(r.goal_s, r.frames_left) for r in p.star_rows] == [(1500, 25), (1500, 25)]


def test_every_row_carries_the_camera_start_to_tell_a_change():
    """«cambiato per questo progetto» (tavola v93 Planner:961): la partenza accanto al valore."""
    s = _setup(starts={"broad": 2}, saved={"l": Saved(3600, 120, 1)})
    (l_row,) = propose(s, "GALAXY", Ask(), PREFS).rows
    assert (l_row.binning, l_row.start_binning) == (1, 2)
    (ha,) = propose(_setup(), "HII_REGION", Ask(scheme=Scheme.HOO), PREFS).rows
    assert ha.start_binning is None


def test_a_row_added_without_its_numbers_takes_the_camera_start():
    """Tavola v93 Planner:958-962: ogni riga parte da Impostazioni › N.I.N.A."""
    s = _setup(starts={"narrow": 2})
    rows = [RowAsk("Ha", 3600, None, binning_sent=False), RowAsk("Ha", 3600, None)]
    p = propose(s, "GALAXY", Ask(rows=rows), PREFS)
    assert [r.binning for r in p.rows] == [2, None]


@pytest.mark.parametrize(
    ("salvate", "chieste"),
    [({}, None), ({"r": Saved(600, 20, None)}, None), ({}, [RowAsk("R", 600, 20)])],
)
def test_the_hours_of_the_project_are_not_the_stars(salvate, chieste):
    """D4: le ore fatte in R sono dell'oggetto; le stelle non ne tolgono niente, in ogni strada."""
    s = _setup(saved_stars=salvate, done={"r": 3600.0})
    p = propose(s, "GALAXY", Ask(stars=True, star_rows=chieste), PREFS)
    r = next(x for x in p.star_rows if x.filter_key == "r")
    assert (r.done_s, r.frames_left) == (0.0, 30 if salvate or chieste else 20)


def test_saved_stars_come_back_on():
    s = _setup(saved_stars={"r": Saved(600, 20, None)})
    p = propose(s, "GALAXY", Ask(), PREFS)
    assert p.stars and [(r.filter_name, r.goal_s) for r in p.star_rows] == [("R", 600)]
    assert propose(s, "GALAXY", Ask(stars=False), PREFS).star_rows == []


def test_the_trial_setup_never_saves():
    p = propose(_setup(trial=True), "GALAXY", Ask(), PREFS)
    assert p.rows and p.reason == "trial" and not p.can_save


def test_a_mono_setup_without_filters_has_no_hours():
    p = propose(_setup(filters=[]), "GALAXY", Ask(), PREFS)
    assert p.rows == [] and p.reason == "no_hours"


@pytest.mark.parametrize("tipo", ["GALAXY", "EMISSION_NEBULA"])
def test_a_colour_camera_without_filters_gets_the_row_without_one(tipo):
    """La OSC senza filtro: «Nessun filtro» offerto, una riga '' con le 10 h di partenza."""
    p = propose(_setup(filters=[], mono=False), tipo, Ask(), PREFS)
    assert p.scheme is Scheme.NO_FILTER and (Scheme.NO_FILTER, True) in p.schemes
    assert [(r.filter_key, r.goal_s, r.exposure_s) for r in p.rows] == [("", 36000, 120)]
    assert p.can_save


def test_a_running_project_keeps_rows_without_a_filter_or_gone_from_gear():
    """Chiave '' (filter null di /projects) e filtro tolto da Attrezzatura: righe e ore restano."""
    s = _setup(filters=[], mono=False,
               saved={"": Saved(36000.0, 120.0, None)},
               done={"": 7200.0, "old uv/ir": 1800.0})  # fmt: skip
    p = propose(s, "GALAXY", Ask(), PREFS)
    assert [(r.filter_key, r.goal_s, r.done_s) for r in p.rows] == [
        ("", 36000, 7200), ("old uv/ir", None, 1800),
    ]  # fmt: skip
    assert p.total_s == 36000 and p.done_s == 9000 and p.can_save
    sent = propose(s, "GALAXY", Ask(rows=[RowAsk(None, 3600, 60), RowAsk("old uv/ir", 600, 60)]),
                   PREFS)  # fmt: skip
    assert [r.filter_key for r in sent.rows] == ["", "old uv/ir"]


def test_the_trial_setup_names_its_filters_by_passband():
    """Nightly 48778550796: i filtri del setup di prova erano provati solo dalla rotta."""
    assert [f.name for f in trial_filters(True)] == ["L", "R", "G", "B", "HA", "OIII", "SII"]
    assert trial_filters(False) == [Filter("NONE", "NONE"), Filter("DUO_HAOIII", "DUO_HAOIII")]


def test_the_nights_come_from_the_best_month():
    s = _setup(months=[0] * 9 + [14400, 18000, 3600])
    p = propose(s, "GALAXY", Ask(), PREFS)
    assert p.best_month == 11 and p.nights == 3  # 12,5 h col margine su 5 h la notte
    assert propose(_setup(months=[0] * 12), "GALAXY", Ask(), PREFS).sky == "not_rising"
    assert propose(_setup(), "GALAXY", Ask(), PREFS).sky == "unknown"
