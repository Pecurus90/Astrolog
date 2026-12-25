"""Il blocco di una campagna AAVSO e cio' che se ne dice: tempi, posa piu' lunga, limiti."""

import pytest

from astrolog.research import campaigns
from astrolog.spine import night_plan, research_search, research_view
from astrolog.spine import research_events as events
from test_research_campaigns import MIN, RUOTA, _elenco, _fatta, _nomi, _notte, _riga, _setup
from test_research_campaigns import _poche as _poche  # la fixture vale anche qui
from test_research_campaigns import db as db
from test_research_events import CIRCOMPOLARE, MEZZANOTTE, _stella
from test_research_transits import _pianeta
from test_research_visits import _mira


def _detta(db, key, nome):
    return research_search.search(db, _notte(db, key), night_plan.Saved((), None, "x", None), nome)


def test_a_campaign_over_leaves_the_word_to_the_star(db):
    """Senza il filtro dei minimi non risponde una campagna che nessuno segue piu'."""
    _, key = _setup(db, ("B", "B"))
    _elenco(db, _riga("RZ Cas", "B", giorni=800.0))
    r = _detta(db, key, "RZ Cas")
    assert (r["kind"], r["due"], r["back"]) == ("campagna", None, None)  # sola, risponde lei
    _stella(db, "RZ Cas", MEZZANOTTE, dove=CIRCOMPOLARE)
    assert _detta(db, key, "RZ Cas")["kind"] == "minimo"


def test_a_name_nobody_has_answers_with_every_field_empty(db):
    _, key = _setup(db, *RUOTA)
    campi = ("kind", "name", "done", "tonight", "miss", "minimum", "next", "due", "back")
    _elenco(db, _riga())
    for nome in ("nessuna", "-"):  # un segno solo non e' il nome di chi non ha note
        assert _detta(db, key, nome) == dict.fromkeys(campi)


def test_a_variable_due_answers_before_its_campaign_already_shot(db):
    _, key = _setup(db, *RUOTA)
    chi = _mira(db, "R Leo")
    _elenco(db, _riga("R Leo"))
    _fatta(db, "R Leo", "2026-12-23")
    r = _detta(db, key, "R Leo")
    assert (r["kind"], r["due"]) == ("variabile", chi)


def test_a_planet_answers_though_the_minima_have_no_list(db):
    _, key = _setup(db, ("R", "R"))
    _pianeta(db)
    n = _notte(db, key)
    assert n.gap is not None and n.transit_gap is None
    assert _detta(db, key, "X-1b")["tonight"] is not None


@pytest.mark.parametrize(
    "filtri, scarico, cambio, durata, massima",
    [
        ("V", None, None, 5, 100),
        ("V", None, 100, 5, 100),  # con un filtro solo non si cambia
        ("V", 50, None, 10, 150),
        ("VB", None, None, 10, 100),
        ("VB", None, 60, 15, 90),
    ],
)
def test_the_block_counts_what_each_frame_takes(db, filtri, scarico, cambio, durata, massima):
    """Tre giri da 60 secondi, a passi di cinque minuti; il resto allunga la posa."""
    _, key = _setup(db, *RUOTA, download_s=scarico, filter_s=cambio)
    _elenco(db, *(_riga(filtro=f) for f in filtri))
    (c,) = _notte(db, key).candidates
    x = c.campaign
    assert (x.exposure_s, x.length, x.most_s) == (60, durata * MIN, massima)


def test_one_out_of_reach_or_without_its_filter_leaves_the_others(db):
    _, key = _setup(db, *RUOTA)
    fuori = [_riga("debole", max_mag=20.0, min_mag=21.0), _riga("rossa", "R")]
    _elenco(db, *fuori, _riga("buona"))
    assert _nomi(db, key) == ["buona"]


def test_a_star_seen_a_year_ago_to_the_day_is_alive(db):
    _, key = _setup(db, *RUOTA)
    _elenco(db, _riga("un anno", giorni=365.0), _riga("un giorno dopo", giorni=366.0))
    assert _nomi(db, key) == ["un anno"]


def test_a_faint_star_gets_more_than_the_starting_exposure(db, monkeypatch):
    """Coi frame misurati la posa passa i 60 secondi, e la pagina dice da dove viene."""
    _, key = _setup(db, *RUOTA)
    _elenco(db, _riga(max_mag=13.0, min_mag=15.0))
    portata = events.research_exposure.Reach(0.001, 3e6, 3.0)
    monkeypatch.setattr(events.research_exposure, "reach", lambda *_: portata)
    n = _notte(db, key)
    (c,) = n.candidates
    assert c.campaign.exposure_s > events.research_exposure.START_S
    (b,) = research_view.page(n, night_plan.opened(db, n))["campaign_blocks"]
    assert b["exposure_from"] == "frames"


def test_the_page_says_the_last_night_it_was_done(db):
    _, key = _setup(db, *RUOTA)
    _elenco(db, _riga())
    _fatta(db, "CH Cyg", "2026-12-01")
    n = _notte(db, key)
    (c,) = research_view.page(n, night_plan.opened(db, n))["campaigns"]
    assert c["last"] == "2026-12-01"
    r = research_search.search(db, n, night_plan.Saved((), None, "x", None), "ch cyg")
    assert (r["name"], r["done"]) == ("CH Cyg", "2026-12-01")


@pytest.mark.parametrize("scritta, letta", [(90.0, 90.0), (360.0, 0.0), (-10.0, 350.0)])
def test_the_right_ascension_is_within_the_circle(scritta, letta):
    (c,) = campaigns.campaigns({"targets": [_riga(ra=scritta)]})
    assert c.ra_deg == letta


def test_two_stars_on_the_same_meridian_stay_two():
    righe = [_riga("CH Cyg", ra=300.0), _riga("AG Dra", ra=300.0, dec=66.0)]
    assert len(campaigns.campaigns({"targets": righe})) == 2


def test_a_nova_keeps_the_name_with_its_constellation():
    """Fra due nomi senza quello di variabile vince chi dice la costellazione."""
    righe = [_riga("ASASSN-13xx", ra=300.0), _riga("Nova Cyg 2013", ra=300.0)]
    (c,) = campaigns.campaigns({"targets": righe})
    assert (c.name, c.note) == ("Nova Cyg 2013", "= ASASSN-13xx")


def test_an_instant_is_in_universal_time():
    assert campaigns._instant(0.0) is None  # il servizio scrive zero per "mai"
    assert campaigns._instant(86400) == "1970-01-02T00:00:00.000Z"
