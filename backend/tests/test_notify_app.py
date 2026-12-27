"""Gli avvisi di Archivio, Meteo, Progetti e Sistema (passo 44.7.1.5, notifiche.md par. 1): ognuno
col suo quando, una volta per episodio, un interruttore ciascuno."""

import datetime as dt
import json
import sqlite3
import urllib.error
from types import SimpleNamespace

import pytest

from astrolog import net
from astrolog.api import scan as api_scan
from astrolog.clock import iso_z
from astrolog.db import config, troubles
from astrolog.db.connect import connect
from astrolog.db.transaction import transaction
from astrolog.db.troubles import What
from astrolog.notify import app_alerts, register, rounds, words
from astrolog.pipeline import receipts
from astrolog.pipeline.changes import open_receipt
from astrolog.research import campaigns, lists
from astrolog.site_of import home_site
from astrolog.spine import backup, project_read
from astrolog.weather import meteoblue, sky
from group_bench import luogo
from nina_bench import SEMPRE, Notte, ora

ROMA = "Europe/Rome"
ORA = ora(20)  # le nove di sera a Roma, il 12 dicembre


@pytest.fixture
def conn(db_path):
    c = connect(db_path)
    luogo(c)
    c.execute(
        "INSERT INTO pipeline_roots (id, path, written_key, real_key, ancestors, created_at)"
        " VALUES (1, 'D:/Astro', 'a', 'a', '[]', '2026'), (2, 'E:/NAS', 'b', 'b', '[]', '2026')"
    )
    yield c
    c.close()


@pytest.fixture
def banco(conn, db_path, monkeypatch):
    b = Notte(conn, db_path, monkeypatch)
    b.scansiona, b.domande, b.risponde = False, 0, set()
    b.app = rounds.Host(
        b.app.db_path,
        lambda: b.scansiona,
        lambda c, p: p not in b.risponde if c else False,
        lambda c: b.domande if c else -1,
    )
    b.libero = 100.0
    monkeypatch.setattr(
        app_alerts.shutil,
        "disk_usage",
        lambda d: d == b.app.db_path.parent and SimpleNamespace(free=b.libero * 2**30),
    )

    def giro(quando):
        prima = len(b.arrivate)
        rounds.round_once(b.app, quando, SEMPRE, slow=True)
        return [(m.title, m.body) for _, m in b.arrivate[prima:]]

    b.lento = giro
    return b


def _scansione(conn, fine, nuovi=0, stato="ok", radice=1, gesto=1, perche=None):
    conn.execute(
        "INSERT INTO pipeline_scans (root_id, gesture, scanned_at, reachable, volume_changed, new,"
        " changed, reread, unchanged, gone, skipped, unknown_keys, unknown_more, left_out,"
        " left_out_more, not_fits, finished, ended_at, status, born, reason)"
        " VALUES (?, ?, ?, 1, 0, 0, 0, 0, 0, 0, '{}', '{}', 0, '{}', '{}', '{}', 1, ?, ?, ?, ?)",
        (radice, gesto, iso_z(fine), iso_z(fine), stato, nuovi, perche),
    )


def _dopo(minuti=0.0, secondi=0.0, giorni=0):
    return ORA + dt.timedelta(minutes=minuti, seconds=secondi, days=giorni)


# --- Archivio


def test_a_round_of_folders_is_one_alert_with_what_is_to_confirm(conn, banco):
    _scansione(conn, ORA, nuovi=30)
    _scansione(conn, _dopo(1), nuovi=12, radice=2, gesto=2)
    banco.domande = 3
    assert banco.lento(_dopo(2, 59)) == []  # forse c'e' un'altra cartella
    assert banco.lento(_dopo(3)) == [
        ("Scansione finita", "42 frame nuovi. 3 domande in Da confermare.")
    ]
    assert banco.ultima.path == "/da-confermare"
    assert banco.ultima.lasts_s == 2 * 3600 - 2 * 60  # da quando e' finita
    assert banco.ultima.tag == f"scan-{register.print_of('')}"
    assert banco.lento(_dopo(8)) == []
    _scansione(conn, _dopo(30), nuovi=1)
    banco.domande = 0
    assert banco.lento(_dopo(35)) == [("Scansione finita", "1 frame nuovo.")]
    assert banco.ultima.path == "/archivio"


def test_a_scan_going_on_or_without_new_files_says_nothing(conn, banco):
    _scansione(conn, ORA)
    assert banco.lento(_dopo(5)) == []
    _scansione(conn, _dopo(6), nuovi=4)
    banco.scansiona = True
    assert banco.lento(_dopo(20)) == []
    banco.scansiona = False
    assert len(banco.lento(_dopo(21))) == 1


def test_a_round_of_folders_longer_than_the_news_is_counted_whole(conn, banco):
    _scansione(conn, _dopo(-150), nuovi=5000)
    _scansione(conn, ORA, radice=2)
    assert banco.lento(_dopo(3))[0][1] == "5000 frame nuovi."


def test_a_scan_of_long_ago_is_no_news(conn, banco):
    _scansione(conn, ORA, nuovi=5)
    assert banco.lento(_dopo(120)) == []
    _scansione(conn, _dopo(130))
    assert banco.lento(_dopo(240)) == [("Scansione finita", "5 frame nuovi.")]


def test_a_scan_that_fails_is_told_when_it_begins_to(conn, banco):
    _scansione(conn, _dopo(-60))
    _scansione(conn, ORA, stato="error")
    assert banco.lento(_dopo(1)) == [
        ("Scansione interrotta", "Non si legge fino in fondo: D:/Astro")
    ]
    _scansione(conn, _dopo(30), stato="aborted")
    assert banco.lento(_dopo(31)) == []  # fallisce ancora: lo si sa
    _scansione(conn, _dopo(40), stato="stopped")
    _scansione(conn, _dopo(50), stato="error")
    _scansione(conn, _dopo(50), stato="error", radice=2)
    assert len(banco.lento(_dopo(51))) == 2


def test_a_folder_away_is_one_alert_not_a_scan_that_failed_too(conn, banco, monkeypatch):
    monkeypatch.setattr(troubles, "now_iso", lambda: iso_z(ORA))
    scansione = open_receipt(conn, 2, iso_z(ORA), 1)
    receipts.finish_run(
        conn, scansione, 1, receipts.ScanStatus.ABORTED, receipts.ScanReason.ROOT_UNREACHABLE,
        {}, {}, [], iso_z(ORA),
    )  # fmt: skip
    assert banco.lento(_dopo(1)) == []
    assert banco.lento(_dopo(10)) == [("Cartella irraggiungibile", "E:/NAS")]
    # tornata, ma la lettura si rompe: e' un guasto nuovo
    _scansione(conn, _dopo(20), stato="error", radice=2, perche="internal_error")
    assert banco.lento(_dopo(21)) == [
        ("Scansione interrotta", "Non si legge fino in fondo: E:/NAS")
    ]


def test_a_folder_that_stays_away_is_told_after_ten_minutes(conn, banco, monkeypatch):
    monkeypatch.setattr(troubles, "now_iso", lambda: iso_z(ORA))
    troubles.note(conn, What.FOLDER, "E:/NAS", wrong=True)
    assert banco.lento(_dopo(9, 59)) == []
    monkeypatch.setattr(troubles, "now_iso", lambda: iso_z(_dopo(9)))
    troubles.note(conn, What.FOLDER, "D:/Astro", wrong=True)  # prima nell'elenco, appena successo
    assert banco.lento(_dopo(10)) == [("Cartella irraggiungibile", "E:/NAS")]
    banco.risponde = {"D:/Astro"}
    assert banco.lento(_dopo(600)) == []


def test_a_folder_that_came_back_is_no_alert(conn, banco, monkeypatch):
    monkeypatch.setattr(troubles, "now_iso", lambda: iso_z(ORA))
    troubles.note(conn, What.FOLDER, "E:/NAS", wrong=True)
    banco.risponde = {"E:/NAS"}
    assert banco.lento(_dopo(5)) == []
    assert len(troubles.every(conn)) == 1  # si richiede solo quando c'e' da dirlo
    assert banco.lento(_dopo(10)) == []
    assert troubles.every(conn) == []


def test_who_starts_a_scan_notes_the_folder_that_does_not_answer(conn, monkeypatch):
    risposte = iter([False, False, True])
    monkeypatch.setattr(api_scan, "root_readable", lambda _: next(risposte))
    assert not api_scan._answers(conn, "E:/NAS")
    (prima,) = troubles.every(conn)
    assert (prima.what, prima.about) == (What.FOLDER, "E:/NAS")
    api_scan._answers(conn, "E:/NAS")
    assert troubles.every(conn) == [prima]  # da quando, non da adesso
    assert api_scan._answers(conn, "E:/NAS")
    assert troubles.every(conn) == []


def _persi(conn, notte, frame, stato="not_found"):
    conn.execute("INSERT OR IGNORE INTO projects (id, catalog_slug, rig_key, created_at)"
                 " VALUES (1, 'm-31', 'a|b|1', '2026')")  # fmt: skip
    conn.execute(
        "INSERT INTO project_announced (project_id, panel, filter_key, night_date, state, frames,"
        " integration_s) VALUES (1, 0, ?, ?, ?, ?, 10)",
        (f"{notte}{frame}", notte, stato, frame),
    )


def test_frames_never_found_one_alert_a_night(conn, banco):
    _persi(conn, "2026-12-10", 3)
    _persi(conn, "2026-12-10", 2)
    _persi(conn, "2026-12-11", 1)
    _persi(conn, "2026-12-11", 9, "provisional")
    _persi(conn, "2026-11-27", 9)  # troppo indietro
    _persi(conn, "", 9)
    fine = "e la scansione non li trova."
    assert banco.lento(ORA) == [
        ("Frame mai trovati", f"N.I.N.A. ne ha annunciati 5 la notte del 10/12 {fine}"),
        ("Frame mai trovati", f"N.I.N.A. ne ha annunciato 1 la notte del 11/12 {fine}"),
    ]
    assert len({m.tag for _, m in banco.arrivate}) == 2  # sul telefono non si coprono
    assert banco.lento(_dopo(5)) == []
    _persi(conn, "2026-11-28", 4)
    assert len(banco.lento(_dopo(10))) == 1


# --- Meteo


def _meteo(conn, trasparenza, notte="2026-12-12", modello=None, sito=1, fine=None):
    modello = modello or config.read(conn).weather_model
    buio = [
        {"ends_at": fine, "judged": True},
        {"ends_at": "2027-01-01T00:00:00+01:00", "judged": False},
    ]
    buio = buio if fine else []
    conn.execute(
        "INSERT OR REPLACE INTO weather_view (site_id, night_date, model, fetched_at, hours_json,"
        " summary_json) VALUES (?, ?, ?, 'x', '[]', ?)",
        (sito, notte, modello, json.dumps({"transparency": trasparenza, "sky_bands": buio})),
    )


def test_a_good_night_is_told_once_from_the_evening(conn, banco):
    _meteo(conn, 82.4)
    assert banco.lento(ora(15, 59)) == []  # le 16:59 a Roma
    assert banco.lento(ora(16)) == [("Stanotte è buona", "Trasparenza 82 su 100.")]
    assert banco.ultima.path == "/meteo"
    _meteo(conn, 88)
    assert banco.lento(ora(17)) == []


def test_a_night_that_becomes_good_later_is_told_then(conn, banco):
    _meteo(conn, 69.9)
    assert banco.lento(ora(17)) == []
    _meteo(conn, 70)
    assert banco.lento(ora(19)) == [("Stanotte è buona", "Trasparenza 70 su 100.")]


def test_a_night_told_good_that_gets_worse_is_told_once(conn, banco):
    _meteo(conn, 82)
    banco.lento(ora(16))
    _meteo(conn, 77)
    assert banco.lento(ora(17)) == []
    _meteo(conn, 76.4)
    assert banco.lento(ora(18)) == [
        ("Stanotte è peggiorata", "La trasparenza scende da 82 a 76 su 100.")
    ]
    _meteo(conn, 20)
    assert banco.lento(ora(19)) == []
    _meteo(conn, 90, "2026-12-13")
    assert banco.lento(ora(17) + dt.timedelta(days=1)) == [
        ("Stanotte è buona", "Trasparenza 90 su 100.")
    ]


def test_past_midnight_the_night_is_still_tonight_until_its_dark_ends(conn, banco):
    alba = "2026-12-13T05:50:00+01:00"
    _meteo(conn, 82, fine=alba)
    assert len(banco.lento(ora(20))) == 1
    _meteo(conn, 20, fine=alba)
    assert banco.lento(dt.datetime(2026, 12, 13, 4, 50, tzinfo=dt.UTC)) == []
    assert banco.lento(dt.datetime(2026, 12, 13, 4, 49, tzinfo=dt.UTC)) == [
        ("Stanotte è peggiorata", "La trasparenza scende da 82 a 20 su 100.")
    ]


def test_another_site_or_model_is_not_a_night_that_got_worse(conn, banco):
    _meteo(conn, 82)
    banco.lento(ora(18))
    _meteo(conn, 40, modello="icon_seamless")
    with transaction(conn):
        config.write(conn, "weather_model", "icon_seamless")
    assert banco.lento(ora(19)) == []


def test_worse_than_a_night_never_told_is_no_news(conn, banco):
    with transaction(conn):
        config.write(conn, "notify_night", 0)
    _meteo(conn, 82)
    banco.lento(ora(16))
    with transaction(conn):
        config.write(conn, "notify_night", 1)
    _meteo(conn, 30)
    assert banco.lento(ora(18)) == []


@pytest.mark.parametrize("come", ["senza previsione", "senza trasparenza", "altro modello", "casa"])
def test_a_night_nobody_knows_says_nothing(conn, banco, come):
    if come == "senza trasparenza":
        _meteo(conn, None)
    elif come == "altro modello":
        _meteo(conn, 90, modello="un-altro")
    elif come == "casa":
        _meteo(conn, 90)
        conn.execute("UPDATE sites SET is_default = 0")
    assert banco.lento(ora(18)) == []


def _progetto(**campi):
    base = {
        "id": 1, "catalog_slug": "m-31", "name": None, "object_name": "M 31", "rig_title": "FRA400",
        "group": "running", "goal_s": 36000.0, "done_s": 7200.0, "goal_reached": False,
        "tonight": {"night_date": "2026-12-12", "state": "known", "exposure_s": 3600},
    }  # fmt: skip
    return base | campi


@pytest.fixture
def progetti(monkeypatch):
    """Le righe della pagina Progetti, per priorita'."""
    righe: list[dict] = []
    monkeypatch.setattr(project_read, "rows", lambda c: list(righe) if c else [])
    return righe


def test_a_good_night_names_the_project_to_resume(conn, banco, progetti):
    sera = _progetto()["tonight"]
    progetti += [
        _progetto(name="finito", group="finished"),
        _progetto(name="in attesa", group="waiting"),
        _progetto(name="pieno", goal_reached=True),
        _progetto(name="senza stanotte", tonight=None),
        _progetto(name="di ieri", tonight=sera | {"night_date": "2026-12-11"}),
        _progetto(name="ignoto", tonight=sera | {"state": "no_forecast"}),
        _progetto(name="nuvole", tonight=sera | {"exposure_s": 0}),
        _progetto(name="Andromeda"),
        _progetto(name="dopo"),
    ]
    _meteo(conn, 80)
    assert ("Stanotte è buona", "Trasparenza 80 su 100. Da riprendere: Andromeda.") in banco.lento(
        ora(18)
    )


# --- Progetti


def test_a_goal_reached_is_told_once_and_again_when_it_is_raised(conn, banco, progetti):
    progetti.append(_progetto())
    assert banco.lento(ORA) == []
    progetti[0] |= {"goal_reached": True, "done_s": 37800.0}
    assert banco.lento(_dopo(5)) == [("M 31: obiettivo raggiunto", "10,5 h riprese.")]
    assert banco.ultima.path == "/progetti"
    assert banco.lento(_dopo(10)) == []
    progetti[0] |= {"goal_reached": False, "goal_s": 72000.0}
    banco.lento(_dopo(15))
    progetti[0] |= {"goal_reached": True, "done_s": 72000.0}
    assert banco.lento(_dopo(20)) == [("M 31: obiettivo raggiunto", "20,0 h riprese.")]


def test_a_project_found_full_or_without_a_goal_or_finished_is_no_news(conn, banco, progetti):
    progetti += [
        _progetto(catalog_slug="m-33", goal_s=None),
        _progetto(goal_reached=True),
        _progetto(catalog_slug="m-45", group="finished", goal_reached=True),
    ]
    assert banco.lento(ORA) == []
    assert banco.lento(_dopo(5)) == []
    scritti = conn.execute("SELECT subject, kind, told FROM notices_said").fetchall()
    assert [tuple(r) for r in scritti] == [("m-31 FRA400", "goal", 0)]


def test_two_setups_on_one_object_are_two_projects(conn, banco, progetti):
    progetti += [_progetto(), _progetto(rig_title="Newton")]
    banco.lento(ORA)
    for p in progetti:
        p["goal_reached"] = True
    assert len(banco.lento(_dopo(5))) == 2


def _mesi(conn, progetto, buoni):
    conn.execute("INSERT OR IGNORE INTO projects (id, catalog_slug, rig_key, created_at)"
                 " VALUES (?, ?, 'a|b|1', '2026')", (progetto, f"o-{progetto}"))  # fmt: skip
    conn.executemany(
        "INSERT INTO project_seasons (project_id, month, basis, visible_s, good)"
        " VALUES (?, ?, 'x', 0, ?)",
        [(progetto, m, int(m in buoni)) for m in range(1, 13)],
    )


def test_the_first_morning_of_a_month_says_who_enters_its_season(conn, banco, progetti):
    for n, buoni in ((1, {1, 2}), (2, {12, 1}), (3, {2}), (4, {1}), (5, {1}), (6, {1})):
        _mesi(conn, n, buoni)
        progetti.append(_progetto(id=n, name=f"P{n}", catalog_slug=f"o-{n}"))
    progetti[4]["goal_reached"] = True
    progetti[5]["group"] = "finished"
    capodanno = dt.datetime(2027, 1, 1, tzinfo=dt.UTC)
    assert banco.lento(capodanno + dt.timedelta(hours=7, minutes=59)) == []
    mattina = capodanno + dt.timedelta(hours=8)  # le nove a Roma
    assert banco.lento(mattina) == [("Cominciano i mesi buoni", "Da questo mese: P1, P4.")]
    assert banco.ultima.path == "/progetti"
    assert banco.lento(mattina + dt.timedelta(hours=2)) == []
    # una soglia cambiata il giorno dopo non fa un mese nuovo
    conn.execute("UPDATE project_seasons SET good = 1 WHERE project_id = 3 AND month = 1")
    assert banco.lento(mattina + dt.timedelta(days=1)) == []


def test_no_one_entering_says_nothing(conn, banco, progetti):
    _mesi(conn, 1, {12, 1})
    progetti.append(_progetto())
    assert banco.lento(dt.datetime(2027, 1, 1, 12, tzinfo=dt.UTC)) == []


def test_a_new_month_not_seen_on_its_first_day_is_no_news(conn, banco, progetti):
    _mesi(conn, 1, {1})
    progetti.append(_progetto())
    assert banco.lento(dt.datetime(2027, 1, 2, 12, tzinfo=dt.UTC)) == []


# --- Sistema


@pytest.fixture
def adesso(monkeypatch):
    """L'ora a cui un guasto si scrive."""
    orologio = SimpleNamespace(ora=ORA)
    monkeypatch.setattr(troubles, "now_iso", lambda: iso_z(orologio.ora))
    return orologio


def test_the_disk_almost_full_is_told_again_only_after_it_had_room(conn, banco, adesso):
    banco.libero = 2.0
    assert banco.lento(ORA) == []
    banco.libero = 1.94
    assert banco.lento(ORA) == [("Disco quasi pieno", "Sul disco di AstroLog restano 1,9 GB.")]
    banco.libero = 2.9  # un po' di posto non basta a dirlo finito
    adesso.ora = _dopo(60)
    assert banco.lento(_dopo(60)) == []
    banco.libero = 1.0
    assert banco.lento(_dopo(65)) == []
    banco.libero = 3.0
    banco.lento(_dopo(70))
    assert troubles.every(conn) == []
    adesso.ora = _dopo(90)
    banco.libero = 1.0
    assert len(banco.lento(_dopo(90))) == 1


def test_a_backup_that_fails_is_told_until_one_goes_through(conn, banco, adesso, monkeypatch):
    vero = backup.write

    def rotto(*_):
        raise OSError("disco pieno")

    monkeypatch.setattr(backup, "write", rotto)
    backup.write_quietly(conn, banco.db_path)
    assert banco.lento(ORA) == [
        ("Backup fallito", "Le tue risposte non si scrivono nel file di riserva.")
    ]
    assert banco.ultima.path == "/impostazioni/backup"
    backup.write_quietly(conn, banco.db_path)
    assert banco.lento(_dopo(5)) == []
    monkeypatch.setattr(backup, "write", vero)
    backup.write_quietly(conn, banco.db_path)
    assert troubles.every(conn) == []


def _http(codice):
    return urllib.error.HTTPError("https://x", codice, "x", None, None)  # type: ignore[arg-type]


@pytest.mark.parametrize("codice, detto", [(401, True), (403, True), (400, False), (429, False),
                                           (500, False)])  # fmt: skip
def test_a_key_is_refused_only_when_the_service_speaks_of_the_key(
    conn, banco, adesso, codice, detto
):
    with transaction(conn):
        config.write(conn, "meteoblue_key", "chiave")

    def fetch(_):
        raise _http(codice)

    sky._meteoblue(conn, home_site(conn), fetch, ORA)
    avvisi = banco.lento(ORA)
    assert avvisi == (
        [("Chiave rifiutata: Meteoblue",
          "Il servizio non accetta più la tua chiave: controllala nelle Impostazioni.")]
        if detto else []
    )  # fmt: skip
    if detto:
        assert banco.ultima.path == "/impostazioni/servizi"
        meteoblue.forget(conn, now=ORA)  # una chiave nuova, o tolta
        assert troubles.every(conn) == []


def test_meteoblue_answering_clears_the_refused_key_and_a_silence_does_not(
    conn, monkeypatch, caplog
):
    caplog.set_level("INFO")
    chiesti = []
    with transaction(conn):
        config.write(conn, "meteoblue_key", "chiave")
    monkeypatch.setattr(meteoblue, "due", lambda *_: True)
    risposte = iter([_http(401), _http(500), {}])

    def fetch(url):
        chiesti.append(url)
        r = next(risposte)
        if isinstance(r, Exception):
            raise r
        return r

    for guasti in (1, 1, 0):
        sky._meteoblue(conn, home_site(conn), fetch, ORA)
        assert [t.about for t in troubles.every(conn)] == ["Meteoblue"] * guasti
    casa = home_site(conn)
    assert set(chiesti) == {meteoblue.url(casa.latitude, casa.longitude, "chiave")}
    assert "meteoblue" in {getattr(r, "source", None) for r in caplog.records}


def test_the_campaigns_key_too_and_an_answer_clears_it(conn, monkeypatch):
    with transaction(conn):
        config.write(conn, "campaigns_key", "chiave")
    risposte = iter([_http(401), _http(500), {"targets": []}])

    def fetch(*_, **__):
        r = next(risposte)
        if isinstance(r, Exception):
            raise r
        return r

    monkeypatch.setattr(campaigns, "_fetch", fetch)
    for guasti in (1, 1, 0):
        with pytest.raises((lists.StoppedError, ValueError)):
            campaigns._read(conn)
        assert [t.about for t in troubles.every(conn)] == ["AAVSO Target Tool"] * guasti
    troubles.note(conn, What.KEY, campaigns.NAME, wrong=True)
    campaigns.forget(conn)
    assert troubles.every(conn) == []


def test_a_trouble_that_cannot_be_written_stops_nobody(caplog):
    class Occupato:
        def execute(self, *_):
            raise sqlite3.OperationalError("database is locked")

    troubles.note(Occupato(), What.DISK, wrong=True)  # type: ignore[arg-type]
    assert "guasto non annotato" in caplog.text


def test_who_asks_a_service_knows_whether_the_key_was_refused():
    def silenzio(_):
        raise TimeoutError

    assert net.ask_told(lambda _: 1, "https://x") == (1, None, False)
    assert net.ask_told(silenzio, "https://x") == (None, net.Failure.UNREACHABLE, False)


def test_the_log_says_why_a_service_was_not_reached(caplog):
    def certificato(_):
        raise urllib.error.URLError(OSError("certificato scaduto"))

    caplog.set_level("INFO")
    net.ask_told(certificato, "https://x")
    assert caplog.records[-1].reason == "OSError: certificato scaduto"


# --- tutti


def test_every_alert_has_its_switch_and_its_words():
    campi = config.Preferences.__dataclass_fields__
    assert {f"notify_{a}" for a in app_alerts.Alert} | {"notify_nina"} == {
        k for k in campi if k.startswith("notify_")
    }
    assert all(config.CHOICES[k] == (0, 1) for k in campi if k.startswith("notify_"))
    detto = {"new": 1, "asks": 1, "folder": "D:/A", "night": "2026-12-12", "frames": 1,
             "clarity": 80, "project": "M 31", "before": 82, "name": "M 31", "done_s": 3600,
             "names": ["M 31"], "service": "X", "free_gb": 1.0, "objects": [(None, "X")],
             "transito": 1, "minimo": 0, "at": ORA, "type": "Ia", "confirmed": 1, "rejected": 0,
             "number": "2026-Y1", "mine": False}  # fmt: skip
    for lingua in config.LANGUAGES:
        assert set(words._APP[lingua]) == {*app_alerts.Alert, "folder", "worsened", "ended"}
        for kind in words._APP[lingua]:
            titolo, testo = words.app(lingua, kind, detto)
            assert titolo and testo
            assert "{" not in titolo + testo
    assert words.app("en", "goal", detto) == ("M 31: goal reached", "1.0 h shot.")


@pytest.mark.parametrize("acceso, detti", [(1, 1), (0, 0)])
def test_each_switch_is_its_own(conn, banco, adesso, acceso, detti):
    with transaction(conn):
        config.write(conn, "notify_disk", acceso)
        config.write(conn, "notify_nina", 0)
    banco.libero = 1
    assert len(banco.lento(ORA)) == detti


def test_the_quick_round_does_not_look_at_the_rest(conn, banco, monkeypatch):
    guardati = []
    monkeypatch.setattr(app_alerts, "LOOKS", (lambda now: guardati.append(now) or (),))
    banco.giro(ORA)
    assert guardati == []
    nina = []
    monkeypatch.setattr(rounds.nina_alerts, "found", lambda *_: nina.append(1) or [])
    banco.lento(ORA)
    assert (len(guardati), len(nina)) == (1, 1)  # il giro lento guarda anche N.I.N.A.
    assert guardati[0].data_dir == banco.app.db_path.parent
    # la notte comincia a mezzogiorno di casa: alle 11:30 UTC a Roma e' gia' quella di oggi
    banco.lento(ora(11, 30))
    assert guardati[1].tonight == "2026-12-12"


def test_one_look_that_falls_does_not_stop_the_others(conn, banco, adesso, monkeypatch, caplog):
    def cade(_):
        raise RuntimeError

    monkeypatch.setattr(app_alerts, "LOOKS", (cade, app_alerts._system))
    banco.libero = 1
    assert len(banco.lento(ORA)) == 1
    assert "uno sguardo e' caduto" in caplog.text
    monkeypatch.setattr(app_alerts, "LOOKS", (cade,))
    assert rounds.round_once(banco.app, _dopo(5), SEMPRE, slow=True) == 0


def test_each_alert_opens_its_page_and_lasts_what_it_should(conn, banco, progetti, adesso):
    """Titolo, pagina, quanto vale: due ore da quando e' successo, un giorno per i guasti."""
    _scansione(conn, _dopo(-30), stato="error")
    _persi(conn, "2026-12-11", 1)
    _meteo(conn, 90)
    progetti.append(_progetto(object_name=None))
    adesso.ora = _dopo(-60)
    troubles.note(conn, What.FOLDER, "E:/NAS", wrong=True)
    troubles.note(conn, What.FOLDER, "D:/Astro", wrong=True)
    troubles.note(conn, What.KEY, "X", wrong=True)
    troubles.note(conn, What.KEY, "Y", wrong=True)
    troubles.note(conn, What.BACKUP, wrong=True)
    assert troubles.every(conn)[0].about == ""
    adesso.ora, banco.libero = ORA, 1.0
    banco.lento(ORA)
    progetti[0]["goal_reached"] = True
    banco.lento(ORA)
    _meteo(conn, 20)
    banco.lento(ORA)
    ora_s, giorno = 3600, 86400
    messaggi = [m for _, m in banco.arrivate]
    assert sorted((m.title, m.path, m.lasts_s) for m in messaggi) == sorted([
        ("Scansione interrotta", "/impostazioni/cartelle", ora_s * 3 // 2),
        ("Cartella irraggiungibile", "/impostazioni/cartelle", giorno - ora_s),
        ("Cartella irraggiungibile", "/impostazioni/cartelle", giorno - ora_s),
        ("Frame mai trovati", "/progetti", 2 * ora_s),
        ("Stanotte \u00e8 buona", "/meteo", 2 * ora_s),
        ("Stanotte \u00e8 peggiorata", "/meteo", 2 * ora_s),
        ("m-31: obiettivo raggiunto", "/progetti", giorno),
        ("Backup fallito", "/impostazioni/backup", giorno - ora_s),
        ("Chiave rifiutata: X", "/impostazioni/servizi", giorno - ora_s),
        ("Chiave rifiutata: Y", "/impostazioni/servizi", giorno - ora_s),
        ("Disco quasi pieno", "/", giorno),
    ])  # fmt: skip
    # sul dispositivo si coprono solo quelli della stessa cosa: la notte buona e quella peggiorata,
    # la scansione interrotta di D:/Astro e la sua cartella che non risponde
    assert len({m.tag for m in messaggi}) == len(messaggi) - 2


def test_without_a_home_or_its_zone_there_is_no_evening_nor_month(conn, banco, progetti):
    _meteo(conn, 90)
    _mesi(conn, 1, {1})
    progetti.append(_progetto())
    conn.execute("UPDATE sites SET timezone = NULL")
    assert banco.lento(ora(20)) == []
    assert banco.lento(dt.datetime(2027, 1, 1, 12, tzinfo=dt.UTC)) == []


def test_a_thing_written_and_never_told_has_no_words():
    assert words.app("it", "open", {}) == ("", "")
