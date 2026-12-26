"""Le pagine disegnate del report (passo 44.6.1.9, ricerca-registro.md): quando si e' lavorato, i
protagonisti, la precisione, le parole dell'utente per un periodo. Misure inventate."""

import datetime as dt
import sqlite3

import pytest

from astrolog.db.connect import connect
from astrolog.research import (
    by_measure,
    elements,
    objects,
    period_report,
    ranking,
    register,
    report_issue,
    report_pages,
)
from astrolog.research.objects import Words
from astrolog.research.ranking import Counted
from astrolog.research.report_issue import ReportIssue
from astrolog.research.report_pages import StarReason, WorkBar
from astrolog.research.statistics import KindCount
from astrolog.spine import backup
from group_bench import luogo
from test_research_elements import EROS, _detto
from test_research_reports import COLONNE, STELLA, aavso

ROTTA = "/api/v1/research/report"
ANNO = (dt.date(2026, 1, 1), dt.date(2026, 12, 31))


@pytest.fixture
def db(db_path):
    c = connect(db_path)
    luogo(c)
    c.execute("UPDATE sites SET mpc_code = 'X99'")
    c.commit()
    yield c
    c.close()


def _ades(tre, *quando, stazione="X99", mag="18.2"):
    righe = [f"{tre} |{stazione} |{q}:00Z |30 |0 |{mag} |0.12 |G" for q in quando]
    return "\n".join([COLONNE, *righe])


def _sera(giorno, quante=1):
    return [f"{giorno}T21:{m:02}" for m in range(quante)]


def _pagine(db, first=ANNO[0], last=ANNO[1], stars=(), station=None):
    return period_report.report(db, first, last, station, stars).pages


def _orbite(db, residuo=0.3, altezza="45"):
    db.execute(
        "INSERT INTO register_orbits"  # noqa: S608 - constant text
        f" SELECT id, at_utc, 30, ?, 0, 0, 0, 0, {altezza}, '' FROM register_measures",
        (residuo / 3600,),
    )


# --- quando si e' lavorato


def test_a_bar_a_month_beside_the_same_nights_a_year_before(db):
    register.put(db, "a", _ades("1 | |", *_sera("2026-02-10", 4), *_sera("2026-03-05", 2)))
    register.put(db, "b", _ades("2 | |", *_sera("2025-02-15"), *_sera("2025-02-25", 3)))
    a = _pagine(db, dt.date(2026, 2, 3), dt.date(2026, 4, 20)).activity
    assert a.bars == [
        WorkBar(2026, 2, None, 4, 4, 1, 1, 1, 0, 1 / 3),
        WorkBar(2026, 3, None, 2, 0, 0.5, 0, 0.5, 1 / 3, 1 / 3),
        WorkBar(2026, 4, None, 0, 0, 0, 0, 0, 2 / 3, 1 / 3),
    ]  # fmt: skip


def test_a_short_period_has_a_bar_a_night_and_no_calendar(db):
    register.put(db, "a", _ades("1 | |", *_sera("2026-02-10", 4)))
    register.put(db, "b", _ades("2 | |", *_sera("2025-02-10"), *_sera("2025-02-25", 3)))
    a = _pagine(db, dt.date(2026, 2, 9), dt.date(2026, 2, 11)).activity
    assert [(b.month, b.day, b.count, b.before) for b in a.bars] == [
        (2, 9, 0, 0), (2, 10, 4, 1), (2, 11, 0, 0),
    ]  # fmt: skip
    assert a.calendars == []
    due_mesi = _pagine(db, dt.date(2026, 1, 1), dt.date(2026, 3, 3)).activity
    assert (len(due_mesi.bars), due_mesi.bars[-1].day) == (62, 3)
    di_piu = _pagine(db, dt.date(2026, 1, 1), dt.date(2026, 3, 4)).activity
    assert (len(di_piu.bars), len(di_piu.calendars)) == (3, 1)


def test_the_first_and_the_last_night_are_in(db):
    """In questo periodo e nello stesso dell'anno prima, a mesi e a notti."""
    dentro = ["2026-02-03", "2026-10-20", "2025-02-03", "2025-10-20"]
    fuori = ["2026-02-02", "2026-10-21", "2025-02-02", "2025-10-21"]
    register.put(db, "a", _ades("1 | |", *(q for g in (*dentro, *fuori) for q in _sera(g))))
    p = _pagine(db, dt.date(2026, 2, 3), dt.date(2026, 10, 20))
    assert [(b.month, b.count, b.before) for b in p.activity.bars if b.count or b.before] == [
        (2, 1, 1), (10, 1, 1),
    ]  # fmt: skip
    assert [(s.id, s.first, s.last) for s in p.stars] == [(1, "2026-02-03", "2026-10-20")]
    assert p.precision.shown_arcsec == by_measure.SHOWN


def test_the_29_february_is_the_28_a_year_later(db):
    register.put(db, "a", _ades("1 | |", *_sera("2024-02-29", 5)))
    febbraio = _pagine(db, dt.date(2025, 2, 1), dt.date(2025, 2, 28)).activity
    assert (febbraio.bars[-1].day, febbraio.bars[-1].before) == (28, 5)
    lungo = _pagine(db, dt.date(2025, 2, 1), dt.date(2025, 5, 31)).activity
    assert lungo.bars[0].before == 5


def test_a_long_period_has_a_bar_a_year(db):
    register.put(db, "a", _ades("1 | |", *_sera("2024-06-10", 2), *_sera("2026-06-10")))
    lungo = _pagine(db, dt.date(2024, 1, 1), dt.date(2026, 1, 31)).activity
    assert [(b.year, b.month, b.count) for b in lungo.bars] == [
        (2024, None, 2), (2025, None, 0), (2026, None, 0),
    ]  # fmt: skip
    due = _pagine(db, dt.date(2024, 1, 1), dt.date(2025, 12, 31)).activity
    assert [(b.year, b.month) for b in due.bars] == [
        (y, m) for y in (2024, 2025) for m in range(1, 13)
    ]


def test_the_calendar_puts_a_week_in_a_column(db):
    """Il 1 gennaio 2026 e' giovedi': quarta riga della prima colonna."""
    register.put(db, "a", _ades("1 | |", *_sera("2026-01-05")))
    (c,) = _pagine(db).activity.calendars
    assert (c.year, len(c.nights)) == (2026, 365)
    dove = {n.night: (n.column, n.row) for n in c.nights}
    assert (dove["2026-01-01"], dove["2026-01-04"], dove["2026-01-05"]) == ((0, 3), (0, 6), (1, 0))
    assert dove["2026-12-31"] == (52, 3)
    pezzo = _pagine(db, dt.date(2025, 12, 30), dt.date(2026, 3, 2)).activity.calendars
    assert [(c.year, c.nights[0].night, c.nights[-1].night) for c in pezzo] == [
        (2025, "2025-12-30", "2025-12-31"), (2026, "2026-01-01", "2026-03-02"),
    ]  # fmt: skip


def test_the_shades_are_quarters_of_the_nights_worked(db):
    """Una notte da cento misure non fa sbiadire le altre."""
    for g, quante in ((1, 1), (2, 2), (3, 3), (4, 4), (5, 60)):
        register.put(db, str(g), _ades("1 | |", *_sera(f"2026-01-0{g}", quante)))
    (c,) = _pagine(db).activity.calendars
    assert [(n.count, n.level) for n in c.nights[:6]] == [
        (1, 1), (2, 1), (3, 2), (4, 3), (60, 4), (0, 0),
    ]  # fmt: skip


def test_only_the_last_years_have_a_calendar(db):
    register.put(db, "a", _ades("1 | |", *_sera("2020-06-10")))
    anni = _pagine(db, dt.date(2019, 5, 1), dt.date(2026, 5, 1)).activity.calendars
    assert [c.year for c in anni] == [2024, 2025, 2026]


def test_the_kinds_of_the_period(db):
    register.put(db, "a", _ades("1 | |", *_sera("2026-01-05", 3), *_sera("2025-01-05")))
    register.put(db, "b", _ades("2 | |", *_sera("2026-01-05")))
    register.put(db, "c", aavso(STELLA))
    db.execute("UPDATE register_measures SET at_utc = '2026-03-01T21:00:00.000Z' WHERE object_id=3")
    assert _pagine(db).activity.kinds == [
        KindCount("asteroid", 2, 4, 1), KindCount("star", 1, 1, 0.25),
    ]  # fmt: skip


def test_an_empty_period_draws_nothing(db):
    p = _pagine(db)
    assert {(b.count, b.share, b.share_before) for b in p.activity.bars} == {(0, 0, 0)}
    assert {n.level for n in p.activity.calendars[0].nights} == {0}
    assert (p.activity.kinds, p.stars, p.precision.dots, p.precision.summary) == ([], [], [], None)


# --- i protagonisti


def _molti(db):
    """Sei oggetti: il 6 il piu' misurato, il 2 in una MPEC, il 3 con priorita'."""
    for k in range(1, 7):
        register.put(db, str(k), _ades(f"{k} | |", *_sera(f"2026-05-0{k}", k)))
    db.execute(
        "UPDATE register_measures SET state = 'confirmed', published_in = 'MPEC 2026-A1'"
        " WHERE object_id = 2"
    )
    objects.write(db, 3, Words(priority=True))


def test_the_pressing_then_the_published_then_the_most_measured(db):
    _molti(db)
    assert [(s.name, s.why) for s in _pagine(db).stars] == [
        ("(3)", StarReason.PRIORITY), ("(2)", StarReason.CIRCULAR),
        ("(6)", StarReason.MEASURES), ("(5)", StarReason.MEASURES),
    ]  # fmt: skip


def test_the_user_s_are_those_and_no_other(db):
    _molti(db)
    scelti = ["(1)", "(4)", "(1)", "chi non c'e'"]
    stelle = _pagine(db, stars=scelti).stars
    assert [(s.name, s.why) for s in stelle] == [("(1)", "chosen"), ("(4)", "chosen")]
    register.put(db, "7", _ades("7 | |", *_sera("2026-05-09")))
    assert len(_pagine(db, stars=[f"({k})" for k in range(1, 8)]).stars) == 6
    assert len(_pagine(db, stars=["chi non c'e'"]).stars) == 4  # nessuno dei suoi: si propone


def test_a_page_tells_only_of_the_period(db):
    register.put(db, "a", _ades("3202 | |", *_sera("2026-05-01", 3), *_sera("2026-05-04", 2)))
    register.put(db, "b", _ades("3202 | |", *_sera("2025-05-01", 4)))
    db.execute(
        "UPDATE register_measures SET state = 'confirmed', published_in = CASE"
        " WHEN at_utc < '2026' THEN 'MPEC 2025-A1' ELSE 'MPEC 2026-A1' END"
    )
    _orbite(db)
    (s,) = _pagine(db).stars
    assert (s.nights, s.measures, s.first, s.last) == (2, 5, "2026-05-01", "2026-05-04")
    assert (s.kind, s.confirmed, s.circulars) == ("asteroid", 5, ["MPEC 2026-A1"])
    assert s.quality is not None and s.quality.count == 5
    assert [len(c.points) for c in s.curves] == [5]


def test_the_states_of_its_measures_are_counted(db):
    register.put(db, "a", _ades("1 | |", *_sera("2026-05-01", 6)))
    db.execute(
        "UPDATE register_measures SET state = 'confirmed', published_in = 'MPS 1' WHERE id <= 3"
    )
    db.execute("UPDATE register_measures SET state = 'rejected' WHERE id = 6")
    (s,) = _pagine(db).stars
    assert (s.confirmed, s.provisional, s.rejected) == (3, 2, 1)


def test_the_curve_of_a_past_period_is_whole(db, monkeypatch):
    """Molte misure venute dopo non la spingono fuori dal tetto di uno schermo."""
    monkeypatch.setattr(objects, "MEASURES_MOST", 4)
    register.put(db, "a", _ades("1 | |", *_sera("2025-05-01", 5)))
    register.put(db, "b", _ades("1 | |", *_sera("2026-05-01", 9)))
    (s,) = _pagine(db, dt.date(2025, 1, 1), dt.date(2025, 12, 31)).stars
    assert [len(c.points) for c in s.curves] == [5]


def test_the_most_measured_band_comes_first(db):
    register.put(db, "a", _ades("1 | |", *_sera("2026-05-01", 2)))
    register.put(db, "b", _ades("1 | |", *_sera("2026-05-02", 4)).replace("|G", "|R"))
    (s,) = _pagine(db).stars
    assert [(c.band, len(c.points)) for c in s.curves] == [("R", 4), ("G", 2)]


def test_the_orbit_is_shown_at_the_last_measure(db, monkeypatch):
    monkeypatch.setattr(elements, "_fetch", lambda url: _detto(EROS))
    register.put(db, "a", _ades("433 | |", *_sera("2026-05-01"), *_sera("2026-06-01")))
    register.put(db, "b", _ades("1 | |", *_sera("2026-05-01")))
    elements._ask(db, 1, "433", dt.datetime(2026, 12, 1, tzinfo=dt.UTC))
    eros, altro = _pagine(db).stars
    assert eros.orbit is not None and eros.orbit.view is not None
    assert eros.orbit.at == "2026-06-01T21:00:00.000Z"
    assert altro.orbit is None


# --- la precisione e il posto


def test_the_precision_is_of_the_period(db):
    register.put(db, "a", _ades("1 | |", *_sera("2026-05-01", 10), mag="17"))
    register.put(db, "b", _ades("2 | |", *_sera("2026-05-02", 10), mag="19"))
    register.put(db, "c", _ades("3 | |", *_sera("2025-05-02", 10), mag="15"))
    _orbite(db, altezza="20 + 2 * id")
    p = _pagine(db).precision
    assert p.summary is not None
    assert (len(p.dots), p.summary.count, round(p.summary.rms, 3)) == (20, 20, 0.3)
    assert [d.factor for d in p.bands] == ["magnitude", "altitude"]
    assert [(b.low, b.count) for b in p.bands[0].bands] == [(17, 10), (19, 10)]


def test_the_place_is_of_the_year_the_period_ends_in(db):
    stazioni = [Counted("X99", "Casa", "Italy", 3), Counted("A00", "Altri", "Italy", 9)]
    ranking._keep(
        db, 2026, "2026-12-25T05:00:00Z", stazioni, dt.datetime(2026, 12, 26, tzinfo=dt.UTC)
    )
    s = _pagine(db, dt.date(2025, 6, 1), dt.date(2026, 5, 31)).standing
    assert (s.year, [r.place for r in s.world if r.mine]) == (2026, [2])
    assert _pagine(db, station="Y88").standing.world == []


# --- le parole dell'utente


def test_the_words_of_a_period_are_of_that_one(db):
    assert report_issue.read(db, *ANNO, None) == ReportIssue("", ())
    report_issue.write(db, *ANNO, None, ReportIssue("Ai soci", ["(1)", "(2)"]))
    report_issue.write(db, *ANNO, "X99", ReportIssue("Solo casa", []))
    tutte = report_issue.read(db, *ANNO, None)
    assert (tutte.words, list(tutte.stars)) == ("Ai soci", ["(1)", "(2)"])
    assert report_issue.read(db, *ANNO, "X99").words == "Solo casa"
    assert report_issue.read(db, ANNO[0], dt.date(2026, 6, 30), None).words == ""
    report_issue.write(db, *ANNO, None, ReportIssue("Di nuovo"))
    assert report_issue.read(db, *ANNO, None).words == "Di nuovo"


def test_the_words_go_in_the_backup_and_come_back(db):
    report_issue.write(db, *ANNO, None, ReportIssue("Ai soci", ["(1)"]))
    db.commit()
    dati = backup.collect(db, this_machine=False)
    db.execute("DELETE FROM report_issues")
    db.commit()
    backup.restore(db, dati, this_machine=False)
    tornato = report_issue.read(db, *ANNO, None)
    assert (tornato.words, list(tornato.stars)) == ("Ai soci", ["(1)"])


@pytest.mark.parametrize(
    "stelle, lette",
    [
        ("{}", []),
        ("3", []),
        ('["(1)", 3, null]', ["(1)"]),
        (r'["\ud800", "(1)"]', ["(1)"]), (f'["{"x" * 101}"]', []),
        (f'["{"x" * 100}"]', ["x" * 100]),
        ('["a","b","c","d","e","f","g"]', list("abcdef")),
    ],
)  # fmt: skip
def test_the_objects_of_someone_else_s_backup_are_names_or_nothing(db, stelle, lette):
    db.execute(
        "INSERT INTO report_issues VALUES ('2026-01-01', '2026-12-31', '', '', ?)", (stelle,)
    )
    assert list(report_issue.read(db, *ANNO, None).stars) == lette


@pytest.mark.parametrize(
    "guasto",
    [
        {"words": "x" * 2001},
        {"from_night": "ieri"},
        {"stars": "["},
        {"to_night": None},
        {"words": "\ud800"},
        {"stars": "[" * 100_000},
    ],  # fmt: skip
)
def test_a_broken_period_in_a_backup_does_not_stop_the_rest(db, guasto):
    buona = {"from_night": "2026-01-01", "to_night": "2026-12-31", "station": "",
             "words": "Ai soci", "stars": "[]"}  # fmt: skip
    altra = buona | {"to_night": "2026-11-30"} | guasto
    backup.restore(db, {"report_issues": [altra, buona | {"station": None}]}, this_machine=False)
    assert db.execute("SELECT COUNT(*) FROM report_issues").fetchone()[0] == 1
    assert report_issue.read(db, *ANNO, None).words == "Ai soci"


def test_a_backup_brings_back_the_longest_words_of_a_station(db):
    riga = {"from_night": "2026-01-01", "to_night": "2026-12-31", "station": "X99",
            "words": "x" * 2000, "stars": '["(1)"]'}  # fmt: skip
    backup.restore(db, {"report_issues": [riga]}, this_machine=False)
    assert report_issue.read(db, *ANNO, "X99") == report_issue.ReportIssue("x" * 2000, ["(1)"])
    assert report_issue.read(db, *ANNO, None).words == ""


@pytest.mark.parametrize("parole, stelle", [("x" * 2001, "[]"), ("", "[")])
def test_the_table_takes_nothing_longer_or_broken(db, parole, stelle):
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("INSERT INTO report_issues VALUES ('a', 'b', '', ?, ?)", (parole, stelle))


def test_the_routes(client_vuoto, db):
    _molti(db)
    db.commit()
    date = {"first": "2026-01-01", "last": "2026-12-31"}
    r = client_vuoto.get(ROTTA, params=date | {"stars": ["(4)", "(1)"]}).json()
    assert [s["name"] for s in r["pages"]["stars"]] == ["(4)", "(1)"]
    assert client_vuoto.get(ROTTA, params=date | {"stars": ["x"] * 7}).status_code == 422
    vuoto = client_vuoto.get(f"{ROTTA}/issue", params=date).json()
    assert vuoto == {"words": "", "stars": []}
    mio = {"words": "Ai soci", "stars": ["(4)"]}
    assert client_vuoto.put(f"{ROTTA}/issue", params=date, json=mio).json() == mio
    assert client_vuoto.get(f"{ROTTA}/issue", params=date).json() == mio
    altra = date | {"station": "X99"}
    assert client_vuoto.get(f"{ROTTA}/issue", params=altra).json() == vuoto
    lungo = {"words": "x" * 2001, "stars": []}
    assert client_vuoto.put(f"{ROTTA}/issue", params=date, json=lungo).status_code == 422
    assert report_pages.STARS_MOST == 6
