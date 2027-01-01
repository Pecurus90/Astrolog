"""The two answers of a night plan from the same saved blocks: the page's whole view, and the
plugin's plan (notte-col-plugin.md par. 6: one answer, no gain, offset, dither or versions)."""

import datetime as dt
import math
from collections.abc import Mapping, Sequence
from dataclasses import asdict, replace
from enum import StrEnum

import numpy as np

from ..clock import iso_z, parse_iso
from ..db import config
from ..units import ARCMIN_PER_DEG
from ..vocab.filters import MoonBand
from . import (
    guide_limit,
    night_block,
    night_compose,
    night_flats,
    night_timeline,
    research_events,
    research_exposure,
    research_visits,
    research_words,
)
from .night_frame import Edge
from .night_plan import ROUND_FRAMES, Night, NightKind, Saved
from .night_setup import SEASON_TEMPS
from .night_sky import Candidate, Lack, LeftOut, Line
from .night_view import Planned, at, block_view, planned, proposals, weather

# How full the brightest pixel of a series' star is wanted, per cent of the ceiling.
PEAK_PCT = 45  # [M]
# Frames of the longest exposure N.I.N.A. may take to measure the right one.
TRIALS = 4  # [U AstroLog plugin, "Calculate exposure time"]
# A trial's plate solve, seconds: N.I.N.A. finds the star by it.
SOLVE_S = 15  # [T]
# The seconds of a step nobody wrote nor measured, before a series.
USUAL_S = {"slew_s": 180, "focus_s": 300, "download_s": 5}  # [D trial_plan.py: over real nights]
# A series longer than this may drift: the plugin centres it again past a part of the field.
RECENTRE_AFTER = dt.timedelta(hours=2)  # [D the plugin's ADR-002, choice 3]
# That part of the field's short side, and the arcminutes the plugin takes.
_DRIFT_SHARE, _DRIFT_ARCMIN = 0.05, (1, 10)  # [T] far over a guided night's; [D ACCORDO R3]
# The plugin wants `preparazione` before `inizio`, also with no time written for the change.
_A_SECOND = dt.timedelta(seconds=1)

# A setup without wheel, a profile with one: no sky flats, sequence still made (Issue #163).
WHEEL_MISMATCH = (
    "Il setup scelto in AstroLog non ha ruota portafiltri, N.I.N.A. sì:"  # glifo-ok
    " scegli il setup giusto e rigenera."
)


def _first_shot(n: Night, blocks: Sequence[Planned]) -> dt.datetime | None:
    """Start slides when nothing is up at it (notte-col-plugin.md par. 5, D5): to the first
    block, less its change and the start's steps; never before the night's start."""
    f = n.sky.frame
    if f.start is None:
        return None
    if not blocks:
        return f.start.at
    lead = dt.timedelta(seconds=n.timing.start_s)
    return max(f.start.at, min(p.block.start - _before(n, p) for p in blocks) - lead)


def _edge(n: Night, edge: Edge | None, slid: dt.datetime | None) -> dict | None:
    """One end of the night: the event asked, the one used (a descent says so), the instant."""
    if edge is None:
        return None
    return {
        "asked": edge.asked.value,
        "event": None if edge.event is None else edge.event.value,
        "offset_min": edge.offset_min,
        "at": at(n, slid or edge.at),
        "flat_cut": edge.flat_cut,
    }


def _plugin_edge(edge: Edge | None, slid: dt.datetime | None) -> dict | None:
    """One end of the night for the plugin: UTC instant, event used, offset."""
    if edge is None:
        return None
    return {
        "ora_utc": iso_z(slid or edge.at),
        "evento": None if edge.event is None else edge.event.value,
        "scarto_min": edge.offset_min,
    }


def _filters_used(blocks: Sequence[Planned]) -> int:
    """Distinct filters the night shoots: one set of flats each."""
    return len({ln.filter_key for p in blocks for x in p.bands for ln, _ in x.rows})


def page(n: Night, saved: Saved, has_wheel: bool, plans: bool = True) -> dict:
    """Everything the page shows; the page writes the words. With nothing to plan (no setup or
    no open project) no times are missing: nobody asks for them."""
    blocks, dropped = planned(n, saved)
    offered = proposals(n, blocks)
    colour = {x["project_id"]: x["colour"] for x in offered}
    shared = shared_view(n, saved, blocks, bool(offered))
    return {
        **shared,
        "missing_times": shared["missing_times"] if plans else [],
        "blocks": [
            {
                **block_view(n, p, blocks, has_wheel, colour.get(p.block.project_id, 0)),
                "altitude": night_timeline.altitude(n, p),
            }
            for p in blocks
        ],
        "proposals": offered,
        "rounds_min": ROUND_FRAMES[0],
        "rounds_max": ROUND_FRAMES[-1],
        "dropped": len(dropped),
        "left_out": [asdict(x) for x in _left_out(n, blocks, has_wheel)],
        "idle": None if offered or (why := _idle(n)) is None else why.name.lower(),
    }


def shared_view(n: Night, saved: Saved, blocks: Sequence[Planned], offered: bool) -> dict:
    """What the Deep sky and the Ricerca page share: the night's ends, the timeline, the totals
    and the plan's stamps; `offered`: somebody to compose with."""
    f = n.sky.frame
    tot = night_block.totals(
        [p.block for p in blocks], n.sky, n.timing, n.setup, _filters_used(blocks)
    )
    changed_after = bool(saved.requested_at) and saved.changed_at > (saved.requested_at or "")
    first = _first_shot(n, blocks)
    return {
        "night": f.day,
        "start": _edge(n, f.start, first),
        "end": _edge(n, f.end, None),
        "dark_returns": f.dark_returns,
        **_timeline(n, blocks, first),
        "has_dark": tot.dark_s > 0,
        "can_compose": tot.dark_s > 0 and offered,
        **weather(n),
        "totals": asdict(tot),
        "missing_times": list(n.timing.missing),
        "revertible": saved.before is not None,
        "changed_at": saved.changed_at if saved.blocks or saved.before else None,
        "requested_at": at(n, parse_iso(saved.requested_at)),
        "changed_after_request": changed_after,
    }


def _timeline(n: Night, blocks: Sequence[Planned], first: dt.datetime | None) -> dict:
    """Axis, sky bands, Moon and the night's parts; without a night to draw, none."""
    span = night_timeline.axis(n)
    if span is None:
        return {"axis": None, "sky_bands": [], "moon": None, "shooting": [], "parts": []}
    return {
        "axis": {"start": at(n, span[0]), "end": at(n, span[1])},
        "sky_bands": night_timeline.sky_bands(n, span),
        "moon": night_timeline.moon_view(n, span),
        "shooting": night_timeline.shooting(n, config.moon_rule(n.rules.prefs)),
        "parts": night_timeline.parts(n, blocks, first, _filters_used(blocks)),
    }


def _season_temp(n: Night) -> float | None:
    """The setup's camera temperature for the season of the evening's date; south of the
    equator the seasons swap. None: not written, the profile's."""
    # Meteorological seasons, whole months from December (ADR 0024, NOAA): index = month // 3 % 4.
    month = int(n.sky.frame.day[5:7])
    if n.site.latitude < 0:
        month += 6
    return getattr(n.setup, SEASON_TEMPS[month // 3 % 4])


def confirm_places(places: Sequence[tuple[int, str]]) -> str:
    """The warning for wheel places whose filter waits for the user: with the name, because
    N.I.N.A. numbers its positions from 0."""
    which = ", ".join(f"{n} ({name})" for n, name in places)
    return (
        f"Ruota: conferma in Attrezzatura {'il posto' if len(places) == 1 else 'i posti'} {which}."
    )


def cooling_unknown(camera: str | None) -> str:
    """The warning for a camera nobody says cools: the plan leaves it warm."""
    return (
        f"Non so se {camera or 'la camera del setup'} raffredda: il piano non la raffredda."
        " Scrivilo in Attrezzatura."
    )


def _camera(n: Night, cooled: bool | None) -> dict | None:
    """Cooling for the night: null for a camera not known to cool; a null field is the
    profile's. The temperature is the setup's for the night's season (44.4.4)."""
    if not cooled:
        return None
    s = n.setup
    return {
        "temperatura_c": _season_temp(n),
        "raffreddamento_min": None if s.cool_s is None else math.ceil(s.cool_s / 60),
        "riscaldamento_min": None if s.warm_s is None else math.ceil(s.warm_s / 60),
    }


def _guide_limit(n: Night) -> dict | None:
    """The guide RMS that stops a frame; null: the setup's nights do not say it yet."""
    rms = n.setup.guide_limit_arcsec
    return None if rms is None else {"rms_arcsec": rms, "punti_minimi": guide_limit.MIN_POINTS}


def plugin(  # noqa: PLR0913
    n: Night,
    saved: Saved,
    notes: list[str],
    wheel: Mapping[str, str] | None,
    has_wheel: bool,
    cooled: bool | None = None,
) -> dict:
    """The plan the plugin reads (par. 6): bands always, at least one row each; a block starts
    with its change. No wheel: rows unfiltered. `wheel`: `frame_filter.wheel_names`, or None."""
    blocks, dropped = planned(n, saved)
    blocks = [on_wheel(p, wheel or {}) for p in blocks]
    f = n.sky.frame
    change = dt.timedelta(seconds=n.timing.change_s)
    out_blocks = [_plugin_block(n, p, change, has_wheel) for p in blocks]
    for i, p in enumerate(blocks):
        if p.cand.series:
            out_blocks[i] |= _measured(n, p, blocks[i - 1].block.end if i else None)
    pairs = zip(blocks, out_blocks, strict=True)
    out_blocks = [x for p, b in pairs for x in _in_parts(n, p, b, change)]
    filters = list(wheel.values()) if has_wheel and wheel is not None else None
    research = n.kind == NightKind.RESEARCH
    left = [] if research else _left_out(n, blocks, has_wheel)
    # Ricerca, a night without start and dropped blocks have their own word
    unsaid = not research and f.start is not None and not (blocks or dropped)
    warnings = [
        *notes,
        *_warnings(n, blocks, dropped, filters),
        *(_empty_why(n) if unsaid else []),
        *(research_words.warnings(n, blocks, dropped) if research and f.start else []),
        *(_LACKS[x.kind].format(x.name) for x in left),
        *_mosaic_warnings(blocks),
        *_star_warnings(n, blocks),
        *(_flat_warnings(n) if blocks else []),  # nothing shot: no flats to speak of
    ]
    start = _first_shot(n, blocks)
    return {
        "notte": {
            "tipo": n.kind,
            "night_id": f.day,
            "avvio": _plugin_edge(f.start, start),
            "fine": _plugin_edge(f.end, None),
            "camera": _camera(n, cooled),
            "limite_guida": _guide_limit(n),
        },
        "blocchi": out_blocks,
        "flat": bool(n.setup.flat_on),
        "flat_cielo": _flat_sky(n, blocks, has_wheel),
        "avvisi": warnings,
    }


def on_wheel(p: Planned, wheel: Mapping[str, str]) -> Planned:
    """The block with each filter called as the profile's wheel calls it, character by character
    (the plugin compares exactly); one the wheel lacks keeps its own name."""
    bands = []
    for x in p.bands:
        rows = (
            (replace(ln, filter_name=wheel.get(ln.filter_key, ln.filter_name)), k)
            for ln, k in x.rows
        )
        bands.append(replace(x, rows=tuple(rows)))
    return replace(p, bands=bands)


def _flat_sky(n: Night, blocks: Sequence[Planned], has_wheel: bool) -> dict | None:
    """Dawn sky flats (par. 6): each filter and binning of the night once, broad first, as many
    as the setup's minutes per filter fit before sunrise, at least one. No wheel: by binning."""
    f = n.sky.frame.flats
    if f is None or f.miss is not None or f.start is None or f.end is None:
        return None
    lines = sorted(
        {ln for p in blocks for x in p.bands for ln, _ in x.rows},
        key=lambda ln: (ln.band != MoonBand.BROAD, ln.shown, ln.binning, ln.filter_key),
    )
    series: list[dict] = []
    for ln in lines:
        entry = {"binning": ln.binning}
        if has_wheel and ln.filter_key:
            entry = {"filtro": ln.filter_name or ln.filter_key, **entry}
        if entry not in series:
            series.append(entry)
    if not series:
        return None
    each = n.setup.flat_s
    if each:
        fit = int((f.end - f.start).total_seconds() // each)
        series = series[: max(1, fit)]
    return {
        "sole_deg": f.sun_deg,
        "altezza_deg": night_flats.ALTITUDE_DEG,
        "azimut_deg": f.azimuth_deg,
        "serie": series,
    }


def _degrees(x: float) -> str:
    """-10, -7,5: the Italian decimal comma."""
    return f"{x:g}°".replace(".", ",")  # glifo-ok: degree sign


def _flat_warnings(n: Night) -> list[str]:
    """The end moved up for the sky flats, or why there are none tonight."""
    f, end = n.sky.frame.flats, n.sky.frame.end
    if f is None or end is None:
        return []
    deg = _degrees(f.sun_deg)
    if f.miss is None:
        return [f"Fine anticipata: flat al cielo, Sole a {deg}."] if end.flat_cut else []
    why = {
        night_flats.FlatMiss.NEVER_BELOW: f"Sole mai sotto {deg}",
        night_flats.FlatMiss.NEVER_ABOVE: f"Sole mai sopra {deg}",
        night_flats.FlatMiss.BEFORE_START: f"Sole a {deg} prima dell'avvio",
        night_flats.FlatMiss.COVERED: "il cielo opposto al Sole sta dietro gli ostacoli del sito",
    }[f.miss]
    return [f"Niente flat al cielo: {why}."]


def _plugin_block(n: Night, p: Planned, change: dt.timedelta, has_wheel: bool) -> dict:
    """One block for N.I.N.A.: name, centre, start (its change included), end, bands."""
    # a series' change is before `inizio`
    start = p.block.start - (dt.timedelta() if p.cand.series else change)
    bands = []
    for i, x in enumerate(p.bands):
        bands.append(
            {
                "inizio": at(n, start if i == 0 else x.start),
                "fine": at(n, x.end),
                "righe": _plugin_rows(x.rows, has_wheel),
            }
        )
    e, m = p.cand.event, p.cand.moving
    own: dict = {}
    if e is not None:
        own = {"guida": True, "flip": e.flip}  # [C AAVSO Guide 2022 3.1]
    if p.cand.visit is not None:
        exposure_s = p.cand.lines[0].exposure_s  # the user's, when changed by hand
        own = {"guida": research_visits.guided(p.cand.visit, exposure_s), "flip": False}
    if (
        p.cand.campaign is not None or p.cand.supernova is not None
    ):  # its few frames need the guide only when they are long
        series = p.cand.campaign is not None and p.cand.campaign.series
        longest = max(ln.exposure_s for ln in p.cand.lines)
        long = series or longest > research_exposure.START_S
        own = {"guida": long, "flip": False}
    if m is not None:
        # in the file's pixels: NEOCP Helper counts those, two by two when binned
        streak = max(1, m.streak_px // p.cand.lines[0].binning)
        own = {"guida": True, "flip": False, "sorgente": m.source, "strisciata_max_px": streak}
        if m.dither_every:
            own["dither"] = True
            for row in (row for band in bands for row in band["righe"]):
                row["pose_per_giro"] = m.dither_every
    return {
        "tipo": p.block.kind,
        "progetto_id": None if own else p.block.project_id,
        **own,
        "nome": p.cand.name,
        "ra_deg": p.cand.ra_deg,
        "dec_deg": p.cand.dec_deg,
        "inizio": at(n, start),
        "fine": at(n, p.block.end),
        "fasce": bands,
    }


def _in_parts(n: Night, p: Planned, whole: dict, change: dt.timedelta) -> list[dict]:
    """A fast object's block as so many in a row, each with its change: N.I.N.A. asks where it is
    and centres it again. Any other stays one."""
    parts = 1 if p.cand.moving is None else p.cand.moving.parts
    if parts == 1:
        return [whole]
    start = p.block.start - change
    each = dt.timedelta(seconds=int((p.block.end - start).total_seconds()) // parts)
    out = []
    for k in range(parts):
        span = {"inizio": at(n, start + k * each), "fine": at(n, start + (k + 1) * each)}
        out.append({**whole, **span, "fasce": [{**x, **span} for x in whole["fasce"]]})
    return out


def _exposure_most(p: Planned) -> int:
    """Seconds a series' measured exposure must stay under, always over the plan's own."""
    e, free = p.cand.event, p.cand.free
    if e is not None:
        seconds = research_events.series_seconds(e, p.block.kind)
        most = research_exposure.longest_exposure(seconds)
    else:
        assert free is not None  # a series has its hour, or any it is up
        most = free.most_s
    return max(int(most), int(p.bands[0].rows[0][0].exposure_s) + 1)


def _before(n: Night, p: Planned) -> dt.timedelta:
    """What comes before a block: its change; for a series the trials of its exposure too, each
    solved and downloaded, and a time nobody wrote takes its usual seconds."""
    s = n.setup
    if not p.cand.series:
        return dt.timedelta(seconds=n.timing.change_s)
    steps = (x if x is not None else USUAL_S[k] for k, x in (
        ("slew_s", s.slew_s), ("focus_s", s.focus_s)))  # fmt: skip
    download = USUAL_S["download_s"] if s.download_s is None else s.download_s
    trial = _exposure_most(p) + download + SOLVE_S
    return dt.timedelta(seconds=math.ceil(sum(steps) + TRIALS * trial))


def _measured(n: Night, p: Planned, free_from: dt.datetime | None) -> dict:
    """A series' own fields: from when N.I.N.A. points and measures, never before the last block
    ends, the setup is ready, or a flip's zone it must stay clear of is over."""
    change = dt.timedelta(seconds=n.timing.change_s)
    if free_from is None:
        edges = night_compose.bounds(n.sky, n.timing)
        assert edges is not None  # the night has a block
        free_from = n.sky.at(edges[0]) - change
    wanted = p.block.start - _before(n, p)
    e, zone = p.cand.event, night_block.flip_zone(n.setup, p.cand.transit)
    if e is not None and not e.flip and zone is not None and zone[1] < p.block.start:
        # whole second after it: no fractions in the plugin's hours
        free_from = max(free_from, zone[1].replace(microsecond=0) + _A_SECOND)
    return {
        "preparazione": at(n, min(max(wanted, free_from), p.block.start - _A_SECOND)),
        "posa_max_s": _exposure_most(p),
        "picco_pct": PEAK_PCT,
        "sfocare": p.cand.defocus,
        **_recentre(n, p),
    }


def _recentre(n: Night, p: Planned) -> dict:
    """How far a long series may drift before it is centred again; nothing for a short one, or
    while the setup's field is not known."""
    if n.field_deg is None or p.block.end - p.block.start <= RECENTRE_AFTER:
        return {}
    least, most = _DRIFT_ARCMIN
    drift = round(min(n.field_deg) * ARCMIN_PER_DEG * _DRIFT_SHARE)
    return {"ricentro_arcmin": min(most, max(least, drift))}


def _plugin_rows(rows: Sequence[tuple[Line, int]], has_wheel: bool) -> list[dict]:
    """A band's rows; without a wheel the same exposure and binning are one row, its frames summed:
    N.I.N.A. shoots them all through the filter it has."""
    out: list[dict] = []
    for ln, k in rows:
        row = _plugin_row(ln, k, has_wheel)
        same = (r for r in out if (r["posa_s"], r["binning"]) == (row["posa_s"], row["binning"]))
        twin = None if has_wheel else next(same, None)
        if twin is None:
            out.append(row)
        else:
            twin["pose_per_giro"] += k
    return out


def _plugin_row(ln: Line, frames: int, has_wheel: bool) -> dict:
    """A row: `filtro` only on a setup with a wheel (par. 6)."""
    row = {"posa_s": ln.exposure_s, "binning": ln.binning, "pose_per_giro": frames}
    if has_wheel and ln.filter_key:
        row["filtro"] = ln.filter_name or ln.filter_key
    return row


class Empty(StrEnum):
    """Why a deep-sky plan has no blocks, the sentence the plugin shows (par. 6 `avvisi`)."""

    NO_DARK = "Nessun buio stanotte: niente piano."
    NONE_HIGH = "Nessun progetto alto più di {} gradi stanotte."  # glifo-ok
    COVERED = "Nessun progetto fuori dagli ostacoli del sito stanotte."
    NO_HOURS = "Niente piano: nessun progetto ha ore da riprendere."
    EMPTIED = (
        "Il piano di stanotte è vuoto: in AstroLog premi Rifai il piano,"  # glifo-ok
        " poi rigenera la sequenza."
    )
    MOON = (
        "Niente piano: stanotte la Luna è troppo vicina ai progetti"  # glifo-ok
        " per i loro filtri."
    )
    NO_ROOM = (
        "Niente piano: tolti avvio e puntamento, stanotte non resta abbastanza tempo"
        " per nessun progetto."
    )
    TOO_SHORT = "Niente piano: stanotte nessun progetto raggiunge la durata minima sopra l'altezza."


def _dark(n: Night) -> np.ndarray:
    """Per instant of the night's grid: the Sun leaves it dark."""
    return np.array([k.value == "dark" for k in n.sky.sky])


def _idle(n: Night) -> Empty | None:
    """Why no project is proposed, for the page and the plugin: the last word is too little time.
    None when the projects left out already say theirs."""
    if not n.candidates:
        return None if n.left_out else Empty.NO_HOURS
    dark = _dark(n)
    if not dark.any():
        return Empty.NO_DARK
    if any((c.up & dark).any() for c in n.candidates):
        return Empty.TOO_SHORT
    return (
        Empty.COVERED if any(_hidden(c, dark, n.prefs) for c in n.candidates) else Empty.NONE_HIGH
    )


def _hidden(c: Candidate, dark: np.ndarray, prefs: config.Preferences) -> bool:
    """High enough in the dark, yet behind the site's edges."""
    return c.alt is not None and bool(((c.alt > prefs.planner_alt_deg) & dark).any())


def _empty_why(n: Night) -> list[str]:
    """The main reason a night with a start has no blocks, one sentence at most."""
    if night_compose.fill(n.sky, n.candidates, [], n.rules):
        return [Empty.EMPTIED]  # the rules would place something: taken out by hand
    why = _idle(n)
    if why == Empty.TOO_SHORT:
        dark = _dark(n)
        moonless = [replace(c, allowed=c.allowed | (c.up & dark)[:, None]) for c in n.candidates]
        if night_compose.fill(n.sky, moonless, [], n.rules):
            why = Empty.MOON
        elif proposals(n, []):  # up long enough: the start and the slew eat it
            why = Empty.NO_ROOM
    return [] if why is None else [why.format(n.prefs.planner_alt_deg)]


# The plugin shows these as N.I.N.A. warnings: ready Italian sentences, the only words the
# backend writes, because the plugin is not a page of the app.
def _warnings(
    n: Night, blocks: Sequence[Planned], dropped: Sequence, profile_filters: Sequence[str] | None
) -> list[str]:
    """What the user should know before generating: no dark, descents, missing times, dropped
    blocks, filters the profile's wheel lacks."""
    f = n.sky.frame
    out = []
    if f.start is None:
        out.append(Empty.NO_DARK)
        return out
    for edge, word in ((f.start, "avvio"), (f.end, "fine")):
        if edge is not None and edge.event != edge.asked:
            out.append(f"L'evento di {word} non c'e' stanotte: si usa il successivo.")
    if n.timing.missing:
        out.append("Mancano dei tempi del setup in Impostazioni: nel piano valgono zero.")
    if dropped and n.kind == NightKind.DEEPSKY:
        out.append(
            f"Blocchi tolti: {len(dropped)}, progetto finito, senza ore da riprendere"
            " o oltre la fine della notte."
        )
    if profile_filters is not None:
        have = set(profile_filters)
        for name in sorted(
            {
                ln.filter_name or ln.filter_key
                for p in blocks
                for x in p.bands
                for ln, _ in x.rows
                if ln.filter_key and ln.filter_name not in have
            }
        ):
            out.append(f"Il filtro {name} del piano non e' nella ruota del profilo di N.I.N.A.")
    return out


# What the plan says of a project it leaves out or shoots as it can.
_LACKS = {
    Lack.NO_GOAL: "{} è fuori dal piano: mancano le ore dell'obiettivo.",  # glifo-ok
    Lack.NO_FRAMING: "{} è fuori dal piano: manca l'inquadratura.",  # glifo-ok
    Lack.NO_FILTER: "{}: una riga senza filtro su un setup con ruota, N.I.N.A. userà"  # glifo-ok
    " il filtro montato.",
}


def _left_out(n: Night, blocks: Sequence[Planned], has_wheel: bool) -> list[LeftOut]:
    """One word per project: those no night can plan, then the planned ones that shoot a row
    without a filter on a setup with a wheel."""
    bare = {
        p.block.project_id: p.cand.name
        for p in blocks
        if has_wheel and any(not ln.filter_key for x in p.bands for ln, _ in x.rows)
    }
    return [*n.left_out, *(LeftOut(k, name, Lack.NO_FILTER) for k, name in bare.items())]


# A setup's missing datum with its article, and "write it" agreeing with it.
# Pairs, not a dict literal: the doubles' check reads one as the quantity computed again.
_GAPS: dict[str | None, tuple[str, str]] = dict(
    (
        ("pixel_size_um", ("il pixel di {}", "Scrivilo")),
        ("width_px", ("la risoluzione di {}", "Scrivila")),
        ("height_px", ("la risoluzione di {}", "Scrivila")),
        ("focal_mm", ("la focale del setup", "Scrivila")),
        ("camera", ("la camera del setup", "Scrivila")),
    )
)


def _mosaic_warnings(blocks: Sequence[Planned]) -> list[str]:
    """Planned mosaics shot as one field because the setup's own is not known, and what to write."""
    out = set()
    for p in blocks:
        gap = p.cand.field_gap
        if gap is not None:
            what, write = _GAPS.get(gap.missing, ("una misura del campo", "Scrivila"))
            out.add(
                f"Mosaico di {p.cand.name} pianificato come campo unico: manca"
                f" {what.format(gap.camera)}. {write} in Attrezzatura."
            )
    return sorted(out)


def _star_warnings(n: Night, blocks: Sequence[Planned]) -> list[str]:
    """Planned projects that ask for stars and got no star block: no free twilight (D4)."""
    if n.sky.frame.start is None:
        return []
    kinds: dict[int, set[str]] = {}
    for p in blocks:
        kinds.setdefault(p.block.project_id, set()).add(p.block.kind)
    names = {c.name for c in n.candidates if c.stars and kinds.get(c.project_id) == {"oggetto"}}
    return [
        f"Le stelle di {x} non sono nel piano: niente posto nel crepuscolo." for x in sorted(names)
    ]
