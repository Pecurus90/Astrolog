"""La risposta della pagina del Piano della notte chiamata diretta, senza la rotta
(piano-della-notte.md, "Le proposte" e "La linea del tempo"): proposte, bande della Luna,
estremi della notte, totali, timbri del piano salvato."""

from dataclasses import asdict, replace

import numpy as np
import pytest

from astrolog.db.connect import connect
from astrolog.site_of import home_site
from astrolog.spine import night_answer, night_block, night_plan, night_view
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


def test_a_broadband_project_the_moon_stops_all_night_is_still_proposed_with_its_note(conn):
    """Tavola v100 `vis` e `fv` guardano l'oggetto su, non la Luna: solo L, Luna vicina tutta la
    notte, resta proposto con «tutta la notte consigliata banda stretta»."""
    n, (m42,) = _notte(conn, (M42, "m-42", "l"))
    c = n.candidates[0]
    fermo = replace(n, candidates=(replace(c, allowed=np.zeros_like(c.allowed)),))
    (p,) = night_view.proposals(fermo, [])
    assert (p["project_id"], p["narrow_all_night"]) == (m42, True)
    assert p["narrow_from"] is not None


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
