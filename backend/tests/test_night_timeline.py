"""La linea del tempo della pagina del Piano della notte (piano-della-notte.md, "La linea del
tempo"): le notti della striscia, l'asse, le fasce del cielo, la Luna, la curva del blocco, i pezzi
di avvio, cambio e chiusura, la Luna per banda delle proposte, il verdetto della notte."""

import datetime as dt
import json
from dataclasses import replace

import numpy as np
import pytest

from astrolog.api.weather import summary_of
from astrolog.clock import midnight_of
from astrolog.db import config
from astrolog.db.connect import connect
from astrolog.ephemeris import moon, sun
from astrolog.levels import MoonRule
from astrolog.site_of import home_site
from astrolog.spine import (
    night_answer,
    night_block,
    night_compose,
    night_plan,
    night_timeline,
    night_view,
)
from astrolog.spine.night_compose import Block
from astrolog.spine.night_plan import Action, Ask
from astrolog.spine.night_setup import write as write_night
from astrolog.spine.night_setup import write_profile
from group_bench import luogo
from night_bench import M31, M42, progetto, riga, setup

NOTTE = "2026-12-12"
TEMPI = {"cool_s": 600, "unpark_s": 60, "open_s": 0, "slew_s": 180, "focus_s": 180}
TEMPI |= {"park_s": 60, "close_s": 0, "warm_s": 300, "flat_on": True, "flat_s": 300}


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


def _notte(conn, *progetti, tempi=TEMPI, giorno=NOTTE):
    _, key = setup(conn)
    write_night(conn, key, tempi)
    write_profile(
        conn, key, {"flat_panel": True}
    )  # flats with the panel at the end, not at dawn on the sky
    for centro, slug, filtri in progetti:
        p = progetto(conn, key, centro, slug=slug)
        for f in filtri:
            riga(conn, p, f, 20)
    site = home_site(conn)
    assert site is not None
    return night_plan.night(conn, key, site, giorno)


def _pagina(conn, n):
    saved = night_plan.act(conn, n, Action.REDO, Ask())
    return night_answer.page(n, saved, True), saved


def _t(s):
    return dt.datetime.fromisoformat(s)


def test_the_strip_holds_seven_nights_from_tonight():
    notti = night_timeline.nights("2026-12-30", 7)
    assert notti == [
        "2026-12-30", "2026-12-31", "2027-01-01", "2027-01-02", "2027-01-03", "2027-01-04",
        "2027-01-05",
    ]  # fmt: skip


def test_the_axis_is_the_chart_window_of_the_app_and_the_bands_fill_it(conn):
    n = _notte(conn, (M42, "m-42", "l"))
    pagina, _ = _pagina(conn, n)
    finestra = sun.chart_window(n.sky.frame.bands)
    assert finestra is not None
    asse = pagina["axis"]
    assert _t(asse["start"]) == finestra.starts_at
    assert _t(asse["end"]) == finestra.ends_at
    fasce = pagina["sky_bands"]
    assert fasce[0]["starts_at"] == asse["start"]
    assert fasce[-1]["ends_at"] == asse["end"]
    for a, b in zip(fasce, fasce[1:], strict=False):
        assert a["ends_at"] == b["starts_at"]
    assert "dark" in {f["kind"] for f in fasce}


def test_the_moon_track_covers_the_axis_and_counts_above_its_floor(conn):
    n = _notte(conn, (M42, "m-42", "l"))
    pagina, _ = _pagina(conn, n)
    luna = pagina["moon"]
    assert 0 <= luna["illumination_pct"] <= 100
    assert luna["lit_side"] in ("left", "right")
    punti = luna["track"]
    assert _t(punti[0]["at"]) >= _t(pagina["axis"]["start"])
    assert _t(punti[-1]["at"]) <= _t(pagina["axis"]["end"])
    pavimento = config.moon_rule(config.read(conn)).floor_deg
    for p in punti:
        assert p["counts"] == (p["alt_deg"] > pavimento)


def test_a_block_carries_its_altitude_from_start_to_end(conn):
    n = _notte(conn, (M42, "m-42", "l"))
    pagina, _ = _pagina(conn, n)
    blocco = next(b for b in pagina["blocks"] if b["kind"] == "oggetto")
    curva = blocco["altitude"]
    assert curva[0]["at"] == blocco["start"]
    assert curva[-1]["at"] == blocco["end"]
    assert all(p["deg"] > 0 for p in curva)
    if blocco["transit"] is not None:  # the curve's top sits by the transit
        alto = max(curva, key=lambda p: p["deg"])
        assert abs(_t(alto["at"]) - _t(blocco["transit"])) <= dt.timedelta(minutes=5)


def test_a_block_says_its_transit_only_when_it_falls_inside(conn):
    n = _notte(conn, (M42, "m-42", "l"))
    _, saved = _pagina(conn, n)
    b = next(x for x in saved.blocks if x.kind == "oggetto")
    c = n.candidate(b)
    assert c is not None and c.transit is not None
    prima = replace(
        b, start=c.transit - dt.timedelta(hours=2), end=c.transit - dt.timedelta(hours=1)
    )
    for blocco, dentro in (
        (prima, False),
        (replace(prima, end=c.transit + dt.timedelta(hours=1)), True),
    ):
        pagina = night_answer.page(n, replace(saved, blocks=(blocco,)), True)
        assert (pagina["blocks"][0]["transit"] is not None) == dentro


def test_start_change_and_close_are_drawn_with_their_written_steps(conn):
    n = _notte(conn, (M42, "m-42", ("l", "ha")), (M31, "m-31", ("l",)))
    pagina, _ = _pagina(conn, n)
    parti = pagina["parts"]
    avvio, chiusura = parti[0], parti[-1]
    assert avvio["kind"] == "start"
    assert avvio["start"] == pagina["start"]["at"]
    # open written 0: no roof, no step
    assert [(s["step"], s["s"]) for s in avvio["steps"]] == [("cool", 600), ("unpark", 60)]
    assert _t(avvio["end"]) - _t(avvio["start"]) == dt.timedelta(minutes=11)
    cambi = [p for p in parti if p["kind"] == "change"]
    blocchi = pagina["blocks"]
    assert len(cambi) == len(blocchi)
    for c, b in zip(cambi, blocchi, strict=True):
        assert c["end"] == b["start"]
        assert [(s["step"], s["s"]) for s in c["steps"]] == [("slew", 180), ("focus", 180)]
    assert chiusura["kind"] == "close"
    assert chiusura["start"] == max(b["end"] for b in blocchi)
    passi = [(s["step"], s["s"], s["n"]) for s in chiusura["steps"]]
    assert passi == [("park", 60, None), ("flat", 600, 2), ("warm", 300, None)]


def test_a_part_without_written_times_says_its_steps_and_is_not_drawn(conn):
    """Tavola v100 `passi`: con i tempi non scritti Avvio e Chiusura dicono i passi senza
    minuti; la linea del tempo disegna solo cio' che ha minuti."""
    n = _notte(conn, (M42, "m-42", "l"), tempi={"slew_s": 180})
    pagina, _ = _pagina(conn, n)
    parti = {p["kind"]: p for p in pagina["parts"]}
    assert set(parti) == {"start", "change", "close"}
    avvio, chiusura = parti["start"], parti["close"]
    assert not avvio["written"] and avvio["start"] == avvio["end"]
    assert [(s["step"], s["s"]) for s in avvio["steps"]] == [
        ("cool", None), ("open", None), ("unpark", None),
    ]  # fmt: skip  # tavola v100: «raffreddamento · apre il tetto · unpark»
    assert [s["step"] for s in chiusura["steps"]] == ["park", "close", "warm"]
    assert parti["change"]["written"]
    # tavola v100 `tempi`: l'elenco nell'ordine di Impostazioni, flat compresi
    assert pagina["missing_times"] == [
        "cool_s", "unpark_s", "open_s", "park_s", "close_s", "warm_s", "focus_s",
        "filter_s", "dither_s", "download_s", "focus_every_h", "flip_s", "flat_s",
    ]  # fmt: skip


def test_a_proposal_with_broadband_rows_says_from_when_only_narrowband(conn):
    """Tavola v100 `metr.nota`: «dalle 23:43 solo banda stretta» / «tutta la notte»; solo per
    chi ha righe larghe. Il 27/12 la Luna sorge vicina a M 42."""
    n = _notte(conn, (M42, "m-42", ("l", "ha")), (M31, "m-31", ("ha",)), giorno="2026-12-27")
    larga = lambda p: any(f["filter_key"] == "l" for f in p["to_shoot"])  # noqa: E731
    tutte = night_view.proposals(n, [])
    proposta, solo_ha = sorted(tutte, key=lambda p: not larga(p))
    assert proposta["narrow_from"] is not None
    buio = next(b for b in n.sky.frame.bands if b.kind == sun.Sky.DARK)
    assert _t(proposta["narrow_from"]) >= buio.starts_at
    assert isinstance(proposta["narrow_all_night"], bool)
    assert solo_ha["narrow_from"] is None and not solo_ha["narrow_all_night"]


def test_a_proposal_says_its_moon_pill_whole(conn):
    n = _notte(conn, (M42, "m-42", ("l", "ha")))
    (proposta,) = night_view.proposals(n, [])
    bande = proposta["moon_bands"]
    assert proposta["moon_ok"] == all(b["moon_ok"] for b in bande)
    assert proposta["moon_deg"] == bande[0]["moon_deg"]


def test_the_moon_pill_bands_follow_the_rows_and_name_the_narrow_filter(conn):
    """Tavola v100 `lunaPill`: «Luna a 52° · Hα sì · larga no», le bande nell'ordine delle righe
    (DISPLAY_ORDER, come «da riprendere»), la stretta col nome del suo primo filtro."""
    conn.execute("INSERT INTO filters(name, passband, created_at) VALUES('OIII', 'OIII', 'ora')")
    n = _notte(conn, (M42, "m-42", ("oiii", "ha", "l")))
    (proposta,) = night_view.proposals(n, [])
    bande = proposta["moon_bands"]
    assert [b["band"] for b in bande] == ["broad", "narrow", "oiii"]
    assert [b["filter"] for b in bande] == [None, "Ha", None]


def test_the_page_says_whether_the_plan_can_be_composed(conn):
    n = _notte(conn, (M42, "m-42", "l"))
    pagina, _ = _pagina(conn, n)
    assert pagina["can_compose"] == (pagina["totals"]["dark_s"] > 0 and bool(pagina["proposals"]))
    assert pagina["can_compose"]


def test_a_proposal_says_the_moon_distance_and_what_its_band_needs(conn):
    n = _notte(conn, (M42, "m-42", ("l", "ha")))
    (proposta,) = night_view.proposals(n, [])
    bande = {b["band"]: b for b in proposta["moon_bands"]}
    larga, stretta = bande["broad"], bande["narrow"]
    assert larga["moon_deg"] is not None  # the Moon is up in the night of the 12th
    assert stretta["moon_deg"] == larga["moon_deg"]
    assert larga["need_deg"] > stretta["need_deg"]
    for b in (larga, stretta):
        assert b["moon_ok"] == (b["moon_deg"] >= b["need_deg"])


def test_a_dropped_proposal_lasts_what_it_has_to_shoot_two_hours_at_most(conn):
    n = _notte(conn, (M42, "m-42", ("l", "ha")))
    (proposta,) = night_view.proposals(n, [])
    resto = sum(f["s"] for f in proposta["to_shoot"])
    assert proposta["drop_s"] == min(resto, 2 * 3600)


def test_the_night_verdict_is_the_meteo_summary_or_nothing(conn):
    site = home_site(conn)
    assert site is not None
    assert summary_of(conn, site.id, NOTTE) is None
    riassunto = {"verdict": "marginal", "exposure_s": 9000, "dark_s": 36000, "other": 1}
    conn.execute(
        "INSERT INTO weather_view(site_id, night_date, model, fetched_at, hours_json, summary_json)"
        " VALUES (?, ?, ?, 'ora', '[]', ?)",
        (site.id, NOTTE, config.read(conn).weather_model, json.dumps(riassunto)),
    )
    assert summary_of(conn, site.id, NOTTE) == riassunto


def test_every_filter_row_carries_its_passband_for_the_colour(conn):
    n = _notte(conn, (M42, "m-42", ("l", "ha")))
    pagina, _ = _pagina(conn, n)
    atteso = {"l": "L", "ha": "HA"}
    (proposta,) = pagina["proposals"]
    assert {f["filter_key"]: f["passband"] for f in proposta["to_shoot"]} == atteso
    blocco = next(b for b in pagina["blocks"] if b["kind"] == "oggetto")
    for fascia in blocco["bands"]:
        for r in fascia["rows"]:
            assert r["passband"] == atteso[r["filter_key"]]
    assert {r["passband"] for r in blocco["count"]["rows"]} <= set(atteso.values())


def test_a_count_row_says_its_seconds_for_the_bar_of_the_block(conn):
    n = _notte(conn, (M42, "m-42", ("l", "ha")))
    pagina, _ = _pagina(conn, n)
    blocco = next(b for b in pagina["blocks"] if b["kind"] == "oggetto")
    for r in blocco["count"]["rows"]:
        assert r["length_s"] == round(r["frames"] * r["exposure_s"])


def test_each_project_has_a_colour_of_the_palette_in_the_proposals_order(conn):
    n = _notte(conn, (M42, "m-42", "l"), (M31, "m-31", "l"))
    pagina, _ = _pagina(conn, n)
    colori = {p["project_id"]: p["colour"] for p in pagina["proposals"]}
    assert [p["colour"] for p in pagina["proposals"]] == [0, 1]
    for b in pagina["blocks"]:
        assert b["colour"] == colori[b["project_id"]]


def test_the_shooting_strip_fills_the_dark_by_the_moon_rule(conn):
    n = _notte(conn, (M42, "m-42", "l"))
    pagina, _ = _pagina(conn, n)
    tratti = pagina["shooting"]
    buio = [b for b in n.sky.frame.bands if b.kind == sun.Sky.DARK]
    assert tratti and buio
    assert _t(tratti[0]["start"]) == buio[0].starts_at
    assert _t(tratti[-1]["end"]) == buio[-1].ends_at
    for a, b in zip(tratti, tratti[1:], strict=False):
        assert a["kind"] != b["kind"] or a["end"] != b["start"]


def test_the_shooting_strip_turns_narrow_where_a_bright_moon_counts(conn):
    n = _notte(conn, (M42, "m-42", "l"))
    pavimento = config.moon_rule(config.read(conn)).floor_deg
    buio = [b for b in n.sky.frame.bands if b.kind == sun.Sky.DARK]
    sopra = [
        t
        for i, t in enumerate(n.sky.instants)
        if n.sky.moon_alt[i] > pavimento and any(b.starts_at <= t < b.ends_at for b in buio)
    ]
    assert sopra  # the Moon of the 12th is up in some of the dark
    tipi = {x["kind"] for x in night_timeline.shooting(n, MoonRule(0, 0, pavimento))}
    assert tipi == {"narrow", "broad"} or tipi == {"narrow"}
    tipi = {x["kind"] for x in night_timeline.shooting(n, MoonRule(0, 101, pavimento))}
    assert "marginal" in tipi and "narrow" not in tipi
    tipi = {x["kind"] for x in night_timeline.shooting(n, MoonRule(101, 101, pavimento))}
    assert tipi == {"broad"}


def test_a_proposal_closing_says_the_weeks_left_in_its_good_months():
    assert night_view.closes_weeks("2026-12-12", True) == 3  # 20 nights to the 31st
    assert night_view.closes_weeks("2026-12-25", True) == 1
    assert night_view.closes_weeks("2026-12-12", False) is None


def test_a_block_count_sums_its_parts_and_says_the_time_left_empty(conn):
    """Collaudo 21/12: «→ 2 h 50» con parti da 1 h 56 mentiva; il totale e' il conto delle parti,
    il vuoto si dice a parte."""
    n = _notte(conn, (M42, "m-42", ("l", "ha")))
    pagina, _ = _pagina(conn, n)
    for b in (b for b in pagina["blocks"] if b["kind"] == "oggetto"):
        c = b["count"]
        parti = sum(r["length_s"] for r in c["rows"])
        for k in ("dither", "download", "filter_change", "autofocus"):
            parti += c[k]["n"] * c[k]["s"] if c[k] else 0
        parti += c["flip_s"] or 0
        assert c["used_s"] == round(parti)
        assert c["idle_s"] == c["length_s"] - c["used_s"] >= 0


def test_add_says_why_it_cannot_place_a_proposal(conn):
    """Collaudo 21/12: «togli o accorcia un blocco» solo quando il tempo libero ha ore adatte ma
    corte; gia' nel piano e mai adatto nel tempo libero sono altri rifiuti."""
    n = _notte(conn, (M42, "m-42", "l"), (M31, "m-31", "l"))
    m42 = next(c for c in n.candidates if c.lines and "42" in c.name)
    altro = next(c for c in n.candidates if c.lines and c is not m42)
    lo, hi = night_compose.bounds(n.sky, n.rules.timing)
    ask = Ask(project_id=m42.project_id)

    def blocco(i, j):
        return Block(f"b{i}", "oggetto", altro.project_id, 0, n.sky.at(i), n.sky.at(j))

    with pytest.raises(night_plan.PlanError) as e:
        night_plan.act(conn, n, Action.REDO, Ask())
        night_plan.act(conn, n, Action.ADD, ask)
    assert e.value.code == "in_plan"
    with pytest.raises(night_plan.PlanError) as e:
        night_plan._add(n, [blocco(lo, hi)], ask)
    assert e.value.code == "not_up"
    up = [i for i in range(lo, hi) if m42.allowed[i].any()]
    with pytest.raises(night_plan.PlanError) as e:
        night_plan._add(n, [blocco(lo, up[0]), blocco(up[0] + 2, hi)], ask)
    assert e.value.code == "no_room"


def test_why_not_says_in_plan_and_not_up_where_only_the_object_s_hours_are_taken(conn):
    """Gia' nel piano anche quando il piano e' solo lui; il tempo libero senza ore adatte e'
    `not_up`, anche se l'oggetto e' adatto altrove (sotto un blocco)."""
    n = _notte(conn, (M42, "m-42", "l"), (M31, "m-31", "l"))
    m42 = next(c for c in n.candidates if "42" in c.name)
    altro = next(c for c in n.candidates if c is not m42)
    keys = {(m42.project_id, m42.panel)}
    lo, hi = night_compose.bounds(n.sky, n.rules.timing)
    suo = Block("a", "oggetto", m42.project_id, m42.panel, n.sky.at(lo), n.sky.at(hi))
    assert night_plan._why_not(n, [suo], [m42], keys) == "in_plan"
    up = [i for i in range(lo, hi) if m42.allowed[i].any()]
    assert up and up[0] > lo  # M 42 rises after the dark starts
    dopo = Block("b", "oggetto", altro.project_id, 0, n.sky.at(up[0]), n.sky.at(hi))
    assert night_plan._why_not(n, [dopo], [m42], keys) == "not_up"


def test_add_refuses_when_the_rules_place_only_the_stars_of_the_proposal(conn, monkeypatch):
    n = _notte(conn, (M42, "m-42", "l"))
    (c,) = n.candidates
    stelle = Block("s", "stelle", c.project_id, 0, n.sky.at(0), n.sky.at(3))
    monkeypatch.setattr(night_compose, "fill", lambda _sky, _c, blocks, _r: [*blocks, stelle])
    with pytest.raises(night_plan.PlanError):
        night_plan._add(n, [], Ask(project_id=c.project_id))


def test_opened_with_nothing_to_shoot_is_stamped_now_and_not_saved(conn, monkeypatch):
    monkeypatch.setattr(night_plan, "now_iso", lambda: "2026-12-12T15:00:00.000Z")
    n = _notte(conn, (M42, "m-42", ()))
    assert n.candidates == ()
    aperto = night_plan.opened(conn, n)
    assert aperto == night_plan.Saved((), None, "2026-12-12T15:00:00.000Z", None)
    assert night_plan.load(conn, n.key) is None


def test_a_block_off_the_grid_draws_its_altitude_from_its_own_edges(conn):
    n = _notte(conn, (M42, "m-42", "l"))
    (c,) = n.candidates
    _, saved = _pagina(conn, n)
    b = next(x for x in saved.blocks if x.kind == "oggetto")
    fuori = replace(b, start=b.start + dt.timedelta(minutes=1), end=b.end + dt.timedelta(minutes=1))
    (p,), _ = night_view.planned(n, replace(saved, blocks=(fuori,)))
    s, e = n.sky.index(fuori.start), n.sky.index(fuori.end)
    assert night_view.at(n, n.sky.at(s)) != night_view.at(n, fuori.start)
    curva = night_timeline.altitude(n, p)
    assert len(curva) == e - s + 1
    assert curva[0] == {"at": night_view.at(n, fuori.start), "deg": round(float(c.alt[s]), 1)}
    assert curva[-1] == {"at": night_view.at(n, fuori.end), "deg": round(float(c.alt[e]), 1)}
    for i, punto in zip(range(s + 1, e), curva[1:-1], strict=True):
        assert punto == {"at": night_view.at(n, n.sky.at(i)), "deg": round(float(c.alt[i]), 1)}


def test_a_part_of_one_written_second_is_drawn(conn):
    n = _notte(conn, (M42, "m-42", "l"))
    t = n.sky.at(0)
    assert night_timeline._part(n, "start", t, [{"s": 1}])["written"] is True
    assert night_timeline._part(n, "start", t, [{"s": None}])["written"] is False


def test_a_block_says_its_why_and_its_conflicts_with_their_instants(conn):
    """Un blocco del piano che parte con M 42 sotto il pavimento e si accavalla con M 31: il
    perche' (il transito) e i conflitti (sotto, accavallato) col loro istante nel fuso."""
    n = _notte(conn, (M42, "m-42", "l"), (M31, "m-31", "l"))
    m42 = next(c for c in n.candidates if "42" in c.name)
    m31 = next(c for c in n.candidates if c is not m42)
    lo, _ = night_compose.bounds(n.sky, n.rules.timing)
    assert m42.transit is not None
    fine = m42.transit + dt.timedelta(hours=1)
    a = Block("a", "oggetto", m42.project_id, 0, n.sky.at(lo), fine)
    b = Block("b", "oggetto", m31.project_id, 0, n.sky.at(lo), n.sky.at(lo + 12))
    pagina = night_answer.page(n, night_plan.Saved((a, b), None, "ora", None), True)
    blocco = next(x for x in pagina["blocks"] if x["id"] == "a")
    transiti = [w["at"] for w in blocco["why"] if w["kind"] == "transit"]
    assert transiti == [night_view.at(n, m42.transit)]
    giu = next(i for i in range(lo, n.sky.index(fine)) if not m42.up[i])
    conflitti = {x["kind"]: x for x in blocco["conflicts"]}
    assert conflitti["overlap"]["other"] == m31.name
    sotto = conflitti.get("below") or conflitti["horizon"]
    assert sotto["at"] == night_view.at(n, n.sky.at(giu))


def test_the_page_shows_the_flip_zone_only_of_a_block_across_the_meridian(conn):
    tempi = TEMPI | {"flip_s": 240, "flip_pause_min": 5, "flip_max_min": 10}
    n = _notte(conn, (M42, "m-42", ("l",)), tempi=tempi)
    (c,) = n.candidates
    _, saved = _pagina(conn, n)
    b = saved.blocks[0]
    assert c.transit is not None and c.transits_in(b.start, b.end)
    assert night_view.flip_view(n, b, c) == {
        "transit": night_view.at(n, c.transit),
        "start": night_view.at(n, c.transit - dt.timedelta(minutes=5)),
        "end": night_view.at(n, c.transit + dt.timedelta(minutes=10)),
        "length_s": 240,
    }
    prima = replace(b, end=c.transit - dt.timedelta(minutes=30))
    assert night_view.flip_view(n, prima, c) is None
    assert night_view.flip_view(n, b, replace(c, transit=None)) is None


def test_a_block_count_says_each_written_time_and_the_flip_only_across_the_meridian(conn):
    tempi = TEMPI | {"dither_s": 20, "download_s": 3, "filter_s": 8, "focus_every_h": 1}
    n = _notte(conn, (M42, "m-42", ("l", "ha")), tempi=tempi | {"flip_s": 240})
    (c,) = n.candidates
    _, saved = _pagina(conn, n)
    b = next(x for x in saved.blocks if x.kind == "oggetto")
    assert c.transit is not None and c.transits_in(b.start, b.end)
    prima = replace(b, id="p", end=c.transit - dt.timedelta(minutes=30))
    blocchi = night_answer.page(n, replace(saved, blocks=(b, prima)), True)["blocks"]
    conti = {x["id"]: x["count"] for x in blocchi}
    attraverso, senza = conti[b.id], conti["p"]
    assert (attraverso["flip_s"], senza["flip_s"]) == (240, None)
    for conto in (attraverso, senza):
        tempi_scritti = [conto[k]["s"] for k in ("dither", "download", "autofocus")]
        assert tempi_scritti == [20, 3, 180]
        assert min(conto[k]["n"] for k in ("dither", "download", "autofocus")) > 0
        parti = sum(r["length_s"] for r in conto["rows"])
        parti += sum(conto[k]["n"] * conto[k]["s"] for k in ("dither", "download", "autofocus"))
        parti += conto["filter_change"]["n"] * 8 + (conto["flip_s"] or 0)
        assert conto["used_s"] == round(parti)


def test_undo_brings_back_the_plan_before_the_last_fill_and_rounds_keep_it(conn):
    n = _notte(conn, (M42, "m-42", "l"), (M31, "m-31", "l"))
    with pytest.raises(night_plan.PlanError) as e:
        night_plan.act(conn, n, Action.REVERT, Ask())
    assert e.value.code == "nothing_to_undo"
    primo = night_plan.act(conn, n, Action.REDO, Ask()).blocks
    secondo = night_plan.act(conn, n, Action.REDO, Ask())
    assert secondo.before == primo
    b = next(x for x in secondo.blocks if x.kind == "oggetto")
    p = next(x for x in night_view.planned(n, secondo)[0] if x.block == b)
    riga0 = p.bands[0].rows[0][0]
    giro = Ask(block_id=b.id, filter_key=riga0.filter_key, frames=2)
    giri = night_plan.act(conn, n, Action.ROUNDS, giro)
    assert giri.before == primo
    tornato = night_plan.act(conn, n, Action.REVERT, Ask())
    assert (tornato.blocks, tornato.before) == (primo, None)


def test_complete_keeps_the_blocks_put_by_hand_and_redo_composes_again(conn):
    n = _notte(conn, (M42, "m-42", "l"))
    (c,) = n.candidates
    lo, hi = night_compose.bounds(n.sky, n.rules.timing)
    up = [i for i in range(lo, hi) if c.allowed[i].any()]
    a_mano = Ask(project_id=c.project_id, start=n.sky.at(up[0]), end=n.sky.at(up[0] + 12))
    night_plan.act(conn, n, Action.PUT, a_mano)
    assert any(b.by_hand for b in night_plan.act(conn, n, Action.COMPLETE, Ask()).blocks)
    assert not any(b.by_hand for b in night_plan.act(conn, n, Action.REDO, Ask()).blocks)


def test_a_conflict_overlaps_only_another_block_that_shares_some_time(conn):
    n = _notte(conn, (M42, "m-42", "l"))
    (c,) = n.candidates
    lo, _ = night_compose.bounds(n.sky, n.rules.timing)
    up = [i for i, ok in enumerate(c.up) if ok and i >= lo]
    t = [n.sky.at(up[0] + 12 * k) for k in range(4)]
    b = Block("b", "oggetto", c.project_id, 0, t[1], t[2])
    vicini = [(b, "se"), (replace(b, id="p", start=t[0], end=t[1]), "prima")]
    vicini.append((replace(b, id="d", start=t[2], end=t[3]), "dopo"))
    kinds = [x.kind for x in night_block.conflicts(b, c, vicini, n.sky, n.rules)]
    assert "overlap" not in kinds
    sopra = (replace(b, id="s", start=t[0], end=t[3]), "sopra")
    altri = night_block.conflicts(b, c, [sopra], n.sky, n.rules)
    assert [x.other for x in altri if x.kind == "overlap"] == ["sopra"]


def test_under_the_floor_the_conflict_says_horizon_where_the_first_cell_down_is_walled(conn):
    n = _notte(conn, (M42, "m-42", "l"))
    (c,) = n.candidates
    lo, hi = night_compose.bounds(n.sky, n.rules.timing)
    giu = [i for i in range(lo, hi) if not c.up[i]]
    assert len(giu) >= 2
    b = Block("b", "oggetto", c.project_id, 0, n.sky.at(lo), n.sky.at(hi))
    muro = np.zeros_like(c.walled)
    muro[giu[0]] = True
    for walled, kind in ((muro, "horizon"), (np.zeros_like(c.walled), "below")):
        (x,) = night_block.conflicts(b, replace(c, walled=walled), [], n.sky, n.rules)
        assert (x.kind, x.at) == (kind, n.sky.at(giu[0]))


def test_the_moon_conflict_starts_only_nearer_than_the_rule(conn, monkeypatch):
    n = _notte(conn, (M42, "m-42", "l"))
    (c,) = n.candidates
    lo, hi = night_compose.bounds(n.sky, n.rules.timing)
    b = Block("b", "oggetto", c.project_id, 0, n.sky.at(lo), n.sky.at(hi))
    parti = night_block.bands(b, c, n.sky)
    vicina = night_block.moon_nearest_deg(c, lo, hi, n.sky, n.prefs)
    assert vicina is not None
    monkeypatch.setattr(night_block.moon, "avoidance_deg", lambda *_: vicina)
    assert night_block.moon_conflict(c, parti, n.sky, n.prefs) == []
    monkeypatch.setattr(night_block.moon, "avoidance_deg", lambda *_: vicina + 1)
    (x,) = night_block.moon_conflict(c, parti, n.sky, n.prefs)
    assert (x.kind, x.moon_deg, x.need_deg) == ("moon", round(vicina), round(vicina + 1))


def test_a_block_whose_parts_pass_its_length_has_no_idle_time(conn):
    """L'autofocus non si toglie dai giri: con autofocus lunghi le parti passano il blocco."""
    tempi = TEMPI | {"focus_s": 1800, "focus_every_h": 1}
    n = _notte(conn, (M42, "m-42", "l"), tempi=tempi)
    pagina, _ = _pagina(conn, n)
    conto = next(b for b in pagina["blocks"] if b["kind"] == "oggetto")["count"]
    assert conto["used_s"] > conto["length_s"]
    assert conto["idle_s"] == 0


def test_without_sun_bands_there_is_no_timeline(conn):
    n = _notte(conn, (M42, "m-42", "l"))
    senza = replace(n, sky=replace(n.sky, frame=replace(n.sky.frame, bands=())))
    assert night_timeline.axis(senza) is None
    vuota = {"axis": None, "sky_bands": [], "moon": None, "shooting": [], "parts": []}
    assert night_answer._timeline(senza, [], None) == vuota


def test_sky_bands_cut_to_one_band_leave_out_its_touching_neighbours(conn):
    n = _notte(conn, (M42, "m-42", "l"))
    b = n.sky.frame.bands[1]
    (sola,) = night_timeline.sky_bands(n, (b.starts_at, b.ends_at))
    assert sola["kind"] == b.kind.value


def test_the_moon_track_holds_the_grid_inside_the_span_with_its_phase_at_midnight(
    conn, monkeypatch
):
    n = _notte(conn, (M42, "m-42", "l"))
    sky = n.sky
    (fase,) = moon.phases([midnight_of(NOTTE, n.site.timezone)])
    assert night_timeline._lit(n) == fase
    soglia = round(float(sky.moon_alt[5]), 1)
    regola = config.moon_rule(n.prefs)
    monkeypatch.setattr(config, "moon_rule", lambda _p: replace(regola, floor_deg=soglia))
    luna = night_timeline.moon_view(n, (sky.at(3), sky.at(10)))
    attesa = []
    for i in range(3, 11):
        alt = round(float(sky.moon_alt[i]), 1)
        attesa.append({"at": night_view.at(n, sky.at(i)), "alt_deg": alt, "counts": alt > soglia})
    assert luna["track"] == attesa
    assert luna["phase_key"] == fase.phase_key
    assert luna["lit_side"] == moon.lit_side(fase.phase_key, n.site.latitude) == "right"


def test_a_summary_without_its_dark_is_not_a_verdict(conn):
    site = home_site(conn)
    assert site is not None
    conn.execute(
        "INSERT INTO weather_view(site_id, night_date, model, fetched_at, hours_json, summary_json)"
        " VALUES (?, ?, ?, 'ora', '[]', '{\"verdict\": \"go\"}')",
        (site.id, NOTTE, config.read(conn).weather_model),
    )
    assert summary_of(conn, site.id, NOTTE) is None


def test_frames_per_round_written_for_tonight_are_said_changed(conn):
    n = _notte(conn, (M42, "m-42", ("l", "ha")))
    pagina, saved = _pagina(conn, n)
    blocco = next(b for b in pagina["blocks"] if b["kind"] == "oggetto")
    assert blocco["rounds_changed"] is False
    riga0 = blocco["bands"][0]["rows"][0]
    stessi = Ask(block_id=blocco["id"], filter_key=riga0["filter_key"], frames=riga0["per_round"])
    saved = night_plan.act(conn, n, Action.ROUNDS, stessi)
    blocco = next(b for b in night_answer.page(n, saved, True)["blocks"] if b["id"] == blocco["id"])
    assert blocco["rounds_changed"] is False  # written, but as the project's
    altri = Ask(
        block_id=blocco["id"], filter_key=riga0["filter_key"], frames=riga0["per_round"] + 3
    )
    saved = night_plan.act(conn, n, Action.ROUNDS, altri)
    blocco = next(b for b in night_answer.page(n, saved, True)["blocks"] if b["id"] == blocco["id"])
    assert blocco["rounds_changed"] is True
