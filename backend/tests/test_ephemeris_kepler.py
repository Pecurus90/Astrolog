"""Il moto a due corpi (`ephemeris/kepler.py`) contro i suoi oracoli: le funzioni di Stumpff
contro la loro serie esatta, posizione e velocita' contro skyfield su ogni conica, il passo
corto contro il moto esatto (Nightly 48778550796: velocita', passo corto e iterazione mai
provati)."""

import datetime as dt
from fractions import Fraction
from math import factorial

import numpy as np
import pytest
from skyfield.api import load, wgs84
from skyfield.constants import GM_SUN_DE440_km3_s2
from skyfield.data.spice import inertial_frames
from skyfield.keplerlib import _KeplerOrbit

from astrolog.ephemeris import bodies, kepler, minor, mpc
from test_ephemeris_minor import DODICI_P, HALE_BOPP, NEOWISE, TSUCHINSHAN, _scarto_arcmin


def _serie(z: float, primo: int) -> float:
    """C(z) = sum (-z)^k / (2k+2)!, S(z) = sum (-z)^k / (2k+3)! (Battin 1999, 4.5), in
    frazioni esatte: 40 termini bastano fino a |z| = 4."""
    return float(sum(Fraction(-z) ** k / factorial(2 * k + primo) for k in range(40)))


@pytest.mark.parametrize("z", [-4.0, -0.5, -0.0999, -1e-8, 0.0, 1e-8, 0.0999, 0.5, 4.0])
def test_stumpff_is_its_series_on_every_side_of_zero(z):
    c, s = kepler.stumpff(np.array([z]))
    assert c[0] == pytest.approx(_serie(z, 2), rel=2e-15, abs=0)
    assert s[0] == pytest.approx(_serie(z, 3), rel=2e-15, abs=0)


def _orbita(o):
    ts = load.timescale(builtin=True)
    orbita = _KeplerOrbit._from_periapsis(  # oracolo dei test
        o.q_au * (1 + o.e), o.e, o.incl_deg, o.node_deg, o.perihelion_arg_deg,
        ts.tt_jd(o.perihelion_jd), GM_SUN_DE440_km3_s2, 10, o.name,
    )  # fmt: skip
    orbita._rotation = inertial_frames["ECLIPJ2000"].T  # pyright: ignore[reportAttributeAccessIssue]
    return orbita, ts


def _loro(o):
    orbita, ts = _orbita(o)
    return lambda giorni: orbita.at(ts.tt_jd(o.perihelion_jd + giorni))


SITO = (45.5, 11.5)
ISTANTI = [  # due frame della stessa notte, uno della notte dopo: un passo esatto per giorno
    dt.datetime(2024, 3, 11, 18, 10, 50, tzinfo=dt.UTC),
    dt.datetime(2024, 3, 11, 23, 40, tzinfo=dt.UTC),
    dt.datetime(2024, 3, 13, 2, 0, tzinfo=dt.UTC),
]


@pytest.mark.parametrize("sito", [None, SITO])
def test_a_comet_without_epoch_is_seen_two_body_from_the_earth_or_a_site(sito):
    """L'orbita senza epoca e' l'adattamento a due corpi dell'MPC: skyfield fa lo stesso conto. Da
    un sito la cometa si sposta di 5" (parallasse); noi e skyfield restiamo entro 0,02"."""
    o = mpc.comet(DODICI_P[:81] + " " * 8 + DODICI_P[89:])
    assert o is not None and not o.perturbed
    orbita, ts = _orbita(o)
    k = bodies.kernel()
    dove = k["earth"] if sito is None else k["earth"] + wgs84.latlon(*sito)
    for istante in ISTANTI:
        ra, dec, _ = dove.at(ts.from_datetime(istante)).observe(k["sun"] + orbita).radec()
        cono = minor.Cone(ra._degrees, dec.degrees, 5.0)
        [visti] = minor.minor_seen([o], [istante], [sito], [cono])
        noi = (visti[0].ra_deg, visti[0].dec_deg)
        assert _scarto_arcmin(noi, (ra._degrees, dec.degrees)) * 60 < 0.1, istante


def test_five_laguerre_steps_reach_position_and_velocity_on_every_conic(monkeypatch):
    """Laguerre-Conway di ordine 5 converge da una partenza grezza (Conway 1986): con cinque passi
    il moto e' gia' esatto; in quattro resta a 1e-5. Ellisse, quasi parabola, iperbole."""
    monkeypatch.setattr(kepler, "_ITERATIONS", 5)
    for riga in (DODICI_P, TSUCHINSHAN, HALE_BOPP, NEOWISE):
        o = mpc.comet(riga)
        assert o is not None
        loro = _loro(o)
        rp, vp = minor.perihelion_states([o])
        for giorni in (-400.0, -30.0, 0.5, 60.0, 900.0):
            r, v = kepler.propagate(rp, vp, np.array([giorni]))
            la = loro(giorni)
            pos, vel = np.asarray(la.position.au), np.asarray(la.velocity.au_per_d)
            assert np.linalg.norm(r[0] - pos) / np.linalg.norm(pos) < 1e-13, (o.name, giorni)
            assert np.linalg.norm(v[0] - vel) / np.linalg.norm(vel) < 1e-13, (o.name, giorni)


@pytest.mark.parametrize("giorni", [0.1, -0.1])
def test_a_short_hop_is_the_exact_motion_to_second_order(giorni):
    """12P al perielio, 0,78 au: in un decimo di giorno il termine lasciato fuori (la derivata
    dell'accelerazione) vale 4e-9 in posizione e 3e-6 in velocita'."""
    o = mpc.comet(DODICI_P)
    assert o is not None
    rp, vp = minor.perihelion_states([o])
    r1, v1 = kepler.hop(rp, vp, giorni)
    r2, v2 = kepler.propagate(rp, vp, np.array([giorni]))
    assert np.linalg.norm(r1 - r2) / np.linalg.norm(r2) < 1e-8
    assert np.linalg.norm(v1 - v2) / np.linalg.norm(v2) < 1e-5
