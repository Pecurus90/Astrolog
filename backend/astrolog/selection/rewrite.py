"""Writes the selection: groups, their stats, each frame's state and why (selezione.md).
Rewritten whole by whoever changes frames, measures, rules or a choice; pages only read."""

import sqlite3
from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field

from ..db.replace_table import replace_rows
from ..db.transaction import transaction
from ..group_key import GroupKey
from ..optics_limits import seeing_floor_arcsec
from ..robust import MIN_VALUES, qn
from ..units import median_of
from . import aside, gone, hours, reference
from .formula import Expression, ExpressionError, GroupStat, Measure, parse
from .rules import Kind, Outcome, Rule, expression_for, judge, relative_bound, rules_for
from .shots import Shot, load

EXPRESSION_RULE = "formula"  # the `rule` of a verdict the user's formula gives
DISCARD_STATES = frozenset({"discard", "discard_by_hand"})  # to discard: rows, formula or hand


@dataclass(frozen=True)
class Stats:
    """One measure's statistics in a group: median, Qn dispersion, minimum, maximum and count."""

    median: float
    dispersion: float | None  # Qn; None under 10 values or Qn zero: the relative bound is silent
    minimum: float
    maximum: float
    n: int


def stats_of(values: Sequence[float]) -> Stats | None:
    """Median, Qn dispersion (from 10 values on), min, max and count; None without values."""
    if not values:
        return None
    scale = qn(values) if len(values) >= MIN_VALUES else None
    return Stats(median_of(values), scale or None, min(values), max(values), len(values))


@dataclass
class _Out:
    """The rows a selection rewrite writes at its end: groups, statistics, frames, verdicts,
    bounds."""

    groups: list[tuple[object, ...]] = field(default_factory=list)
    stats: list[tuple[object, ...]] = field(default_factory=list)
    frames: list[tuple[object, ...]] = field(default_factory=list)
    verdicts: list[tuple[object, ...]] = field(default_factory=list)
    bounds: list[tuple[object, ...]] = field(default_factory=list)


@dataclass(frozen=True)
class _Group:
    """A selection group being rewritten: key, shots, arcsec flag, statistics per measure."""

    id: int
    key: GroupKey
    shots: list[Shot]
    arcsec: bool
    stats: dict[Measure, Stats]
    setup_eccentricity: Stats | None  # eccentricity is judged against the setup (v63 2.2)


def _arcsec(measured: list[Shot]) -> bool:
    """Whether the group's FWHM reads in arcsec: every measured frame has it so."""
    return bool(measured) and all(s.fwhm_arcsec is not None for s in measured)


def _group(gid: int, key: GroupKey, shots: list[Shot], setup_ecc: Stats | None) -> _Group:
    """A group with its statistics per measure over the measured frames."""
    measured = [s for s in shots if s.measured]
    arcsec = _arcsec(measured)
    stats: dict[Measure, Stats] = {}
    for measure in Measure:
        known = [v for s in measured if (v := s.value(measure, arcsec)) is not None]
        if (found := stats_of(known)) is not None:
            stats[measure] = found
    return _Group(gid, key, shots, arcsec, stats, setup_ecc)


def _floor(group: _Group) -> float | None:
    """The setup's seeing floor for FWHM, arcsec, from aperture and median scale; None in px."""
    if not group.arcsec:  # FWHM in px: no limit in arcsec to set it against
        return None
    scales = [s.scale_arcsec_px for s in group.shots if s.scale_arcsec_px is not None]
    aperture = next((s.aperture_mm for s in group.shots if s.aperture_mm), None)
    if not scales or aperture is None:
        return None
    return seeing_floor_arcsec(aperture, median_of(scales))


def _takes_all(rule: Rule, floor: float | None) -> bool:
    """FWHM upward by value under the setup's F: every frame is over it (board, ADR 0050)."""
    if rule.measure is not Measure.FWHM or rule.kind is not Kind.VALUE:
        return False
    return floor is not None and rule.comparison.upward and rule.amount < floor


@dataclass(frozen=True)
class _Bound:
    """A row's bound in a group; None with why it is silent."""

    bound: float | None
    dispersion: float | None
    silent: str | None


def _bound(rule: Rule, group: _Group) -> _Bound:
    """A row's bound in the group: its value, or median +/- k Qn (eccentricity on the setup)."""
    if rule.kind is Kind.VALUE:
        return _Bound(rule.amount, None, None)
    ref = group.setup_eccentricity if rule.measure is Measure.ECCENTRICITY else (
        group.stats.get(rule.measure)
    )  # fmt: skip
    if ref is None:
        return _Bound(None, None, "no_values")
    if ref.n < MIN_VALUES:
        return _Bound(None, None, "few_frames")
    if ref.dispersion is None:
        return _Bound(None, None, "no_dispersion")
    return _Bound(relative_bound(rule, ref.median, ref.dispersion), ref.dispersion, None)


def _rule_verdict(
    rule: Rule, bound: _Bound, shot: Shot, group: _Group
) -> tuple[Outcome, float | None, float | None] | None:
    """One row's verdict on a frame (discard or at limit, value, bound); None if it says nothing."""
    value = shot.value(rule.measure, group.arcsec)
    if value is None or bound.bound is None:
        return None
    outcome = judge(rule, value, bound.bound, bound.dispersion)
    return None if outcome is None else (outcome, value, bound.bound)


def _parsed(text: str | None) -> Expression | None:
    """A written formula read; None if there is none or it no longer reads."""
    if text is None:
        return None
    try:
        return parse(text)
    except ExpressionError:  # never saved unreadable; one written before a grammar change waits
        return None


def _expression_says(expression: Expression, shot: Shot, group: _Group) -> bool:
    """Whether the formula discards the frame, on its values and its group's statistics."""

    def lookup(measure: Measure, stat: GroupStat | None) -> float | None:
        if stat is None:
            return shot.value(measure, group.arcsec)
        found = group.stats.get(measure)
        if found is None:
            return None
        return {
            GroupStat.MEDIAN: found.median, GroupStat.DISPERSION: found.dispersion,
            GroupStat.MIN: found.minimum, GroupStat.MAX: found.maximum,
        }[stat]  # fmt: skip

    return expression.evaluate(lookup) is True


def _state(shot: Shot, choice: str | None, discarded: bool) -> str:
    """A frame's state: the hand's choice first, then not measured, then discard or kept."""
    if choice == "discard":
        return "discard_by_hand"
    if choice == "keep":
        return "kept_by_hand"
    if not shot.measured:
        return "not_measured"
    return "discard" if discarded else "kept"


def _judge_group(conn: sqlite3.Connection, group: _Group, draft: bool,
                 choices: dict[str, str], out: _Out) -> int:  # fmt: skip
    """The group's frames judged once; returns how many are to discard, hand included."""
    discards = 0
    rig_key, filter_key, group_key = group.shots[0].rule_keys
    rules = rules_for(conn, rig_key, filter_key, group_key, draft=draft)
    every = {r: _bound(r, group) for r in rules.values()}  # off rows too: the field shows it
    on = {r: b for r, b in every.items() if r.enabled}
    floor = _floor(group)
    out.bounds.extend(
        (group.id, int(draft), r.measure.value, b.bound, b.silent, int(_takes_all(r, floor)))
        for r, b in every.items()
    )
    judging = _Judging(
        group, on, _parsed(expression_for(conn, rig_key, filter_key, group_key, draft=draft)),
        int(draft),
    )  # fmt: skip
    for shot in group.shots:
        discarded = shot.measured and _judge_shot(shot, judging, out)
        state = _state(shot, choices.get(shot.fingerprint), discarded)
        discards += state in DISCARD_STATES
        out.frames.append((shot.id, int(draft), group.id, state))
    return discards


@dataclass(frozen=True)
class _Judging:
    """One pass on a group: rows switched on with their bounds, its formula, applied or draft."""

    group: _Group
    on: dict[Rule, _Bound]
    expression: Expression | None
    draft: int


def _judge_shot(shot: Shot, judging: _Judging, out: _Out) -> bool:
    """Verdict rows of one measured frame; True if any row or the formula discards it."""
    discarded = False
    for rule, bound in judging.on.items():
        if (found := _rule_verdict(rule, bound, shot, judging.group)) is None:
            continue
        outcome, value, limit = found
        discarded |= outcome is Outcome.DISCARD
        out.verdicts.append((shot.id, judging.draft, rule.measure.value,
                             int(outcome is Outcome.AT_LIMIT), value, limit))  # fmt: skip
    if judging.expression is not None and _expression_says(judging.expression, shot,
                                                           judging.group):  # fmt: skip
        discarded = True
        out.verdicts.append((shot.id, judging.draft, EXPRESSION_RULE, 0, None, None))
    return discarded


def _has_draft(conn: sqlite3.Connection, keys: tuple[str, str, str]) -> bool:
    """Whether the group has a draft rule or a draft formula."""
    row = conn.execute(
        "SELECT EXISTS (SELECT 1 FROM selection_rules WHERE rig_key = ? AND filter_key = ?"
        " AND group_key = ? AND draft = 1) OR EXISTS (SELECT 1 FROM selection_formulas"
        " WHERE rig_key = ? AND filter_key = ? AND group_key = ? AND draft = 1)",
        (*keys, *keys),
    ).fetchone()
    return bool(row[0])


def _setup_eccentricity(shots: Iterable[Shot]) -> dict[int, Stats]:
    """Eccentricity statistics per rig over all its measured frames, every group together."""
    by_rig: dict[int, list[float]] = defaultdict(list)
    for s in shots:
        if s.measured and (e := s.values.get(Measure.ECCENTRICITY)) is not None:
            by_rig[s.group.rig_id].append(e)
    return {rig: found for rig, values in by_rig.items() if (found := stats_of(values))}


def _choices(conn: sqlite3.Connection) -> dict[str, str]:
    """Scarta/Tieni by hand, by frame fingerprint."""
    rows = conn.execute(
        "SELECT entity_key, value FROM declarations WHERE entity_type = 'frame'"
        " AND field = 'choice'"
    )
    return {r["entity_key"]: r["value"] for r in rows}


def _write(conn: sqlite3.Connection, out: _Out) -> None:
    """Groups go first: stats and frames point at them; the old children go with them."""
    replace_rows(conn, "selection_groups", _GROUPS, out.groups)  # cascades the old children
    replace_rows(conn, "selection_group_stats", _STATS, out.stats)
    replace_rows(conn, "selection_frames", _FRAMES, out.frames)
    replace_rows(conn, "selection_verdicts", _VERDICTS, out.verdicts)
    replace_rows(conn, "selection_bounds", _BOUNDS, out.bounds)


# module level: mutmut upper-cases SQL names in functions, and SQLite ignores case

# Columns of `selection_groups`: a group's keys, settings, frame counts and FWHM floor.
_GROUPS = ("id", "object_id", "rig_id", "filter_id", "exposure_ms", "gain", '"offset"',
           "binning", "rig_key", "filter_key", "group_key", "frames", "measured", "discard",
           "draft_discard", "arcsec", "floor_arcsec", "draft")  # fmt: skip
# Columns of `selection_group_stats`: a group's statistics per measure.
_STATS = ("group_id", "measure", "median", "dispersion", "minimum", "maximum", "n")
# Columns of `selection_frames`: each frame's state in its group, applied and draft.
_FRAMES = ("frame_id", "draft", "group_id", "state")
# Columns of `selection_verdicts`: why a frame goes or is at the limit, row by row.
_VERDICTS = ("frame_id", "draft", "rule", "at_limit", "value", "bound")
# Columns of `selection_bounds`: each row's bound in a group, or why it is silent.
_BOUNDS = ("group_id", "draft", "measure", "bound", "silent", "takes_all")


def rewrite(conn: sqlite3.Connection) -> None:
    """Every group again, in one transaction: a group is judged on all its frames. A frame out of
    the hours or back (gesture, or scan finding a file moved by hand): the hours written again."""
    with transaction(conn):
        recount = aside.mark(conn)
        gone.write(conn)
        shots = load(conn)
        choices = _choices(conn)
        setup_ecc = _setup_eccentricity(shots)
        by_group: dict[GroupKey, list[Shot]] = defaultdict(list)
        for s in shots:
            by_group[s.group].append(s)
        out = _Out()
        for gid, (key, members) in enumerate(sorted(by_group.items(), key=lambda kv: kv[1][0].id),
                                             start=1):  # fmt: skip
            group = _group(gid, key, members, setup_ecc.get(key.rig_id))
            draft = _has_draft(conn, members[0].rule_keys)
            discard = _judge_group(conn, group, False, choices, out)
            draft_discard = _judge_group(conn, group, True, choices, out) if draft else None
            out.groups.append((
                gid, key.object_id, key.rig_id, key.filter_id, key.exposure_ms, key.gain,
                key.offset, key.binning, *members[0].rule_keys, len(members),
                sum(s.measured for s in members), discard, draft_discard, int(group.arcsec),
                _floor(group), int(draft),
            ))  # fmt: skip
            out.stats.extend(
                (gid, m.value, st.median, st.dispersion, st.minimum, st.maximum, st.n)
                for m, st in group.stats.items()
            )
        references = reference.rows_for(conn, by_group.values())
        _write(conn, out)
        reference.write(conn, references)
    if recount:
        hours.rewrite(conn)
