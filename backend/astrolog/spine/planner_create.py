"""Crea of the Planner (planner.md, "Crea"): scheme from type and filters, hours split by weights,
a running project's rows, stars. A proposal on the gesture: nothing written here."""

import math
import sqlite3
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from enum import StrEnum
from typing import Literal

from ..db import config
from ..vocab.filters import NARROWBAND, MoonBand, Passband
from . import project_read, unfiltered
from .announced_hours import Hours
from .declarations import answer_key

SkyKind = Literal["known", "not_rising", "unknown"]
Reason = Literal["trial", "no_hours", "no_goal"]
Priority = Literal["high", "medium", "low"]


class Scheme(StrEnum):
    """The filter scheme of a proposal: SHO, HOO, LRGB, multiband on colour, or no filter."""

    SHO = "sho"
    HOO = "hoo"
    LRGB = "lrgb"
    MULTIBAND = "multiband"  # dual, tri, quad band on a colour camera
    NO_FILTER = "no_filter"


# Passbands of dual, tri and quad band filters, the multiband scheme's one slot.
_MULTI = frozenset({Passband.DUO_HAOIII, Passband.DUO_SIIOIII, Passband.TRI_NB, Passband.MULTI_NB})
# Passbands of a clear or colour-camera filter, the no-filter scheme's one slot.
_CLEAR = frozenset({Passband.NO_FILTER, Passband.OSC, Passband.OSC_UVIR})
# Each slot: the passbands that fill it and the Impostazione of its weight (None: alone).
_SLOTS: dict[Scheme, tuple[tuple[frozenset[str], str | None], ...]] = {
    Scheme.SHO: (
        (frozenset({Passband.HA}), "planner_sho_ha"),
        (frozenset({Passband.OIII}), "planner_sho_oiii"),
        (frozenset({Passband.SII}), "planner_sho_sii"),
    ),
    Scheme.HOO: (
        (frozenset({Passband.HA}), "planner_hoo_ha"),
        (frozenset({Passband.OIII}), "planner_hoo_oiii"),
    ),
    Scheme.LRGB: (
        (frozenset({Passband.L}), "planner_lrgb_l"),
        (frozenset({Passband.R}), "planner_lrgb_rgb"),
        (frozenset({Passband.G}), "planner_lrgb_rgb"),
        (frozenset({Passband.B}), "planner_lrgb_rgb"),
    ),
    Scheme.MULTIBAND: ((_MULTI, None),),
    Scheme.NO_FILTER: ((_CLEAR, None),),
}
# Schemes a mono camera can shoot.
_MONO = (Scheme.SHO, Scheme.HOO, Scheme.LRGB)
# Schemes a colour camera can shoot.
_COLOUR = (Scheme.MULTIBAND, Scheme.NO_FILTER)
# Catalog types whose mono schemes start with SHO.
# [D tavola v84 Planner:918: emission SHO first, planetary and remnants HOO first]
_EMISSION = frozenset({"EMISSION_NEBULA", "HII_REGION", "CLUSTER_NEBULA"})
# Catalog types whose mono schemes start with HOO.
_OXYGEN = frozenset({"PLANETARY_NEBULA", "SUPERNOVA_REMNANT"})
# Step of a goal, in the hours split and in every goal stepper; also the least per filter.
GOAL_STEP_S = 1800  # [D tavola v84 Planner:922: half hours, 30 min the least per filter]


@dataclass(frozen=True, slots=True)
class Filter:
    """A filter of the setup as the planner uses it: name and passband."""

    name: str  # Gear's name; the trial setup's: the passband
    passband: str

    @property
    def key(self) -> str:
        """The filter's answer key, from its name."""
        return answer_key("filter", self.name)

    @property
    def band(self) -> str:
        """Narrow or broad, from the passband."""
        return "narrow" if self.passband in NARROWBAND else "broad"


# Frames and rows without a filter: key '' as /projects writes filter null.
_NONE = Filter("", Passband.NO_FILTER)


@dataclass(frozen=True, slots=True)
class Saved:
    """A saved row of the project: goal per panel (a mosaic's: their mean), exposure, binning."""

    goal_s: float | None
    exposure_s: float | None
    binning: int | None


@dataclass(frozen=True, slots=True)
class Setup:
    """A setup as a proposal reads it: filters, owned filters, camera type, starting binning by
    band, saved rows, seconds done by filter and visible seconds per month."""

    filters: Sequence[Filter]  # the setup's, in its order
    owned: Sequence[Filter]  # every filter of Gear: "Tutti i filtri"
    mono: bool | None  # None: the camera type is unknown
    trial: bool = False
    # binning by band, Impostazioni > N.I.N.A.
    starts: dict[str, int | None] = field(default_factory=dict)
    saved: dict[str, Saved] = field(default_factory=dict)  # light rows by filter key
    saved_stars: dict[str, Saved] = field(default_factory=dict)
    done: dict[str, float] = field(default_factory=dict)  # seconds by filter key, all panels
    provisional: dict[str, float] = field(default_factory=dict)  # announced, no scan yet; the same
    not_found: dict[str, float] = field(default_factory=dict)  # announced, no file; the same
    months: Sequence[int] | None = None  # visible seconds on the 15th, January first


@dataclass(frozen=True, slots=True)
class RowAsk:
    """One filter row as the user sends it: goal, exposure, binning, frames for star rows."""

    filter: str | None  # None: no filter
    goal_s: float | None
    exposure_s: float | None
    binning: int | None = None
    frames: int | None = None  # stars: the goal is frames x exposure
    binning_sent: bool = True  # False: a row just added, the start of Impostazioni > N.I.N.A.


@dataclass(frozen=True, slots=True)
class Ask:
    """What the user asks of a project proposal: scheme, light rows, star rows and panels."""

    scheme: Scheme | None = None
    rows: Sequence[RowAsk] | None = None
    stars: bool | None = None  # None: on if the project has star rows
    star_rows: Sequence[RowAsk] | None = None
    panels: int = 1


@dataclass(frozen=True, slots=True)
class Row:
    """One filter row of a proposal: goal, exposure, binning, time done and announced, and what to
    shoot with the margin."""

    filter_name: str
    filter_key: str
    passband: str
    band: str
    goal_s: float | None  # per panel
    exposure_s: float
    binning: int | None
    done_s: float
    provisional_s: float
    not_found_s: float
    to_shoot_s: float | None  # every panel, `project_read.to_shoot_s`; None without a goal
    frames_left: int | None  # the frames of `to_shoot_s`
    added_by_hand: bool
    start_binning: int | None = None  # Impostazioni > N.I.N.A.: "cambiato per questo progetto"


@dataclass(frozen=True, slots=True)
class Proposal:
    """A project proposal: schemes, rows, star rows, filters to add, times, nights, best month.
    Also the sky kind and whether it can be saved, or why not."""

    schemes: list[tuple[Scheme, bool]]  # (scheme, the setup has all its filters)
    scheme: Scheme
    rows: list[Row]
    stars: bool
    star_rows: list[Row]
    stars_missing: list[str]  # on, mono, no rows: the passbands of R, G, B the setup lacks
    addable: list[Filter]  # the setup's filters not in the rows
    others: list[Filter]  # the other filters of Gear, closed under "Tutti i filtri"
    total_s: float | None
    done_s: float
    provisional_s: float
    left_s: float
    to_shoot_s: float
    nights: int | None
    best_month: int | None
    sky: SkyKind
    reason: Reason | None
    can_save: bool


def split(total: int, weights: Sequence[int], step: int) -> list[int]:
    """`total` in steps by largest remainder, so the sum holds; a step at least each."""
    units, whole = total // step, sum(weights)
    shares = [units * w / whole for w in weights]
    out = [math.floor(s) for s in shares]
    by_rest = sorted(range(len(weights)), key=lambda i: out[i] - shares[i])
    for i in by_rest[: units - sum(out)]:
        out[i] += 1
    return [max(1, n) * step for n in out]


def _schemes(mono: bool | None) -> tuple[Scheme, ...]:
    """Schemes the camera can shoot: mono's, colour's, or all when its type is unknown."""
    if mono is None:
        return _MONO + _COLOUR
    return _MONO if mono else _COLOUR


def _order(type_code: str | None, mono: bool | None) -> tuple[Scheme, ...]:
    """The camera's schemes, best first for the object type: emission SHO, oxygen HOO, else LRGB;
    on colour, multiband first for nebulae."""
    if type_code in _EMISSION:
        mono_order = (Scheme.SHO, Scheme.HOO, Scheme.LRGB)
    elif type_code in _OXYGEN:
        mono_order = (Scheme.HOO, Scheme.SHO, Scheme.LRGB)
    else:
        mono_order = (Scheme.LRGB, Scheme.HOO, Scheme.SHO)
    nebula = type_code in _EMISSION | _OXYGEN
    colour = (
        (Scheme.MULTIBAND, Scheme.NO_FILTER) if nebula else (Scheme.NO_FILTER, Scheme.MULTIBAND)
    )
    return tuple(s for s in mono_order + colour if s in _schemes(mono))


def offered(scheme: Scheme, filters: Sequence[Filter]) -> bool:
    """Whether the setup's filters fill every slot of the scheme; no filter always is."""
    if scheme is Scheme.NO_FILTER:
        return True  # wants no filter: every setup has it
    return all(any(f.passband in bands for f in filters) for bands, _ in _SLOTS[scheme])


def suggested(type_code: str | None, mono: bool | None, filters: Sequence[Filter]) -> Scheme:
    """The first scheme, in the object type's order, the setup's filters fill; else the first."""
    order = _order(type_code, mono)
    return next((s for s in order if offered(s, filters)), order[0])


def pick(scheme: Scheme, filters: Sequence[Filter]) -> list[tuple[Filter, str | None]]:
    """The first filter of each slot in the setup's order; none: everything on its first.
    No filter, without a clear one in the setup: the row without a filter."""
    out = []
    for bands, weight in _SLOTS[scheme]:
        none = _NONE if scheme is Scheme.NO_FILTER else None
        found = next((f for f in filters if f.passband in bands), none)
        if found is not None and found not in (f for f, _ in out):
            out.append((found, weight))
    if not out and filters:
        return [(filters[0], None)]
    return out


def star_filters(
    mono: bool | None, filters: Sequence[Filter], project: Sequence[Filter] = ()
) -> list[Filter]:
    """Mono: R, G, B, else none ("mancano R, G, B", tavola v93.2 Planner:968).
    Colour: the project's first broad, else the setup's; none: the row without a filter."""
    if mono is not False:
        rgb = [next((f for f in filters if f.passband == p), None) for p in "RGB"]
        return [f for f in rgb if f is not None] if all(rgb) else []
    return [f for f in (*project, *filters) if f.band == "broad"][:1] or [_NONE]


def missing_rgb(filters: Sequence[Filter]) -> list[str]:
    """R, G, B the setup lacks: "mancano G, B" (#136)."""
    have = {f.passband for f in filters}
    return [p for p in "RGB" if p not in have]


def star_title(names: Sequence[str]) -> str | None:
    """The star filters' names, a brand they share written once ("Baader R, G, B", tavola v93.2
    Planner:966); None: no filter."""
    names = [n for n in names if n]
    words = [n.split(" ") for n in names]
    if len(words) > 1 and all(len(w) > 1 and w[0] == words[0][0] for w in words):
        return words[0][0] + " " + ", ".join(" ".join(w[1:]) for w in words)
    return ", ".join(names) or None


def start_exposure(band: str, prefs: config.Preferences) -> int:
    """A band's default exposure in seconds from the Impostazioni (planner.md, "Crea"): broadband
    or else narrowband, OIII too."""
    return prefs.planner_broad_s if band == MoonBand.BROAD else prefs.planner_narrow_s


@dataclass(frozen=True, slots=True)
class _Ctx:
    """What every row of one proposal shares: setup, preferences, panels and picked filters."""

    setup: Setup
    prefs: config.Preferences
    panels: int
    picked: frozenset[str]

    def row(
        self,
        f: Filter,
        goal: float | None,
        given: Saved | RowAsk | None = None,
        *,
        stars: bool = False,
    ) -> Row:
        """Exposure and binning as given (a saved or sent row), else the starts; the stars' hours
        are not the project's and carry no margin (D4)."""
        exposure = (given.exposure_s if given else None) or start_exposure(f.band, self.prefs)
        if isinstance(given, RowAsk) and given.frames:
            goal = given.frames * exposure
        start = self.setup.starts.get(f.band)
        unsent = given is None or (isinstance(given, RowAsk) and not given.binning_sent)
        binning = start if given is None or unsent else given.binning
        s, margin = self.setup, self.prefs.planner_margin_pct
        spent, said, lost = (
            0.0 if stars else of.get(f.key, 0.0) for of in (s.done, s.provisional, s.not_found)
        )
        shoot = None
        if goal is not None:
            whole = goal * self.panels
            shoot = project_read.to_shoot_s(whole, spent, said, 0 if stars else margin)
        left = None if shoot is None else math.ceil(shoot / exposure)
        by_hand = f.key not in self.picked
        return Row(
            f.name, f.key, f.passband, f.band, goal, exposure, binning, spent, said, lost, shoot,
            left, by_hand, start,
        )  # fmt: skip


def _owned(setup: Setup, name: str | None) -> Filter:
    """The filter of this name in the setup, Gear, the project or no filter; LookupError if none."""
    key = answer_key("filter", name)
    project = _keyed(setup, {**setup.saved, **setup.saved_stars, **setup.done})
    found = next((f for f in (*setup.filters, *setup.owned, *project, _NONE) if f.key == key), None)
    if found is None:
        raise LookupError(name)
    return found


def _keyed(setup: Setup, keys: Mapping[str, object]) -> list[Filter]:
    """The filters of `keys`, Gear's order; no filter or gone from Gear: named by the key."""
    known = [f for f in setup.owned if f.key in keys]
    have = {f.key for f in known}
    return known + [_NONE if k == "" else Filter(k, "") for k in keys if k not in have]


def _asked(ctx: _Ctx, rows: Sequence[RowAsk], *, stars: bool = False) -> list[Row]:
    """Proposal rows from the rows the page sent, filters found by name."""
    return [ctx.row(_owned(ctx.setup, a.filter), a.goal_s, a, stars=stars) for a in rows]


def _weights(picked: list[tuple[Filter, str | None]], prefs: config.Preferences) -> list[int]:
    """Each picked filter's hours weight from the Impostazioni, 1 for a slot with no setting."""
    return [1 if w is None else getattr(prefs, w) for _, w in picked]


def _split_rows(ctx: _Ctx, picked: list[tuple[Filter, str | None]]) -> list[Row]:
    """A new project's preset hours split by weight in 30-minute steps; a running one keeps its
    goals, a filter new to it starts without one: the user writes it (#141)."""
    s = ctx.setup
    if not s.saved:
        minutes = split(ctx.prefs.planner_new_min, _weights(picked, ctx.prefs), GOAL_STEP_S // 60)
        return [ctx.row(f, m * 60) for (f, _), m in zip(picked, minutes, strict=True)]
    return [
        ctx.row(f, s.saved[f.key].goal_s, s.saved[f.key]) if f.key in s.saved else ctx.row(f, None)
        for f, _ in picked
    ]


def _with_done(ctx: _Ctx, rows: list[Row]) -> list[Row]:
    """Filters with hours done stay in the rows, their goal to write (tavola v84:925)."""
    have = {r.filter_key for r in rows}
    extra = [f for f in _keyed(ctx.setup, ctx.setup.done) if f.key not in have]
    return rows + [ctx.row(f, None) for f in extra]


def _light(ctx: _Ctx, ask: Ask, picked: list[tuple[Filter, str | None]]) -> list[Row]:
    """Light rows: as sent; else as saved, in the scheme's order; else, hours done and none
    saved, the scheme's filters without goals; else split; filters with hours done always in."""
    s = ctx.setup
    if ask.rows is not None:
        return _asked(ctx, ask.rows)
    if s.saved and ask.scheme is None:
        # the scheme's order, as the proposal (tavola v84:916); the rest in Gear's
        place = {f.key: i for i, (f, _) in enumerate(picked)}
        saved = sorted(_keyed(s, s.saved), key=lambda f: place.get(f.key, len(place)))
        return _with_done(ctx, [ctx.row(f, s.saved[f.key].goal_s, s.saved[f.key]) for f in saved])
    if s.done and not s.saved:
        return _with_done(ctx, [ctx.row(f, None) for f, _ in picked])
    return _with_done(ctx, _split_rows(ctx, picked))


def _star_rows(ctx: _Ctx, ask: Ask) -> list[Row]:
    """Star rows: as sent, else as saved, else preset frames x star exposure on the star filters;
    none when stars are off."""
    s = ctx.setup
    if ask.star_rows is not None:
        return _asked(ctx, ask.star_rows, stars=True)
    if ask.stars is False or (ask.stars is None and not s.saved_stars):
        return []
    if s.saved_stars:
        return [ctx.row(f, s.saved_stars[f.key].goal_s, s.saved_stars[f.key], stars=True)
                for f in _keyed(s, s.saved_stars)]  # fmt: skip
    exposure = ctx.prefs.planner_stars_s
    start = Saved(None, exposure, s.starts.get("broad"))
    goal = ctx.prefs.planner_stars_frames * exposure
    project = [f for f in (*s.filters, *s.owned) if f.key in s.saved]
    return [ctx.row(f, goal, start, stars=True) for f in star_filters(s.mono, s.filters, project)]


def _stars(ctx: _Ctx, ask: Ask) -> list[Row]:
    """Out of the scheme by nature: never "aggiunto a mano"."""
    return [replace(r, added_by_hand=False) for r in _star_rows(ctx, ask)]


def _scheme_of(setup: Setup, ask: Ask, type_code: str | None) -> Scheme:
    """The scheme asked, else the one whose filters are the saved rows', else the suggested one."""
    if ask.scheme is not None:
        return ask.scheme
    keys = set(setup.saved)
    for s in _order(type_code, setup.mono):
        if keys and {f.key for f, _ in pick(s, setup.filters)} == keys:
            return s
    return suggested(type_code, setup.mono, setup.filters)


def _nights(months: Sequence[int] | None, left_s: float) -> tuple[SkyKind, int | None, int | None]:
    """(sky kind, nights to finish, best month 1-12) from visible seconds per month and seconds
    left; nights counted at the best month's."""
    if not months:
        return "unknown", None, None
    best = max(months)
    if best <= 0:
        return "not_rising", None, None
    return "known", math.ceil(left_s / best), months.index(best) + 1


def _reason(setup: Setup, rows: list[Row], total: float | None) -> Reason | None:
    """Why the proposal cannot be saved (trial setup, no goal, no hours), None if it can."""
    if setup.trial:
        return "trial"
    if total is None:
        return "no_goal" if any(r.done_s for r in rows) else "no_hours"
    return None


def propose(setup: Setup, type_code: str | None, ask: Ask, prefs: config.Preferences) -> Proposal:
    """Crea's proposal for a setup and object type: scheme, light and star rows, hours, nights."""
    scheme = _scheme_of(setup, ask, type_code)
    picked = pick(scheme, setup.filters)
    ctx = _Ctx(setup, prefs, ask.panels, frozenset(f.key for f, _ in picked))
    rows = _light(ctx, ask, picked)
    goals = [(r.goal_s * ask.panels, r.done_s) for r in rows if r.goal_s is not None]
    total = sum(goal for goal, _ in goals) if goals else None
    left = sum(max(0.0, goal - done) for goal, done in goals)
    shoot = sum(r.to_shoot_s for r in rows if r.to_shoot_s is not None)
    sky, nights, best = _nights(setup.months, shoot)
    star_rows = _stars(ctx, ask)
    stars = bool(star_rows) or ask.stars is True
    have = {r.filter_key for r in rows}
    reason = _reason(setup, rows, total)
    return Proposal(
        schemes=[(s, offered(s, setup.filters)) for s in _order(type_code, setup.mono)],
        scheme=scheme, rows=rows, stars=stars, star_rows=star_rows,
        stars_missing=missing_rgb(setup.filters) if stars and not star_rows else [],
        addable=[f for f in setup.filters if f.key not in have],
        others=[f for f in setup.owned
                if f.key not in have and f not in setup.filters],  # fmt: skip
        total_s=total, done_s=sum(r.done_s for r in rows),
        provisional_s=sum(r.provisional_s for r in rows), left_s=left, to_shoot_s=shoot,
        nights=nights, best_month=best, sky=sky, reason=reason, can_save=reason is None,
    )  # fmt: skip


# A rig's camera name and type.
_RIG = """
SELECT c.name, c.camera_type FROM rigs AS g LEFT JOIN instruments AS c ON c.id = g.camera_id
WHERE g.id = ?
"""
# A rig's filters, name and passband, in their position on the rig.
_RIG_FILTERS = """
SELECT f.name, f.passband FROM rig_parts AS p JOIN filters AS f ON f.id = p.piece_id
WHERE p.kind = 'filter' AND p.rig_id = ? ORDER BY p.position
"""
# Broad glass a colour camera never shoots as a filter of its own (`frame_filter.on_colour`).
_GLASS = frozenset({Passband.L, Passband.R, Passband.G, Passband.B})
# Gear's "No filter" is no owned filter (inventory.py): filter null names it
_OWNED = "SELECT name, passband FROM filters WHERE is_none = 0 ORDER BY id"
# The project of an object and rig, with what `project_read.panels_of` counts its panels from.
_PROJECT = """
SELECT id, priority, cols, "rows", ra_deg FROM projects WHERE catalog_slug = ? AND rig_key = ?
"""
# A mosaic's panels read as their mean (V9): Crea writes them equal.
_SAVED = """
SELECT role, filter_key, AVG(goal_s), MAX(exposure_s), MAX(binning)
FROM project_goals WHERE project_id = ? GROUP BY role, filter_key
"""
# A rig with frames and no project (`project_offers`): the hours its project would start from
_FOUND_DONE = (
    "SELECT filter_key, integration_s FROM project_offer_hours"
    " WHERE catalog_slug = ? AND rig_key = ?"
)
# and the panels of the grid its frames hold (`project_offers.mosaic_framing`)
_FOUND_PANELS = 'SELECT cols * "rows" FROM project_offers WHERE catalog_slug = ? AND rig_key = ?'


@dataclass(frozen=True, slots=True)
class RigFilters:
    """A rig's camera, whether it is mono, and its filters."""

    camera: str | None
    mono: bool | None
    filters: list[Filter]


def rig_filters(conn: sqlite3.Connection, rig_id: int) -> RigFilters | None:
    """None: no such rig."""
    row = conn.execute(_RIG, (rig_id,)).fetchone()
    if row is None:
        return None
    kind = unfiltered.camera_type(conn, row[0], row[1])
    mono = None if kind is None else kind == "mono"
    filters = [Filter(*r) for r in conn.execute(_RIG_FILTERS, (rig_id,))]
    if mono is False:  # L, R, G or B in the wheel: a colour frame through them is the matrix
        filters = [f for f in filters if f.passband not in _GLASS]
    return RigFilters(row[0], mono, filters)


def owned(conn: sqlite3.Connection) -> list[Filter]:
    """Every filter of Gear but "No filter", in creation order."""
    return [Filter(*r) for r in conn.execute(_OWNED)]


def trial_filters(mono: bool) -> list[Filter]:
    """The trial setup has no wheel: the bands its schemes ask, named by passband."""
    bands = (
        (Passband.L, Passband.R, Passband.G, Passband.B, Passband.HA, Passband.OIII, Passband.SII)
        if mono
        else (Passband.NO_FILTER, Passband.DUO_HAOIII)
    )
    return [Filter(str(p), str(p)) for p in bands]


@dataclass(frozen=True, slots=True)
class Project:
    """The saved project of an object and rig: priority, saved rows, seconds done, panels."""

    id: int
    priority: Priority
    saved: dict[str, Saved]
    saved_stars: dict[str, Saved]
    done: dict[str, float]
    provisional: dict[str, float]
    not_found: dict[str, float]
    panels: int


def project_of(conn: sqlite3.Connection, slug: str, rig_key: str) -> Project | None:
    """The project of this object and rig with saved rows and seconds done per filter, or None."""
    row = conn.execute(_PROJECT, (slug, rig_key)).fetchone()
    if row is None:
        return None
    saved: dict[str, dict[str, Saved]] = {"light": {}, "stars": {}}
    for role, key, *numbers in conn.execute(_SAVED, (row[0],)):
        saved[role][key] = Saved(*numbers)
    done = project_read.done_by_filter(conn, row["id"])
    said, lost = (project_read.announced_by_filter(conn, row["id"], s) for s in Hours)
    return Project(
        row["id"], row["priority"], saved["light"], saved["stars"], done, said, lost,
        project_read.panels_of(row),
    )  # fmt: skip


def found_done(conn: sqlite3.Connection, slug: str, rig_key: str) -> dict[str, float]:
    """Hours per filter of the archive's frames with this rig and no project."""
    return {k: float(s) for k, s in conn.execute(_FOUND_DONE, (slug, rig_key))}


def found_panels(conn: sqlite3.Connection, slug: str, rig_key: str) -> int:
    """1 without frames or without a grid (the schema's 1 x 1)."""
    row = conn.execute(_FOUND_PANELS, (slug, rig_key)).fetchone()
    return 1 if row is None else row[0]
