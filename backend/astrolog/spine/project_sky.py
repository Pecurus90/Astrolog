"""A project's sky on one night at the home site: what its filters allow and where the Moon lets
it shoot (planner.md, "La pagina Progetti"). Shared by its next night and its tonight."""

import datetime as dt
import sqlite3
from dataclasses import dataclass

from ..clock import midnight_of, night_window
from ..db import config
from ..ephemeris import moon, sun
from ..ephemeris.target import Night, Target, TargetNight, target_night
from ..site_of import Site
from ..vocab.filters import MoonBand
from . import project_seasons

Span = tuple[dt.datetime, dt.datetime]


@dataclass(frozen=True, slots=True)
class Ask:
    """What one project's night depends on."""

    target: Target
    sky: sun.Sky
    avoid: tuple[tuple[int, int], ...]  # (distance, half days) of each band of its filters

    def apart_deg(self, age: float) -> float:
        """The most lenient band that night: one of its filters can shoot."""
        return min(moon.avoidance_deg(d, w, age) for d, w in self.avoid)


def ask_of(target: Target, bands: frozenset[MoonBand] | None, prefs: config.Preferences) -> Ask:
    """What a project asks of a night: its target, darkest twilight allowed, Moon rule per band."""
    avoid = tuple(config.moon_avoidance(prefs, b) for b in sorted(bands or {MoonBand.BROAD}))
    return Ask(target, project_seasons.darkest(bands, prefs), avoid)


class Nights:
    """One site's nights, shared by every project of the round: the Sun and the Moon are the
    expensive part."""

    def __init__(self, site: Site, prefs: config.Preferences) -> None:
        """Keeps the site, the Moon floor, the minimum altitude and the edges; starts an empty
        cache."""
        self.site = site
        self.floor = config.moon_rule(prefs).floor_deg
        self.min_alt = prefs.planner_alt_deg
        self.horizon, self.ceiling = site.horizon_at(), site.ceiling_at()
        self.cache: dict[str, tuple[Night, list[sun.SkyBand], moon.MoonNight, float]] = {}

    def of(self, day: str) -> tuple[Night, list[sun.SkyBand], moon.MoonNight, float]:
        """A night at the site, computed once: window, twilight bands, Moon track and Moon age."""
        if day not in self.cache:
            s = self.site
            start, hours = night_window(day, s.timezone)
            bands = sun.night_bands(start, s.latitude, s.longitude, hours=hours)
            track = moon.night_track(start, s.latitude, s.longitude, hours=hours)
            age = moon.ages_days([self._midnight(day, start)])[0]
            self.cache[day] = (Night(start, hours, s.latitude, s.longitude), bands, track, age)
        return self.cache[day]

    def _midnight(self, day: str, start: dt.datetime) -> dt.datetime:
        """The site's midnight of a night date, or the window's start without a zone."""
        return midnight_of(day, self.site.timezone) or start

    def moon_apart_deg(self, target: Target, day: str) -> float:
        """At local midnight: the instant the Moon's rule is read at."""
        night = self.of(day)[0]
        site = (self.site.latitude, self.site.longitude)
        at = self._midnight(day, night.start)
        return moon.separations_deg([at], target.ra_deg, target.dec_deg, site)[0]

    def seen(self, ask: Ask, day: str) -> TargetNight:
        """Far enough from the Moon at midnight, the whole allowed sky; nearer, only where the
        Moon is under the rule's floor (ADR 0034)."""
        night, bands, track, age = self.of(day)
        sky = sun.sky_spans(bands, ask.sky)
        if self.moon_apart_deg(ask.target, day) < ask.apart_deg(age):
            sky = moon.dark_spans(track, sky, self.floor).moonless
        return target_night(
            ask.target,
            night,
            sky=sky,
            min_altitude_deg=self.min_alt,
            horizon=self.horizon,
            ceiling=self.ceiling,
        )

    def sun_down(self, day: str) -> list[Span]:
        """The Sun under the horizon: civil twilight and darker."""
        return sun.sky_spans(self.of(day)[1], sun.Sky.CIVIL)


def running(conn: sqlite3.Connection) -> list[int]:
    """The running projects, as `project_ahead` wrote them."""
    return [
        r[0] for r in conn.execute("SELECT project_id FROM project_ahead WHERE grp = 'running'")
    ]
