"""Lo storico: il meteo vero delle notti che hai ripreso, dall'archivio di Open-Meteo, una chiamata
per giro, definitivo dopo 5 giorni, e scritto una volta sola.

Le risposte finte hanno la forma di quelle vere (misurate il 26/9/2026): una serie sola, senza
modelli, ore UTC senza fuso.
"""

import json
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pytest

from astrolog.clock import night_window
from astrolog.db.connect import connect, ensure_database
from astrolog.ephemeris import RISESET_DEG, moon
from astrolog.levels import MoonRule
from astrolog.weather import history, openmeteo
from astrolog.weather.fetches import Source
from test_weather_forecast import Finto

ADESSO = datetime(2026, 9, 26, 10, 0, tzinfo=UTC)


def archivio(inizio="2026-01-01T00:00", giorni=400, nuvole=10.0):
    t0 = datetime.fromisoformat(inizio)
    ore = giorni * 24
    hourly: dict[str, list] = {
        "time": [(t0 + timedelta(hours=i)).strftime("%Y-%m-%dT%H:%M") for i in range(ore)]
    }
    # dry: since score v4 (ADR 0034) any rain zeroes the hour
    asciutto = {"cloud_total_pct": nuvole, "precip_mm": 0.0}
    for loro, nostro in history.VARIABLES.items():
        hourly[loro] = [asciutto.get(nostro, 5.0)] * ore
    return {"hourly": hourly}


@pytest.fixture
def db(tmp_path):
    percorso = tmp_path / "a.db"
    ensure_database(percorso)
    c = connect(percorso)
    for sito, nome, lat, fuso in ((1, "Casa", 45.55, "Europe/Rome"), (2, "Altrove", 40.0, None)):
        c.execute(
            "INSERT INTO sites(id, name, latitude, longitude, timezone, is_default, created_at)"
            " VALUES(?, ?, ?, 11.5, ?, ?, '2026-01-01T00:00:00Z')",
            (sito, nome, lat, fuso, int(sito == 1)),
        )
    yield c
    c.close()


def notte(conn, data, sito=1):
    conn.execute(
        "INSERT INTO nights(site_id, night_date, created_at) VALUES(?, ?, '2026-01-01T00:00:00Z')",
        (sito, data),
    )


def scritte(conn):
    return conn.execute(
        "SELECT site_id, night_date, kind, source, summary_json FROM weather_nights"
        " ORDER BY night_date"
    ).fetchall()


def test_a_night_older_than_five_days_gets_its_observed_weather(db):
    notte(db, "2026-03-10")
    assert history.step(db, fetch=Finto(archivio()), now=ADESSO) == "ok"
    (riga,) = scritte(db)
    assert (riga["night_date"], riga["kind"], riga["source"]) == (
        "2026-03-10",
        "observed",
        Source.ARCHIVE,
    )
    assert json.loads(riga["summary_json"])["verdict"] == "go"


def test_new_observed_hours_reach_the_setups_gusts(db):
    """Lo storico arriva cinque giorni dopo i frame: le raffiche dei setup si rifanno li'."""
    db.execute("INSERT INTO rigs (focal_mm, detected, created_at) VALUES (560.0, 1, 'ora')")
    db.execute(
        "INSERT INTO pipeline_setup_gusts (rig_id, calm_fwhm_arcsec, uncertain_kmh, hours)"
        " VALUES (1, 2.0, 20.0, 10)"
    )
    notte(db, "2026-03-10")
    assert history.step(db, fetch=Finto(archivio()), now=ADESSO) == "ok"
    assert db.execute("SELECT COUNT(*) FROM pipeline_setup_gusts").fetchone()[0] == 0


def test_fallen_gusts_do_not_fail_a_written_history(db, monkeypatch):
    def falls(_conn):
        raise RuntimeError

    monkeypatch.setattr(history.setup_gusts, "rebuild", falls)
    notte(db, "2026-03-10")
    assert history.step(db, fetch=Finto(archivio()), now=ADESSO) == "ok"
    assert len(scritte(db)) == 1


def test_a_failed_history_leaves_the_setups_gusts(db):
    db.execute("INSERT INTO rigs (focal_mm, detected, created_at) VALUES (560.0, 1, 'ora')")
    db.execute(
        "INSERT INTO pipeline_setup_gusts (rig_id, calm_fwhm_arcsec, uncertain_kmh, hours)"
        " VALUES (1, 2.0, 20.0, 10)"
    )
    notte(db, "2026-03-10")
    assert history.step(db, fetch=Finto({"nope": 1}), now=ADESSO) != "ok"
    assert db.execute("SELECT COUNT(*) FROM pipeline_setup_gusts").fetchone()[0] == 1


def test_a_past_night_says_its_exposure_hours_out_of_its_dark(db):
    """«N ore di posa su M di buio» (ADR 0034): il buio e' quello del calendario della Luna,
    contato per altra via, e con il 10% di nuvole se ne posa il 90%; senza aerosol, detto."""
    notte(db, "2026-03-10")
    history.step(db, fetch=Finto(archivio()), now=ADESSO)
    detto = json.loads(scritte(db)[0]["summary_json"])
    inizio, ore = night_window("2026-03-10", "Europe/Rome")
    (luna,) = moon.calendar_nights([("2026-03-10", inizio, ore)], 45.55, 11.5, RISESET_DEG)
    assert detto["dark_s"] == pytest.approx(luna.dark_s, abs=360)
    assert detto["exposure_s"] == pytest.approx(0.9 * detto["dark_s"], abs=360)
    assert (detto["transparency"], detto["without_aerosol"]) == (90.0, True)


def test_a_recent_night_waits_for_the_reanalysis(db):
    """Prima di 5 giorni l'archivio porta il modello di previsione, non ancora la rianalisi. Sul
    confine: la notte del 21 finisce la mattina del 22, e il 22 non ha ancora cinque giorni."""
    notte(db, "2026-09-21")
    finto = Finto(archivio())
    assert history.step(db, fetch=finto, now=ADESSO) is None
    assert finto.chiesti == []
    assert scritte(db) == []


def test_one_call_per_round_covers_many_nights_of_a_site(db):
    for data in ("2026-02-01", "2026-02-02", "2026-06-15"):
        notte(db, data)
    finto = Finto(archivio())
    history.step(db, fetch=finto, now=ADESSO)
    assert len(finto.chiesti) == 1
    assert [r["night_date"] for r in scritte(db)] == ["2026-02-01", "2026-02-02", "2026-06-15"]
    assert "start_date=2026-01-31" in finto.chiesti[0]


def test_a_call_never_asks_more_than_a_year(db):
    notte(db, "2024-03-01")
    notte(db, "2026-03-01")
    finto = Finto(archivio(inizio="2024-02-01T00:00", giorni=800))
    history.step(db, fetch=finto, now=ADESSO)
    assert [r["night_date"] for r in scritte(db)] == ["2024-03-01"]
    history.step(db, fetch=finto, now=ADESSO)
    assert [r["night_date"] for r in scritte(db)] == ["2024-03-01", "2026-03-01"]


def test_the_weather_of_a_night_is_written_once_and_never_again(db):
    notte(db, "2026-03-10")
    history.step(db, fetch=Finto(archivio(nuvole=10.0)), now=ADESSO)
    finto = Finto(archivio(nuvole=90.0))
    assert history.step(db, fetch=finto, now=ADESSO) is None
    assert finto.chiesti == []
    assert json.loads(scritte(db)[0]["summary_json"])["verdict"] == "go"


def test_a_site_without_a_timezone_is_not_asked(db):
    notte(db, "2026-03-10", sito=2)
    finto = Finto(archivio())
    assert history.step(db, fetch=finto, now=ADESSO) is None
    assert finto.chiesti == []


def test_a_silent_archive_waits_before_trying_again(db):
    notte(db, "2026-03-10")
    muto = Finto(TimeoutError())
    assert history.step(db, fetch=muto, now=ADESSO) == "unreachable"
    assert history.step(db, fetch=muto, now=ADESSO + timedelta(minutes=10)) is None
    assert len(muto.chiesti) == 1
    assert history.step(db, fetch=Finto(archivio()), now=ADESSO + timedelta(minutes=16)) == "ok"
    assert len(scritte(db)) == 1


def test_a_night_the_archive_has_nothing_for_is_written_without_a_verdict_and_not_asked_again(db):
    notte(db, "2026-03-10")
    vuoto = archivio(nuvole=10.0)
    for chiave in history.VARIABLES:
        vuoto["hourly"][chiave] = [None] * len(vuoto["hourly"]["time"])
    history.step(db, fetch=Finto(vuoto), now=ADESSO)
    (riga,) = scritte(db)
    assert json.loads(riga["summary_json"])["verdict"] is None
    finto = Finto(archivio())
    assert history.step(db, fetch=finto, now=ADESSO) is None
    assert finto.chiesti == []


@pytest.mark.parametrize("storta", ["<html/>", {}, {"hourly": {"time": ["ieri"]}}])
def test_an_answer_that_is_not_an_archive_is_refused_and_nothing_is_written(db, storta):
    notte(db, "2026-03-10")
    assert history.step(db, fetch=Finto(storta), now=ADESSO) == "bad_answer"
    assert scritte(db) == []


def test_the_archive_is_asked_for_the_same_hours_as_the_forecast_without_the_wind_aloft():
    assert "wind_speed_250hPa" in openmeteo.VARIABLES
    assert set(history.VARIABLES) == {
        "cloud_cover", "cloud_cover_low", "cloud_cover_mid", "cloud_cover_high", "temperature_2m",
        "relative_humidity_2m", "dew_point_2m", "wind_speed_10m", "wind_gusts_10m", "precipitation",
    }  # fmt: skip


def test_the_nights_page_reads_the_weather_of_each_night_as_written(db):
    """Chi legge non ricalcola: `ok` col riassunto scritto, `waiting` finche' non c'e', `unknown`
    senza fuso."""
    from astrolog.spine import night_moons
    from astrolog.spine import nights as notti

    notte(db, "2026-03-10")
    notte(db, "2026-09-22")
    notte(db, "2026-03-11", sito=2)
    history.step(db, fetch=Finto(archivio()), now=ADESSO)
    night_moons.refresh(db)  # notti scritte a mano: la loro Luna la scrive chi scrive, come group
    per_data = {
        r["night_date"]: r["weather"]
        for r in notti.page(
            db,
            ids=[r[0] for r in db.execute("SELECT id FROM nights")],
            weather=notti.Observed(history.KIND, history.arrives_on),
            rule=MoonRule(),
        )
    }
    assert per_data["2026-03-10"]["state"] == "ok"
    assert per_data["2026-03-10"]["verdict"] == "go"
    assert per_data["2026-03-10"]["usable_hours"] == per_data["2026-03-10"]["window_hours"]
    assert per_data["2026-09-22"]["state"] == "waiting"
    assert per_data["2026-09-22"]["verdict"] is None
    assert history.KIND == "observed"
    assert per_data["2026-03-11"]["state"] == "unknown"


def test_the_archive_is_never_asked_for_days_that_have_not_happened_yet(db):
    """L'archivio rifiuta (400) una richiesta che arriva nel futuro: si chiede fino all'ultima
    notte che serve, e un giorno di margine per il suo mattino."""
    notte(db, "2026-03-10")
    notte(db, "2026-04-02")
    finto = Finto(archivio())
    history.step(db, fetch=finto, now=ADESSO)
    assert "end_date=2026-04-04" in finto.chiesti[0]


def test_the_first_night_old_enough_is_the_one_whose_morning_has_five_days(db):
    notte(db, "2026-09-20")
    assert history.step(db, fetch=Finto(archivio()), now=ADESSO) == "ok"
    assert [r["night_date"] for r in scritte(db)] == ["2026-09-20"]


def test_a_call_covers_a_year_to_the_day(db):
    """Un anno esatto: la notte di un anno dopo entra, quella del giorno dopo va al giro dopo."""
    for data in ("2024-03-01", "2025-03-01", "2025-03-02"):
        notte(db, data)
    finto = Finto(archivio(inizio="2024-02-01T00:00", giorni=800))
    history.step(db, fetch=finto, now=ADESSO)
    assert [r["night_date"] for r in scritte(db)] == ["2024-03-01", "2025-03-01"]


def test_a_night_that_fails_its_call_does_not_stop_the_nights_after_it(db):
    """Il 10 fa fallire ogni chiamata che lo comprende: il giro dopo lo chiede da solo, quello dopo
    lo salta e porta le altre; si riprova poi, non si perde."""
    for data in ("2026-03-10", "2026-03-20", "2026-04-15"):
        notte(db, data)
    chiesti = []

    def archivio_rotto(url):
        chiesti.append(url)
        return "<html/>" if "start_date=2026-03-09" in url else archivio()

    giri = [
        history.step(db, fetch=archivio_rotto, now=ADESSO + timedelta(minutes=16 * i))
        for i in range(3)
    ]
    assert giri == ["bad_answer", "bad_answer", "ok"]
    assert "end_date=2026-03-12" in chiesti[1]
    assert [r["night_date"] for r in scritte(db)] == ["2026-03-20", "2026-04-15"]
    history.step(db, fetch=archivio_rotto, now=ADESSO + timedelta(minutes=48))
    assert "start_date=2026-03-09" in chiesti[3]


def test_two_failing_nights_in_a_row_do_not_stop_the_nights_after_them(db):
    for data in ("2026-03-10", "2026-03-11", "2026-03-20"):
        notte(db, data)

    def archivio_rotto(url):
        rotti = ("start_date=2026-03-09", "start_date=2026-03-10")
        return "<html/>" if any(r in url for r in rotti) else archivio()

    for i in range(8):
        history.step(db, fetch=archivio_rotto, now=ADESSO + timedelta(minutes=16 * i))
    assert [r["night_date"] for r in scritte(db)] == ["2026-03-20"]


def test_a_lone_night_that_failed_twice_is_asked_again_when_the_archive_is_back(db):
    """Due giri senza rete non sono colpa della notte: al ritorno dell'archivio arriva."""
    notte(db, "2026-03-10")
    finto = Finto(OSError(), OSError(), archivio())
    giri = [history.step(db, fetch=finto, now=ADESSO + timedelta(minutes=16 * i)) for i in range(4)]
    assert giri[:3] == ["unreachable", "unreachable", "ok"]
    assert len(scritte(db)) == 1


def test_a_night_the_archive_never_gives_is_no_longer_asked_and_says_unavailable(db):
    """Una notte che l'archivio rifiuta da sola in tre giorni diversi non si chiede piu' e la
    pagina lo dice; due giri lo stesso giorno contano uno."""
    from astrolog.spine import night_moons
    from astrolog.spine import nights as notti

    notte(db, "2026-03-10")
    storta = Finto(*["<html/>"] * 8)
    momenti = [ADESSO + timedelta(minutes=16 * i) for i in range(3)]  # stesso giorno
    momenti += [ADESSO + timedelta(days=d) for d in (1, 2, 3, 4)]
    giri = [history.step(db, fetch=storta, now=m) for m in momenti]
    assert giri == ["bad_answer"] * 6 + [None]
    night_moons.refresh(db)
    (riga,) = notti.page(
        db,
        ids=[r[0] for r in db.execute("SELECT id FROM nights")],
        weather=notti.Observed(history.KIND, history.arrives_on),
        rule=MoonRule(),
    )
    assert riga["weather"]["state"] == "unavailable"
    assert riga["weather"]["arrives_on"] is None


def test_a_silent_archive_never_makes_a_night_unavailable(db):
    """Senza rete la notte non ha colpa: si riprova sempre."""
    notte(db, "2026-03-10")
    muto = Finto(*[OSError()] * 6, archivio())
    giri = [history.step(db, fetch=muto, now=ADESSO + timedelta(days=d)) for d in range(7)]
    assert giri[-1] == "ok"


def test_a_night_the_archive_covers_only_in_part_is_not_written(db):
    """La notte del 10 finisce il mattino dell'11: un archivio che si ferma prima non la scrive a
    meta', e si riprova."""
    notte(db, "2026-03-10")
    corto = archivio(inizio="2026-03-09T00:00", giorni=2)
    assert history.step(db, fetch=Finto(corto), now=ADESSO) == "bad_answer"
    assert scritte(db) == []


@pytest.mark.sorgente
def test_the_weather_of_a_night_is_joined_in_one_place():
    """Quale riga del meteo e' di quale notte si scrive una volta (Issue #16): Notti, storico,
    calendario e criteri la leggono dalla stessa casa."""
    radice = Path(history.__file__).parent.parent
    scritte_qui = [
        p.name
        for p in radice.rglob("*.py")
        if "w.night_date = n.night_date" in p.read_text(encoding="utf-8")
    ]
    assert scritte_qui == ["night_weather.py"]


def test_the_nights_without_frames_of_the_years_you_shot_are_filled_from_the_first(db):
    """Statistiche (ADR 0024): una notte buona in cui non sei uscito ha il suo meteo. Dalla prima
    notte del sito, e solo negli anni con notti: il 2025, senza, non si chiede."""
    notte(db, "2024-12-29")
    notte(db, "2026-01-03")
    finto = Finto(archivio(inizio="2024-12-01T00:00", giorni=800))
    while history.fill(db, fetch=finto, now=datetime(2026, 1, 12, 10, 0, tzinfo=UTC)):
        pass
    assert [r["night_date"] for r in scritte(db)] == [
        "2024-12-30", "2024-12-31", "2026-01-01", "2026-01-02", "2026-01-04", "2026-01-05",
    ]  # fmt: skip
    assert {r["source"] for r in scritte(db)} == {Source.ARCHIVE}


def test_the_nights_without_frames_never_stop_the_nights_shot(db):
    """Due giri, due conti: un rifiuto al riempimento non fa aspettare le notti riprese."""
    notte(db, "2026-03-10")
    assert history.fill(db, fetch=Finto("<html/>"), now=ADESSO) == "bad_answer"
    assert history.fill(db, fetch=Finto(archivio()), now=ADESSO) is None
    assert history.step(db, fetch=Finto(archivio()), now=ADESSO) == "ok"


def test_a_filled_night_asks_nothing_twice_and_leaves_the_setups_gusts(db, monkeypatch):
    chiamate = []
    monkeypatch.setattr(history.setup_gusts, "rebuild", chiamate.append)
    notte(db, "2026-09-18")
    finto = Finto(archivio())
    assert history.fill(db, fetch=finto, now=ADESSO) == "ok"
    assert history.fill(db, fetch=finto, now=ADESSO) is None
    assert (len(finto.chiesti), chiamate) == (1, [])
    assert [r["night_date"] for r in scritte(db)] == ["2026-09-19", "2026-09-20"]


def test_the_last_night_due_ends_five_days_ago():
    """La stessa regola di `asked_from`, letta al contrario."""
    ultima = history.last_due(date(2026, 9, 30))
    assert ultima == "2026-09-24"
    assert history.asked_from(ultima) == "2026-09-30"


def test_the_archive_is_asked_for_the_place_of_the_site(db):
    notte(db, "2026-03-10")
    finto = Finto(archivio())
    history.step(db, fetch=finto, now=ADESSO)
    assert finto.chiesti[0].startswith(history.URL + "?")
    assert "latitude=45.55" in finto.chiesti[0]
    assert "longitude=11.5&" in finto.chiesti[0]


def test_a_site_that_waits_or_is_too_recent_does_not_stop_the_next_one(db):
    db.execute("UPDATE sites SET timezone = 'Europe/Rome' WHERE id = 2")
    notte(db, "2026-09-24")
    notte(db, "2026-03-10", sito=2)
    assert history.step(db, fetch=Finto(archivio()), now=ADESSO) == "ok"
    assert [r["site_id"] for r in scritte(db)] == [2]
    notte(db, "2026-03-11")
    notte(db, "2026-03-11", sito=2)
    assert history.step(db, fetch=Finto("<html/>"), now=ADESSO) == "bad_answer"
    assert history.step(db, fetch=Finto(archivio()), now=ADESSO) == "ok"
    assert [r["site_id"] for r in scritte(db)] == [2, 2]


def test_a_night_passed_over_stays_so_while_another_is_asked_alone(db):
    """Il 10 fallisce da solo e si salta; poi la rete cade e il 20 si chiede da solo: il giro dopo
    va avanti, non torna al 10."""
    for data in ("2026-03-10", "2026-03-20", "2026-04-15"):
        notte(db, data)
    finto = Finto("<html/>", "<html/>", OSError(), archivio(), archivio())
    for i in range(5):
        history.step(db, fetch=finto, now=ADESSO + timedelta(minutes=16 * i))
    assert "start_date=2026-04-14" in finto.chiesti[-1]
    assert [r["night_date"] for r in scritte(db)] == ["2026-03-20", "2026-04-15"]


def test_left_alone_both_walks_read_the_clock_in_utc(db, monkeypatch):
    fusi = []

    class Orologio(datetime):
        @classmethod
        def now(cls, tz=None):
            fusi.append(tz)
            return ADESSO

    monkeypatch.setattr(history, "datetime", Orologio)
    assert history.step(db) is None
    assert history.fill(db) is None
    assert fusi == [UTC, UTC]


def test_a_night_shot_left_behind_by_a_fallen_round_still_reaches_the_gusts(db, monkeypatch):
    """Il riempimento non scrive le notti riprese: le scrive il loro giro, che rifa' le raffiche."""
    chiamate = []
    monkeypatch.setattr(history.setup_gusts, "rebuild", chiamate.append)
    notte(db, "2026-09-18")
    assert history.step(db, fetch=Finto("<html/>"), now=ADESSO) == "bad_answer"
    dopo = ADESSO + timedelta(minutes=1)
    assert history.step(db, fetch=Finto(archivio()), now=dopo) is None
    assert history.fill(db, fetch=Finto(archivio()), now=dopo) == "ok"
    assert chiamate == []
    piu_tardi = ADESSO + timedelta(minutes=16)
    assert history.step(db, fetch=Finto(archivio()), now=piu_tardi) == "ok"
    assert chiamate == [db]
    assert [r["night_date"] for r in scritte(db)] == ["2026-09-18", "2026-09-19", "2026-09-20"]
