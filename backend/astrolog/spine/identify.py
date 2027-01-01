"""The `identify` stage: cross-checks the header's name against the measured sky, and links.
A learned rule names only where the sky is silent; a user's correction applies even where it speaks.
"""

import datetime as dt
import logging
import math
import sqlite3
from collections.abc import Iterator
from dataclasses import asdict, replace
from functools import partial
from typing import Any

from ..catalog import NamedEntry, lookup
from ..clock import now_iso
from ..db.transaction import transaction
from ..ephemeris import in_field, minor
from ..events import Event, receipt
from ..selection import rewrite as selection_rewrite
from ..site_of import home_site
from ..units import angular_separation_deg
from ..vocab.bodies import added_of_slug, minor_named, minor_slug
from ..vocab.header_value import normalize_header_value
from ..vocab.moving import designation_of, is_moving_designation
from ..vocab.object_label import clean_object_name, without_panel
from . import (
    added_objects,
    archive_criteria,
    body_names,
    gear_usage,
    identify_bodies,
    object_answer,
    object_candidates,
    previews,
    unnamed,
)
from . import declarations as decl
from . import identify_decide as rule
from . import identify_geometry as geometry
from . import identify_link as link
from . import identify_score as score
from . import identify_store as store
from .identify_bodies import InField, MinorPointed
from .identify_decide import Branch, Decision, IdentifyReason, IdentityConfidence, IdentityMethod
from .identify_score import Candidate
from .object_answer import TargetKind
from .stage_run import frame_safely, watched
from .stages import StageName, StageStatus, ready, set_status

log = logging.getLogger(__name__)

# What the identify stage counts in its done event.
COUNTS = ("linked", "new_objects", "review", "waiting", "name_taken", "swept", "errors")
# How many sky candidates a frame lists.
CANDIDATES_LIMIT = 6  # [P docs/domini/spina-identify.md]
# module level: mutmut upper-cases a row key in a function, and `sqlite3.Row` ignores case

_OBJECT_RAW = "object_raw"  # Frame row key of the object name as the header writes it.
_FINGERPRINT = "fingerprint"  # Frame row key of its fingerprint, the key answers are kept on.
_FOUND_KEY = "found_key"  # Frame row key of the key the object was found under.
# Row key of the object read from the file's name.
_FILE_OBJECT = "file_object"
# Warning text when the user's word points to a catalog slug that does not exist; read by nobody.
_NO_SLUG = "identify: la parola dell'utente punta a uno slug che non c'e'"
_TO = "a"  # Extra key of the `_NO_SLUG` warning: the missing slug.


def candidates(
    conn: sqlite3.Connection, wcs: dict[str, Any], limit: int | None = CANDIDATES_LIMIT
) -> list[Candidate]:
    """Catalog entries competing for this frame, best first, each with `score` and `in_frame`."""
    if wcs.get("ra_deg") is None or wcs.get("dec_deg") is None:
        return []

    fov = geometry.frame_radius_deg(wcs)
    found = lookup.in_cone(conn, wcs["ra_deg"], wcs["dec_deg"], geometry.search_radius_deg(fov))

    running = []
    for entry in found:
        size = entry.size_major_arcmin
        if not geometry.overlaps_frame(entry.sep_deg, size, fov):
            continue
        running.append(
            Candidate(
                **asdict(entry),
                score=score.score_candidate(entry, fov),
                in_frame=geometry.in_frame(wcs, entry.ra_deg, entry.dec_deg, size),
            )
        )
    running.sort(key=lambda c: c.score, reverse=True)
    return running[:limit]


def identify_frames(conn: sqlite3.Connection) -> Iterator[Event]:
    """Links every frame waiting on this stage: one event per frame, then the receipt."""
    counts: dict[str, int] = dict.fromkeys(COUNTS, 0)
    errors, seen, frame_ids = [], 0, []

    def at_end() -> None:
        if frame_ids:  # detach and sweep already ran, even before the first frame
            _at_round_end(conn)

    with watched(StageName.IDENTIFY, counts, at_end):
        frame_ids = ready(conn, StageName.IDENTIFY)
        store.detach(conn, frame_ids)
        counts["swept"] = _sweep(conn)
        placed, pointed = _bodies_placed(conn, frame_ids)
        total = len(frame_ids)
        for frame_id in frame_ids:
            # Removing a folder mid-run can send a listed frame back to waiting.
            if ready(conn, StageName.IDENTIFY, frame_id=frame_id):
                sky = (placed.get(frame_id), pointed.get(frame_id))
                work = partial(_one_frame, conn, frame_id, counts, sky)
                frame_safely(conn, StageName.IDENTIFY, frame_id, work, counts, errors)
            seen += 1
            yield {"current": seen, "total": total, **counts}
    yield receipt("ok", None, counts, errors, total=seen)


def _bodies_placed(
    conn: sqlite3.Connection, frame_ids: list[int]
) -> tuple[dict[int, InField], dict[int, MinorPointed]]:
    """The Moon or planet centred in each solved field, and the comet or asteroid pointed at, for
    the whole round. The site the header says, else the home: `group` lends the night's later."""
    moments = store.sky_moments(conn, frame_ids)
    home = home_site(conn)
    fallback = None if home is None else (home.latitude, home.longitude)
    sites = [_said_site(m) or fallback for m in moments]
    instants = [in_field.mid_instant(m["date_obs"], m["exposure_s"]) for m in moments]
    placed = {}
    for moment, seen in zip(moments, in_field.bodies_seen(instants, sites), strict=True):
        body = identify_bodies.in_the_field(moment, seen, site_said=_said_site(moment) is not None)
        if body:
            placed[moment["id"]] = body
    return placed, _minors_pointed(conn, moments, instants, sites)


def _minors_pointed(
    conn: sqlite3.Connection,
    moments: list[dict[str, Any]],
    instants: list[dt.datetime],
    sites: list[tuple[float, float] | None],
) -> dict[int, MinorPointed]:
    """Only with the orbits downloaded (`orbits.fetch`); a field of unknown size has no centre."""
    orbits = store.minor_orbits(conn)
    if not orbits:
        return {}
    sized = [(i, identify_bodies.pointed_radius_deg(m)) for i, m in enumerate(moments)]
    radius_at = [(i, r) for i, r in sized if r]
    if not radius_at:
        return {}
    at = [i for i, _ in radius_at]
    cones = [minor.Cone(moments[i]["ra_deg"], moments[i]["dec_deg"], r) for i, r in radius_at]
    seen = minor.minor_seen(orbits, [instants[i] for i in at], [sites[i] for i in at], cones)
    pointed = {}
    for i, near in zip(at, seen, strict=True):
        aimed = identify_bodies.minor_pointed(moments[i], near)
        if aimed:
            pointed[moments[i]["id"]] = aimed
    return pointed


def _said_site(moment: dict[str, Any]) -> tuple[float, float] | None:
    """Latitude and longitude the frame's header gives, degrees; None if either is missing."""
    lat, lon = moment["site_lat"], moment["site_lon"]
    return None if lat is None or lon is None else (lat, lon)


def _at_round_end(conn: sqlite3.Connection) -> None:
    """Rewrites what a name move affects."""
    with transaction(conn):  # never a body object without its primary name
        body_names.follow_language(conn)  # a language changed mid-round: the bodies' names
    with transaction(conn):  # a frame announced between its reads would lose its hours
        gear_usage.write(conn)
    with transaction(conn):  # a writer between its reads would leave stale counts fresh
        archive_criteria.write(conn)
    with transaction(conn):
        previews.follow_names(conn, object_answer.CORRECTION, object_answer.NAME)
    object_candidates.write(conn)
    selection_rewrite.rewrite(conn)  # and its selection group


def _sweep(conn: sqlite3.Connection) -> int:
    """After the detach and at the start, not the end: the names it frees go to this same pass."""
    dropped = store.drop_empty_objects(conn)
    if dropped:
        log.info("identify: oggetti rimasti senza frame, tolti", extra={"quanti": dropped})
    return dropped


def _one_frame(
    conn: sqlite3.Connection,
    frame_id: int,
    counts: dict[str, int],
    sky_bodies: tuple[InField | None, MinorPointed | None],
) -> None:
    """The frame's outcome in one transaction: what is done stays done even on a later failure."""
    body, aimed = sky_bodies
    frame = store.frame(conn, frame_id)
    raw = clean_object_name(frame[_OBJECT_RAW])
    sky = store.wcs(conn, frame_id)
    # The whole list, not the page's cap: the header's designation may rank below it.
    cands = candidates(conn, sky, limit=None)
    fov = geometry.frame_radius_deg(sky)
    # `raw` stays the header's spelling; the name that DECIDES is the ruled one.
    named, hit, ruled = _named_by_rule(conn, raw, with_sky=bool(cands or body or aimed))
    hit = _seen_reading(conn, raw, cands) or hit
    cands = _with_added(cands, hit, sky)
    from_file = None if raw else _file_name_kept(conn, frame[_FILE_OBJECT], cands)
    if from_file:
        named, hit = from_file
    # No name and no sky to speak: fall back to the frame's group.
    group_said = (
        None
        if raw or from_file or cands or body or aimed
        else unnamed.named_by_group(conn, unnamed.assign(conn, frame_id))
    )
    if group_said and group_said != TargetKind.NONE:
        (named, hit), ruled = group_said, True
    decision = rule.decide(
        raw_name=named, hit=hit, cands=cands, fov_radius_deg=fov, body=body or aimed
    )
    if (
        from_file
        and decision.method == IdentityMethod.EXACT_NAME
        and decision.branch == Branch.MOVING
    ):
        decision = replace(decision, method=IdentityMethod.FILE_NAME)
    if ruled:
        # A rule is the user's word where the sky cannot contradict it: locked.
        decision = _users(decision)
    decision = _as_the_user_said(conn, _to_minor_key(conn, decision), named)
    # The user's "not an object" beats name and sky, a group's (no `found_key`) only without
    # candidates. What was found is the card's key; a frame finding nothing keeps the card's.
    put_out = object_answer.said_not_an_object(conn, frame[_FINGERPRINT]) and bool(
        frame[_FOUND_KEY] or not cands
    )
    found_key = (decision.slug or decision.name or frame[_FOUND_KEY]) if put_out else None

    now = now_iso()
    with transaction(conn):
        store.set_empty_cone(conn, frame_id, int(not cands) if sky else None)
        store.set_found_key(conn, frame_id, found_key)
        if put_out or decision.branch == Branch.NOTHING:
            # Not a fault: `skipped`, not `pending`, or the backlog never reaches zero.
            skip_reason = (
                IdentifyReason.NOT_AN_OBJECT
                if put_out or group_said == TargetKind.NONE
                else IdentifyReason.NO_NAME_NO_SKY
            )
            set_status(
                conn, frame_id, StageName.IDENTIFY, StageStatus.SKIPPED, reason=skip_reason, now=now
            )
            counts["waiting"] += skip_reason == IdentifyReason.NO_NAME_NO_SKY
        else:
            entry = link.entry_for(conn, decision.slug, hit, cands)
            object_id, locked = link.hang(conn, decision, raw, entry, now, counts)
            store.set_frame_object(conn, frame_id, object_id)
            set_status(conn, frame_id, StageName.IDENTIFY, StageStatus.DONE, now=now)
            counts["linked"] += 1
            # Only counted if the page will actually ask: a locked object's doubt does not reach it.
            if decision.review and not locked:
                counts["review"] += 1


def _named_by_rule(
    conn: sqlite3.Connection, raw: str | None, *, with_sky: bool
) -> tuple[str | None, NamedEntry | None, bool]:
    """`(name, entry, ruled)` after the learned rules."""
    if not raw:
        return raw, None, False
    target = None if with_sky else decl.alias_target(conn, "object", normalize_header_value(raw))
    if target:
        # a key of the app's own (`minor:12P`, `body:moon`) is its name, which decides like one
        own = body_names.builtin_name(conn, target)
        said = own or minor_named(target, raw) or target
        named, entry = object_answer.catalog_target(conn, target) or (said, None)
        return named, entry, True
    entry = lookup.by_designation(conn, raw) or added_objects.entry(conn, raw)
    if not with_sky and lookup.other_readings(conn, raw):
        entry = _photographed(conn, raw)
    return raw, entry, False


def _photographed(conn: sqlite3.Connection, name: str) -> NamedEntry | None:
    """`Abell 31` is two objects: with no sky, the only one another frame's sky holds, whatever
    came first; None, and the page asks, if none does or both do."""
    held = [
        e
        for e in lookup.readings(conn, name)
        if any(
            geometry.in_frame(sky, e.ra_deg, e.dec_deg) for sky in store.skies_near(conn, e.dec_deg)
        )
    ]
    return held[0] if len(held) == 1 else None


def _seen_reading(
    conn: sqlite3.Connection, name: str | None, cands: list[Candidate]
) -> NamedEntry | None:
    """The entry a name means where the sky sees it, the plain reading first: `Abell 31` over the
    planetary nebula is not the galaxy cluster."""
    seen = {c.slug for c in cands}
    return next((e for e in lookup.readings(conn, name) if e.slug in seen), None)


def catalog_entry_of_name(conn: sqlite3.Connection, name: str) -> NamedEntry | None:
    """The entry a name points to as a header name without sky would: learned rules first."""
    return _named_by_rule(conn, clean_object_name(name), with_sky=False)[1]


def _with_added(
    cands: list[Candidate], hit: NamedEntry | None, sky: dict[str, Any]
) -> list[Candidate]:
    """An added object the field holds competes first, as its name confirmed by the sky; one
    outside the field stays out, and the sky disagrees as for a catalog name (ADR 0026)."""
    if hit is None or not added_of_slug(hit.slug):
        return cands
    if not geometry.in_frame(sky, hit.ra_deg, hit.dec_deg):
        return cands
    fields = {k: v for k, v in asdict(hit).items() if k != "is_primary"}
    sep = angular_separation_deg(sky["ra_deg"], sky["dec_deg"], hit.ra_deg, hit.dec_deg)
    return [Candidate(**fields, sep_deg=sep, score=math.inf, in_frame=True), *cands]


def _file_name_kept(
    conn: sqlite3.Connection, written: str | None, cands: list[Candidate]
) -> tuple[str, NamedEntry | None] | None:
    """The file name's target, kept only where it cannot mislead (ADR 0026): a moving designation,
    or an entry the sky also sees. Else the sky decides, or the unnamed group proposes it."""
    name = clean_object_name(written)
    if not name:
        return None
    if is_moving_designation(name):
        return name, None
    entry = _seen_reading(conn, without_panel(name), cands)
    return (name, entry) if entry else None


def _as_the_user_said(conn: sqlite3.Connection, decision: Decision, named: str | None) -> Decision:
    """The decision after the user's corrections, followed as a chain: a later one overrides.
    Nothing under what was found: the key the frame had without the catalog, `named` (#14)."""
    found = decision.slug or decision.name
    if found and named and named != found and object_answer.correction_of(conn, found) is None:
        found = named if object_answer.made_without_catalog(conn, named) else found
    visited: set[str] = set()
    while found:
        target = object_answer.correction_of(conn, found)
        # Checked BEFORE applying: after, it would land right back where it started. A target
        # equal to `found` still applies once: "it is right" makes it the user's.
        if target is None or target[1] in visited:
            break
        # Joins `visited` even on failure, or a missing target would retry forever.
        visited.update((found, target[1]))
        decision = _to_minor_key(conn, _towards(conn, decision, target[1], kind=target[0]))
        found = decision.slug or decision.name
    return decision


def _towards(
    conn: sqlite3.Connection, decision: Decision, value: str, kind: TargetKind
) -> Decision:
    """The decision moved onto `value`, a catalog slug or a free-text name."""
    # a name the catalog knows goes to its entry, as at writing
    catalog = kind == TargetKind.CATALOG
    if catalog and (comet := minor_named(value, decision.name)):
        # a key even with no orbits and its object swept; "it is right" keeps the name
        return _to_minor_key(conn, replace(_users(decision), name=comet))
    if catalog and body_names.builtin_name(conn, value):
        return replace(_users(decision), slug=value, name=None)  # "it is the Moon", "12P": its key
    entry = lookup.by_slug(conn, value) if catalog else object_answer.catalog_entry(conn, value)
    if catalog and entry is None:
        log.warning(_NO_SLUG, extra={_TO: value})
        return decision
    if entry is not None:
        return replace(_users(decision), slug=entry.slug, name=None)
    return replace(_users(decision), slug=None, name=value)


def _to_minor_key(conn: sqlite3.Connection, decision: Decision) -> Decision:
    """A free name that is a designation goes to that body's key, from the header, a rule or a
    correction alike: one comet, one object. Without its orbit the written name stays, to show."""
    designation = designation_of(decision.name)
    if not designation:
        return decision
    shown = None if store.has_minor(conn, designation) else decision.name
    return replace(decision, slug=minor_slug(designation), name=shown)


def _users(decision: Decision) -> Decision:
    """Born from the user's own word: `user`/`user`, which also locks it."""
    return replace(
        decision,
        method=IdentityMethod.USER,
        confidence=IdentityConfidence.USER,
        review=False,
    )
