"""La riga di un progetto letta (planner.md, "La pagina Progetti"): gruppo, anello, barra,
pannelli, fermo e stanotte, dalle righe scritte e senza ricontare."""

from typing import Any

import pytest

from astrolog.spine import project_read

FILTRI = {"ha": ("Ha", "HA"), "oiii": ("OIII", "OIII")}


def _slot(filtro, done, goal=None, panel=0, frames=1, untimed=0):
    nome, banda = FILTRI[filtro]
    return {
        "panel": panel, "filter_key": filtro, "filter_name": nome, "passband": banda,
        "done_s": done, "frames": frames, "untimed": untimed, "goal_s": goal, "exposure_s": None,
        "provisional_s": 0.0, "not_found_s": 0.0,
    }  # fmt: skip


def _riga(**altro: Any) -> dict[str, Any]:
    base = {
        "id": 7, "catalog_slug": "m-31", "name": None, "object_name": "M 31",
        "common_name": "Andromeda", "grp": None, "finished_at": None, "next_night": None,
        "next_visible_s": None, "back_month": None, "stalled_since": None,
        "stalled_first": None, "stalled_last": None, "stalled_for_months": None,
        "origin": "planner", "priority": "medium", "ra_deg": None, "dec_deg": None,
        "rotation_deg": None, "cols": 1, "rows": 1, "overlap_pct": None, "shooting": "broadband",
        "window_until": 4,
        "t_state": None, "t_night": None, "t_transit": None, "t_moon_deg": None,
        "t_visible_s": None, "t_exposure_s": None,
    }  # fmt: skip
    return {**base, **altro}


def _letta(riga, slots=(), rig=(3, "Askar"), last=None):
    return project_read._row(riga, list(slots), rig, last)


@pytest.mark.parametrize(
    ("done", "goal", "pct"),
    [(0, None, None), (5, 0, None), (900, 900, 100), (899, 900, 99), (1, 900, 0), (1800, 900, 200)],
)
def test_the_percentage(done, goal, pct):
    assert project_read.done_pct(done, goal) == pct


def test_the_group_comes_from_the_round_else_finished_or_running():
    assert _letta(_riga())["group"] == "running"
    assert _letta(_riga(finished_at="2026-12-01T10:00:00Z"))["group"] == "finished"
    assert _letta(_riga(grp="waiting", finished_at="2026-12-01T10:00:00Z"))["group"] == "waiting"


def test_a_stalled_project_says_since_when_and_for_how_long():
    fermo = _riga(
        grp="stalled", stalled_since="2026-10-01", stalled_first="2026-11",
        stalled_last="2027-02", stalled_for_months=4,
    )  # fmt: skip
    assert _letta(fermo)["stalled"] == {
        "since": "2026-10-01", "first_month": "2026-11", "last_month": "2027-02", "for_months": 4,
    }  # fmt: skip
    assert _letta(_riga(stalled_since="2026-10-01"))["stalled"] is None


def test_the_row_carries_what_the_page_shows():
    riga = _riga(
        name="Andromeda HOO", back_month=9, next_night="2026-12-08", next_visible_s=7200,
        t_state="ok", t_night="2026-12-07", t_transit="2026-12-07T19:00:00+01:00",
        t_moon_deg=80, t_visible_s=3600, t_exposure_s=300,
    )  # fmt: skip
    letta = _letta(riga, [_slot("ha", 600, 1000)], last="2026-12-01")
    assert {k: letta[k] for k in (
        "id", "catalog_slug", "name", "object_name", "common_name", "rig_id", "rig_title",
        "back_month", "origin", "priority", "window_until_month", "last_night", "kind", "framing",
    )} == {
        "id": 7, "catalog_slug": "m-31", "name": "Andromeda HOO", "object_name": "M 31",
        "common_name": "Andromeda", "rig_id": 3, "rig_title": "Askar", "back_month": 9,
        "origin": "planner", "priority": "medium", "window_until_month": 4,
        "last_night": "2026-12-01", "kind": "broadband", "framing": None,
    }  # fmt: skip
    assert letta["next_night"] == {"night_date": "2026-12-08", "visible_s": 7200}
    assert letta["tonight"] == {
        "night_date": "2026-12-07", "state": "ok", "transit": "2026-12-07T19:00:00+01:00",
        "moon_deg": 80, "visible_s": 3600, "exposure_s": 300,
    }  # fmt: skip
    assert (letta["missing_s"], letta["over_s"], letta["goal_reached"]) == (400, 0.0, False)
    assert _letta(_riga())["tonight"] is None
    assert _letta(_riga())["next_night"] is None


def test_the_goal_reached_exactly():
    letta = _letta(_riga(), [_slot("ha", 1000, 1000)])
    assert (letta["missing_s"], letta["over_s"], letta["goal_reached"]) == (0, 0, True)


def test_the_hours_missing_are_counted_per_filter_as_crea_counts_them():
    """Ha 15 h su 10, OIII 5 h su 10: mancano 5 h (#141, ore mancanti per filtro); l'Ha in
    piu' non copre l'OIII, ne' nel conto ne' nell'anello."""
    letta = _letta(_riga(), [_slot("ha", 54000, 36000), _slot("oiii", 18000, 36000)])
    assert (letta["missing_s"], letta["over_s"], letta["goal_reached"]) == (18000, 0.0, False)
    assert letta["done_pct"] == 75


def test_past_the_goal_of_every_filter_the_extra_is_over():
    letta = _letta(_riga(), [_slot("ha", 54000, 36000), _slot("oiii", 36000, 36000)])
    assert (letta["missing_s"], letta["over_s"], letta["goal_reached"]) == (0, 18000, True)
    assert letta["done_pct"] == 125


def test_a_framing_without_a_centre_is_one_field():
    """Colonne e righe senza centro non fanno un mosaico."""
    assert _letta(_riga(cols=2, rows=2))["panel_count"] == 1
    centro = {"ra_deg": 10.0, "dec_deg": 41.0, "rotation_deg": 0.0, "overlap_pct": 10.0}
    due = _letta(_riga(cols=2, rows=1, **centro))
    assert (due["panel_count"], due["kind"]) == (2, "mosaic")
    assert due["framing"] == {**centro, "cols": 2, "rows": 1}
    sei = _letta(_riga(cols=3, rows=2, **centro))
    assert sei["panel_count"] == 6


def test_panel_goals_count_only_when_every_panel_has_one():
    intero = _slot("ha", 0, 3600)
    uno = _slot("ha", 0, 1000, panel=1)
    assert project_read.goal_rows([intero, uno], 1) == [intero]
    assert project_read.goal_rows([intero, uno], 2) == [intero]
    due = _slot("ha", 0, 900, panel=2)
    assert project_read.goal_rows([intero, uno, due], 2) == [uno, due]


def test_the_bar_sums_the_panels_of_a_filter_most_done_first():
    slots = [
        _slot("ha", 300, panel=1), _slot("ha", 400, panel=2), _slot("oiii", 500, 2000),
        _slot("ha", 0, 3600),
    ]  # fmt: skip
    barra = project_read._bar(slots, 2)
    assert [(b["filter_key"], b["done_s"], b["goal_s"]) for b in barra] == [
        ("ha", 700, 3600), ("oiii", 500, 2000),
    ]  # fmt: skip
    assert [b["done_pct"] for b in barra] == [19, 25]
    assert barra[0]["filter_name"] == "Ha" and barra[0]["passband"] == "HA"


def test_the_bar_adds_the_frames_and_the_untimed_of_every_panel():
    slots = [_slot("ha", 300, panel=1, frames=3, untimed=1), _slot("ha", 0, panel=2, untimed=2)]
    (ha,) = project_read._bar(slots, 2)
    assert (ha["frames"], ha["untimed"]) == (4, 3)


def test_the_plan_is_read_from_the_rows_with_a_goal_or_an_exposure():
    """Una riga con le sole ore fatte non e' del piano: non smentisce le altre."""
    posa = {"exposure_s": 300, "goal_s": None}
    obiettivo = {"exposure_s": None, "goal_s": 3600}
    fatte = {"exposure_s": None, "goal_s": None}
    assert project_read._agreed_exposure([posa, fatte]) == 300
    assert project_read._agreed_exposure([posa, {**posa, "goal_s": 3600}]) == 300
    assert project_read._agreed_exposure([posa, obiettivo]) is None
    assert project_read._agreed_exposure([posa, {**posa, "exposure_s": 600}]) is None
