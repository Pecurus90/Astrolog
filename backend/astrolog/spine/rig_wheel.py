"""Which filter sits in which place of a setup's wheel (attrezzatura.md, "I filtri del setup"),
from the names N.I.N.A. gives its positions, read as a frame's FILTER, or by the user's hand."""

import sqlite3
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import replace
from enum import StrEnum

from . import declarations, frame_filter, gear, gear_usage, night_setup, rig_filters, rigs
from .rig_filters import Place


class PlacesError(ValueError):
    """The filters sent do not fit the wheel: more than its places, or not one per position."""


# The filters you own of a band, with no standard form of their own.
_OF_BAND = "SELECT name FROM filters WHERE passband = ? AND standard IS NULL ORDER BY id"
_HOLDS = "SELECT 1 FROM filters WHERE standard = ?"  # whether a filter holds a standard form


# A position nobody wrote of before.
_BARE = Place(0, None, None, None, True)


class Says(StrEnum):
    """What a position's name says by itself: no glass, a filter, or nothing known."""

    EMPTY = "empty"
    FILTER = "filter"
    NOTHING = "nothing"


def _says(conn: sqlite3.Connection, written: str) -> Says:
    """The name read as a frame's FILTER; "Open" too, which only wheels write."""
    standard, name = _meaning(conn, declarations.filter_key(written))
    if standard == frame_filter.NONE:
        return Says.EMPTY
    return Says.NOTHING if standard is None and name is None else Says.FILTER


def _meaning(conn: sqlite3.Connection, key: str) -> tuple[str | None, str | None]:
    """The scan's meaning of a name, and the two words no header writes: "Open", and "OSC" for the
    colour matrix."""
    if key == frame_filter.OPEN:
        return frame_filter.NONE, None
    standard, name = declarations.meaning(conn, key)
    return (
        (frame_filter.OSC, None) if key == frame_filter.OSC and name is None else (standard, name)
    )


def _recognised(conn: sqlite3.Connection, written: str, now: str) -> tuple[str | None, bool]:
    """The filter key a position's name means and whether it is sure; None and sure: empty. A
    standard form nobody owns is born, unless a filter of yours has its band: then it is asked."""
    key = declarations.filter_key(written)
    standard, name = _meaning(conn, key)
    if standard == frame_filter.NONE:
        return None, True
    if standard is None:
        return (None, False) if name is None else (declarations.filter_key(name), True)
    found = frame_filter.name_of(conn, standard)
    if found is not None:
        return declarations.filter_key(found), True
    band = frame_filter.STANDARD_ROWS[standard][1]
    like = [declarations.filter_key(r[0]) for r in conn.execute(_OF_BAND, (band,))]
    if like:
        return (key, True) if key in like else (like[0], False)
    born, _ = frame_filter.standard_row(conn, standard, now, Counter())
    if born is None:  # its name is taken by another band
        return None, False
    gear_usage.add_new(conn, gear_usage.UsageSubject.FILTER, born)
    return declarations.filter_key(frame_filter.STANDARD_ROWS[standard][0]), True


def _place(
    conn: sqlite3.Connection, written: str, was: Place, known: Mapping[str, Place], now: str
) -> Place:
    """One position of the profile over what the place held: the same name keeps it, one confirmed
    elsewhere brings its filter, a new one is asked unless it surely means the filter there."""
    if was.nina_name == written:
        return was
    if written in known:
        return Place(was.position, written, None, known[written].filter_key, True)
    guess, sure = _recognised(conn, written, now)
    if was.nina_name is None:
        if was.filter_key is None:  # nothing here before
            return Place(was.position, written, None, guess, sure)
        # written by hand: it names a position nobody recognises
        same = guess == was.filter_key or (guess is None and not sure)
        return Place(was.position, written, None, guess or was.filter_key, same)
    if was.confirmed and sure and guess == was.filter_key:  # renamed, surely the same filter
        return Place(was.position, written, None, guess, True)
    before = was.nina_was or was.nina_name  # changed again before the answer: the confirmed one
    kept = guess if guess is not None or sure else was.filter_key
    return Place(was.position, written, before, kept, False)


def from_nina(conn: sqlite3.Connection, rig_key: str, names: Sequence[str], now: str) -> None:
    """The profile's wheel over the setup's places; no names: a profile without a wheel, only
    what was written by hand or matched stays."""
    old = rig_filters.read(conn, rig_key)
    if names:
        at = {p.position: p for p in old}
        known: dict[str, Place] = {}
        for p in old:
            if p.confirmed and p.nina_name is not None:
                known.setdefault(p.nina_name, p)
        new: list[Place] = []
        for n, written in enumerate(names):
            p = _place(conn, written, at.get(n, replace(_BARE, position=n)), known, now)
            twice = p.filter_key is not None and p.filter_key in {x.filter_key for x in new}
            new.append(replace(p, confirmed=False) if twice and p != at.get(n) else p)
    else:
        new = rig_filters.by_hand(old)
    night_setup.write_profile(conn, rig_key, {"wheel_positions": len(names)})
    if new != old:
        rig_filters.write(conn, rig_key, new)
        gear_usage.write_parts(conn)  # the setup's filters: Crea offers them


def to_confirm(conn: sqlite3.Connection, rig_key: str) -> list[tuple[int, str]]:
    """The places whose filter waits for the user: number, from 1 as the page shows them, and
    name in N.I.N.A."""
    return [
        (p.position + 1, p.nina_name)
        for p in rig_filters.read(conn, rig_key)
        if p.nina_name is not None and not p.confirmed
    ]


# A name said and not kept yet (a scan is running): in its own order, as sure as a confirmed one.
_NOT_KEPT = (False, False)


def names(
    conn: sqlite3.Connection, rig_key: str, colour: bool, said: Sequence[str] | None
) -> dict[str, str] | None:
    """Filter key -> its position's name in N.I.N.A., from `said` or the last names kept: confirmed
    places first, a filter only proposed last. None: N.I.N.A. never said its wheel."""
    places = [(p.nina_name, p) for p in rig_filters.read(conn, rig_key) if p.nina_name is not None]
    if said is None and not places:
        return None
    owned = rig_filters.owned(conn)
    given: dict[str, str | None] = {}
    trust: dict[str, tuple[bool, bool]] = {}
    for written, p in places:
        says = _says(conn, written)
        glass = rig_filters.of_place(owned, p)[1]
        # a position called empty never serves the filter kept there as a proposal
        if p.confirmed or (glass is not None and says is not Says.EMPTY):
            given.setdefault(written, glass)
        trust.setdefault(written, (not p.confirmed, says is not Says.FILTER))
    asked = said if said is not None else [w for w, _ in places]
    ordered = sorted(asked, key=lambda w: trust.get(w, _NOT_KEPT))
    return frame_filter.wheel_names(conn, ordered, colour, given)


def matrix(conn: sqlite3.Connection, rig_key: str) -> str | None:
    """A colour camera's own filter when a place of the wheel, N.I.N.A.'s or written by hand, lets
    it see all the light; else None."""
    places = names(conn, rig_key, True, None)
    if places is None:
        owned = rig_filters.owned(conn)
        held = [rig_filters.of_place(owned, p)[1] for p in rig_filters.read(conn, rig_key)]
        places = frame_filter.wheel_names(conn, [n for n in held if n is not None], True)
    name = frame_filter.matrix_name(conn)
    return name if name is not None and declarations.filter_key(name) in places else None


def choose(
    conn: sqlite3.Connection, rig_id: int, filter_ids: Sequence[int | None], now: str
) -> list[int]:
    """The user's filters, place by place, None empty: all confirmed. A name N.I.N.A. gives a place
    is learnt for the scan too. Returns the frames to requeue."""
    rig_key = rigs.key_of(conn, rig_id)
    chosen = [None if k is None else _chosen(conn, k) for k in filter_ids]
    nina = [p for p in rig_filters.read(conn, rig_key) if p.nina_name is not None]
    slots = night_setup.wheel_slots(conn, rig_id, rig_key)
    # empty places past the wheel are what a bigger one left: the page still shows them
    over = slots is not None and any(row is not None for row in chosen[slots:])
    if over or (nina and len(chosen) != len(nina)):
        raise PlacesError(f"{len(chosen)} filtri")
    new = []
    for n, row in enumerate(chosen):
        name = nina[n].nina_name if nina else None
        key = None if row is None else declarations.filter_key(row["name"])
        if name is not None or key is not None:
            new.append(Place(n, name, None, key, True))
    rig_filters.write(conn, rig_key, new)  # before learning: a merge moves the places too
    frames: set[int] = set()
    taught: set[str] = set()
    for n, was in enumerate(nina):  # by hand: no names to teach
        name, row = was.nina_name, chosen[n]
        if name is None or row is None or name in taught:
            continue  # of two places with one name the first counts, as in the plan
        taught.add(name)
        corrected = was.filter_key != declarations.filter_key(row["name"])
        frames |= set(_learn(conn, name, row, now, corrected=corrected))
    gear_usage.write_parts(conn)  # the page and Crea read them at once
    return sorted(frames)


def _chosen(conn: sqlite3.Connection, filter_id: int) -> sqlite3.Row:
    """The filter to put in a place, one you own."""
    row = conn.execute(gear.FILTER_BY_ID, (filter_id,)).fetchone()
    if row is None or row["is_none"]:
        raise rigs.NotOfKindError(f"{filter_id} non e' un filtro")
    return row


def _learn(
    conn: sqlite3.Connection, written: str, row: sqlite3.Row, now: str, *, corrected: bool
) -> list[int]:
    """The frames shot from that position write its name as FILTER: they go to the same filter,
    unless the name is another filter's own. An answer given before changes only if `corrected`."""
    key = declarations.filter_key(written)
    standard, name = declarations.meaning(conn, key)
    if standard is not None:
        band = frame_filter.STANDARD_ROWS.get(standard, (None, None))[1]
        free = conn.execute(_HOLDS, (standard,)).fetchone() is None
        if free and row["standard"] is None and row["passband"] == band:
            conn.execute(gear.STANDARD_MOVES, (standard, row["id"]))
            declarations.filters_changed(conn, now)
        return []
    answered = name is not None and declarations.alias_target(conn, "filter", key) == name
    if gear.band_unknown(row) or (name is not None and not (answered and corrected)):
        return []
    asked = rig_filters.owned(conn).get(key)  # its frames already wait for this answer
    if asked is not None:
        return gear.merge_filter(conn, asked[0], row["id"], now)
    declarations.learn(conn, "filter", written, row["name"], now)
    return []
