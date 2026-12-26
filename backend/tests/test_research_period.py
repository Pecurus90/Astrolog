"""Il report di un periodo (passo 44.6.1.8, ricerca-registro.md): cosa entra fra due notti, i
periodi pronti, l'aspetto scelto dall'utente. Misure inventate."""

import base64
import datetime as dt
import io
import sqlite3

import pytest
from PIL import Image

from astrolog.api import research_report
from astrolog.api.backup import is_user_write
from astrolog.db.connect import connect
from astrolog.db.transaction import transaction
from astrolog.research import objects, period_report, register, report_template
from astrolog.research.objects import Words
from astrolog.research.period_report import ObjectReport, ReportCounts
from astrolog.research.report_template import Letters, ReportTemplate, Section
from astrolog.spine import backup
from group_bench import luogo
from test_research_reports import COLONNE, STELLA, aavso

ROTTA = research_report.router.prefix
DICEMBRE = (dt.date(2026, 12, 1), dt.date(2026, 12, 31))


@pytest.fixture
def db(db_path):
    c = connect(db_path)
    luogo(c)
    c.execute("UPDATE sites SET mpc_code = 'X99', name = 'Casa'")
    c.commit()
    yield c
    c.close()


def _ades(tre, *quando, stazione="X99"):
    righe = [f"{tre} |{stazione} |{q}:00Z |30 |0 |18.2 |0.12 |G" for q in quando]
    return "\n".join([COLONNE, *righe])


def _stato(db, dove, stato, circolare=None):
    db.execute(f"UPDATE register_measures SET state = ?, published_in = ? WHERE {dove}",  # noqa: S608
               (stato, circolare))  # fmt: skip


def _png(lati=(40, 20), modo="RGBA", formato="PNG", colore=(10, 20, 30, 0)):
    out = io.BytesIO()
    Image.new(modo, lati, colore[: len(modo)]).save(out, formato)
    return out.getvalue()


def _testo(raw):
    return base64.b64encode(raw).decode()


# --- cosa entra


def test_the_nights_at_the_edges_are_in(db):
    """La notte e' da mezzogiorno a mezzogiorno: le 2 del 1 dicembre sono ancora novembre."""
    fuori = ("2026-12-01T02:00", "2027-01-01T20:00")
    dentro = ("2026-12-01T20:00", "2027-01-01T02:00")
    register.put(db, "a", _ades("3202 | |", *fuori, *dentro))
    r = period_report.report(db, *DICEMBRE)
    assert (r.first, r.last) == ("2026-12-01", "2026-12-31")
    assert (r.total.measures, r.total.nights) == (2, 2)


def test_station_by_station_the_most_measures_first(db):
    register.put(db, "a", _ades("3202 | |", "2026-12-09T21:00", "2026-12-10T21:00"))
    register.put(db, "b", _ades("1 | |", "2026-12-09T21:00", "2026-12-09T22:00", stazione="Y88"))
    register.put(db, "c", _ades("2 | |", "2026-12-09T23:00", stazione="Y88"))
    _stato(db, "station = 'Y88' AND object_id = 2", "confirmed", "MPEC 2026-X1")
    _stato(db, "object_id = 3", "rejected")
    r = period_report.report(db, *DICEMBRE)
    assert [(s.code, s.site, s.counts) for s in r.stations] == [
        ("Y88", None, ReportCounts(1, 2, 3, 2, 0, 1)),
        ("X99", "Casa", ReportCounts(2, 1, 2, 0, 2, 0)),
    ]
    assert r.total == ReportCounts(2, 3, 5, 2, 2, 1)
    sola = period_report.report(db, *DICEMBRE, "X99")
    assert ([s.code for s in sola.stations], sola.total.measures) == (["X99"], 2)


def test_the_objects_the_last_measured_first(db):
    register.put(db, "a", _ades("3202 | |", "2026-12-09T21:00", "2026-12-10T21:00"))
    register.put(db, "b", _ades("1 | |", "2026-12-12T21:00"))
    register.put(db, "c", aavso(STELLA))
    _stato(db, "object_id = 1", "confirmed", "MPS 1")
    r = period_report.report(db, *DICEMBRE)
    assert r.objects[:2] == [
        ObjectReport("(1)", "asteroid", 1, 1, "provisional"),
        ObjectReport("(3202)", "asteroid", 2, 2, "confirmed"),
    ]  # fmt: skip
    vecchio = period_report.report(db, dt.date(1900, 1, 1), dt.date(2100, 1, 1)).objects
    assert {o.kind for o in vecchio} == {"asteroid", "star"}


def test_the_circulars_are_those_of_one_object_told_once(db):
    register.put(db, "a", _ades("3202 | |", *(f"2026-12-09T2{h}:00" for h in range(4))))
    _stato(db, "id <= 2", "confirmed", "MPEC 2026-X9")
    _stato(db, "id = 3", "confirmed", "MPS 2456789")
    _stato(db, "id = 4", "rejected", "MPEC 2026-X8")
    register.put(db, "b", _ades("1 | |", "2026-12-10T20:00", "2026-11-10T20:00"))
    _stato(db, "object_id = 2 AND at_utc > '2026-12'", "confirmed", "MPEC 2026-X10")
    _stato(db, "object_id = 2 AND at_utc < '2026-12'", "confirmed", "MPEC 2026-V1")
    assert period_report.report(db, *DICEMBRE).circulars == ["MPEC 2026-X10", "MPEC 2026-X9"]


def test_how_good_the_places_of_each_station_are(db):
    register.put(db, "a", _ades("3202 | |", *(f"2026-12-09T2{h}:00" for h in range(3))))
    register.put(db, "b", _ades("3202 | |", *(f"2026-11-09T2{h}:00" for h in range(3))))
    register.put(db, "c", _ades("1 | |", "2026-12-09T21:00", stazione="Y88"))
    db.execute(
        "INSERT INTO register_orbits SELECT id, at_utc, 30, CASE WHEN at_utc < '2026-12' THEN 1"
        " ELSE 0.0001 END, 0, 0, 0, 0, 45, '' FROM register_measures"
    )
    prima, seconda = period_report.report(db, *DICEMBRE).stations
    assert prima.quality is not None
    assert (prima.quality.count, round(prima.quality.rms, 3)) == (3, 0.36)
    assert seconda.quality is None


def test_the_quality_has_no_limit_of_a_screen(db, monkeypatch):
    monkeypatch.setattr(objects, "MEASURES_MOST", 1)
    register.put(db, "a", _ades("3202 | |", *(f"2026-12-09T2{h}:00" for h in range(3))))
    db.execute(
        "INSERT INTO register_orbits SELECT id, at_utc, 30, 0, 0, 0, 0, 0, 45, ''"
        " FROM register_measures"
    )
    (s,) = period_report.report(db, *DICEMBRE).stations
    assert s.quality is not None and s.quality.count == 3


def test_stations_with_as_many_measures_go_by_code(db):
    for tre, dove in (("1", "Y88"), ("2", "X99"), ("3", "Z77")):
        register.put(db, dove, _ades(f"{tre} | |", "2026-12-09T21:00", stazione=dove))
    assert [s.code for s in period_report.report(db, *DICEMBRE).stations] == ["X99", "Y88", "Z77"]


def test_one_out_of_the_counts_is_not_there(db):
    register.put(db, "a", _ades("3202 | |", "2026-12-09T21:00"))
    register.put(db, "b", _ades("1 | |", "2026-12-09T21:00"))
    objects.write(db, 2, Words(uncounted=True))
    r = period_report.report(db, *DICEMBRE)
    assert (r.total.measures, [o.name for o in r.objects]) == (1, ["(3202)"])


def test_nothing_measured_is_an_empty_report(db):
    r = period_report.report(db, *DICEMBRE)
    assert (r.total, r.stations, r.objects, r.circulars) == (ReportCounts(*[0] * 6), [], [], [])


@pytest.mark.parametrize(
    "oggi, attesi",
    [
        ("2026-12-26", ["2026-11-01 2026-11-30", "2026-09-27 2026-12-26",
                        "2026-01-01 2026-12-26", "2025-01-01 2025-12-31"]),
        ("2026-01-31", ["2025-12-01 2025-12-31", "2025-11-01 2026-01-31",
                        "2026-01-01 2026-01-31", "2025-01-01 2025-12-31"]),
        ("2026-05-31", ["2026-04-01 2026-04-30", "2026-03-01 2026-05-31",
                        "2026-01-01 2026-05-31", "2025-01-01 2025-12-31"]),
        ("2028-03-01", ["2028-02-01 2028-02-29", "2027-12-02 2028-03-01",
                        "2028-01-01 2028-03-01", "2027-01-01 2027-12-31"]),
    ],
)  # fmt: skip
def test_the_periods_ready(db, monkeypatch, oggi, attesi):
    monkeypatch.setattr(period_report, "home_tonight", lambda c: c and dt.date.fromisoformat(oggi))
    detti = period_report.periods(db)
    assert [f"{p.first} {p.last}" for p in detti] == attesi
    assert [p.name for p in detti] == ["last_month", "three_months", "this_year", "last_year"]


def test_the_months_measured_the_last_first(db):
    """Le 2 del 1 dicembre sono ancora novembre; chi e' fuori dai conti non fa un mese."""
    register.put(
        db, "a", _ades("1 | |", "2026-12-01T02:00", "2026-12-05T21:00", "2026-12-06T21:00")
    )
    register.put(db, "b", _ades("2 | |", "2024-02-10T21:00", stazione="Y88"))
    register.put(db, "c", _ades("3 | |", "2023-02-10T21:00"))
    objects.write(db, 3, Words(uncounted=True))
    assert [(m.month, m.first, m.last, m.measures) for m in period_report.months(db)] == [
        ("2026-12", "2026-12-01", "2026-12-31", 2), ("2026-11", "2026-11-01", "2026-11-30", 1),
        ("2024-02", "2024-02-01", "2024-02-29", 1),
    ]  # fmt: skip
    assert [m.month for m in period_report.months(db, "Y88")] == ["2024-02"]


# --- l'aspetto


def test_the_template_is_the_factory_s_until_it_is_written(db):
    assert report_template.read(db) == ReportTemplate(
        "", "#1e3a6e", "#f2a93b", Letters.OUTFIT, None
    )
    t = ReportTemplate("Gruppo Esempio", "#112233", "#445566", Letters.SERIF, None)
    report_template.write(db, t)
    report_template.write(db, t)
    assert report_template.read(db) == t
    assert db.execute("SELECT COUNT(*) FROM report_template").fetchone()[0] == 1


def test_the_parts_left_out_are_kept_and_come_back(db):
    t = ReportTemplate(hidden=(Section.STANDING, Section.NOTES))
    report_template.write(db, t)
    assert report_template.read(db) == t
    db.commit()
    dati = backup.collect(db, this_machine=False)
    report_template.write(db, ReportTemplate())
    db.commit()
    backup.restore(db, dati, this_machine=False)
    assert report_template.read(db) == t
    assert report_template.from_backup({"heading": "#112233", "hidden": "altro"}) is None


def test_a_logo_is_made_small_and_stays_see_through(db):
    report_template.write(db, ReportTemplate(logo=_testo(_png((1800, 100)))))
    tenuto = report_template.read(db).logo
    assert tenuto is not None
    im = Image.open(io.BytesIO(base64.b64decode(tenuto)))
    assert (im.format, im.size, im.mode) == ("PNG", (900, 50), "RGBA")
    assert im.getchannel("A").getextrema() == (0, 0)
    piccolo = report_template.small(_png((40, 20), "RGB", "JPEG"))
    im = Image.open(io.BytesIO(piccolo))
    assert (im.size, im.mode) == ((40, 20), "RGBA")


def test_a_logo_as_large_as_it_may_be_is_taken():
    raw = _png()
    pieno = raw + bytes(report_template.LOGO_BYTES - len(raw))
    assert report_template.small(pieno) == report_template.small(raw)


@pytest.mark.parametrize(
    "raw",
    [
        b"<svg onload=alert(1)>",
        b"",
        _png(modo="RGB", formato="GIF"),
        _png()[:40],
        b"\x89PNG" + bytes(report_template.LOGO_BYTES),
    ],
)
def test_what_is_no_logo_is_refused(raw):
    with pytest.raises(ValueError):
        report_template.small(raw)


def test_a_picture_that_would_fill_the_memory_is_refused(monkeypatch):
    monkeypatch.setattr(Image, "MAX_IMAGE_PIXELS", 100)
    with pytest.raises(ValueError):
        report_template.small(_png((15, 10)))


def test_a_refused_logo_leaves_the_template_as_it_was(db):
    report_template.write(db, ReportTemplate("Prima"))
    for logo in ("non e' base64!", _testo(b"niente")):
        with pytest.raises(ValueError), transaction(db):
            report_template.write(db, ReportTemplate("Dopo", logo=logo))
    assert report_template.read(db).title == "Prima"


def test_the_template_goes_in_the_backup_and_comes_back(db):
    t = ReportTemplate(
        "Gruppo", "#112233", "#445566", Letters.JAKARTA, _testo(report_template.small(_png()))
    )
    report_template.write(db, t)
    tenuto = report_template.read(db)
    db.commit()
    dati = backup.collect(db, this_machine=False)
    db.execute("DELETE FROM report_template")
    db.commit()
    backup.restore(db, dati, this_machine=False)
    assert report_template.read(db) == tenuto


@pytest.mark.parametrize(
    "campo, valore",
    [
        ("heading", "url(//x)"),
        ("accent", "#12345"),
        ("letters", "comic"),
        ("logo", "PHN2Zz4="),
        ("logo", "iVBORw0KGgo<b>"),
        ("title", "x" * 121),
        ("hidden", "<b>"),
    ],
)
def test_someone_else_s_backup_cannot_put_anything_else(db, campo, valore):
    riga = {"id": 1, "title": "", "heading": "#112233", "accent": "#112233", "letters": "outfit",
            "logo": None, "hidden": ""} | {campo: valore}  # fmt: skip
    with pytest.raises(sqlite3.IntegrityError):
        db.execute(
            "INSERT INTO report_template"
            " VALUES (:id, :title, :heading, :accent, :letters, :logo, :hidden)",
            riga,
        )


@pytest.mark.parametrize("logo", ["iVBORw0KGgo=A", "iVBORw0KGgoAA", "PHN2Zz4=", "è"])
def test_a_backup_s_logo_that_is_no_picture_stays_out(db, logo):
    """Comincia come un PNG, e la pagina cadrebbe leggendolo: resta il modello, senza."""
    riga = {"id": 1, "title": "Altri", "heading": "#112233", "accent": "#445566",
            "letters": "serif", "logo": logo}  # fmt: skip
    backup.restore(db, {"report_template": [riga]}, this_machine=False)
    assert report_template.read(db) == ReportTemplate(
        "Altri", "#112233", "#445566", Letters.SERIF, None
    )


def test_what_comes_after_the_template_in_a_backup_comes_back_too(db):
    register.put(db, "a", _ades("3202 | |", "2026-12-09T21:00"))
    objects.write(db, 1, Words("una nota"))
    report_template.write(db, ReportTemplate("Gruppo"))
    db.commit()
    dati = backup.collect(db, this_machine=False)
    db.execute("DELETE FROM register_notes")
    db.commit()
    backup.restore(db, dati, this_machine=False)
    visto = objects.one(db, 1)
    assert visto is not None and visto.words.note == "una nota"


def test_a_backup_s_huge_logo_is_made_small(db):
    riga = {"id": 1, "title": "", "heading": "#112233", "accent": "#445566", "letters": "outfit",
            "logo": _testo(_png((1800, 100)))}  # fmt: skip
    backup.restore(db, {"report_template": [riga]}, this_machine=False)
    logo = report_template.read(db).logo
    assert logo is not None
    assert Image.open(io.BytesIO(base64.b64decode(logo))).size == (900, 50)


@pytest.mark.parametrize(
    "riga",
    [
        {},
        {"heading": "url(//x)"},
        {"heading": "#112233", "letters": "comic"},
        {"heading": "#112233", "title": 3},
    ],
)
def test_a_backup_s_broken_template_does_not_stop_the_rest(db, riga):
    report_template.write(db, ReportTemplate("Mio"))
    db.commit()
    backup.restore(db, {"report_template": [riga]}, this_machine=False)
    assert report_template.read(db).title == "Mio"


def test_the_template_is_among_the_writes_that_renew_the_backup():
    assert is_user_write("PUT", f"{ROTTA}/template")
    assert is_user_write("PUT", f"{ROTTA}/issue")


# --- le rotte


def test_the_routes(client_vuoto, db):
    register.put(db, "a", _ades("3202 | |", "2026-12-09T21:00"))
    db.commit()
    date = {"first": "2026-12-01", "last": "2026-12-31"}
    r = client_vuoto.get(ROTTA, params=date).json()
    assert (r["total"]["measures"], r["stations"][0]["site"], r["objects"][0]["state"]) == (
        1, "Casa", "provisional",
    )  # fmt: skip
    assert client_vuoto.get(ROTTA, params=date | {"station": "Y88"}).json()["stations"] == []
    r = client_vuoto.get(ROTTA, params={"first": "2026-12-02", "last": "2026-12-01"})
    assert (r.status_code, r.json()["detail"]["code"]) == (422, "backwards")
    assert client_vuoto.get(ROTTA, params={"first": "2026-12-02", "last": "2026-12-02"}).is_success
    assert len(client_vuoto.get(f"{ROTTA}/periods").json()) == 4
    assert [m["month"] for m in client_vuoto.get(f"{ROTTA}/months").json()] == ["2026-12"]
    assert client_vuoto.get(f"{ROTTA}/months", params={"station": "Y88"}).json() == []


def test_the_routes_of_the_template(client_vuoto):
    di_fabbrica = client_vuoto.get(f"{ROTTA}/template").json()
    assert di_fabbrica == {
        "title": "", "heading": "#1e3a6e", "accent": "#f2a93b", "letters": "outfit", "logo": None,
        "hidden": [],
    }  # fmt: skip
    mio = di_fabbrica | {"title": "Gruppo", "logo": _testo(_png())}
    r = client_vuoto.put(f"{ROTTA}/template", json=mio).json()
    assert r["title"] == "Gruppo" and r == client_vuoto.get(f"{ROTTA}/template").json()
    assert Image.open(io.BytesIO(base64.b64decode(r["logo"]))).size == (40, 20)
    male = client_vuoto.put(f"{ROTTA}/template", json=mio | {"logo": _testo(b"niente")})
    assert (male.status_code, male.json()["detail"]["code"]) == (422, "not_a_logo")
    for campo, valore in (
        ("hidden", ["x"]),
        ("heading", "red"),
        ("heading", "#1E3A6E"),
        ("letters", "x"),
    ):
        r = client_vuoto.put(f"{ROTTA}/template", json=mio | {campo: valore})
        assert r.status_code == 422
