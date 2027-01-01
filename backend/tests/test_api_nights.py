"""La pagina **Notti**: *"quando ho ripreso, e cosa ho fatto quella sera"*.

L'Archivio racconta gli oggetti; questa racconta le notti. Una notte e' **una data piu' un
sito** (`docs/domini/notti.md`), e i numeri di una riga sono quelli della notte intera: gli
oggetti e i filtri stanno **dentro** la riga, non la moltiplicano.
"""

from dataclasses import asdict
from unittest import mock

import pytest
from fastapi.testclient import TestClient

from astrolog.api.app import create_app
from astrolog.clock import midnight_of
from astrolog.db.connect import connect
from astrolog.ephemeris import moon
from astrolog.spine import night_moons, nights
from conftest import add_folder, db
from group_bench import ROMA, corri, filtro, luogo, posa, prepara

ALTROVE = ("Cima Ekar", 45.8667, 11.5167, "Europe/Rome")


def nomi(conn, come_si_chiamano):
    """Il nome primario di un oggetto: senza, il nome lo darebbe il catalogo, che in un archivio
    di prova non e' caricato -- e la riga uscirebbe muta per una ragione che non c'entra."""
    for object_id, nome in come_si_chiamano.items():
        conn.execute(
            "INSERT INTO object_names(object_id, name, origin, is_primary)"
            " VALUES(?, ?, 'catalog', 1)",
            (object_id, nome),
        )


def notti(client, **parametri):
    risposta = client.get("/api/v1/nights", params=parametri)
    assert risposta.status_code == 200, risposta.text
    return risposta.json()


@pytest.fixture
def archivio(db_path):
    """Due notti a casa: il 17 maggio un oggetto solo in Ha, il 18 due oggetti e due filtri."""
    conn = connect(db_path)
    try:
        prepara(conn)
        nomi(conn, {1: "M 31", 2: "M 45"})
        luogo(conn, ROMA)
        ha, oiii = filtro(conn, "Ha"), filtro(conn, "OIII", "oiii")
        posa(conn, quando="2024-05-17T22:00:00Z", filtro_id=ha, esposizione=300.0, hash_="a1")
        posa(conn, quando="2024-05-17T23:00:00Z", filtro_id=ha, esposizione=300.0, hash_="a2")
        posa(conn, quando="2024-05-18T22:00:00Z", filtro_id=ha, esposizione=600.0, hash_="b1")
        posa(
            conn,
            quando="2024-05-18T23:00:00Z",
            oggetto=2,
            filtro_id=oiii,
            esposizione=120.0,
            hash_="b2",
        )
        corri(conn)
        conn.commit()
    finally:
        conn.close()
    with TestClient(create_app(db_path), base_url="http://localhost") as c:
        yield c


def test_the_page_lists_the_nights_you_shot(archivio):
    """Le notti che ho ripreso, **dalla piu' recente**: chi apre la pagina sta quasi sempre
    guardando le ultime uscite, e l'ordine lo decide il backend -- due schermi dello stesso
    archivio non si mettono d'accordo per caso."""
    pagina = notti(archivio)
    assert [n["night_date"] for n in pagina["items"]] == ["2024-05-18", "2024-05-17"]
    assert pagina["total"] == 2


def test_a_night_says_where_you_were_and_what_you_shot(archivio):
    """Una riga per notte, e dentro **gli oggetti**: una notte con due oggetti resta una notte,
    o le sue ore andrebbero ricomposte a mente e due righe con la stessa data sembrerebbero un
    doppione."""
    prima = notti(archivio)["items"][0]
    assert prima["site"] == "Casa"
    assert prima["frames"] == 2
    assert prima["integration_s"] == 720.0
    assert [(o["name"], o["frames"]) for o in prima["objects"]] == [("M 31", 1), ("M 45", 1)]


def test_a_night_says_which_filters_and_how_long_each_one_ran(archivio):
    """I filtri con le loro ore, nell'ordine dei filtri (`test_filter_order.py`): la barra
    proporzionale che la veste ne fa ha gia' i numeri giusti."""
    prima = notti(archivio)["items"][0]
    assert [(f["name"], f["integration_s"]) for f in prima["filters"]] == [
        ("Ha", 600.0),
        ("OIII", 120.0),
    ]


def test_the_archive_totals_travel_with_the_first_page_only(archivio):
    """Il totale dell'archivio si conta una volta: le pagine dopo, a scorrimento, non lo rifanno."""
    assert notti(archivio, limit=1)["totals"] is not None
    assert notti(archivio, limit=1, offset=1)["totals"] is None


def test_the_page_opens_with_what_the_whole_archive_holds(archivio):
    """In cima, l'archivio intero: e' la domanda che ci si fa aprendo la pagina, e non dipende da
    quante righe si stanno guardando."""
    totali = notti(archivio, limit=1)["totals"]
    oggetti = {o["key"] for n in notti(archivio)["items"] for o in n["objects"]}
    # Gli oggetti li dice la Dashboard durante la prima scansione ("finora ... N oggetti").
    assert totali == {
        "nights": 2,
        "frames": 4,
        "integration_s": 1320.0,
        "untimed": 0,
        "objects": len(oggetti),
    }
    assert len(oggetti) > 0


def test_an_object_counts_before_its_frames_have_a_night(archivio):
    """Durante la prima scansione `identify` nomina gli oggetti prima che `group` dia le notti: la
    Dashboard li conta mentre crescono, non solo a notti fatte."""
    prima = notti(archivio)["totals"]["objects"]
    with db(archivio) as conn:
        conn.execute("UPDATE frames SET night_id = NULL")
        conn.commit()

    assert notti(archivio)["totals"]["objects"] == prima


def test_the_archive_totals_read_the_frames_once_whatever_the_nights(archivio):
    """`notti.md`: il totale in cima non costa una query in piu' per riga, e' una sola
    sull'archivio. Con due notti, un conto per notte leggerebbe i frame due volte."""
    lette = []
    with db(archivio) as conn:
        conn.set_trace_callback(lette.append)
        nights.archive_totals(conn)
        conn.set_trace_callback(None)
    assert len([s for s in lette if "frames" in s]) == 1


def test_two_sites_on_the_same_date_stay_two_nights(archivio):
    """Stessa data, due postazioni: **due righe**. Accorparle sommerebbe le ore di due cieli
    diversi, e la riga direbbe un posto solo dove ce n'erano due."""
    with db(archivio) as conn:
        altro = luogo(conn, ALTROVE, casa=False)
        conn.execute(
            "INSERT INTO nights(site_id, night_date, site_source, created_at)"
            " VALUES(?, '2024-05-18', 'declared', '2026-01-01T00:00:00Z')",
            (altro,),
        )
        conn.commit()

    righe = [n for n in notti(archivio)["items"] if n["night_date"] == "2024-05-18"]
    assert sorted(n["site"] for n in righe) == ["Casa", "Cima Ekar"]


def test_a_rewritten_copy_is_not_another_hour_of_the_night(archivio):
    """Chi elabora tiene grezzo e calibrato nella stessa cartella: contarli tutti e due
    raddoppierebbe la notte. E' la stessa regola dell'Archivio, e la stessa casa."""
    prima = notti(archivio)["items"][0]
    with db(archivio) as conn:
        originale = conn.execute(
            "SELECT id FROM pipeline_frames WHERE fingerprint = 'b1'"
        ).fetchone()["id"]
        copia = posa(
            conn,
            quando="2024-05-18T22:00:00Z",
            filtro_id=None,
            esposizione=600.0,
            hash_="b1-copia",
            copia_di=originale,
        )
        conn.execute("UPDATE frames SET night_id = ? WHERE id = ?", (prima["id"], copia))
        conn.commit()

    dopo = next(n for n in notti(archivio)["items"] if n["id"] == prima["id"])
    assert (dopo["frames"], dopo["integration_s"]) == (prima["frames"], prima["integration_s"])


def test_a_frame_set_aside_is_not_an_hour_of_the_night(archivio):
    """Un frame le cui ore escono (spina-scan.md, "Un file che sparisce") lascia la notte."""
    prima = notti(archivio)["items"][0]
    with db(archivio) as conn:
        tolto, esposizione = conn.execute(
            "SELECT id, exposure_s FROM frames WHERE night_id = ? AND exposure_s IS NOT NULL"
            " ORDER BY id LIMIT 1",
            (prima["id"],),
        ).fetchone()
        conn.execute("UPDATE frames SET set_aside = 'gone' WHERE id = ?", (tolto,))
        conn.commit()

    dopo = next(n for n in notti(archivio)["items"] if n["id"] == prima["id"])
    assert (dopo["frames"], dopo["integration_s"]) == (
        prima["frames"] - 1,
        prima["integration_s"] - esposizione,
    )


def test_a_night_all_set_aside_leaves_the_lists(archivio):
    """Selezione, "Le ore": tolti tutti i frame del 17, la notte esce da Notti, totale,
    calendario e Cerca, come dall'anno; Riporta la rimette."""
    with db(archivio) as conn:
        conn.execute("UPDATE frames SET set_aside = 'gone' WHERE date_obs LIKE '2024-05-17%'")
        conn.commit()

    pagina = notti(archivio)
    assert [n["night_date"] for n in pagina["items"]] == ["2024-05-18"]
    assert (pagina["total"], pagina["totals"]["nights"]) == (1, 1)
    mese = archivio.get("/api/v1/nights/calendar", params={"month": "2024-05"}).json()
    assert ([d["day"] for d in mese["days"]], mese["nights"]) == ([18], 1)
    cerca = archivio.get("/api/v1/search", params={"q": "2024-05-17"}).json()
    assert cerca["nights"]["total"] == 0
    casa = next(s for s in archivio.get("/api/v1/sites").json()["items"] if s["name"] == "Casa")
    siti = archivio.get("/api/v1/search", params={"q": "Casa"}).json()["sites"]["items"]
    assert casa["nights"] == siti[0]["nights"] == 1
    # il sito resta suo: non si cancella, o Riporta non saprebbe dove rimettere la notte
    assert archivio.delete(f"/api/v1/sites/{casa['id']}").status_code == 409

    with db(archivio) as conn:
        conn.execute("UPDATE frames SET set_aside = NULL")
        conn.commit()
    assert notti(archivio)["total"] == 2


def test_a_pose_without_a_time_is_not_zero_hours_of_the_night(archivio):
    """Un frame che non dice quanto e' durato **non vale zero**: resta fuori dalla somma e si
    conta a parte, o "non lo sappiamo" e "zero ore" diventerebbero la stessa cosa."""
    prima = notti(archivio)["items"][0]
    with db(archivio) as conn:
        conn.execute(
            "UPDATE frames SET exposure_s = NULL"
            " WHERE id = (SELECT id FROM pipeline_frames WHERE fingerprint = 'b2')",
        )
        conn.commit()

    dopo = next(n for n in notti(archivio)["items"] if n["id"] == prima["id"])
    assert dopo["integration_s"] == 600.0, "il frame senza tempo non entra nella somma"
    assert dopo["untimed"] == 1


def test_the_page_counts_the_poses_still_waiting_for_an_answer(archivio):
    """I frame che l'app ha fermato in attesa di una risposta non stanno in nessuna notte: se la
    pagina tace, quelle ore sembrano non essere mai esistite. Si contano **per dove si risponde**,
    perche' mandare a *Da confermare* chi deve dichiarare il sito vuol dire mandarlo davanti a un
    elenco dove non trovera' niente."""
    with db(archivio) as conn:
        posa(conn, quando="2024-06-01T22:00:00Z", coord=(34.0, -111.0), hash_="incerta")
        posa(conn, quando=None, hash_="senza data 1")
        posa(conn, quando=None, hash_="senza data 2")
        corri(conn)
        conn.commit()

    # **Dal gruppo piu' grosso**: chi apre la pagina deve vedere per primo cio' che gli tiene
    # fuori piu' ore, non cio' che il database restituisce per primo.
    assert notti(archivio)["waiting"] == [
        {"answer_at": "date", "frames": 2},
        {"answer_at": "review", "frames": 1},
    ]
    # La Dashboard ne dice il totale ("2 frame fuori dai conti"), senza quelli da confermare: la
    # riga *Cose da confermare* li conta gia' (Marco, 16/10/2026).
    assert notti(archivio)["waiting_frames"] == 2


def test_the_page_says_when_the_reading_is_not_over(archivio):
    """Chi apre Notti a meta' corsa vedrebbe tre notti e crederebbe di averne tre: il residuo
    della spina viaggia con la pagina, e viene dalla casa che lo conta gia' per la scansione."""
    assert notti(archivio)["still_reading"] == 0
    with db(archivio) as conn:
        posa(conn, quando="2024-06-02T22:00:00Z", hash_="daleggere")
        conn.commit()

    assert notti(archivio)["still_reading"] > 0


def test_a_frame_without_a_date_is_answered_in_review(archivio):
    """Un frame che l'header non data aspetta la data che scrivi tu, in *Da confermare*, sezione
    dei frame senza data (Marco, 6/11/2026; DECISIONI v65): non e' piu' un frame senza risposta."""
    with db(archivio) as conn:
        posa(conn, quando=None, hash_="senza data")
        corri(conn)
        conn.commit()

    assert notti(archivio)["waiting"] == [{"answer_at": "date", "frames": 1}]
    with db(archivio) as conn:  # its hours taken out: nothing waits for them any more
        conn.execute("UPDATE frames SET set_aside = 'gone' WHERE date_obs IS NULL")
        conn.commit()
    assert notti(archivio)["waiting"] == []


def test_the_ways_of_having_no_nights_are_different_answers(db_path):
    """Non avere notti ha quattro motivi, e la pagina deve poterli distinguere: **non hai frame**
    (totali a zero), **non hai detto dov'e' casa** (i frame sono fermi col loro motivo, e senza
    un sito non nasceranno mai), **non ci siamo ancora arrivati** (la spina ha lavoro da fare), e
    **i tuoi frame aspettano una risposta** (ci sono, ma sono tutti fermi su una domanda).
    Uno stato vuoto che li confonde manda l'utente a sistemare la cosa sbagliata."""
    conn = connect(db_path)
    try:
        prepara(conn)
        conn.commit()
        with TestClient(create_app(db_path), base_url="http://localhost") as c:
            vuoto = notti(c)
        assert (vuoto["totals"]["nights"], vuoto["waiting"], vuoto["still_reading"]) == (0, [], 0)
        assert vuoto["empty"] == "no_folders"
        add_folder(conn, "/dati/astro")
        conn.commit()
        with TestClient(create_app(db_path), base_url="http://localhost") as c:
            assert notti(c)["empty"] == "no_frames"

        posa(conn, quando="2024-05-17T22:00:00Z", hash_="senza casa")
        conn.commit()
        with TestClient(create_app(db_path), base_url="http://localhost") as c:
            leggendo = notti(c)
        assert leggendo["still_reading"] == 1, "c'e' lavoro da fare, non una domanda"
        assert leggendo["empty"] == "reading"

        corri(conn)
        conn.commit()
        with TestClient(create_app(db_path), base_url="http://localhost") as c:
            senza_casa = notti(c)
        assert senza_casa["waiting"] == [{"answer_at": "site", "frames": 1}]
        assert senza_casa["still_reading"] == 0
        assert senza_casa["empty"] == "no_site"

        # E il quarto: c'e' un sito, ma quel frame e' stato ripreso altrove e l'app chiede dove.
        luogo(conn, ROMA)
        posa(conn, quando="2024-05-18T22:00:00Z", coord=(34.0, -111.0), hash_="altrove")
        corri(conn)
        conn.commit()
        with TestClient(create_app(db_path), base_url="http://localhost") as c:
            in_attesa = notti(c)
        assert in_attesa["totals"]["nights"] == 0, "nessuna notte, ma non perche' manca tutto"
        # Il frame di prima resta fermo sul sito -- nessuno l'ha rimesso in coda -- e quello nuovo
        # aspetta una risposta in Da confermare: due gesti diversi, e la pagina li deve poter
        # nominare tutti e due.
        assert {v["answer_at"] for v in in_attesa["waiting"]} == {"review", "site"}
    finally:
        conn.close()


def test_a_night_says_which_moon_there_was(archivio):
    """Che luna c'era quella notte: e' la prima cosa che un astrofotografo ricorda di una
    nottata, e una piena cambia cosa si e' potuto riprendere.

    Si chiede alla **mezzanotte** della notte, nel fuso del sito: la Luna cambia mentre la notte
    passa, e un istante va scelto. Il numero lo scrive `night_moons` (ADR 0047): qui si guarda
    che sia quello che le effemeridi dicono per quell'istante, non un valore atteso scritto a
    mano."""
    prima = notti(archivio)["items"][0]

    fase = moon.phase(midnight_of(prima["night_date"], "Europe/Rome"))
    # Casa sta a nord: il lato illuminato e' quello della fase, non specchiato
    assert prima["moon"] == {**asdict(fase), "lit_side": moon.lit_side(fase.phase_key, 45.5455)}


def test_a_night_whose_site_has_no_timezone_says_nothing_about_the_moon(archivio):
    """Senza un fuso non c'e' una mezzanotte, quindi non c'e' una Luna: la riga tace invece di
    prendersi quella di Greenwich, che sarebbe il cielo di un altro posto."""
    with db(archivio) as conn:
        conn.execute("UPDATE sites SET timezone = 'Nowhere/Nohow'")
        night_moons.refresh(conn)  # il fuso cambiato rende vecchia la riga: chi scrive la rifa'
        conn.commit()

    assert all(n["moon"] is None for n in notti(archivio)["items"])


def test_a_night_outside_the_ephemeris_says_nothing_about_the_moon():
    """Una notte del 2099 (un orologio sbagliato nell'header) e' fuori dalla DE421: tace sulla
    Luna come senza fuso, e le altre notti della pagina la tengono (ADR 0046)."""

    def notte(i, data):
        return night_moons._Night(i, data, "Europe/Rome", 45.5, 11.5)

    assert list(night_moons._phases([notte(1, "2099-01-01"), notte(2, "2027-03-14")])) == [2]


def test_reading_the_nights_asks_the_sky_nothing_and_writing_them_asks_once(archivio):
    """Notti legge cio' che `night_moons` ha scritto: nessuna chiamata al cielo in lettura. Chi
    scrive chiede **una volta** per tutte le notti, non una a notte.

    La guardia e' sul numero di chiamate, non sul tempo: un tempo dipende dalla macchina, il
    conto delle chiamate no."""
    quante = []
    vero = moon.phases

    def contando(istanti):
        quante.append(len(istanti))
        return vero(istanti)

    with db(archivio) as conn:
        for g in range(3, 20):
            posa(conn, quando=f"2024-03-{g:02d}T22:00:00Z", esposizione=60.0, hash_=f"n{g}")
        corri(conn)
        conn.commit()

    with mock.patch.object(moon, "phases", contando):
        pagina = notti(archivio)
    assert len(pagina["items"]) > 10, "servono abbastanza notti perche' la domanda abbia senso"
    assert quante == [], "in lettura nessuna chiamata"

    with db(archivio) as conn, mock.patch.object(moon, "phases", contando):
        conn.execute("UPDATE night_moons SET version = 0")
        night_moons.refresh(conn)
    assert quante == [len(pagina["items"])], "una chiamata sola, con dentro tutte le notti"


def test_a_night_never_gets_another_nights_moon(archivio):
    """Le lune tornano **in fila** con le notti che le hanno chieste: se il cielo ne rendesse una
    di meno, accoppiarle a scorrimento darebbe a ogni notte la luna di un'altra -- un dato
    plausibile e sbagliato, che a schermo nessuno puo' smentire. Meglio non scriverle affatto.

    Si forza, perche' oggi non puo' succedere: e' l'unico modo di vedere questa guardia rossa."""
    vero = moon.phases

    # si ferma: meglio un guasto dichiarato di una luna attribuita alla notte sbagliata
    with (
        db(archivio) as conn,
        mock.patch.object(moon, "phases", lambda istanti: vero(istanti)[:-1]),
        pytest.raises(ValueError, match="zip"),
    ):
        conn.execute("UPDATE night_moons SET version = 0")
        night_moons.refresh(conn)


def test_a_new_formula_rewrites_every_night_and_an_unchanged_one_writes_none(archivio):
    """La versione della formula sta nella riga: alzarla riscrive tutte le notti all'avvio, e
    a formula ferma chi scrive non tocca niente (una query sola)."""
    with db(archivio) as conn:
        prima = notti(archivio)["items"]
        assert night_moons.refresh(conn) == 0
        conn.execute("UPDATE night_moons SET version = version - 1, illumination_pct = 0")
        conn.commit()
        assert night_moons.refresh(conn) == len(prima)
        conn.commit()
    assert notti(archivio)["items"] == prima


def test_a_moved_moon_floor_rewrites_the_dark_of_every_night(archivio):
    """La soglia d'altezza della regola sposta il buio senza Luna: le righe scritte con
    un'altra soglia sono vecchie."""
    with db(archivio) as conn:
        conn.execute("UPDATE night_moons SET floor_deg = floor_deg + 10")
        assert night_moons.refresh(conn) == len(notti(archivio)["items"])


def test_the_nights_list_is_paged_like_every_other(archivio):
    """Chi ha mille notti le vede tutte, a pagine: la pagina si allunga come l'Archivio, e il
    totale resta quello dell'archivio intero."""
    pagina = notti(archivio, limit=1)
    assert len(pagina["items"]) == 1 and pagina["total"] == 2
    seconda = notti(archivio, limit=1, offset=1)
    assert seconda["items"][0]["night_date"] == "2024-05-17"
    assert seconda["items"][0]["id"] != pagina["items"][0]["id"]


def test_a_night_is_asked_by_its_id_wherever_it_falls_in_the_list(archivio):
    """La ricerca apre una notte precisa (`/notti?notte=<id>`): la pagina la chiede da sola, anche
    se nell'elenco cadrebbe oltre le prime cento."""
    tutte = notti(archivio)["items"]
    vecchia = next(n for n in tutte if n["night_date"] == "2024-05-17")
    sola = notti(archivio, night=vecchia["id"])
    assert [n["id"] for n in sola["items"]] == [vecchia["id"]]
    assert sola["items"][0] == vecchia
    assert sola["total"] == 1


def test_a_night_that_does_not_exist_is_an_empty_list_not_an_error(archivio):
    """Un indirizzo vecchio, di una notte che non c'e' piu': nessuna riga, e la pagina lo dice."""
    vuota = notti(archivio, night=999_999)
    assert (vuota["items"], vuota["total"]) == ([], 0)


def test_a_changed_moon_rule_asks_the_nights_sky_again_behind(archivio, monkeypatch):
    """La soglia della regola sposta il buio senza Luna di ogni notte: lo riscrive Behind, dalla
    porta del cielo che segue, non la richiesta (500 notti sono secondi su un NAS)."""
    chiesti = []
    monkeypatch.setattr(archivio.app.state.behind, "refresh_sky", lambda: chiesti.append(1))
    r = archivio.patch("/api/v1/settings", json={"values": {"moon_above_deg": 10}})
    assert r.status_code == 200, r.text
    assert chiesti == [1]
    archivio.patch("/api/v1/settings", json={"values": {"theme_mode": "scuro"}})
    assert chiesti == [1], "una chiave che non e' della Luna non chiede niente"


def test_the_start_rewrites_the_nights_of_an_older_formula(archivio):
    """Un'app aggiornata con una formula nuova: le notti si riscrivono all'avvio, una volta."""
    with db(archivio) as conn:
        conn.execute("UPDATE night_moons SET version = 0")
        conn.commit()
    with TestClient(create_app(archivio.app.state.db_path), base_url="http://localhost"):
        pass
    with db(archivio) as conn:
        formule = {r[0] for r in conn.execute("SELECT version FROM night_moons")}
    assert formule == {night_moons.VERSION}
