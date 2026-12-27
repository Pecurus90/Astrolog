"""The AAVSO's campaigns into `campaigns`: which stars the Target Tool asks for, how often, in which
filters, and when anybody last observed each. Read with the user's own key."""

import json
import re
import sqlite3
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime

from .. import net
from ..clock import iso_z
from ..db import config, troubles
from ..db.troubles import What
from . import lists, newcomers

KIND = "campagna"  # the blocks' kind, the plugin's word for it
# Who the list comes from.
CREDIT = "AAVSO Target Tool"  # [C targettool.aavso.org]
NAME = "AAVSO Target Tool"  # the service as the user knows it
# The service, for programs, version 1. [C AAVSO Target Tool API v1.0.0]
_API = "https://targettool.aavso.org/TargetTool/api/v1/"
# The campaigns, one row a star and a filter: no place is sent, AstroLog looks at its own sky.
TARGETS_URL = _API + "targets"
# The account's own telescope: a short answer, enough to know the key.
CHECK_URL = _API + "telescope"
# The service's fixed password: the key is the user name. [C the same]
_PASSWORD = "api_token"  # noqa: S105 - a public word
# Somebody observes them every night: read again each day.
EVERY_DAYS = 1  # [T] the last observation of each decides who comes first
# A filter each, the Target Tool's words; its others are the eye's and the spectroscope's.
BANDS = ("U", "B", "V", "R", "I")  # [C AAVSO Target Tool API: filter]
# A page of apology is an answer too: fewer stars than this is not the list.
LEAST_STARS = 80  # [T] a fifth of what it holds
# A notice in the text: its title and its address. [C AAVSO Target Tool API: other_info]
_LINK = re.compile(r"\[\[(.*?)\s+(https?:\S+?)\]\]")  # one is written without its slashes
# Said of the older notices linked after it, or on its line: not of the campaign.
_OLD = re.compile(
    r"\s*-?\s*(?:(?:the following are )?(?:not|no longer) (?:active|current)|completed/postponed)"
    r"\b\s*[:-]?\s*",
    re.IGNORECASE,
)
# Said of a star to be followed for hours, not measured once.
_SERIES = re.compile(r"time.?series|light.?curve|cadence\s*<\s*\d+\s*min", re.IGNORECASE)
# One measure a night is enough where it is said too: "nightly snapshot or time series".
_ONCE = re.compile(r"snapshot", re.IGNORECASE)
# Only these are shown as links: the text is written by hand, by anybody of the service.
_OWN = re.compile(r"https?://(?:www\.)?aavso\.org/")

_fetch = net.fetch


@dataclass(frozen=True, slots=True, kw_only=True)
class Campaign:
    """A star the AAVSO asks for."""

    name: str
    ra_deg: float
    dec_deg: float
    type: str
    mag_max: float  # at its brightest
    mag_min: float | None  # None: not said
    cadence_d: float  # observations wanted every so many days
    series: bool  # followed for hours, not measured once
    period_d: float | None  # None: not said
    priority: bool
    note: str  # what the AAVSO writes of it, without its links
    notice: str | None  # the title of the notice that asks for it
    notice_url: str | None
    last: Mapping[str, str | None]  # filter -> anybody's last observation, UTC; None: never


def _asked(url: str, key: str) -> object:
    """An answer of the service to a key."""
    return _fetch(url, auth=(key, _PASSWORD))


def check_key(key: str) -> str:
    """Whether the service knows the key: 'ok', or how the call failed."""
    answer, failure = net.ask_why(lambda url: _asked(url, key), CHECK_URL)
    if failure is not None:
        return failure
    return "ok" if isinstance(answer, dict) and "latitude" in answer else "bad_answer"


def _instant(seconds: object) -> str | None:
    """A Unix time as the app writes an instant; None: nobody ever observed it."""
    return iso_z(datetime.fromtimestamp(float(str(seconds)), UTC)) if seconds else None


def _said(text: str) -> tuple[str, str | None, str | None]:
    """The text without its links, in one line, and the first link of the AAVSO: title, address.
    Not active is kept only when the first notice, the newest, is."""
    title, url = next(((t, u) for t, u in _LINK.findall(text) if _OWN.match(u)), (None, None))
    first = _LINK.search(text)
    head = text if first is None else text[: first.end()] + text[first.end() :].partition("\n")[0]
    note = " ".join(_OLD.sub(" ", _LINK.sub(" ", text)).split())
    if _OLD.search(head):
        note = f"{note}; not active" if note else "not active"
    return note, title, url


def _name(r: Mapping[str, object]) -> str:
    """The star's name as a row has it, one space between its words."""
    return " ".join(str(r["star_name"]).split())


def _known(r: Mapping[str, object]) -> tuple[bool, bool, str]:
    """First the name a variable star is known by, 'V452 Vul', then a nova's or a survey's."""
    name, sky = _name(r), str(r.get("constellation"))
    return not name.endswith(f" {sky}"), sky not in name.split(), name


def _stars(rows: Sequence[Mapping[str, object]]) -> list[list[Mapping[str, object]]]:
    """The rows of each star: the service has some under two names, at the same place."""
    named: dict[str, list[Mapping[str, object]]] = {}
    for r in rows:
        named.setdefault(str(r.get("star_name")), []).append(r)
    out: list[tuple[set[tuple[str, str]], list[Mapping[str, object]]]] = []
    for mine in named.values():
        places = {(str(r.get("ra")), str(r.get("dec"))) for r in mine}
        twin = next((o for o in out if o[0] & places), None)
        if twin is None:
            out.append((places, mine))
        else:
            twin[0].update(places)
            twin[1].extend(mine)
    return [mine for _, mine in out]


def _campaign(rows: Sequence[Mapping[str, object]]) -> Campaign:
    """One star from its rows, one a filter: the shortest cadence, wanted first if any row is.
    KeyError, TypeError or ValueError: a row without what a plan needs."""
    one = min(rows, key=_known)
    name = _name(one)
    note, title, url = _said(str(one["other_info"] or ""))
    others = dict.fromkeys(_name(r) for r in rows if _name(r) != name)
    note = " ".join([note, *(f"= {o}" for o in others if o.lower() not in note.lower())]).strip()
    faint, period = one["min_mag"], one["period"]
    cadence_d = min(float(str(r["obs_cadence"])) for r in rows)
    return Campaign(
        name=name,
        ra_deg=float(str(one["ra"])) % 360,
        dec_deg=float(str(one["dec"])),
        type=str(one["var_type"] or ""),
        mag_max=float(str(one["max_mag"])),
        mag_min=None if faint is None else float(str(faint)),
        cadence_d=cadence_d,
        series=cadence_d < 1 or (_SERIES.search(note) is not None and not _ONCE.search(note)),
        period_d=float(str(period)) if period else None,
        priority=any(r["priority"] is True for r in rows),
        note=note,
        notice=title,
        notice_url=url,
        last={
            b: _instant(
                max(float(str(r["last_data_point"] or 0)) for r in rows if r["filter"] == b)
            )
            for b in dict.fromkeys(str(r["filter"]) for r in rows)
        },
    )


def campaigns(answer: object) -> list[Campaign]:
    """Every star asked in a filter of a camera. ValueError when too few: a changed format or a
    page that is not the list."""
    rows = answer.get("targets") if isinstance(answer, dict) else None
    if not isinstance(rows, list):
        raise ValueError("AAVSO: non e' l'elenco")
    asked = [r for r in rows if isinstance(r, dict) and r.get("filter") in BANDS]
    found = []
    for mine in _stars(asked):
        try:
            found.append(_campaign(mine))
        except (KeyError, TypeError, ValueError):
            continue
    if len(found) < LEAST_STARS:
        raise ValueError(f"solo {len(found)} campagne")
    return found


def _read(conn: sqlite3.Connection) -> list[Campaign]:
    """The list as the service has it now; without a key it is refused."""
    key = config.read(conn).campaigns_key
    if not key:
        raise lists.StoppedError(net.Failure.REFUSED)
    answer, failure, refused = net.ask_told(lambda url: _asked(url, key), TARGETS_URL)
    if refused or failure is None:
        troubles.note(conn, What.KEY, NAME, wrong=refused)
    if failure is not None:
        raise lists.StoppedError(failure)
    return campaigns(answer)


# Writes one campaign; its id stays, a saved plan names it.
_UPSERT = """
INSERT INTO campaigns (name, ra_deg, dec_deg, type, mag_max, mag_min, cadence_d, series, period_d,
                       priority, note, notice, notice_url)
VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
ON CONFLICT (name) DO UPDATE SET ra_deg = excluded.ra_deg, dec_deg = excluded.dec_deg,
  type = excluded.type, mag_max = excluded.mag_max, mag_min = excluded.mag_min,
  cadence_d = excluded.cadence_d, series = excluded.series, period_d = excluded.period_d,
  priority = excluded.priority, note = excluded.note,
  notice = excluded.notice, notice_url = excluded.notice_url
"""
# Takes out those the service no longer asks for, their filters with them.
_DROP = "DELETE FROM campaigns WHERE name NOT IN (SELECT value FROM json_each(?))"
# The filters of every campaign, written again whole.
_FILTER = (
    "INSERT INTO campaign_filters (campaign_id, band, last_at)"
    " SELECT id, ?, ? FROM campaigns WHERE name = ?"
)


def write(conn: sqlite3.Connection, found: Sequence[Campaign]) -> None:
    """The copy becomes the list. Caller's transaction."""
    rows = [
        (c.name, c.ra_deg, c.dec_deg, c.type, c.mag_max, c.mag_min, c.cadence_d, c.series,
         c.period_d, c.priority, c.note, c.notice, c.notice_url)
        for c in found
    ]  # fmt: skip
    newcomers.meet(conn, KIND, [c.name for c in found], datetime.now(UTC))
    conn.executemany(_UPSERT, rows)
    conn.execute(_DROP, (json.dumps([c.name for c in found]),))
    conn.execute("DELETE FROM campaign_filters")
    conn.executemany(_FILTER, [(b, at, c.name) for c in found for b, at in c.last.items()])


def forget(conn: sqlite3.Connection) -> None:
    """Without a key the list goes too: nobody would read it again. Caller's transaction."""
    conn.execute("DELETE FROM campaigns")
    newcomers.forget(conn, KIND)
    conn.execute("DELETE FROM research_lists WHERE key = ?", (LIST.key,))
    troubles.over(conn, What.KEY, NAME)


# The campaigns as `research.lists` downloads them.
LIST = lists.Listed(
    "campaigns", KIND, CREDIT, EVERY_DAYS, _read, write, "SELECT COUNT(*) FROM campaigns"
)
