"""Che luna fa stanotte, chiesto dalla rotta: il giro intero, dal sito predefinito alla risposta.

Le prove del calcolo stanno in `test_ephemeris_moon.py`. Qui si guarda cio' che il calcolo da
solo non puo' sbagliare: **da quale sito**, **in quale notte**, e cosa succede quando un sito di
casa non c'e'.
"""

import dataclasses
import datetime as dt
import itertools
import typing
import zoneinfo

import pytest

from astrolog.api.models_tonight import PhaseKey
from astrolog.clock import night_window
from astrolog.ephemeris import moon
from astrolog.units import bortle_of
from conftest import db

# i siti nascono al sito buio: creandoli l'app chiede l'altitudine, e qui nessun servizio risponde
pytestmark = [
    pytest.mark.filterwarnings("ignore:Tried to get polar motions:"),
    pytest.mark.usefixtures("offline"),
]


def orologio(monkeypatch, quando: str) -> None:
    """L'ora ferma per chi scrive il cielo e per chi lo legge: prima di creare il sito, che lo
    scrive subito (#96)."""
    monkeypatch.setattr("astrolog.api.tonight.now_iso", lambda: quando)
    monkeypatch.setattr("astrolog.api.tonight_sky.now_iso", lambda: quando)


def crea_sito(client_vuoto, nome, lat, lon, sky_sqm=None):
    """Un sito predefinito. Senza `sky_sqm` la classe del suo cielo resta **non dichiarata**, che e'
    lo stato di chi salta quella domanda al primo avvio."""
    corpo = {"name": nome, "latitude": lat, "longitude": lon, "is_default": True}
    if sky_sqm is not None:
        corpo["sky_sqm"] = sky_sqm
    r = client_vuoto.post("/api/v1/sites", json=corpo)
    assert r.status_code == 201, r.text
    return r.json()


def test_without_a_home_site_there_is_no_moon_and_it_is_said(client_vuoto):
    """Chi ha saltato il primo avvio non ha un sito: non c'e' nessuna luna da mostrare, e la
    rotta lo **dice** invece di calcolarla su un posto inventato. Un numero verosimile sarebbe
    peggio di un vuoto, perche' non si distingue da uno vero."""
    r = client_vuoto.get("/api/v1/tonight")

    assert r.status_code == 200, r.text
    detto = r.json()
    # il cielo segue la stessa regola: niente sito, niente notte da dividere in fasce
    assert detto == {
        "night": None,
        "site": None,
        "moon": None,
        "sky_bands": [],
        "dark_s": None,
        "weather": None,
        "chart": None,
        "planets": [],
        "moonless_dark": [],
        "moonless_all_night": False,
        "moon_in_dark": None,
        "shooting": [],
        "broadband_dark_s": None,
        "narrowband_dark_s": None,
        "shooting_kind": None,
        "highest_planet": None,
        "night_ends_at": None,
        "next_good": None,
        "dark_returns": None,
    }


def test_with_a_home_site_the_moon_is_told_with_its_night(client_vuoto):
    """Col sito predefinito arrivano i due numeri che il piede della barra mostra, e la **notte** a
    cui si riferiscono: senza quella, chi li mostra non sa quando sono scaduti."""
    crea_sito(client_vuoto, "Vicenza", 45.5455, 11.5354)

    detto = client_vuoto.get("/api/v1/tonight").json()

    assert detto["site"]["name"] == "Vicenza"
    assert detto["night"] is not None and len(detto["night"]) == len("2026-09-19")
    assert detto["moon"]["phase_key"] in moon.PHASES
    assert 0 <= detto["moon"]["illumination_pct"] <= 100


def test_tonight_says_when_its_night_ends_at_the_site_s_noon(client_vuoto):
    """Issue #20: il piede si rileggeva a tempo, un'ora dopo; ora sa quando la sua notte finisce,
    al mezzogiorno del sito, e si rilegge li'."""
    from datetime import datetime
    from zoneinfo import ZoneInfo

    crea_sito(client_vuoto, "Vicenza", 45.5455, 11.5354)
    detto = client_vuoto.get("/api/v1/tonight").json()
    fine = datetime.fromisoformat(detto["night_ends_at"]).astimezone(ZoneInfo("Europe/Rome"))
    assert (fine.hour, fine.minute) == (12, 0)
    assert fine.date().isoformat() > detto["night"]


def test_the_moon_comes_from_the_home_site_not_from_any_site(client_vuoto):
    """Due siti lontani danno due orari diversi, e quello che vale e' **quello di casa**: senza
    questa riga la rotta potrebbe prendere il primo che trova e nessuno se ne accorgerebbe --
    l'altro sito sarebbe pure un sito vero."""
    crea_sito(client_vuoto, "Vicenza", 45.5455, 11.5354)
    da_vicenza = client_vuoto.get("/api/v1/tonight").json()

    lontano = crea_sito(client_vuoto, "Auckland", -36.8485, 174.7633)
    assert lontano["is_default"] is True  # l'ultimo creato di casa prende il posto
    da_auckland = client_vuoto.get("/api/v1/tonight").json()

    assert da_vicenza["site"]["name"] == "Vicenza"
    assert da_auckland["site"]["name"] == "Auckland"
    assert da_vicenza["moon"]["rise"] != da_auckland["moon"]["rise"]


def test_the_night_is_the_one_of_the_site_not_of_the_server(client_vuoto, monkeypatch):
    """La notte va da mezzogiorno a mezzogiorno **nel fuso del sito**, non del server.

    Si ferma l'orologio alle **08:00 UTC** del 15 luglio. A Vicenza sono le 10 del mattino:
    prima di mezzogiorno, quindi si e' ancora nella notte cominciata il **14**. Ad Auckland sono
    le 20 di sera: dopo mezzogiorno, quindi la notte e' quella del **15**. Stesso istante, due
    notti diverse -- ed e' diverso **perche' si guarda il fuso del sito**. Chi leggesse l'ora del
    server ne direbbe una sola, e sarebbe sbagliata per uno dei due."""
    orologio(monkeypatch, "2026-07-15T08:00:00.000Z")

    crea_sito(client_vuoto, "Vicenza", 45.5455, 11.5354)
    qui = client_vuoto.get("/api/v1/tonight").json()
    crea_sito(client_vuoto, "Auckland", -36.8485, 174.7633)
    la = client_vuoto.get("/api/v1/tonight").json()

    assert qui["night"] == "2026-07-14", qui
    assert la["night"] == "2026-07-15", la


def test_a_night_without_dark_says_when_the_dark_returns(client_vuoto, monkeypatch):
    """A Tromso a maggio il Sole non scende sotto -18 gradi: la rotta dice la notte in cui il buio
    torna, la tavola la scrive ("fino al 12 agosto"). Con il buio stanotte non dice niente."""
    orologio(monkeypatch, "2027-05-01T16:00:00.000Z")
    crea_sito(client_vuoto, "Tromso", 69.65, 18.96)
    polare = client_vuoto.get("/api/v1/tonight").json()
    crea_sito(client_vuoto, "Vicenza", 45.5455, 11.5354)
    qui = client_vuoto.get("/api/v1/tonight").json()

    assert polare["dark_s"] == 0, polare["dark_s"]
    assert polare["dark_returns"] is not None and polare["dark_returns"] > "2027-07-01"
    assert qui["dark_s"] > 0 and qui["dark_returns"] is None


def test_a_dark_broken_by_twilight_comes_in_its_stretches(client_vuoto):
    """Lat 85, lon 100, 2/1/2026 (Issue #18): il mezzogiorno dell'orologio e' lontano dal solare,
    il crepuscolo cade a meta' finestra; il buio arriva in due tratti, non come 12:00-12:00."""
    from astrolog.api.tonight_sky import sky_of
    from astrolog.site_of import home_site

    crea_sito(client_vuoto, "Polo", 85.0, 100.0)
    conn = db(client_vuoto)
    conn.execute("UPDATE sites SET timezone = 'Asia/Shanghai'")  # in mare e' Etc/GMT-7
    casa = home_site(conn)
    assert casa is not None
    detto = sky_of(conn, casa, "2026-01-02")
    conn.close()

    assert detto is not None and detto.chart is not None
    tratti = [(s.starts_at[11:16], s.ends_at[11:16]) for s in detto.chart.dark]
    assert tratti == [("12:00", "12:41"), ("14:07", "12:00")]
    assert detto.chart.dark_all_night is False
    assert detto.moonless_all_night is False


def test_a_dark_night_with_the_moon_always_down_is_moonless_all_night(client_vuoto, monkeypatch):
    """Lat 85, 20/12/2025: buio da bordo a bordo e Luna sempre sotto, senza Luna tutta la notte."""
    orologio(monkeypatch, "2025-12-20T10:00:00.000Z")
    crea_sito(client_vuoto, "Polo", 85.0, 100.0)
    detto = client_vuoto.get("/api/v1/tonight").json()
    assert detto["chart"]["dark_all_night"] is True
    assert detto["moonless_all_night"] is True


def test_the_window_lasts_the_real_night_not_a_fixed_day(client_vuoto, monkeypatch):
    """La notte del cambio d'ora **non dura ventiquattro ore**: a Roma ne dura 23 in primavera e
    25 in autunno. Contandone 24 fisse si guarderebbe un'ora della notte dopo, o si perderebbe
    l'ultima di questa -- e un attraversamento che cade proprio li' finirebbe nel posto
    sbagliato. La finestra si misura fra i due mezzogiorni veri."""
    import datetime as dt

    from astrolog.clock import night_window

    primavera, quante = night_window("2027-03-27", "Europe/Rome")
    assert quante == 23, quante
    autunno, quante_autunno = night_window("2027-10-30", "Europe/Rome")
    assert quante_autunno == 25, quante_autunno
    # e comincia sempre a mezzogiorno, che nessuna transizione toglie
    for quando in (primavera, autunno):
        assert quando.hour == 12, quando
    assert isinstance(primavera, dt.datetime)


def test_a_site_whose_timezone_no_longer_exists_does_not_break_the_page(client_vuoto, monkeypatch):
    """Un fuso salvato che il sistema non conosce piu' -- succede quando il database dei fusi
    cambia -- non deve diventare un 500: il sito si legge lo stesso, senza la sua luna. Senza
    l'uscita anticipata, il conto del mezzogiorno solleverebbe e la pagina cadrebbe intera."""
    crea_sito(client_vuoto, "Vicenza", 45.5455, 11.5354)
    monkeypatch.setattr("astrolog.api.tonight.night_date", lambda *a, **k: None)

    r = client_vuoto.get("/api/v1/tonight")

    assert r.status_code == 200, r.text
    detto = r.json()
    assert detto["site"]["name"] == "Vicenza"
    assert detto["night"] is None and detto["moon"] is None


def test_the_phase_is_asked_in_the_middle_of_the_night_not_at_noon(client_vuoto, monkeypatch):
    """La Luna cambia circa il sei per cento al giorno: chiesta a mezzogiorno, chi guarda la barra
    alle undici di sera legge il numero di dodici ore prima. Misurato: 48% contro 54% sulla stessa
    notte. Si chiede a **meta' finestra**, che e' l'ora in cui si osserva."""
    chiesto = []
    vera = moon.phase
    monkeypatch.setattr("astrolog.ephemeris.moon.phase", lambda q: chiesto.append(q) or vera(q))
    crea_sito(client_vuoto, "Vicenza", 45.5455, 11.5354)

    client_vuoto.get("/api/v1/tonight")

    # una per notte scritta, stanotte e la dopo (#96); la lettura non la chiede
    assert len(chiesto) == 2, chiesto
    # **Dentro la finestra**, non solo a un'ora che somiglia a mezzanotte: andando all'indietro
    # invece che in avanti si arriva lo stesso alle 00:00, ma della notte prima -- e guardando
    # solo l'ora la prova resterebbe verde (visto: il sabotaggio sopravviveva).
    notte = client_vuoto.get("/api/v1/tonight").json()["night"]
    comincia, quante = night_window(notte, "Europe/Rome")
    finisce = comincia.astimezone(dt.UTC) + dt.timedelta(hours=quante)  # in UTC: vedi sotto
    assert comincia < chiesto[0] < finisce, (chiesto[0], comincia)
    assert chiesto[0].astimezone(zoneinfo.ZoneInfo("Europe/Rome")).hour == 0, chiesto[0]


def test_the_route_sends_the_curve_and_the_highest_point(client_vuoto):
    """Il piede della barra disegna l'andamento della notte, e il pannello ne scrivera' i numeri:
    tutti e due escono **dalla rotta**, gia' fatti.

    Si guarda che la curva **copra la notte**, non che esista: una curva che comincia a
    mezzanotte, o che finisce un'ora prima, a schermo e' un grafico plausibile e sbagliato."""
    crea_sito(client_vuoto, "Vicenza", 45.5455, 11.5354)

    detto = client_vuoto.get("/api/v1/tonight").json()
    luna = detto["moon"]

    comincia, quante = night_window(detto["night"], "Europe/Rome")
    assert dt.datetime.fromisoformat(luna["track"][0]["at"]) == comincia
    # **Le ore si sommano in UTC**, anche qui. Scritto `comincia + timedelta(hours=quante)`, con
    # `comincia` che porta un fuso vero, questa riga fa aritmetica da orologio da parete -- la
    # stessa trappola che `night_window` documenta, al contrario -- e sbaglia di un'ora le due notti
    # del cambio d'ora: il 25/10/2026 si aspetterebbe le 13:00 dove la rotta manda mezzogiorno,
    # che e' l'ora giusta. La prova diventerebbe rossa da sola, e chi la guarda riparerebbe la
    # rotta invece della prova.
    finisce = comincia.astimezone(dt.UTC) + dt.timedelta(hours=quante)
    assert dt.datetime.fromisoformat(luna["track"][-1]["at"]) == finisce
    # una notte intera a quindici minuti: abbastanza punti da disegnare, non 481
    assert 90 < len(luna["track"]) < 110, len(luna["track"])
    # e il punto piu' alto e' davvero il piu' alto di quelli mandati
    assert luna["highest"]["altitude_deg"] >= max(p["altitude_deg"] for p in luna["track"])


def test_the_route_sends_the_ceiling_of_the_home_site(client_vuoto):
    """Il bordo alto del grafico dipende **dalla latitudine del sito predefinito**, non da
    stanotte, e lo manda il backend gia' fatto: derivarlo nel disegno vorrebbe dire un conto dentro
    il layout.

    Si guarda con due siti a latitudini diverse, perche' un tetto costante -- o preso dal sito
    sbagliato -- resterebbe verde con un sito solo."""
    crea_sito(client_vuoto, "Vicenza", 45.5455, 11.5354)
    da_vicenza = client_vuoto.get("/api/v1/tonight").json()["moon"]

    crea_sito(client_vuoto, "Singapore", 1.3521, 103.8198)
    da_singapore = client_vuoto.get("/api/v1/tonight").json()["moon"]

    assert da_vicenza["ceiling_deg"] == 75, da_vicenza["ceiling_deg"]
    # ai tropici la Luna passa allo zenit: il tetto e' novanta, non qualcosa oltre
    assert da_singapore["ceiling_deg"] == 90, da_singapore["ceiling_deg"]
    # e nessuna delle due notti sfonda il proprio tetto
    for luna in (da_vicenza, da_singapore):
        assert luna["highest"]["altitude_deg"] <= luna["ceiling_deg"], luna["highest"]


def test_the_route_sends_the_site_with_the_sky_it_has(client_vuoto):
    """Il piede della barra scrive *"Vicenza - Bortle 4"*: il nome e la classe del cielo stanno
    nella **stessa** risposta, perche' sono una frase sola. Chiederli a due rotte vorrebbe dire due
    giri di rete per una riga, e due momenti in cui la pagina e' a meta'.

    La classe **non e' una colonna**: nasce dalla luminosita' del cielo, e la conversione vive in
    un posto solo (`astrolog.units.bortle_of`). Qui si guarda che la rotta usi quella, non che
    sappia contare: un 20,8 che diventasse Bortle 5 sarebbe un cielo sbagliato di una classe."""
    crea_sito(client_vuoto, "Vicenza", 45.5455, 11.5354, sky_sqm=20.8)

    sito = client_vuoto.get("/api/v1/tonight").json()["site"]

    assert sito["name"] == "Vicenza"
    assert sito["sky_sqm"] == 20.8
    assert sito["bortle"] == bortle_of(20.8)


def test_a_site_whose_sky_was_never_declared_says_so_instead_of_guessing(client_vuoto):
    """Un sito c'e' ma la classe del suo cielo no: capita a chi salta la domanda al primo avvio, e
    **non e' un guasto**. I due campi tornano vuoti insieme -- la classe non compare mai senza la
    misura da cui nasce -- e il resto della notte arriva lo stesso, perche' la Luna non dipende da
    quanto e' buio.

    Senza questa riga il caso si sarebbe visto solo a schermo, e solo da chi ha saltato quel passo:
    chi sviluppa ha sempre un cielo dichiarato."""
    crea_sito(client_vuoto, "Passo Giau", 46.4849, 12.0533)

    detto = client_vuoto.get("/api/v1/tonight").json()

    assert detto["site"]["name"] == "Passo Giau"
    assert detto["site"]["sky_sqm"] is None, detto["site"]
    assert detto["site"]["bortle"] is None, detto["site"]
    assert detto["moon"]["phase_key"] in moon.PHASES


def test_the_app_never_loads_astropy():
    """**"Offline sempre" vale dall'avvio**: astropy sa scaricare i dati di rotazione della Terra,
    e dal passo 40.4 l'app non lo carica mai (header e pixel li legge la pipeline, Sole e Luna
    Skyfield). Lo vieta anche il contratto di import-linter; qui si prova a interprete nuovo, che
    nella suite qualcun altro l'avrebbe gia' importato."""
    import subprocess
    import sys

    guarda = ("import sys, astrolog.__main__, astrolog.pipeline.board; "
              "print('astropy' in sys.modules)")  # fmt: skip
    fatto = subprocess.run(
        [sys.executable, "-I", "-c", guarda], capture_output=True, text=True, timeout=120,
        check=False,
    )  # fmt: skip
    assert fatto.stdout.split() == ["False"], fatto.stderr


def test_the_phases_of_the_route_are_the_phases_of_the_sky():
    """Le otto fasi vivono in **due case**: il modulo che le calcola e il contratto della rotta,
    che le riscrive apposta -- un contratto che cambia forma perche' e' cambiato un modulo interno
    non si puo' leggere. Ma i due elenchi devono restare gli stessi, o la rotta prometterebbe una
    parola che il cielo non dice.

    Questa prova era stata scritta, ed e' sparita riscrivendo il file: la guardia sui test spariti
    non l'ha vista perche' il file era nuovo, quindi non c'era un "prima" da confrontare."""
    dette = set(typing.get_args(PhaseKey))

    assert dette == set(moon.PHASES), dette ^ set(moon.PHASES)


def test_a_moon_that_never_rises_comes_back_empty_not_invented(client_vuoto, monkeypatch):
    """Sopra il circolo polare la Luna puo' non attraversare l'orizzonte in tutta la notte, e il
    calcolo lo dice con `None`. Qui si guarda che **la rotta non lo riempia**: un orario scritto
    li' sarebbe inventato e indistinguibile da uno vero.

    Il cielo si finge invece di aspettare il giorno giusto: la prova deve cadere se la rotta
    inventa, non se oggi a Longyearbyen la Luna sorge."""
    vera = moon.night_track
    monkeypatch.setattr(
        "astrolog.ephemeris.moon.night_track",
        lambda *a, **k: dataclasses.replace(vera(*a, **k), rise=None, set=None),
    )
    crea_sito(client_vuoto, "Longyearbyen", 78.2232, 15.6267)

    luna = client_vuoto.get("/api/v1/tonight").json()["moon"]

    assert luna["rise"] is None and luna["set"] is None, luna
    # e il resto arriva lo stesso: una luna senza orari ha comunque una fase, una luce, e il suo
    # punto piu' alto -- che e' proprio cio' che si vuole sapere quando non sorge
    assert luna["phase_key"] in moon.PHASES
    assert luna["highest"]["at"] is not None


def test_the_route_sends_the_bands_of_the_sky_already_made(client_vuoto):
    """Le fasce del crepuscolo escono **dalla rotta, gia' fatte**: una lista di segmenti attaccati
    che copre la notte intera, dal primo istante all'ultimo.

    Qui si guarda che **coprano** la notte: un buco a schermo sarebbe una striscia di fondo
    indistinguibile da un dato che manca."""
    crea_sito(client_vuoto, "Vicenza", 45.5455, 11.5354)

    detto = client_vuoto.get("/api/v1/tonight").json()
    fasce = detto["sky_bands"]

    comincia, quante = night_window(detto["night"], "Europe/Rome")
    assert dt.datetime.fromisoformat(fasce[0]["starts_at"]) == comincia
    finisce = (comincia.astimezone(dt.UTC) + dt.timedelta(hours=quante)).astimezone(comincia.tzinfo)
    assert dt.datetime.fromisoformat(fasce[-1]["ends_at"]) == finisce
    for prima, dopo in zip(fasce, fasce[1:], strict=False):
        assert prima["ends_at"] == dopo["starts_at"]
    # e a Vicenza a qualunque data il cielo passa per il buio e torna al giorno
    quali = [f["kind"] for f in fasce]
    assert quali[0] == "day" and quali[-1] == "day"
    assert "dark" in quali


def test_the_chart_runs_from_half_an_hour_before_the_sunset_hour_to_half_after_the_sunrise_hour(
    client_vuoto,
):
    """La volta della Dashboard (tavola v37) va dalle 18:30 alle 07:30 con il tramonto alle 19:21 e
    l'alba alle 07:15: mezz'ora prima dell'ora del tramonto, mezz'ora dopo l'ora piu' vicina
    all'alba, cosi' le ore intere cadono a meta' delle colonne. Gli istanti del buio sono i bordi
    delle fasce."""
    crea_sito(client_vuoto, "Vicenza", 45.5455, 11.5354)

    detto = client_vuoto.get("/api/v1/tonight").json()
    fasce, volta = detto["sky_bands"], detto["chart"]

    tramonto = dt.datetime.fromisoformat(fasce[0]["ends_at"])
    alba = dt.datetime.fromisoformat(fasce[-1]["starts_at"])
    inizio = dt.datetime.fromisoformat(volta["starts_at"])
    fine = dt.datetime.fromisoformat(volta["ends_at"])
    assert inizio == tramonto.replace(minute=0, second=0, microsecond=0) - dt.timedelta(minutes=30)
    mezzora = dt.timedelta(minutes=30)
    assert fine == (alba + mezzora).replace(minute=0, second=0, microsecond=0) + mezzora
    buio = [f for f in fasce if f["kind"] == "dark"]
    assert volta["dark_from"] == buio[0]["starts_at"]
    assert volta["dark_until"] == buio[-1]["ends_at"]


def test_the_route_sends_the_four_planets_of_the_chart(client_vuoto):
    """Saturno, Giove, Marte e Venere, ognuno con la sua curva sulla notte intera: la volta li
    disegna col sistema solare. Il calcolo e' provato in `test_ephemeris_planets.py`."""
    crea_sito(client_vuoto, "Vicenza", 45.5455, 11.5354)

    pianeti = client_vuoto.get("/api/v1/tonight").json()["planets"]

    assert [p["key"] for p in pianeti] == ["saturn", "jupiter", "mars", "venus"]
    for p in pianeti:
        assert len(p["track"]) > 90
        assert all(-90 <= q["altitude_deg"] <= 90 for q in p["track"])
        # la legenda del Sistema solare (v79): il punto piu' alto dentro il grafico
        dentro = [q for q in p["track"] if q["at"] == p["highest"]["at"]]
        assert dentro, p["highest"]
    # la testa del Sistema solare: il piu' alto stanotte, scelto qui e non a schermo
    detto = client_vuoto.get("/api/v1/tonight").json()
    alto = max(pianeti, key=lambda p: p["highest"]["altitude_deg"])
    assert detto["highest_planet"] == alto["key"]


def test_the_moon_says_how_high_it_climbs_inside_the_chart(client_vuoto, monkeypatch):
    """«Sale fino a 68 gradi alle 07:30» (Dashboard v79): il massimo dentro il grafico, non quello
    del mezzogiorno che apre la finestra della notte."""
    orologio(monkeypatch, "2026-11-10T16:00:00.000Z")
    crea_sito(client_vuoto, "Vicenza", 45.5455, 11.5354)

    detto = client_vuoto.get("/api/v1/tonight").json()
    alto, grafico = detto["moon"]["highest_in_chart"], detto["chart"]
    dentro = [
        p for p in detto["moon"]["track"] if grafico["starts_at"] <= p["at"] <= grafico["ends_at"]
    ]

    assert grafico["starts_at"] <= alto["at"] <= grafico["ends_at"]
    assert alto["altitude_deg"] == max(p["altitude_deg"] for p in dentro)


def test_each_planet_comes_named_in_the_app_s_language(client_vuoto):
    """Il nome del pianeta arriva dalla rotta, da `vocab/bodies`: lo schermo non lo traduce. Una
    lingua cambiata dopo che il cielo e' stato scritto vale subito."""
    crea_sito(client_vuoto, "Vicenza", 45.5455, 11.5354)

    pianeti = client_vuoto.get("/api/v1/tonight").json()["planets"]
    assert [p["name"] for p in pianeti] == ["Saturno", "Giove", "Marte", "Venere"]

    assert client_vuoto.patch("/api/v1/settings", json={"values": {"language": "en"}}).is_success
    pianeti = client_vuoto.get("/api/v1/tonight").json()["planets"]
    assert [p["name"] for p in pianeti] == ["Saturn", "Jupiter", "Mars", "Venus"]


def test_with_every_planet_below_the_horizon_none_is_the_highest():
    """Un pianeta che non sorge mai nel grafico non e' "il piu' alto": la testa non lo nomina."""
    from astrolog.api.models_tonight import PlanetOut, SkyPointOut
    from astrolog.api.tonight_sky import _highest_planet

    sotto = PlanetOut(
        key="mars", name="Marte", track=[], highest=SkyPointOut(at="x", altitude_deg=-0.6)
    )
    appena = PlanetOut(
        key="venus", name="Venere", track=[], highest=SkyPointOut(at="x", altitude_deg=-0.3)
    )

    assert _highest_planet([sotto]) is None
    assert _highest_planet([sotto, appena]) == "venus"


def test_each_point_of_the_moon_curve_says_how_much_moonless_dark_is_left(client_vuoto):
    """Il lettore della volta scrive "senza Luna ancora 1 h 50" sotto il puntatore: il conto esce
    dalla rotta, punto per punto della curva della Luna. Non cresce mai andando avanti nella notte,
    non supera il buio di stanotte e all'ultimo punto e' zero. Il conto e' provato in
    `test_ephemeris_moon.py`."""
    crea_sito(client_vuoto, "Vicenza", 45.5455, 11.5354)

    detto = client_vuoto.get("/api/v1/tonight").json()
    resta = [p["moonless_dark_left_s"] for p in detto["moon"]["track"]]

    assert all(a >= b for a, b in zip(resta, resta[1:], strict=False)), resta
    assert resta[0] <= detto["dark_s"]
    assert resta[-1] == 0


def _secondi(tratti):
    return sum(
        (
            dt.datetime.fromisoformat(f["ends_at"]) - dt.datetime.fromisoformat(f["starts_at"])
        ).total_seconds()
        for f in tratti
    )


def test_the_dark_comes_split_into_moonless_and_moon_up(client_vuoto, monkeypatch):
    """Stanotte scrive «senza Luna 20:48–23:40» e «dopo le 23:40 la banda larga e' al limite»
    (Telaio v76): i tratti senza Luna e quello con la Luna su escono fatti, e insieme fanno il
    buio. Il 29/10/2026 a Vicenza la Luna (calante, 81%) sorge a buio fatto: consigliata banda
    stretta da allora alla fine."""
    orologio(monkeypatch, "2026-10-29T16:00:00.000Z")
    crea_sito(client_vuoto, "Vicenza", 45.5455, 11.5354)

    detto = client_vuoto.get("/api/v1/tonight").json()
    su = detto["moon_in_dark"]

    assert detto["moonless_dark"], detto["moonless_dark"]
    assert su["level"] == "nogo"
    assert (su["from_start"], su["to_end"]) == (False, True)
    assert su["since"] == detto["moonless_dark"][-1]["ends_at"]
    assert su["until"] == detto["chart"]["dark_until"]
    luna_su = _secondi([{"starts_at": su["since"], "ends_at": su["until"]}])
    assert abs(_secondi(detto["moonless_dark"]) + luna_su - detto["dark_s"]) <= 1


def test_the_dark_comes_split_by_what_the_moon_lets_you_shoot(client_vuoto, monkeypatch):
    """La fascia sotto il grafico della Dashboard e le due tessere della Luna (tavola v79):
    banda larga fin che la Luna e' giu', poi solo banda stretta, coi loro secondi. La stessa
    notte del 29/10/2026 a Vicenza: un tratto per banda, che insieme fanno il buio."""
    orologio(monkeypatch, "2026-10-29T16:00:00.000Z")
    crea_sito(client_vuoto, "Vicenza", 45.5455, 11.5354)

    detto = client_vuoto.get("/api/v1/tonight").json()
    tratti = detto["shooting"]

    assert [s["band"] for s in tratti] == ["broadband", "narrowband"]
    assert tratti[0]["starts_at"] == detto["chart"]["dark_from"]
    assert tratti[0]["ends_at"] == tratti[1]["starts_at"] == detto["moon_in_dark"]["since"]
    assert tratti[1]["ends_at"] == detto["chart"]["dark_until"]
    assert abs(sum(s["seconds"] for s in tratti) - detto["dark_s"]) <= 1
    assert (detto["broadband_dark_s"], detto["narrowband_dark_s"]) == (
        tratti[0]["seconds"],
        tratti[1]["seconds"],
    )


def test_a_night_without_the_moon_is_all_broadband(client_vuoto, monkeypatch):
    """Luna nuova (9/11/2026): tutto il buio e' banda larga, in un tratto solo."""
    orologio(monkeypatch, "2026-11-09T16:00:00.000Z")
    crea_sito(client_vuoto, "Vicenza", 45.5455, 11.5354)

    tratti = client_vuoto.get("/api/v1/tonight").json()["shooting"]

    assert [s["band"] for s in tratti] == ["broadband"]


def test_a_moon_never_up_in_the_dark_has_no_moon_stretch(client_vuoto, monkeypatch):
    """Luna nuova (9/11/2026): col buio non c'e', e la rotta lo dice con `None`, non con un
    tratto vuoto; il buio e' tutto senza Luna."""
    orologio(monkeypatch, "2026-11-09T16:00:00.000Z")
    crea_sito(client_vuoto, "Vicenza", 45.5455, 11.5354)

    detto = client_vuoto.get("/api/v1/tonight").json()

    assert detto["moon_in_dark"] is None
    assert abs(_secondi(detto["moonless_dark"]) - detto["dark_s"]) <= 1


def test_the_route_sends_how_long_the_dark_lasts_without_the_weather(client_vuoto):
    """Quanto dura il **buio astronomico** di stanotte esce scritto, in secondi: e' calcolo, non
    previsione, quindi c'e' anche quando il meteo non risponde (la Dashboard lo dice in testa,
    tavola dashboard-stati-meteo v37). E' la somma delle fasce di buio che la rotta manda."""
    crea_sito(client_vuoto, "Vicenza", 45.5455, 11.5354)

    detto = client_vuoto.get("/api/v1/tonight").json()

    somma = sum(
        (
            dt.datetime.fromisoformat(f["ends_at"]) - dt.datetime.fromisoformat(f["starts_at"])
        ).total_seconds()
        for f in detto["sky_bands"]
        if f["kind"] == "dark"
    )
    assert detto["dark_s"] == round(somma)
    assert detto["dark_s"] > 0


def test_the_night_the_clocks_change_counts_its_true_dark(client_vuoto, monkeypatch):
    """La notte del cambio d'ora il buio non perde un'ora: il conto si fa in UTC, non sull'orologio
    da parete del fuso (effemeridi.md). Fasce e durata dicono lo stesso tempo, e sono piu' di 10 h
    a fine ottobre a Vicenza."""
    orologio(monkeypatch, "2026-10-24T16:00:00.000Z")
    crea_sito(client_vuoto, "Vicenza", 45.5455, 11.5354)

    detto = client_vuoto.get("/api/v1/tonight").json()

    in_utc = [
        (
            dt.datetime.fromisoformat(f["ends_at"]) - dt.datetime.fromisoformat(f["starts_at"])
        ).total_seconds()
        for f in detto["sky_bands"]
        if f["kind"] == "dark"
    ]
    assert detto["dark_s"] == round(sum(in_utc)) > 10 * 3600
    lasciato = [p["moonless_dark_left_s"] for p in detto["moon"]["track"]]
    assert max(lasciato) <= detto["dark_s"]


def test_the_moonless_dark_left_never_grows_in_the_repeated_hour(client_vuoto, monkeypatch):
    """Il buio senza Luna che resta scende lungo la notte, anche nell'ora che l'orologio ripete
    (25-26/10/2025, Luna giu' alle due): due istanti con la stessa ora da parete restano due."""
    orologio(monkeypatch, "2025-10-25T16:00:00.000Z")
    crea_sito(client_vuoto, "Vicenza", 45.5455, 11.5354)

    lasciato = [
        p["moonless_dark_left_s"]
        for p in client_vuoto.get("/api/v1/tonight").json()["moon"]["track"]
    ]

    assert all(a >= b for a, b in itertools.pairwise(lasciato)), lasciato
    assert max(lasciato) > 0


def test_without_a_night_there_is_no_dark_to_count(client_vuoto, monkeypatch):
    """Senza notte (sito senza fuso) il buio non si conta: `None`, non zero. Zero direbbe "stanotte
    non fa buio", che e' un'altra cosa."""
    monkeypatch.setattr("astrolog.api.tonight.night_date", lambda *a, **k: None)
    crea_sito(client_vuoto, "Vicenza", 45.5455, 11.5354)

    assert client_vuoto.get("/api/v1/tonight").json()["dark_s"] is None


def test_a_site_that_has_no_timezone_at_all_does_not_break_the_page(client_vuoto):
    """Un sito **senza fuso** -- un fuso che non si riconosce, o un database dei fusi vecchio sul
    NAS -- non e' un caso teorico: lo schema lo ammette, le Impostazioni lo mostrano col suo
    codice, e lo stadio che raggruppa lo salta apposta. Qui la pagina si legge lo stesso, senza
    la sua luna.

    Non si ripiega su Greenwich: la Luna di un posto che non sappiamo dov'e' sarebbe un numero
    giusto per un altro sito, e nessuno potrebbe accorgersene."""
    crea_sito(client_vuoto, "Senza fuso", 0.0, -30.0)
    with db(client_vuoto) as conn:
        conn.execute("UPDATE sites SET timezone = NULL")
        conn.commit()

    r = client_vuoto.get("/api/v1/tonight")

    assert r.status_code == 200, r.text
    detto = r.json()
    assert detto["site"]["name"] == "Senza fuso"
    assert detto["night"] is None and detto["moon"] is None
    assert detto["sky_bands"] == []


def test_a_site_without_a_timezone_has_no_bands_instead_of_invented_ones(client_vuoto, monkeypatch):
    """Senza fuso non c'e' notte, quindi non c'e' nemmeno un cielo da dividere in fasce: esce una
    lista vuota, come la Luna esce `None`. Inventare una finestra qui vorrebbe dire dipingere il
    buio di un posto che non sappiamo dov'e'."""
    monkeypatch.setattr("astrolog.api.tonight.night_date", lambda *a, **k: None)
    crea_sito(client_vuoto, "Vicenza", 45.5455, 11.5354)

    detto = client_vuoto.get("/api/v1/tonight").json()

    assert detto["sky_bands"] == []
    assert detto["moon"] is None and detto["site"] is not None
