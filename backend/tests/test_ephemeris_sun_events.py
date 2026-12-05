"""Gli orari del Sole come istanti: tramonto, i tre crepuscoli, alba; e le ore di buio.

La fonte e' l'USNO, Astronomical Applications, API `rstt/oneday` versione 4.0.1, letta il
5/12/2026: `https://aa.usno.navy.mil/api/rstt/oneday?date=<giorno>&coords=<lat>,<lon>&tz=<ore>`.
Il nautico e l'astronomico, che l'API non da', vengono dalla tabella annuale dell'USNO, stessa
data: `https://aa.usno.navy.mil/calculated/rstt/year?year=2026&task=3` (4 per l'astronomico),
con `lat=38.89&lon=-77.03&tz=5&tz_sign=-1`.
L'USNO arrotonda al minuto: lo scarto ammesso e' mezzo minuto piu' 5 s di modello (contratto,
"Uguale a un'altra effemeride seria").

Il giorno dell'USNO e' di calendario, la notte dell'app va da mezzogiorno a mezzogiorno: gli
orari della sera stanno nella notte di quel giorno, quelli del mattino nella notte prima.
"""

import datetime as dt
from zoneinfo import ZoneInfo

import pytest

from astrolog.clock import night_window
from astrolog.ephemeris.sun import Sky, SkyBand, night_bands, sky_spans, sun_events

TOLLERANZA_S = 35

# (luogo, lat, lon, fuso, giorno USNO, evento, ora USNO). Fuori dall'ora legale: tz fisso = fuso.
USNO = [
    ("Washington", 38.89, -77.03, "America/New_York", "2026-12-21", "civil_dawn", "06:53"),
    ("Washington", 38.89, -77.03, "America/New_York", "2026-12-21", "sunrise", "07:23"),
    ("Washington", 38.89, -77.03, "America/New_York", "2026-12-21", "sunset", "16:50"),
    ("Washington", 38.89, -77.03, "America/New_York", "2026-12-21", "civil_dusk", "17:19"),
    ("Washington", 38.89, -77.03, "America/New_York", "2026-12-21", "nautical_dawn", "06:20"),
    ("Washington", 38.89, -77.03, "America/New_York", "2026-12-21", "nautical_dusk", "17:53"),
    ("Washington", 38.89, -77.03, "America/New_York", "2026-12-21", "astronomical_dawn", "05:47"),
    ("Washington", 38.89, -77.03, "America/New_York", "2026-12-21", "astronomical_dusk", "18:25"),
    ("Citta' del Capo", -33.92, 18.42, "Africa/Johannesburg", "2026-06-21", "civil_dawn", "07:24"),
    ("Citta' del Capo", -33.92, 18.42, "Africa/Johannesburg", "2026-06-21", "sunrise", "07:51"),
    ("Citta' del Capo", -33.92, 18.42, "Africa/Johannesburg", "2026-06-21", "sunset", "17:45"),
    ("Citta' del Capo", -33.92, 18.42, "Africa/Johannesburg", "2026-06-21", "civil_dusk", "18:13"),
    ("Tromso", 69.65, 18.96, "Europe/Oslo", "2026-12-21", "civil_dawn", "09:31"),
    ("Tromso", 69.65, 18.96, "Europe/Oslo", "2026-12-21", "civil_dusk", "13:53"),
]

_MATTINO = {"sunrise", "civil_dawn", "nautical_dawn", "astronomical_dawn"}


def eventi(notte, lat, lon, fuso):
    inizio, ore = night_window(notte, fuso)
    return sun_events(night_bands(inizio, lat, lon, hours=ore))


@pytest.mark.parametrize(("dove", "lat", "lon", "fuso", "giorno", "evento", "ora"), USNO)
def test_the_sun_times_are_the_usno_ones_within_half_a_minute(
    dove, lat, lon, fuso, giorno, evento, ora
):
    """Ogni orario e' quello che pubblica l'USNO per lo stesso posto e giorno, entro il suo
    arrotondamento al minuto: nord, sud, e oltre il circolo polare."""
    data = dt.date.fromisoformat(giorno)
    notte = data - dt.timedelta(days=1) if evento in _MATTINO else data
    atteso = dt.datetime.combine(data, dt.time.fromisoformat(ora), ZoneInfo(fuso))

    trovato = getattr(eventi(notte.isoformat(), lat, lon, fuso), evento)

    assert trovato is not None, dove
    assert abs((trovato - atteso).total_seconds()) <= TOLLERANZA_S, (dove, trovato, atteso)


def test_where_the_sun_does_not_rise_there_is_no_sunset_nor_sunrise_not_an_invented_time():
    """A Tromso il 21/12 l'USNO scrive "Object continuously below the Horizon": niente alba e
    niente tramonto, ma i crepuscoli si'."""
    fatti = eventi("2026-12-21", 69.65, 18.96, "Europe/Oslo")

    assert fatti.sunset is None
    assert fatti.sunrise is None
    assert fatti.civil_dusk is not None
    assert fatti.astronomical_dusk is not None


def test_the_evening_goes_down_in_order_and_the_morning_comes_back_up_in_order():
    """Di sera tramonto, civile, nautico, astronomico; di mattina il contrario."""
    f = eventi("2026-01-15", 45.55, 11.55, "Europe/Rome")

    sera = [f.sunset, f.civil_dusk, f.nautical_dusk, f.astronomical_dusk]
    mattina = [f.astronomical_dawn, f.nautical_dawn, f.civil_dawn, f.sunrise]
    assert sera == sorted(sera)
    assert mattina == sorted(mattina)
    assert f.astronomical_dusk < f.astronomical_dawn


def test_the_times_come_back_in_the_zone_of_the_site():
    f = eventi("2026-01-15", 45.55, 11.55, "Europe/Rome")

    assert f.sunset.utcoffset() == dt.timedelta(hours=1)


MEZZOGIORNO = dt.datetime(2026, 1, 15, 12, tzinfo=dt.UTC)


def fascia(da_min, a_min, tipo):
    return SkyBand(
        MEZZOGIORNO + dt.timedelta(minutes=da_min), MEZZOGIORNO + dt.timedelta(minutes=a_min), tipo
    )


def test_a_dark_broken_by_twilight_takes_the_first_evening_and_the_last_morning():
    """Dove il crepuscolo interrompe il buio la sera e' il primo attraversamento in discesa e il
    mattino l'ultimo in salita: i tratti di mezzo non sono un'altra sera."""
    fasce = [
        fascia(0, 10, Sky.ASTRONOMICAL),
        fascia(10, 20, Sky.DARK),
        fascia(20, 30, Sky.ASTRONOMICAL),
        fascia(30, 40, Sky.DARK),
        fascia(40, 50, Sky.ASTRONOMICAL),
    ]

    f = sun_events(fasce)

    assert f.astronomical_dusk == MEZZOGIORNO + dt.timedelta(minutes=10)
    assert f.astronomical_dawn == MEZZOGIORNO + dt.timedelta(minutes=40)
    assert f.nautical_dusk is None


def test_the_stretches_as_dark_as_asked_join_the_bands_darker_than_that():
    """Il crepuscolo ammesso dal Planner per la banda stretta (Sole sotto -6 gradi) prende
    nautico, astronomico e buio insieme, in un tratto solo."""
    fasce = [
        fascia(0, 10, Sky.CIVIL),
        fascia(10, 20, Sky.NAUTICAL),
        fascia(20, 30, Sky.ASTRONOMICAL),
        fascia(30, 40, Sky.DARK),
        fascia(40, 50, Sky.ASTRONOMICAL),
        fascia(50, 60, Sky.NAUTICAL),
        fascia(60, 70, Sky.CIVIL),
    ]

    assert sky_spans(fasce, Sky.NAUTICAL) == [
        (MEZZOGIORNO + dt.timedelta(minutes=10), MEZZOGIORNO + dt.timedelta(minutes=60))
    ]
    assert sky_spans(fasce, Sky.DARK) == [
        (MEZZOGIORNO + dt.timedelta(minutes=30), MEZZOGIORNO + dt.timedelta(minutes=40))
    ]


def test_the_dark_hours_are_the_time_between_the_two_astronomical_twilights():
    """Ore di buio (glossario, `dark_hours`): fra fine e inizio del crepuscolo astronomico."""
    inizio, ore = night_window("2026-01-15", "Europe/Rome")
    fasce = night_bands(inizio, 45.55, 11.55, hours=ore)
    f = sun_events(fasce)

    ((da, a),) = sky_spans(fasce, Sky.DARK)

    assert (da, a) == (f.astronomical_dusk, f.astronomical_dawn)
