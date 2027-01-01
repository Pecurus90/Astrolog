"""La Ricerca a schermo (passo 44.6.3, ricerca.md «Stanotte»): il piano della pagina, «gia' fatta»
dai frame annunciati, la stella cercata per nome, la posa per la notte, i due piani insieme."""

import datetime as dt
from dataclasses import fields, replace

import pytest

from astrolog.clock import iso_z
from astrolog.db.connect import connect
from astrolog.spine import (
    announced_arrival,
    night_plan,
    night_setup,
    research_done,
    research_search,
    research_view,
    rig_wheel,
    rigs,
)
from astrolog.spine import research_events as minima
from astrolog.spine.announced_frames import Shot
from astrolog.spine.gear_create import create_filter
from group_bench import luogo
from night_bench import M42, nella_ruota, progetto, riga, setup
from test_api_night_plan import ADESSO, PAGINA, PIANO
from test_research_events import (
    CIRCOMPOLARE,
    DEC,
    GIORNO,
    MEZZANOTTE,
    RA,
    TEMPI,
    _minimo,
    _notte,
    _setup,
    _stella,
    _tre,
)

RICERCA = "/api/v1/research/tonight"
CERCA = "/api/v1/research/binaries/search"
POSE = "/api/v1/stanotte/pose"
MIN = dt.timedelta(minutes=1)


@pytest.fixture
def db(db_path):
    c = connect(db_path)
    luogo(c)
    yield c
    c.close()


@pytest.fixture
def app(client_vuoto, db, monkeypatch):
    """L'app nel pomeriggio del 12, con un setup L e una stella col minimo a mezzanotte."""
    monkeypatch.setattr("astrolog.api.night_plan.now_iso", lambda: ADESSO)
    monkeypatch.setattr("astrolog.spine.night_plan.now_iso", lambda: ADESSO)
    for nome, banda in (("L", "L"), ("Ha", "HA")):
        create_filter(db, nome, banda, "ora")
    rig, key = setup(db)
    night_setup.write(db, key, TEMPI)
    db.execute(
        "INSERT INTO rig_parts(rig_id, kind, position, piece_id, frames)"
        " SELECT ?, 'filter', 0, id, 0 FROM filters WHERE name = 'L'",
        (rig,),
    )
    return client_vuoto, db, rig, key


def _apri(client, **altro):
    r = client.post(RICERCA, json=altro)
    assert r.status_code == 200, r.text
    return r.json()


def _posa(inizio, **altro):
    """Una posa di due ore della stella A, come la annuncia il plugin: copre da sola un minimo."""
    campi = dict.fromkeys(f.name for f in fields(Shot)) | {
        "id": "u",
        "setup_id": 1,
        "night_date": GIORNO,
        "block": "minimo",
        "object_name": "A",
        "filter_key": "l",
        "exposure_s": 7200.0,
        "start_utc": iso_z(inizio),
        "arrived_at": "ora",
    }
    return Shot(**campi | altro)


def _annuncia(client, rig, inizio, fine):
    """Il plugin manda le pose di RZ Cas, una dietro l'altra da cinque minuti."""
    t = inizio
    while t < fine:
        corpo = {
            "id": f"{rig}-{t:%H%M}",
            "setup_id": rig,
            "night_id": "2026-12-12",
            "blocco": "minimo",
            "oggetto": "RZ Cas",
            "posa_s": 300,
            "inizio_utc": iso_z(t),
        }
        assert client.post(POSE, json=corpo).status_code == 200
        t += 5 * MIN


# ---------------------------------------------------------------- il piano della pagina


def test_the_page_opens_the_automatic_plan_and_says_each_series(app):
    client, db, rig, _ = app
    _minimo(db)
    p = _apri(client)
    assert (p["setup_id"], p["gap"], p["has_dark"], p["can_compose"]) == (rig, None, True, True)
    (b,) = p["blocks"]
    assert (b["name"], b["exposure_s"], b["exposure_from"]) == ("RZ Cas", 60, "start")
    assert (b["filter"], b["flip"], b["error_min"]) == ("L", None, 0)
    inizio, minimo, fine = (dt.datetime.fromisoformat(b[k]) for k in ("start", "minimum", "end"))
    assert inizio < minimo < fine
    assert b["frames"] == (fine - inizio) // MIN  # 60 s, niente dither ne' scaricamento scritto
    assert (b["altitude"][0]["at"], b["altitude"][-1]["at"]) == (b["start"], b["end"])
    (r,) = p["proposals"]
    assert (r["name"], r["planned"], r["clash"], r["last_year"]) == ("RZ Cas", True, None, 2008)
    assert (r["mag_max"], r["mag_min"], r["minimum"]) == (10, 11, b["minimum"])
    assert client.post(RICERCA, json={}).json()["blocks"] == [b]  # salvato: si rilegge uguale


def test_a_proposal_says_who_keeps_it_out_and_whether_they_touch(db):
    n = _notte(db, _tre(db))
    a, b, c = n.candidates
    dentro = night_plan.Saved((minima.block_of(a), minima.block_of(c)), None, "ora", None)
    righe = {r["name"]: r for r in research_view.page(n, dentro)["proposals"]}
    assert [righe[k]["planned"] for k in "ABC"] == [True, False, True]
    assert righe["B"]["clash"] == {"name": "A", "overlap": True}
    # si toccano appena, ma manca il cambio
    accanto = replace(b.event, start=a.event.end, end=a.event.end + 60 * MIN)
    vicino = replace(b, event=accanto)
    trovato = minima.clash(vicino, [minima.block_of(a)], n.timing.change_s)
    assert trovato == (minima.block_of(a), False)
    assert minima.clash(vicino, [minima.block_of(a)], 0) is None


def test_a_series_says_its_error_in_minutes_and_whose_exposure_it_has(db):
    n = _notte(db, _tre(db))
    a, *altri = n.candidates
    dai_frame = replace(a, event=replace(a.event, computed=True, error=4 * MIN))
    n = replace(n, candidates=(dai_frame, *altri))
    piano = night_plan.Saved((minima.block_of(a), minima.block_of(altri[1])), None, "ora", None)
    prima, seconda = research_view.page(n, piano)["blocks"]
    assert (prima["error_min"], prima["exposure_from"]) == (4, "frames")
    assert (seconda["error_min"], seconda["exposure_from"]) == (0, "start")


def test_the_exposure_goes_from_one_second_to_half_an_hour_edges_in(db):
    n = _notte(db, _tre(db))
    a = n.candidates[0]
    blocco = minima.block_of(a)

    def chiedi(notte, s):
        ask = night_plan.Ask(block_id=blocco.id, exposure_s=s)
        return night_plan._exposure(notte, [blocco], ask)[0].exposure_s

    assert [chiedi(n, s) for s in (1, 1800, None)] == [1, 1800, None]
    fissa = replace(n, candidates=(replace(a, event=None),))  # un oggetto senza evento non ne ha
    for notte, s in ((n, 0.9), (n, 1800.1), (fissa, 30)):
        with pytest.raises(night_plan.PlanError, match="bad_exposure"):
            chiedi(notte, s)


def test_only_the_star_added_is_marked_as_the_user_s(db):
    n = _notte(db, _tre(db))
    a, b, c = n.candidates
    ask = night_plan.Ask(project_id=c.project_id, panel=c.panel)
    assert [x.by_hand for x in night_plan._add(n, [minima.block_of(a)], ask)] == [False, True]
    ask = night_plan.Ask(project_id=b.project_id, panel=b.panel)
    with pytest.raises(night_plan.PlanError) as detto:
        night_plan._add(n, [minima.block_of(a)], ask)
    assert detto.value.code == "no_room"


def test_the_page_adds_takes_out_and_never_moves(app):
    client, db, _, _ = app
    _minimo(db)
    (b,) = _apri(client)["blocks"]
    assert _apri(client, action="remove", block_id=b["id"])["blocks"] == []
    messo = _apri(client, action="add", star_id=b["star_id"], cycle=b["cycle"])
    assert messo["blocks"] == [b]
    for chiesta, codice in (
        ({"action": "add", "star_id": b["star_id"], "cycle": b["cycle"]}, "in_plan"),
        ({"action": "put", "block_id": b["id"]}, "fixed_hour"),
        ({"action": "remove", "block_id": "boh"}, "block_not_found"),
        ({"action": "add", "star_id": 999}, "candidate_not_found"),
    ):
        r = client.post(RICERCA, json=chiesta)
        assert (r.status_code, r.json()["detail"]["code"]) == (422, codice)


def test_the_exposure_of_a_night_is_the_user_s_until_it_goes_back(app):
    client, db, rig, _ = app
    _minimo(db)
    (b,) = _apri(client)["blocks"]
    mia = {"action": "exposure", "block_id": b["id"]}
    (c,) = _apri(client, **mia, exposure_s=30)["blocks"]
    assert (c["exposure_s"], c["exposure_from"], c["frames"]) == (30, "hand", 2 * b["frames"])
    chiesta = {"setup_id": rig, "notte": "ricerca"}
    piano = client.post(PIANO, json=chiesta).json()
    assert piano["blocchi"][0]["fasce"][0]["righe"][0]["posa_s"] == 30
    assert not any("non calcolata" in a for a in piano["avvisi"])  # l'ha scritta l'utente
    for s in (0.5, 1801):
        r = client.post(RICERCA, json={**mia, "exposure_s": s})
        assert (r.status_code, r.json()["detail"]["code"]) == (422, "bad_exposure")
    for s in (60, None):  # quella calcolata, o niente: torna di partenza
        _apri(client, **mia, exposure_s=30)
        assert _apri(client, **mia, exposure_s=s)["blocks"] == [b]
    _apri(client, **mia, exposure_s=30)
    assert _apri(client, action="complete")["blocks"][0]["exposure_s"] == 30
    assert _apri(client, action="redo")["blocks"] == [b]


def test_both_pages_say_when_the_night_has_the_other_plan_too(app):
    client, db, rig, key = app
    riga(db, progetto(db, key, M42, slug="m-42"), "l", 5)
    _minimo(db)
    foto = {"setup_id": rig, "action": "open"}
    assert client.post(PAGINA, json=foto).json()["other_site_id"] is None
    p = _apri(client)
    assert p["other_site_id"] == p["site_id"] and p["blocks"]
    assert client.post(PAGINA, json=foto).json()["other_site_id"] == p["site_id"]
    domani = {**foto, "night_id": "2026-12-13"}
    assert client.post(PAGINA, json=domani).json()["other_site_id"] is None
    # la Ricerca spenta non si nomina nel Piano della notte
    client.patch("/api/v1/settings", json={"values": {"research_on": 0}})
    assert client.post(PAGINA, json=foto).json()["other_site_id"] is None
    client.patch("/api/v1/settings", json={"values": {"research_on": 1}})
    (b,) = p["blocks"]
    _apri(client, action="remove", block_id=b["id"])  # un piano svuotato non e' un piano
    assert client.post(PAGINA, json=foto).json()["other_site_id"] is None


def test_the_other_plan_on_another_site_is_named_by_its_site_this_one_first(app):
    client, db, rig, key = app
    riga(db, progetto(db, key, M42, slug="m-42"), "l", 5)
    _minimo(db)
    foto = {"setup_id": rig, "action": "open"}
    lontani = [luogo(db, (n, 41.9, 12.5, "Europe/Rome"), casa=False) for n in ("Uno", "Due")]
    for s in reversed(lontani):
        assert _apri(client, site_id=s)["blocks"]
    assert client.post(PAGINA, json=foto).json()["other_site_id"] == lontani[0]
    casa = _apri(client)["site_id"]
    assert client.post(PAGINA, json=foto).json()["other_site_id"] == casa
    vista = client.post(PAGINA, json={**foto, "site_id": lontani[1]}).json()
    assert vista["other_site_id"] == lontani[1]


def test_without_a_setup_the_page_has_the_night_and_saves_nothing(client_vuoto, db):
    p = _apri(client_vuoto)
    assert (p["setup_id"], p["setups"], p["blocks"], p["proposals"]) == (None, [], [], [])
    assert db.execute("SELECT COUNT(*) FROM night_plans").fetchone()[0] == 0


def test_a_filter_waiting_for_the_user_is_said_apart_from_no_filter(app):
    """La V nella ruota ma da confermare: non «serve un filtro», ma «rispondi»."""
    client, db, rig, key = app
    _minimo(db)
    db.execute("DELETE FROM rig_parts WHERE kind = 'filter'")
    rig_wheel.from_nina(db, key, ["Ha", "Boh"], "ora")
    p = _apri(client)
    assert (p["gap"], p["to_confirm"]) == ("waiting", [{"position": 2, "name": "Boh"}])
    avvisi = client.post(PIANO, json={"setup_id": rig, "notte": "ricerca"}).json()["avvisi"]
    assert any("un posto da confermare in Attrezzatura" in a for a in avvisi)
    rig_wheel.from_nina(db, key, ["Ha"], "ora")
    p = _apri(client)
    assert (p["gap"], p["to_confirm"]) == ("no_filter", [])


# ---------------------------------------------------------------- il blocco salvato


def test_a_saved_block_is_found_again_when_the_list_counts_from_another_minimum(db):
    """Elenco nuovo, M0 di dieci cicli dopo: stessa stella, stessa ora, altro numero di ciclo."""
    key = _tre(db)
    prima = night_plan.opened(db, _notte(db, key))
    messi = [replace(b, exposure_s=20.0) for b in prima.blocks]
    db.execute("UPDATE periodic_stars SET t0_jd = t0_jd + 10 * period_d")
    n = _notte(db, key)
    assert {b.panel for b in messi}.isdisjoint({c.panel for c in n.candidates})
    tenuti, tolti = night_plan.live(n, replace(prima, blocks=tuple(messi)))
    assert ([n.candidate(b).name for b in tenuti], tolti) == (["A", "C"], [])
    assert {b.exposure_s for b in tenuti} == {20.0}
    # e la pagina lo toglie col nome che vede
    dopo = night_plan.act(db, n, night_plan.Action.REMOVE, night_plan.Ask(block_id=tenuti[0].id))
    assert [n.candidate(b).name for b in dopo.blocks] == ["C"]


def test_a_saved_block_never_jumps_to_another_minimum_of_the_star(db):
    n = _notte(db, _tre(db))
    a = n.candidates[0]
    altrove = replace(minima.block_of(a), start=a.event.at + 5 * MIN, end=a.event.at + 180 * MIN)
    assert minima.live(n.candidates, [altrove], 0) == ([], [altrove])


# ---------------------------------------------------------------- gia' fatta


@pytest.mark.parametrize(
    "pose, fatta",
    [
        ([(0, 100)], True),
        ([(-20, 50), (50, 130)], True),
        ([(10, 100)], True),  # un decimo in testa si perdona
        ([(11, 100)], False),
        ([(0, 90)], True),
        ([(0, 89)], False),
        ([(0, 40), (50, 100)], True),
        ([(0, 40), (51, 100)], False),
        ([(0, 60), (10, 20), (70, 100)], True),  # una posa dentro l'altra non accorcia
        ([], False),
        ([(0, 100), (130, 140)], True),  # finita la serie, una posa piu' tardi non e' un buco
    ],
)
def test_a_series_covers_its_event_without_a_hole_over_a_tenth(pose, fatta):
    def t(m):
        return MEZZANOTTE + m * MIN

    assert research_done.covered((t(0), t(100)), [(t(a), t(z)) for a, z in pose]) is fatta


def test_a_series_shot_whole_takes_its_star_out_of_every_setup(app):
    client, db, rig, _ = app
    _minimo(db)
    _minimo(db, "U Cep", ora="2026-12-12T19:30:00+00:00", anno=2010)
    p = _apri(client)
    rz = next(b for b in p["blocks"] if b["name"] == "RZ Cas")
    inizio, fine = (dt.datetime.fromisoformat(rz[k]) for k in ("start", "end"))
    _annuncia(client, rig, inizio, fine)
    assert [tuple(r) for r in db.execute("SELECT kind, name, night_date FROM research_done")] == [
        ("minimo", "RZ Cas", "2026-12-12")
    ]
    p = _apri(client)
    assert [r["name"] for r in p["proposals"]] == ["U Cep"]
    assert "RZ Cas" in [b["name"] for b in p["blocks"]]  # il piano della notte non perde il fatto
    assert [b["name"] for b in _apri(client, action="redo")["blocks"]] == ["U Cep"]
    altro, _ = setup(db, ottica="Altra", camera="Altra")
    assert [r["name"] for r in _apri(client, setup_id=altro)["proposals"]] == ["U Cep"]
    # cercata per nome si puo' rifare
    r = client.get(CERCA, params={"name": "rz cas", "setup_id": rig}).json()
    assert (r["done"], r["miss"], r["tonight"]["planned"]) == ("2026-12-12", None, False)
    chiesta = {"star_id": r["tonight"]["star_id"], "cycle": r["tonight"]["cycle"]}
    assert r["tonight"]["clash"] == {"name": "U Cep", "overlap": True}
    _apri(client, action="remove", block_id=_apri(client)["blocks"][0]["id"])
    assert [b["name"] for b in _apri(client, action="add", **chiesta)["blocks"]] == ["RZ Cas"]


def test_a_star_done_leaves_the_automatic_plans_already_saved(app):
    """Chi ha aperto domani, o l'altro setup, prima della serie non la trova piu' li'; resta nel
    piano di quella notte del setup che l'ha ripresa, e dove l'ha messa l'utente."""
    client, db, rig, _ = app
    altro, _ = setup(db, ottica="Altra", camera="Altra")
    db.execute(
        "INSERT INTO rig_parts(rig_id, kind, position, piece_id, frames)"
        " SELECT ?, 'filter', 0, id, 0 FROM filters WHERE name = 'L'",
        (altro,),
    )
    _minimo(db)
    db.execute("UPDATE periodic_stars SET period_d = 1")  # un minimo ogni mezzanotte
    domani, dopo = {"night_id": "2026-12-13"}, {"night_id": "2026-12-14"}

    def nomi(setup_id=rig, **campi):
        return [b["name"] for b in _apri(client, setup_id=setup_id, **campi)["blocks"]]

    (rz,) = _apri(client, setup_id=rig)["blocks"]
    assert nomi(altro) == nomi(altro, **dopo) == nomi(**domani) == ["RZ Cas"]
    assert nomi(action="redo", **domani) == ["RZ Cas"]  # anche nel piano di prima, per Annulla
    (b,) = _apri(client, setup_id=rig, **dopo)["blocks"]
    assert nomi(action="remove", block_id=b["id"], **dopo) == []
    assert nomi(action="add", star_id=b["star_id"], cycle=b["cycle"], **dopo) == ["RZ Cas"]
    chiesta = {"setup_id": rig, "notte": "ricerca", **domani}
    assert [x["nome"] for x in client.post(PIANO, json=chiesta).json()["blocchi"]] == ["RZ Cas"]

    _annuncia(client, rig, *(dt.datetime.fromisoformat(rz[k]) for k in ("start", "end")))
    salvato = "SELECT blocks_json FROM night_plans WHERE rig_key = ? AND night_date = ?"
    righe = db.execute(salvato, (rigs.key_of(db, rig), "2026-12-13")).fetchall()
    assert [r[0] for r in righe] == ["[]"]
    assert nomi(action="revert", **domani) == []
    assert client.post(PIANO, json=chiesta).json()["blocchi"] == []
    assert nomi(altro) == nomi(altro, **dopo) == []
    assert nomi() == nomi(**dopo) == ["RZ Cas"]


def test_two_kinds_with_the_same_number_are_two_objects(db):
    """Ogni tipo conta i suoi oggetti da uno: la stella 1 e il NEO 1 non sono la stessa cosa."""
    n = _notte(db, _tre(db))
    a = n.candidates[0]
    stella = minima.block_of(a)
    neo = replace(stella, id="neo.1", kind="neo")
    assert (n.candidate(stella), n.candidate(neo)) == (a, None)
    assert minima.live(n.candidates, [neo], 0) == ([], [neo])
    for notte in (n, _notte(db, n.rig_key, "2026-12-25")):
        night_plan._save(db, notte, [stella, neo], None)
    night_plan.take_out(db, minima.MINIMUM, a.project_id, GIORNO, set())
    for giorno in (GIORNO, "2026-12-25"):
        salvato = night_plan.load(db, (n.rig_key, n.site.id, giorno, n.kind))
        assert [b.kind for b in salvato.blocks] == ["neo"]


@pytest.mark.parametrize("ripresa_da", ["suo", "ignoto"])
def test_a_night_left_alone_does_not_stop_the_ones_after(db, ripresa_da):
    key = _tre(db)
    stella = db.execute("SELECT id FROM periodic_stars WHERE name = 'A'").fetchone()[0]
    db.execute("UPDATE periodic_stars SET period_d = 1")
    stanotte, domani = _notte(db, key), _notte(db, key, "2026-12-25")

    def ha_la_stella(n):
        salvato = night_plan.load(db, n.key)
        return stella in [b.project_id for b in salvato.blocks]

    for n in (stanotte, domani):
        night_plan.opened(db, n)
        assert ha_la_stella(n)
    night_plan.take_out(db, minima.MINIMUM, stella, GIORNO, {key} if ripresa_da == "suo" else None)
    assert (ha_la_stella(stanotte), ha_la_stella(domani)) == (True, False)


def test_frames_without_a_setup_leave_that_nights_plans_alone(app):
    """Il plugin puo' non dire il setup: la serie in corso non sparisce dal suo piano."""
    client, db, _, _ = app
    _minimo(db)
    db.execute("UPDATE periodic_stars SET period_d = 1")
    domani = {"night_id": "2026-12-13"}
    (b,) = _apri(client)["blocks"]
    assert _apri(client, **domani)["blocks"]
    _annuncia(client, None, *(dt.datetime.fromisoformat(b[k]) for k in ("start", "end")))
    assert db.execute("SELECT COUNT(*) FROM research_done").fetchone()[0] == 1
    assert [x["id"] for x in _apri(client)["blocks"]] == [b["id"]]
    assert _apri(client, **domani)["blocks"] == []


def test_an_interrupted_series_leaves_the_star_where_it_was(app):
    client, db, rig, _ = app
    _minimo(db)
    (b,) = _apri(client)["blocks"]
    inizio, fine = (dt.datetime.fromisoformat(b[k]) for k in ("start", "end"))
    meta = dt.datetime.fromisoformat(b["minimum"])
    _annuncia(client, rig, inizio, meta)
    assert db.execute("SELECT COUNT(*) FROM research_done").fetchone()[0] == 0
    assert [r["name"] for r in _apri(client)["proposals"]] == ["RZ Cas"]
    # le pose in coda nel plugin arrivano dopo, in qualunque ordine: allora e' fatta
    _annuncia(client, rig, inizio, fine)
    assert _apri(client)["proposals"] == []


def test_the_eclipse_alone_makes_it_done_its_base_may_lack(db):
    """Le nuvole sulla base non tolgono il minimo: conta l'eclisse con l'errore della previsione."""
    _stella(db, "A", MEZZANOTTE, dove=CIRCOMPOLARE, eclisse_h=3)
    assert announced_arrival.arrive(db, _posa(MEZZANOTTE - 92 * MIN, exposure_s=184 * 60.0))
    assert db.execute("SELECT name FROM research_done").fetchone()[0] == "A"


@pytest.mark.parametrize(
    "campi",
    [
        {"posa_s": 9e14},
        {"posa_s": 86401},
        {"posa_s": 86400, "inizio_utc": "9999-12-31T12:00:00Z"},
        {"inizio_utc": "9999-12-31T23:00:00Z"},
        # comincia prima delle effemeridi e ci finisce dentro, col minimo di ogni notte
        {"inizio_utc": "1899-07-29T12:00:00Z", "night_id": "1899-07-29", "posa_s": 86400},
        {"inizio_utc": "0001-01-01T00:00:00Z"},
        {"inizio_utc": "9999-12-31T23:00:00Z", "night_id": "9999-12-31"},
        {"inizio_utc": "0001-01-02T00:00:00Z", "night_id": "0001-01-01"},
    ],
)
def test_a_frame_no_night_can_hold_is_kept_and_makes_nothing_done(app, campi):
    """Un rifiuto bloccherebbe la coda del plugin: la posa resta scritta, la stella non e' fatta."""
    client, db, rig, _ = app
    _stella(db, "RZ Cas", MEZZANOTTE, dove=CIRCOMPOLARE, periodo=1.0)
    corpo = {
        "id": "u",
        "setup_id": rig,
        "night_id": GIORNO,
        "blocco": "minimo",
        "oggetto": "RZ Cas",
        "posa_s": 300,
        "inizio_utc": iso_z(MEZZANOTTE - 300 * MIN),
    }
    assert client.post(POSE, json=corpo | campi).status_code == 200
    # una posa vera accanto non riapre il conto lungo secoli
    assert client.post(POSE, json=corpo | {"id": "v"}).status_code == 200
    assert db.execute("SELECT COUNT(*) FROM announced_frames").fetchone()[0] == 2
    assert db.execute("SELECT COUNT(*) FROM research_done").fetchone()[0] == 0


def test_frames_that_are_not_a_minimum_of_the_list_change_nothing(db):
    _stella(db, "A", MEZZANOTTE, dove=CIRCOMPOLARE, eclisse_h=1)
    prima = MEZZANOTTE - 60 * MIN
    for n, posa in enumerate(
        (
            _posa(prima, object_name="Boh"),
            _posa(prima, block="oggetto"),
            _posa(prima, object_name=None),
            _posa(prima, start_utc=None),
            _posa(prima, exposure_s=None),
        )
    ):
        assert announced_arrival.arrive(db, replace(posa, id=f"u{n}"))
        assert db.execute("SELECT COUNT(*) FROM research_done").fetchone()[0] == 0, n
    assert announced_arrival.arrive(db, _posa(prima))  # la stessa posa, giusta: fatta
    assert db.execute("SELECT name FROM research_done").fetchone()[0] == "A"


def test_two_setups_on_one_minimum_do_not_add_up_to_a_series(app):
    """Mezza curva da un setup e mezza dall'altro non sono una misura."""
    client, db, rig, _ = app
    altro, _ = setup(db, ottica="Altra", camera="Altra")
    _minimo(db)
    (b,) = _apri(client)["blocks"]
    inizio, meta, fine = (dt.datetime.fromisoformat(b[k]) for k in ("start", "minimum", "end"))
    _annuncia(client, rig, inizio, meta)
    _annuncia(client, altro, meta, fine)
    assert db.execute("SELECT COUNT(*) FROM research_done").fetchone()[0] == 0


def test_a_night_whose_minima_are_all_done_says_so(app):
    client, db, rig, _ = app
    _minimo(db)
    db.execute("INSERT INTO research_done VALUES ('minimo', 'RZ Cas', 'x', '2026-12-01')")
    p = _apri(client)
    assert (p["blocks"], p["proposals"], p["can_compose"]) == ([], [], False)
    avvisi = client.post(PIANO, json={"setup_id": rig, "notte": "ricerca"}).json()["avvisi"]
    assert "Niente minimi: quelli di stanotte sono gia' fatti." in avvisi


# ---------------------------------------------------------------- cercare per nome


@pytest.mark.parametrize(
    "scritto",
    ["bet Per", "Algol", "algol", "beta per", " Beta  Per ", "β Per", "βPer", "BET PER"],
)
def test_a_star_is_found_however_it_is_written(db, scritto):
    _stella(db, "bet Per", MEZZANOTTE)
    _stella(db, "V367 Cyg", MEZZANOTTE)
    assert research_search.star_named(db, scritto)["name"] == "bet Per"


@pytest.mark.parametrize(
    "scritto, chiave",
    [
        ("V0367 cyg", "V367CYG"),
        ("alpha CrB", "ALFCRB"),
        ("mu. Sgr", "MUSGR"),
        ("theta Tau", "TETTAU"),
        ("λ Tau", "LAMTAU"),
        ("eta Ori", "ETAORI"),
        ("RZCas", "RZCAS"),
        ("Deneb Algedi", "DELCAP"),
    ],
)
def test_the_keys_follow_the_gcvs_letters(scritto, chiave):
    assert research_search.key_of(scritto) == chiave


def _cerca(db, key, nome, giorno=GIORNO):
    n = _notte(db, key, giorno)
    return research_search.search(db, n, night_plan.opened(db, n), nome)


def test_a_name_not_in_the_list_is_said_and_tonight_s_minimum_is_a_proposal(db):
    key = _tre(db)
    voci = ("kind", "name", "done", "tonight", "miss", "minimum", "next", "due", "back")
    assert _cerca(db, key, "Boh") == dict.fromkeys(voci)
    a = _cerca(db, key, "A")
    assert (a["name"], a["tonight"]["planned"], a["miss"], a["next"]) == ("A", True, None, None)
    b = _cerca(db, key, "b")  # si sovrappone ad A: il prossimo minimo, fra cinque giorni
    assert b["tonight"]["clash"] == {"name": "A", "overlap": True}
    prossimo = dt.datetime.fromisoformat(b["next"])
    assert abs(prossimo - (MEZZANOTTE - 60 * MIN + dt.timedelta(days=5))) < 2 * MIN


@pytest.mark.parametrize(
    "minimo, stella, perche",
    [
        (dt.timedelta(days=2), {}, "no_minimum"),
        (dt.timedelta(hours=-9), {"dove": CIRCOMPOLARE}, "day"),
        # il minimo e' al buio e alto, ma l'eclisse di 8 h (U Cep) comincia di giorno
        (dt.timedelta(hours=-3), {"dove": CIRCOMPOLARE, "eclisse_h": 8}, "day"),
        (dt.timedelta(0), {"dove": (RA, -25.0)}, "low"),
        # bassa, ma prima ancora l'eclisse finisce di giorno
        (dt.timedelta(hours=6), {"dove": (RA, -25.0), "eclisse_h": 8}, "day"),
        (dt.timedelta(0), {"dove": (RA, DEC)}, "flip"),
        (dt.timedelta(0), {"dove": CIRCOMPOLARE, "eclisse_h": 0.1}, "short"),  # 50 pose in 6 min
        (dt.timedelta(0), {"dove": CIRCOMPOLARE}, None),
    ],
)
def test_a_star_out_of_tonight_says_why(db, minimo, stella, perche):
    _, key = _setup(db)
    _stella(db, "A", MEZZANOTTE + minimo, **stella)
    r = _cerca(db, key, "A")
    assert r["miss"] == perche
    assert (r["tonight"] is None) == (perche is not None)
    assert (r["minimum"] is None) == (perche in (None, "no_minimum"))


def test_a_star_that_rises_during_its_eclipse_is_low_and_one_begun_in_twilight_is_by_day(db):
    _, key = _setup(db)
    _stella(db, "sale", MEZZANOTTE, dove=(RA + 60, 20.0))
    assert _cerca(db, key, "sale")["miss"] == "low"
    n = _notte(db, key)
    primo = minima.night_compose.bounds(n.sky, n.timing)[0]
    buio = next(i for i in range(primo, len(n.sky.sky)) if n.sky.sky[i].value == "dark")
    assert buio > primo + 6  # il setup e' pronto nel crepuscolo
    presto = n.sky.at(buio) + 70 * MIN
    _stella(db, "presto", presto, dove=CIRCOMPOLARE)
    assert _cerca(db, key, "presto")["miss"] == "day"


def test_an_eclipse_out_of_the_setup_s_night_is_by_day_even_in_the_dark(db):
    """Buio ma camera ancora calda, o notte gia' chiusa: non e' la base che manca."""
    _, key = _setup(db, cool_s=18000, end_event="astronomical", end_offset_min=-120)
    n = _notte(db, key)
    primo, ultimo = minima.night_compose.bounds(n.sky, n.timing)
    assert {n.sky.sky[i].value for i in (primo - 6, primo, ultimo, ultimo + 6)} == {"dark"}
    _stella(db, "presto", n.sky.at(primo) + 60 * MIN, dove=CIRCOMPOLARE)
    _stella(db, "tardi", n.sky.at(ultimo) - 60 * MIN, dove=CIRCOMPOLARE)
    assert [_cerca(db, key, nome)["miss"] for nome in ("presto", "tardi")] == ["day", "day"]


def test_two_blocks_that_touch_lack_only_the_change(db):
    n = _notte(db, _tre(db))
    a = n.candidates[0]
    e = a.event
    dopo = replace(minima.block_of(a), id="dopo", start=e.end, end=e.end + 60 * MIN)
    prima = replace(minima.block_of(a), id="prima", start=e.start - 60 * MIN, end=e.start)
    for b in (dopo, prima):
        assert minima.clash(a, [b], 360) == (b, False)
        dentro = replace(b, start=b.start - 5 * MIN, end=b.end + 5 * MIN)
        assert minima.clash(a, [dentro], 360) == (dentro, True)


def test_of_a_star_s_minima_tonight_the_planned_then_the_free_one_answers(db, monkeypatch):
    n = _notte(db, _tre(db))
    a = n.candidates[0]
    coperta = {"planned": False, "clash": {"name": "x", "overlap": True}, "chi": "coperta"}
    libera = {"planned": False, "clash": None, "chi": "libera"}
    messa = {"planned": True, "clash": None, "chi": "messa"}
    for insieme, attesa in (
        ([coperta, libera, messa], "messa"),
        ([messa, libera], "messa"),
        ([coperta, libera], "libera"),
        ([libera, coperta], "libera"),
    ):
        monkeypatch.setattr(research_search, "proposal", lambda *_, i=iter(insieme): next(i))
        tante = replace(n, candidates=(a,) * len(insieme))
        r = research_search.search(db, tante, night_plan.Saved((), None, "", ""), a.name)
        assert r["tonight"]["chi"] == attesa


def test_of_many_minima_the_one_nearest_midnight_is_spoken_of(db):
    _, key = _setup(db)
    _stella(db, "A", MEZZANOTTE, dove=(RA, -25.0), periodo=0.25, eclisse_h=None)
    detto = dt.datetime.fromisoformat(_cerca(db, key, "A")["minimum"])
    assert abs(detto - MEZZANOTTE) < MIN


@pytest.mark.parametrize("tipo, vetro", [("minimo", "V"), ("transito", "R")])
def test_the_exposure_comes_from_the_frames_of_the_series_own_filter(db, monkeypatch, tipo, vetro):
    """La scelta e il perche' di un'esclusa leggono gli stessi frame: setup e filtro della serie."""
    rig, key = _setup(db, ("V", "OTHER"), ("R", "R"))
    transito = {"priority": "low", "recent": 0, "oc_min": 0.0, "aperture_in": 5.0}
    _stella(db, "A", MEZZANOTTE, dove=CIRCOMPOLARE, kind=tipo,
            **(transito if tipo == "transito" else {}))  # fmt: skip
    chiesti = []
    pieno = minima.research_exposure.Reach(1e-6, 1e9, 3.0)
    monkeypatch.setattr(
        minima.research_exposure, "reach", lambda c, *chi: chiesti.append(chi) or pieno
    )
    n = _notte(db, key)
    assert (rig, vetro) in chiesti
    chiesti.clear()
    (riga,) = minima.stars(db, tipo)
    chi = night_plan.rig_of(db, key)
    assert minima.why_not(db, n.sky, n.site, chi, n.rules, riga)[0] == minima.Miss.BRIGHT
    assert chiesti == [(rig, vetro)]


def test_a_minimum_without_room_for_its_base_says_the_base(db):
    """L'eclisse finisce dieci minuti prima della fine del buio: intera, ma senza mezz'ora fuori."""
    _, key = _setup(db)
    _stella(db, "X", MEZZANOTTE, dove=CIRCOMPOLARE, eclisse_h=3)
    n = _notte(db, key)
    primo, ultimo = minima.night_compose.bounds(n.sky, n.timing)
    buio = [i for i in range(primo, ultimo) if n.sky.sky[i].value == "dark"]
    fine = n.sky.at(buio[-1])
    _stella(db, "A", fine - 100 * MIN, dove=CIRCOMPOLARE, eclisse_h=3)
    assert _cerca(db, key, "A")["miss"] == "base"
    _stella(db, "B", fine - 80 * MIN, dove=CIRCOMPOLARE, eclisse_h=3)
    assert _cerca(db, key, "B")["miss"] == "day"


@pytest.mark.parametrize("portata, perche", [((1e-6, 1e9), "bright"), ((1.0, 1.0), "faint")])
def test_a_star_out_of_the_setup_s_reach_says_on_which_side(db, monkeypatch, portata, perche):
    _, key = _setup(db)
    _stella(db, "A", MEZZANOTTE, dove=CIRCOMPOLARE)
    sua = minima.research_exposure.Reach(*portata, 3.0)
    monkeypatch.setattr(minima.research_exposure, "reach", lambda *_: sua)
    assert _cerca(db, key, "A")["miss"] == perche


def test_the_next_minimum_is_one_the_night_really_offers(db):
    """Il primo dopo stanotte che si riprende intero, non il primo e basta: periodo di un giorno
    e un quarto, tre minimi su quattro cadono di giorno o tagliati."""
    _, key = _setup(db)
    _stella(db, "A", MEZZANOTTE + dt.timedelta(hours=12), dove=CIRCOMPOLARE, periodo=1.25)
    r = _cerca(db, key, "A")
    prossimo = dt.datetime.fromisoformat(r["next"])
    giorno = minima.dt.datetime.fromisoformat(r["next"]) - dt.timedelta(hours=12)
    n = _notte(db, key, giorno.date().isoformat())
    assert abs(n.candidates[0].event.at - prossimo) < MIN
    # nessuna notte prima di quella la offriva
    notte = dt.date.fromisoformat(GIORNO) + dt.timedelta(days=1)
    while notte.isoformat() < n.sky.frame.day:
        assert _notte(db, key, notte.isoformat()).candidates == ()
        notte += dt.timedelta(days=1)


def _prima_notte_intera(db, key):
    """La prima notte dopo GIORNO che offre la stella, provate una per una; e quante notti dopo."""
    for k in range(1, 100):
        notte = (dt.date.fromisoformat(GIORNO) + dt.timedelta(days=k)).isoformat()
        if trovati := _notte(db, key, notte).candidates:
            return trovati[0].event.at, k
    return None, 0


def test_the_next_minimum_may_end_with_the_last_step_of_dark(db):
    """A contatto non c'e' base: la ripresa finisce dentro l'ultimo passo della griglia, col buio
    gia' passato all'istante esatto. La notte vera lo offre: la ricerca non lo perde."""
    _, key = _setup(db)
    sky = _notte(db, key, "2026-12-28").sky
    fine = sky.at(max(i for i, s in enumerate(sky.sky) if s.value == "dark") + 1)
    minimo = fine - dt.timedelta(days=0.2) - 2 * MIN  # mezza ripresa: un quarto di periodo
    _stella(db, "A", minimo, dove=CIRCOMPOLARE, eclisse_h=None, periodo=0.8)
    vero, notti = _prima_notte_intera(db, key)
    assert notti == 4 and abs(vero - minimo) < 2 * MIN
    assert abs(dt.datetime.fromisoformat(_cerca(db, key, "A")["next"]) - vero) < MIN


def test_the_next_minimum_is_found_after_many_nights_lost_to_the_flip(db):
    """Un minimo per notte che si stacca dal transito di un minuto e mezzo: il flip lo tiene fuori
    per piu' di quaranta notti, poi si riprende intero."""
    _, key = _setup(db)
    siderale = 0.9972696
    _stella(db, "A", MEZZANOTTE, eclisse_h=1.0, periodo=siderale + 1.5 / 1440)
    vero, notti = _prima_notte_intera(db, key)
    assert notti > 40
    assert abs(dt.datetime.fromisoformat(_cerca(db, key, "A")["next"]) - vero) < MIN


def test_a_star_never_up_here_has_no_next(db):
    _, key = _setup(db)
    _stella(db, "A", MEZZANOTTE, dove=(RA, -80.0))
    r = _cerca(db, key, "A")
    assert (r["miss"], r["next"]) == ("low", None)


def test_the_search_changes_nothing_and_checks_the_night(app):
    client, db, rig, _ = app
    _minimo(db)
    r = client.get(CERCA, params={"name": "RZ Cas"})
    assert r.status_code == 200 and r.json()["tonight"]["planned"] is False
    assert db.execute("SELECT COUNT(*) FROM night_plans").fetchone()[0] == 0
    assert client.get(CERCA, params={"name": ""}).status_code == 422
    vecchia = client.get(CERCA, params={"name": "RZ Cas", "night_id": "2026-12-01"})
    assert vecchia.json()["detail"]["code"] == "notte_passata"
    db.execute("DELETE FROM rig_parts WHERE kind = 'filter'")
    rig_wheel.from_nina(db, rigs.key_of(db, rig), ["Ha"], "ora")
    muta = client.get(CERCA, params={"name": "RZ Cas", "setup_id": rig}).json()
    assert (muta["name"], muta["tonight"], muta["miss"]) == ("RZ Cas", None, None)


def test_nina_s_wheel_is_asked_only_of_a_setup_with_one(app):
    client, db, rig, _ = app
    _minimo(db)
    casa = {"lat": 45.5455, "lon": 11.5354, "filtri": nella_ruota("L", "Boh")}
    client.post(PIANO, json={"setup_id": rig, "notte": "ricerca", "nina": casa})
    assert _apri(client)["to_confirm"] == [{"position": 2, "name": "Boh"}]
    rigs.declare_no_wheel(db, rig)
    assert _apri(client)["to_confirm"] == []
