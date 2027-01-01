"""I metodi di ripresa corretti col passo 46.13.8 (ricerca.md): una posa per filtro, la galassia
sotto la supernova e da sola, i transiti, i NEO a pezzi e col dither, il ricentro."""

import datetime as dt
from dataclasses import replace

import pytest

from astrolog.spine import (
    announced_arrival,
    night_answer,
    night_block,
    night_plan,
    night_setup,
    research_done,
    research_exposure,
    research_formula,
    research_moving,
    research_rounds,
    research_supernovae,
    research_view,
)
from astrolog.spine import research_events as events
from astrolog.spine.planner_create import Filter
from astrolog.spine.research_exposure import Reach
from astrolog.vocab.filters import Passband
from conftest import insert_frame, sky_solved
from test_research_block_edges import _solo
from test_research_blocks import _oggetto
from test_research_events import CIRCOMPOLARE, GIORNO, MEZZANOTTE, _setup, _stella
from test_research_supernovae import (
    RUOTA,
    _elenco,
    _fatta,
    _nomi,
    _notte,
    _poche,  # noqa: F401 - vale da se'
    _riga,
    db,  # noqa: F401 - il database del banco
)
from test_research_tonight import _posa
from test_research_transits import _diametro, _pianeta

MIN = dt.timedelta(minutes=1)


def _vetri(**portate):
    """Un setup con questi filtri e queste portate."""
    return research_rounds.Glasses({b: Filter(b, Passband.B) for b in portate}, portate)


PORTATA = Reach(full_s=0.01, snr_1s=1e6, fwhm_px=3.0)


@pytest.fixture
def regole(db):  # noqa: F811
    _, key = _setup(db, *RUOTA, filter_s=10, download_s=5)
    return _notte(db, key).rules


def test_each_filter_has_its_own_exposure(regole):
    """Il B regge 100 s, il V cento volte meno luce: la posa corta non vale per tutti."""
    vetri = _vetri(V=replace(PORTATA, full_s=0.002), B=PORTATA)
    giri = research_rounds.rounds(vetri, "VB", research_rounds.Star(10.0, 12.6), regole)
    assert (giri.bands, giri.exposures, giri.exposure_s, giri.frames) == (
        ("V", "B"),
        (20, 90),
        20,
        3,
    )
    assert giri.length == 10 * MIN  # 3 x (20 + 90 + 2 x 15) = 420 s
    assert giri.most_s == 85


def test_a_star_with_no_galaxy_behind_is_judged_on_one_frame(regole):
    """A 300 s l'errore e' 0,054 a magnitudine 14,84: un decimo piu' debole non entra da sola."""
    vetri = _vetri(B=replace(PORTATA, full_s=1.0))
    assert research_rounds.rounds(vetri, "B", research_rounds.Star(14.8, 14.8), regole) is not None
    assert research_rounds.rounds(vetri, "B", research_rounds.Star(14.9, 14.9), regole) is None


def test_a_filter_left_out_does_not_stop_the_others(regole):
    """Il primo non e' chiesto, il secondo satura: il terzo resta."""
    vetri = _vetri(R=PORTATA, V=replace(PORTATA, full_s=1e-9), B=PORTATA)
    giri = research_rounds.rounds(vetri, "VB", research_rounds.Star(10.0, 10.0), regole)
    assert giri.bands == ("B",)


def test_the_parts_of_a_block_are_whole_seconds(db):  # noqa: F811
    _, key = _setup(db)
    _oggetto(db)
    n = _notte(db, key)
    (c,) = n.candidates
    b = night_plan.Block("x", "neo", 1, 0, MEZZANOTTE, MEZZANOTTE + dt.timedelta(seconds=100))
    p = night_answer.Planned(b, replace(c, moving=replace(c.moving, parts=3)), [])
    pezzi = night_answer._in_parts(n, p, {"fasce": []}, dt.timedelta())
    lunghi = [
        dt.datetime.fromisoformat(x["fine"]) - dt.datetime.fromisoformat(x["inizio"]) for x in pezzi
    ]
    assert lunghi == [dt.timedelta(seconds=33)] * 3


def test_an_exposure_by_hand_is_every_filter_s(db):  # noqa: F811
    """Uguale a quella del primo filtro, cambia le altre; uguale a tutte, e' quella dell'app."""
    _, key = _setup(db, *RUOTA)
    _elenco(db, _riga(**{"Last Observed": "2026/12/24"}))
    n = _notte(db, key)
    (blocco,) = night_plan.opened(db, n).blocks
    c = n.candidate(blocco)
    assert [ln.exposure_s for ln in c.lines] == [60, 60]
    chiesta = night_plan.Ask(block_id=blocco.id, exposure_s=60.0)
    assert night_plan._exposure(n, [blocco], chiesta)[0].exposure_s is None
    lunga = replace(c, lines=(c.lines[0], replace(c.lines[1], exposure_s=90.0)))
    (dopo,) = night_plan._exposure(replace(n, candidates=(lunga,)), [blocco], chiesta)
    assert dopo.exposure_s == 60


@pytest.mark.parametrize(
    "cielo, pose", [((90.0, 25.0), (60, 20)), ((1.2, 25.0), (20,)), ((1.2, 0.8), None)]
)
def test_the_galaxy_alone_never_gets_a_frame_of_no_seconds(regole, cielo, pose):
    v, b = (replace(PORTATA, measured=False, sky_s=s) for s in cielo)
    giri = research_supernovae._galaxy(_vetri(V=v, B=b), regole)
    assert (giri and giri.exposures) == pose


@pytest.mark.parametrize("luce, sfocata", [(10.0, True), (11.0, False)])
def test_a_followed_star_that_fills_its_pixel_soon_is_out_of_focus(regole, luce, sfocata):
    vetri = _vetri(V=replace(PORTATA, full_s=0.002))  # a magnitudine 10 regge venti secondi
    giri = research_rounds.series(vetri, "V", research_rounds.Star(luce, luce), 9000, None, regole)
    assert giri.defocus is sfocata


def test_the_change_of_a_setup_gone_or_unwritten_is_the_usual_one(db):  # noqa: F811
    rig, _ = _setup(db, slew_s=None, focus_s=None)
    assert research_done._change(db, rig) == 8 * MIN
    assert research_done._change(db, rig + 100) == 8 * MIN
    assert research_done._change(db, None) == 8 * MIN


@pytest.mark.parametrize("tipo, ripreso", [("variabile", False), ("neo", True), ("cometa", True)])
def test_only_what_moves_may_stop_for_a_change(db, monkeypatch, tipo, ripreso):  # noqa: F811
    """Un buco di dieci minuti in un'ora: fra due pezzi e' il cambio, in una serie e' un buco."""
    rig, _ = _setup(db)
    ora = MEZZANOTTE
    b = night_plan.Block("x", tipo, 1, 0, ora, ora + 60 * MIN)
    monkeypatch.setattr(night_plan, "planned", lambda *_: [b])
    frame = [(ora + k * MIN, ora + (k + 5) * MIN) for k in (*range(0, 30, 5), *range(40, 60, 5))]
    assert research_done._followed(db, rig, (tipo, "X", GIORNO), frame) is ripreso


def test_a_galaxy_alone_is_done_with_its_five_rounds(db):  # noqa: F811
    nome = "SN 2026ahvu template"
    assert research_done._visited(db, "supernova", nome, 4) is False
    assert research_done._visited(db, "supernova", nome, 5) is True
    assert research_done._visited(db, "supernova", "SN 2026ahvu", 3) is True


@pytest.mark.parametrize("fuoco, scritto", [(180, 360), (300, 480), (420, 600)])
@pytest.mark.parametrize("moto", [70.0, 90.0])
def test_a_neo_shot_in_parts_is_done(db, moto, fuoco, scritto):  # noqa: F811
    """I blocchi che il plugin riceve, ripresi senza buchi: il cambio in mezzo non e' un buco."""
    rig, key = _setup(db, focus_s=fuoco)
    _oggetto(db, moto=moto, incerto=500.0)
    assert research_done._change(db, rig).total_seconds() == scritto
    n = _notte(db, key)
    night_plan.opened(db, n)
    blocchi = _piano(n)["blocchi"]
    assert len(blocchi) > 1
    for b in blocchi:
        ora = dt.datetime.fromisoformat(b["inizio"]) + dt.timedelta(seconds=scritto)
        while ora + MIN <= dt.datetime.fromisoformat(b["fine"]):
            announced_arrival.arrive(
                db,
                _posa(ora, id=str(ora), setup_id=rig, block="neo", object_name=b["nome"],
                      exposure_s=60.0),
            )  # fmt: skip
            ora += MIN
    assert db.execute("SELECT kind FROM research_done").fetchall() != []


def test_a_supernova_stacks_the_frames_its_galaxy_asks_for(regole):
    vetri = _vetri(B=replace(PORTATA, full_s=1.0))
    sola = research_rounds.Star(15.25, 15.25)
    assert research_rounds.rounds(vetri, "B", sola, regole) is None  # da sola, un frame non basta
    stella = replace(sola, on_galaxy=True)
    giri = research_rounds.rounds(vetri, "B", stella, regole)
    errore = research_exposure._error_mag(PORTATA, 15.25, 300) * 2**0.5
    assert giri.exposures == (300.0,)
    assert giri.frames == int((errore / 0.03) ** 2) + 1
    assert 3 < giri.frames < research_exposure.STACKED_MOST
    debole = research_rounds.rounds(vetri, "B", replace(stella, fainter={"B": 0.05}), regole)
    assert debole.frames > giri.frames
    assert research_rounds.rounds(vetri, "B", replace(stella, fainter={"B": 0.8}), regole) is None
    chiara = research_rounds.Star(12.0, 12.0, on_galaxy=True)
    assert research_rounds.rounds(vetri, "B", chiara, regole).frames == 3


def test_a_supernova_s_blue_fades_first(db, monkeypatch):  # noqa: F811
    _, key = _setup(db, *RUOTA)
    viste = []
    monkeypatch.setattr(research_rounds, "rounds", lambda g, chi, stella, r: viste.append(stella))
    for massimo, rosso in (("2026/12/24", 0.0), ("2026/12/09", 0.55), ("2026/10/24", 1.1)):
        _elenco(db, _riga(**{"Max Mag Date": massimo, "Last Observed": "2026/12/24"}))
        assert _nomi(db, key) == []
        assert viste[-1].fainter == {"B": pytest.approx(rosso)}
        assert viste[-1].on_galaxy is True


def test_a_year_later_the_galaxy_alone_is_shot_once(db):  # noqa: F811
    _, key = _setup(db, *RUOTA)
    _elenco(db, _riga(**{"Last Observed": "2025/12/20", "Max Mag Date": "2025/11/26"}))
    _fatta(db, "SN 2026ahvu", "2025-12-24")
    _elenco(db, _riga("2026zz", **{"Latest Mag": "30.0"}))  # la pagina non la segue piu': resta
    assert _nomi(db, key, "2026-12-23") == []
    assert _nomi(db, key) == ["SN 2026ahvu template"]
    n = _notte(db, key)
    (c,) = [x for x in n.candidates if x.supernova]
    assert (c.supernova.alone, c.supernova.bands, c.supernova.exposure_s) == (True, ("V", "B"), 60)
    assert c.supernova.length == 10 * MIN  # cinque frame per filtro da un minuto
    (b,) = research_view.page(n, night_plan.opened(db, n))["supernova_blocks"]
    assert (b["name"], b["alone"], b["galaxy_night"]) == ("SN 2026ahvu template", True, None)
    _fatta(db, "SN 2026ahvu template", "2026-12-23")
    assert _nomi(db, key) == []


@pytest.mark.parametrize(
    "notte, ra, filtro, in_archivio",
    [
        ("2025-09-27", 300.0, "V", True),
        ("2025-09-28", 300.0, "V", False),  # a due mesi dal massimo puo' gia' esserci
        ("2025-09-01", 301.7, "V", True),  # a 0,30 gradi, mezzo lato corto e' 0,35
        ("2025-09-01", 302.5, "V", False),  # a 0,43
        ("2025-09-01", 300.0, "Ha", False),
        (None, 300.0, "V", False),
    ],
)
def test_the_archive_s_galaxy_spares_the_template(db, notte, ra, filtro, in_archivio):  # noqa: F811
    rig, key = _setup(db, *RUOTA)
    _elenco(db, _riga(**{"Last Observed": "2025/12/20", "Max Mag Date": "2025/11/26"}))
    _fatta(db, "SN 2026ahvu", "2025-12-24")
    chi = db.execute("SELECT id FROM filters WHERE name = ?", (filtro,)).fetchone()[0]
    f = insert_frame(db, "g", rig_id=rig, filter_id=chi, local_night=notte)
    sky_solved(db, f, ra, 80.0)
    assert _nomi(db, key) == ([] if in_archivio else ["SN 2026ahvu template"])
    if in_archivio:  # seguita ancora: la pagina dice che c'e' gia'
        db.execute("UPDATE supernovae SET seen = '2026-12-20'")
        (c,) = [x for x in _notte(db, key).candidates if x.supernova]
        assert (c.supernova.alone, c.supernova.galaxy_night) == (False, notte)


def test_a_transit_is_shot_in_two_minutes_at_most_over_twenty_degrees(db, monkeypatch):  # noqa: F811
    _, key = _setup(db, ("R", "R"))
    _diametro(db, 200.0)
    monkeypatch.setattr(
        research_exposure, "reach", lambda *_: Reach(full_s=1.0, snr_1s=1e8, fwhm_px=3.0)
    )
    _pianeta(db)
    _stella(db, "RZ Cas", MEZZANOTTE, dove=CIRCOMPOLARE, mag_max=11.0, mag_min=11.5)
    pose = {c.kind: c.lines[0].exposure_s for c in _notte(db, key).candidates}
    assert pose == {"transito": 120, "minimo": 180}
    monkeypatch.setattr(events, "TRANSIT_ALT_DEG", 89.0)
    assert {c.kind for c in _notte(db, key).candidates} == {"minimo"}


@pytest.mark.parametrize(
    "filtri, usato",
    [
        ([("L", "L"), ("Ic", "OTHER"), ("R", "R")], "R"),
        ([("L", "L"), ("CBB", "L"), ("Ic", "OTHER")], "Ic"),
        ([("L", "L"), ("CBB", "L"), ("SDSS i'", "OTHER")], "SDSS i'"),
        ([("L", "L"), ("CBB", "L")], "CBB"),
        ([("L", "L"), ("V", "G")], "L"),
        ([("V", "G")], None),
    ],
)
def test_a_transit_takes_the_reddest_filter(db, filtri, usato):  # noqa: F811
    _setup(db, *filtri)
    rig = db.execute("SELECT MAX(id) FROM rigs").fetchone()[0]
    f = events.series_filter(db, rig, "x", False, events.RED_FIRST)
    assert (f and f.name) == usato


def test_a_blue_blocking_filter_is_clear_for_a_minimum(db):  # noqa: F811
    _setup(db, ("CBB", "L"), ("SDSS i", "OTHER"))
    rig = db.execute("SELECT MAX(id) FROM rigs").fetchone()[0]
    assert events.series_filter(db, rig, "x", False).name == "CBB"


@pytest.mark.parametrize(
    "nome, banda, codice",
    [
        ("V", "G", "V"), ("R", "R", "TR"), ("Rc", "R", "R"), ("Cousins R", "R", "R"),
        ("Johnson B", "B", "B"), ("Blu", "B", "TB"), ("G", "G", "TG"), ("L", "L", "CV"),
        ("Ic", "OTHER", "I"), ("SDSS i'", "OTHER", "SI"), ("r'", "R", "SR"), ("i′", "R", "SI"),
        ("CBB", "L", "CBB"), ("Exoplanet", "L", "CBB"), ("U", "OTHER", "U"), ("Bessell Rc", "R", "R"),  # noqa: E501
        ("OSC", "OSC", "TG"), (None, "NO_FILTER", "CV"), (None, None, "CV"),
    ],
)  # fmt: skip
def test_a_report_s_code_says_a_colour_set_s_filter_is_not_photometric(nome, banda, codice):
    assert research_formula.report_code(nome, banda) == codice


def test_a_sloan_i_reads_as_an_i():
    assert research_formula.band_of(Filter("SDSS i'", "OTHER")) == "I"


def _piano(n, key_blocchi=None):
    blocchi = tuple(n.fill(n.offered, [])) if key_blocchi is None else key_blocchi
    return night_answer.plugin(n, night_plan.Saved(blocchi, None, "ora", None), [], None, False)


def test_a_fast_neo_comes_as_blocks_in_a_row(db):  # noqa: F811
    _, key = _setup(db)
    _oggetto(db, moto=50.0, incerto=500.0)
    m = _solo(db, key).moving
    assert (m.parts, m.length, m.dither_every) == (2, 45 * MIN, 10)
    n = _notte(db, key)
    a, b = _piano(n)["blocchi"]
    assert (a["nome"], a["tipo"], a["fine"]) == (b["nome"], b["tipo"], b["inizio"])
    durate = [
        dt.datetime.fromisoformat(x["fine"]) - dt.datetime.fromisoformat(x["inizio"])
        for x in (a, b)
    ]
    assert durate == [dt.timedelta(minutes=25, seconds=30)] * 2  # meta' di 45 piu' 6 di cambio
    for x in (a, b):
        (fascia,) = x["fasce"]
        assert (fascia["inizio"], fascia["fine"]) == (x["inizio"], x["fine"])
        assert (x["dither"], fascia["righe"][0]["pose_per_giro"]) == (True, 10)
    (riga,) = research_view.page(n, night_plan.opened(db, n))["moving_blocks"]
    posa = riga["exposure_s"]
    assert riga["frames"] == int((45 * 60 - 360) // (posa + 45 / 10))


def test_a_comet_or_a_few_frames_have_no_dither(db):  # noqa: F811
    _, key = _setup(db, download_s=300)
    _oggetto(db, moto=1.0)
    assert _solo(db, key).moving.dither_every == 0  # dieci frame: non si sommano
    night_setup.write(db, key, {"slew_s": 180, "focus_s": 180, "dither_s": 100})
    assert _solo(db, key).moving.dither_s == 100
    db.execute("UPDATE moving_targets SET kind = 'cometa'")
    (b,) = _piano(_notte(db, key))["blocchi"]
    assert _solo(db, key).moving.dither_s == 0
    assert "dither" not in b and b["fasce"][0]["righe"][0]["pose_per_giro"] == 1


def test_eleven_frames_are_enough_to_dither(db):  # noqa: F811
    _, key = _setup(db, download_s=250)
    _oggetto(db, moto=1.0)  # undici da 310 s in un'ora
    assert _solo(db, key).moving.dither_every == 5
    night_setup.write(db, key, {"slew_s": 180, "focus_s": 180, "download_s": 268})
    assert _solo(db, key).moving.dither_every == 0


def test_a_frame_of_thirty_seconds_is_a_long_one(db):  # noqa: F811
    rig, key = _setup(db)
    scia = 4 * research_moving.rig_setup(db, rig).scale_arcsec_px * 60  # secondi d'arco x s
    for secondi, ogni in ((30.5, 5), (29.5, 10)):
        db.execute("DELETE FROM moving_targets")
        _oggetto(db, moto=scia / secondi)
        m = _solo(db, key).moving
        assert (m.exposure_s, m.dither_every) == (int(secondi), ogni)


def test_download_and_dithers_take_from_the_stacked_signal(db, monkeypatch):  # noqa: F811
    """Tre posizioni a segnale cinque: coi frame che restano tolti scaricamento e dither."""
    _, key = _setup(db, download_s=60)
    _oggetto(db, mag=20.0, moto=5.0)

    def entra(snr):
        portata = Reach(full_s=1.0, snr_1s=snr, fwhm_px=9.0)
        monkeypatch.setattr(research_moving.research_exposure, "reach", lambda *_: portata)
        return next(iter(_notte(db, key).candidates), None)

    m = entra(1e9).moving
    frame = int(3600 // (m.exposure_s + 60 + 45 / m.dither_every))
    soglia = 5 * 10**8 / (frame * m.exposure_s / 3) ** 0.5
    assert entra(soglia * 1.01) is not None
    assert entra(soglia * 0.99) is None


def test_the_streak_is_said_in_the_file_s_pixels(db, monkeypatch):  # noqa: F811
    _, key = _setup(db)
    _oggetto(db, moto=1.0)
    for larga, pixel in ((9.0, 2), (3.1, 3)):
        portata = Reach(full_s=1.0, snr_1s=1e8, fwhm_px=larga)
        monkeypatch.setattr(research_moving.research_exposure, "reach", lambda *_, p=portata: p)
        (b,) = _piano(_notte(db, key))["blocchi"]
        assert b["strisciata_max_px"] == pixel


@pytest.mark.parametrize("campo, minuti, attesa", [
    ((2.0, 1.0), 121, 3), ((2.0, 1.0), 120, None), (None, 300, None),
    ((9.0, 8.0), 300, 10), ((0.1, 0.2), 300, 1),
])  # fmt: skip
def test_a_long_series_is_centred_again(db, campo, minuti, attesa):  # noqa: F811
    _, key = _setup(db)
    _stella(db, "RZ Cas", MEZZANOTTE, dove=CIRCOMPOLARE)
    n = replace(_notte(db, key), field_deg=campo)
    (c,) = n.candidates
    b = night_plan.Block("x", "minimo", 1, 0, MEZZANOTTE, MEZZANOTTE + minuti * MIN)
    p = night_answer.Planned(b, c, [])
    assert night_answer._recentre(n, p).get("ricentro_arcmin") == attesa


def test_the_field_is_the_setup_s_own(db):  # noqa: F811
    _, key = _setup(db)
    corto = min(_notte(db, key).field_deg)
    assert 1 < corto < 3


def test_what_comes_before_a_series_counts_solving_and_downloads(db):  # noqa: F811
    """Coi tempi vuoti del setup valgono quelli soliti: la misura non si taglia."""
    _, key = _setup(db, slew_s=None, focus_s=None)
    _stella(db, "RZ Cas", MEZZANOTTE, dove=CIRCOMPOLARE)
    n = _notte(db, key)
    (c,) = n.candidates
    b = events.block_of(c)
    p = night_answer.Planned(b, c, night_block.bands(b, c, n.sky))
    most = night_answer._exposure_most(p)
    assert night_answer._before(n, p).total_seconds() == 180 + 300 + 4 * (most + 5 + 15)
    scritti = replace(n.setup, slew_s=60.0, focus_s=0.0, download_s=1.5)
    m = replace(n, rules=replace(n.rules, setup=scritti))
    assert night_answer._before(m, p).total_seconds() == 60 + 4 * (most + 1.5 + 15)


def test_a_change_between_the_parts_is_no_hole():
    ora = MEZZANOTTE
    pezzi = [(ora, ora + 20 * MIN), (ora + 29 * MIN, ora + 50 * MIN)]
    tutto = (ora, ora + 50 * MIN)
    assert research_done.covered(tutto, pezzi) is False
    assert research_done.covered(tutto, pezzi, 4 * MIN) is True
    assert research_done.covered(tutto, pezzi, 3 * MIN) is False


def test_the_night_of_a_supernova_gone_is_a_year_after():
    def gone(visite, vista="2025-12-01"):
        riga = {"name": "SN a", "seen": vista}
        return research_supernovae._is_gone(riga, visite, GIORNO)  # type: ignore[arg-type]

    assert gone({"SN a": "2025-12-24"}) is True
    assert gone({"SN a": "2025-12-25"}) is False
    assert gone({}) is False
    assert gone({"SN a": "2025-12-20"}, "2025-12-25") is False  # qualcuno la vede ancora
