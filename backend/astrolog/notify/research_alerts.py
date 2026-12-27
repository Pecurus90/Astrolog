"""The Ricerca's alerts (notifiche.md par. 1), a switch each. What can be shot is what the page's
plan proposes tonight for one of the user's setups; nothing of it leaves on a night of clouds."""

import datetime as dt
import re
from collections.abc import Iterator, Mapping, Sequence
from types import MappingProxyType
from typing import Final

import numpy as np

from ..research import checks, newcomers, published, residuals
from ..research.register import key_of
from ..site_of import Site
from ..spine import night_plan, night_setup, research_events, research_moving
from ..spine.night_sky import STEP_MIN, Candidate
from ..units import SECONDS_PER_HOUR
from ..weather.score import verdict_of
from . import app_alerts, register
from .app_alerts import Alert, Now
from .register import Notice

# The page they open.
_PAGE: Final = "/ricerca"
# Seconds of a day.
_DAY_S = 24 * SECONDS_PER_HOUR  # [C ISO 8601: a day is 24 hours]
# How long an evening's alert is news, and an agency's.
_EVENING_LASTS_S, _SAID_LASTS_S = 4 * SECONDS_PER_HOUR, _DAY_S  # [T]
# One that came to its list longer ago is no longer new.
_NEW_S = 7 * _DAY_S  # [T] a week of clouds
_STEP = dt.timedelta(minutes=STEP_MIN)  # of the night's grid
# The MPC's page older than this may still ask for who was confirmed since.
_PATHS_S = 12 * SECONDS_PER_HOUR  # [T] two of its rounds
# A circular older than this is no news, though its object came to the register today.
_CIRCULAR_S = 2 * _DAY_S  # [T] the page says the day alone
# A name given longer ago than this is one that came back, not a new object.
_NAMED = dt.timedelta(days=60)  # [T]
# How long after the last frames of a supernova or of a campaign the user still follows it.
_FOLLOWED_DAYS = 90  # [T] a supernova's light lasts some months

# The switch of each kind of newcomer, by the kind of its blocks.
_NEWCOMERS: Final[Mapping[str, Alert]] = MappingProxyType(
    {
        "neo": Alert.NEO,
        "cometa": Alert.COMET,
        "supernova": Alert.SUPERNOVA,
        "campagna": Alert.CAMPAIGN,
    }
)
# Kinds written down and never told.
_MET: Final = "met"  # a newcomer said
_LOOKED: Final = "looked"  # tonight nothing more for these names
_BEGUN: Final = "begun"  # the first answer of an agency, which is no news
# And those told where a switch has more than one.
_ENDED: Final = "ended"  # of FOLLOWED: the campaign is over
_ASKED: Final = "asked"  # its opposite, never told

# A comet's own designation, with its year and its half month. [C MPC, designations: "C/2026 X5"]
_COMET = re.compile(r"[CPA]/(\d{4}) ([A-HJ-Y])")
# The half months of a year by their letter. [C MPC, designations: I is not used]
_HALVES = {letter: k for k, letter in enumerate("ABCDEFGHJKLMNOPQRSTUVWXY")}
# A supernova's year. [C IAU, TNS naming: "2026ahvu"]
_SUPERNOVA = re.compile(r"(\d{4})[A-Za-z]+")

# Whether the user ever asked the Ricerca for something of the sky.
_ANY_LIST = "SELECT 1 FROM research_lists UNION ALL SELECT 1 FROM moving_targets_fetch LIMIT 1"
# When home's paths and the lists were last read.
_DOWNLOADS = (
    "SELECT (SELECT succeeded_at FROM moving_targets_fetch WHERE site_id = ?),"
    " (SELECT MAX(succeeded_at) FROM research_lists)"
)
# Whether home's NEOs and comets were read from an instant on.
_PATHS_READ = "SELECT 1 FROM moving_targets_fetch WHERE site_id = ? AND succeeded_at >= ?"
# The newcomers already said.
_SAID = f"SELECT episode FROM notices_said WHERE alert = ? AND kind = '{_MET}'"  # noqa: S608
# The supernovae the user shot lately, with what they are now.
_SUPERNOVAE = (
    "SELECT DISTINCT s.designation, s.name, s.type FROM research_done AS d"
    " JOIN supernovae AS s ON s.designation = substr(d.name, 4)"
    " WHERE d.kind = 'supernova' AND d.night_date >= ? ORDER BY s.designation"
)
# The campaigns the user shot lately, and whether the AAVSO still asks for them.
_CAMPAIGNS = (
    "SELECT DISTINCT d.name, c.id IS NOT NULL AS asked FROM research_done AS d"
    " LEFT JOIN campaigns AS c ON c.name = d.name WHERE d.kind = 'campagna' AND d.night_date >= ?"
    " AND EXISTS (SELECT 1 FROM research_lists WHERE key = 'campaigns') ORDER BY d.name"
)
# What became of the user's measures at the Center, a row a check; the stars are the AAVSO's.
_MEASURES = (
    "SELECT state_at, SUM(state = 'confirmed') AS confirmed, SUM(state = 'rejected') AS rejected"
    " FROM register_measures AS m JOIN register_objects AS o ON o.id = m.object_id"
    " WHERE m.state_at >= ? AND o.kind <> 'star' GROUP BY m.state_at ORDER BY m.state_at"
)
# When the first of the user's files was imported.
_FIRST_FILE = "SELECT MIN(imported_at) FROM register_files"
# The new circulars from a day on, and whether they carry the user's measures.
_CIRCULARS = (
    "SELECT c.number, c.title, c.key, EXISTS (SELECT 1 FROM register_measures AS m"
    " WHERE m.published_in = 'MPEC ' || c.number) AS mine FROM research_circulars AS c"
    " WHERE c.fresh = 1 AND c.day >= ? ORDER BY c.number"
)


def _sky(now: Now) -> Iterator[Notice]:
    """The evening's: who is new and can be shot tonight, and tonight's transits and minima."""
    if (home := now.home) is None:
        return
    local = now.local
    if local is None or not _may_shoot(now, home, local):
        return
    waiting = {kind: _waiting(now, home, kind, alert) for kind, alert in _NEWCOMERS.items()}
    # what the night is made of: until it changes, looking again finds the same
    made_of = [*waiting.values(), *now.conn.execute(_DOWNLOADS, (home.id,)).fetchone()]
    looked = f"{now.tonight} {register.print_of(repr(made_of))}"
    before = register.last(now.conn, Alert.TONIGHT, "", _LOOKED)
    if before is not None and before.episode == looked:
        return
    yield now.seen(Alert.TONIGHT, _LOOKED, looked)
    tonight = []
    for setup in night_setup.every(now.conn):
        night = night_plan.research(now.conn, setup.rig_key, home, now.tonight)
        instants = np.array(night.sky.instants)
        tonight += [c for c in night.candidates if _still(c, instants, now.at)]
    for kind, alert in _NEWCOMERS.items():
        found = {n: c for c in tonight if c.kind == kind and (n := _listed_as(c)) in waiting[kind]}
        yield from _new_ones(now, alert, found)
    yield from _events(now, local, [c for c in tonight if c.event is not None])


def _still(c: Candidate, instants: np.ndarray, at: dt.datetime) -> bool:
    """It can still be shot from now on: an event whole and not shot already, the others for the
    length of their block. `instants`: the night's."""
    if c.event is not None:
        return c.event.done is None and c.event.first >= at
    to_come = c.allowed.any(axis=1) & (instants >= at)
    return c.free is not None and int(to_come.sum()) * _STEP >= c.free.length


def _listed_as(c: Candidate) -> str:
    """A candidate's name in its list: a supernova's stays when it gets a type."""
    return c.name if c.supernova is None else c.supernova.designation


def _may_shoot(now: Now, home: Site, local: dt.datetime) -> bool:
    """The Ricerca was asked for something, it is evening, not midnight yet, and the forecast, if
    any, is not of clouds."""
    if not app_alerts.is_evening(now) or f"{local:%Y-%m-%d}" != now.tonight:
        return False
    if now.conn.execute(_ANY_LIST).fetchone() is None:
        return False
    clarity = app_alerts.clarity(now, home)
    return clarity is None or verdict_of(clarity) != "nogo"


def _waiting(now: Now, home: Site, kind: str, alert: Alert) -> list[str]:
    """The newcomers of a kind not said yet; none once the evening had its alert of that kind, nor
    from a page of the MPC of days ago."""
    before = register.last(now.conn, alert, "", alert)
    if before is not None and before.episode == now.tonight:
        return []
    if kind in research_moving.KINDS:
        read = now.conn.execute(_PATHS_READ, (home.id, now.since(_PATHS_S))).fetchone()
        if read is None:
            return []
    said = {r[0] for r in now.conn.execute(_SAID, (alert,))}
    new = newcomers.since(now.conn, kind, now.since(_NEW_S))
    return [n for n in new if register.print_of(n) not in said and _is_young(now, kind, n)]


def _is_young(now: Now, kind: str, name: str) -> bool:
    """Its name was given lately: a list also takes back who was gone, and renames who is old."""
    lately = now.at - _NAMED
    if kind == "supernova":
        year = _SUPERNOVA.match(name)
        return year is not None and int(year[1]) >= lately.year
    if kind == "cometa":
        given = _COMET.match(name)
        return given is not None and _half_month(int(given[1]), given[2]) >= lately
    return True


def _half_month(year: int, letter: str) -> dt.datetime:
    """The end of a designation's half month: A is the first of January."""
    k = _HALVES[letter]
    first = dt.datetime(year, k // 2 + 1, 16 if k % 2 else 1, tzinfo=dt.UTC)
    return first + dt.timedelta(days=16)


def _new_ones(now: Now, alert: Alert, found: Mapping[str, Candidate]) -> Iterator[Notice]:
    """One alert an evening, the brightest first, and each of them written down as said, by its
    print: an object still to confirm is never named, the MPC asks not to."""
    if not found:
        return
    for name in found:
        yield now.seen(alert, _MET, register.print_of(name))
    bright = [(_magnitude(c), c.name) for c in found.values()]
    listed = sorted((mag, name) for mag, name in bright if mag is not None)
    said = {"objects": listed + [x for x in bright if x[0] is None]}
    yield now.notice(alert, now.tonight, said, lasts_s=_EVENING_LASTS_S, path=_PAGE)


def _magnitude(c: Candidate) -> float | None:
    """How bright a newcomer is, None when nobody says."""
    if c.moving is not None:
        return c.moving.magnitude
    if c.supernova is not None:
        return c.supernova.mag
    assert c.campaign is not None
    return c.campaign.magnitudes[0]


def _events(now: Now, local: dt.datetime, found: Sequence[Candidate]) -> Iterator[Notice]:
    """Tonight's transits and minima in one, with the first of the page's order; one an evening."""
    if not found:
        return
    first = min(found, key=research_events.order)
    assert first.event is not None
    said = {
        kind: len({c.name for c in found if c.kind == kind}) for kind in research_events.KINDS
    } | {"name": first.name, "at": first.event.at.astimezone(local.tzinfo)}
    yield now.notice(Alert.TONIGHT, now.tonight, said, lasts_s=_EVENING_LASTS_S, path=_PAGE)


def _followed(now: Now) -> Iterator[Notice]:
    """A supernova the user shoots gets its type, or another; a campaign the user shoots ends."""
    day = (now.at - dt.timedelta(days=_FOLLOWED_DAYS)).date().isoformat()
    for r in now.conn.execute(_SUPERNOVAE, (day,)).fetchall():
        known = register.last(now.conn, Alert.FOLLOWED, r["designation"], Alert.FOLLOWED)
        yield now.notice(
            Alert.FOLLOWED, r["type"] or "?", {"name": r["name"], "type": r["type"]},
            subject=r["designation"], lasts_s=_SAID_LASTS_S, path=_PAGE,
            quiet=known is None or not r["type"],
        )  # fmt: skip
    for r in now.conn.execute(_CAMPAIGNS, (day,)).fetchall():
        asked = register.last(now.conn, Alert.FOLLOWED, r["name"], _ASKED)
        if r["asked"]:
            yield now.seen(Alert.FOLLOWED, _ASKED, _ASKED, r["name"])
        elif asked is not None:
            yield now.notice(
                Alert.FOLLOWED, _ENDED, {"name": r["name"]}, kind=_ENDED, subject=r["name"],
                lasts_s=_SAID_LASTS_S, path=_PAGE,
            )  # fmt: skip


def _measures(now: Now) -> Iterator[Notice]:
    """What the Center said of the user's measures, one alert a check, not one a measure. What the
    first check says is old news."""
    first = now.conn.execute(_FIRST_FILE).fetchone()[0]
    if first is None or checks.state(now.conn, published.AGENCY)["succeeded_at"] is None:
        return
    # a database made again, or restored, imports its files again: its first check is a first
    begun = register.last(now.conn, Alert.MEASURES, "", _BEGUN)
    is_first = begun is None or begun.episode != first
    yield now.seen(Alert.MEASURES, _BEGUN, first)
    for r in now.conn.execute(_MEASURES, (now.since(_SAID_LASTS_S),)).fetchall():
        said = {"confirmed": r["confirmed"], "rejected": r["rejected"]}
        yield now.notice(
            Alert.MEASURES, r["state_at"], said, at=r["state_at"], lasts_s=_SAID_LASTS_S,
            path=_PAGE, quiet=is_first,
        )  # fmt: skip


def _circulars(now: Now) -> Iterator[Notice]:
    """An MPEC of an object the user measured, or with the user's own measures."""
    day = now.since(_CIRCULAR_S)[:10]
    names = residuals.official_names(now.conn).values()
    measured = {key_of(name) for its in names for name in its}
    for r in now.conn.execute(_CIRCULARS, (day,)).fetchall():
        if not r["mine"] and r["key"] not in measured:
            continue
        said = {"number": r["number"], "name": r["title"], "mine": bool(r["mine"])}
        yield now.notice(
            Alert.MPEC, r["number"], said, subject=r["number"], lasts_s=_SAID_LASTS_S, path=_PAGE
        )


# Every look of the Ricerca, each on its own; none while its page is off.
LOOKS = (_sky, _followed, _measures, _circulars)
