"""NEO e comete nelle due risposte (passo 44.6.8): la pagina Ricerca e il piano per N.I.N.A.
(notte-col-plugin.md par. 4 e 6, blocchi `neo` e `cometa`)."""

import datetime as dt
import json
from dataclasses import replace

import pytest

from astrolog.clock import iso_z
from astrolog.db.connect import connect
from astrolog.spine import (
    announced_arrival,
    night_answer,
    night_plan,
    research_view,
    research_words,
)
from astrolog.spine import research_events as minima
from astrolog.spine import research_moving as moving
from group_bench import luogo
from night_bench import setup
from test_api_night_plan import PIANO
from test_research_blocks import MIN, ORA, _insieme, _notte, _oggetto, _percorso
from test_research_events import CIRCOMPOLARE, GIORNO, MEZZANOTTE, _setup
from test_research_tonight import _posa

RICERCA = "/api/v1/research/tonight"


@pytest.fixture
def db(db_path):
    c = connect(db_path)
    luogo(c)
    yield c
    c.close()


@pytest.fixture
def client(client_vuoto, monkeypatch):
    """L'app nel pomeriggio della notte del 24."""

    for modulo in ("api", "spine"):
        monkeypatch.setattr(f"astrolog.{modulo}.night_plan.now_iso", lambda: "2026-12-24T16:00:00Z")
    return client_vuoto


def _vista(n, blocchi=None):
    blocchi = n.fill(n.offered, []) if blocchi is None else blocchi
    return research_view.page(n, night_plan.Saved(tuple(blocchi), None, "", ""))


def test_the_page_keeps_the_two_kinds_apart(db):
    n = _notte(db, _insieme(db))
    p = _vista(n)
    assert [b["name"] for b in p["blocks"]] == ["RZ Cas"]
    assert sorted((b["kind"], b["name"]) for b in p["moving_blocks"]) == [
        ("cometa", "29P"), ("neo", "2026 AB1"),
    ]  # fmt: skip
    assert [r["name"] for r in p["proposals"]] == ["RZ Cas"]
    assert [(r["name"], r["planned"]) for r in p["moving"]] == [("2026 AB1", True), ("29P", True)]
    assert (p["gap"], p["moving_gap"], p["dropped"], p["moving_dropped"]) == (None, None, 0, 0)


def test_a_planned_object_says_all_of_itself(db):
    _, key = _setup(db)
    _oggetto(db, moto=10.0, incerto=4.0, wanted=1, source="neocp")
    n = _notte(db, key)
    (b,) = _vista(n)["moving_blocks"]
    chi = {
        "kind": "neo", "target_id": n.candidates[0].project_id, "name": "2026 AB1",
        "title": "2026 AB1", "source": "neocp", "magnitude": 16, "rate_arcsec_min": 10,
        "sigma_arcsec": 4, "wanted": True, "exposure_most_s": 33,
    }  # fmt: skip
    assert {k: b[k] for k in chi} == chi
    assert (b["filter"], b["exposure_s"], b["exposure_from"]) == ("L", 33, "start")
    assert b["frames"] == int(3600 // (33 + 45 / 5))  # un dither ogni cinque frame
    assert (b["altitude"][0]["at"], b["altitude"][-1]["at"]) == (b["start"], b["end"])
    inizio, fine = (dt.datetime.fromisoformat(b[k]) for k in ("start", "end"))
    assert fine - inizio == ORA


def test_an_exposure_from_measured_frames_says_so(db, monkeypatch):
    _, key = _setup(db)
    _oggetto(db)
    portata = moving.Reach(full_s=1.0, snr_1s=1e8, fwhm_px=3.0)
    monkeypatch.setattr(moving.research_exposure, "reach", lambda *a: portata)
    (b,) = _vista(_notte(db, key))["moving_blocks"]
    assert b["exposure_from"] == "frames"


def test_a_proposal_says_whether_there_is_still_room(db):
    n = _notte(db, _insieme(db))
    (riga,) = [r for r in _vista(n, [])["moving"] if r["kind"] == "neo"]
    assert (riga["planned"], riga["room"], riga["length_min"]) == (False, True, 60)
    a, z = n.sky.at(0), n.sky.at(len(n.sky.instants) - 1)
    tutta = night_plan.Block("minimo.x", "minimo", 1, n.candidates[0].panel, a, z)
    pieno = [research_view.Planned(tutta, n.candidates[0], [])]
    neo = next(c for c in n.candidates if c.kind == "neo")
    assert research_view._moving(n, neo, pieno)["room"] is False


def test_the_dropped_are_counted_by_kind(db):
    n = _notte(db, _insieme(db))
    evento = n.candidates[0].event
    sparito = night_plan.Block("neo.9", "neo", 9, 0, evento.start, evento.start + ORA)
    altro = night_plan.Block("minimo.9.1", "minimo", 9, 1, evento.start, evento.end)
    p = _vista(n, [sparito, altro, replace(altro, id="y", project_id=8)])
    assert (p["dropped"], p["moving_dropped"]) == (2, 1)


def test_the_plugin_reads_where_and_how_far_it_may_trail(db):
    n = _notte(db, _insieme(db))
    saved = night_plan.Saved(tuple(n.fill(n.offered, [])), None, "ora", None)
    piano = night_answer.plugin(n, saved, [], None, False)
    per_tipo = {b["tipo"]: b for b in piano["blocchi"]}
    neo, minimo = per_tipo["neo"], per_tipo["minimo"]
    assert (neo["nome"], neo["progetto_id"]) == ("2026 AB1", None)
    assert (neo["guida"], neo["flip"]) == (True, False)
    assert (neo["sorgente"], neo["strisciata_max_px"]) == ("mpc", 4)
    assert (neo["ra_deg"], neo["dec_deg"]) == (pytest.approx(300), pytest.approx(80))
    ((riga,),) = [f["righe"] for f in neo["fasce"]]
    assert (riga["posa_s"], riga["binning"], riga["pose_per_giro"]) == (60, 1, 5)
    assert neo["dither"] is True
    assert not {"sorgente", "strisciata_max_px"} & set(minimo)


@pytest.mark.parametrize(
    "tipi, resta",
    [
        (["neo"], ["neo"]),
        (["cometa", "neo"], ["cometa", "neo"]),
        (["minimo"], ["minimo"]),
        (None, ["cometa", "minimo", "neo"]),
    ],
)
def test_the_plugin_gets_only_the_kinds_it_can_shoot(db, tipi, resta):
    n = _notte(db, _insieme(db))
    saved = night_plan.Saved(tuple(n.fill(n.offered, [])), None, "ora", None)
    note = []
    altra, piano = research_words.asked(n, saved, tipi, note)
    assert (sorted(b.kind for b in piano.blocks), note) == (resta, [])
    assert (altra.gap == minima.Gap.NOT_ASKED) is (tipi is not None and "minimo" not in tipi)
    assert (altra.moving_gap == moving.Gap.NOT_ASKED) is (tipi == ["minimo"])


def test_the_words_for_who_lacks_what(db):
    n = replace(
        _notte(db, _insieme(db)),
        transit_gap=minima.Gap.NOT_ASKED,
        visit_gap=minima.Gap.NOT_ASKED,
        campaign_gap=minima.Gap.NOT_ASKED,
        supernova_gap=minima.Gap.NOT_ASKED,
    )

    def dice(**campi):
        return research_words._no_moving(replace(n, **campi))

    assert dice() == []
    assert dice(moving_gap=moving.Gap.NOT_ASKED) == []
    assert dice(moving_gap=moving.Gap.NO_LIST) == [
        "Mancano NEO e comete: scaricali in AstroLog, Ricerca."
    ]
    assert dice(moving_gap=moving.Gap.NO_FILTER) == [
        "Niente NEO ne' comete: serve un filtro V, L, G o R nella ruota del setup."
    ]
    assert dice(moving_gap=moving.Gap.NO_FIELD) == [
        "Niente NEO ne' comete: mancano focale o camera del setup in Attrezzatura."
    ]
    assert dice(candidates=n.candidates[:1]) == [
        "Niente NEO ne' comete: stanotte nessuno e' alla portata del setup."
    ]
    perso = [night_plan.Block("neo.9", "neo", 9, 0, MEZZANOTTE, MEZZANOTTE + ORA)]
    persi = [*perso, *(minima.block_of(n.candidates[0]) for _ in range(2))]
    assert research_words.warnings(n, [], persi)[0].startswith("Blocchi tolti: 2, l'evento")
    assert research_words.warnings(n, [], perso) == [
        "Blocchi tolti: 1, NEO o comete che a quell'ora non si riprendono piu'."
    ]


def test_the_page_drags_adds_and_sets_the_exposure(client, db):
    rig, _ = _setup(db)
    _oggetto(db, moto=10.0)
    db.commit()

    def chiedi(**altro):
        r = client.post(RICERCA, json={"setup_id": rig, "night_id": GIORNO, **altro})
        return r.json() if r.status_code == 200 else r.json()["detail"]["code"]

    (b,) = chiedi()["moving_blocks"]
    dopo = (dt.datetime.fromisoformat(b["start"]) + 2 * ORA).isoformat()
    (mosso,) = chiedi(action="put", block_id=b["id"], start=dopo)["moving_blocks"]
    assert dt.datetime.fromisoformat(mosso["start"]) == dt.datetime.fromisoformat(dopo)
    (corto,) = chiedi(action="exposure", block_id=mosso["id"], exposure_s=20)["moving_blocks"]
    assert (corto["exposure_s"], corto["exposure_from"]) == (20, "hand")
    assert chiedi(action="exposure", block_id=mosso["id"], exposure_s=34) == "bad_exposure"
    assert chiedi(action="remove", block_id=mosso["id"])["moving_blocks"] == []
    di_nuovo = {"action": "add", "kind": "neo", "target_id": b["target_id"]}
    assert len(chiedi(**di_nuovo)["moving_blocks"]) == 1
    assert chiedi(**di_nuovo) == "in_plan"
    assert chiedi(action="add", star_id=b["target_id"]) == "candidate_not_found"


def test_the_plugin_s_route_sends_them(client, db):
    rig, _ = _setup(db)
    _oggetto(db, "29P", kind="cometa", dove=CIRCOMPOLARE)
    db.commit()
    casa = {"lat": 45.5455, "lon": 11.5354}
    chiesta = {"setup_id": rig, "notte": "ricerca", "night_id": GIORNO, "nina": casa}
    piano = client.post(PIANO, json={**chiesta, "tipi": ["cometa"]}).json()
    (b,) = piano["blocchi"]
    assert (b["tipo"], b["nome"], b["sorgente"]) == ("cometa", "29P", "mpc")
    assert not any("NEO" in a for a in piano["avvisi"])
    assert client.post(PIANO, json={**chiesta, "tipi": ["minimo"]}).json()["blocchi"] == []


# ---------------------------------------------------------------- gia' ripresi


def _serie(db, rig, inizio, *, uno_su=1, minuti=60, posa=5, nome="29P", kind="cometa"):
    """Il plugin annuncia pose da cinque minuti, una dietro l'altra."""
    for k in range(0, minuti, posa * uno_su):
        campi = {"setup_id": rig, "block": kind, "object_name": nome, "exposure_s": posa * 60.0}
        assert announced_arrival.arrive(
            db, _posa(inizio + k * MIN, id=f"{rig}{inizio}{k}", **campi)
        )


def _veloce(moto):
    return json.dumps(_percorso(CIRCOMPOLARE, moto=moto))


def _ripresi(db):
    return [tuple(r) for r in db.execute("SELECT kind, name, night_date FROM research_done")]


@pytest.fixture
def cometa(db):
    """Una cometa nel piano aperto e salvato: setup, chiave, blocco di un'ora."""
    rig, key = _setup(db)
    _oggetto(db, "29P", kind="cometa")
    (b,) = night_plan.opened(db, _notte(db, key)).blocks
    assert b.end - b.start == ORA
    return rig, key, b


def test_an_object_shot_well_goes_to_the_bottom_with_its_night(db, cometa):
    rig, key, b = cometa
    _oggetto(db, "433", wanted=0)
    _serie(db, rig, b.start)
    assert _ripresi(db) == [("cometa", "29P", GIORNO)]
    (quando,) = db.execute("SELECT event_at FROM research_done").fetchone()
    assert quando == iso_z(b.start)
    p = _vista(_notte(db, key), [])
    assert [(r["name"], r["done"]) for r in p["moving"]] == [("433", None), ("29P", GIORNO)]


def test_one_shot_on_a_single_night_is_wanted_on_a_second(db):
    """L'MPC vuole due notti vicine; la stessa notte pero' e' gia' fatto."""
    _, key = _setup(db)
    for nome, sera in (("29P", "2026-12-20"), ("433", GIORNO)):
        _oggetto(db, nome)
        db.execute("INSERT INTO research_done VALUES ('neo', ?, 'x', ?)", (nome, sera))
    _oggetto(db, "2026 AB1")
    assert [c.name for c in _notte(db, key).candidates] == ["29P", "2026 AB1", "433"]


def test_among_those_already_shot_the_oldest_comes_first(db):
    _, key = _setup(db)
    for nome, sera in (("29P", "2026-12-20"), ("433", "2026-12-10")):
        _oggetto(db, nome, wanted=1)
        for k, notte in enumerate(("2026-12-01", sera)):
            db.execute("INSERT INTO research_done VALUES ('neo', ?, ?, ?)", (nome, str(k), notte))
    _oggetto(db, "2026 AB1")
    assert [c.name for c in _notte(db, key).candidates] == ["2026 AB1", "433", "29P"]


@pytest.mark.parametrize(
    "come, fatta",
    [
        ({"minuti": 55}, True),  # nove decimi dell'ora bastano
        ({"minuti": 54, "posa": 18}, True),  # tre pose: nove decimi esatti
        ({"minuti": 50}, False),
        ({"posa": 30}, False),  # due pose non sono tre posizioni
        ({"uno_su": 3}, False),  # un buco oltre un decimo
        ({"nome": "433"}, False),  # un altro oggetto, senza blocco nel piano
        ({"kind": "neo"}, False),
        ({"kind": "oggetto"}, False),
    ],
)
def test_half_a_series_leaves_the_object_where_it_was(db, cometa, come, fatta):
    rig, _, b = cometa
    _serie(db, rig, b.start, **come)
    assert bool(_ripresi(db)) is fatta


def test_the_hour_may_be_another_and_the_setup_unsaid(db, cometa):
    """N.I.N.A. puo' partire tardi, e il plugin non dire il setup."""
    _, _, b = cometa
    _serie(db, None, b.start + 2 * ORA)
    assert _ripresi(db) == [("cometa", "29P", GIORNO)]


def test_the_block_given_to_the_plugin_counts_not_the_longer_one_saved(db, cometa):
    """Un moto riscaricato accorcia il blocco: il plugin riceve quello corto e lo fa intero."""
    rig, key, b = cometa
    db.execute("UPDATE moving_targets SET path_json = ?", (_veloce(50.0),))
    n = _notte(db, key)
    dato = night_plan.live(n, night_plan.for_plugin(db, n))[0]
    assert [x.end - x.start for x in dato] == [40 * MIN]
    _serie(db, rig, b.start, minuti=30)
    assert _ripresi(db) == []
    _serie(db, rig, b.start + 30 * MIN, minuti=10)
    assert _ripresi(db) == [("cometa", "29P", GIORNO)]


def test_a_block_shortened_for_the_plugin_keeps_the_undo(db, cometa):
    _, key, _ = cometa
    n = _notte(db, key)
    night_plan.act(db, n, night_plan.Action.REDO, night_plan.Ask())
    prima = night_plan.load(db, n.key)
    assert prima.before
    db.execute("UPDATE moving_targets SET path_json = ?", (_veloce(50.0),))
    dopo = night_plan.for_plugin(db, _notte(db, key))
    assert (dopo.blocks != prima.blocks, dopo.before) == (True, prima.before)


def test_the_plugin_s_ask_keeps_what_tonight_does_not_shorten(db, cometa):
    """Un oggetto sparito da un elenco resta salvato, e una richiesta sola non e' una modifica."""
    _, key, _ = cometa
    n = _notte(db, key)
    prima = night_plan.load(db, n.key)
    dopo = night_plan.for_plugin(db, n)
    assert (dopo.blocks, dopo.changed_at) == (prima.blocks, prima.changed_at)
    assert night_plan.for_plugin(db, replace(n, candidates=())).blocks == prima.blocks


def test_the_plan_of_another_setup_or_night_does_not_count(db, cometa):
    rig, _, b = cometa
    _serie(db, rig + 100, b.start)
    db.execute("DELETE FROM research_done")  # un setup che non c'e' piu' puo' essere chiunque
    altro, _ = setup(db, ottica="RedCat 51", camera="ASI294MM Pro")
    _serie(db, altro, b.start)
    assert _ripresi(db) == []
    db.execute("UPDATE night_plans SET night_date = '2026-12-30'")
    _serie(db, rig, b.start)
    assert _ripresi(db) == []
