"""La previsione sulla griglia del Piano della notte (piano-della-notte.md, regola 6 e "La linea del
tempo"; ADR 0034): ogni cella di 5 minuti prende la luce e la parola dell'ora che la contiene."""

import datetime as dt
import math
from zoneinfo import ZoneInfo

from astrolog.site_of import Site
from astrolog.spine import night_frame, night_light, night_sky
from astrolog.spine.night_setup import NightSetup

ROMA = ZoneInfo("Europe/Rome")
CASA = Site(1, "Casa", 45.5455, 11.5354, "Europe/Rome", None)
GIORNO = "2026-12-12"


def _cielo():
    return night_sky.night_sky(CASA, night_frame.frame(CASA, GIORNO, NightSetup())).instants


def _ore(luce=lambda k: 100.0, parola=lambda k: "go", quante=25):
    mezzogiorno = dt.datetime(2026, 12, 12, 12, tzinfo=ROMA)
    return [
        {
            "at": (mezzogiorno + dt.timedelta(hours=k)).isoformat(),
            "transparency": luce(k),
            "verdict": parola(k),
        }
        for k in range(quante)
    ]


def _cella(cielo, ora, minuti=0):
    giorno = 13 if ora < 12 else 12
    return cielo.index(dt.datetime(2026, 12, giorno, ora, minuti, tzinfo=ROMA).astimezone(dt.UTC))


def test_each_cell_takes_the_hour_around_it():
    """Il valore orario vale da mezz'ora prima a mezz'ora dopo (come Ore di posa del Meteo)."""
    cielo = _cielo()
    meteo = night_light.of(_ore(luce=lambda k: float(k)), cielo)
    assert meteo is not None
    assert meteo.light[_cella(cielo, 22, 25)] == 0.10  # ora delle 22, k = 10
    assert meteo.light[_cella(cielo, 22, 30)] == 0.11  # dalle 22:30 vale l'ora delle 23


def test_cells_before_the_first_hour_stay_unknown_and_the_later_ones_still_fill():
    cielo = _cielo()
    ore = _ore(luce=lambda k: 60.0)[6:]  # the forecast starts at 18:00
    meteo = night_light.of(ore, cielo)
    assert meteo is not None
    assert math.isnan(meteo.light[_cella(cielo, 13)])
    assert meteo.light[_cella(cielo, 22)] == 0.6


def test_no_hours_no_forecast():
    assert night_light.of([], _cielo()) is None


def test_an_hour_without_light_leaves_its_cells_unknown_and_never_poor():
    cielo = _cielo()
    meteo = night_light.of(
        _ore(
            luce=lambda k: None if k == 10 else 50.0, parola=lambda k: None if k == 10 else "nogo"
        ),
        cielo,
    )
    assert meteo is not None
    i = _cella(cielo, 22)
    assert math.isnan(meteo.light[i])
    assert not meteo.poor[i]
    assert meteo.poor[_cella(cielo, 23)]


def test_the_meteo_row_joins_hours_with_the_same_word():
    """La striscia del verdetto ora per ora (linea del tempo): tratti continui per parola."""
    parole = {k: "nogo" if 10 <= k < 13 else "go" for k in range(25)}
    meteo = night_light.of(_ore(parola=parole.get, luce=lambda k: 90.0), _cielo())
    assert meteo is not None
    tratti = [(a.astimezone(ROMA).strftime("%d %H:%M"), v) for a, _, v in meteo.spans]
    assert tratti == [("12 11:30", "go"), ("12 21:30", "nogo"), ("13 00:30", "go")]
    assert meteo.spans[-1][1] == dt.datetime(2026, 12, 13, 12, 30, tzinfo=ROMA)


def test_an_hour_without_a_word_is_its_own_unknown_stretch():
    parole = {k: None if k == 10 else "go" for k in range(25)}
    meteo = night_light.of(_ore(parola=parole.get), _cielo())
    assert meteo is not None
    assert [v for _, _, v in meteo.spans] == ["go", "unknown", "go"]
