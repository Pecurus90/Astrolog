"""La cupola gira come il cielo di Skyfield: stelle e corpi, anche fra un campione e l'altro."""

import datetime as dt

import numpy as np
import pytest
from skyfield.api import Star, wgs84

from astrolog.ephemeris import DOME_STEP_MIN, bodies, dome

SITI = [(45.5, 11.5), (-36.85, 174.76), (69.6, 18.9)]
INIZIO = dt.datetime(2026, 12, 28, 11, 0, tzinfo=dt.UTC)
STELLE = {"Polaris": (37.955, 89.264), "Sirius": (101.287, -16.716), "Acrux": (186.65, -63.099)}


def _versore(ra, dec):
    a, d = np.radians(ra), np.radians(dec)
    return np.array([np.cos(d) * np.cos(a), np.cos(d) * np.sin(a), np.sin(d)])


def _gira(q, v):
    """Il quaternione x, y, z, w applicato a un vettore: la formula che usa three.js."""
    asse, w = np.array(q[:3]), q[3]
    t = 2 * np.cross(asse, v)
    return v + w * t + np.cross(asse, t)


def _fra(a, b, k):
    """slerp, come three.js fra due campioni."""
    a, b = np.array(a), np.array(b)
    angolo = np.arccos(np.clip(a @ b, -1, 1))
    return (np.sin((1 - k) * angolo) * a + np.sin(k * angolo) * b) / np.sin(angolo)


def _verso(alt, az):
    """Altezza e azimut negli assi della cupola: est, alto, sud."""
    h, a = np.radians(alt), np.radians(az)
    return np.array([np.cos(h) * np.sin(a), np.sin(h), -np.cos(h) * np.cos(a)])


def _scarto_deg(a, b):
    return np.degrees(np.arccos(np.clip(a @ b / np.linalg.norm(a) / np.linalg.norm(b), -1, 1)))


@pytest.mark.parametrize("sito", SITI)
@pytest.mark.parametrize("stella", STELLE)
@pytest.mark.parametrize("k", [0.0, 0.5])
def test_the_dome_puts_a_star_where_skyfield_does(sito, stella, k):
    """Entro 0,01 gradi: l'aberrazione (20") e' il solo scarto, invisibile su una cupola."""
    notte = dome.night(INIZIO, *sito, hours=24)
    istante = notte.instants[20] + dt.timedelta(minutes=DOME_STEP_MIN * k)
    ra, dec = STELLE[stella]
    qui = bodies.kernel()["earth"] + wgs84.latlon(*sito)
    star = Star(ra_hours=ra / 15, dec_degrees=dec)
    alt, az, _ = qui.at(bodies.as_times([istante])).observe(star).apparent().altaz()

    visto = _gira(_fra(notte.turns[20], notte.turns[21], k), _versore(ra, dec))

    assert _scarto_deg(visto, _verso(alt.degrees[0], az.degrees[0])) < 0.01


@pytest.mark.parametrize("sito", SITI)
@pytest.mark.parametrize("corpo", ["sun", "moon", "mercury", "venus", "mars", "jupiter", "saturn",
                                   "uranus", "neptune"])  # fmt: skip
def test_the_dome_puts_every_body_where_skyfield_does(sito, corpo):
    """Anche a meta' fra due campioni, dove la Luna si e' mossa: entro 0,01 gradi, un
    cinquantesimo del suo disco."""
    notte = dome.night(INIZIO, *sito, hours=24)
    ra, dec = notte.tracks[corpo]
    istante = notte.instants[20] + dt.timedelta(minutes=DOME_STEP_MIN / 2)
    alt = bodies.body_altitudes(corpo, [istante], *sito)[0]
    az = bodies.body_azimuths(corpo, [istante], *sito)[0]

    meta = _versore(ra[20], dec[20]) + _versore(ra[21], dec[21])
    visto = _gira(_fra(notte.turns[20], notte.turns[21], 0.5), meta)

    assert _scarto_deg(visto, _verso(alt, az)) < 0.01


@pytest.mark.parametrize("ore", [23, 24, 25])
def test_the_dome_covers_the_real_night(ore):
    """Da mezzogiorno a mezzogiorno, anche la notte in cui cambia l'ora; campioni vicini non si
    girano dall'altra parte, o fra i due il cielo farebbe il giro lungo."""
    notte = dome.night(INIZIO, 45.5, 11.5, hours=ore)

    assert notte.instants[0] == INIZIO
    assert notte.instants[-1] == INIZIO + dt.timedelta(hours=ore)
    assert len(notte.turns) == len(notte.instants)
    assert all(len(ra) == len(dec) == len(notte.instants) for ra, dec in notte.tracks.values())
    assert all(np.dot(a, b) > 0.9 for a, b in zip(notte.turns, notte.turns[1:], strict=False))
