"""Writes the selection: groups, their stats, each frame's state and why (selezione.md).
Rewritten whole by whoever changes frames, measures, rules or a choice; pages only read."""

import sqlite3
import statistics
from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field

from ..db.replace_table import replace_rows
from ..db.transaction import transaction
from ..optics_limits import seeing_floor_arcsec
from ..robust import MIN_VALUES, qn
from .formula import Expression, ExpressionError, GroupStat, Measure, parse
from .rules import Kind, Outcome, Rule, expression_for, judge, relative_bound, rules_for
from .shots import GroupKey, Shot, load

EXPRESSION_RULE = "formula"  # the `rule` of a verdict the user's formula gives


@dataclass(frozen=True)
class Stats:
    median: float
    dispersion: float | None  # Qn; None under 10 values or Qn zero: the relative bound is silent
    minimum: float
    maximum: float
    n: int


def stats_of(values: Sequence[float]) -> Stats | None:
    if not values:
        return None
    scale = qn(values) if len(values) >= MIN_VALUES else None
    return Stats(statistics.median(values), scale or None, min(values), max(values), len(values))


@dataclass
class _Out:
    groups: list[tuple[object, ...]] = field(default_factory=list)
    stats: list[tuple[object, ...]] = field(default_factory=list)
    frames: list[tuple[object, ...]] = field(default_factory=list)
    verdicts: list[tuple[object, ...]] = field(default_factory=list)


@dataclass(frozen=True)
class _Group:
    id: int
    key: GroupKey
    shots: list[Shot]
    arcsec: bool
    stats: dict[Measure, Stats]
    setup_eccentricity: Stats | None  # eccentricity is judged against the setup (v63 2.2)


def _arcsec(measured: list[Shot]) -> bool:
    return bool(measured) and all(s.fwhm_arcsec is not None for s in measured)


def _group(gid: int, key: GroupKey, shots: list[Shot], setup_ecc: Stats | None) -> _Group:
    measured = [s for s in shots if s.measured]
    arcsec = _arcsec(measured)
    stats: dict[Measure, Stats] = {}
    for measure in Measure:
        known = [v for s in measured if (v := s.value(measure, arcsec)) is not None]
        if (found := stats_of(known)) is not None:
            stats[measure] = found
    return _Group(gid, key, shots, arcsec, stats, setup_ecc)


def _floor(group: _Group) -> float | None:
    if not group.arcsec:  # FWHM in px: no limit in arcsec to set it against
        return None
    scales = [s.scale_arcsec_px for s in group.shots if s.scale_arcsec_px is not None]
    aperture = next((s.aperture_mm for s in group.shots if s.aperture_mm), None)
    if not scales or aperture is None:
        return None
    return seeing_floor_arcsec(aperture, statistics.median(scales))


def _rule_verdict(
    rule: Rule, shot: Shot, group: _Group
) -> tuple[Outcome, float | None, float | None] | None:
    if rule.measure is Measure.ALTITUDE and rule.kind is Kind.VALUE and rule.amount is None:
        if shot.low:  # the object's altitude, 30 extended, 45 star (ADR 0039)
            return Outcome.DISCARD, shot.values.get(Measure.ALTITUDE), None
        return None
    value = shot.value(rule.measure, group.arcsec)
    if value is None:
        return None
    if rule.kind is Kind.VALUE:
        assert rule.amount is not None
        outcome = judge(rule, value, rule.amount, None)
        return None if outcome is None else (outcome, value, rule.amount)
    ref = (
        group.setup_eccentricity
        if rule.measure is Measure.ECCENTRICITY
        else (group.stats.get(rule.measure))
    )
    if ref is None or ref.dispersion is None:
        return None
    bound = relative_bound(rule, ref.median, ref.dispersion)
    outcome = judge(rule, value, bound, ref.dispersion)
    return None if outcome is None else (outcome, value, bound)


def _parsed(text: str | None) -> Expression | None:
    if text is None:
        return None
    try:
        return parse(text)
    except ExpressionError:  # never saved unreadable; one written before a grammar change waits
        return None


def _expression_says(expression: Expression, shot: Shot, group: _Group) -> bool:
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
    if choice == "discard":
        return "discard_by_hand"
    if choice == "keep":
        return "kept_by_hand"
    if not shot.measured:
        return "not_measured"
    return "discard" if discarded else "kept"


def _judge_group(conn: sqlite3.Connection, group: _Group, draft: bool,
                 choices: dict[str, str], out: _Out) -> None:  # fmt: skip
    rig_key, filter_key, group_key = group.shots[0].rule_keys
    rules = rules_for(conn, rig_key, filter_key, group_key, draft=draft)
    expression = _parsed(expression_for(conn, rig_key, filter_key, group_key, draft=draft))
    for shot in group.shots:
        discarded = False
        if shot.measured:
            for rule in rules.values():
                if not rule.enabled or (found := _rule_verdict(rule, shot, group)) is None:
                    continue
                outcome, value, bound = found
                discarded |= outcome is Outcome.DISCARD
                at_limit = int(outcome is Outcome.AT_LIMIT)
                out.verdicts.append((shot.id, int(draft), rule.measure.value, at_limit, value,
                                     bound))  # fmt: skip
            if expression is not None and _expression_says(expression, shot, group):
                discarded = True
                out.verdicts.append((shot.id, int(draft), EXPRESSION_RULE, 0, None, None))
        state = _state(shot, choices.get(shot.fingerprint), discarded)
        out.frames.append((shot.id, int(draft), group.id, state))


def _has_draft(conn: sqlite3.Connection, keys: tuple[str, str, str]) -> bool:
    row = conn.execute(
        "SELECT EXISTS (SELECT 1 FROM selection_rules WHERE rig_key = ? AND filter_key = ?"
        " AND group_key = ? AND draft = 1) OR EXISTS (SELECT 1 FROM selection_formulas"
        " WHERE rig_key = ? AND filter_key = ? AND group_key = ? AND draft = 1)",
        (*keys, *keys),
    ).fetchone()
    return bool(row[0])


def _setup_eccentricity(shots: Iterable[Shot]) -> dict[int, Stats]:
    by_rig: dict[int, list[float]] = defaultdict(list)
    for s in shots:
        if s.measured and (e := s.values.get(Measure.ECCENTRICITY)) is not None:
            by_rig[s.group.rig_id].append(e)
    return {rig: found for rig, values in by_rig.items() if (found := stats_of(values))}


def _choices(conn: sqlite3.Connection) -> dict[str, str]:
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


# module level: mutmut upper-cases SQL names in functions, and SQLite ignores case
_GROUPS = ("id", "object_id", "rig_id", "filter_id", "exposure_ms", "gain", '"offset"',
           "binning", "rig_key", "filter_key", "group_key", "frames", "measured", "arcsec",
           "floor_arcsec", "draft")  # fmt: skip
_STATS = ("group_id", "measure", "median", "dispersion", "minimum", "maximum", "n")
_FRAMES = ("frame_id", "draft", "group_id", "state")
_VERDICTS = ("frame_id", "draft", "rule", "at_limit", "value", "bound")


def rewrite(conn: sqlite3.Connection) -> None:
    """Every group again, in one transaction: a group is judged on all its frames."""
    with transaction(conn):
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
            out.groups.append((
                gid, key.object_id, key.rig_id, key.filter_id, key.exposure_ms, key.gain,
                key.offset, key.binning, *members[0].rule_keys, len(members),
                sum(s.measured for s in members), int(group.arcsec), _floor(group), int(draft),
            ))  # fmt: skip
            out.stats.extend(
                (gid, m.value, st.median, st.dispersion, st.minimum, st.maximum, st.n)
                for m, st in group.stats.items()
            )
            _judge_group(conn, group, False, choices, out)
            if draft:
                _judge_group(conn, group, True, choices, out)
        _write(conn, out)
