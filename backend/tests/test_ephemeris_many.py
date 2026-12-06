"""Molti oggetti fissi in un colpo: lo stesso cielo di Skyfield, e le stesse ore di `target_night`.

Il riferimento e' la strada piena di Skyfield (`observe(Star).apparent()`, aberrazione e
deflessione dentro): la rotazione per istante + aberrazione deve restarci entro 1".
"""

import datetime as dt

import numpy as np
import pytest
from skyfield.api import Star, wgs84

from astrolog.clock import night_window
from astrolog.ephemeris import GRID_STEP_MIN, bodies, many
from astrolog.ephemeris.grid import night_grid
from astrolog.ephemeris.sun import Sky, night_bands, sky_spans
from astrolog.ephemeris.target import Night, Target, target_night

LAT, LON, FUSO, NOTTE = 45.8489, 11.5686, "Europe/Rome", "2026-12-15"
ARCSEC = 1 / 3600


def _notte():
    inizio, ore = night_window(NOTTE, FUSO)
    return inizio, ore, night_grid(inizio, hours=ore, step_min=GRID_STEP_MIN)


def _cielo(n):
    rng = np.random.default_rng(7)
    ra = rng.uniform(0, 360, n)
    dec = np.degrees(np.arcsin(rng.uniform(-1, 1, n)))
    return ra, dec


def _skyfield(ra, dec, istanti):
    sito = bodies.kernel()["earth"] + wgs84.latlon(LAT, LON)
    visto = sito.at(bodies.as_times(istanti)).observe(Star(ra_hours=ra / 15, dec_degrees=dec))  # pyright: ignore[reportAttributeAccessIssue]
    alt, az, _ = visto.apparent().altaz()
    ha, _, _ = visto.apparent().hadec()
    return np.asarray(alt.degrees), np.asarray(az.degrees), np.asarray(ha.hours) * 15


def test_the_altitude_of_many_objects_is_skyfields_within_one_arcsecond():
    _, _, istanti = _notte()
    ra, dec = _cielo(25)

    cielo = many.fixed_altaz_many(ra, dec, istanti, LAT, LON)

    assert cielo.alt.shape == (len(istanti), 25)
    for k in range(25):
        alt, az, ha = _skyfield(ra[k], dec[k], istanti)
        assert np.max(np.abs(cielo.alt[:, k] - alt)) <= ARCSEC
        alto = np.abs(alt) < 80  # vicino allo zenit l'azimut non e' definito
        dz = (cielo.az[alto, k] - az[alto] + 180) % 360 - 180
        assert np.max(np.abs(dz) * np.cos(np.radians(alt[alto]))) <= ARCSEC
        dh = (cielo.ha[:, k] - ha + 180) % 360 - 180
        assert np.max(np.abs(dh) * np.cos(np.radians(dec[k]))) <= ARCSEC


def test_hour_angles_stay_between_minus_and_plus_half_a_turn():
    _, _, istanti = _notte()
    ra, dec = _cielo(40)

    ha = many.fixed_altaz_many(ra, dec, istanti, LAT, LON).ha

    assert np.all(ha >= -180)
    assert np.all(ha < 180)


def test_no_objects_give_empty_columns():
    _, _, istanti = _notte()

    cielo = many.fixed_altaz_many(np.array([]), np.array([]), istanti, LAT, LON)

    assert cielo.alt.shape == (len(istanti), 0)


def test_blocks_give_the_same_numbers_as_one_pass(monkeypatch):
    _, _, istanti = _notte()
    ra, dec = _cielo(30)
    intero = many.fixed_altaz_many(ra, dec, istanti, LAT, LON)

    monkeypatch.setattr(many, "_BLOCK", 7)
    a_pezzi = many.fixed_altaz_many(ra, dec, istanti, LAT, LON)

    assert np.array_equal(intero.alt, a_pezzi.alt)
    assert np.array_equal(intero.ha, a_pezzi.ha)


@pytest.mark.parametrize("minima", [0.0, 20.0, 30.0, 55.0])
@pytest.mark.parametrize("cielo", [Sky.DARK, Sky.NAUTICAL])
def test_visible_seconds_of_many_are_target_nights_to_the_second(minima, cielo):
    """Stessi bordi interpolati, stessi tratti di cielo: ogni oggetto conta come uno solo."""
    inizio, ore, istanti = _notte()
    fasce = sky_spans(night_bands(inizio, LAT, LON, hours=ore), cielo)
    ra, dec = _cielo(30)
    alt = many.fixed_altaz_many(ra, dec, istanti, LAT, LON).alt

    secondi = many.visible_s_many(istanti, alt - minima, fasce)

    notte = Night(inizio, ore, LAT, LON)
    for k in range(30):
        uno = target_night(
            Target(float(ra[k]), float(dec[k])), notte, sky=fasce, min_altitude_deg=minima,
            horizon=None,
        )  # fmt: skip
        assert abs(int(secondi[k]) - uno.visible_s) <= 1


def test_a_horizon_profile_is_read_like_the_site_reads_it():
    """Il profilo del sito e' una spezzata modulo un giro (`horizon.altitude_at`)."""
    from astrolog.ephemeris.horizon import altitude_at

    punti = [(0.0, 10.0), (90.0, 40.0), (200.0, 5.0), (360.0, 10.0)]
    az = np.array([0.0, 45.0, 90.0, 145.0, 359.5, 360.0])

    muro = many.horizon_many(punti, az)

    assert muro.tolist() == pytest.approx([altitude_at(punti, a) for a in az.tolist()])


def test_an_instant_without_a_zone_is_refused():
    istante = dt.datetime(2026, 12, 15, 22)
    with pytest.raises(ValueError):
        many.fixed_altaz_many(np.array([10.0]), np.array([20.0]), [istante], LAT, LON)
