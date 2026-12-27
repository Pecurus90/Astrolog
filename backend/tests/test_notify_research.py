"""Gli avvisi della Ricerca (passo 44.7.1.6, notifiche.md par. 1): solo cio' che un setup riprende
stanotte, il primo elenco muto, una volta per episodio, la sigla da confermare mai detta."""

import datetime as dt
import json
from dataclasses import replace
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import numpy as np
import pytest

from astrolog.clock import iso_z
from astrolog.db import config
from astrolog.db.connect import connect
from astrolog.db.transaction import transaction
from astrolog.notify import app_alerts, register, research_alerts, rounds
from astrolog.notify.app_alerts import Alert
from astrolog.research import campaigns, circulars, moving, newcomers, supernovae
from astrolog.research import register as measures
from astrolog.site_of import home_site
from astrolog.spine import night_plan, night_setup
from group_bench import luogo
from night_bench import setup
from nina_bench import SEMPRE, Notte
from test_research_blocks import _oggetto
from test_research_campaigns import _elenco as _campagne
from test_research_campaigns import _riga as _campagna
from test_research_events import CIRCOMPOLARE, MEZZANOTTE, _setup, _stella
from test_research_moving import Mpc
from test_research_reports import COLONNE
from test_research_supernovae import _elenco as _supernove
from test_research_supernovae import _riga as _supernova
from test_research_transits import _pianeta

SERA = dt.datetime(2026, 12, 24, 17, 0, tzinfo=dt.UTC)  # le 18 a Roma
IERI = SERA - dt.timedelta(days=1)
FILTRI = (("V", "G"), ("B", "B"), ("L", "L"), ("R", "R"))
AVVISI = ("neo", "comet", "supernova", "campaign", "tonight", "followed", "measures", "mpec")


@pytest.fixture(autouse=True)
def _poche(monkeypatch):
    monkeypatch.setattr(campaigns, "LEAST_STARS", 1)
    monkeypatch.setattr(supernovae, "LEAST_ROWS", 1)
    monkeypatch.setattr(circulars, "LEAST_ROWS", 1)


@pytest.fixture
def conn(db_path):
    c = connect(db_path)
    luogo(c)
    yield c
    c.close()


@pytest.fixture
def banco(conn, db_path, monkeypatch):
    b = Notte(conn, db_path, monkeypatch)

    def giro(quando=SERA):
        prima = len(b.arrivate)
        rounds.round_once(b.app, quando, SEMPRE, slow=True)
        return [(m.title, m.body) for _, m in b.arrivate[prima:]]

    b.lento = giro
    return b


def _solo(conn, *accesi):
    """Accesi solo questi, degli avvisi della Ricerca."""
    with transaction(conn):
        for a in AVVISI:
            config.write(conn, f"notify_{a}", int(a in accesi))


def _gia_visti(conn, quando=IERI):
    """Il primo elenco di ogni tipo, muto."""
    for kind in ("neo", "cometa", "supernova", "campagna"):
        newcomers.meet(conn, kind, ["vecchio"], quando)


def _letto(conn, quando=SERA):
    """L'ultimo giro riuscito dei percorsi di casa."""
    conn.execute("UPDATE moving_targets_fetch SET succeeded_at = ?", (iso_z(quando),))


def _nuovi(conn, kind, *nomi, quando=SERA):
    newcomers.meet(conn, kind, nomi, quando - dt.timedelta(hours=1))


# --- chi e' nuovo


def test_the_first_list_is_nobody_s_news_and_the_next_ones_are(conn):
    newcomers.meet(conn, "neo", ["A", "B"], IERI)
    assert newcomers.since(conn, "neo", iso_z(IERI)) == []
    newcomers.meet(conn, "neo", ["B", "C", "C"], SERA)
    newcomers.meet(conn, "cometa", ["D"], SERA)  # il primo del suo tipo
    assert newcomers.since(conn, "neo", iso_z(SERA)) == ["C"]
    newcomers.meet(conn, "neo", ["A", "C"], SERA + dt.timedelta(hours=6))  # A torna: non e' nuovo
    assert newcomers.since(conn, "neo", "2026") == ["C"]
    assert newcomers.since(conn, "neo", iso_z(SERA + dt.timedelta(seconds=1))) == []


def test_one_gone_for_two_months_is_new_again_and_a_list_no_longer_wanted_starts_over(conn):
    newcomers.meet(conn, "neo", ["A", "B"], IERI)
    dopo = IERI + dt.timedelta(days=60)
    newcomers.meet(conn, "neo", ["B"], dopo)
    newcomers.meet(conn, "neo", ["A"], dopo)
    assert newcomers.since(conn, "neo", "2026") == []
    newcomers.meet(conn, "neo", ["B"], dopo + dt.timedelta(days=60, seconds=1))
    newcomers.meet(conn, "neo", ["A"], dopo + dt.timedelta(days=61))
    assert newcomers.since(conn, "neo", "2026") == ["A"]
    newcomers.meet(conn, "cometa", ["K"], dopo)
    newcomers.forget(conn, "neo")
    newcomers.meet(conn, "neo", ["Z"], dopo)
    newcomers.meet(conn, "cometa", ["L"], dopo)
    assert newcomers.since(conn, "neo", "2026") == []
    assert newcomers.since(conn, "cometa", "2026") == ["L"]


def _conosciuti(conn, kind):
    query = "SELECT name FROM research_newcomers WHERE kind = ? ORDER BY name"
    return [r[0] for r in conn.execute(query, (kind,))]


def test_every_list_is_met_whole_before_the_cut_to_the_brightest(conn, monkeypatch):
    mpc = Mpc()
    debole = {"Temp_Desig": "ZZ00002", "R.A.": 2.0, "Decl.": -80.0, "V": 24.0, "Not_Seen_dys": 1.0}
    mpc.lista = [*mpc.lista, debole]
    monkeypatch.setattr(moving, "_fetch", mpc)
    monkeypatch.setattr(moving, "MOST_COMETS", 0)
    assert moving.refresh(conn, home_site(conn), SERA) == "ok"
    assert _conosciuti(conn, "neo") == ["ZZ00001", "ZZ00002"]
    assert _conosciuti(conn, "cometa") == ["2P/Encke"]
    assert newcomers.since(conn, "neo", "2026") == []
    _supernove(conn, _supernova("2026ahvu"), _supernova("AT2026xyz"))
    assert _conosciuti(conn, "supernova") == ["2026ahvu", "2026xyz"]
    _campagne(conn, _campagna("CH Cyg"))
    assert _conosciuti(conn, "campagna") == ["CH Cyg"]
    campaigns.forget(conn)
    assert _conosciuti(conn, "campagna") == []


# --- cosa si riprende stanotte


def test_a_new_supernova_the_setup_reaches_is_told_once(conn, banco):
    _setup(conn, *FILTRI)
    _gia_visti(conn)
    _supernove(conn, _supernova("2026ahvu"), _supernova("2026far", **{"Decl.": "-80:00:00.00"}))
    conn.execute("DELETE FROM research_newcomers WHERE name <> 'vecchio'")
    _nuovi(conn, "supernova", "2026ahvu", "2026far")
    assert banco.lento() == [
        ("Una supernova nuova", "Da riprendere stanotte: SN 2026ahvu mag 13,4.")
    ]
    assert (banco.ultima.path, banco.ultima.lasts_s) == ("/ricerca", 4 * 3600)
    assert banco.lento(SERA + dt.timedelta(minutes=5)) == []
    assert banco.lento(SERA + dt.timedelta(days=1)) == []


def test_two_setups_make_one_alert_and_the_brightest_comes_first(conn, banco):
    _setup(conn, *FILTRI)

    altro = setup(conn, ottica="Newton", camera="ASI533MM", focale=800.0)
    conn.execute(
        "INSERT INTO rig_parts (rig_id, kind, position, piece_id, frames)"
        " SELECT ?, kind, position, piece_id, 0 FROM rig_parts WHERE kind = 'filter'",
        (altro[0],),
    )
    _gia_visti(conn)
    grandezze = {"a": "14.2", "b": "13.1", "c": "13.9", "d": "14.4", "e": "14.0"}
    righe = [_supernova(f"2026aa{c}", **{"Latest Mag": m}) for c, m in grandezze.items()]
    _supernove(conn, *righe)
    conn.execute("DELETE FROM research_newcomers WHERE name <> 'vecchio'")
    _nuovi(conn, "supernova", *(f"2026aa{c}" for c in "abcde"))
    assert banco.lento() == [
        (
            "5 supernove nuove",
            "Da riprendere stanotte: SN 2026aab mag 13,1; SN 2026aac mag 13,9; SN 2026aae mag 14,0;"
            " +2.",
        )
    ]


def test_an_object_to_confirm_is_told_without_its_name(conn, banco):
    _setup(conn)
    _gia_visti(conn)
    _oggetto(conn, "ZZ00001", source="neocp")
    _oggetto(conn, "2026 AB1")  # gia' confermato: non e' nell'elenco di chi aspetta
    _letto(conn)
    _nuovi(conn, "neo", "ZZ00001")
    assert banco.lento() == [("Un NEO nuovo da confermare", "Da riprendere stanotte: mag 16,0.")]
    scritto = json.dumps([tuple(r) for r in conn.execute("SELECT * FROM notices_said")])
    assert "ZZ00001" not in scritto + repr(banco.arrivate)


def test_a_new_comet_is_one_named_lately(conn, banco):
    _setup(conn)
    _gia_visti(conn)
    for nome in ("C/2026 X5", "500P", "C/2026 T1"):  # 500P: una vecchia che ha avuto il numero
        _oggetto(conn, nome, kind="cometa")
    _letto(conn)
    _nuovi(conn, "cometa", "C/2026 X5", "500P", "C/2026 T1")
    assert banco.lento() == [("Una cometa nuova", "Da riprendere stanotte: C/2026 X5 mag 16,0.")]


@pytest.mark.parametrize(
    "nome, giovane",
    [("C/2026 U1", True), ("C/2026 T2", False),
     ("C/2026 T1", False), ("P/2026 X1", True), ("C/2025 X1", False),
     ("29P", False), ("A/2026 Y1", True)],
)  # fmt: skip
def test_a_comet_s_designation_says_its_half_month(conn, nome, giovane):
    """U e' la seconda meta' di ottobre, finita sessanta giorni prima del 24 dicembre o meno."""
    assert research_alerts._is_young(_adesso(conn), "cometa", nome) is giovane


@pytest.mark.parametrize(
    "ora, nome, giovane",
    [(SERA, "2026ahvu", True), (SERA, "2025zz", False), (SERA, "x", False),
     (dt.datetime(2027, 1, 20, tzinfo=dt.UTC), "2026zzz", True),
     (dt.datetime(2027, 3, 20, tzinfo=dt.UTC), "2026zzz", False)],
)  # fmt: skip
def test_a_supernova_s_designation_says_its_year(conn, ora, nome, giovane):
    assert research_alerts._is_young(_adesso(conn, ora), "supernova", nome) is giovane


def test_a_comet_is_young_to_the_day(conn):
    fine = research_alerts._half_month(2026, "U")
    limite = fine + dt.timedelta(days=60)
    assert research_alerts._is_young(_adesso(conn, limite), "cometa", "C/2026 U1")
    dopo = _adesso(conn, limite + dt.timedelta(seconds=1))
    assert not research_alerts._is_young(dopo, "cometa", "C/2026 U1")


def test_the_half_months_have_no_i():
    fine = [research_alerts._half_month(2026, x) for x in ("A", "B", "H", "J", "Y")]
    assert [f"{x:%d/%m}" for x in fine] == ["17/01", "01/02", "02/05", "17/05", "01/01"]


def _adesso(conn, ora=SERA):
    return app_alerts.Now(
        conn=conn, at=ora, prefs=config.read(conn), home=home_site(conn), tonight="2026-12-24",
        data_dir=None, scanning=lambda: False, is_away=lambda *_: False, to_confirm=lambda _: 0,
    )  # fmt: skip


def test_one_alert_an_evening_and_who_comes_later_waits_for_the_next(conn, banco):
    _con_una_nuova(conn)
    _supernove(conn, _supernova("2026ahvu"), _supernova("AT2026bbb", **{"Latest Mag": "14.0"}))
    conn.execute("DELETE FROM research_newcomers WHERE name = '2026bbb'")
    assert len(banco.lento()) == 1
    _nuovi(conn, "supernova", "2026bbb", quando=SERA + dt.timedelta(hours=2))
    assert banco.lento(SERA + dt.timedelta(hours=2)) == []
    domani = SERA + dt.timedelta(days=1)
    assert banco.lento(domani) == [
        ("Una supernova nuova", "Da riprendere stanotte: AT 2026bbb mag 14,0.")
    ]
    assert banco.lento(domani + dt.timedelta(days=1)) == []


@pytest.mark.parametrize("ore, detti", [(12, 1), (12.1, 0)])
def test_a_page_of_the_mpc_of_days_ago_is_not_believed(conn, banco, ore, detti):
    _setup(conn)
    _gia_visti(conn)
    _oggetto(conn, "ZZ00001", source="neocp")
    _nuovi(conn, "neo", "ZZ00001")
    _letto(conn, SERA - dt.timedelta(hours=ore))
    assert len(banco.lento()) == detti


def test_home_s_paths_read_after_another_site_s_are_looked_at(conn, banco):
    _setup(conn)
    _gia_visti(conn)
    _nuovi(conn, "neo", "ZZ00001")
    _oggetto(conn, "2026 AB1")
    _letto(conn)
    assert banco.lento() == []
    _oggetto(conn, "ZZ00001", source="neocp")
    _letto(conn, SERA + dt.timedelta(minutes=30))
    assert len(banco.lento(SERA + dt.timedelta(hours=1))) == 1


def test_what_is_over_for_tonight_is_not_to_shoot_tonight(conn, banco):
    """Alle 23 a Roma: la supernova e' scesa, il minimo e' passato, uno deve venire."""
    _setup(conn, *FILTRI)
    _gia_visti(conn)
    tardi = SERA + dt.timedelta(hours=5)
    bassa = {"R.A.": "20:00:00.000", "Decl.": "+40:00:00.00"}  # a ovest la sera, poi giu'
    _supernove(conn, _supernova("2026ahvu", **bassa))
    conn.execute("DELETE FROM research_newcomers WHERE name <> 'vecchio'")
    _nuovi(conn, "supernova", "2026ahvu")
    _stella(conn, "Passato", MEZZANOTTE - dt.timedelta(hours=3), dove=CIRCOMPOLARE, eclisse_h=1.0)
    assert banco.lento(tardi) == []
    conn.execute("DELETE FROM notices_said")
    assert [t for t, _ in banco.lento()] == ["Una supernova nuova", "1 minimo stanotte"]


@pytest.mark.parametrize("passi, basta", [(5, False), (6, True)])
def test_what_is_left_of_the_night_must_hold_the_whole_block(passi, basta):
    """Mezz'ora di blocco: sei passi da cinque minuti, contati solo da adesso in poi."""
    su = np.zeros((20, 2), dtype=bool)
    su[:10, 0] = True
    su[10 - passi :, 1] = False
    ore = np.array([SERA + dt.timedelta(minutes=5 * (n - 10 + passi)) for n in range(20)])
    chi = SimpleNamespace(
        event=None, allowed=su, free=SimpleNamespace(length=dt.timedelta(minutes=30))
    )
    assert research_alerts._still(chi, ore, SERA) is basta  # type: ignore[arg-type]
    chi.free = None  # un progetto: non e' della Ricerca
    assert not research_alerts._still(chi, ore, SERA)  # type: ignore[arg-type]


def test_a_setup_that_can_shoot_nothing_does_not_hide_the_one_that_can(conn, banco):
    _con_una_nuova(conn)
    setup(conn, ottica="Newton", camera="ASI533MM", focale=800.0)  # senza filtri
    assert len(banco.lento()) == 1


def test_without_a_home_or_its_zone_there_is_no_evening(conn):
    _con_una_nuova(conn)
    ora = _adesso(conn)
    assert len(list(research_alerts._sky(ora))) > 1
    senza_fuso = replace(ora.home, timezone=None)
    for casa in (None, senza_fuso):
        assert list(research_alerts._sky(replace(ora, home=casa))) == []


def test_one_nobody_knows_how_bright_comes_last(conn):
    chi = {
        n: SimpleNamespace(name=n, moving=SimpleNamespace(magnitude=m))
        for n, m in (("A", None), ("B", 17.0), ("C", 15.0))
    }
    *_, avviso = research_alerts._new_ones(_adesso(conn), Alert.COMET, chi)  # type: ignore[arg-type]
    assert avviso.message.body == "Da riprendere stanotte: C mag 15,0; B mag 17,0; A."
    (*_, avviso) = research_alerts._new_ones(_adesso(conn), Alert.NEO, {"A": chi["A"]})  # type: ignore[arg-type]
    assert avviso.message.body == "Da riprendere stanotte."


def test_the_hour_of_an_event_is_home_s(conn):
    _, key = _setup(conn, *FILTRI)
    _stella(conn, "RZ Cas", MEZZANOTTE, dove=CIRCOMPOLARE)
    trovati = night_plan.research(conn, key, home_site(conn), "2026-12-24").candidates
    tokyo = SERA.astimezone(ZoneInfo("Asia/Tokyo"))
    (avviso,) = research_alerts._events(_adesso(conn), tokyo, trovati)
    assert avviso.message.body == "Il primo dell'elenco: RZ Cas, alle 08:00."


def test_an_event_is_to_come_until_it_begins():
    evento = SimpleNamespace(done=None, first=SERA)
    chi = SimpleNamespace(event=evento)
    assert research_alerts._still(chi, np.zeros(1), SERA)  # type: ignore[arg-type]
    assert not research_alerts._still(chi, np.zeros(1), SERA + dt.timedelta(seconds=1))  # type: ignore[arg-type]


def test_a_new_campaign_the_setup_can_follow(conn, banco):
    _setup(conn, *FILTRI)
    _gia_visti(conn)
    _campagne(conn, _campagna("CH Cyg"), _campagna("Rossa", "R", max_mag=20.0, min_mag=21.0))
    conn.execute("DELETE FROM research_newcomers WHERE name <> 'vecchio'")
    _nuovi(conn, "campagna", "CH Cyg", "Rossa")
    assert banco.lento() == [
        ("Una campagna AAVSO nuova", "Da riprendere stanotte: CH Cyg mag 10,0.")
    ]


def _con_una_nuova(conn):
    _setup(conn, *FILTRI)
    _gia_visti(conn)
    _supernove(conn, _supernova("2026ahvu"))
    conn.execute("DELETE FROM research_newcomers WHERE name <> 'vecchio'")
    _nuovi(conn, "supernova", "2026ahvu")


def _meteo(conn, trasparenza, notte="2026-12-24"):
    conn.execute(
        "INSERT OR REPLACE INTO weather_view (site_id, night_date, model, fetched_at, hours_json,"
        " summary_json) VALUES (1, ?, ?, 'x', '[]', ?)",
        (notte, config.read(conn).weather_model,
         json.dumps({"transparency": trasparenza, "sky_bands": []})),
    )  # fmt: skip


def test_on_a_night_of_clouds_it_waits_for_a_clear_one(conn, banco):
    _con_una_nuova(conn)
    _meteo(conn, 5)
    assert banco.lento() == []
    _meteo(conn, 50, "2026-12-25")
    assert len(banco.lento(SERA + dt.timedelta(days=1))) == 1


@pytest.mark.parametrize("giorni, detti", [(6, 1), (8, 0)])
def test_after_a_week_of_clouds_it_is_no_longer_new(conn, banco, giorni, detti):
    _con_una_nuova(conn)
    assert len(banco.lento(SERA + dt.timedelta(days=giorni))) == detti


@pytest.mark.parametrize(
    "ora, detti",
    [((15, 59), 0), ((16, 0), 1), ((22, 59), 1), ((23, 0), 0)],
)
def test_the_sky_is_told_from_the_evening_to_midnight(conn, banco, ora, detti):
    _con_una_nuova(conn)
    assert len(banco.lento(SERA.replace(hour=ora[0], minute=ora[1]))) == detti


def test_with_the_ricerca_off_or_never_asked_nothing_is_computed(conn, banco, monkeypatch):
    fatti, vero = [], night_plan.research
    monkeypatch.setattr(night_plan, "research", lambda *a: fatti.append(1) or vero(*a))
    _setup(conn, *FILTRI)
    _gia_visti(conn)
    _nuovi(conn, "supernova", "2026ahvu")
    assert (banco.lento(), fatti) == ([], [])  # nessun elenco mai chiesto
    _supernove(conn, _supernova("2026ahvu"))
    with transaction(conn):
        config.write(conn, "research_on", 0)
    assert (banco.lento(), fatti) == ([], [])
    with transaction(conn):
        config.write(conn, "research_on", 1)
    banco.lento()
    assert fatti == [1]


def test_the_night_is_computed_once_until_somebody_new_comes(conn, banco, monkeypatch):
    _con_una_nuova(conn)
    fatti, vero = [], night_plan.research
    monkeypatch.setattr(night_plan, "research", lambda *a: fatti.append(1) or vero(*a))
    banco.lento()
    banco.lento(SERA + dt.timedelta(minutes=5))
    prima = len(fatti)
    banco.lento(SERA + dt.timedelta(minutes=10))
    assert len(fatti) == prima <= 2
    _nuovi(conn, "campagna", "Nuova")
    banco.lento(SERA + dt.timedelta(minutes=15))
    assert len(fatti) == prima + 1


# --- transiti e minimi


def _elenco_chiesto(conn):
    conn.execute("INSERT INTO research_lists VALUES ('binaries', 'x', 'ok', 'x', 1, 'y')")


def test_the_evening_s_transits_and_minima_are_one_alert(conn, banco):
    _setup(conn, *FILTRI)
    _elenco_chiesto(conn)
    _stella(conn, "RZ Cas", MEZZANOTTE, dove=CIRCOMPOLARE)
    _stella(conn, "U Cep", MEZZANOTTE, dove=CIRCOMPOLARE)
    _pianeta(conn, priority="alert")
    assert banco.lento() == [
        ("1 transito e 2 minimi stanotte", "Il primo dell'elenco: RZ Cas, alle 00:00.")
    ]
    assert (banco.ultima.path, banco.ultima.lasts_s) == ("/ricerca", 4 * 3600)
    _nuovi(conn, "neo", "ZZ00009")
    assert banco.lento(SERA + dt.timedelta(minutes=5)) == []  # uno per sera
    conn.execute("INSERT INTO research_done VALUES ('transito', 'X-1b', 'x', '2026-12-20')")
    conn.execute("DELETE FROM notices_said")
    assert banco.lento()[0][0] == "2 minimi stanotte"


def test_a_night_without_events_says_nothing(conn, banco):
    _setup(conn, *FILTRI)
    _elenco_chiesto(conn)
    _stella(conn, "RZ Cas", MEZZANOTTE + dt.timedelta(hours=60))
    assert banco.lento() == []


# --- chi si segue


def _ripresa(conn, kind, nome, sera="2026-12-20"):
    conn.execute("INSERT INTO research_done VALUES (?, ?, 'x', ?)", (kind, nome, sera))


def test_a_supernova_the_user_shoots_gets_its_type(conn, banco):
    _solo(conn, "followed")
    _supernove(conn, _supernova("AT2026ahvu", Type="unk"), _supernova("2026mai", Type="unk"))
    _ripresa(conn, "supernova", "AT 2026ahvu")
    assert banco.lento() == []
    assert register.last(conn, "followed", "2026ahvu", "followed") == ("?", 0)
    _supernove(conn, _supernova("2026ahvu", Type="Ia-91T"), _supernova("2026mai", Type="II"))
    assert banco.lento() == [("SN 2026ahvu classificata", "È di tipo Ia-91T.")]
    assert (banco.ultima.path, banco.ultima.lasts_s) == ("/ricerca", 86400)
    assert banco.lento() == []
    _supernove(conn, _supernova("2026ahvu", Type="unk"))
    assert banco.lento() == []
    _supernove(conn, _supernova("2026ahvu", Type="Ic"))
    assert banco.lento() == [("SN 2026ahvu classificata", "È di tipo Ic.")]


def test_one_already_classified_or_shot_long_ago_is_no_news(conn, banco):
    _solo(conn, "followed")
    _supernove(conn, _supernova("2026ahvu"), _supernova("2026old", Type="unk"))
    _ripresa(conn, "supernova", "SN 2026ahvu")
    _ripresa(conn, "supernova", "AT 2026old", "2026-09-24")
    assert banco.lento() == []
    _supernove(conn, _supernova("2026ahvu"), _supernova("2026old", Type="Ia"))
    assert banco.lento() == []


def test_a_campaign_the_user_follows_ends(conn, banco):
    _solo(conn, "followed")
    _ripresa(conn, "campagna", "CH Cyg")
    _ripresa(conn, "campagna", "SS Cyg", "2026-09-26")
    _ripresa(conn, "campagna", "Finita prima")
    _campagne(conn, _campagna("CH Cyg"), _campagna("SS Cyg"), _campagna("T Tau"))
    assert banco.lento() == []
    _campagne(conn, _campagna("T Tau"))
    fine = "L'AAVSO non la chiede più."
    assert banco.lento() == [("Campagna finita: CH Cyg", fine), ("Campagna finita: SS Cyg", fine)]
    assert (banco.ultima.path, banco.ultima.lasts_s) == ("/ricerca", 86400)
    assert banco.lento() == []


def test_a_key_taken_away_does_not_end_the_campaigns(conn, banco):
    _solo(conn, "followed")
    _ripresa(conn, "campagna", "CH Cyg")
    _campagne(conn, _campagna("CH Cyg"))
    banco.lento()
    campaigns.forget(conn)
    assert banco.lento() == []


# --- misure e circolari


def _misure(conn, *nomi):
    righe = [f"{n} | | |X99 |2026-12-10T21:00:00Z |30 |0 |18.2 |0.12 |G" for n in nomi]
    measures.put(conn, "-".join(nomi), "\n".join([COLONNE, *righe]))
    conn.commit()


def _controllo(conn, ente="mpc", quando=SERA):
    conn.execute(
        "INSERT OR REPLACE INTO register_checks VALUES (?, 'x', 'ok', ?, 0, 'x')",
        (ente, iso_z(quando)),
    )


def _esito(conn, nome, stato, quando, dove=None):
    conn.execute(
        "UPDATE register_measures SET state = ?, state_at = ?, published_in = ? WHERE object_id ="
        " (SELECT id FROM register_objects WHERE name LIKE ?)",
        (stato, iso_z(quando), dove, f"%{nome}%"),
    )
    conn.commit()


def test_what_became_of_the_measures_is_one_alert_a_check(conn, banco):
    _solo(conn, "measures")
    _misure(conn, "3202", "3203", "3204", "3205")
    assert banco.lento() == []  # nessuno ha ancora risposto
    _controllo(conn)
    _esito(conn, "3205", "confirmed", SERA, "MPS 1")
    assert banco.lento() == []  # il primo controllo racconta il passato
    poi = SERA + dt.timedelta(days=1)
    _esito(conn, "3202", "confirmed", poi, "MPS 2")
    _esito(conn, "3203", "confirmed", poi, "MPS 2")
    _esito(conn, "3204", "rejected", poi)
    assert banco.lento(poi + dt.timedelta(hours=1)) == [
        ("Le tue misure", "L'MPC risponde: 2 confermate, 1 rifiutata.")
    ]
    assert (banco.ultima.path, banco.ultima.lasts_s) == ("/ricerca", 23 * 3600)
    assert banco.lento(poi + dt.timedelta(hours=2)) == []


def test_a_check_with_nothing_new_makes_the_next_one_news(conn, banco):
    _solo(conn, "measures")
    _misure(conn, "3202")
    _controllo(conn)
    assert banco.lento() == []
    _esito(conn, "3202", "rejected", SERA + dt.timedelta(minutes=5))
    assert banco.lento(SERA + dt.timedelta(minutes=6)) == [
        ("Le tue misure", "L'MPC risponde: 1 rifiutata.")
    ]


def test_a_database_made_again_hears_the_past_again_in_silence(conn, banco):
    """Il registro degli avvisi torna dal backup, i file si importano di nuovo."""
    _solo(conn, "measures")
    _misure(conn, "3202")
    _controllo(conn)
    assert banco.lento() == []
    conn.execute("DELETE FROM register_files")
    conn.execute("DELETE FROM register_objects")
    conn.execute("DELETE FROM register_checks")
    _misure(conn, "3202")
    conn.execute("UPDATE register_files SET imported_at = '2026-12-24T17:01:00.000Z'")
    _controllo(conn)
    _esito(conn, "3202", "confirmed", SERA, "MPS 1")
    assert banco.lento(SERA + dt.timedelta(minutes=5)) == []
    _esito(conn, "3202", "rejected", SERA + dt.timedelta(minutes=6))
    assert len(banco.lento(SERA + dt.timedelta(minutes=7))) == 1


def test_what_the_user_says_the_aavso_published_is_not_the_mpc_s_answer(conn, banco):
    _solo(conn, "measures")
    _misure(conn, "3202")
    _controllo(conn)
    assert banco.lento() == []
    conn.execute("UPDATE register_objects SET kind = 'star'")
    _esito(conn, "3202", "confirmed", SERA, "AAVSO")
    assert banco.lento() == []


def _pagina(*circolari, giorno="2026 December 23"):
    return "\n".join(
        f'<p><li><a href="/mpec/K26/K26Y{n}.html"><i>MPEC</i> 2026-Y{n}</a> ({giorno})\n'
        f"   <ul>\n   <li>{titolo}\n   </ul>"
        for n, titolo in circolari
    )


@pytest.fixture
def mpec(monkeypatch):
    """La pagina delle circolari; un'eccezione al suo posto e' un guasto."""
    stato = {"pagina": _pagina((1, "2026 YA1")), "chiesti": []}

    def risponde(url):
        stato["chiesti"].append(url)
        if isinstance(stato["pagina"], Exception):
            raise stato["pagina"]
        return stato["pagina"]

    monkeypatch.setattr(circulars, "_fetch", risponde)
    return stato


def test_a_circular_of_an_object_the_user_measured(conn, banco, mpec):
    _solo(conn, "mpec")
    assert circulars.step(conn, SERA) is None  # niente di misurato: non si chiede
    assert mpec["chiesti"] == []
    _misure(conn, "(3202)", "(3203)")
    conn.execute("INSERT INTO register_names VALUES ('2026YB2', 1, 1, '2026 YB2')")
    conn.execute("INSERT INTO register_names VALUES ('C/2026X5', 1, 1, 'C/2026 X5')")
    conn.execute("INSERT INTO register_names VALUES ('MIA', 1, 0, 'mia')")
    conn.commit()
    mpec["pagina"] = _pagina((1, "2026 YB2"))
    assert circulars.step(conn, SERA) == "ok"
    assert banco.lento() == []  # la prima pagina e' muta
    mpec["pagina"] = _pagina(
        (5, "MIA"), (4, "2026 YA1"), (3, "COMET C/2026 X5 (Wright)"),
        (2, "DAILY ORBIT UPDATE (2026 December 26)"), (6, "2026&nbsp;YB2"), (1, "2026 YB2"),
    )  # fmt: skip
    assert circulars.step(conn, SERA + dt.timedelta(hours=5, minutes=59)) is None
    assert circulars.step(conn, SERA + dt.timedelta(hours=6)) == "ok"
    _esito(conn, "3203", "confirmed", SERA, "MPEC 2026-Y4")
    assert banco.lento() == [
        ("MPEC 2026-Y3", "Un oggetto che hai misurato: C/2026 X5 (Wright)."),
        ("MPEC 2026-Y4", "Ci sono le tue misure: 2026 YA1."),
        ("MPEC 2026-Y6", "Un oggetto che hai misurato: 2026 YB2."),
    ]
    assert (banco.ultima.path, banco.ultima.lasts_s) == ("/ricerca", 86400)
    assert len({m.tag for _, m in banco.arrivate}) == 3
    assert banco.lento() == []
    assert set(mpec["chiesti"]) == {circulars.RECENT_URL}


@pytest.mark.parametrize("giorno, detti", [("22", 1), ("21", 0)])
def test_a_circular_of_days_ago_is_no_news(conn, banco, mpec, giorno, detti):
    _solo(conn, "mpec")
    _misure(conn, "(3202)")
    conn.execute("INSERT INTO register_names VALUES ('2026YB2', 1, 1, '2026 YB2')")
    conn.commit()
    circulars.step(conn, SERA)
    mpec["pagina"] = _pagina((2, "2026 YB2"), giorno=f"2026 December {giorno}")
    circulars.step(conn, SERA + dt.timedelta(hours=6))
    assert len(banco.lento()) == detti


def test_the_copy_follows_the_page_and_a_failure_leaves_it(conn, mpec):
    def copia():
        righe = conn.execute("SELECT number, day, title, key, fresh FROM research_circulars")
        return [tuple(r) for r in righe]

    _misure(conn, "(3202)")
    circulars.step(conn, SERA)
    assert copia() == [("2026-Y1", "2026-12-23", "2026 YA1", "2026YA1", 0)]
    for guasto, esito in ((TimeoutError(), "unreachable"), (None, "bad_answer")):
        mpec["pagina"] = guasto or "<html>altro</html>"
        conn.execute("UPDATE register_checks SET next_at = '2026'")
        assert circulars.step(conn, SERA) == esito
        assert len(copia()) == 1
        riga = conn.execute("SELECT * FROM register_checks WHERE agency = 'mpec'").fetchone()
        assert (riga["status"], riga["next_at"]) == (esito, iso_z(SERA + dt.timedelta(hours=1)))
        assert riga["changed"] == 0  # qui non si contano misure
    mpec["pagina"] = _pagina((2, "COMET C/2026 X5 (Wright)"))
    conn.execute("UPDATE register_checks SET next_at = '2026'")
    circulars.step(conn, SERA)
    assert copia() == [("2026-Y2", "2026-12-23", "C/2026 X5 (Wright)", "C/2026X5", 1)]


def test_a_star_measured_has_no_circulars(conn, mpec):
    conn.execute("INSERT INTO register_objects (kind, name) VALUES ('star', 'RZ Cas')")
    assert circulars.step(conn, SERA) is None


def test_too_few_are_not_the_page(monkeypatch):
    monkeypatch.setattr(circulars, "LEAST_ROWS", 2)
    assert len(circulars.read(_pagina((1, "a"), (2, "b")))) == 2
    with pytest.raises(ValueError, match="solo 1 "):
        circulars.read(_pagina((1, "a")))


def test_what_nobody_hears_opens_no_page(conn):
    a = _adesso(conn).seen(Alert.NEO, "met", "impronta", "chi")
    assert (a.alert, a.kind, a.episode, a.subject, a.quiet) == (
        "neo",
        "met",
        "impronta",
        "chi",
        True,
    )
    assert (a.message.title, a.message.body, a.message.path) == ("", "", "")


def test_every_setup_is_looked_at(conn, banco):
    assert night_setup.every(conn) == []
    _gia_visti(conn)
    _nuovi(conn, "neo", "ZZ00001")
    _oggetto(conn, "ZZ00001", source="neocp")
    assert banco.lento() == []
    assert register.last(conn, "tonight", "", "looked") is not None
