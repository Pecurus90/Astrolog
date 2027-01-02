"""I conti dell'ora migliore senza rotta ne' effemeridi (sistema-solare.md): campioni dati a mano, e
la risposta attesa si legge."""

import datetime as dt
import json
from zoneinfo import ZoneInfo

import numpy as np
import pytest

from astrolog.db import config
from astrolog.db.connect import connect
from astrolog.ephemeris import bodies, globe, jovian
from astrolog.ephemeris.airmass import airmass_of, apparent_altitude
from astrolog.site_of import Site
from astrolog.spine import body_sky
from astrolog.spine.planner_setups import SeeingState

ORA = dt.datetime(2027, 2, 11, 20, tzinfo=dt.UTC)
ROMA = ZoneInfo("Europe/Rome")
CASA = Site(1, "Casa", 45.0, 11.0, "Europe/Rome", None)
NAN = float("nan")


def _tra(minuti):
    return ORA + dt.timedelta(minutes=minuti)


def _campioni(altezze, seeing, margini=None, buio=None):
    n = len(altezze)
    return body_sky.Samples(
        [_tra(5 * i) for i in range(n)],
        np.array(altezze, dtype=float),
        np.full(n, 30.0),
        np.array(altezze if margini is None else margini, dtype=float),
        np.where([True] * n if buio is None else buio, altezze, -1.0),
        np.full(n, -20.0),
        np.array(seeing, dtype=float),
    )


def test_the_least_seeing_wins_when_every_usable_sample_has_it():
    s = _campioni([40, 50, 60, 55], [1.5, 1.2, 1.4, 1.3])
    assert s.best(_tra(0), _tra(20)) == 1
    assert s.best(_tra(10), _tra(20)) == 3


def test_one_usable_sample_without_forecast_and_the_highest_wins():
    s = _campioni([40, 50, 60, 55], [1.5, 1.2, NAN, 1.3])
    assert s.best(_tra(0), _tra(20)) == 2
    # il buco fuori dal tratto chiesto non conta
    assert s.best(_tra(0), _tra(10)) == 1


def test_a_sample_that_cannot_be_shot_is_not_chosen_nor_its_forecast_missed():
    s = _campioni([40, 50, 60, 55], [1.5, 1.2, NAN, 1.3], margini=[1, 0, -1, 1])
    assert s.usable(_tra(0), _tra(20)).tolist() == [0, 3]
    assert s.best(_tra(0), _tra(20)) == 3


def test_the_highest_is_said_even_when_too_low_and_only_with_the_sky_open():
    s = _campioni([10, 21, 28, -3], [NAN] * 4, margini=[-9] * 4, buio=[True, True, False, True])
    assert s.best(_tra(0), _tra(20)) is None
    assert s.highest(_tra(0), _tra(20)) == 1
    assert s.highest(_tra(0), _tra(5)) == 0  # la fine del tratto resta fuori
    assert s.highest(_tra(10), _tra(20)) is None  # chiaro, poi sotto l'orizzonte
    # sull'orizzonte non si vede ancora, appena sopra si'
    assert _campioni([0, -1], [NAN] * 2).highest(_tra(0), _tra(10)) is None
    assert _campioni([0, 0.5], [NAN] * 2).highest(_tra(0), _tra(10)) == 1


def test_the_end_of_the_stretch_is_out_and_its_start_is_in():
    s = _campioni([40, 50, 60, 55], [1, 1, 1, 1])
    assert s.usable(_tra(5), _tra(15)).tolist() == [1, 2]
    assert s.best(_tra(60), _tra(90)) is None


def test_a_moment_is_told_in_the_site_zone_with_its_seeing_or_none():
    s = _campioni([40, 50], [1.5, NAN])
    m = s.moment(0, ROMA)
    assert (m.at, m.altitude_deg, m.seeing_arcsec) == (ORA, 40, 1.5)
    assert m.at.utcoffset() == dt.timedelta(hours=1)
    assert s.moment(1, ROMA).seeing_arcsec is None


def test_the_seeing_is_the_nearest_hour_s_within_half_an_hour():
    """La previsione delle 20 vale fino alle 20:30; dopo comincia quella delle 21, poi niente."""
    ore = {ORA: 1.0, _tra(60): 2.0}
    istanti = [_tra(m) for m in (-30, 0, 29, 31, 90, 95)]
    visto = body_sky._seeing(ore, istanti, np.full(6, 30.0))
    peso = airmass_of(apparent_altitude(30.0)) ** 0.6
    assert peso == pytest.approx(2**0.6, abs=0.01)
    assert visto[:5] == pytest.approx([peso, peso, peso, 2 * peso, 2 * peso])
    assert np.isnan(visto[5])


def test_under_the_horizon_or_without_hours_there_is_no_seeing():
    assert np.isnan(body_sky._seeing({ORA: 1.0}, [ORA], np.array([-5.0]))).all()
    assert np.isnan(body_sky._seeing({}, [ORA], np.array([50.0]))).all()


def test_a_night_runs_noon_to_noon_and_a_day_midnight_to_midnight():
    at = dt.datetime(2027, 2, 12, 3, tzinfo=ROMA)
    notti = body_sky._windows("jupiter", at, CASA)
    assert [w.date for w in notti] == [f"2027-02-{d}" for d in range(11, 16)]
    assert notti[0].start == dt.datetime(2027, 2, 11, 12, tzinfo=ROMA)
    giorni = body_sky._windows("venus", at, CASA)
    assert [w.date for w in giorni] == [f"2027-02-{d}" for d in range(12, 17)]
    assert giorni[0].start == dt.datetime(2027, 2, 12, tzinfo=ROMA)
    for finestre in (notti, giorni):
        assert all(a.end == b.start for a, b in zip(finestre, finestre[1:], strict=False))
        assert all(w.start.tzinfo is dt.UTC and w.end.tzinfo is dt.UTC for w in finestre)


def test_the_stretch_is_the_one_around_the_best_from_the_instant_on():
    """Due tratti: 0-10 e 20-35 minuti; il migliore e' nel secondo."""
    s = _campioni([40, 41, 39, 20, 50, 60, 55, 20], [NAN] * 8, [10, 11, 9, -10, 20, 30, 25, -10])
    meglio = body_sky._best(s, ORA, ROMA, low=False)
    assert meglio is not None
    assert meglio.moment.at == _tra(25)
    assert _tra(15) < meglio.starts_at < _tra(20)
    assert _tra(30) < meglio.ends_at < _tra(35)
    assert meglio.starts_at.utcoffset() == meglio.ends_at.utcoffset() == dt.timedelta(hours=1)
    dopo = body_sky._best(s, _tra(22), ROMA, low=False)
    assert dopo is not None and dopo.starts_at == _tra(22)


@pytest.fixture
def conn(db_path):
    c = connect(db_path)
    yield c
    c.close()


def test_why_the_seeing_did_not_choose(conn):
    senza_chiave = config.read(conn)
    config.write(conn, "meteoblue_key", "una-chiave")
    con_chiave = config.read(conn)
    intera, a_meta = _campioni([40, 50], [1, 2]), _campioni([40, 50], [1, NAN])
    mai = _campioni([10, 10], [1, 1], [-1, -1])
    stato = body_sky._seeing_state
    assert stato(senza_chiave, intera, ORA) == SeeingState.KNOWN
    assert stato(con_chiave, a_meta, ORA) == SeeingState.NO_FORECAST
    assert stato(senza_chiave, a_meta, ORA) == SeeingState.NO_KEY
    assert stato(con_chiave, mai, ORA) == SeeingState.NOT_VISIBLE


def test_the_curve_is_a_point_every_quarter_over_the_first_night(conn):
    cielo = body_sky.sky(conn, CASA, "jupiter", ORA)
    istanti = [p.moment.at for p in cielo.curve]
    assert len(istanti) == 24 * 4 + 1
    assert istanti[0] == dt.datetime(2027, 2, 11, 12, tzinfo=ROMA)
    assert {b - a for a, b in zip(istanti, istanti[1:], strict=False)} == {dt.timedelta(minutes=15)}
    assert {p.floor_deg for p in cielo.curve} == {30}
    assert all(p.usable == (p.moment.altitude_deg > 30) for p in cielo.curve if p.usable)
    # le fasce del Sole coprono la stessa notte, dal giorno al giorno
    assert (cielo.bands[0].starts_at, cielo.bands[-1].ends_at) == (istanti[0], istanti[-1])
    assert cielo.bands[0].kind == cielo.bands[-1].kind == "day"
    assert any(b.kind == "dark" for b in cielo.bands)


KOLKATA = Site(1, "Casa", 22.6, 88.4, "Asia/Kolkata", None)


def _previsione(conn, notti, seeing, zona=ROMA):
    """Ore di seeing da mezzogiorno a mezzogiorno di ogni notte."""
    for notte in notti:
        inizio = dt.datetime.combine(dt.date.fromisoformat(notte), dt.time(12), zona)
        ore = [inizio + dt.timedelta(hours=i) for i in range(24)]
        conn.execute(
            "INSERT INTO weather_view VALUES (1, ?, ?, 'now', ?, '{}')",
            (
                notte,
                config.read(conn).weather_model,
                json.dumps([{"at": t.isoformat(), "seeing_arcsec": seeing} for t in ore]),
            ),
        )


def test_every_instant_is_told_in_the_zone_of_the_site(conn):
    """Un sito a mezz'ora di fuso, che non e' quello del computer ne' UTC."""
    _sito(conn)
    cielo = body_sky.sky(conn, KOLKATA, "jupiter", dt.datetime(2027, 2, 11, 15, tzinfo=dt.UTC))
    meglio = cielo.best
    assert meglio is not None and cielo.passages
    detti = [
        meglio.moment.at, meglio.starts_at, meglio.ends_at,
        *(m.at for d in cielo.days for m in [d.best] if m), *(p.moment.at for p in cielo.curve),
        *(p.at for p in cielo.passages), *(b.starts_at for b in cielo.bands),
    ]  # fmt: skip
    assert {t.utcoffset() for t in detti} == {dt.timedelta(hours=5, minutes=30)}
    assert cielo.curve[0].moment.at.time() == dt.time(12)
    giorno = body_sky.sky(conn, KOLKATA, "sun", dt.datetime(2027, 2, 11, 15, tzinfo=dt.UTC))
    assert giorno.curve[0].moment.at.time() == dt.time(0)


def _sito(conn):
    """La previsione sta sotto un sito scritto."""
    conn.execute(
        "INSERT INTO sites(name, latitude, longitude, timezone, is_default, created_at)"
        " VALUES ('Casa', 45.0, 11.0, 'Europe/Rome', 1, 'now')"
    )


@pytest.mark.parametrize(("corpo", "ora"), [("jupiter", 20), ("sun", 8)])
def test_every_day_has_its_best_and_its_seeing(conn, corpo, ora):
    """Cinque notti previste; per il Sole serve anche la notte prima, che finisce a mezzogiorno."""
    _sito(conn)
    _previsione(conn, [f"2027-02-{d}" for d in range(10, 16)], 1.0)
    cielo = body_sky.sky(conn, CASA, corpo, dt.datetime(2027, 2, 11, ora, tzinfo=ROMA))
    assert len(cielo.days) == body_sky.DAYS
    assert all(d.best is not None and d.best.seeing_arcsec is not None for d in cielo.days)
    assert all(d.best.at.date().isoformat() >= d.starts_on for d in cielo.days if d.best)
    assert all(p.moment.seeing_arcsec for p in cielo.curve if p.moment.altitude_deg > 0)


def _passa(luna, cosa, da, a):
    """Un passaggio finto, in minuti da `ORA`."""
    return jovian.MoonPassage(luna, cosa, _tra(da), _tra(a))


@pytest.mark.parametrize(
    ("da", "a", "attesi"),
    [
        # i suoi orari, e si va al primo istante in cui Giove si riprende
        (12.3, 40.7, (12.3, 40.7, 12.3)),
        (-20.5, 40.7, (-20.5, 40.7, 7.5)),
        (-20.5, 90, (-20.5, 90, 7.5)),
        (20, 21, (20, 21, 20)),
        # finito prima che Giove salga, cominciato dopo che e' sceso, meno di un minuto
        (-20.5, 7.5, None),
        (52.5, 90, None),
        (20.2, 21.1, None),
    ],
)
def test_a_moon_is_told_with_its_own_times_while_jupiter_can_be_shot(monkeypatch, da, a, attesi):
    """Giove si riprende da 7,5 a 52,5 minuti dopo `ORA`: a meta' fra due campioni."""
    s = _campioni([40] * 13, [NAN] * 13, margini=[-1, -1, *[1] * 9, -1, -1])
    io = jovian.GalileanMoon.IO
    monkeypatch.setattr(jovian, "passages", lambda *_: [_passa(io, jovian.Crossing.FRONT, da, a)])
    notte = body_sky._Window("2027-02-11", _tra(0), _tra(60))
    trovati = body_sky._moons(s, notte, ROMA)
    if attesi is None:
        assert trovati == []
        return
    (m,) = trovati
    assert (m.moon, m.kind) == (io, jovian.Crossing.FRONT)
    assert m.starts_at.tzinfo is ROMA
    assert (m.starts_at, m.ends_at, m.go_at) == tuple(_tra(t) for t in attesi)


def test_a_moon_is_told_once_even_if_a_roof_hides_jupiter_in_between(monkeypatch):
    s = _campioni([40] * 13, [NAN] * 13, margini=[1, 1, 1, 1, -1, -1, 1, 1, 1, 1, 1, 1, 1])
    io = jovian.GalileanMoon.IO
    monkeypatch.setattr(jovian, "passages", lambda *_: [_passa(io, jovian.Crossing.FRONT, 5, 50)])
    (m,) = body_sky._moons(s, body_sky._Window("2027-02-11", _tra(0), _tra(60)), ROMA)
    assert m.go_at == _tra(5)


def test_the_moons_of_the_night_are_jupiter_s_alone(conn):
    """L'11 febbraio 2027 Io passa davanti con la sua ombra, poi Europa va dietro; Ganimede passa la
    mattina dopo, a Giove tramontato."""
    cielo = body_sky.sky(conn, CASA, "jupiter", ORA)
    visti = [f"{m.moon.value} {m.kind.value}" for m in cielo.moons]
    assert visti == ["io front", "io shadow", "europa behind", "europa eclipsed"]
    assert all(m.starts_at <= m.go_at <= m.ends_at for m in cielo.moons)
    assert {m.go_at.tzinfo for m in cielo.moons} == {ROMA}
    assert cielo.highest is not None
    assert cielo.highest.at.tzinfo is ROMA
    assert body_sky.sky(conn, CASA, "saturn", ORA).moons == []


@pytest.mark.parametrize("giorno", [(2027, 1, 1), (2027, 2, 11), (2027, 3, 4)])
def test_the_list_and_the_events_say_the_same_instants(conn, giorno):
    """Lo stesso passaggio nel Sistema solare e negli Eventi: un conto solo."""
    ora = dt.datetime(*giorno, 20, tzinfo=dt.UTC)
    lista = {
        (m.moon, m.kind, m.starts_at, m.ends_at)
        for m in body_sky.sky(conn, CASA, "jupiter", ora).moons
    }
    mezzogiorno = ora - dt.timedelta(hours=9)
    eventi = set()
    for s in jovian.shadows(mezzogiorno, mezzogiorno + dt.timedelta(days=1)):
        eventi.add((s.moon, jovian.Crossing.SHADOW, s.enters, s.leaves))
        if s.moon_enters is not None:  # gli Eventi dicono la luna solo insieme alla sua ombra
            eventi.add((s.moon, jovian.Crossing.FRONT, s.moon_enters, s.moon_leaves))
    insieme = {
        v for v in lista if any(v[:2] == e[:2] and v[2] < e[3] and e[2] < v[3] for e in eventi)
    }
    assert {v for v in lista if v[1] == jovian.Crossing.SHADOW} <= insieme
    assert insieme
    assert insieme <= eventi


@pytest.mark.parametrize("longitudine", [91, 60])
def test_the_red_spot_passes_the_same_in_the_night_the_clock_changes(conn, longitudine):
    """Da mezzogiorno a mezzogiorno a Roma sono 25 ore: nessun passaggio perso o spostato."""
    config.write(conn, "planner_spot_deg", longitudine)
    macchia = body_sky.red_spot(config.read(conn))
    cielo = body_sky.sky(conn, CASA, "jupiter", dt.datetime(2026, 10, 24, 20, tzinfo=ROMA))
    veri = globe.red_spot_passages(
        macchia, dt.datetime(2026, 10, 24, 10, tzinfo=dt.UTC),
        dt.datetime(2026, 10, 25, 11, tzinfo=dt.UTC),
    )  # fmt: skip
    assert [p.at.astimezone(dt.UTC) for p in cielo.passages] == veri
    altezze = bodies.body_altitudes("jupiter", veri, CASA.latitude, CASA.longitude)
    # il campione piu' vicino: due minuti e mezzo, mezzo grado
    assert [p.altitude_deg for p in cielo.passages] == pytest.approx(altezze, abs=0.5)


def test_a_body_can_be_shot_only_over_its_margin():
    s = _campioni([40, 50, 60], [1, 1, 1], [0, 0.5, -1])
    assert [s.can(i) for i in range(3)] == [False, True, False]
    assert s.usable(_tra(0), _tra(15)).tolist() == [1]


def test_the_best_may_be_the_last_sample():
    s = _campioni([40, 50], [NAN, NAN])
    meglio = body_sky._best(s, ORA, ROMA, low=False)
    assert meglio is not None and meglio.moment.at == meglio.ends_at == _tra(5)


def test_altitude_and_azimuth_are_those_of_the_instant_asked(conn):
    """Giove il 11/2/2027 alle 23:00 UTC da 45 N 11 E: quasi al meridiano, a sud."""
    cielo = body_sky.sky(conn, CASA, "jupiter", dt.datetime(2027, 2, 11, 23, tzinfo=dt.UTC))
    assert cielo.altitude_deg == pytest.approx(60, abs=1)
    assert cielo.azimuth_deg == pytest.approx(175, abs=12)
    altezze = body_sky.altitudes_now(CASA, dt.datetime(2027, 2, 11, 23, tzinfo=dt.UTC))
    assert altezze["jupiter"] == pytest.approx(cielo.altitude_deg)
    assert len(altezze) == 9
