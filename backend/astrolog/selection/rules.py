"""Selection thresholds (selezione.md): starts in code, user rows over them, applied or draft.
A rule says discard, at limit or nothing for one value against its bound. Pure but `rules_for`."""

import sqlite3
from dataclasses import dataclass, replace
from enum import StrEnum
from typing import Any

from .formula import Measure

AT_LIMIT_QN = 1.0  # [P ADR 0039: "al limite" within 1 Qn, control charts 2 and 3 sigma]
RELATIVE_START = 2.5  # [D Leys et al. 2013, J. Exp. Soc. Psychol. 49:764; ADR 0039 with Qn]
MOON_SEPARATION_START = 30.0  # [D DECISIONI v63 2.1: Distanza dalla Luna < 30 gradi]
MOON_ILLUMINATION_START = 65.0  # [D DECISIONI v63 2.1: Luna illuminata > 65 %, la regola 25/65]


class Kind(StrEnum):
    RELATIVE = "relative"  # from the median, in Qn
    VALUE = "value"


class Comparison(StrEnum):
    OVER = ">"
    OVER_OR_EQUAL = ">="
    UNDER = "<"
    UNDER_OR_EQUAL = "<="

    @property
    def upward(self) -> bool:
        return self in (Comparison.OVER, Comparison.OVER_OR_EQUAL)


class Outcome(StrEnum):
    DISCARD = "discard"
    AT_LIMIT = "at_limit"


@dataclass(frozen=True)
class Rule:
    """One row; amount is k for a relative rule, the value else; None: the object's altitude."""

    measure: Measure
    enabled: bool
    kind: Kind
    comparison: Comparison
    amount: float | None


def _start(measure: Measure, on: bool, kind: Kind, cmp: Comparison, amount: float | None) -> Rule:
    return Rule(measure, on, kind, cmp, amount)


# The board's rows in its order; starts equal for every setup (ADR 0032, 0039, v63 2.1).
STARTS: dict[Measure, Rule] = {
    r.measure: r
    for r in (
        _start(Measure.FWHM, True, Kind.RELATIVE, Comparison.OVER, RELATIVE_START),
        _start(Measure.ECCENTRICITY, False, Kind.RELATIVE, Comparison.OVER, RELATIVE_START),
        _start(Measure.STARS, True, Kind.RELATIVE, Comparison.UNDER, RELATIVE_START),
        _start(Measure.SNR, True, Kind.RELATIVE, Comparison.UNDER, RELATIVE_START),
        _start(Measure.BACKGROUND, False, Kind.RELATIVE, Comparison.OVER, RELATIVE_START),
        _start(Measure.ALTITUDE, False, Kind.VALUE, Comparison.UNDER, None),
        _start(Measure.SIGNAL_WEIGHT, False, Kind.RELATIVE, Comparison.UNDER, RELATIVE_START),
        _start(Measure.TRAILS, False, Kind.VALUE, Comparison.OVER, 0.0),
        _start(Measure.SKY_RATE, False, Kind.RELATIVE, Comparison.OVER, RELATIVE_START),
        _start(Measure.MOON_ALTITUDE, False, Kind.VALUE, Comparison.OVER, 0.0),
        _start(Measure.MOON_SEPARATION, False, Kind.VALUE, Comparison.UNDER,
               MOON_SEPARATION_START),
        _start(Measure.MOON_ILLUMINATION, False, Kind.VALUE, Comparison.OVER,
               MOON_ILLUMINATION_START),
    )
}  # fmt: skip


def _beyond(value: float, bound: float, comparison: Comparison) -> bool:
    if comparison is Comparison.OVER:
        return value > bound
    if comparison is Comparison.OVER_OR_EQUAL:
        return value >= bound
    if comparison is Comparison.UNDER:
        return value < bound
    return value <= bound


def relative_bound(rule: Rule, median: float, dispersion: float) -> float:
    """median + k Qn upward, median - k Qn downward."""
    k = rule.amount if rule.amount is not None else RELATIVE_START
    return median + k * dispersion if rule.comparison.upward else median - k * dispersion


def judge(rule: Rule, value: float, bound: float, dispersion: float | None) -> Outcome | None:
    """Discard past the bound; at limit on the good side within 1 Qn, relative rules only."""
    if _beyond(value, bound, rule.comparison):
        return Outcome.DISCARD
    if rule.kind is not Kind.RELATIVE or dispersion is None:
        return None
    gap = AT_LIMIT_QN * dispersion
    near = value > bound - gap if rule.comparison.upward else value < bound + gap
    return Outcome.AT_LIMIT if near else None


_ROWS = """
SELECT group_key, draft, measure, enabled, kind, comparison, amount FROM selection_rules
WHERE rig_key = ? AND filter_key = ? AND (group_key = '' OR group_key = ?) AND draft <= ?
ORDER BY group_key <> '', draft
"""


class Origin(StrEnum):
    """Which layer a row comes from: the page says "cambiata per questo gruppo" for `group`."""

    START = "start"
    SETUP = "setup"
    GROUP = "group"
    DRAFT = "draft"


def setup_layered(
    conn: sqlite3.Connection, rig_key: str, filter_key: str
) -> dict[Measure, tuple[Rule, Origin]]:
    """The setup and filter's rows over the starts: what Impostazioni shows, Ripristina's."""
    return layered(conn, rig_key, filter_key, **_SETUP_ONLY)


_SETUP_ONLY: dict[str, Any] = {"group_key": "", "draft": False}  # mutmut leaves module values


def layered(
    conn: sqlite3.Connection, rig_key: str, filter_key: str, group_key: str, *, draft: bool
) -> dict[Measure, tuple[Rule, Origin]]:
    """Starts, then the setup and filter's rows, then the group's, then its draft if asked."""
    rules = {m: (r, Origin.START) for m, r in STARTS.items()}
    for row in conn.execute(_ROWS, (rig_key, filter_key, group_key, int(draft))):
        measure = Measure(row["measure"])
        if measure not in rules:
            continue
        rule = replace(
            rules[measure][0],
            enabled=bool(row["enabled"]),
            kind=Kind(row["kind"]),
            comparison=Comparison(row["comparison"]),
            amount=row["amount"],
        )
        rules[measure] = (rule, _origin(row))
    return rules


def _origin(row: sqlite3.Row) -> Origin:
    if row["draft"]:
        return Origin.DRAFT
    return Origin.GROUP if row["group_key"] else Origin.SETUP


def rules_for(
    conn: sqlite3.Connection, rig_key: str, filter_key: str, group_key: str, *, draft: bool
) -> dict[Measure, Rule]:
    layers = layered(conn, rig_key, filter_key, group_key, draft=draft)
    return {m: rule for m, (rule, _) in layers.items()}


def allowed(rule: Rule) -> bool:
    """The rows the schema and the board allow: a known row, eccentricity only upward, the
    object's altitude only under, a relative row with its k."""
    if rule.measure not in STARTS:
        return False
    if rule.measure is Measure.ECCENTRICITY and not rule.comparison.upward:
        return False
    if rule.amount is None:
        return (rule.measure is Measure.ALTITUDE and rule.kind is Kind.VALUE
                and not rule.comparison.upward)  # fmt: skip
    return rule.kind is Kind.VALUE or rule.amount > 0


_EXPRESSION = """
SELECT text, enabled, group_key, draft FROM selection_formulas
WHERE rig_key = ? AND ((filter_key = '' AND group_key = '') OR (filter_key = ? AND group_key = ?))
  AND draft <= ?
ORDER BY group_key <> '', draft
"""


@dataclass(frozen=True)
class Written:
    """The formula that holds for a group, as written, with its layer."""

    text: str
    enabled: bool
    origin: Origin


def expression_layer(
    conn: sqlite3.Connection, rig_key: str, filter_key: str, group_key: str, *, draft: bool
) -> Written | None:
    """The group's formula (its draft if asked), else the setup's; None when there is none."""
    rows = conn.execute(_EXPRESSION, (rig_key, filter_key, group_key, int(draft))).fetchall()
    if not rows:
        return None
    row = rows[-1]
    return Written(row["text"], bool(row["enabled"]), _origin(row))


def expression_for(
    conn: sqlite3.Connection, rig_key: str, filter_key: str, group_key: str, *, draft: bool
) -> str | None:
    """The formula text that judges, None when there is none or it is off."""
    found = expression_layer(conn, rig_key, filter_key, group_key, draft=draft)
    return found.text if found is not None and found.enabled else None
