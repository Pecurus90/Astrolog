"""The register at a glance (ricerca-registro.md, "Panoramica"): how much was measured and what
became of it, what the agencies said lately, the last nights."""

import sqlite3
from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from . import objects
from .published import State
from .register import AT_STATION

# How many pieces of news are told, and how many nights.
NEWS_MOST, NIGHTS_MOST = 12, 10  # [T] a card without scrolling
# How a circular of a single object is called: the others come out once a month.
_MPEC = "MPEC"

# The measures of what the user did not take out of the counts.
_COUNTED = f"""
SELECT m.id, m.object_id, o.name, o.kind, m.station, m.at_utc, m.state, m.published_in,
  m.state_at, m.unread
FROM register_measures m JOIN register_objects o ON o.id = m.object_id
WHERE {AT_STATION} ORDER BY m.at_utc, m.id
"""  # noqa: S608 - constant text
# The user has seen what was said up to an instant, from a station or from all.
_SEEN = f"""
UPDATE register_measures AS m SET unread = 0
WHERE m.unread = 1 AND m.state_at <= :up_to AND {AT_STATION}
"""  # noqa: S608 - constant text


@dataclass(frozen=True, slots=True)
class RegisterCounts:
    """How much was measured."""

    measures: int
    confirmed: int
    provisional: int
    rejected: int
    objects: int
    nights: int
    circulars: int  # those of a single object: the MPECs


@dataclass(frozen=True, slots=True)
class AgencyNews:
    """What an agency said of an object's measures in one go."""

    object_id: int
    name: str
    state: State
    published_in: str | None
    count: int
    at: str
    fresh: bool  # not read yet


@dataclass(frozen=True, slots=True)
class MeasuredNight:
    """A night of measures from a station."""

    night: str
    station: str
    objects: Sequence[str]
    count: int


@dataclass(frozen=True, slots=True)
class Overview:
    """The register at a glance."""

    counts: RegisterCounts
    news: Sequence[AgencyNews]
    nights: Sequence[MeasuredNight]
    watched: Sequence[objects.Seen]  # the pressing first


def _news(rows: Sequence[sqlite3.Row]) -> list[AgencyNews]:
    """What was confirmed or refused lately, each object's of a time together, the last first."""
    groups: dict[tuple, list[sqlite3.Row]] = defaultdict(list)
    for r in rows:
        if r["state_at"] is not None:  # what waits has none
            key = (r["state_at"], r["object_id"], r["state"], r["published_in"])
            groups[key].append(r)
    last = sorted(groups.items(), key=lambda x: (x[0][0], x[0][1]), reverse=True)[:NEWS_MOST]
    return [
        AgencyNews(
            object_id, its[0]["name"], State(state), where, len(its), at,
            any(r["unread"] for r in its),
        )
        for (at, object_id, state, where), its in last
    ]  # fmt: skip


def _nights(rows: Sequence[tuple[str | None, sqlite3.Row]]) -> list[MeasuredNight]:
    """The last nights measured, a row a station."""
    groups: dict[tuple[str, str], list[sqlite3.Row]] = defaultdict(list)
    for night, r in rows:
        if night is not None:
            groups[night, r["station"]].append(r)
    return [
        MeasuredNight(night, station, list(dict.fromkeys(r["name"] for r in its)), len(its))
        for (night, station), its in sorted(groups.items(), reverse=True)[:NIGHTS_MOST]
    ]


def counted(
    conn: sqlite3.Connection, seen: Sequence[objects.Seen], station: str | None = None
) -> list[tuple[str | None, sqlite3.Row]]:
    """The measures from a station or from all with the night of each, the first first; not those of
    an object the user took out of the counts. `seen`: the objects."""
    out = {o.id for o in seen if o.words.uncounted}
    where, home = objects.zones(conn)
    rows = conn.execute(_COUNTED, {"station": station})
    return [(objects.night(r, where, home), r) for r in rows if r["object_id"] not in out]


def is_circular(r: sqlite3.Row | Mapping[str, Any]) -> bool:
    """Whether a measure came out in a circular of its object alone."""
    return r["state"] == State.CONFIRMED and str(r["published_in"]).startswith(_MPEC)


def overview(conn: sqlite3.Connection, station: str | None = None) -> Overview:
    """The register at a glance, from a station or from all; what the user took out of the counts is
    in none of it but the ones to watch."""
    seen = objects.listed(conn, station)
    nights = counted(conn, seen, station)
    rows = [r for _, r in nights]
    states = Counter(r["state"] for r in rows)
    counts = RegisterCounts(
        len(rows), states[State.CONFIRMED], states[State.PROVISIONAL], states[State.REJECTED],
        len({r["object_id"] for r in rows}), len({n for n, _ in nights if n is not None}),
        len({r["published_in"] for r in rows if is_circular(r)}),
    )  # fmt: skip
    watched = [o for o in seen if o.words.watched and not o.words.archived]
    return Overview(
        counts, _news(rows), _nights(nights),
        sorted(watched, key=lambda o: not o.words.priority),
    )  # fmt: skip


def news_read(conn: sqlite3.Connection, up_to: str, station: str | None = None) -> None:
    """The user has seen the news up to an instant, from a station or from all: not those of another
    one, nor what came while they were reading. Caller's transaction."""
    conn.execute(_SEEN, {"up_to": up_to, "station": station})
