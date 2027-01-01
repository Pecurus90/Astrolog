"""Le supernove (passo 44.6.7, ricerca.md): la pagina Bright Supernova letta e scritta, chi entra
stanotte e ogni quanto, il blocco, la ricerca per nome, il plugin. Righe finte nel formato vero."""

import datetime as dt
from dataclasses import replace

import numpy as np
import pytest

from astrolog.clock import iso_z
from astrolog.db.connect import connect
from astrolog.research import lists, supernovae
from astrolog.site_of import home_site
from astrolog.spine import (
    announced_arrival,
    night_plan,
    research_exposure,
    research_rounds,
    research_search,
    research_supernovae,
    research_view,
    research_visits,
    research_words,
)
from astrolog.spine import research_events as events
from group_bench import luogo
from test_api_night_plan import PIANO
from test_research_events import GIORNO, MEZZANOTTE, _setup, _stella
from test_research_tonight import _posa

MIN = dt.timedelta(minutes=1)
ORA = dt.datetime(2026, 12, 24, 16, 0, tzinfo=dt.UTC)
RICERCA = "/api/v1/research/tonight"
RUOTA = (("V", "G"), ("B", "B"), ("Ha", "HA"))
TESTATA = "".join(f"<th>{c}</th>" for c in supernovae._COLUMNS)


def _riga(sigla="2026ahvu", **altro):
    """Una riga della pagina, circumpolare e fresca se non si dice altro."""
    celle = {
        "SN": sigla, "Host Galaxy": "NGC 1433", "R.A.": "20:00:00.000", "Decl.": "+80:00:00.00",
        "Offset": "  60.7E  20.6S", "Latest Mag": "13.4", "Last Observed": "2026/12/16",
        "Type": "Ia", "z": "0.003589", "Max Mag": "11.9", "Max Mag Date": "2026/11/26",
        "First Observed": "2026/11/02", "Discoverer(s)": "ATLAS", "AKA": "ATLAS26ncp, GOTO26ltt",
    } | altro  # fmt: skip
    primo, *resto = celle.values()
    nome = f'<td><a href="../supernova.html#{primo}" target="_self">{primo}</a></td>'
    return f"<tr>{nome}{''.join(f'<td>{c}</td>' for c in resto)}</tr>\n"


def _pagina(*righe):
    menu = f"<table>{_riga('2026menu')}</table>"  # prima dell'intestazione non e' l'elenco
    return f"<html>{menu}<table style='x'>\n<tr>{TESTATA}</tr>\n{''.join(righe)}</table></html>"


@pytest.fixture(autouse=True)
def _poche(monkeypatch):
    monkeypatch.setattr(supernovae, "LEAST_ROWS", 1)


@pytest.fixture
def db(db_path):
    c = connect(db_path)
    luogo(c)
    yield c
    c.close()


def _elenco(db, *righe):
    """L'elenco letto e scritto come dalla pagina."""
    supernovae.write(db, supernovae.supernovae(_pagina(*righe)))
    db.execute(
        "INSERT OR REPLACE INTO research_lists VALUES ('supernovae', 'x', 'ok', 'x', 1, 'y')"
    )
    db.commit()


def _notte(db, key, giorno=GIORNO):
    return night_plan.research(db, key, home_site(db), giorno)


def _nomi(db, key, giorno=GIORNO):
    return [c.name for c in _notte(db, key, giorno).candidates if c.supernova]


def _fatta(db, nome, sera):
    db.execute("INSERT INTO research_done VALUES ('supernova', ?, 'x', ?)", (nome, sera))


def _detta(db, key, nome):
    return research_search.search(db, _notte(db, key), night_plan.Saved((), None, "x", None), nome)


def test_a_row_is_a_supernova_with_its_last_magnitude_and_its_brightest():
    riga = _riga(**{"R.A.": "03:41:55.511", "Decl.": "-00:13:39.39", "Host Galaxy": "A &amp; B"})
    (s,) = supernovae.supernovae(_pagina(riga))
    assert s.ra_deg == pytest.approx(55.481296, abs=1e-6)
    assert s.dec_deg == pytest.approx(-0.227608, abs=1e-6)
    assert (s.designation, s.name, s.type, s.host) == ("2026ahvu", "SN 2026ahvu", "Ia", "A & B")
    assert (s.mag, s.seen, s.peak_mag, s.peak_day) == (13.4, "2026-12-16", 11.9, "2026-11-26")
    assert s.other_names == "ATLAS26ncp, GOTO26ltt"


@pytest.mark.parametrize(
    "sigla, tipo, galassia, nome",
    [
        ("2026abc", "Ib/c", "none", "SN 2026abc"),  # classificata: la galassia non serve
        ("2026abc", "SLSN-II", "none", "SN 2026abc"),
        ("2026abc", "SN", "none", "SN 2026abc"),
        ("AT2026abc", "unk", "M 81", "AT 2026abc"),
        ("AT2026abc", "unk", "none", None),
        ("AT2026abc", "unk", "M31", None),  # cosi' vicina e debole e' una nova
        ("2026abc", "Ia", "M31", "SN 2026abc"),
        ("AT2026abc", "CV", "none", None),
        ("AT2026abc", "FeII", "M 31", None),  # una nova di un'altra galassia
        ("AT2026abc", "LBV", "M 31", None),
        ("LMC V1341", "Ia", "LMC", None),
    ],
)
def test_who_is_a_supernova_or_may_be_one(sigla, tipo, galassia, nome):
    riga = _riga(sigla, Type=tipo, **{"Host Galaxy": galassia})
    trovate = supernovae.supernovae(_pagina(_riga("2026zzz"), riga))
    assert [s.name for s in trovate[1:]] == ([nome] if nome else [])
    if nome:
        assert (trovate[1].type, trovate[1].host) == (
            "" if tipo == "unk" else tipo,
            "" if galassia == "none" else galassia,
        )


def test_a_row_that_does_not_read_is_left_out_and_a_maximum_to_come_is_not_believed():
    righe = [
        _riga("2026aa", **{"R.A.": "n/a"}),
        _riga("2026ab", **{"Latest Mag": "n/a"}),
        _riga("2026ac", **{"Last Observed": "2026/13/01"}),
        _riga("2026ad", **{"Max Mag Date": "2027/10/17", "Latest Mag": "17.4*"}),
        "<tr><td>una cella sola</td></tr>",
    ]
    (s,) = supernovae.supernovae(_pagina(*righe))
    assert (s.designation, s.mag, s.peak_day) == ("2026ad", 17.4, "2026-12-16")


def test_what_is_not_the_list_is_refused(monkeypatch):
    for pagina in ("<html>manutenzione</html>", {}, _pagina().replace("Latest Mag", "Mag")):
        with pytest.raises(ValueError, match="^solo 0 supernove$"):
            supernovae.supernovae(pagina)
    monkeypatch.setattr(supernovae, "LEAST_ROWS", 2)
    assert len(supernovae.supernovae(_pagina(_riga("2026aa"), _riga("2026ab")))) == 2
    with pytest.raises(ValueError, match="^solo 1 supernove$"):
        supernovae.supernovae(_pagina(_riga()))


def test_the_list_is_read_every_day_and_one_classified_keeps_its_id_and_its_nights(db, monkeypatch):
    pagine, chiesti = [_pagina(_riga("AT2026aa", Type="unk"), _riga("2026ab"))], []

    def risponde(url):
        chiesti.append(url)
        return pagine[0]

    monkeypatch.setattr(supernovae, "_fetch", risponde)
    assert lists.refresh(db, supernovae.LIST, ORA) == "ok"
    assert chiesti == [supernovae.LIST_URL]
    stato = lists.state(db, supernovae.LIST)
    assert (stato["rows"], stato["next_at"]) == (2, iso_z(ORA + dt.timedelta(days=1)))
    prima = dict(tuple(r) for r in db.execute("SELECT designation, id FROM supernovae"))
    _fatta(db, "AT 2026aa", "2026-12-20")
    _fatta(db, "AT 2026zz", "2026-12-20")
    pagine[0] = _pagina(_riga("2026aa", Type="IIn"), _riga("2026ac"))
    assert lists.refresh(db, supernovae.LIST, ORA) == "ok"
    dopo = {r["designation"]: r for r in db.execute("SELECT * FROM supernovae")}
    assert set(dopo) == {"2026aa", "2026ac"} and dopo["2026ac"]["id"] not in prima.values()
    assert dopo["2026aa"]["id"] == prima["2026aa"]
    assert (dopo["2026aa"]["name"], dopo["2026aa"]["type"]) == ("SN 2026aa", "IIn")
    fatte = {r[0] for r in db.execute("SELECT name FROM research_done")}
    assert fatte == {"SN 2026aa", "AT 2026zz"}


def test_what_the_supernovae_lack_is_said(db):
    _, key = _setup(db, *RUOTA)
    assert _notte(db, key).supernova_gap == events.Gap.NO_LIST
    _elenco(db, _riga())
    assert _notte(db, key).supernova_gap is None


def test_without_any_of_the_filters_it_is_said(db):
    _, key = _setup(db, ("Ha", "HA"), ("Johnson U", "UNKNOWN"))
    _elenco(db, _riga())
    assert _notte(db, key).supernova_gap == events.Gap.NO_FILTER


def test_only_those_measured_in_the_last_month_come_in(db):
    _, key = _setup(db, *RUOTA)
    vecchia = {"Max Mag Date": "2026/11/01"}
    _elenco(
        db, _riga("2026aa", **{"Last Observed": "2026/11/24"}, **vecchia),
        _riga("2026ab", **{"Last Observed": "2026/11/23"}, **vecchia),
    )  # fmt: skip
    assert _nomi(db, key) == ["SN 2026aa"]


def test_one_out_of_reach_leaves_the_others(db):
    _, key = _setup(db, *RUOTA)
    _elenco(db, _riga("2026aa", **{"Latest Mag": "21.0"}), _riga("2026ab"))
    assert _nomi(db, key) == ["SN 2026ab"]


def test_the_setup_s_own_frames_give_the_exposure(db, monkeypatch):
    """Coi frame misurati di questo setup, un filtro alla volta."""
    rig, key = _setup(db, *RUOTA)
    _elenco(db, _riga(**{"Latest Mag": "15.0"}))
    chiesti = []

    def portata(_conn, chi, filtro):
        chiesti.append((chi, filtro))
        return research_exposure.Reach(0.001, 3e6, 3.0)

    monkeypatch.setattr(research_exposure, "reach", portata)
    n = _notte(db, key)
    assert {(rig, "V"), (rig, "B")} <= set(chiesti) and {chi for chi, _ in chiesti} == {rig}
    (c,) = n.candidates
    x = c.supernova
    assert (x.computed, x.exposure_s) == (True, c.lines[0].exposure_s)
    assert x.exposure_s > research_exposure.START_S
    (b,) = research_view.page(n, night_plan.opened(db, n))["supernova_blocks"]
    assert b["exposure_from"] == "frames"


@pytest.mark.parametrize(
    "filtri, scarico, cambio, durata, massima",
    [("V", 0, 100, 5, 100), ("V", 0, 0, 5, 100), ("V", 50, 0, 10, 150), ("VB", 0, 60, 15, 90)],
)
def test_the_rounds_count_a_change_only_between_filters(
    db, filtri, scarico, cambio, durata, massima
):
    _, key = _setup(db, *RUOTA, download_s=scarico, filter_s=cambio)
    vetri = research_rounds.glasses(db, night_plan.rig_of(db, key))
    stella = research_rounds.Star(12.0, 12.0)
    giri = research_rounds.rounds(vetri, filtri, stella, _notte(db, key).rules)
    pose = (60.0,) * len(filtri)
    assert giri == research_rounds.Rounds(tuple(filtri), pose, massima, durata * MIN, False)


def test_the_candidate_is_the_star_with_its_path(db):
    _, key = _setup(db, *RUOTA)
    _elenco(db, _riga())
    (r,) = research_supernovae.named(db)
    vetri = research_rounds.glasses(db, night_plan.rig_of(db, key), ("V",))
    giri = research_rounds.Rounds(("V",), (60.0,), 100.0, 5 * MIN, False)
    quando = dt.datetime(2026, 12, 24, 22, tzinfo=dt.UTC)
    su, muro, tetto, buone = (np.array(x, bool) for x in ([1, 1], [0, 1], [1, 0], [1, 1]))
    s = research_visits.Over(0, np.array([40.0, 41.0]), su, muro, tetto, buone, quando)
    c = research_rounds.candidate(r, s, vetri, giri, "supernova")
    assert (c.panel, c.panel_count, c.stars, c.closes, c.transit) == (0, 1, (), False, quando)
    assert (c.up is su, c.walled is muro, c.roofed is tetto, c.alt is s.alt) == (True,) * 4
    assert research_rounds.fits(s, giri)  # due caselle da cinque minuti
    lunghi = research_rounds.Rounds(("V",), (60.0,), 100.0, 10 * MIN, False)
    assert not research_rounds.fits(s, lunghi)


def test_the_classified_come_before_those_that_may_not_be_supernovae(db):
    _, key = _setup(db, *RUOTA)
    vicino, lontano = {"Max Mag Date": "2026/12/16"}, {"Max Mag Date": "2026/11/26"}
    _elenco(
        db, _riga("AT2026aa", Type="unk", **vicino, **{"Latest Mag": "12.0"}),
        _riga("2026ab", **lontano, **{"Latest Mag": "14.0"}),
    )  # fmt: skip
    assert _nomi(db, key) == ["SN 2026ab", "AT 2026aa"]


@pytest.mark.parametrize(
    "vista, massimo, attesa",
    [
        ("2026-12-24", "2026-12-24", 15.0),  # misurata oggi
        ("2026-12-26", "2026-12-24", 15.0),
        ("2026-12-14", "2026-12-14", 15.0 + 10 * 1.1 / 15),
        ("2026-12-14", "2026-11-19", 15.0 + 5 * 1.1 / 15 + 5 * 0.0098),
        ("2026-12-14", "2026-11-14", 15.0 + 10 * 0.0098),
        ("2026-12-14", "2026-07-01", 15.0 + 10 * 0.0098),
    ],
)
def test_how_faint_it_may_have_become_since_anybody_measured_it(vista, massimo, attesa):
    r = {"mag": 15.0, "seen": vista, "peak_day": massimo}
    assert research_supernovae._faded(r, GIORNO) == pytest.approx(attesa)


def test_one_that_has_faded_out_of_reach_is_not_proposed(db):
    """A 17 un 10 cm arriva sommando sedici frame; venti giorni dopo il massimo non piu'."""
    _, key = _setup(db, *RUOTA)
    fresca = {"Last Observed": "2026/12/24", "Max Mag Date": "2026/12/24", "Latest Mag": "17.0"}
    vecchia = fresca | {"Last Observed": "2026/12/04", "Max Mag Date": "2026/12/04"}
    _elenco(db, _riga("2026aa", **vecchia), _riga("2026ab", **fresca))
    assert _nomi(db, key) == ["SN 2026ab"]


@pytest.mark.parametrize(
    "altri, entra",
    [
        ("ZTF21aarerhr", False), ("GOTO26aa, ATLAS24abc", False), ("Gaia24xyz", False),
        ("ZTF25aarerhr", True), ("ZTF26aarerhr", True), ("PSP24ae", True), ("", True),
    ],
)  # fmt: skip
def test_one_seen_years_before_its_name_is_no_explosion(altri, entra):
    righe = [_riga("2026zz"), _riga("AT2026aa", Type="unk", AKA=altri)]
    assert len(supernovae.supernovae(_pagina(*righe))) == 1 + entra
    classificata = [_riga("2026zz"), _riga("2026aa", AKA=altri)]
    assert len(supernovae.supernovae(_pagina(*classificata))) == 2


def test_one_round_of_three_filters_is_not_done(db):
    """Un frame per filtro non fa una visita: servono tre giri."""
    rig, key = _setup(db, *RUOTA)
    _elenco(db, _riga())
    (b,) = night_plan.opened(db, _notte(db, key)).blocks
    meta = {"block": "supernova", "object_name": "SN 2026ahvu", "setup_id": rig, "exposure_s": 60.0}
    for k, filtro in enumerate("VBVBV"):
        assert db.execute("SELECT COUNT(*) FROM research_done").fetchone()[0] == 0
        frame = _posa(b.start + k * MIN, id=str(k), filter_name=filtro, **meta)
        announced_arrival.arrive(db, frame)
    assert db.execute("SELECT COUNT(*) FROM research_done").fetchone()[0] == 1


def test_a_type_taken_back_takes_its_nights_back(db):
    _elenco(db, _riga("2026aa"))
    _fatta(db, "SN 2026aa", "2026-12-20")
    _elenco(db, _riga("AT2026aa", Type="unk"))
    assert [r[0] for r in db.execute("SELECT name FROM research_done")] == ["AT 2026aa"]


def test_followed_first_then_near_the_maximum_then_the_brightest(db):
    _, key = _setup(db, *RUOTA)
    vicino, lontano = {"Max Mag Date": "2026/12/09"}, {"Max Mag Date": "2026/12/08"}
    _elenco(
        db, _riga("2026aa", **lontano, **{"Latest Mag": "12.0"}),
        _riga("2026ab", **vicino, **{"Latest Mag": "14.0"}),
        _riga("2026ac", **vicino, **{"Latest Mag": "13.0"}),
        _riga("2026ad", **lontano, **{"Latest Mag": "15.0"}),
    )  # fmt: skip
    _fatta(db, "SN 2026ad", "2026-12-20")
    assert _nomi(db, key) == ["SN 2026ad", "SN 2026ac", "SN 2026ab", "SN 2026aa"]
    ogni = [c.supernova.cadence_days for c in _notte(db, key).candidates]
    assert ogni == [4, 2, 2, 4]


@pytest.mark.parametrize(
    "massimo, torna",
    [("2026/12/16", "2026-12-25"), ("2026/11/26", "2026-12-27")],
)
def test_one_shot_comes_back_after_two_nights_near_the_maximum_and_four_later(db, massimo, torna):
    _, key = _setup(db, *RUOTA)
    _elenco(db, _riga(**{"Max Mag Date": massimo}))
    _fatta(db, "SN 2026ahvu", "2026-12-23")
    assert _nomi(db, key) == []
    r = _detta(db, key, "sn 2026ahvu")
    assert (r["kind"], r["name"], r["done"], r["due"], r["back"]) == (
        "supernova", "SN 2026ahvu", "2026-12-23", None, torna,
    )  # fmt: skip
    assert _nomi(db, key, torna) == ["SN 2026ahvu"]


@pytest.mark.parametrize(
    "scritto", ["2026AHVU", "SN2026ahvu", "AT 2026ahvu", "goto26ltt", "ATLAS26ncp"]
)
def test_it_is_found_by_any_of_its_names(db, scritto):
    _, key = _setup(db, *RUOTA)
    _elenco(db, _riga("2026aa", AKA=""), _riga())
    chi = db.execute("SELECT id FROM supernovae WHERE designation = '2026ahvu'").fetchone()[0]
    r = _detta(db, key, scritto)
    assert (r["kind"], r["due"], r["back"]) == ("supernova", chi, None)
    assert _detta(db, key, "-")["kind"] is None  # chi non ha altri nomi non risponde a un segno


def test_the_page_says_what_is_known_of_it(db):
    _, key = _setup(db, *RUOTA)
    _elenco(db, _riga("AT2026ahvu", Type="unk"), _riga("2026ab", **{"Host Galaxy": "none"}))
    n = _notte(db, key)
    p = research_view.page(n, night_plan.opened(db, n))
    d, c = p["supernovae"]  # la classificata prima
    b = next(b for b in p["supernova_blocks"] if b["star_id"] == c["star_id"])
    comune = {
        "kind": "supernova", "name": "AT 2026ahvu", "type": None, "host": "NGC 1433", "mag": 13.4,
        "seen": "2026-12-16", "peak_mag": 11.9, "peak_day": "2026-11-26", "bands": ["V", "B"],
        "cadence_days": 4, "last": None, "url": "https://www.wis-tns.org/object/2026ahvu",
    }  # fmt: skip
    for x in (c, b):
        assert {k: x[k] for k in comune} == comune
    assert (d["type"], d["host"]) == ("Ia", None)
    assert (c["planned"], c["room"], p["supernova_gap"]) == (True, False, None)
    assert (b["filter"], b["exposure_from"], b["exposure_most_s"]) == ("V, B", "start", 100)
    assert b["frames"] == 10


def test_the_plan_takes_five_new_ones_and_the_hours_a_minimum_leaves(db):
    _, key = _setup(db, *RUOTA)
    _stella(db, "RZ Cas", MEZZANOTTE, dove=(300.0, 80.0))
    _elenco(db, *(_riga(f"2026a{k}") for k in "bcdefgh"))
    n = _notte(db, key)
    assert len(n.offered) == 8 and len(n.automatic) == 6
    assert sorted({b.kind for b in n.fill(n.automatic, [])}) == ["minimo", "supernova"]


def test_one_classified_after_the_plan_was_read_is_done_by_its_name_of_now(db):
    rig, key = _setup(db, *RUOTA)
    _elenco(db, _riga("AT2026ahvu", Type="unk"))
    (b,) = night_plan.opened(db, _notte(db, key)).blocks
    _elenco(db, _riga())  # classificata: il plugin ha ancora il piano col nome di prima
    for nome in ("AT 2026ahvu", "AT 2026zz"):  # la seconda l'elenco non la segue piu'
        meta = {"block": "supernova", "object_name": nome, "setup_id": rig, "exposure_s": 60.0}
        for k in range(5):  # i frame dopo il terzo non la scrivono di nuovo
            announced_arrival.arrive(db, _posa(b.start + k * MIN, id=f"{nome}{k}", **meta))
    fatte = [tuple(r) for r in db.execute("SELECT name, event_at FROM research_done ORDER BY name")]
    assert fatte == [("AT 2026zz", iso_z(b.start)), ("SN 2026ahvu", iso_z(b.start))]
    domani = (dt.date.fromisoformat(GIORNO) + dt.timedelta(days=1)).isoformat()
    assert _nomi(db, key, domani) == []


def test_three_frames_make_it_done_and_a_saved_one_no_longer_due_is_counted(db):
    rig, key = _setup(db, *RUOTA)
    _elenco(db, _riga())
    n = _notte(db, key)
    piano = night_plan.opened(db, n)
    (b,) = piano.blocks
    meta = {"block": "supernova", "object_name": "SN 2026ahvu", "setup_id": rig, "exposure_s": 60.0}
    for k in range(3):
        assert db.execute("SELECT COUNT(*) FROM research_done").fetchone()[0] == 0
        announced_arrival.arrive(db, _posa(b.start + k * MIN, id=str(k), **meta))
    assert db.execute("SELECT name FROM research_done").fetchone()[0] == "SN 2026ahvu"
    _fatta(db, "SN 2026ahvu", "2026-12-23")
    dopo = _notte(db, key)
    p = research_view.page(dopo, piano)
    assert (p["supernovae_dropped"], p["campaigns_dropped"], p["dropped"]) == (1, 0, 0)
    _, tolti = night_plan.live(dopo, piano)
    detto = "Blocchi tolti: 1, supernove che non sono piu' da riprendere."
    assert detto in research_words.warnings(dopo, [], tolti)
    assert not any("evento" in x for x in research_words.warnings(dopo, [], tolti))
    pieni = dict.fromkeys(("visit_gap", "campaign_gap", "moving_gap"))  # nessuno manca di niente
    detti = research_words.warnings(replace(dopo, **pieni), [], tolti)
    assert [x for x in detti if x.startswith("Blocchi")] == [detto]
    senza = replace(dopo, supernova_gap=events.Gap.NO_LIST, **pieni)
    assert not any("tolti" in x for x in research_words.warnings(senza, [], tolti))


def test_the_words_for_the_supernovae(db):
    _, key = _setup(db, *RUOTA)

    def dice():
        return research_words._no_supernova(_notte(db, key))

    assert dice() == ["Manca l'elenco delle supernove: scaricalo in AstroLog, Ricerca."]
    _elenco(db, _riga(**{"Latest Mag": "21.0"}))
    assert dice() == ["Niente supernove: stanotte nessuna e' alla portata di questo setup."]
    _elenco(db, _riga())
    assert dice() == []


def test_the_page_adds_one_and_the_plugin_gets_a_row_a_filter(client_vuoto, db, monkeypatch):
    for modulo in ("api", "spine"):
        monkeypatch.setattr(f"astrolog.{modulo}.night_plan.now_iso", lambda: iso_z(ORA))
    rig, _ = _setup(db, *RUOTA)
    _elenco(db, _riga())

    def chiedi(**altro):
        r = client_vuoto.post(RICERCA, json={"setup_id": rig, "night_id": GIORNO, **altro})
        assert r.status_code == 200, r.text
        return r.json()

    (b,) = chiedi()["supernova_blocks"]
    p = chiedi(action="remove", block_id=b["id"])
    assert (p["supernova_blocks"], p["supernovae"][0]["room"]) == ([], True)
    chi = p["supernovae"][0]["star_id"]
    assert chiedi(action="add", kind="supernova", star_id=chi)["supernova_blocks"] != []
    casa = {"lat": 45.5455, "lon": 11.5354}
    domanda = {"setup_id": rig, "notte": "ricerca", "night_id": GIORNO, "nina": casa}
    domanda |= {"tipi": ["supernova"]}
    (mio,) = client_vuoto.post(PIANO, json=domanda).json()["blocchi"]
    assert (mio["tipo"], mio["nome"], mio["guida"], mio["flip"]) == (
        "supernova", "SN 2026ahvu", False, False,
    )  # fmt: skip
    assert [r["filtro"] for r in mio["fasce"][0]["righe"]] == ["V", "B"]
