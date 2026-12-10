"""Le soglie della Selezione una per una (selezione.md, ADR 0039): il confronto sul bordo, la soglia
relativa, «al limite» entro 1 Qn dal lato buono, le righe ammesse; il riferimento dello stiramento
(ADR 0051) e i gesti che scrivono la bozza e la scelta a mano."""

from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from astrolog.api.app import create_app
from astrolog.db import config
from astrolog.selection import gestures, reference, rewrite, starts
from astrolog.selection.formula import Measure
from astrolog.selection.gestures import Choice, Draft
from astrolog.selection.rules import (
    Comparison,
    Kind,
    Outcome,
    Rule,
    allowed,
    judge,
    relative_bound,
    rules_for,
)
from astrolog.selection.shots import GroupKey, Shot
from conftest import one
from test_selection_rewrite import _object, _rig, _Shots


def _rule(
    comparison: Comparison,
    kind: Kind = Kind.RELATIVE,
    amount: float = 2.0,
    measure: Measure = Measure.FWHM,
    enabled: bool = True,
) -> Rule:
    return Rule(measure, enabled, kind, comparison, amount)


@pytest.mark.parametrize(
    ("value", "comparison", "beyond"),
    [
        (2.0, Comparison.OVER, False),
        (2.0, Comparison.OVER_OR_EQUAL, True),
        (2.0, Comparison.UNDER, False),
        (1.0, Comparison.UNDER, True),
        (3.0, Comparison.UNDER, False),
        (2.0, Comparison.UNDER_OR_EQUAL, True),
        (3.0, Comparison.UNDER_OR_EQUAL, False),
    ],
)
def test_the_bound_itself_discards_only_with_or_equal(value, comparison, beyond):
    outcome = judge(_rule(comparison, kind=Kind.VALUE), value, 2.0, None)
    assert (outcome is Outcome.DISCARD) is beyond


def test_the_relative_bound_is_k_qn_from_the_median_on_its_side():
    assert relative_bound(_rule(Comparison.OVER), 10.0, 2.0) == 14.0
    assert relative_bound(_rule(Comparison.UNDER), 10.0, 2.0) == 6.0


@pytest.mark.parametrize(
    ("comparison", "value", "outcome"),
    [
        (Comparison.OVER, 9.5, Outcome.AT_LIMIT),
        (Comparison.OVER, 9.0, None),  # exactly 1 Qn away: no longer near
        (Comparison.OVER, 8.0, None),
        (Comparison.UNDER, 10.5, Outcome.AT_LIMIT),
        (Comparison.UNDER, 11.0, None),
        (Comparison.UNDER, 12.0, None),
    ],
)
def test_at_limit_is_within_one_qn_on_the_good_side(comparison, value, outcome):
    assert judge(_rule(comparison), value, 10.0, 1.0) is outcome


def test_at_limit_grows_with_the_qn():
    assert judge(_rule(Comparison.OVER), 8.5, 10.0, 2.0) is Outcome.AT_LIMIT


def test_no_dispersion_and_no_relative_rule_never_say_at_limit():
    assert judge(_rule(Comparison.OVER), 9.9, 10.0, None) is None
    assert judge(_rule(Comparison.OVER, kind=Kind.VALUE), 9.9, 10.0, 1.0) is None


@pytest.mark.parametrize(
    ("rule", "ok"),
    [
        (_rule(Comparison.OVER, measure=Measure.HFD), False),  # not a row of the board
        (_rule(Comparison.UNDER, measure=Measure.ECCENTRICITY), False),
        (_rule(Comparison.UNDER), True),
        (_rule(Comparison.UNDER, Kind.VALUE, 30.0, Measure.ALTITUDE), True),
        (_rule(Comparison.OVER, Kind.RELATIVE, 0.0), False),
        (_rule(Comparison.OVER, Kind.RELATIVE, 0.5), True),
        (_rule(Comparison.OVER, Kind.VALUE, -1.0), True),
    ],
)
def test_only_the_rows_the_board_allows(rule, ok):
    assert allowed(rule) is ok


def test_fwhm_and_hfd_in_the_groups_unit():
    shot = Shot(1, "f", GroupKey(1, 1, None, None, None, None, None), True, {}, 2.0, 3.0, 4.0,
                5.0, None, None, ("", "", ""))  # fmt: skip
    assert [shot.value(Measure.FWHM, True), shot.value(Measure.FWHM, False)] == [4.0, 2.0]
    assert [shot.value(Measure.HFD, True), shot.value(Measure.HFD, False)] == [5.0, 3.0]


def test_the_reference_kept_is_the_one_most_frames_had():
    members = [SimpleNamespace(id=i) for i in (1, 2, 3, 4)]
    assert reference._held(members, {1: 9, 2: 7, 3: 7}) == 7
    assert reference._held(members, {}) is None


def test_under_ten_frames_the_reference_is_the_nearest_to_the_median():
    few = {1: 9.0, 2: 3.0, 3: 5.0, 4: 5.0, 5: 5.5, 6: 6.5, 7: 2.0}  # median 5, Qn ~2.9
    assert reference._chosen(few, None) == 3  # the nearest, the lower id of the two
    assert reference._chosen(few, 4) == 4  # on the median: kept
    assert reference._chosen(few, 5) == 3  # 0.5 off: no Qn under ten, the nearest
    assert reference._chosen(few, 6) == 3


def test_from_ten_frames_the_reference_stays_within_one_qn():
    steady = {i: 5.0 + i / 10 for i in range(10)}  # median 5.45, Qn ~0.2
    assert reference._chosen(steady, 3) == 3
    flat = {i: 5.0 for i in range(9)} | {9: 5.5}  # Qn 0: only the median itself stays
    assert reference._chosen(flat, 9) == 0


@pytest.fixture
def group(conn):
    shots, rig, obj = _Shots(conn), _rig(conn), _object(conn, "m31")
    ids = shots.steady(rig, obj)
    rewrite.rewrite(conn)
    keys = tuple(
        conn.execute("SELECT rig_key, filter_key, group_key FROM selection_groups").fetchone()
    )
    return {"ids": ids, "keys": keys}


def test_the_key_keeps_its_letters_and_reads_back_only_as_three_texts():
    text = gestures.key_text(("Nébuleuse", "", "x"))
    assert "Nébuleuse" in text
    assert gestures.keys_of(text) == ("Nébuleuse", "", "x")
    assert gestures.keys_of("[1, 2, 3]") is None
    assert gestures.keys_of('"abc"') is None


def test_the_hand_choice_is_written_with_its_time(conn, group):
    assert gestures.set_choice(conn, group["ids"][0], Choice.DISCARD, "2026-12-02T10:00:00Z")
    assert one(conn, "SELECT created_at FROM declarations") == "2026-12-02T10:00:00Z"


def test_the_moon_illumination_rule_starts_from_the_moon_limit(conn, group):
    """Issue #141: la regola parte da `moon_limit_pct`, non da 65 fisso; un parametro per l'app."""
    config.write(conn, "moon_limit_pct", 80)
    found = rules_for(conn, *group["keys"], draft=False)[Measure.MOON_ILLUMINATION]
    assert found.amount == 80
    shown = starts.starts(conn, *group["keys"][:2]).rules
    moon = next(r for r in shown if r["measure"] == Measure.MOON_ILLUMINATION.value)
    assert (moon["start"]["amount"], moon["changed"]) == (80, False)


def test_a_new_moon_limit_rewrites_the_shown_bound_at_once(db_path, conn, group):
    """La soglia scritta segue subito il limite: la riga non dice 65 mentre la partenza dice 80."""
    with TestClient(create_app(db_path), base_url="http://localhost") as c:
        r = c.patch("/api/v1/settings", json={"values": {"moon_limit_pct": 80}})
    assert r.status_code == 200, r.text
    bound = "SELECT bound FROM selection_bounds WHERE measure = 'moon_illumination' AND draft = 0"
    assert one(conn, bound) == 80


def test_the_altitude_rule_starts_from_the_planner_altitude(conn, group):
    """Issue #141: un'altezza minima sola, `planner_alt_deg`; niente 30/45 per tipo (ADR 0039)."""
    config.write(conn, "planner_alt_deg", 20)
    found = rules_for(conn, *group["keys"], draft=False)[Measure.ALTITUDE]
    assert (found.kind, found.comparison, found.amount) == (Kind.VALUE, Comparison.UNDER, 20)
    shown = starts.starts(conn, *group["keys"][:2]).rules
    altitude = next(r for r in shown if r["measure"] == Measure.ALTITUDE.value)
    assert (altitude["start"]["amount"], altitude["changed"]) == (20, False)


def test_a_new_planner_altitude_rewrites_the_shown_bound_at_once(db_path, conn, group):
    """Impostazione a 40: la riga Altezza della Selezione dice 40, come il Planner."""
    with TestClient(create_app(db_path), base_url="http://localhost") as c:
        r = c.patch("/api/v1/settings", json={"values": {"planner_alt_deg": 40}})
    assert r.status_code == 200, r.text
    bound = "SELECT bound FROM selection_bounds WHERE measure = 'altitude' AND draft = 0"
    assert one(conn, bound) == 40


@pytest.mark.parametrize(
    ("measure", "comparison", "key", "start", "later"),
    [
        (Measure.ALTITUDE, Comparison.UNDER, "planner_alt_deg", 30.0, 20),
        (Measure.MOON_ILLUMINATION, Comparison.OVER, "moon_limit_pct", 65.0, 80),
    ],
)
def test_a_row_turned_on_at_its_start_keeps_following_the_setting(
    conn, group, measure, comparison, key, start, later
):
    """Revisore #141: accesa cosi' com'e', la riga segue ancora l'Impostazione."""
    rig, filter_key = group["keys"][:2]
    starts.save_rule(conn, rig, filter_key, Rule(measure, True, Kind.VALUE, comparison, start))
    config.write(conn, key, later)
    found = rules_for(conn, *group["keys"], draft=False)[measure]
    assert (found.enabled, found.amount) == (True, later)


def test_a_row_with_its_own_value_keeps_it(conn, group):
    """Un valore scelto a mano non segue l'Impostazione."""
    rig, filter_key = group["keys"][:2]
    own = Rule(Measure.ALTITUDE, True, Kind.VALUE, Comparison.UNDER, 40.0)
    starts.save_rule(conn, rig, filter_key, own)
    config.write(conn, "planner_alt_deg", 20)
    assert rules_for(conn, *group["keys"], draft=False)[Measure.ALTITUDE].amount == 40.0


def _rows(conn, draft):
    return one(conn, "SELECT COUNT(*) FROM selection_rules WHERE draft = ?", (draft,))


def test_a_new_draft_replaces_the_draft_and_keeps_the_applied_rows(conn, group):
    keys = group["keys"]
    off = _rule(Comparison.OVER, enabled=False)
    gestures.save_draft(conn, keys, Draft([off], None))
    gestures.apply(conn, keys)
    gestures.save_draft(conn, keys, Draft([off], None))
    gestures.save_draft(conn, keys, Draft([off], None))
    assert (_rows(conn, 0), _rows(conn, 1)) == (1, 1)
    gestures.restore(conn, keys)
    assert (_rows(conn, 0), _rows(conn, 1)) == (0, 0)


def test_a_new_draft_formula_replaces_the_drafts_formula(conn, group):
    keys = group["keys"]
    gestures.save_draft(conn, keys, Draft([], ("FWHM > 3", True)))
    gestures.save_draft(conn, keys, Draft([], ("FWHM > 4", True)))
    assert one(conn, "SELECT text FROM selection_formulas WHERE draft = 1") == "FWHM > 4"
