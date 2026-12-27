"""NEOs and comets of a site's next nights into `moving_targets`, all from the Minor Planet Center:
who asks for observations, and the path of each. A failed round leaves the copy as it was."""

import json
import logging
import re
import sqlite3
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from typing import Any

from .. import net
from ..clock import iso_z
from ..db.transaction import transaction
from ..ephemeris import minor, mpc
from ..orbits.fetch import COMETS_URL, Outcome
from ..site_of import Site, sites
from . import lists, mpc_pages, newcomers
from .mpc_pages import Path

log = logging.getLogger(__name__)

# Objects still to confirm. [C MPC, NEO Confirmation Page, "Extended files"]
TO_CONFIRM_URL = "https://www.minorplanetcenter.net/Extended_Files/neocp.json"
# Where the MPC keeps the pages that answer a form.
_SCRIPTS = "https://cgi.minorplanetcenter.net/cgi-bin/"
# The path of an object to confirm.
CONFIRM_PATH_URL = _SCRIPTS + "confirmeph2.cgi"  # [C MPC, NEOCP query form] one object a request
# The paths of designated objects.
PATHS_URL = _SCRIPTS + "mpeph2.cgi"  # [C MPC, Minor Planet Ephemeris Service] many a request
# The NEOs chosen by how little their orbit is known.
WANTED_URL = _SCRIPTS + "neaobs_getlist.cgi"  # [C MPC, NEA Observation Planning Aid]

# The faintest object followed.
FAINTEST = 21.0  # [C MPC NEA Observation Planning Aid: the form's own faint limit]
# The least uncertainty of a NEO worth following.
WANTED_SIGMA = 1.0  # [T] arcsec: under it the orbit gains nothing from an amateur's position
# From the zenith to the lowest altitude asked for, 20 degrees.
ZENITH_MOST_DEG = 70  # [C MPC, NEOCP query form: `oalt` 20, the lowest altitude it proposes]
# How many of each are followed: the brightest, or for the NEOs the least known.
MOST_TO_CONFIRM, MOST_NEOS, MOST_COMETS = 10, 30, 20  # [T] some ten requests a round
# How long a path is asked for.
HOURS = 8 * 24  # [D piano-della-notte.md: the strip's seven nights, whole]
# Hours to the next round, after a success and after a failure.
EVERY_H, RETRY_H = 6, 1  # [T] the confirmation page changes by the hour
SOURCE = "Minor Planet Center"  # the credit
NEO, COMET = "neo", "cometa"  # the blocks' kinds, the plugin's words for them

# What each page's form always says; the site, the date and the names are added to it.
# [C MPC, the three query forms, as a browser sends them; motions in "/min]
_CONFIRM_FORM = {
    "Parallax": "2", "int": "1", "raty": "h", "mot": "m", "dmot": "r", "out": "f", "sun": "x",
    "oalt": str(90 - ZENITH_MOST_DEG), "W": "j",
}  # fmt: skip
# Hourly rows, by night and over the horizon alone.
_PATHS_FORM = {
    "ty": "e", "d": "", "l": str(HOURS), "i": "1", "u": "h", "uto": "0", "c": "", "raty": "a",
    "s": "c", "m": "m", "igd": "y", "ibh": "y", "adir": "S", "oed": "", "e": "-2", "resoc": "",
    "tit": "", "bu": "", "ch": "c", "ce": "f", "js": "f",
}  # fmt: skip
# Every NEO in reach whose orbit is not good, the worst known first.
_WANTED_FORM = {
    "ralo": "-120", "rahi": "+120", "declo": "-90", "dechi": "+90", "magbr": "1.0",
    "magfa": str(FAINTEST), "motlo": "0.0", "mothi": "360", "mtype": "m", "elolo": "60",
    "elohi": "180", "gallat": "0", "unclo": str(WANTED_SIGMA), "unchi": "1800", "uncsig": "1",
    "dayssince": "1", "typ1": "V", "typ2": "P", "typ3": "t", "typ4": "p", "typ5": "m",
    "stat1": "N", "stat2": "M", "stat3": "1", "stat4": "P", "bel": "100", "bmag": "21.0",
    "sort": "2", "dirsort": "2", "oc": "", "ndate": "", "ephint": "1", "ephunit": "h",
    "raty": "a", "motty": "t", "motun": "m",
}  # fmt: skip
# Every comet, wherever it is.
_WHOLE_SKY = minor.Cone(0.0, 0.0, 180.0)  # [T] the sphere
# A comet gone or lost, its elements still listed: "3D/Biela", "3D-A/Biela", "D/1884 O1 (Barnard)".
_LOST = re.compile(r"\d*D[-/]")  # [C MPC, Cometary Designation System: D/]

_fetch = net.fetch


@dataclass(frozen=True, slots=True)
class _Target:
    """An object to follow: its block's kind and N.I.N.A.'s source, how little it is known."""

    kind: str
    source: str
    path: Path
    sigma_arcsec: float | None


@dataclass(frozen=True, slots=True)
class _Found:
    """A round: who to follow, and the names of the whole lists they were chosen from."""

    targets: list[_Target]
    to_confirm: list[str]
    comets: list[str]


# One target of a site, found again by its name: the saved plan names it by `id`.
_UPSERT = """
INSERT INTO moving_targets (site_id, kind, source, name, title, sigma_arcsec, wanted, path_json)
VALUES (?, ?, ?, ?, ?, ?, ?, ?)
ON CONFLICT (site_id, name) DO UPDATE SET kind = excluded.kind, source = excluded.source,
  title = excluded.title, sigma_arcsec = excluded.sigma_arcsec, wanted = excluded.wanted,
  path_json = excluded.path_json
"""
# Takes out who the new round no longer has: confirmed elsewhere, faded, or gone down.
_DROP = """
DELETE FROM moving_targets
WHERE site_id = ? AND name NOT IN (SELECT value FROM json_each(?))
"""
# How the last round went, and when the next is due.
_RECORD = """
INSERT INTO moving_targets_fetch (site_id, attempted_at, status, succeeded_at, next_at)
VALUES (:site, :at, :status, :ok_at, :next)
ON CONFLICT (site_id) DO UPDATE SET attempted_at = excluded.attempted_at,
  status = excluded.status, next_at = excluded.next_at,
  succeeded_at = COALESCE(excluded.succeeded_at, moving_targets_fetch.succeeded_at)
"""
# The sites whose round is due.
_DUE = "SELECT site_id FROM moving_targets_fetch WHERE next_at <= ? ORDER BY site_id"


def refresh(conn: sqlite3.Connection, site: Site, now: datetime) -> str:
    """One round for a site, written and recorded: 'ok', or why it failed."""
    status: str = Outcome.OK
    try:
        found = _round(site, now)
    except lists.StoppedError as e:
        status = str(e)
    except ValueError:
        log.warning("MPC: una risposta non si legge, la copia resta", exc_info=True)
        status = Outcome.BAD_ANSWER
    else:
        with transaction(conn):
            newcomers.meet(conn, NEO, found.to_confirm, now)
            newcomers.meet(conn, COMET, found.comets, now)
            conn.executemany(_UPSERT, [_row(site.id, t) for t in found.targets])
            conn.execute(_DROP, (site.id, json.dumps([t.path.name for t in found.targets])))
    ok = status == Outcome.OK
    with transaction(conn):
        conn.execute(
            _RECORD,
            {
                "site": site.id,
                "at": iso_z(now),
                "status": status,
                "ok_at": iso_z(now) if ok else None,
                "next": iso_z(now + timedelta(hours=EVERY_H if ok else RETRY_H)),
            },
        )
    return status


def step(conn: sqlite3.Connection, now: datetime) -> None:
    """The rounds due, of the sites whose user once asked for them."""
    due = {r[0] for r in conn.execute(_DUE, (iso_z(now),))}
    for site in sites(conn):
        if site.id in due:
            refresh(conn, site, now)


def _ask(url: str, form: Mapping[str, str] | None = None) -> Any:
    """An answer of the MPC, to a form when there is one."""
    return lists.ask(lambda u: _fetch(u, form), url)


def _round(site: Site, now: datetime) -> _Found:
    """Everyone to follow with a path over the site's nights; nobody without one. And the whole
    lists they come from."""
    to_confirm = mpc_pages.to_confirm(_ask(TO_CONFIRM_URL))
    listed = [o for o in to_confirm if o.mag <= FAINTEST and _rises(o.dec_deg, site)]
    listed.sort(key=lambda o: o.mag)
    neos = {
        w.name: w.sigma_arcsec
        for w in mpc_pages.wanted(_ask(WANTED_URL, _WANTED_FORM | {"date": f"{now:%Y%m%d}"}))
        if _rises(w.dec_deg, site)
    }
    neos = dict(list(neos.items())[:MOST_NEOS])
    orbits = mpc_pages.comets(_ask(COMETS_URL))
    comets = _bright_comets(orbits, now, site)
    place, out = _place(site), []
    for path in _paths([*neos, *comets], place):
        kind = COMET if path.name in comets else NEO
        out.append(_Target(kind, "mpc", path, neos.get(path.name)))
    for o in listed[:MOST_TO_CONFIRM]:
        page = str(_ask(CONFIRM_PATH_URL, _CONFIRM_FORM | place | {"obj": o.name}))
        out += [_Target(NEO, "neocp", path, None) for path in mpc_pages.ephemerides(page)]
    return _Found(
        [t for t in out if t.path.spots],
        [o.name for o in to_confirm],
        [mpc_pages.short_name(o.name) for o in orbits],
    )


def _paths(names: list[str], place: dict[str, str]) -> list[mpc_pages.Path]:
    """The paths of all the names in one request, asked again without a name the MPC does not know:
    for one of them it answers nothing at all."""
    while names:
        form = _PATHS_FORM | place | {"TextArea": "\r\n".join(names)}
        page = str(_ask(PATHS_URL, form))
        lost = mpc_pages.unknown(page)
        if lost not in names:
            return mpc_pages.ephemerides(page)
        names = [n for n in names if n != lost]
    return []


def _rises(dec_deg: float, site: Site) -> bool:
    """It passes over the lowest altitude at the site."""
    return abs(dec_deg - site.latitude) <= ZENITH_MOST_DEG


def _bright_comets(orbits: Sequence[mpc.Orbit], now: datetime, site: Site) -> list[str]:
    """The names of the brightest comets that rise at the site, by the MPC's own magnitude law,
    brightest first. Without the planets' pull: hundredths of a magnitude."""
    alive = [replace(o, perturbed=False) for o in orbits if not _LOST.match(o.name)]
    (seen,) = minor.minor_seen(alive, [now], [None], [_WHOLE_SKY])
    up = [s for s in seen if _rises(s.dec_deg, site)]
    bright = [(s.magnitude, s.designation) for s in up if s.magnitude is not None]
    names = {o.designation: mpc_pages.short_name(o.name) for o in orbits}
    return [names[d] for mag, d in sorted(bright)[:MOST_COMETS] if mag <= FAINTEST]


def _place(site: Site) -> dict[str, str]:
    """Where the site is, to two decimals: a kilometre, as NEOCP Helper sends it."""
    return {
        "long": f"{round(site.longitude, 2) % 360:.2f}",
        "lat": f"{site.latitude:.2f}",
        "alt": f"{site.elevation_m or 0:.0f}",
    }


def _row(site_id: int, t: _Target) -> tuple[object, ...]:
    """A target as its row: the path as instants, degrees, magnitude, motion and uncertainty."""
    path = [
        [iso_z(s.at), s.ra_deg, s.dec_deg, s.mag, s.rate_arcsec_min, s.sigma_arcsec]
        for s in t.path.spots
    ]
    wanted = None if t.path.wanted is None else int(t.path.wanted)
    return (site_id, t.kind, t.source, t.path.name, t.path.title, t.sigma_arcsec, wanted,
            json.dumps(path))  # fmt: skip
