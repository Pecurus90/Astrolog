"""La risposta della pagina del Piano della notte chiamata diretta, senza la rotta
(piano-della-notte.md, "Le proposte" e "La linea del tempo"): proposte, bande della Luna,
estremi della notte, totali, timbri del piano salvato."""

import datetime as dt
from dataclasses import asdict, replace
from itertools import pairwise

import numpy as np
import pytest

from astrolog.db.connect import connect
from astrolog.site_of import home_site
from astrolog.spine import night_answer, night_block, night_compose, night_plan, night_view
from astrolog.spine.night_compose import Block
from astrolog.spine.night_light import NightWeather
from astrolog.spine.night_plan import Action, Ask, Saved
from astrolog.spine.night_setup import write as write_night
from group_bench import luogo
from night_bench import M31, M42, progetto, riga, setup

NOTTE = "2026-12-12"
TEMPI = {"cool_min": 10, "unpark_min": 1, "open_min": 0, "slew_min": 3, "focus_min": 3}
TEMPI |= {"filter_s": 8, "flat_on": True, "flat_min": 5}


@pytest.fixture
def conn(db_path):
    c = connect(db_path)
    for nome, banda in (("L", "L"), ("Ha", "HA")):
        c.execute(
            "INSERT INTO filters(name, passband, created_at) VALUES(?, ?, 'ora')", (nome, banda)
        )
    luogo(c)
    yield c
    c.close()


def _notte(conn, *progetti, colonne=1):
    """Il setup coi tempi scritti, un progetto per (centro, slug, filtri), la notte del 12."""
    _, key = setup(conn)
    write_night(conn, key, TEMPI)
    ids = []
    for centro, slug, filtri in progetti:
        p = progetto(conn, key, centro, slug=slug, cols=colonne)
        for f in filtri:
            riga(conn, p, f, 20)
        ids.append(p)
    site = home_site(conn)
    assert site is not None
    return night_plan.night(conn, key, site, NOTTE), ids


def _salvato(blocchi, prima=None):
    return Saved(tuple(blocchi), prima, "2026-12-12T15:00:00Z", None)


def _rifatto(conn, n):
    return night_plan.act(conn, n, Action.REDO, Ask())


def test_a_proposal_counts_only_its_own_object_blocks(conn):
    n, (m42, m31) = _notte(conn, (M42, "m-42", "l"), (M31, "m-31", "l"))
    solo = [b for b in _rifatto(conn, n).blocks if b.project_id == m42 and b.kind == "oggetto"]
    blocchi, _ = night_view.planned(n, _salvato(solo[:1]))
    proposte = {p["project_id"]: p for p in night_view.proposals(n, blocchi)}
    assert (proposte[m42]["planned"], proposte[m42]["panels_planned"]) == (True, 1)
    assert (proposte[m31]["planned"], proposte[m31]["panels_planned"]) == (False, 0)


def test_a_project_that_never_rises_in_the_dark_is_not_proposed(conn):
    """Sotto la durata minima nel buio non si propone (PN par. 2; tavola `vis >= 60`): un
    oggetto a -85 gradi da 45 gradi nord resta fuori, M 42 resta."""
    n, (m42, _) = _notte(conn, (M42, "m-42", "l"), ((83.8, -85.0), "giu", "l"))
    assert [p["project_id"] for p in night_view.proposals(n, [])] == [m42]


def test_a_block_of_a_project_not_proposed_takes_the_first_colour(conn):
    n, (_, giu) = _notte(conn, (M42, "m-42", "l"), ((83.8, -85.0), "giu", "l"))
    c = next(x for x in n.candidates if x.project_id == giu)
    b = Block("g", "oggetto", giu, c.panel, n.sky.at(10), n.sky.at(20))
    (blocco,) = night_answer.page(n, _salvato([b]), True)["blocks"]
    assert blocco["colour"] == 0


@pytest.mark.parametrize(("buio", "detto"), [(0, False), (1, True)])
def test_the_page_has_dark_and_composes_only_with_some_dark(conn, monkeypatch, buio, detto):
    n, _ = _notte(conn, (M42, "m-42", "l"))
    vere = night_block.totals
    monkeypatch.setattr(night_block, "totals", lambda *a: replace(vere(*a), dark_s=buio))
    pagina = night_answer.page(n, _salvato([]), True)
    assert (pagina["has_dark"], pagina["can_compose"]) == (detto, detto)


def test_a_broadband_project_the_moon_stops_all_night_is_still_proposed_with_its_note(conn):
    """Tavola v100 `vis` e `fv` guardano l'oggetto su, non la Luna: solo L, Luna vicina tutta la
    notte, resta proposto con «tutta la notte consigliata banda stretta»."""
    n, (m42,) = _notte(conn, (M42, "m-42", "l"))
    c = n.candidates[0]
    fermo = replace(n, candidates=(replace(c, allowed=np.zeros_like(c.allowed)),))
    (p,) = night_view.proposals(fermo, [])
    assert (p["project_id"], p["narrow_all_night"]) == (m42, True)
    assert p["narrow_from"] is not None


@pytest.mark.parametrize(("raffredda", "ci_sono"), [(1, True), (0, False), (None, False)])
def test_the_cooling_counts_and_shows_only_when_the_camera_cools(conn, raffredda, ci_sono):
    """Issue #172: niente Cool ne' Warm in N.I.N.A., niente loro minuti nella notte ne' il passo a
    schermo; e il tempo non scritto non si chiede."""
    _, key = setup(conn)
    tempi = {**TEMPI, "warm_min": 5, "park_min": 1, "close_min": 0}
    write_night(conn, key, tempi)
    conn.execute("UPDATE instruments SET cooled = ? WHERE kind = 'camera'", (raffredda,))
    p = progetto(conn, key, M42, slug="m-42")
    riga(conn, p, "l", 3)
    site = home_site(conn)
    assert site is not None

    def pagina():
        n = night_plan.night(conn, key, site, NOTTE)
        vista = night_answer.page(n, _rifatto(conn, n), True)
        passi = {s["step"] for x in vista["parts"] for s in x["steps"]}
        return n.timing, passi & {"cool", "warm"}, set(vista["missing_times"])

    somme, passi, _ = pagina()
    freddo, caldo = (10, 5) if ci_sono else (0, 0)
    assert (somme.start_min, somme.close_min) == (freddo + 1, caldo + 1)  # unpark, park
    assert passi == ({"cool", "warm"} if ci_sono else set())
    write_night(conn, key, {**tempi, "cool_min": None, "warm_min": None})
    _, _, mancano = pagina()
    assert mancano & {"cool_min", "warm_min"} == ({"cool_min", "warm_min"} if ci_sono else set())


def test_a_saved_plan_leaves_room_for_start_steps_grown_since(conn):
    """Issue #173: scritto che la camera raffredda, il primo blocco salvato parte quando l'avvio e'
    finito; la sua fine non si muove, e gli altri blocchi neanche."""
    _, key = setup(conn)
    write_night(conn, key, {**TEMPI, "start_event": "astronomical", "start_offset_min": 0})
    for centro, slug in ((M31, "m-31"), (M42, "m-42")):
        riga(conn, progetto(conn, key, centro, slug=slug), "ha", 3)
    site = home_site(conn)
    assert site is not None

    def vista(raffredda):
        conn.execute("UPDATE instruments SET cooled = ? WHERE kind = 'camera'", (raffredda,))
        n = night_plan.night(conn, key, site, NOTTE)
        return night_answer.page(n, night_plan.opened(conn, n), True)

    prima, dopo = vista(None), vista(1)
    assert dopo["blocks"][0]["start"] > prima["blocks"][0]["start"]
    assert dopo["blocks"][0]["end"] == prima["blocks"][0]["end"]
    assert dopo["blocks"][1:] == prima["blocks"][1:]
    avvio, cambio = dopo["parts"][:2]
    assert (avvio["kind"], cambio["kind"]) == ("start", "change")
    assert avvio["end"] <= cambio["start"]
    assert dopo["dropped"] == 0


def _con_stelle(conn):
    """Un setup con l'avvio civile, M 31 con le stelle nel crepuscolo e M 42; la vista della notte
    con `cool_min` scritto e la camera che raffredda o no."""
    _, key = setup(conn)
    tempi = {**TEMPI, "start_event": "civil", "start_offset_min": 0}
    write_night(conn, key, tempi)
    p = progetto(conn, key, M31, slug="m-31")
    riga(conn, p, "ha", 3)
    riga(conn, p, "l", 0.1, 10.0, ruolo="stars")
    riga(conn, progetto(conn, key, M42, slug="m-42"), "ha", 3)
    site = home_site(conn)
    assert site is not None

    def vista(raffredda, minuti=10):
        write_night(conn, key, {**tempi, "cool_min": minuti})
        conn.execute("UPDATE instruments SET cooled = ? WHERE kind = 'camera'", (raffredda,))
        n = night_plan.night(conn, key, site, NOTTE)
        return night_answer.page(n, night_plan.opened(conn, n), True)

    return vista


def test_a_short_block_before_the_grown_start_is_placed_again(conn):
    """Le stelle durano minuti: tagliarle non lascia niente, quindi si rimettono dopo l'avvio; un
    blocco messo a mano resta dov'e'."""
    vista = _con_stelle(conn)
    prima, dopo = vista(None), vista(1)
    assert prima["blocks"][0]["kind"] == dopo["blocks"][0]["kind"] == "stelle"
    avvio, cambio = dopo["parts"][:2]
    assert avvio["end"] <= cambio["start"] <= dopo["blocks"][0]["start"]
    assert [b for b in dopo["blocks"] if b["kind"] == "oggetto"] == [
        b for b in prima["blocks"] if b["kind"] == "oggetto"
    ]
    assert dopo["dropped"] == 0
    assert vista(None)["blocks"] == prima["blocks"]  # only the view moves: nothing is saved


@pytest.mark.parametrize("minuti", [10, 15, 20, 30])
@pytest.mark.parametrize("caso", ["stelle", "oggetto"])
def test_a_moved_block_pushes_the_next_past_its_change(conn, caso, minuti):
    """Due progetti con le stelle, o uno quasi finito per primo: spostato il primo, il secondo
    parte finito quello e il cambio, a schermo e in N.I.N.A."""
    _, key = setup(conn)
    inizio = "civil" if caso == "stelle" else "astronomical"
    tempi = {**TEMPI, "start_event": inizio, "start_offset_min": 0, "cool_min": minuti}
    write_night(conn, key, tempi)
    if caso == "stelle":
        for centro, slug in ((M31, "m-31"), ((23.4621, 30.6599), "m-33")):
            p = progetto(conn, key, centro, slug=slug)
            riga(conn, p, "ha", 3)
            riga(conn, p, "l", 0.1, 10.0, ruolo="stars")
    else:
        riga(conn, progetto(conn, key, (290.0, 30.0), slug="breve"), "ha", 0.25)
        riga(conn, progetto(conn, key, M31, slug="m-31"), "ha", 3)
    site = home_site(conn)
    assert site is not None

    def notte(raffredda):
        conn.execute("UPDATE instruments SET cooled = ? WHERE kind = 'camera'", (raffredda,))
        n = night_plan.night(conn, key, site, NOTTE)
        return n, night_plan.live(n, night_plan.opened(conn, n))

    _, (prima, _) = notte(None)
    n, (dopo, tolti) = notte(1)
    assert [b.id for b in dopo] == [b.id for b in prima] and tolti == []
    cambio = dt.timedelta(minutes=n.timing.change_min)
    assert all(b.start - cambio >= a.end for a, b in pairwise(dopo))
    assert all(n.sky.at(n.sky.index(b.start)) == b.start for b in dopo)  # on the page's grid
    assert dopo[-1].end == prima[-1].end


def test_a_grown_start_brings_back_no_block_taken_out(conn):
    """«Togli dal piano» vale: spostare le stelle non rimette l'oggetto tolto."""
    vista = _con_stelle(conn)
    via = next(b for b in vista(None)["blocks"] if b["kind"] == "oggetto")
    conn.execute(
        "UPDATE night_plans SET blocks_json = (SELECT json_group_array(json(value))"
        " FROM json_each(blocks_json) WHERE value ->> 'id' <> ?)",
        (via["id"],),
    )
    prima, dopo = vista(None)["blocks"], vista(1)["blocks"]
    assert [b["id"] for b in dopo] == [b["id"] for b in prima]
    assert via["id"] not in {b["id"] for b in dopo}


def test_a_block_put_by_hand_before_the_grown_start_stays(conn):
    vista = _con_stelle(conn)
    stelle = vista(None)["blocks"][0]
    conn.execute(
        "UPDATE night_plans SET blocks_json = json_set(blocks_json, '$[0].by_hand', json('true'))"
    )
    resta = vista(1)["blocks"][0]
    assert (resta["start"], resta["end"]) == (stelle["start"], stelle["end"])


def test_start_steps_longer_than_the_day_break_and_lose_nothing(conn):
    """1200 secondi scritti come minuti: nessun guasto, e corretto il numero il piano e' quello."""
    vista = _con_stelle(conn)
    prima = vista(1)["blocks"]
    vista(1, 1200)
    assert prima and vista(1)["blocks"] == prima


def test_a_mosaic_proposal_adds_the_hours_to_shoot_of_its_panels(conn):
    n, (p,) = _notte(conn, (M42, "m-42", "l"), colonne=2)
    pannelli = [c for c in n.candidates if c.project_id == p]
    assert len(pannelli) == 2
    (proposta,) = night_view.proposals(n, [])
    atteso = round(sum(c.lines[0].to_shoot_s for c in pannelli))
    assert proposta["to_shoot"] == [
        {"filter_key": "l", "filter": "L", "passband": "L", "s": atteso}
    ]


def test_each_moon_band_of_its_rows_and_only_those(conn):
    n, _ = _notte(conn, (M42, "m-42", ("l",)), (M31, "m-31", ("ha",)))
    bande = [[b["band"] for b in p["moon_bands"]] for p in night_view.proposals(n, [])]
    assert sorted(bande) == [["broad"], ["narrow"]]


def test_a_band_spans_from_its_first_to_past_its_last_usable_instant(conn):
    n, _ = _notte(conn, (M42, "m-42", "l"))
    c = n.candidates[0]
    f = n.sky.frame
    lo, hi = n.sky.index(f.start.at), n.sky.index(f.end.at)
    sempre = replace(c, allowed=np.ones_like(c.allowed))
    tutta = night_view._band_spans(n, sempre)["broad"]
    assert tutta["start"] == night_view.at(n, n.sky.at(lo))
    assert tutta["end"] == night_view.at(n, n.sky.at(hi))
    ok = [i for i in range(lo, hi) if c.allowed[i].any()]
    vera = night_view._band_spans(n, c)["broad"]
    assert (vera["start"], vera["end"]) == (
        night_view.at(n, n.sky.at(ok[0])),
        night_view.at(n, n.sky.at(ok[-1] + 1)),
    )


def test_a_band_never_usable_has_no_span(conn):
    n, _ = _notte(conn, (M42, "m-42", "l"))
    mai = replace(n.candidates[0], allowed=np.zeros_like(n.candidates[0].allowed))
    larga = night_view._band_spans(n, mai)["broad"]
    assert (larga["exposure_s"], larga["start"], larga["end"]) == (None, None, None)


def test_the_page_counts_flats_per_filter_and_filter_changes_with_a_wheel(conn):
    n, _ = _notte(conn, (M42, "m-42", ("l", "ha")), (M31, "m-31", ("l",)))
    saved = _rifatto(conn, n)
    pagina = night_answer.page(n, saved, True)
    blocchi, _ = night_view.planned(n, saved)
    attesi = night_block.totals([p.block for p in blocchi], n.sky, n.timing, n.setup, 2)
    assert pagina["totals"] == asdict(attesi)
    cambi = [b["count"]["filter_change"]["n"] for b in pagina["blocks"]]
    senza = [b["count"]["filter_change"]["n"] for b in night_answer.page(n, saved, False)["blocks"]]
    assert sum(cambi) > sum(senza)


def test_a_late_first_block_slides_the_start_and_the_end_is_the_event(conn):
    n, _ = _notte(conn, (M42, "m-42", "l"))  # M42 rises late in December
    pagina = night_answer.page(n, _rifatto(conn, n), True)
    f = n.sky.frame
    assert pagina["start"]["at"] > night_view.at(n, f.start.at)
    assert pagina["end"]["at"] == night_view.at(n, f.end.at)


def test_changed_at_is_said_once_the_plan_has_blocks_or_something_to_undo(conn):
    n, _ = _notte(conn, (M42, "m-42", "l"))
    blocco = _rifatto(conn, n).blocks[0]
    assert night_answer.page(n, _salvato([blocco]), True)["changed_at"] is not None
    assert night_answer.page(n, _salvato([], prima=(blocco,)), True)["changed_at"] is not None
    assert night_answer.page(n, _salvato([]), True)["changed_at"] is None


def _con_cornice(n, **campi):
    return replace(n, sky=replace(n.sky, frame=replace(n.sky.frame, **campi)))


def _con_meteo(n):
    k = len(n.sky.instants)
    meteo = NightWeather(np.ones(k), np.zeros(k, dtype=bool), ())
    return replace(n, sky=replace(n.sky, weather=meteo))


def test_without_a_start_or_from_a_later_start_up_in_dark_counts_only_inside(conn):
    n, _ = _notte(conn, (M42, "m-42", "l"))
    (c,) = n.candidates
    tutti = night_view._up_in_dark(n, c)
    assert night_view._up_in_dark(_con_cornice(n, start=None), c) == []
    assert night_view._band_spans(_con_cornice(n, start=None), c) == {}
    dopo = tutti[len(tutti) // 2]
    tardi = _con_cornice(n, start=replace(n.sky.frame.start, at=n.sky.at(dopo)))
    assert night_view._up_in_dark(tardi, c) == [i for i in tutti if i >= dopo]


def test_a_proposal_says_its_name_panels_hours_of_exposure_and_the_weeks_it_closes(conn):
    n, (p,) = _notte(conn, (M42, "m-42", "l"))
    (c,) = n.candidates
    n = _con_meteo(replace(n, candidates=(replace(c, closes=True),)))
    (proposta,) = night_view.proposals(n, [])
    assert (proposta["name"], proposta["panels"]) == (c.name, 1)
    assert proposta["exposure_s"] == night_compose.exposure_s(c, n.sky) > 0
    assert proposta["closes_weeks"] == night_view.closes_weeks(NOTTE, True) == 3
    assert proposta["moon_bands"][0]["exposure_s"] is not None
    del p


def test_a_proposal_never_allowed_has_no_hours_of_exposure(conn):
    n, _ = _notte(conn, (M42, "m-42", "l"))
    (c,) = n.candidates
    mai = replace(c, allowed=np.zeros_like(c.allowed))
    (proposta,) = night_view.proposals(_con_meteo(replace(n, candidates=(mai,))), [])
    assert proposta["exposure_s"] == 0


def test_a_project_is_proposed_from_exactly_the_minimum_and_one_left_out_stops_no_other(conn):
    n, (m42, giu) = _notte(conn, (M42, "m-42", "l"), ((83.8, -85.0), "giu", "l"))
    alto = next(c for c in n.candidates if c.project_id == m42)
    basso = next(c for c in n.candidates if c.project_id == giu)
    rovescio = replace(n, candidates=(basso, alto))
    assert [p["project_id"] for p in night_view.proposals(rovescio, [])] == [m42]
    minimo = night_view._dark_min(n, alto)
    regole = replace(n.rules, prefs=replace(n.prefs, planner_min_min=minimo))
    assert [p["project_id"] for p in night_view.proposals(replace(n, rules=regole), [])] == [m42]


def test_a_proposal_without_moon_bands_has_no_moon_distance():
    d = {"to_shoot": {}, "moon_bands": {}, "closes": False}
    assert night_view._proposal(d, 0, NOTTE)["moon_deg"] is None


def test_closing_weeks_count_tonight_too():
    assert night_view.closes_weeks("2026-12-24", True) == 2  # 8 nights, tonight included


def test_the_moon_is_fine_at_exactly_its_distance_and_when_it_never_counts(conn, monkeypatch):
    n, _ = _notte(conn, (M42, "m-42", "l"))
    (c,) = n.candidates
    giusta = night_view._band_spans(n, c)["broad"]["need_deg"]
    for vicina, deg in ((None, None), (float(giusta), giusta)):
        monkeypatch.setattr(night_block, "moon_nearest_deg", lambda *_, v=vicina: v)
        larga = night_view._band_spans(n, c)["broad"]
        assert (larga["moon_deg"], larga["moon_ok"]) == (deg, True)
