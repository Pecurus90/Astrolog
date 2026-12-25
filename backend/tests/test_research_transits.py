"""I transiti dei pianeti nella notte di Ricerca (passo 44.6.4, ricerca.md): l'ora dal baricentro in
TDB, il blocco, il filtro rosso, il diametro, l'ordine, «gia' ripreso», il plugin."""

import datetime as dt
from dataclasses import replace

import astropy.units as u
import pytest
from astropy.coordinates import EarthLocation, SkyCoord
from astropy.time import Time

from astrolog.db.connect import connect
from astrolog.ephemeris import bodies
from astrolog.site_of import home_site
from astrolog.spine import (
    announced_arrival,
    night_answer,
    night_plan,
    night_setup,
    research_search,
    research_view,
    research_words,
)
from astrolog.spine import research_events as events
from astrolog.spine.night_view import planned
from group_bench import luogo
from test_api_night_plan import PIANO
from test_research_events import CIRCOMPOLARE, GIORNO, MEZZANOTTE, TEMPI, _setup, _stella
from test_research_tonight import _posa

ORA = dt.timedelta(hours=1)
MIN = dt.timedelta(minutes=1)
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


def _bjd_tdb(t, dove):
    """L'istante della Terra portato al baricentro, da astropy."""
    centro = EarthLocation.from_geocentric(0, 0, 0, unit=u.m)
    stella = SkyCoord(*dove, unit="deg")
    ora = Time(t, location=centro)
    return (ora.tdb + ora.light_travel_time(stella, "barycentric")).jd


def _pianeta(db, nome="X-1b", meta=MEZZANOTTE, *, dove=CIRCOMPOLARE, ore=3.0, **altro):
    """Un pianeta col transito visto dalla Terra a `meta`, effemeridi esatte."""
    riga = {
        "kind": "transito", "name": nome, "t0_jd": _bjd_tdb(meta, dove) - 100 * 5.0,
        "t0_err_d": 0.0, "period_d": 5.0, "period_err_d": 0.0, "ra_deg": dove[0],
        "dec_deg": dove[1], "mag_max": 11.0, "mag_min": 11.02, "duration_d": ore / 24,
        "priority": "low", "recent": 3, "oc_min": 0.0, "aperture_in": 5.0,
    } | altro  # fmt: skip
    return db.execute(
        f"INSERT INTO periodic_stars ({', '.join(riga)})"  # noqa: S608 - nostre colonne
        f" VALUES ({', '.join(':' + k for k in riga)})",
        riga,
    ).lastrowid


def _notte(db, key, **altro):
    return night_plan.research(db, key, home_site(db), GIORNO, **altro)


def _rosso(db, **notte):
    rig = _setup(db, ("L", "L"), ("R", "R"), **notte)
    _diametro(db, 200.0)
    return rig


def _min(delta):
    return delta.total_seconds() / 60


def _diametro(db, mm):
    db.execute("UPDATE instruments SET aperture_mm = ? WHERE kind = 'optics'", (mm,))


@pytest.mark.parametrize("dove", [(42.23, 69.63), (270.0, -23.4), (90.0, 23.4), (180.0, 0.0)])
@pytest.mark.parametrize("mese", [3, 9])
def test_the_barycentre_s_hour_becomes_the_earth_s_as_astropy_says(db, dove, mese):
    """Il Sole al posto del baricentro sbaglierebbe di secondi, l'UTC al posto del TDB di 69."""
    t = dt.datetime(2026, mese, 21, tzinfo=dt.UTC)
    _pianeta(db, meta=t, dove=dove)
    p = events.predicted(events.stars(db, events.TRANSIT), t - ORA, t + ORA, t)
    scarto_s = (p.at_jd[0] - Time(t).jd) * 86400
    assert abs(scarto_s) < 0.2


@pytest.mark.parametrize("mese", [4, 10])  # TDB - TT e' al massimo, col segno opposto
def test_tdb_is_ahead_of_utc_as_astropy_says(mese):
    t = dt.datetime(2026, mese, 5, tzinfo=dt.UTC)
    loro = Time(t)
    scarto_s = ((loro.tdb.jd1 - loro.utc.jd1) + (loro.tdb.jd2 - loro.utc.jd2)) * 86400
    assert abs(bodies.tdb_ahead_s(t) - scarto_s) < 1e-4


def test_the_block_holds_the_transit_with_an_hour_each_side(db):
    _, key = _rosso(db)
    _pianeta(db)
    (c,) = _notte(db, key).candidates
    e = c.event
    assert abs(_min(e.at - MEZZANOTTE)) < 0.02
    assert (_min(e.at - e.first), _min(e.last - e.at)) == (pytest.approx(90), pytest.approx(90))
    assert 150 <= _min(e.at - e.start) < 155 and 150 <= _min(e.end - e.at) < 155
    assert (c.kind, c.name, e.last_year) == ("transito", "X-1b", None)
    assert (e.planet.priority, e.planet.recent, e.planet.aperture_in) == ("low", 3, 5.0)


@pytest.mark.parametrize("ritardo", [30.0, -30.0])
def test_a_planet_found_late_or_early_is_shot_at_both_hours(db, ritardo):
    """L'ora resta quella pubblicata; il blocco si allarga dell'O-C da tutte e due le parti."""
    _, key = _rosso(db)
    _pianeta(db, oc_min=ritardo)
    e = _notte(db, key).candidates[0].event
    assert _min(e.last - e.at) == pytest.approx(120)
    assert _min(e.at - e.first) == pytest.approx(120)


@pytest.mark.parametrize(
    "ruota, filtro",
    [
        ((("L", "L"), ("R", "R")), "R"),
        ((("V", "OTHER"), ("G", "G"), ("L", "L")), "L"),
        ((("V", "OTHER"), ("G", "G"), ("B", "B")), None),
    ],
)
def test_red_first_then_clear_and_never_green_or_v(db, ruota, filtro):
    """ExoClock I, 4.1: R o I, se no luminanza o trasparente."""
    _, key = _setup(db, *ruota)
    _pianeta(db)
    n = _notte(db, key)
    assert [c.lines[0].filter_name for c in n.candidates] == ([filtro] if filtro else [])
    assert n.transit_gap == (None if filtro else events.Gap.NO_FILTER)


@pytest.mark.parametrize(
    "mm, entra", [(None, True), (0, True), (127.0, True), (126.0, False), (200.0, True)]
)
def test_a_planet_that_takes_a_larger_telescope_stays_out(db, mm, entra):
    """5 pollici sono 127 mm; un diametro non scritto non toglie nessuno, e la pagina lo dice."""
    _, key = _rosso(db)
    _pianeta(db)
    _diametro(db, mm)
    n = _notte(db, key)
    assert bool(n.candidates) is entra
    assert [c.event.planet.known for c in n.candidates] == ([bool(mm)] if entra else [])
    assert bool(n.fill(n.automatic, [])) is (entra and bool(mm))


def test_without_a_known_telescope_who_asks_less_comes_first_and_only_by_hand(db):
    """Un allarme da 2,6 metri non sta in testa al piano di chi non ha scritto il diametro."""
    _, key = _rosso(db)
    _diametro(db, None)
    _stella(db, "RZ Cas", MEZZANOTTE - 3 * ORA, dove=CIRCOMPOLARE)
    grande = _pianeta(db, "grande", priority="alert", aperture_in=104.0)
    _pianeta(db, "piccolo", MEZZANOTTE + 3 * ORA, ore=1.0)
    n = _notte(db, key)
    assert [c.name for c in n.offered] == ["RZ Cas", "piccolo", "grande"]
    for azione in ("open", "redo", "complete"):
        piano = night_plan.act(db, n, night_plan.Action(azione), night_plan.Ask())
        assert [b.kind for b in piano.blocks] == ["minimo"]
    messo = night_plan.Ask(project_id=grande, panel=n.candidates[-1].panel, kind="transito")
    night_plan.act(db, n, night_plan.Action("remove"), night_plan.Ask(block_id=piano.blocks[0].id))
    (b,) = night_plan.act(db, n, night_plan.Action("add"), messo).blocks
    assert (b.kind, b.project_id, b.by_hand) == ("transito", grande, True)


def test_between_equals_the_highest_and_an_unknown_reach_shot_goes_last(db):
    _, key = _rosso(db)
    _pianeta(db, "basso", dove=(300.0, 78.0))
    _pianeta(db, "alto", dove=(300.0, 85.0))
    assert [c.name for c in _notte(db, key).candidates] == ["alto", "basso"]
    _diametro(db, None)
    assert [c.name for c in _notte(db, key).candidates] == ["alto", "basso"]
    db.execute("INSERT INTO research_done VALUES ('transito', 'alto', 'x', '2026-12-20')")
    assert [c.name for c in _notte(db, key).candidates] == ["basso", "alto"]


def test_a_research_night_asks_no_dither_nor_focus_and_only_the_stars_given(db, monkeypatch):
    _, key = _rosso(db)
    _stella(db, "RZ Cas", MEZZANOTTE, dove=CIRCOMPOLARE)
    _pianeta(db)
    foto = night_plan.night(db, key, home_site(db), GIORNO)
    assert {"dither_s", "focus_every_h"} <= set(foto.timing.missing)
    n = _notte(db, key)
    assert set(n.timing.missing) == set(foto.timing.missing) - {"dither_s", "focus_every_h"}
    for tipo in events.KINDS:
        (c,) = _notte(db, key, stars=events.stars(db, tipo)).candidates
        assert c.kind == tipo
    vera, flat = night_plan._bare, []
    monkeypatch.setattr(night_plan, "_bare", lambda *chi: flat.append(chi[-1]) or vera(*chi))
    _notte(db, key)
    _notte(db, key, sky_flats=False)
    assert flat == [True, False]


def test_a_night_with_nobody_is_stamped_and_not_saved(db):
    _, key = _rosso(db)
    n = _notte(db, key)
    vuoto = night_plan.opened(db, n)
    assert vuoto.blocks == () and dt.datetime.fromisoformat(vuoto.changed_at)
    assert night_plan.load(db, n.key) is None


def test_without_start_or_end_there_is_no_event(db, monkeypatch):
    _, key = _rosso(db)
    _pianeta(db)
    monkeypatch.setattr(events.night_compose, "bounds", lambda *_: None)
    assert _notte(db, key).candidates == ()


def test_the_light_time_is_taken_at_midnight(db):
    _, key = _rosso(db)
    sky = _notte(db, key).sky
    assert events._middle(sky) - sky.frame.window_start == 12 * ORA


def test_the_telescope_never_keeps_a_minimum_out(db):
    _, key = _rosso(db)
    _stella(db, "RZ Cas", MEZZANOTTE, dove=CIRCOMPOLARE)
    _diametro(db, 10.0)
    assert [c.name for c in _notte(db, key).candidates] == ["RZ Cas"]


def test_urgent_transits_then_minima_then_the_others_and_those_shot_last(db):
    _, key = _rosso(db)
    _stella(db, "RZ Cas", MEZZANOTTE, dove=CIRCOMPOLARE)
    for nome, campi in {
        "basso": {},
        "medio": {"priority": "medium"},
        "alto seguito": {"priority": "high", "recent": 9},
        "alto": {"priority": "high", "recent": 1},
        "allarme": {"priority": "alert"},
        "ripreso": {"priority": "alert"},
        "ripreso prima": {},
    }.items():
        _pianeta(db, nome, **campi)
    for nome, sera in (("ripreso", "2026-12-20"), ("ripreso prima", "2026-12-10")):
        db.execute("INSERT INTO research_done VALUES ('transito', ?, 'x', ?)", (nome, sera))
    n = _notte(db, key)
    ordine = ["allarme", "alto", "alto seguito", "RZ Cas", "medio", "basso"]
    assert [c.name for c in n.candidates] == [*ordine, "ripreso prima", "ripreso"]
    assert n.offered == n.candidates  # un pianeta serve ancora


def test_a_transit_covered_by_the_frames_is_shot_and_stays_in_the_plans(db):
    rig, key = _rosso(db)
    _pianeta(db)
    piano = night_plan.opened(db, _notte(db, key))
    meta = {"block": "transito", "object_name": "X-1b", "setup_id": rig}
    announced_arrival.arrive(db, _posa(MEZZANOTTE, id="a", **meta))
    assert db.execute("SELECT COUNT(*) FROM research_done").fetchone()[0] == 0  # solo la meta' dopo
    announced_arrival.arrive(db, _posa(MEZZANOTTE - 2 * ORA, id="b", **meta))
    (r,) = [tuple(r) for r in db.execute("SELECT kind, name, night_date FROM research_done")]
    assert r == ("transito", "X-1b", GIORNO)
    n = _notte(db, key)
    assert night_plan.live(n, night_plan.load(db, n.key))[0] == list(piano.blocks)
    (p,) = research_view.page(n, piano)["proposals"]
    assert (p["done"], p["planned"]) == (GIORNO, True)


def test_a_planet_shot_tonight_stays_in_tomorrow_s_plan(db):
    rig, key = _rosso(db)
    _pianeta(db, period_d=1.0, t0_jd=_bjd_tdb(MEZZANOTTE, CIRCOMPOLARE))
    domani = night_plan.research(db, key, home_site(db), "2026-12-25")
    assert [b.kind for b in night_plan.opened(db, domani).blocks] == ["transito"]
    meta = {"block": "transito", "object_name": "X-1b", "setup_id": rig}
    for k in (-2, 0):
        announced_arrival.arrive(db, _posa(MEZZANOTTE + k * ORA, id=str(k), **meta))
    assert db.execute("SELECT COUNT(*) FROM research_done").fetchone()[0] == 1
    assert [b.kind for b in night_plan.load(db, domani.key).blocks] == ["transito"]


def test_the_page_says_what_exoclock_says(db):
    _, key = _rosso(db)
    _pianeta(db, oc_min=-12.0, priority="alert")
    n = _notte(db, key)
    piano = night_plan.opened(db, n)
    p = research_view.page(n, piano)
    (r,), (b,) = p["proposals"], p["blocks"]
    assert (r["kind"], b["kind"], r["last_year"], r["done"]) == ("transito", "transito", None, None)
    pianeta = r["planet"]
    assert pianeta == b["planet"]
    assert pianeta.pop("depth_mmag") == pytest.approx(20)
    assert pianeta == {
        "priority": "alert", "recent": 3, "oc_min": -12.0, "aperture_mm": 127.0,
        "aperture_known": True,
    }  # fmt: skip
    durata = dt.datetime.fromisoformat(r["last"]) - dt.datetime.fromisoformat(r["first"])
    assert _min(durata) == pytest.approx(204, abs=0.1)
    assert (p["gap"], p["transit_gap"]) == (events.Gap.NO_LIST, None)


@pytest.mark.parametrize("scritto", ["X-1b", "x-1 b", "X1B"])
def test_a_planet_is_found_however_its_name_is_written(db, scritto):
    _, key = _rosso(db)
    _pianeta(db)
    n = _notte(db, key)
    r = research_search.search(db, n, night_plan.Saved((), None, "", ""), scritto)
    assert (r["name"], r["tonight"]["kind"], r["miss"]) == ("X-1b", "transito", None)
    assert r["kind"] == "transito"


def test_a_planet_out_of_reach_says_the_telescope(db):
    _, key = _rosso(db)
    _pianeta(db)
    _diametro(db, 80.0)
    r = research_search.search(db, _notte(db, key), night_plan.Saved((), None, "", ""), "X-1b")
    assert (r["miss"], r["minimum"], r["next"]) == (events.Miss.APERTURE, None, None)


def test_the_next_transit_is_looked_for_as_a_minimum_s(db):
    _, key = _rosso(db)
    dopo = MEZZANOTTE + 12 * ORA
    _pianeta(db, period_d=3.3, t0_jd=_bjd_tdb(dopo, CIRCOMPOLARE))
    r = research_search.search(db, _notte(db, key), night_plan.Saved((), None, "", ""), "X-1b")
    assert r["miss"] == events.Miss.DAY
    prossimo = _ora(r["next"])
    assert dopo < prossimo < dopo + 40 * 24 * ORA


# ---------------------------------------------------------------- il plugin


def _chiedi(client, rig, **altro):
    casa = {"lat": 45.5455, "lon": 11.5354}
    corpo = {"setup_id": rig, "notte": "ricerca", "night_id": GIORNO, "nina": casa, **altro}
    r = client.post(PIANO, json=corpo)
    assert r.status_code == 200, r.text
    return r.json()


def _ora(testo):
    return dt.datetime.fromisoformat(testo)


def test_the_plugin_gets_when_to_prepare_and_the_exposure_s_limits(client, db):
    """notte-col-plugin.md par. 6: `inizio` e' il primo frame, prima si punta e si misura."""
    rig, _ = _rosso(db)
    _pianeta(db)
    db.commit()
    piano = _chiedi(client, rig, tipi=["transito"])
    (b,) = piano["blocchi"]
    assert (b["tipo"], b["nome"], b["guida"], b["flip"]) == ("transito", "X-1b", True, False)
    assert b["fasce"][0]["inizio"] == b["inizio"]
    # tre ore in 50 punti: 216 s; quattro prove di quella posa, piu' puntamento e fuoco
    assert (b["posa_max_s"], b["picco_pct"]) == (216, 45)
    prima = _ora(b["inizio"]) - _ora(b["preparazione"])
    assert prima == dt.timedelta(minutes=6, seconds=4 * 216)
    assert piano["avvisi"] == [a for a in piano["avvisi"] if "transiti" not in a]
    avvio = _ora(piano["notte"]["avvio"]["ora_utc"].replace("Z", "+00:00"))
    assert avvio + 10 * MIN <= _ora(b["preparazione"])


def test_an_exposure_by_hand_keeps_a_second_over_it(client, db):
    rig, key = _rosso(db)
    _pianeta(db)
    n = _notte(db, key)
    (b,) = night_plan.opened(db, n).blocks
    night_plan.act(db, n, night_plan.Action.EXPOSURE, night_plan.Ask(b.id, exposure_s=400))
    db.commit()
    (b,) = _chiedi(client, rig)["blocchi"]
    assert (b["fasce"][0]["righe"][0]["posa_s"], b["posa_max_s"]) == (400, 401)


def test_the_preparation_waits_for_the_setup_to_be_ready(client, db):
    """La camera si raffredda per cinque ore: il primo frame e' subito dopo, senza altro tempo."""
    rig, key = _rosso(db, cool_min=300)
    n = _notte(db, key)
    primo = n.sky.at(events.night_compose.bounds(n.sky, n.timing)[0])
    _pianeta(db, meta=primo + 125 * MIN)
    db.commit()
    (b,) = _chiedi(client, rig)["blocchi"]
    assert _ora(b["inizio"]) == primo
    assert _ora(b["preparazione"]) == primo - 6 * MIN


@pytest.mark.parametrize("ra", [50.0, 54.0])
def test_the_preparation_waits_for_the_end_of_the_flip_s_zone(client, db, ra):
    """`flip: false`: il plugin non deve puntare a est e passare il meridiano senza flip."""
    rig, key = _rosso(db)
    _pianeta(db, dove=(ra, 50.0))
    meridiano = _notte(db, key).candidates[0].transit
    db.commit()
    (b,) = _chiedi(client, rig)["blocchi"]
    assert b["flip"] is False
    dopo = _ora(b["preparazione"]) - (meridiano + 10 * MIN)  # `flip_max_min`
    assert dt.timedelta() < dopo <= dt.timedelta(seconds=1)
    assert _ora(b["preparazione"]).microsecond == 0
    assert _ora(b["inizio"]) - _ora(b["preparazione"]) >= 6 * MIN


def test_a_meridian_after_the_series_does_not_hold_the_preparation(client, db):
    rig, key = _rosso(db)
    _pianeta(db, dove=(135.0, 50.0))
    c = _notte(db, key).candidates[0]
    assert c.transit > c.event.end
    db.commit()
    (b,) = _chiedi(client, rig)["blocchi"]
    prima = _ora(b["inizio"]) - _ora(b["preparazione"])
    assert (b["flip"], prima) == (False, dt.timedelta(minutes=6, seconds=4 * 216))


def _alla_stessa_ora(db):
    """Un transito di priorita' bassa e un minimo che, senza `tipi`, gli prende il posto."""
    rig, key = _rosso(db)
    _pianeta(db, ore=1.0)
    _stella(db, "RZ Cas", MEZZANOTTE, dove=CIRCOMPOLARE)
    db.commit()
    return rig, key


def test_the_first_plan_gives_the_kinds_asked_their_place_first(client, db):
    """notte-col-plugin.md par. 4: chi chiede solo i transiti li riceve; il resto va attorno."""
    rig, key = _alla_stessa_ora(db)
    _stella(db, "U Cep", MEZZANOTTE + 270 * MIN, dove=CIRCOMPOLARE, eclisse_h=0.5)
    db.commit()
    piano = _chiedi(client, rig, tipi=["transito"])
    assert [b["tipo"] for b in piano["blocchi"]] == ["transito"]
    assert not [a for a in piano["avvisi"] if "tipi chiesti" in a]
    salvato = night_plan.load(db, _notte(db, key).key)
    assert [b.kind for b in salvato.blocks] == ["transito", "minimo"]


def test_a_saved_plan_without_the_kinds_asked_says_what_to_do(client, db):
    rig, _ = _alla_stessa_ora(db)
    assert [b["tipo"] for b in _chiedi(client, rig)["blocchi"]] == ["minimo"]
    piano = _chiedi(client, rig, tipi=["transito"])
    assert piano["blocchi"] == []
    assert research_words.NONE_ASKED in piano["avvisi"]
    assert research_words.NONE_ASKED not in _chiedi(client, rig, tipi=["minimo"])["avvisi"]
    # nessuna cometa da mettere: «Rifai» non servirebbe
    assert research_words.NONE_ASKED not in _chiedi(client, rig, tipi=["cometa"])["avvisi"]


def test_minima_all_shot_are_said_unless_the_plan_has_one(db):
    _, key = _rosso(db)
    _stella(db, "RZ Cas", MEZZANOTTE - 3 * ORA, dove=CIRCOMPOLARE)
    _pianeta(db, meta=MEZZANOTTE + 3 * ORA, ore=1.0)
    n = _notte(db, key)
    minimo, transito = planned(n, night_plan.opened(db, n))[0]
    db.execute("INSERT INTO research_done VALUES ('minimo', 'RZ Cas', 'x', ?)", (GIORNO,))
    n = _notte(db, key)
    fatti = ["Niente minimi: quelli di stanotte sono gia' fatti."]
    assert research_words._no_minimum(n, [transito]) == fatti
    assert research_words._no_minimum(n, [transito, minimo]) == []


def test_the_preparation_waits_for_the_block_before(client, db):
    rig, key = _rosso(db)
    _pianeta(db, meta=MEZZANOTTE + 190 * MIN, ore=1.0)
    _stella(db, "RZ Cas", MEZZANOTTE - 70 * MIN, dove=CIRCOMPOLARE)
    db.commit()
    minimo, transito = _chiedi(client, rig)["blocchi"]
    assert (minimo["tipo"], transito["tipo"]) == ("minimo", "transito")
    vuoto = _ora(transito["inizio"]) - _ora(minimo["fine"])
    attesa = min(vuoto, dt.timedelta(minutes=6, seconds=4 * 72))
    assert _ora(transito["inizio"]) - _ora(transito["preparazione"]) == attesa
    assert "preparazione" not in minimo or minimo["preparazione"] is None


def test_the_words_for_the_transits(db):
    _, key = _rosso(db)
    n = _notte(db, key)

    def dice(**campi):
        return research_words._no_transit(replace(n, **campi), [])

    assert dice() == ["Manca l'elenco degli esopianeti: scaricalo in AstroLog, Ricerca."]
    assert dice(transit_gap=events.Gap.NOT_ASKED) == []
    assert dice(transit_gap=None) == ["Niente transiti: stanotte nessuno si riprende per intero."]
    assert dice(transit_gap=events.Gap.NO_FILTER) == [
        "Niente transiti: serve un filtro R o L nella ruota del setup."
    ]
    assert "da confermare in Attrezzatura" in dice(transit_gap=events.Gap.WAITING)[0]
    _pianeta(db)
    assert research_words._no_transit(_notte(db, key), []) == []


def test_an_unwritten_diameter_is_said_to_the_plugin_until_one_is_added(db):
    _, key = _rosso(db)
    _diametro(db, None)
    chi = _pianeta(db)
    n = _notte(db, key)
    (frase,) = research_words._no_transit(n, [])
    assert frase == (
        "Niente transiti nel piano: scrivi il diametro del telescopio in Attrezzatura, o"
        " aggiungili a mano in AstroLog, Ricerca."
    )
    (c,) = n.candidates
    messo = night_plan.Ask(project_id=chi, panel=c.panel, kind="transito")
    blocchi, _ = planned(n, night_plan.act(db, n, night_plan.Action.ADD, messo))
    assert research_words._no_transit(n, blocchi) == []


def test_the_preparation_is_always_before_the_first_frame(db):
    """Nessun tempo di puntamento scritto e un blocco attaccato prima: resta un secondo."""
    _, key = _rosso(db, slew_min=0, focus_min=0)
    _pianeta(db)
    n = _notte(db, key)
    (p,) = planned(n, night_plan.opened(db, n))[0]
    pronta = night_answer._measured(n, p, p.block.start)["preparazione"]
    assert p.block.start - _ora(pronta) == dt.timedelta(seconds=1)


def test_nobody_asked_for_planets_never_downloaded(db):
    """Senza `tipi` un elenco mai chiesto non e' un avviso; col minimo solo, nemmeno."""
    _, key = _rosso(db)
    n, saved = _notte(db, key), night_plan.Saved((), None, "", "")
    for tipi in (None, ["minimo"]):
        assert research_words.asked(n, saved, tipi, [])[0].transit_gap == events.Gap.NOT_ASKED
    assert research_words.asked(n, saved, ["transito"], [])[0].transit_gap == events.Gap.NO_LIST


def test_the_page_adds_a_transit_by_its_kind(client, db):
    """La stella 1 e il pianeta 2: numeri di un elenco solo, il tipo dice quale."""
    rig, key = _rosso(db)
    night_setup.write(db, key, TEMPI)
    chi = _pianeta(db)
    db.commit()

    def chiedi(**altro):
        r = client.post(RICERCA, json={"setup_id": rig, "night_id": GIORNO, **altro})
        return r.json() if r.status_code == 200 else r.json()["detail"]["code"]

    p = chiedi()
    (b,) = p["blocks"]
    assert chiedi(action="put", block_id=b["id"], start=b["start"]) == "fixed_hour"
    assert chiedi(action="remove", block_id=b["id"])["blocks"] == []
    questo = {"star_id": chi, "cycle": p["proposals"][0]["cycle"]}
    assert chiedi(action="add", **questo) == "candidate_not_found"
    assert len(chiedi(action="add", kind="transito", **questo)["blocks"]) == 1
    assert chiedi(action="redo", kinds=["minimo"])["blocks"] == []
