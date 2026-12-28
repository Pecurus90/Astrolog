"""Statistiche (docs/domini/statistiche.md, ADR 0024): un anno accanto all'altro, le notti buone
sfruttate e perse, la resa del buio, mesi per anni. Le notti le scrive il banco, come `group` e il
meteo; qui si prova cio' che la pagina legge."""

import datetime as dt
import json
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from astrolog.api import statistics
from astrolog.api.app import create_app
from astrolog.db.connect import connect
from astrolog.spine import stats_facts
from astrolog.weather import history
from conftest import LATER

OGGI = dt.date(2026, 9, 30)


class Banco:
    """Due siti e due setup; le notti si dicono una per una."""

    def __init__(self, conn) -> None:
        self.conn = conn
        for nome, casa in (("Casa", 1), ("Passo", 0)):
            conn.execute(
                "INSERT INTO sites (name, latitude, longitude, timezone, is_default, created_at)"
                " VALUES (?, 45.5, 11.5, 'Europe/Rome', ?, ?)",
                (nome, casa, LATER),
            )
        for focale in (400.0, 800.0):
            conn.execute(
                "INSERT INTO rigs (focal_mm, detected, created_at) VALUES (?, 1, ?)",
                (focale, LATER),
            )
        for rig, scala in ((1, 2.0), (2, 1.0)):
            conn.execute(
                "INSERT INTO gear_usage (subject, subject_id, frames, integration_s, untimed,"
                " scale_arcsec_px, position) VALUES ('rig', ?, 1, 1, 0, ?, ?)",
                (rig, scala, rig),
            )
        for nome, banda in (("Ha", "HA"), ("L", "L")):
            conn.execute(
                "INSERT INTO filters (name, passband, created_at) VALUES (?, ?, ?)",
                (nome, banda, LATER),
            )

    def uscita(self, data, ore, *, rig=1, sito=1, filtro=1, frame=10, buio=8.0, **misure):
        """Una notte ripresa; `misure`: chiave -> mediana, o (mediana, q1, q3, frame)."""
        self.conn.execute(
            "INSERT OR IGNORE INTO nights (site_id, night_date, created_at) VALUES (?, ?, ?)",
            (sito, data, LATER),
        )
        (notte,) = self.conn.execute(
            "SELECT id FROM nights WHERE site_id = ? AND night_date = ?", (sito, data)
        ).fetchone()
        self.conn.execute(
            "INSERT OR REPLACE INTO night_moons (night_id, version, night_date, latitude,"
            " longitude, floor_deg, dark_s, moonless_dark_s) VALUES (?, 1, ?, 45, 11, 0, ?, 0)",
            (notte, data, round(buio * 3600)),
        )
        self.conn.execute(
            "INSERT INTO night_rig_shots (night_id, rig_id, object_id, filter_id, frames,"
            " integration_s, untimed) VALUES (?, ?, NULL, ?, ?, ?, 0)",
            (notte, rig, filtro, frame, ore * 3600),
        )
        for chiave, detto in misure.items():
            m, q1, q3, n = detto if isinstance(detto, tuple) else (detto, detto, detto, 10)
            self.conn.execute(
                "INSERT INTO night_rig_measures (night_id, rig_id, key, measured, median, q1, q3,"
                " no_airmass) VALUES (?, ?, ?, ?, ?, ?, ?, 0)",
                (notte, rig, chiave, n, m, q1, q3),
            )
        return notte

    def meteo(self, data, voto, *, sito=1):
        self.conn.execute(
            "INSERT INTO weather_nights (site_id, night_date, kind, source, fetched_at,"
            " hourly_json, summary_json) VALUES (?, ?, 'observed', 'open-meteo/archive', ?,"
            " '[]', ?)",
            (
                sito, data, LATER,
                json.dumps({"transparency": voto, "verdict": "go" if voto >= 70 else "nogo"}),
            ),
        )  # fmt: skip

    def cielo(self, anno, *, buone=(), sito=1, fino="12-31"):
        """Ogni notte dell'anno col suo meteo: brutta, tranne le `buone`."""
        giorno = dt.date(anno, 1, 1)
        while giorno.isoformat() <= f"{anno}-{fino}":
            data = giorno.isoformat()
            self.meteo(data, 90 if data in buone else 10, sito=sito)
            giorno += dt.timedelta(days=1)


@pytest.fixture
def banco(db_path):
    c = connect(db_path)
    yield Banco(c)
    c.close()


@pytest.fixture
def chiedi(db_path, banco, monkeypatch):
    """La rotta come la chiama la pagina, il 30 settembre 2026."""
    monkeypatch.setattr(
        statistics, "_clock", lambda _c, _s: stats_facts.Clock(OGGI, history.last_due(OGGI))
    )
    with TestClient(create_app(db_path), base_url="http://localhost") as c:

        def get(rotta="", stato=200, **q):
            banco.conn.commit()
            r = c.get(f"/api/v1/statistics{rotta}", params=q)
            assert r.status_code == stato, r.text
            return r.json()

        yield get


def test_without_nights_the_page_has_only_its_choices(chiedi):
    detto = chiedi()
    assert (detto["choices"]["years"], detto["glance"], detto["rigs"]) == ([], None, [])
    assert chiedi("/seasons", 404)["detail"]["code"] == "site_without_nights"
    assert chiedi("/quality", 404)["detail"]["code"] == "site_without_nights"


def test_left_alone_it_shows_the_last_year_beside_the_one_before_at_home(banco, chiedi):
    banco.uscita("2025-05-01", 2)
    banco.uscita("2026-05-01", 2)
    for _ in range(1):
        banco.uscita("2026-06-01", 2, sito=2)
    detto = chiedi()
    assert detto["chosen"] == {"site": 1, "year": 2026, "compare": 2025, "rig": None}
    assert [s["name"] for s in detto["choices"]["sites"]] == ["Casa", "Passo"]
    assert chiedi(year=2025)["chosen"]["compare"] is None
    assert chiedi(no_compare=True)["chosen"]["compare"] is None
    assert chiedi(year=2025, compare=2026)["chosen"]["compare"] == 2026
    assert chiedi(year=1999, rig=99)["chosen"] == detto["chosen"]
    assert chiedi("", 404, site=3)["detail"]["code"] == "site_without_nights"


def test_the_choices_say_each_site_and_setup_in_full(banco, chiedi):
    """Casa prima anche se usata meno; il setup senza nome dice i suoi due pezzi, chi non si sa
    resta senza titolo e in fondo."""
    banco.uscita("2026-05-01", 9, rig=None)
    banco.uscita("2026-05-02", 1, rig=1)
    banco.uscita("2026-05-02", 3, rig=2)
    for giorno in ("2025-06-01", "2025-06-02", "2025-06-03"):
        banco.uscita(giorno, 1, sito=2)
    scelte = chiedi()["choices"]
    assert scelte == {
        "sites": [
            {"id": 1, "name": "Casa", "home": True, "nights": 2, "opens": "2026-05-01"},
            {"id": 2, "name": "Passo", "home": False, "nights": 3, "opens": "2025-06-01"},
        ],
        "years": [2026],
        "rigs": [
            {"id": 2, "title": "? · ?", "slot": 0, "scale": 1.0},
            {"id": 1, "title": "? · ?", "slot": 1, "scale": 2.0},
            {"id": None, "title": None, "slot": 2, "scale": None},
        ],
        "today": "2026-09-30",
    }


def test_the_good_nights_count_shot_or_not_and_say_how_many_you_used(banco, chiedi):
    """«18 su 31»: delle notti da 70 in su al sito, in quante sei uscito."""
    banco.uscita("2026-01-01", 3)
    banco.uscita("2026-03-01", 3)
    banco.uscita("2026-03-02", 3)
    banco.cielo(2026, buone={"2026-03-01", "2026-03-05", "2026-04-01"}, fino="09-24")
    ora = chiedi()["glance"]["now"]
    assert (ora["good"], ora["used"], ora["waiting"], ora["nights"]) == (3, 1, 0, 3)


def test_nights_before_the_first_one_are_neither_good_nor_waited_for(banco, chiedi):
    banco.uscita("2026-09-20", 3)
    banco.meteo("2026-09-01", 90)
    banco.meteo("2026-09-20", 90)
    ora = chiedi()["glance"]["now"]
    # settled up to the 24th: the 21st to the 24th are still to come
    assert (ora["good"], ora["used"], ora["seen"], ora["waiting"]) == (1, 1, 1, 4)


def test_a_night_the_archive_refused_is_not_waited_for(banco, chiedi):
    banco.uscita("2026-09-23", 3)
    banco.meteo("2026-09-23", 90)
    assert chiedi()["glance"]["now"]["waiting"] == 1
    banco.conn.execute("INSERT INTO weather_missing VALUES (1, '2026-09-24', 3, '2026-09-30')")
    assert chiedi()["glance"]["now"]["waiting"] == 0


def test_a_night_that_came_without_a_vote_is_not_waited_for(banco, chiedi):
    """D'estate a nord il Sole non tramonta: il meteo c'e', il voto no, e nessuno lo richiede."""
    banco.uscita("2026-05-31", 3)
    banco.cielo(2026, buone={"2026-05-31", "2026-07-01"}, fino="09-24")
    banco.conn.execute(
        "UPDATE weather_nights SET summary_json = ? WHERE night_date LIKE '2026-06-%'",
        (json.dumps({"transparency": None, "verdict": None}),),
    )
    detto = chiedi()
    assert (detto["glance"]["now"]["waiting"], detto["calendar"]["waiting"]) == (0, 0)
    assert detto["glance"]["now"]["good"] == 2
    g = chiedi("/seasons")
    assert (_mesi(g, 2026)[5]["good"], g["means"][5]["good"], g["seasons"][2]["good"]) == (0, 0, 1)
    assert _mesi(chiedi("/seasons", measure="transparency"), 2026)[5]["empty"] == "no_data"


def test_a_year_without_nights_between_two_is_not_waited_for(banco, chiedi):
    """`fill` non lo chiede: aspettarlo sarebbe per sempre."""
    banco.uscita("2024-12-31", 3)
    banco.uscita("2026-01-01", 3)
    banco.meteo("2024-12-31", 90)
    banco.cielo(2026, fino="09-24")
    assert chiedi(every_year=True)["glance"]["now"]["waiting"] == 0


def test_while_the_year_runs_the_other_stops_on_the_same_day(banco, chiedi):
    """Un anno intero contro nove mesi non e' un confronto."""
    banco.uscita("2025-02-01", 5, frame=50)
    banco.uscita("2025-09-30", 1, frame=10)
    banco.uscita("2025-10-01", 9, frame=90)
    banco.uscita("2026-02-01", 8, frame=70)
    detto = chiedi()
    vista = detto["glance"]
    assert (vista["same_day"], vista["until"]) == (True, "2026-09-30")
    assert (vista["before"]["nights"], vista["before"]["integration_s"]) == (2, 6 * 3600)
    assert vista["more"] == {"nights": -1, "hours": 2, "frames": 10, "dark_yield_points": 62}
    assert detto["volumes"]["before_same_day_s"] == 6 * 3600
    assert detto["volumes"]["running_before"]["total_s"] == 15 * 3600


def test_a_finished_year_is_compared_whole(banco, chiedi):
    banco.uscita("2024-12-31", 4)
    banco.uscita("2025-12-31", 4)
    vista = chiedi(year=2025)["glance"]
    assert (vista["same_day"], vista["before"]["nights"], vista["until"]) == (
        False,
        1,
        "2025-12-31",
    )


def test_the_dark_counts_once_for_each_setup(banco, chiedi):
    """Due setup in parallelo hanno due volte il buio: la resa non passa il cento per cento."""
    banco.uscita("2026-05-01", 6, buio=8)
    banco.uscita("2026-05-01", 6, buio=8, rig=2)
    assert chiedi()["glance"]["now"]["dark_yield_pct"] == 75
    assert chiedi(rig=1)["glance"]["now"]["dark_yield_pct"] == 75


def test_a_night_without_dark_stays_out_of_the_yield(banco, chiedi):
    """D'estate a nord non c'e' buio astronomico: le sue ore non si dividono per zero."""
    banco.uscita("2026-06-21", 3, buio=0)
    assert chiedi()["glance"]["now"]["dark_yield_pct"] is None
    banco.uscita("2026-09-01", 4, buio=8)
    assert chiedi()["glance"]["now"]["dark_yield_pct"] == 50


def test_the_calendar_says_what_each_night_was(banco, chiedi):
    banco.uscita("2026-01-01", 1.9)
    banco.uscita("2026-01-02", 2)
    banco.uscita("2026-01-03", 4)
    banco.uscita("2026-01-04", 6)
    banco.uscita("2026-01-05", 3, rig=2)
    banco.uscita("2026-01-06", 3, sito=2)
    banco.cielo(2026, buone={"2026-01-05", "2026-01-06", "2026-01-07"}, fino="09-24")
    detto = chiedi(rig=1)["calendar"]
    assert [(g["kind"], g["step"]) for g in detto["days"][:8]] == [
        ("out", 0), ("out", 1), ("out", 2), ("out", 3),
        ("other_setup", None), ("elsewhere", None), ("missed", None), ("quiet", None),
    ]  # fmt: skip
    assert (len(detto["days"]), detto["nights"], detto["missed"]) == (365, 4, 1)
    futuro = {g["kind"] for g in detto["days"] if g["date"] > "2026-09-30"}
    assert futuro == {"future"}
    assert detto["days"][6]["transparency"] == 90


def test_with_every_year_the_calendar_draws_the_one_asked(banco, chiedi):
    banco.uscita("2024-02-29", 1)
    banco.uscita("2026-01-02", 2)
    assert chiedi(every_year=True)["calendar"]["year"] == 2026
    bisestile = chiedi(every_year=True, calendar_year=2024)["calendar"]
    assert (bisestile["year"], len(bisestile["days"]), bisestile["nights"]) == (2024, 366, 1)


def test_the_hours_are_drawn_night_by_night_and_added_up(banco, chiedi):
    banco.uscita("2026-01-01", 2)
    banco.uscita("2026-01-01", 1, rig=2)
    banco.uscita("2026-07-01", 7)
    v = chiedi()["volumes"]
    assert [(b["at"], b["integration_s"], b["rigs"]) for b in v["bars"]] == [
        ("2026-01-01", 3 * 3600, [1, 2]),
        ("2026-07-01", 7 * 3600, [1]),
    ]
    assert v["bars"][0]["x"] == pytest.approx(0.5 / 366, abs=1e-5)
    assert [p["value"] for p in v["running"]["points"]] == [3 * 3600, 10 * 3600]
    assert v["axis"]["ticks"] == [0, 2, 4, 6, 8]
    assert v["running_axis"]["high"] == 10
    assert not v["monthly"]


def test_with_every_year_the_bars_are_months(banco, chiedi):
    banco.uscita("2025-12-30", 2)
    banco.uscita("2025-12-31", 2)
    banco.uscita("2026-01-01", 1)
    v = chiedi(every_year=True)["volumes"]
    assert [(b["at"], b["integration_s"]) for b in v["bars"]] == [
        ("2025-12", 4 * 3600),
        ("2026-01", 3600),
    ]
    assert v["monthly"] and v["running_before"] is None


def test_the_bar_of_the_month_under_way_stays_on_the_axis(banco, chiedi, monkeypatch):
    """Prima del 15 la barra del mese sta su oggi, non oltre la fine del grafico."""
    oggi = dt.date(2026, 2, 3)
    monkeypatch.setattr(
        statistics, "_clock", lambda _c, _s: stats_facts.Clock(oggi, history.last_due(oggi))
    )
    banco.uscita("2026-01-02", 2)
    banco.uscita("2026-02-02", 2)
    barre = chiedi(every_year=True)["volumes"]["bars"]
    assert [b["x"] for b in barre] == [pytest.approx(14 / 33, abs=1e-5), 1.0]


def test_a_setup_new_to_the_site_is_marked_on_its_first_night(banco, chiedi):
    """Un salto si spiega, invece di sembrare un miglioramento; il primo di tutti non e' cambio."""
    banco.uscita("2025-01-01", 1)
    banco.uscita("2026-03-01", 1, rig=2)
    banco.uscita("2026-04-01", 1, rig=2)
    assert [(c["date"], c["rig"]) for c in chiedi()["volumes"]["new_rigs"]] == [("2026-03-01", 2)]
    assert chiedi(rig=1)["volumes"]["new_rigs"] == []
    assert chiedi(year=2025)["volumes"]["new_rigs"] == []


def test_the_filters_go_from_the_most_used_and_stack_on_it(banco, chiedi):
    banco.uscita("2026-01-01", 2, filtro=1)
    banco.uscita("2026-01-01", 6, filtro=2)
    banco.uscita("2026-02-01", 2, filtro=1)
    banco.uscita("2026-02-02", 1, filtro=None)
    f = chiedi()["filters"]
    assert [(r["name"], r["integration_s"] / 3600, r["nights"]) for r in f["rows"]] == [
        ("L", 6, 1),
        ("Ha", 4, 2),
        (None, 1, 1),
    ]
    gennaio = f["bars"][0]
    assert [(p["row"], p["height"]) for p in gennaio["parts"]] == [(0, 0.75), (1, 0.25)]
    assert (len(f["bars"]), f["bars"][2]["parts"]) == (12, [])
    assert [b["at"] for b in chiedi(every_year=True)["filters"]["bars"]] == [2026]


def test_the_filters_are_of_the_year_and_the_setup_asked(banco, chiedi):
    banco.uscita("2025-01-01", 9, filtro=2)
    banco.uscita("2026-01-01", 2, filtro=1, frame=20)
    banco.uscita("2026-01-02", 1, filtro=1, rig=2, frame=5)
    assert chiedi(rig=1)["filters"]["rows"] == [
        {"name": "Ha", "passband": "HA", "integration_s": 7200.0, "frames": 20, "nights": 1}
    ]


def test_each_setup_has_its_hours_and_its_fwhm_in_both_units(banco, chiedi):
    banco.uscita("2026-01-01", 2, fwhm_zenith_arcsec=3.0)
    banco.uscita("2026-01-02", 2, fwhm_zenith_arcsec=5.0)
    banco.uscita("2026-01-02", 9, rig=2)
    primo, secondo = chiedi()["rigs"]
    assert (primo["rig"], primo["fwhm"]) == (2, None)
    assert (secondo["nights"], secondo["fwhm"], secondo["fwhm_in_px"]) == (2, 4.0, 2.0)


def test_two_years_overlap_on_the_day_of_the_year(banco, chiedi):
    banco.uscita("2025-05-01", 2, fwhm_zenith_arcsec=(4.0, 3.5, 4.5, 10))
    banco.uscita("2026-05-01", 2, fwhm_zenith_arcsec=(3.0, 2.5, 3.5, 3))
    q = chiedi("/quality")
    ora, prima = q["points"]
    assert ora["x"] == prima["x"]
    assert (ora["second"], prima["second"]) == (False, True)
    assert (ora["q1"], prima["q1"], prima["px"]) == (None, 3.5, 2.0)
    assert (q["legend"][0]["median"], q["legend"][0]["before"]) == (3.0, 4.0)
    assert (q["axis"]["low"], q["axis"]["high"]) == (3.0, 4.5)


def test_the_line_is_a_moving_median_and_breaks_on_a_hole(banco, chiedi):
    """Nessuna linea sopra notti che nessuno ha misurato."""
    for giorno, valore in enumerate((2.0, 9.0, 3.0), start=1):
        banco.uscita(f"2026-01-0{giorno}", 2, fwhm_zenith_arcsec=valore)
    banco.uscita("2026-01-29", 2, fwhm_zenith_arcsec=5.0)
    banco.uscita("2026-02-25", 2, fwhm_zenith_arcsec=7.0)
    linee = chiedi("/quality")["lines"]
    assert len(linee) == 1
    assert [p["value"] for p in linee[0]["points"]] == [4.0, 4.0, 4.0, 4.0]


def test_two_setups_are_laid_one_over_the_other(banco, chiedi):
    banco.uscita("2026-01-01", 2, fwhm_zenith_arcsec=3.0)
    banco.uscita("2026-01-01", 5, rig=2, fwhm_zenith_arcsec=2.0)
    q = chiedi("/quality", by_setup=True, rig=1)
    assert (q["pair"], q["rigs"]) == ([2, 1], [2, 1])
    assert [(p["rig"], p["second"]) for p in q["points"]] == [(2, False), (1, True)]
    voci = [(v["rig"], v["median"], v["px"], v["before"], v["before_px"]) for v in q["legend"]]
    assert voci == [(2, 2.0, 2.0, None, None), (1, 3.0, 1.5, None, None)]
    assert chiedi("/quality", by_setup=True, first=1, second=1)["pair"] == [1, 2]


def test_one_setup_alone_is_not_compared(banco, chiedi):
    banco.uscita("2026-01-01", 2, eccentricity=0.4)
    q = chiedi("/quality", by_setup=True, measure="eccentricity")
    assert q["pair"] == []
    assert (q["points"][0]["median"], q["points"][0]["px"], q["legend"][0]["px"]) == (
        0.4,
        None,
        None,
    )


def test_the_site_s_sky_per_month_and_per_hour(banco, chiedi):
    notte = banco.uscita("2026-01-01", 2, sqm_dark=21.0, sqm_moon=19.0)
    altra = banco.uscita("2026-01-02", 2, sqm_dark=21.4)
    for n, ora, sqm in ((notte, 23, 21.0), (altra, 23, 21.2), (notte, 1, 21.5)):
        banco.conn.execute("INSERT INTO night_sky_hours VALUES (?, ?, 1, ?)", (n, ora, sqm))
    cielo = chiedi()["sky"]
    assert cielo["dark"] == pytest.approx(21.2)
    assert cielo["months"][0] == {"month": 1, "dark": 21.2, "moon": 19.0, "nights": 2}
    assert [(h["hour"], round(h["dark"], 2), h["nights"]) for h in cielo["hours"]] == [
        (23, 21.1, 2),
        (1, 21.5, 1),
    ]
    assert chiedi()["bortle"] == {"bortle": None, "nights": 0, "months": 0, "propose": False}


def test_the_sky_of_the_year_asked_and_its_axes(banco, chiedi):
    """Tre tratti per asse, meno degli altri grafici; mezzogiorno apre la notte."""
    prima = banco.uscita("2024-01-01", 2, sqm_dark=15.0)
    notte = banco.uscita("2025-10-01", 2, sqm_dark=21.0, sqm_moon=19.0)
    for n, ora, sqm in ((prima, 5, 15.0), (notte, 11, 19.0), (notte, 12, 20.0), (notte, 23, 21.0)):
        banco.conn.execute("INSERT INTO night_sky_hours VALUES (?, ?, 1, ?)", (n, ora, sqm))
    cielo = chiedi(year=2025)["sky"]
    asse = {"low": 19.0, "high": 21.0, "ticks": [19.0, 20.0, 21.0]}
    assert (cielo["dark"], cielo["months_axis"], cielo["hours_axis"]) == (21.0, asse, asse)
    assert [m["month"] for m in cielo["months"] if m["nights"]] == [10]
    assert len(cielo["months"]) == 12
    assert [h["hour"] for h in cielo["hours"]] == [12, 23, 11]


def test_the_measured_bortle_is_offered_until_the_site_has_it(banco, chiedi):
    banco.uscita("2026-01-01", 2)
    banco.conn.execute(
        "INSERT INTO site_sky_measures VALUES (1, 30, 6, 21.4, '2025-09-01', '2026-01-01', '[]',"
        " ?)",
        (LATER,),
    )
    detto = chiedi()["bortle"]
    assert (detto["nights"], detto["months"], detto["propose"]) == (30, 6, True)
    banco.conn.execute("INSERT INTO site_sky_dismissed VALUES (1, ?)", (detto["bortle"],))
    assert chiedi()["bortle"]["propose"] is False
    banco.conn.execute("DELETE FROM site_sky_dismissed")
    banco.conn.execute("UPDATE sites SET sky_sqm = 21.4, sky_source = 'scale' WHERE id = 1")
    assert chiedi()["bortle"]["propose"] is False


def _mesi(griglia, anno):
    return next(r["months"] for r in griglia["years"] if r["year"] == anno)


def test_the_grid_counts_good_nights_and_nights_out(banco, chiedi):
    banco.uscita("2025-11-01", 2)
    banco.uscita("2026-01-10", 2)
    banco.cielo(2025, buone={"2025-11-03", "2025-11-04"})
    banco.cielo(2026, buone={"2026-01-10"}, fino="09-24")
    g = chiedi("/seasons")
    assert _mesi(g, 2025)[0]["empty"] == "before"
    assert (_mesi(g, 2025)[10]["value"], _mesi(g, 2025)[10]["good"]) == (1, 2)
    assert (_mesi(g, 2026)[0]["value"], _mesi(g, 2026)[1]["value"]) == (1, 0)
    assert _mesi(g, 2026)[11]["empty"] == "future"
    assert (_mesi(g, 2026)[0]["step"], _mesi(g, 2026)[1]["step"]) == (4, 0)


def test_a_month_still_waiting_for_its_weather_does_not_say_good_nights(banco, chiedi):
    banco.uscita("2026-01-01", 2)
    banco.meteo("2026-01-01", 90)
    gennaio = _mesi(chiedi("/seasons"), 2026)[0]
    assert (gennaio["value"], gennaio["good"]) == (1, None)
    assert _mesi(chiedi("/seasons", measure="transparency"), 2026)[1]["empty"] == "waiting"


def test_the_sky_counts_every_night_and_the_frames_only_those_shot(banco, chiedi):
    banco.uscita("2026-01-01", 2, fwhm_zenith_arcsec=4.0)
    banco.uscita("2026-02-01", 2, fwhm_zenith_arcsec=2.0)
    banco.uscita("2026-03-01", 2)
    for data, voto in (("2026-01-01", 90), ("2026-01-02", 50), ("2026-01-03", 10)):
        banco.meteo(data, voto)
    limpido = _mesi(chiedi("/seasons", measure="transparency"), 2026)[0]
    assert (limpido["value"], limpido["nights"]) == (50, 3)
    fwhm = _mesi(chiedi("/seasons", measure="fwhm"), 2026)
    assert (fwhm[0]["value"], fwhm[0]["px"], fwhm[0]["step"]) == (4.0, 2.0, 0)
    assert (fwhm[1]["step"], fwhm[2]["empty"], fwhm[3]["empty"]) == (4, "not_measured", "not_out")


def test_the_grid_follows_the_setup(banco, chiedi):
    banco.uscita("2026-01-01", 2, hfd_zenith_arcsec=4.0)
    banco.uscita("2026-01-02", 2, rig=2, hfd_zenith_arcsec=2.0)
    assert _mesi(chiedi("/seasons", measure="hfd"), 2026)[0]["value"] == 3.0
    assert _mesi(chiedi("/seasons", measure="hfd", rig=2), 2026)[0]["value"] == 2.0


def test_the_seeing_says_from_when_it_was_kept(banco, chiedi):
    banco.uscita("2026-01-01", 2)
    assert _mesi(chiedi("/seasons", measure="seeing"), 2026)[0]["empty"] == "not_archived"
    for data, valore in (("2026-05-10", 1.5), ("2026-05-11", 2.5), ("2026-10-05", 9.0)):
        banco.conn.execute(
            "INSERT INTO weather_nights VALUES (1, ?, 'forecast', 'meteoblue', ?, '[]', ?)",
            (data, LATER, json.dumps({"seeing_arcsec": valore})),
        )
    g = chiedi("/seasons", measure="seeing")
    mesi = _mesi(g, 2026)
    assert g["seeing_since"] == "2026-05-10"
    assert (mesi[3]["empty"], mesi[4]["value"], mesi[5]["empty"]) == ("not_archived", 2, "no_data")


def test_the_mean_leaves_out_the_month_under_way(banco, chiedi):
    """Settembre 2026 non e' finito: non abbassa la media dei settembre interi."""
    for data in ("2024-01-05", "2024-09-01", "2024-09-02", "2025-09-01", "2025-09-02"):
        banco.uscita(data, 3)
    banco.uscita("2026-09-10", 3)
    g = chiedi("/seasons", measure="hours")
    settembre = g["means"][8]
    assert (settembre["value"], settembre["years"]) == (6 * 3600, 2)
    assert g["axis"]["low"] == 0


def test_the_winter_carries_the_december_before(banco, chiedi):
    """NOAA: dicembre, gennaio e febbraio sono un inverno solo."""
    banco.uscita("2024-12-01", 1)
    banco.uscita("2025-01-10", 2)
    banco.uscita("2025-07-10", 5)
    banco.uscita("2025-12-10", 8)
    banco.uscita("2026-02-10", 4)
    inverno, primavera, estate, _ = chiedi("/seasons", measure="hours")["seasons"]
    # winters 24-25 (3 h) and 25-26 (12 h)
    assert (inverno["value"], inverno["years"]) == (7.5 * 3600, 2)
    assert (primavera["value"], estate["value"]) == (0, 2.5 * 3600)


def test_a_winter_whose_weather_is_never_asked_does_not_lower_the_good_nights(banco, chiedi):
    """Il meteo di un anno senza notti non si chiede: quell'inverno non conta zero notti buone."""
    banco.uscita("2023-06-01", 1)
    banco.cielo(2023, buone={"2023-12-01", "2023-12-02", "2023-12-03"})
    banco.uscita("2025-06-01", 1)
    banco.cielo(2025, buone={"2025-01-01", "2025-12-01"})
    inverno = chiedi("/seasons")["seasons"][0]
    assert (inverno["value"], inverno["good"], inverno["years"]) == (0, None, 3)
    banco.uscita("2026-01-10", 1)
    banco.cielo(2026, buone={"2026-01-10"}, fino="09-24")
    inverno = chiedi("/seasons")["seasons"][0]
    assert (inverno["value"], inverno["good"], inverno["years"]) == (1, 2, 1)


def test_a_first_winter_from_january_says_its_good_nights(banco, chiedi):
    """Il dicembre prima della prima notte non e' un buco del meteo."""
    banco.uscita("2026-01-10", 1)
    banco.cielo(2026, buone={"2026-01-10", "2026-02-01"}, fino="09-24")
    inverno = chiedi("/seasons")["seasons"][0]
    assert (inverno["value"], inverno["good"], inverno["years"]) == (1, 2, 1)


def test_a_season_of_a_measure_puts_its_nights_together(banco, chiedi):
    banco.uscita("2025-03-01", 1, eccentricity=0.3)
    banco.uscita("2026-04-01", 1, eccentricity=0.5)
    stagioni = chiedi("/seasons", measure="eccentricity")["seasons"]
    assert (stagioni[1]["value"], stagioni[1]["nights"]) == (0.4, 2)
    assert stagioni[2]["value"] is None


@pytest.mark.parametrize(
    ("valori", "zero", "attesi"),
    [
        ([2.2, 4.4], False, [2.0, 3.0, 4.0, 5.0]),
        ([7.0], True, [0.0, 2.0, 4.0, 6.0, 8.0]),
        ([3.0, 3.0], False, [3.0, 3.25, 3.5, 3.75, 4.0]),
        ([0.31, 0.5], False, [0.3, 0.35, 0.4, 0.45, 0.5]),
    ],
)
def test_an_axis_has_round_values_around_the_data(valori, zero, attesi):
    asse = stats_facts.axis_of(valori, zero=zero)
    assert asse is not None and asse.ticks == attesi
    assert stats_facts.axis_of([]) is None


def test_the_page_s_night_is_the_shown_site_s(banco, db_path, monkeypatch):
    """Dalla rotta: alle 12 UTC a Phoenix e' ancora la notte prima, a Roma e' gia' quella dopo."""
    banco.conn.execute("UPDATE sites SET timezone = 'America/Phoenix' WHERE id = 2")
    banco.uscita("2026-09-01", 1, sito=2)
    banco.conn.commit()
    monkeypatch.setattr(statistics, "now_iso", lambda: "2026-09-30T12:00:00Z")
    with TestClient(create_app(db_path), base_url="http://localhost") as c:
        detto = c.get("/api/v1/statistics", params={"site": 2}).json()
    assert detto["choices"]["today"] == "2026-09-29"


def test_the_clock_is_the_site_s(banco, monkeypatch):
    """La notte di adesso al sito, non a casa: a mezzogiorno in punto cambia."""
    banco.conn.execute("UPDATE sites SET timezone = 'America/Phoenix' WHERE id = 2")
    monkeypatch.setattr(statistics, "now_iso", lambda: "2026-09-30T12:00:00Z")
    monkeypatch.setattr(
        statistics, "home_tonight", lambda c: OGGI if c is banco.conn else pytest.fail("no db")
    )
    sito = SimpleNamespace(id=2)
    assert statistics._clock(banco.conn, sito).today == dt.date(2026, 9, 29)
    assert statistics._clock(banco.conn, SimpleNamespace(id=1)).settled == "2026-09-24"
    assert statistics._clock(banco.conn, None).today == OGGI
    # a site without a zone takes home's night, not UTC's
    banco.conn.execute("UPDATE sites SET timezone = NULL WHERE id = 2")
    monkeypatch.setattr(statistics, "now_iso", lambda: "2026-12-01T12:00:00Z")
    assert statistics._clock(banco.conn, sito).today == OGGI
