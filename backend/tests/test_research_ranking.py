"""Il tuo posto fra le stazioni (passo 44.6.1.6, ricerca-registro.md): la pagina di MPEC Watch,
quando si rilegge, chi si mostra. Stazioni e conteggi inventati, nella forma vera."""

import datetime as dt
from types import SimpleNamespace

import pytest

from astrolog.api import orbits, research_statistics
from astrolog.db.connect import connect
from astrolog.research import checks, ranking, register
from astrolog.research.ranking import Counted, RankedStation, Standing
from group_bench import luogo
from test_research_binaries import _http
from test_research_reports import COLONNE, STELLA, aavso

ORA = dt.datetime(2026, 12, 26, 7, 0, tzinfo=dt.UTC)
CAMPI = ("code", "obs", "city", "county", "state", "country", "nmpec", "ndisc")
FATTA = "2026-12-25T05:23:23Z"


def _pagina(*stazioni, campi=CAMPI, fatta="Last update: UTC 2026-12-25 05:23:23", righe=1000):
    """Le stazioni dette, poi tante senza circolari quante ne servono a fare la lista."""
    testa = "".join(f'<th data-field="{c}" data-sortable="true">X</th>' for c in campi)
    piene = [*stazioni, *((f"{k:04}", "Vuota", "", 0) for k in range(righe - len(stazioni)))]
    corpo = "".join(
        f'<tr>\n<td>{c}</td>\n<td><a href="https://x/{c}">{n}</a></td>\n<td></td><td></td><td></td>'
        f"<td>{p}</td><td>{m}</td><td>0</td></tr>"
        for c, n, p, m in piene
    )
    return f'{fatta}<table><thead><tr class="tr-class-1">{testa}</tr></thead>{corpo}</table>'


@pytest.fixture
def db(db_path):
    c = connect(db_path)
    luogo(c)
    c.execute("UPDATE sites SET mpc_code = 'X99'")
    c.commit()
    yield c
    c.close()


@pytest.fixture
def sito(monkeypatch):
    """Gli indirizzi chiesti; `dice` cambia la risposta."""
    stato = {"chiesti": [], "dice": lambda url: _pagina(("X99", "Casa", "Italy", 3))}

    def risponde(url):
        stato["chiesti"].append(url)
        return stato["dice"](url)

    monkeypatch.setattr(ranking, "_fetch", risponde)
    return stato


def _misure(db, *anni, stazione="X99"):
    righe = [f"3202 | | |{stazione} |{a}-01-10T21:00:00Z |30 |0 |18.2 |0.12 |G" for a in anni]
    register.put(db, "-".join(map(str, anni)), "\n".join([COLONNE, *righe]))
    db.commit()


def _anno(db, *stazioni, anno=2026):
    ranking._keep(db, anno, FATTA, [Counted(*s) for s in stazioni], ORA)
    db.commit()


def test_a_page_is_read():
    fatta, tutte = ranking.read(
        _pagina(("X99", "Casa d&#39;Alto", "Italy", 3), ("Y88", " Mare ", "", 0))
    )
    assert fatta == FATTA
    assert tutte[:2] == [Counted("X99", "Casa d'Alto", "Italy", 3), Counted("Y88", "Mare", None, 0)]
    assert len(tutte) == 1000


@pytest.mark.parametrize(
    "pagina",
    [
        None,
        {"a": 1},
        "ci scusiamo",
        _pagina(righe=999),
        _pagina(fatta=""),
        _pagina(campi=("code", "obs", "city", "county", "country", "state", "nmpec")),
        _pagina(("X99", "Casa", "Italy", "molte")),
    ],
)
def test_what_is_not_the_list_is_refused(pagina):
    with pytest.raises(ValueError):
        ranking.read(pagina)


def test_this_year_every_day_and_only_with_a_station(db, sito):
    db.execute("UPDATE sites SET mpc_code = NULL")
    assert ranking.step(db, ORA) is None
    db.execute("UPDATE sites SET mpc_code = 'X99'")
    assert ranking.step(db, ORA) == "ok"
    assert ranking.step(db, ORA + dt.timedelta(hours=23)) is None
    assert ranking.step(db, ORA + dt.timedelta(days=1)) == "ok"
    assert sito["chiesti"] == ["https://sbnmpc.astro.umd.edu/mpecwatch/obs-2026.html"] * 2
    r = db.execute("SELECT * FROM mpec_stations WHERE mpecs > 0").fetchall()
    assert [tuple(x) for x in r] == [(2026, "X99", "Casa", "Italy", 3)]
    assert tuple(db.execute("SELECT * FROM mpec_years").fetchone()) == (
        2026, FATTA, "2026-12-27T07:00:00.000Z", "2026-12-27T07:00:00.000Z",
    )  # fmt: skip


def test_every_year_measured_one_an_hour(db, sito):
    """Anche da una stazione non propria, o di sole stelle: la carta esce per ogni anno."""
    _misure(db, 1992, 1993, 2025, 2027)
    _misure(db, 2024, stazione="Y88")
    register.put(db, "stelle", aavso(STELLA.replace(STELLA.split(",")[1], "2460000.5")))
    db.commit()
    for ore in range(6):
        ranking.step(db, ORA + dt.timedelta(hours=ore))
    assert [u[-9:-5] for u in sito["chiesti"]] == ["2026", "2025", "2024", "2023", "1993"]


def test_a_year_that_does_not_read_leaves_the_turn_to_the_others(db, sito):
    _misure(db, 2025, 2024)
    buona = sito["dice"]
    sito["dice"] = lambda url: "non trovata" if "2025" in url else buona(url)
    for ore in range(14):
        ranking.step(db, ORA + dt.timedelta(hours=ore))
    assert [u[-9:-5] for u in sito["chiesti"]] == ["2026", "2025", "2024", "2025"]
    assert ranking.standing(db, 2024).updated_at == FATTA
    assert ranking.standing(db, 2025).updated_at is None


@pytest.mark.parametrize(
    "letto, ancora", [("2027-01-07T23:59:59.000Z", [2026]), ("2027-01-08T00:00:00.000Z", [])]
)
def test_a_past_year_is_settled_the_eighth_of_january(db, letto, ancora):
    _misure(db, 2026)
    db.execute("INSERT INTO mpec_years VALUES (2026, ?, ?, ?)", (FATTA, letto, letto))
    assert ranking._wanted(db, dt.datetime(2027, 2, 1, tzinfo=dt.UTC)) == [2027, *ancora]


def test_all_the_years_never_asked_the_last_first(db):
    _misure(db, 2024, 2025)
    assert ranking._wanted(db, ORA) == [2026, 2025, 2024]


def test_a_year_just_measured_does_not_wait_a_day(db, sito):
    ranking.step(db, ORA)
    assert ranking.step(db, ORA + dt.timedelta(hours=1)) is None
    _misure(db, 2025)
    assert ranking.step(db, ORA + dt.timedelta(hours=2)) == "ok"


def test_a_past_year_is_read_again_until_it_is_settled(db, sito):
    sette = dt.datetime(2027, 1, 7, 23, 0, tzinfo=dt.UTC)
    _misure(db, 2026)
    db.execute("UPDATE register_measures SET at_utc = '2026-06-01T00:00:00.000Z'")
    for quando in (sette, sette + dt.timedelta(minutes=30)):
        ranking.refresh(db, quando)
    assert [u[-9:-5] for u in sito["chiesti"]] == ["2027", "2026"]
    assert ranking._wanted(db, sette + dt.timedelta(hours=23)) == []
    assert ranking._wanted(db, sette + dt.timedelta(days=2)) == [2027, 2026]
    ranking.refresh(db, sette + dt.timedelta(days=2))
    ranking.refresh(db, sette + dt.timedelta(days=2))  # il 2026, dopo il 7 gennaio: e' a posto
    assert ranking._wanted(db, sette + dt.timedelta(days=9)) == [2027]


@pytest.mark.parametrize(
    "risposta, esito", [("ci scusiamo", "bad_answer"), (_http(403), "refused")]
)
def test_a_failure_leaves_the_copy_and_waits(db, sito, risposta, esito):
    ranking.step(db, ORA)

    def male(url):
        if isinstance(risposta, Exception):
            raise risposta
        return risposta

    sito["dice"] = male
    domani = ORA + dt.timedelta(days=1)
    assert ranking.step(db, domani) == esito
    assert ranking.standing(db, 2026).world[0].mpecs == 3
    stato = checks.state(db, ranking.AGENCY)
    assert (stato["next_at"], stato["changed"]) == ("2026-12-27T13:00:00.000Z", 0)
    assert ranking.step(db, domani + dt.timedelta(hours=5)) is None
    assert ranking.step(db, domani + dt.timedelta(hours=6)) == esito


def _riga(p, c, m, mia=False, salto=False):
    return RankedStation(p, c, c.lower(), m, mia, salto)


def _st(c, paese, m):
    return (c, c.lower(), paese, m)


def test_the_first_and_who_is_next_to_the_user(db):
    altre = [_st(f"A{k:02}", "Chile", 100 - k) for k in range(10)]
    _anno(db, *altre, _st("X99", "Italy", 50), _st("B01", "Italy", 60), _st("B02", "Chile", 9))
    s = ranking.standing(db, 2026)
    assert (s.year, s.updated_at) == (2026, FATTA)
    assert s.world == [
        _riga(1, "A00", 100), _riga(2, "A01", 99), _riga(11, "B01", 60, salto=True),
        _riga(12, "X99", 50, mia=True), _riga(13, "B02", 9),
    ]  # fmt: skip
    assert s.country == [_riga(1, "B01", 60), _riga(2, "X99", 50, mia=True)]


def test_equal_counts_have_the_same_place(db):
    _anno(db, _st("A00", "Italy", 9), _st("B00", "Italy", 3), _st("X99", "Italy", 3))
    assert [(r.place, r.code) for r in ranking.standing(db, 2026).world] == [
        (1, "A00"), (2, "B00"), (2, "X99"),
    ]  # fmt: skip


def test_the_user_first_has_nobody_before(db):
    """Chi e' primo non prende per vicino l'ultimo della lista."""
    _anno(db, _st("X99", "Italy", 9), *(_st(f"A{k}", "Chile", 8 - k) for k in range(4)))
    assert [r.code for r in ranking.standing(db, 2026).world] == ["X99", "A0"]


def test_a_station_no_circular_names_has_no_place(db):
    _anno(db, _st("A00", "Italy", 9), _st("X99", "Italy", 0))
    atteso = [_riga(1, "A00", 9), _riga(None, "X99", 0, mia=True)]
    s = ranking.standing(db, 2026)
    assert (s.world, s.country) == (atteso, atteso)


def test_the_dots_stand_before_who_has_no_place_too(db):
    db.execute(
        "INSERT INTO sites (name, latitude, longitude, timezone, is_default, created_at, mpc_code)"
        " VALUES ('Due', 1, 1, 'UTC', 0, '2026-01-01', 'Y88')"
    )
    tre = [_st("A1", "Chile", 9), _st("A2", "Chile", 8), _st("A3", "Chile", 7)]
    _anno(db, *tre, _st("X99", "Italy", 0), _st("Y88", "Chile", 0))
    s = ranking.standing(db, 2026)
    assert s.world == [
        _riga(1, "A1", 9), _riga(2, "A2", 8), _riga(None, "X99", 0, mia=True, salto=True),
        _riga(None, "Y88", 0, mia=True),
    ]  # fmt: skip
    assert s.country == [_riga(None, "X99", 0, mia=True)]  # chi e' di un altro paese non c'e'


def test_two_stations_and_one_alone(db):
    db.execute(
        "INSERT INTO sites (name, latitude, longitude, timezone, is_default, created_at, mpc_code)"
        " VALUES ('Due', 1, 1, 'UTC', 0, '2026-01-01', 'Y88')"
    )
    _anno(
        db, _st("X99", "Italy", 2), _st("Y88", "Chile", 5), _st("A00", "Chile", 9),
        _st("A01", "Chile", 8), _st("A02", "Chile", 7), _st("A03", "Italy", 1),
    )  # fmt: skip
    s = ranking.standing(db, 2026)
    assert [r.code for r in s.world if r.mine] == ["Y88", "X99"]
    assert [r.code for r in s.country] == ["A00", "A01", "A02", "Y88"]  # la piu' nominata decide
    s = ranking.standing(db, 2026, "X99")
    assert [r.code for r in s.world if r.mine] == ["X99"]
    assert [r.code for r in s.country] == ["X99", "A03"]


def test_without_a_country_only_the_world(db):
    _anno(db, _st("X99", None, 2), _st("A00", None, 9))
    s = ranking.standing(db, 2026)
    assert (len(s.world), s.country) == (2, [])


def test_nothing_read_or_not_known(db):
    assert ranking.standing(db, 2026) == Standing(2026, None, [], [])
    _anno(db, _st("A00", "Italy", 9))
    assert ranking.standing(db, 2026) == Standing(2026, FATTA, [], [])
    assert ranking.standing(db, 2025) == Standing(2025, None, [], [])


def test_the_hourly_round_asks_too(db, db_path, monkeypatch):
    chiesto = []
    monkeypatch.setattr(orbits.ranking, "step", lambda conn, now: chiesto.append(now.tzinfo))
    monkeypatch.setattr(orbits.elements, "step", lambda *a: None)
    monkeypatch.setattr(orbits.fetch, "step", lambda *a, **k: False)
    monkeypatch.setattr(orbits.residuals, "step", lambda *a: None)
    monkeypatch.setattr(orbits.published, "step", lambda *a: None)
    orbits.round_once(SimpleNamespace(db_path=db_path))  # pyright: ignore[reportArgumentType]
    assert chiesto == [dt.UTC]


def test_the_route(client_vuoto, db):
    _anno(db, _st("A00", "Italy", 9), _st("X99", "Italy", 3))
    rotta = f"{research_statistics.router.prefix}/standing"
    r = client_vuoto.get(rotta, params={"year": 2026}).json()
    assert (r["year"], r["updated_at"], len(r["world"])) == (2026, FATTA, 2)
    assert r["country"][1] == {
        "place": 2, "code": "X99", "name": "x99", "mpecs": 3, "mine": True, "after_gap": False,
    }  # fmt: skip
    r = client_vuoto.get(rotta, params={"year": 2026, "station": "A00"}).json()
    assert [x["mine"] for x in r["world"]] == [True, False]
    assert client_vuoto.get(rotta).status_code == 422
