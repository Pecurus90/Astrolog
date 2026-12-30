"""Il seeing Meteoblue con la chiave dell'utente: letto ora per ora, chiesto con la cadenza che il
tetto dei crediti concede, e la chiave che non esce mai intera.

Le risposte finte hanno la forma di quelle vere, misurate il 26/9/2026 con una chiave gratuita.
"""

import io
import json
import urllib.error
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from astrolog.db import config
from astrolog.weather import meteoblue, sky
from test_weather_forecast import ADESSO, SITO, db, righe  # noqa: F401 - `db` e' una fixture
from test_weather_sky import Instradato, aria

CHIAVE = "segretissima1234"


def seeing(inizio="2026-09-25 00:00", ore=169, valore=0.9):
    t0 = datetime.fromisoformat(inizio)
    return {
        "metadata": {"utc_timeoffset": 0.0},
        "units": {"time": "YYYY-MM-DD hh:mm", "windspeed": "ms-1"},
        "data_1h": {
            "time": [(t0 + timedelta(hours=i)).strftime("%Y-%m-%d %H:%M") for i in range(ore)],
            "seeing_arcsec": [valore] * ore,
            "jetstream": [17.0] * ore,
        },
    }


def rifiuto(url):
    return urllib.error.HTTPError(url, 403, "Forbidden", {}, io.BytesIO(b"no"))  # type: ignore[arg-type]


def servizi(**cambi):
    return Instradato(**{"air-quality": aria(), "packages/seeing-1h": seeing(), **cambi})


def con_la_chiave(conn):
    config.write(conn, "meteoblue_key", CHIAVE)


def chiesti_a_meteoblue(finto):
    return [u for u in finto.chiesti if "seeing-1h" in u]


def test_the_seeing_is_read_hour_by_hour_in_utc_as_a_single_value():
    tempi, serie = meteoblue.parse(seeing(ore=2, valore=1.24))
    assert [t.isoformat() for t in tempi] == [
        "2026-09-25T00:00:00+00:00",
        "2026-09-25T01:00:00+00:00",
    ]
    assert serie == {"seeing_arcsec": [1.24, 1.24]}


def test_the_offset_the_service_declares_is_applied():
    risposta = seeing(ore=1)
    risposta["metadata"]["utc_timeoffset"] = 2.0
    tempi, _ = meteoblue.parse(risposta)
    assert tempi[0].isoformat() == "2026-09-24T22:00:00+00:00"


@pytest.mark.parametrize(
    "storta",
    [
        "<html/>",
        {},
        {"data_1h": {}},
        {"data_1h": {"time": ["ieri"]}},
        {"data_1h": {"time": ["2026-09-25 00:00"], "seeing_arcsec": []}},
    ],
)
def test_an_answer_that_is_not_a_seeing_forecast_is_refused(storta):
    with pytest.raises(meteoblue.BadAnswerError):
        meteoblue.parse(storta)


def test_without_a_key_meteoblue_is_never_asked(db):  # noqa: F811
    finto = servizi()
    sky.refresh(db, SITO, fetch=finto, now=ADESSO)
    assert chiesti_a_meteoblue(finto) == []
    assert "meteoblue" not in {r["source"] for r in righe(db)}


def test_with_a_key_the_seeing_is_written_and_not_asked_again_before_its_time(db):  # noqa: F811
    """Il tetto gratuito regge circa tre chiamate al giorno: si chiede al massimo ogni dodici ore,
    e il conto sopravvive a un riavvio perche' l'ultimo tentativo e' scritto."""
    con_la_chiave(db)
    finto = servizi()
    sky.refresh(db, SITO, fetch=finto, now=ADESSO)
    assert len(chiesti_a_meteoblue(finto)) == 1
    assert "meteoblue" in {r["source"] for r in righe(db)}
    sky.refresh(db, SITO, fetch=finto, now=ADESSO + timedelta(hours=11, minutes=59))
    assert len(chiesti_a_meteoblue(finto)) == 1
    sky.refresh(db, SITO, fetch=finto, now=ADESSO + timedelta(hours=12))
    assert len(chiesti_a_meteoblue(finto)) == 2


def test_meteoblue_is_asked_at_most_twice_a_day_and_the_credits_would_allow_more():
    """Il minimo di dodici ore decide: il tetto dei crediti ne reggerebbe di piu'."""
    assert meteoblue.MIN_GAP_H == 12
    assert meteoblue.CALLS_PER_YEAR > 2 * 365  # il tetto non e' cio' che frena


def test_a_key_the_service_refuses_drops_its_seeing_and_says_why(db):  # noqa: F811
    """Una chiave rifiutata non vale piu': il suo seeing vecchio non resta a fingere di essere
    quello di stanotte: la notte resta senza seeing."""
    con_la_chiave(db)
    sky.refresh(db, SITO, fetch=servizi(), now=ADESSO)
    rifiutata = servizi(**{"packages/seeing-1h": rifiuto("https://x?apikey=" + CHIAVE)})
    sky.refresh(db, SITO, fetch=rifiutata, now=ADESSO + timedelta(days=3))
    restano = {r["night_date"] for r in righe(db) if r["source"] == "meteoblue"}
    assert restano and all(notte < "2026-09-28" for notte in restano)
    assert meteoblue.last_attempt(db, SITO.id)["status"] == "refused"


def test_a_refused_key_keeps_the_seeing_of_the_nights_gone_by(db):  # noqa: F811
    """Il seeing di una notte passata e' successo davvero: serve alle statistiche. Marco,
    18/10/2026: va via solo da stanotte in poi."""
    con_la_chiave(db)
    sky.refresh(db, SITO, fetch=servizi(), now=ADESSO)
    passate = [tuple(r) for r in righe(db) if r["source"] == "meteoblue" and r[0] < "2026-09-28"]
    meteoblue.forget(db, now=ADESSO + timedelta(days=3))
    dopo = [tuple(r) for r in righe(db) if r["source"] == "meteoblue"]
    assert passate and dopo == passate


def test_a_silent_service_keeps_the_seeing_it_gave_last_time(db):  # noqa: F811
    """Un silenzio non dice niente della chiave: resta il seeing di prima."""
    con_la_chiave(db)
    sky.refresh(db, SITO, fetch=servizi(), now=ADESSO)
    prima = [tuple(r) for r in righe(db) if r["source"] == "meteoblue"]
    muto = servizi(**{"packages/seeing-1h": TimeoutError()})
    sky.refresh(db, SITO, fetch=muto, now=ADESSO + timedelta(hours=12))
    assert [tuple(r) for r in righe(db) if r["source"] == "meteoblue"] == prima
    assert meteoblue.last_attempt(db, SITO.id)["status"] == "unreachable"


def test_credits_run_out_keep_the_key_and_the_seeing_it_gave(db):  # noqa: F811
    """Un 429 sono richieste o crediti finiti (RFC 6585 4), non la chiave sbagliata: il seeing
    di prima resta, e il prossimo tentativo aspetta il freno delle dodici ore."""
    con_la_chiave(db)
    sky.refresh(db, SITO, fetch=servizi(), now=ADESSO)
    prima = [tuple(r) for r in righe(db) if r["source"] == "meteoblue"]
    finiti = servizi(**{"packages/seeing-1h": guasto(429)})
    sky.refresh(db, SITO, fetch=finiti, now=ADESSO + timedelta(hours=12))
    assert [tuple(r) for r in righe(db) if r["source"] == "meteoblue"] == prima
    assert meteoblue.last_attempt(db, SITO.id)["status"] == "limited"
    assert not meteoblue.due(db, SITO.id, ADESSO + timedelta(hours=13))


def test_the_key_never_reaches_the_log(db, caplog):  # noqa: F811
    caplog.set_level("DEBUG")
    con_la_chiave(db)
    sky.refresh(db, SITO, fetch=servizi(**{"packages/seeing-1h": TimeoutError(CHIAVE)}), now=ADESSO)
    sky.refresh(
        db,
        SITO,
        fetch=servizi(**{"packages/seeing-1h": rifiuto(CHIAVE)}),
        now=ADESSO + timedelta(hours=12),
    )
    assert caplog.records
    assert CHIAVE not in caplog.text
    assert all(
        CHIAVE not in json.dumps(getattr(r, "__dict__", {}), default=str) for r in caplog.records
    )


def test_the_key_is_tried_on_the_account_before_it_is_kept():
    conto = {"items": [{"request_type": "seeing-1h", "request_credits": 8000}], "metadata": {}}
    assert meteoblue.check_key(CHIAVE, fetch=Instradato(**{"account/usage": conto})) == "ok"
    assert (
        meteoblue.check_key(CHIAVE, fetch=Instradato(**{"account/usage": rifiuto("x")}))
        == "refused"
    )
    assert (
        meteoblue.check_key(CHIAVE, fetch=Instradato(**{"account/usage": {"x": 1}})) == "bad_answer"
    )
    assert (
        meteoblue.check_key(CHIAVE, fetch=Instradato(**{"account/usage": TimeoutError()}))
        == "unreachable"
    )


def test_the_seeing_is_asked_for_seven_days_in_utc():
    """Sette notti, come dicono il primo avvio e la guida; e in UTC, come ogni altra fonte."""
    indirizzo = meteoblue.url(45.87, 11.51, CHIAVE)
    assert "forecastDays=7" in indirizzo
    assert "tz=UTC" in indirizzo


def guasto(codice):
    return urllib.error.HTTPError("x", codice, "x", {}, io.BytesIO(b""))  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("codice", "esito"),
    [
        (400, "refused"),
        (401, "refused"),
        (403, "refused"),
        (429, "limited"),
        (500, "unreachable"),
        (503, "unreachable"),
    ],
)
def test_only_a_refusal_of_the_key_is_a_refusal_and_a_broken_service_is_not(codice, esito):
    """Un 503 e' il servizio giu', non la chiave sbagliata: dirlo rifiuto manderebbe a cambiare
    una chiave buona."""
    assert (
        meteoblue.check_key(CHIAVE, fetch=Instradato(**{"account/usage": guasto(codice)})) == esito
    )


def test_a_short_key_never_comes_out_whole():
    assert config.hint("abcd") == "..."
    assert config.hint("abcde") == "...bcde"
    assert config.hint(None) is None


def _seeing_scritto(conn):
    return {
        r[0]: r[1]
        for r in conn.execute(
            "SELECT night_date, json_extract(summary_json, '$.seeing_arcsec') FROM weather_nights"
            " WHERE source = 'meteoblue' AND kind = 'forecast' ORDER BY night_date"
        )
    }


def test_a_new_forecast_keeps_the_seeing_of_the_nights_gone_by(db):  # noqa: F811
    """Le Statistiche leggono il seeing delle notti passate: una previsione nuova riscrive da
    stanotte in poi, e la notte che e' gia' cominciata tiene la media delle sue ore intere."""
    con_la_chiave(db)
    sky.refresh(db, SITO, fetch=servizi(), now=ADESSO)
    prima = _seeing_scritto(db)
    assert set(prima.values()) == {0.9}
    nuovo = servizi(**{"packages/seeing-1h": seeing(inizio="2026-09-28 00:00", valore=2.0)})
    sky.refresh(db, SITO, fetch=nuovo, now=ADESSO + timedelta(days=2, hours=17))
    dopo = _seeing_scritto(db)
    notte_in_corso = "2026-09-27"
    assert {d: v for d, v in dopo.items() if d <= notte_in_corso} == {
        d: v for d, v in prima.items() if d <= notte_in_corso
    }
    assert {v for d, v in dopo.items() if d > notte_in_corso} == {2.0}
    # the air has no summary, and its nights gone by are not kept
    arie = [r for r in righe(db) if r["source"] == "cams"]
    assert {r["summary_json"] for r in arie} == {None}
    assert min(r["night_date"] for r in arie) == notte_in_corso


def test_a_night_that_lost_its_first_hour_keeps_what_it_had(db):  # noqa: F811
    """La notte del 25 comincia a mezzogiorno a Roma, le 10 UTC: una serie dalle 11 e' gia' in
    ritardo, anche se in UTC non e' ancora mezzogiorno."""
    con_la_chiave(db)
    sky.refresh(db, SITO, fetch=servizi(), now=ADESSO)
    tardi = Instradato(
        **{
            "air-quality": aria(inizio="2026-09-25T11:00"),
            "packages/seeing-1h": seeing(inizio="2026-09-25 11:00", valore=2.0),
        }
    )
    sky.refresh(db, SITO, fetch=tardi, now=ADESSO + timedelta(hours=12))
    assert _seeing_scritto(db)["2026-09-25"] == 0.9
    assert {r["summary_json"] for r in righe(db) if r["source"] == "cams"} == {None}


def test_the_night_s_seeing_is_the_mean_of_its_dark(db):  # noqa: F811
    """Il seeing del giorno non c'entra con la notte; una notte senza numeri nel buio non ne ha."""
    con_la_chiave(db)
    risposta_ = seeing()
    ore = [int(t[11:13]) for t in risposta_["data_1h"]["time"]]
    risposta_["data_1h"]["seeing_arcsec"] = [1.0 if h >= 18 or h < 5 else 9.0 for h in ore]
    sky.refresh(db, SITO, fetch=servizi(**{"packages/seeing-1h": risposta_}), now=ADESSO)
    assert _seeing_scritto(db)["2026-09-25"] == 1.0
    risposta_["data_1h"]["seeing_arcsec"] = [None if h >= 18 or h < 5 else 9.0 for h in ore]
    db.execute("DELETE FROM weather_nights")
    dopo = ADESSO + timedelta(hours=12)
    sky.refresh(db, SITO, fetch=servizi(**{"packages/seeing-1h": risposta_}), now=dopo)
    scritti = [r["summary_json"] for r in righe(db) if r["source"] == "meteoblue"]
    assert set(scritti) == {None}


def test_tonight_is_the_site_s_even_across_the_world(db):  # noqa: F811
    """Le 02 UTC del 25 sono le 14 ad Auckland: la notte del 25 e' cominciata, e le ore scritte
    sono quelle del suo orologio."""
    auckland = replace(SITO, timezone="Pacific/Auckland")
    sky.refresh(db, auckland, fetch=servizi(), now=datetime(2026, 9, 25, 2, 0, tzinfo=UTC))
    prima = next(r for r in righe(db) if r["source"] == "cams")
    assert prima["night_date"] == "2026-09-25"
    assert json.loads(prima["hourly_json"])[0]["at"] == "2026-09-25T12:00:00+12:00"
