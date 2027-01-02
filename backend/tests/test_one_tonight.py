"""«Stanotte» e' una notte sola (Marco, 2/1/2027): dall'alba la sera che viene, in ogni pagina che
pianifica; le notti dell'archivio restano da mezzogiorno a mezzogiorno."""

import datetime as dt
from dataclasses import replace
from zoneinfo import ZoneInfo

import pytest

from astrolog import site_of
from astrolog.api import night_plan as api_night_plan
from astrolog.api import planner_body, tonight, tonight_sky, weather
from astrolog.api import tower as api_tower
from astrolog.clock import iso_z, kept, midnight_of, night_window, spans_s
from astrolog.db import config
from astrolog.db.connect import connect
from astrolog.ephemeris import RISESET_DEG, bodies, moon, planets, sun
from astrolog.levels import broadband_dark_s, moon_level
from astrolog.site_of import Site, home_night, home_site, home_tonight, tonight_at, tonight_ends
from astrolog.spine import body_sky, tower
from astrolog.vocab.filters import shooting
from group_bench import luogo
from night_bench import setup
from nina_bench import Notte, Setup, ora

CASA = Site(1, "Casa", 45.5455, 11.5354, "Europe/Rome", None)
TROMSO = Site(4, "Tromso", 69.65, 18.96, "Europe/Oslo", None)
MINUTO = dt.timedelta(minutes=1)


def _stanotte(sito, istante):
    return tonight_at(sito, iso_z(istante))


def test_tonight_ends_at_its_sunrise_to_the_instant():
    """Il Sole all'orizzonte, col lembo e la rifrazione di ogni altro sorgere dell'app."""
    alba = tonight_ends(CASA, "2026-12-12")
    assert alba.tzinfo is dt.UTC
    (alto,) = bodies.body_altitudes("sun", [alba], CASA.latitude, CASA.longitude)
    assert alto == pytest.approx(RISESET_DEG, abs=0.02)
    assert alba.date() == dt.date(2026, 12, 13)
    assert _stanotte(CASA, alba - MINUTO) == "2026-12-12"
    assert _stanotte(CASA, alba - dt.timedelta(seconds=1)) == "2026-12-12"
    al_secondo = alba + dt.timedelta(seconds=1)
    assert _stanotte(CASA, al_secondo) == "2026-12-13"


@pytest.mark.parametrize(
    ("ora_utc", "notte"),
    [("12T11:30", "2026-12-12"), ("12T20:00", "2026-12-12"), ("13T02:00", "2026-12-12"),
     ("13T08:00", "2026-12-13"), ("13T10:59", "2026-12-13"), ("13T11:01", "2026-12-13")],
)  # fmt: skip
def test_from_sunrise_on_the_evening_that_comes_has_one_name(ora_utc, notte):
    assert tonight_at(CASA, f"2026-12-{ora_utc}:00.000Z") == notte


@pytest.mark.parametrize("giorno", ["2026-12-21", "2026-06-21"])
def test_where_the_sun_does_not_rise_tonight_ends_at_noon(giorno):
    fine = tonight_ends(TROMSO, giorno)
    domani = dt.date.fromisoformat(giorno) + dt.timedelta(days=1)
    assert fine == dt.datetime.combine(domani, dt.time(12), dt.UTC).replace(
        hour=11 if giorno == "2026-12-21" else 10
    )
    assert _stanotte(TROMSO, fine - MINUTO) == giorno
    assert _stanotte(TROMSO, fine) == domani.isoformat()


def test_the_sunrise_is_looked_for_in_the_site_s_own_night():
    """Alle Hawaii il Sole sorge quando a Greenwich e' gia' la notte dopo."""
    hilo = Site(5, "Hilo", 19.7, -155.1, "Pacific/Honolulu", None)
    assert tonight_ends(hilo, "2026-12-12").strftime("%d %H") == "13 16"


def test_the_instant_it_ends_is_already_the_evening_that_comes(monkeypatch):
    istante = "2026-12-13T06:45:00.000Z"
    monkeypatch.setattr(site_of, "tonight_ends", lambda *_: kept(istante))
    assert tonight_at(CASA, istante) == "2026-12-13"


def test_at_home_the_nights_are_the_home_s_and_without_one_utc_s(conn, monkeypatch):
    monkeypatch.setattr(site_of, "now_iso", lambda: "2026-12-13T11:30:00.000Z")
    oggi = dt.date(2026, 12, 13)
    assert (home_tonight(conn), home_night(conn)) == (oggi, oggi)
    luogo(conn)  # le 12:30 di Roma: la notte nuova, che in UTC e' ancora la vecchia
    assert (home_tonight(conn), home_night(conn)) == (oggi, oggi)
    monkeypatch.setattr(site_of, "now_iso", lambda: "2026-12-13T02:00:00.000Z")
    assert home_tonight(conn) == home_night(conn) == dt.date(2026, 12, 12)
    casa, at = home_site(conn), kept("2026-12-13T11:30:00.000Z")
    assert tower.when(casa, at) == tower.When(at, "2026-12-13", "2026-12-13")


def test_a_body_s_nights_without_a_zone_of_the_site_go_noon_to_noon():
    at = dt.datetime(2026, 12, 13, 9, tzinfo=ZoneInfo("Europe/Rome"))
    notti = body_sky._windows("jupiter", at, replace(CASA, timezone=None))
    assert notti[0].date == "2026-12-12"


def test_without_a_zone_there_is_no_tonight():
    assert tonight_at(replace(CASA, timezone=None), "2026-12-13T08:00:00.000Z") is None
    assert tonight_at(replace(CASA, timezone="Mars/Base"), "2026-12-13T08:00:00.000Z") is None


@pytest.fixture
def conn(db_path):
    c = connect(db_path)
    yield c
    c.close()


def _ferma(monkeypatch, istante):
    for modulo in (site_of, tonight, tonight_sky, weather, api_night_plan, api_tower):
        monkeypatch.setattr(modulo, "now_iso", lambda: istante)


def test_at_nine_in_the_morning_every_page_plans_the_same_night(conn, monkeypatch):
    """Il fatto quando del 46.14.3: prima Piano e Torre dicevano il 13, le altre il 12."""
    luogo(conn)
    _ferma(monkeypatch, "2026-12-13T08:00:00.000Z")
    casa = home_site(conn)
    assert casa is not None
    tonight_sky.step(conn, casa)
    detto = tonight.tonight(conn)
    at = dt.datetime(2026, 12, 13, 8, tzinfo=dt.UTC)
    assert {
        "dashboard": detto.night,
        "luna": tonight.moon_calendar(conn).today,
        "planner e progetti": home_tonight(conn).isoformat(),
        "piano e ricerca": api_night_plan.asked_day(casa, None)[1],
        "torre": tower.when(casa, at).tonight,
        "sistema solare": body_sky.sky(conn, casa, "jupiter", at).days[0].starts_on,
    } == dict.fromkeys(
        ("dashboard", "luna", "planner e progetti", "piano e ricerca", "torre", "sistema solare"),
        "2026-12-13",
    )
    assert detto.night_ends_at == tonight_ends(casa, "2026-12-13").isoformat()
    assert home_night(conn) == dt.date(2026, 12, 12)  # l'archivio, fino a mezzogiorno


@pytest.mark.parametrize("sera", ["2026-12-13", "2026-12-20", "2027-01-08"])
def test_the_sky_written_for_a_night_is_what_the_ephemerides_say(conn, sera):
    """Chiamata diretta: la rotta gira su un altro filo, che mutmut non vede. Luna che cala presto,
    Luna quasi piena, Luna nuova."""
    luogo(conn)
    casa = home_site(conn)
    assert casa is not None
    qui = (casa.latitude, casa.longitude)
    inizio, ore = night_window(sera, casa.timezone)
    mezzanotte = midnight_of(sera, casa.timezone)
    assert mezzanotte is not None
    fasce, luna = sun.night_bands(inizio, *qui, ore), moon.night_track(inizio, *qui, hours=ore)
    buio = sun.sky_spans(fasce, sun.Sky.DARK)
    regola = config.moon_rule(config.read(conn))
    parti = moon.dark_spans(luna, buio, regola.floor_deg)
    grafico, fase = sun.chart_window(fasce), moon.phase(mezzanotte)
    detto = tonight_sky.sky_of(conn, casa, sera)
    assert detto is not None and detto.moon is not None and detto.chart is not None
    assert grafico is not None and grafico.dark_from is not None and luna.rise is not None
    assert (detto.night, detto.site, detto.night_ends_at) == (
        sera, None, tonight_ends(casa, sera).isoformat(),
    )  # fmt: skip
    assert (detto.dark_s, detto.dark_returns) == (round(spans_s(buio)), None)
    c = detto.chart
    assert (c.starts_at, c.ends_at, c.dark_from, c.dark_until, c.dark_all_night) == (
        grafico.starts_at.isoformat(), grafico.ends_at.isoformat(), grafico.dark_from.isoformat(),
        grafico.dark_until.isoformat(), False,
    )  # fmt: skip
    assert [(t.starts_at, t.ends_at) for t in c.dark] == _tratti(grafico.dark)
    assert [(t.starts_at, t.ends_at) for t in detto.moonless_dark] == _tratti(parti.moonless)
    assert detto.moonless_all_night is False
    assert [b.starts_at for b in detto.sky_bands] == [f.starts_at.isoformat() for f in fasce]
    parola = moon_level(fase.illumination_pct, regola)
    assert detto.moon_in_dark == tonight_sky._moon_in_dark(parti.moon_up, buio, parola)
    assert detto.shooting == tonight_sky._shooting(parti, parola)
    larga = broadband_dark_s(
        fase.illumination_pct, round(spans_s(buio)), spans_s(parti.moonless), regola
    )
    assert detto.shooting_kind == shooting(round(larga), detto.dark_s - round(larga))
    for banda, secondi in (("broadband", detto.broadband_dark_s),
                           ("narrowband", detto.narrowband_dark_s)):  # fmt: skip
        assert secondi == sum(s.seconds for s in detto.shooting if s.band == banda)
    pianeti = planets.night_tracks(inizio, *qui, hours=ore)
    lingua = config.read(conn).language
    assert detto.planets == [tonight_sky._planet(p, grafico, lingua) for p in pianeti]
    assert detto.highest_planet == tonight_sky._highest_planet(detto.planets)
    m = detto.moon
    assert (m.phase_key, m.illumination_pct, m.age_days, m.distance_km) == (
        fase.phase_key, fase.illumination_pct, round(moon.age_days(mezzanotte)),
        round(moon.distance_km(mezzanotte) / 100) * 100,
    )  # fmt: skip
    assert (m.rise, m.set) == (luna.rise.isoformat(), luna.set and luna.set.isoformat())
    assert m.rise_compass == moon.compass(moon.azimuth_deg(luna.rise, *qui))
    assert (m.highest.at, m.highest.altitude_deg) == (
        luna.highest.at.isoformat(), luna.highest.altitude_deg,
    )  # fmt: skip
    assert m.highest_in_chart == tonight_sky._highest_in(luna.track, grafico)
    resta = moon.moonless_dark_left_s(luna, buio, regola.floor_deg)
    assert [(p.at, p.altitude_deg, p.moonless_dark_left_s) for p in m.track] == [
        (p.at.isoformat(), p.altitude_deg, s) for p, s in zip(luna.track, resta, strict=True)
    ]
    assert m.ceiling_deg == moon.sky_ceiling(casa.latitude)
    assert m.lit_side == moon.lit_side(fase.phase_key, casa.latitude)


def _tratti(spans):
    return [(a.isoformat(), b.isoformat()) for a, b in spans]


def test_a_dark_from_edge_to_edge_without_the_moon_is_moonless_all_night(conn):
    """Lat 85 a dicembre: il 20 la Luna non sorge mai, il 5 e' su."""
    luogo(conn, ("Polo", 85.0, 100.0, "Etc/GMT-7"))
    casa = home_site(conn)
    assert casa is not None
    senza = tonight_sky.sky_of(conn, casa, "2025-12-20")
    con = tonight_sky.sky_of(conn, casa, "2025-12-05")
    assert senza is not None and con is not None
    assert (senza.moonless_all_night, con.moonless_all_night) == (True, False)


def test_where_the_sun_never_sets_the_sky_has_no_dark_and_no_moonrise(conn, monkeypatch):
    luogo(conn, ("Tromso", 69.65, 18.96, "Europe/Oslo"))
    casa = home_site(conn)
    assert casa is not None
    detti = [tonight_sky.sky_of(conn, casa, f"2027-06-{g:02}") for g in range(10, 30)]
    primo = detti[0]
    assert primo is not None and primo.chart is not None
    assert (primo.chart.dark_from, primo.dark_s, primo.moonless_all_night) == (None, 0, False)
    assert primo.dark_returns == sun.dark_returns("2027-06-10", casa.latitude, casa.longitude)
    ferme = [d.moon for d in detti if d and d.moon and d.moon.rise is None]
    assert ferme and all(m.rise_compass is None for m in ferme)
    assert tonight_sky.sky_of(conn, replace(casa, timezone=None), "2027-06-10") is None
    monkeypatch.setattr(sun, "chart_window", lambda _fasce: None)
    senza = tonight_sky.sky_of(conn, casa, "2027-06-10")
    assert senza is not None
    assert (senza.chart, senza.moonless_all_night) == (None, False)


def test_the_meteo_starts_from_the_evening_that_comes(conn, monkeypatch):
    """La notte finita resta scritta fino al giro dopo: la pagina non la mostra."""
    casa = luogo(conn)
    modello = config.read(conn).weather_model
    conn.executemany(
        "INSERT INTO weather_view VALUES (?, ?, ?, 'ora', '[]', '{}')",
        [(casa, f"2026-12-{g}", modello) for g in (12, 13, 14)],
    )
    _ferma(monkeypatch, "2026-12-13T08:00:00.000Z")
    monkeypatch.setattr(weather, "_night", lambda riga, *_: riga["night_date"])
    assert weather.weather(conn).nights == ["2026-12-13", "2026-12-14"]


# --- la Torre dopo l'alba -------------------------------------------------------------------------


@pytest.fixture
def notte(conn, db_path, monkeypatch):
    luogo(conn)
    return Notte(conn, db_path, monkeypatch)


@pytest.fixture
def fra(notte):
    return Setup(notte, "FRA400")


def _carte(conn, istante):
    return tower.cards(conn, tower.when(home_site(conn), istante))


def test_the_sequence_still_going_after_sunrise_is_followed(notte, fra):
    """Flat e riscaldamento dopo l'alba: la scheda resta quella della notte che finisce."""
    fra.evento(ora(20), "sequenza_avviata")
    fra.posa(ora(30))
    (carta,) = _carte(notte.conn, ora(31, 5))  # 7:05 di Roma, prima dell'alba
    assert carta.tonight
    (carta,) = _carte(notte.conn, ora(32, 5))
    assert (carta.night, carta.tonight, carta.going) == ("2026-12-12", True, True)
    (carta,) = _carte(notte.conn, ora(36, 5))  # dopo mezzogiorno
    assert (carta.tonight, carta.state) == (False, tower.State.UNCLOSED)


def test_a_sequence_over_after_sunrise_is_last_night_s_and_its_end_is_told(notte, fra):
    fra.evento(ora(20), "sequenza_avviata")
    notte.giro(ora(20))
    fra.evento(ora(32, 10), "sequenza_finita", outcome="completata")
    (carta,) = _carte(notte.conn, ora(32, 11))
    assert (carta.night, carta.tonight, carta.state) == (
        "2026-12-12", False, tower.State.FINISHED,
    )  # fmt: skip
    assert notte.giro(ora(32, 11))[-1] == "FRA400: sequenza completata"


def test_the_evening_s_plan_asked_early_leaves_the_sequence_that_ends(notte, fra):
    """Il piano della sera chiesto durante i flat: la scheda resta, e la fine si dice lo stesso."""
    fra.evento(ora(20), "sequenza_avviata")
    fra.posa(ora(30))
    notte.giro(ora(30, 6))
    fra.vivo(ora(32), phase="in_corso", object_name="M 31")
    fra.piano(ora(42), ora(50), chiesto=ora(32, 4), sera="2026-12-13")
    (carta,) = _carte(notte.conn, ora(32, 5))
    assert (carta.night, carta.tonight, len(carta.frames)) == ("2026-12-12", True, 1)
    assert carta.name.startswith("FRA400")
    assert carta.state == tower.State.OFFLINE  # lo stato di quella notte, fermo da cinque minuti
    fra.evento(ora(32, 10), "sequenza_finita", outcome="completata")
    (carta,) = _carte(notte.conn, ora(32, 11))
    assert (carta.night, carta.state) == ("2026-12-13", tower.State.READY)
    assert notte.giro(ora(32, 11))[-1] == "FRA400: sequenza completata"


def test_nina_closed_in_the_morning_is_closed_not_offline(notte, fra):
    """La chiusura arriva sulla notte prima: la scheda della sera la conta lo stesso."""
    fra.vivo(ora(32, 30), phase="ferma")
    fra.evento(ora(32, 31), "nina_chiuso")
    for quando in (ora(32, 31), ora(32, 40), ora(34)):
        (carta,) = _carte(notte.conn, quando)
        assert (carta.night, carta.state, carta.since) == (
            "2026-12-13", tower.State.CLOSED, iso_z(ora(32, 31)),
        )  # fmt: skip
    fra.vivo(ora(34, 1))  # riaperto
    (carta,) = _carte(notte.conn, ora(34, 1))
    assert carta.state == tower.State.IDLE


def test_nina_closed_after_asking_the_evening_s_plan_is_not_offline(notte, fra):
    fra.evento(ora(20), "sequenza_avviata")
    fra.vivo(ora(29, 59), phase="ferma")
    fra.evento(ora(30), "sequenza_finita", outcome="completata")
    fra.evento(ora(30, 1), "nina_chiuso")
    fra.vivo(ora(32, 29))
    fra.piano(ora(42), ora(50), chiesto=ora(32, 30), sera="2026-12-13")
    (carta,) = _carte(notte.conn, ora(32, 30))
    assert carta.state == tower.State.READY  # la chiusura di prima non conta: ha chiesto dopo
    fra.evento(ora(32, 40), "nina_chiuso")
    for quando in (ora(33), ora(36)):  # anche dopo mezzogiorno
        (carta,) = _carte(notte.conn, quando)
        assert (carta.night, carta.state) == ("2026-12-13", tower.State.CLOSED)
        assert [e.at for e in carta.events] == [iso_z(ora(32, 40))]


def test_a_sequence_begun_for_the_evening_takes_the_card(notte, fra):
    fra.evento(ora(20), "sequenza_avviata")
    fra.evento(ora(33), "sequenza_avviata", sera="2026-12-13")
    (carta,) = _carte(notte.conn, ora(33, 1))
    assert (carta.night, carta.tonight) == ("2026-12-13", True)


@pytest.mark.parametrize("chiesto", [None, dt.datetime(2026, 12, 20, 22, tzinfo=dt.UTC)])
def test_the_solar_page_says_tonight_by_the_clock(conn, monkeypatch, chiesto):
    """L'istante chiesto non sposta «stanotte»: la pagina la scrive accanto all'ora migliore."""
    luogo(conn)
    monkeypatch.setattr(planner_body, "now_iso", lambda: "2026-12-13T08:00:00.000Z")
    detto = planner_body.planner_body("jupiter", chiesto, conn).tonight
    casa = home_site(conn)
    assert casa is not None and detto is not None
    assert (detto.night, detto.ends_at) == (
        "2026-12-13", tonight_ends(casa, "2026-12-13").isoformat(),
    )  # fmt: skip
    conn.execute("UPDATE sites SET timezone = NULL")
    assert planner_body.planner_body("jupiter", chiesto, conn).tonight is None


def test_a_night_never_begun_is_not_followed_past_sunrise(notte, fra):
    fra.evento(ora(20), "istruzione_fallita", level="errore")
    (carta,) = _carte(notte.conn, ora(32, 5))
    assert (carta.tonight, carta.state) == (False, tower.State.UNCLOSED)


@pytest.mark.parametrize("sua", ["2026-12-12", "2026-12-13"])
def test_nina_open_in_the_morning_has_its_card(notte, fra, sua):
    """Prima la pagina chiedeva di installare il plugin, col plugin collegato."""
    fra.vivo(ora(33), phase="ferma", night_date=sua)
    (carta,) = _carte(notte.conn, ora(33))
    assert (carta.night, carta.tonight) == ("2026-12-13", True)
    assert _carte(notte.conn, ora(33) + dt.timedelta(days=2)) == []


def test_without_a_home_the_tower_counts_in_utc():
    at = kept("2026-12-13T11:30:00.000Z")
    assert tower.when(None, at) == tower.When(at, "2026-12-12", "2026-12-12")


def test_a_setup_closing_early_still_has_tonight_until_sunrise(conn, monkeypatch):
    """Una notte sola: la fine del setup non la cambia piu'."""
    luogo(conn)
    setup(conn)
    _ferma(monkeypatch, "2026-12-13T05:30:00.000Z")  # dopo l'alba astronomica, prima del Sole
    casa = home_site(conn)
    assert casa is not None
    assert api_night_plan.asked_day(casa, None) == ("2026-12-12", "2026-12-12")
