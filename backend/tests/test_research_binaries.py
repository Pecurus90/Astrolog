"""L'elenco delle binarie a eclisse (passo 44.6.2, piano-della-notte.md «Ricerca»): i due elenchi
letti e uniti, lo scaricamento chiesto dall'utente, il giro del mese. Righe vere del 24/12/2026."""

import urllib.error
from datetime import UTC, datetime, timedelta

import pytest

from astrolog.api import research as api_research
from astrolog.clock import iso_z
from astrolog.db.connect import connect
from astrolog.research import binaries, lists, vizier

ORA = datetime(2026, 12, 24, 20, 0, tzinfo=UTC)
CRACOVIA = """STAR             M0     (ERR)        Period (ERR)           NUMBER OF MINIMA
Name            (HJD)                (Days)         all pri sec   e ccd   v  pg   p    YEARS        DATE
AND RT    ALL 2452500.352 (3)    0.6289287    (3)    15  14   1   0  15   0   0   0  2018-2021   17.Nov.21
AND BS    pri 2452502.45  (8)    3.14617      (1)    13  13   0   0   0   0   0  13  1939-1987   29.Dec.03
AND AS    PRI 2452500.1827(*)    2.4206098    (*)     4   4   0   0   4   0   0   0  2002-2008    4.Feb.09
CAS RZ    PRI 2452500.68  (1)    1.195233     (2)     9   9   0   0   9   0   0   0  2019-2021   30.Nov.21
CYG V367  ALL 2452510.77  (3)    18.59778     (7)    27  14  13   7   1   3   0  16  1940-2007    8.Feb.10
UMA W     ALL 2452500.209 (2)    0.3336313    (1)    22  16   6   0  22   0   0   0  2017-2020   17.Oct.20
VUL V495  SEC 2452502.191 (5)    1.635120     (2)    11   0  11   0  11   0   0   0  2014-2020   24.Oct.20
"""  # noqa: E501 - colonne vere di Cracovia
TESTA = "GCVS\tVarType\tmagMax\tl_Min1\tMin1\tM-m/D\t_RAJ2000\t_DEJ2000\n \t \tmag\t \tmag\t%\tdeg\tdeg\n--\t--\t--\t--\t--\t--\t--\t--"  # noqa: E501
STELLE = {
    "RT And": "RT And    \tEA/RS     \t 8.970\t  \t 9.830\t17 \t347.7920833\t+53.0258333",
    "BS And": "BS And    \tEA/SD:    \t10.800\t( \t 1.300\t15 \t010.5000000\t+40.0000000",
    "AS And": "AS And    \tEA        \t10.500\t  \t11.500\t15 \t010.5000000\t+40.0000000",
    "RZ Cas": "RZ Cas    \tEA        \t 6.180\t  \t 7.720\t17 \t042.2312917\t+69.6342778",
    "V367 Cyg": "V0367 Cyg \tEB/GS/SD: \t 6.670\t  \t 7.600\t   \t311.9982917\t+39.2876944",
    "W UMa": "W   UMa   \tEW/KW     \t 7.750\t  \t 8.480\t   \t145.9395833\t+55.9525000",
}


def _vizier(*righe: str) -> str:
    """Una risposta di VizieR: commenti, tre righe di testa, le stelle."""
    return "\n".join(["#", "# VizieR", "", TESTA, *(righe or STELLE.values()), ""])


@pytest.fixture
def conn(db_path):
    c = connect(db_path)
    yield c
    c.close()


@pytest.fixture(autouse=True)
def _poche(monkeypatch):
    """Sei stelle bastano qui; il minimo vero ha la sua prova."""
    monkeypatch.setattr(binaries, "LEAST_STARS", 1)


class Rete:
    """Cracovia e VizieR finti: rispondono, o cadono, per pezzo di indirizzo."""

    def __init__(self, **risposte):
        self.risposte, self.chiesti = risposte, []

    def __call__(self, url: str) -> str:
        self.chiesti.append(url)
        for pezzo, r in self.risposte.items():
            if pezzo in url:
                if isinstance(r, Exception):
                    raise r
                return r
        raise AssertionError(url)


def _http(codice: int) -> urllib.error.HTTPError:
    return urllib.error.HTTPError("https://x", codice, "no", None, None)  # type: ignore[arg-type]


BUONA = {"krakow": CRACOVIA, "unistra": _vizier(), "harvard": _vizier(), "idia": _vizier()}


def test_the_elements_read_the_error_on_the_last_digits_and_leave_out_unknown_ones():
    letti = dict(binaries.elements(CRACOVIA))
    assert set(letti) == {"RT AND", "BS AND", "RZ CAS", "V367 CYG", "W UMA"}  # no (*), no SEC
    rt = letti["RT AND"]
    assert (rt.t0_jd, rt.period_d, rt.last_year) == (2452500.352, 0.6289287, 2021)
    assert rt.t0_err_d == pytest.approx(0.003)
    assert rt.period_err_d == pytest.approx(3e-7)


@pytest.mark.parametrize(
    "cracovia, gcvs",
    [
        (("V367", "CYG"), ("V0367", "Cyg")),
        (("BET", "PER"), ("bet", "Per")),
        (("W", "UMA"), ("W", "UMa")),
    ],
)
def test_the_two_lists_name_a_star_the_same(cracovia, gcvs):
    assert binaries.star_key(*cracovia) == binaries.star_key(*gcvs)


def test_joined_stars_carry_place_magnitudes_and_the_length_of_the_eclipse():
    stelle = {b.name: b for b in binaries.joined(CRACOVIA, _vizier())}
    assert set(stelle) == {"RT And", "BS And", "RZ Cas", "V367 Cyg", "W UMa"}
    rz = stelle["RZ Cas"]
    assert (rz.ra_deg, rz.dec_deg, rz.mag_max, rz.mag_min) == (42.2312917, 69.6342778, 6.18, 7.72)
    assert rz.duration_d == pytest.approx(0.17 * 1.195233)  # D del GCVS: percento del periodo
    assert stelle["BS And"].mag_min == pytest.approx(12.1)  # «(» e' un'ampiezza
    assert stelle["V367 Cyg"].duration_d is None and stelle["W UMa"].duration_d is None


@pytest.mark.parametrize(
    "riga",
    [
        STELLE["RZ Cas"].replace("\t17 \t", "\t   \t"),  # EA senza durata
        STELLE["RZ Cas"].replace("\t17 \t", "\t00 \t"),
        STELLE["RZ Cas"].replace("\t 7.720\t", "\t      \t"),
        STELLE["RZ Cas"].replace("\t 6.180\t", "\t      \t"),
        STELLE["RZ Cas"].replace("042.2312917", "           "),
        STELLE["RZ Cas"].replace("\tEA        \t", "\tE         \t"),
    ],
)
def test_a_star_missing_what_the_plan_needs_stays_out(riga):
    nomi = {b.name for b in binaries.joined(CRACOVIA, _vizier(STELLE["RT And"], riga))}
    assert nomi == {"RT And"}


def test_a_page_that_is_not_the_list_is_refused(monkeypatch):
    with pytest.raises(ValueError, match="colonna"):
        binaries.joined(CRACOVIA, _vizier().replace("M-m/D", "altro"))
    monkeypatch.setattr(binaries, "LEAST_STARS", 6)
    with pytest.raises(ValueError, match="solo 5"):
        binaries.joined(CRACOVIA, _vizier())
    monkeypatch.setattr(binaries, "LEAST_STARS", 5)
    assert len(binaries.joined(CRACOVIA, _vizier())) == 5


def _giro(conn, monkeypatch, quando=ORA, **risposte):
    rete = Rete(**(BUONA | risposte))
    monkeypatch.setattr(binaries, "_fetch", rete)
    return lists.refresh(conn, binaries.LIST, quando), rete


def _righe(conn):
    return dict(conn.execute("SELECT name, id FROM periodic_stars").fetchall())


def _ultimo(conn):
    return dict(conn.execute("SELECT * FROM research_lists").fetchone())


def test_a_download_writes_the_stars_and_when_it_reads_them_again(conn, monkeypatch):
    esito, rete = _giro(conn, monkeypatch)
    assert esito == "ok" and len(_righe(conn)) == 5
    assert [("unistra" in u, "harvard" in u) for u in rete.chiesti] == [
        (False, False),
        (True, False),
    ]
    assert _ultimo(conn) == {
        "key": "binaries",
        "attempted_at": iso_z(ORA),
        "status": "ok",
        "succeeded_at": iso_z(ORA),
        "rows": 5,
        "next_at": iso_z(ORA + timedelta(days=30)),
    }


def test_the_mirror_answers_when_the_cds_does_not(conn, monkeypatch):
    """24/12/2026: tutto /viz-bin del CDS rispondeva 404, lo specchio no."""
    esito, rete = _giro(conn, monkeypatch, unistra=_http(404))
    assert esito == "ok" and "harvard" in rete.chiesti[-1]


def test_a_third_server_answers_when_the_cds_and_harvard_do_not(conn, monkeypatch):
    """31/12/2026: il CDS 404, Harvard un rinvio a se stesso (301), il Sudafrica no."""
    esito, rete = _giro(conn, monkeypatch, unistra=_http(404), harvard=_http(301))
    assert esito == "ok"
    assert rete.chiesti[-3:] == [s + binaries.GCVS_QUERY for s in vizier.SERVERS]


def test_a_star_out_of_the_lists_leaves_the_copy_and_the_others_keep_their_id(conn, monkeypatch):
    _giro(conn, monkeypatch)
    prima = _righe(conn)
    senza = "\n".join(r for r in CRACOVIA.splitlines() if not r.startswith("CAS RZ"))
    _giro(conn, monkeypatch, krakow=senza)
    assert _righe(conn) == {k: v for k, v in prima.items() if k != "RZ Cas"}
    assert _ultimo(conn)["rows"] == 4


def test_a_star_keeps_its_id_and_takes_the_new_elements(conn, monkeypatch):
    _giro(conn, monkeypatch)
    prima = _righe(conn)
    _giro(conn, monkeypatch, krakow=CRACOVIA.replace("2452500.68 ", "2452500.71 "))
    assert _righe(conn) == prima
    m0 = conn.execute("SELECT t0_jd FROM periodic_stars WHERE name = 'RZ Cas'").fetchone()[0]
    assert m0 == 2452500.71


@pytest.mark.parametrize(
    "risposte, esito",
    [
        ({"krakow": OSError("giu'")}, "unreachable"),
        ({"krakow": _http(403)}, "refused"),
        ({"unistra": _http(404), "harvard": _http(503), "idia": _http(429)}, "limited"),
        ({"krakow": "<html>manutenzione</html>"}, "bad_answer"),
    ],
)
def test_a_failed_download_leaves_the_copy_and_tries_tomorrow(conn, monkeypatch, risposte, esito):
    _giro(conn, monkeypatch)
    prima, dopo = _righe(conn), ORA + timedelta(days=30)
    assert _giro(conn, monkeypatch, dopo, **risposte)[0] == esito
    assert _righe(conn) == prima
    ultimo = _ultimo(conn)
    assert (ultimo["status"], ultimo["rows"]) == (esito, 5)
    assert ultimo["succeeded_at"] == iso_z(ORA)
    assert ultimo["next_at"] == iso_z(dopo + timedelta(days=1))


def test_the_round_downloads_only_what_the_user_once_asked_and_once_a_month(conn, monkeypatch):
    rete = Rete(**BUONA)
    monkeypatch.setattr(binaries, "_fetch", rete)
    assert lists.step(conn, binaries.LIST, ORA) is None and rete.chiesti == []  # mai chiesto
    lists.refresh(conn, binaries.LIST, ORA)
    quante = len(rete.chiesti)
    assert lists.step(conn, binaries.LIST, ORA + timedelta(days=29, hours=23)) is None
    assert len(rete.chiesti) == quante
    assert lists.step(conn, binaries.LIST, ORA + timedelta(days=30)) == "ok"


def test_the_route_answers_with_the_round_as_written(conn, monkeypatch):
    vuoto = api_research.read_list("binaries", conn)
    assert vuoto.model_dump() == {
        "key": "binaries",
        "status": None,
        "attempted_at": None,
        "succeeded_at": None,
        "next_at": None,
        "rows": 0,
        "source": binaries.LIST.credit,
    }
    _giro(conn, monkeypatch)
    ultimo = _ultimo(conn)
    assert api_research.read_list("binaries", conn).model_dump() == ultimo | {
        "source": binaries.LIST.credit
    }


def test_the_route_says_never_asked_then_how_it_went(client_vuoto, monkeypatch):
    via = "/api/v1/research/lists/binaries"
    mai = client_vuoto.get(via).json()
    assert (mai["status"], mai["rows"], mai["next_at"]) == (None, 0, None)
    assert "Kreiner" in mai["source"] and "GCVS" in mai["source"]
    monkeypatch.setattr(binaries, "_fetch", Rete(**BUONA))
    fatto = client_vuoto.post(f"{via}/refresh").json()
    assert (fatto["status"], fatto["rows"]) == ("ok", 5)
    assert client_vuoto.get(via).json() == fatto
    monkeypatch.setattr(binaries, "_fetch", Rete(krakow=OSError("giu'")))
    r = client_vuoto.post(f"{via}/refresh")
    assert r.status_code == 200
    assert (r.json()["status"], r.json()["rows"]) == ("unreachable", 5)
