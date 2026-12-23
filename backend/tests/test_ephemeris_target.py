"""Quanto sale un oggetto stanotte: altezza, culminazione, punto piu' alto nel buio, ore visibili.

La fonte e' l'USNO, Astronomical Applications, API `celnav` versione 4.0.1, letta il 5/12/2026:
`https://aa.usno.navy.mil/api/celnav?date=2026-12-21&time=23:00&coords=38.89,-77.03`. Per ogni
stella da' l'altezza calcolata `hc` (senza rifrazione, come le nostre), l'angolo orario di
Greenwich `gha` e la declinazione apparente `dec`. Le coordinate J2000 sono di Hipparcos (van
Leeuwen 2007, A&A 474, 653), senza il moto proprio: un catalogo dell'app non lo porta, e in 27 anni
Capella si sposta di 11,6" -- da qui i 20" ammessi sull'altezza.
"""

import datetime as dt
import math

import pytest

from astrolog.clock import night_window
from astrolog.ephemeris import many
from astrolog.ephemeris.sun import Sky, night_bands, sky_spans, sun_events
from astrolog.ephemeris.target import Night, Target, target_night


def hms(h, m, s):
    return (h + m / 60 + s / 3600) * 15


def dms(d, m, s):
    return d + m / 60 + s / 3600


VEGA = Target(hms(18, 36, 56.33635), dms(38, 47, 1.2802))
CAPELLA = Target(hms(5, 16, 41.35871), dms(45, 59, 52.7693))
POLARIS = Target(hms(2, 31, 49.09), dms(89, 15, 50.8))

LAT, LON, FUSO, NOTTE = 38.89, -77.03, "America/New_York", "2026-12-21"
ISTANTE = dt.datetime(2026, 12, 21, 23, tzinfo=dt.UTC)

# (stella, hc, gha, dec apparente) dalla risposta celnav
CELNAV = [
    (VEGA, 30.583417, 156.069878, 38.809118),
    (CAPELLA, 32.318388, 355.844048, 46.025142),
    (POLARIS, 39.296765, 28.318605, 89.381225),
]

# [C IAU 1982, Meeus, Astronomical Algorithms, ch. 12: 360.98564736629 gradi per giorno]
SIDEREO_GRADI_ORA = 360.98564736629 / 24


def notte_di(stella, minima=30.0, orizzonte=None, cielo=Sky.DARK):
    inizio, ore = night_window(NOTTE, FUSO)
    fasce = night_bands(inizio, LAT, LON, hours=ore)
    return target_night(
        stella,
        Night(inizio, ore, LAT, LON),
        sky=sky_spans(fasce, cielo),
        min_altitude_deg=minima,
        horizon=orizzonte,
    ), fasce


@pytest.mark.parametrize(("stella", "hc", "gha", "dec"), CELNAV)
def test_the_altitude_of_a_star_is_the_usno_one_within_twenty_arcseconds(stella, hc, gha, dec):
    (alt,), _, _ = many.fixed_altaz(stella.ra_deg, stella.dec_deg, [ISTANTE], LAT, LON)

    assert abs(alt - hc) * 3600 <= 20


# Moto proprio in ascensione retta, mas/anno (Hipparcos 2007): vicino al polo pochi mas spostano
# di secondi la culminazione, 27 anni a 89 gradi sono 6,2 s per Polaris.
MOTO_AR = {VEGA: 200.94, CAPELLA: 75.52, POLARIS: 44.48}


def deriva_s(stella):
    anni = (ISTANTE.year - 2000) + 1
    return MOTO_AR[stella] / 1000 * anni / math.cos(math.radians(stella.dec_deg)) / 15


@pytest.mark.parametrize(("stella", "hc", "gha", "dec"), CELNAV)
def test_the_transit_is_when_the_usno_hour_angle_says_within_five_seconds(stella, hc, gha, dec):
    """Culmina quando l'angolo orario locale passa zero: dall'angolo dell'USNO alle 23:00 UT,
    indietro o avanti al passo del tempo siderale. Oltre i 5 s, solo il moto proprio."""
    locale = (gha + LON + 180) % 360 - 180
    atteso = ISTANTE - dt.timedelta(hours=locale / SIDEREO_GRADI_ORA)

    notte, _ = notte_di(stella)

    assert notte.transit is not None
    assert abs((notte.transit - atteso).total_seconds()) <= 5 + deriva_s(stella)


def test_a_star_culminating_in_the_dark_rises_as_high_as_the_meridian_allows():
    """Capella culmina a mezzanotte di dicembre: il punto piu' alto del buio e' la culminazione,
    90 - |latitudine - declinazione| (declinazione apparente dell'USNO), entro un primo."""
    notte, _ = notte_di(CAPELLA)

    assert notte.highest is not None
    assert abs(notte.highest.altitude_deg - (90 - abs(LAT - 46.025142))) * 60 <= 1
    assert abs((notte.highest.at - notte.transit).total_seconds()) <= 60


def test_a_star_culminating_in_daylight_is_highest_where_the_dark_begins():
    """Vega culmina alle 12:44 di Washington: nel buio e' piu' alta al suo inizio, e quello e'
    il numero che serve a chi riprende, non la culminazione."""
    notte, fasce = notte_di(VEGA)

    assert notte.highest is not None
    assert notte.highest.at == sun_events(fasce).astronomical_dusk
    assert notte.highest.altitude_deg < 90 - abs(LAT - 38.809118) - 10


def test_a_star_that_never_sets_is_visible_the_whole_dark():
    """Polaris da Washington sta a 39 gradi tutta la notte: visibile quanto dura il buio."""
    notte, fasce = notte_di(POLARIS)

    ((da, a),) = sky_spans(fasce, Sky.DARK)
    assert notte.visible == ((da, a),)
    assert notte.visible_s == round((a - da).total_seconds())


def test_a_star_that_never_reaches_the_minimum_altitude_has_no_visible_hours():
    """Un oggetto a -60 gradi da Washington non arriva a 30: zero ore, ma il punto piu' alto si
    dice lo stesso, perche' e' quanto poco sale."""
    notte, _ = notte_di(Target(hms(5, 0, 0), -60.0))

    assert notte.visible == ()
    assert notte.visible_s == 0
    assert notte.highest is not None
    assert notte.highest.altitude_deg < 0


def test_the_visible_stretch_ends_where_the_star_crosses_the_minimum():
    """Vega scende nel buio: il tratto visibile finisce dove passa i 20 gradi, non al campione
    prima."""
    notte, fasce = notte_di(VEGA, minima=20.0)

    ((da, a),) = notte.visible
    (alt,), _, _ = many.fixed_altaz(VEGA.ra_deg, VEGA.dec_deg, [a], LAT, LON)
    assert da == sun_events(fasce).astronomical_dusk
    assert abs(alt - 20) <= 0.05


def test_a_horizon_higher_than_the_minimum_wins_in_its_direction():
    """Il minimo per direzione e' il piu' alto fra orizzonte e altezza minima (planner.md): un
    muro a 50 gradi tutto intorno vale quanto un'altezza minima di 50."""
    con_muro, _ = notte_di(CAPELLA, orizzonte=lambda _az: 50.0)
    con_minima, _ = notte_di(CAPELLA, minima=50.0)

    assert con_muro.visible == con_minima.visible
    assert 0 < con_muro.visible_s < notte_di(CAPELLA)[0].visible_s


def test_the_horizon_is_read_in_the_direction_the_star_stands():
    """Capella culmina a nord dello zenit: prima sta a est, dopo a ovest. Un muro a 85 gradi solo
    a est (azimut sotto 180) la nasconde fino alla culminazione, e a ovest non cambia niente."""
    muro_a_est, _ = notte_di(CAPELLA, orizzonte=lambda az: 85.0 if az < 180 else None)
    libero, _ = notte_di(CAPELLA)

    ((da, a),) = muro_a_est.visible
    assert muro_a_est.transit is not None
    assert abs((da - muro_a_est.transit).total_seconds()) <= 180
    assert a == libero.visible[-1][1]


def test_a_horizon_lower_than_the_minimum_changes_nothing():
    con_muro, _ = notte_di(CAPELLA, orizzonte=lambda _az: 10.0)
    senza, _ = notte_di(CAPELLA)

    assert con_muro == senza


def test_where_the_horizon_was_not_measured_only_the_minimum_counts():
    """Un orizzonte che non dice niente a un azimut (`None`) e' cielo libero, non zero gradi."""
    con_buchi, _ = notte_di(CAPELLA, orizzonte=lambda _az: None)

    assert con_buchi == notte_di(CAPELLA)[0]


def test_the_nautical_twilight_lets_more_hours_in_than_the_dark():
    """Per la banda stretta il Planner ammette il crepuscolo nautico: Polaris ha piu' ore."""
    buio, _ = notte_di(POLARIS)
    nautico, _ = notte_di(POLARIS, cielo=Sky.NAUTICAL)

    assert nautico.visible_s > buio.visible_s


def test_without_dark_there_is_no_highest_point_nor_visible_hours():
    """Senza buio stanotte non c'e' un punto piu' alto del buio: si dice, non si inventa."""
    inizio, ore = night_window(NOTTE, FUSO)

    notte = target_night(
        CAPELLA, Night(inizio, ore, LAT, LON), sky=[], min_altitude_deg=30.0, horizon=None
    )

    assert notte.highest is None
    assert notte.visible == ()
    assert notte.transit is not None


def test_every_instant_is_in_the_nights_own_zone_and_a_transit_outside_is_none():
    """Un fuso che nessun computer ha: l'istante porta quello della notte, non quello locale."""
    inizio, ore = night_window(NOTTE, FUSO)
    lontano = dt.timezone(dt.timedelta(hours=5, minutes=17))
    notte = Night(inizio.astimezone(lontano), ore, LAT, LON)
    cielo = sky_spans(night_bands(inizio, LAT, LON, hours=ore), Sky.DARK)
    uno = target_night(CAPELLA, notte, sky=cielo, min_altitude_deg=30.0, horizon=None)
    assert uno.transit is not None and uno.highest is not None
    assert {t.tzinfo for t in (uno.transit, uno.highest.at, *uno.visible[0])} == {lontano}

    corta = Night(inizio, 1, LAT, LON)
    assert (
        target_night(CAPELLA, corta, sky=cielo, min_altitude_deg=30.0, horizon=None).transit is None
    )


def test_the_star_is_asked_once_for_the_whole_night(monkeypatch):
    chiamate = []
    vera = many.fixed_altaz

    def contata(*args, **kwargs):
        chiamate.append(1)
        return vera(*args, **kwargs)

    monkeypatch.setattr(many, "fixed_altaz", contata)
    notte_di(CAPELLA)

    assert len(chiamate) == 1
