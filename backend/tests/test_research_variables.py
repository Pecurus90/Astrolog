"""L'elenco delle variabili lente (passo 44.6.5, ricerca.md): le righe del VSX lette, quelle senza
cio' che serve lasciate fuori, la cadenza per tipo, lo specchio di VizieR. Righe vere."""

import pytest

from astrolog.db.connect import connect
from astrolog.research import lists, variables, vizier
from astrolog.vocab.variables import cadence_days
from test_research_binaries import ORA, _http

TESTA = (
    "Name\tType\tl_max\tmax\tn_max\tf_min\tmin\tEpoch\tPeriod\t_RAJ2000\t_DEJ2000\n"
    " \t \t \tmag\t \t \tmag\td\td\tdeg\tdeg\n"
    "--\t--\t-\t--\t--\t-\t--\t--\t--\t--\t--"
)
R_LEO = "R Leo   \tM  \t \t 4.400\tV  \t \t11.000\t2457896.0\t 312.2\t146.88953\t+11.42883"


# Tre stelle di Gaia: modo fondamentale, primo armonico, senza periodo.
GAIA = """#
PF\te_PF\tP1O\te_P1O\tEpochG\tRA_ICRS\tDE_ICRS\tGmagavg
d\td\td\td\td\tdeg\tdeg\tmag
--\t--\t--\t--\t--\t--\t--\t--
0.55770\t0.00002\t\t\t1710.25\t150.00000\t+20.00000\t11.0
\t\t0.28190\t0.00001\t1711.50\t0.00050\t-10.00000\t12.0
\t\t\t\t1712.00\t10.00000\t+30.00000\t12.5
"""


def _vsx(*righe):
    return "\n".join(["#", "# VizieR", "", TESTA, *righe, ""])


@pytest.fixture(autouse=True)
def _poche(monkeypatch):
    monkeypatch.setattr(variables, "LEAST_STARS", 1)


def test_a_mira_carries_its_last_maximum_its_period_and_its_range():
    (s,) = variables.variables(_vsx(R_LEO))
    assert (s.kind, s.name, s.type) == ("variabile", "R Leo", "M")
    assert (s.t0_jd, s.period_d, s.mag_max, s.mag_min) == (2457896.0, 312.2, 4.4, 11.0)
    assert (s.ra_deg, s.dec_deg) == (146.88953, 11.42883)
    assert (s.t0_err_d, s.period_err_d, s.duration_d) == (None, None, None)


def test_an_amplitude_is_added_to_the_maximum():
    riga = R_LEO.replace("\t \t11.000", "\tY\t 1.500")
    (s,) = variables.variables(_vsx(riga))
    assert s.mag_min == pytest.approx(5.9)


@pytest.mark.parametrize(
    "prima, dopo",
    [
        ("\tM  \t", "\tEA \t"),
        ("\tV  \t", "\tIc \t"),  # un'altra banda: la magnitudine di stanotte sarebbe falsa
        ("\t \t 4.400", "\t>\t 4.400"),
        ("11.000", "      "),
        ("2457896.0", "         "),
        (" 312.2", "   0.0"),
        (" 312.2", "   inf"),
        ("11.000", " 5.390"),  # cambia di meno d'una magnitudine
        ("R Leo   ", "        "),
    ],
)
def test_a_star_without_what_a_visit_needs_stays_out(prima, dopo):
    buona = R_LEO.replace("R Leo", "Altra")
    assert prima in R_LEO
    assert [s.name for s in variables.variables(_vsx(R_LEO.replace(prima, dopo), buona))] == [
        "Altra"
    ]


def test_a_change_of_a_magnitude_is_enough_and_a_name_counts_once():
    giusta = R_LEO.replace("11.000", " 5.400")
    assert len(variables.variables(_vsx(giusta, giusta))) == 1


def test_a_fast_one_changes_less_and_is_asked_fainter():
    """HADS e SX Phe: da tre decimi di magnitudine, fino alla 13; le lente da una, fino alla 11."""
    veloce = R_LEO.replace("\tM  \t", "\tHADS\t")
    poco = veloce.replace("11.000", " 4.720"), veloce.replace("11.000", " 4.690")
    assert [s.type for s in variables.variables(_vsx(poco[0]), _vsx(poco[1]))] == ["HADS"]
    breve = veloce.replace(" 312.2", "  0.06")
    assert [s.period_d for s in variables.variables(_vsx(breve))] == [0.06]
    lente, veloci = variables.QUERIES
    assert "Type=%3D%2CM%2CSR%2CSRA%2CSRB%2CSRC%2CDCEP%2C" in lente and "&max=%3C%3D11&" in lente
    assert "Type=%3D%2CHADS%2CSXPHE%2CRRAB%2CRRC&max=%3C%3D13&" in veloci


@pytest.mark.parametrize("tipo, cambia_di, entra", [("DCEP", 0.31, True), ("RVA", 0.31, True),
    ("DCEP", 0.29, False), ("SRB", 0.31, False)])  # fmt: skip
def test_a_steady_one_is_worth_a_visit_for_three_tenths(tipo, cambia_di, entra):
    riga = R_LEO.replace("\tM  \t", f"\t{tipo}\t").replace("11.000", f"{4.4 + cambia_di:6.3f}")
    altra = R_LEO.replace("R Leo", "Altra")
    trovate = [s.name for s in variables.variables(_vsx(riga, altra))]
    assert trovate == (["R Leo", "Altra"] if entra else ["Altra"])


def _rr(nome, tipo="RRAB", *, ra, dec, periodo):
    return variables.Star(
        kind="variabile", name=nome, t0_jd=2440000.0, t0_err_d=None, period_d=periodo,
        period_err_d=None, ra_deg=ra, dec_deg=dec, mag_max=10.0, mag_min=11.0, duration_d=None,
        type=tipo,
    )  # fmt: skip


def test_gaia_dates_the_rr_lyrae_and_keeps_the_vsx_period_it_does_not_deny():
    """L'epoca del VSX e' di decenni fa: ore di errore. Il suo periodo, lungo decenni, vale finche'
    quello di Gaia non lo smentisce di tre errori."""
    stelle = [
        _rr("concorda", ra=150.002, dec=20.0, periodo=0.55765),  # 2,5 errori
        _rr("smentita", ra=150.0, dec=20.002, periodo=0.55760),  # 5 errori
        _rr("armonico", "RRC", ra=359.9995, dec=-10.0, periodo=0.28190),  # a cavallo di 0 h
        _rr("lontana", ra=150.0, dec=20.0023, periodo=0.5577),  # 8,3 secondi d'arco
        _rr("senza periodo", ra=10.0, dec=30.0, periodo=0.5),
        _rr("altra", "HADS", ra=150.0, dec=20.0, periodo=0.1),
    ]
    trovate = {s.name: s for s in variables.dated(stelle, GAIA)}
    assert set(trovate) == {"concorda", "smentita", "armonico", "altra"}
    assert (trovate["concorda"].t0_jd, trovate["concorda"].period_d) == (2456907.75, 0.55765)
    assert (trovate["smentita"].t0_jd, trovate["smentita"].period_d) == (2456907.75, 0.5577)
    assert (trovate["armonico"].t0_jd, trovate["armonico"].period_d) == (2456909.0, 0.2819)
    assert trovate["altra"] == stelle[-1]
    with pytest.raises(ValueError, match="^Gaia: colonne diverse$"):
        variables.dated(stelle, GAIA.replace("EpochG", "Altro"))
    with pytest.raises(ValueError, match="^Gaia: colonne diverse$"):
        variables.dated(stelle, "<html>")


def test_the_right_ascension_counts_by_the_cosine_and_one_row_is_enough():
    una = (
        "\n".join(GAIA.splitlines()[:4])
        + "\n0.50000\t0.00002\t\t\t1.00\t10.00000\t+60.00000\t11.0\n"
    )
    stelle = [
        _rr("altra", "HADS", ra=0.0, dec=0.0, periodo=0.1),
        _rr("lontana", ra=10.0056, dec=60.0, periodo=0.5),  # 20" d'ascensione, 10 in cielo
        _rr("vicina", ra=10.0033, dec=60.0, periodo=0.5),  # 12", sei in cielo
    ]
    assert [s.name for s in variables.dated(stelle, una)] == ["altra", "vicina"]


def test_the_nearest_of_two_stars_is_the_one():
    vicine = GAIA + "0.40000\t0.00002\t\t\t1000.00\t150.00000\t+20.00100\t11.0\n"
    (s,) = variables.dated([_rr("X", ra=150.0, dec=20.0009, periodo=0.4)], vicine)
    assert s.t0_jd == 2456197.5


def test_a_page_that_is_not_the_list_is_refused(monkeypatch):
    with pytest.raises(ValueError, match="^VSX: colonne diverse$"):
        variables.variables(_vsx(R_LEO).replace("Epoch", "Altro"))
    with pytest.raises(ValueError, match="^solo 0 variabili$"):
        variables.variables("<html>")
    monkeypatch.setattr(variables, "LEAST_STARS", 2)
    with pytest.raises(ValueError, match="^solo 1 variabili$"):
        variables.variables(_vsx(R_LEO))


@pytest.mark.parametrize(
    "tipo, periodo, giorni",
    [
        ("M", 299.9, 7),
        ("M", 300, 10),
        ("M", 399.9, 10),
        ("M", 400, 14),
        ("SRB", 60, 5),
        ("SR", 300, 10),
        ("SRC", 835, 28),
        ("SRC", 3000, 40),
        ("HADS", 0.1, 730),
        ("SXPHE", 0.06, 730),
        ("RRAB", 0.55, 730),
        ("RRC", 0.3, 730),
        ("DCEP", 5.4, 1),
        ("CWA", 44.0, 1),
        ("DCEP", 58.0, 2),
        ("RVA", 30.0, 2),
        ("RVB", 90.0, 3),
        ("RV", 184.0, 5),
    ],
)
def test_each_type_asks_for_a_visit_at_its_pace(tipo, periodo, giorni):
    """AAVSO, Suggested Observing Cadences: Mire 5-7, 7-10 e 14 giorni; semiregolari 5-40; RV Tauri
    2-5. Le Cefeidi non ci sono: trenta visite a ciclo, mai due la stessa notte. Le veloci: un
    massimo ogni qualche anno (sezione Short Period Pulsators)."""
    assert cadence_days(tipo, periodo) == giorni


def test_the_mirror_answers_when_the_cds_does_not(db_path, monkeypatch):
    chiesti = []

    def risponde(url, *, timeout_s):
        assert timeout_s == 60  # VizieR rilegge tutto il VSX: 14-19 s
        if url.endswith(variables.DR3_QUERY):
            return GAIA
        chiesti.append(url)
        if "unistra" in url:
            raise _http(404)
        return _vsx(R_LEO)

    monkeypatch.setattr(variables, "_fetch", risponde)
    conn = connect(db_path)
    assert lists.refresh(conn, variables.LIST, ORA) == "ok"
    assert chiesti == [s + q for q in variables.QUERIES for s in vizier.SERVERS[:2]]
    assert [tuple(r) for r in conn.execute("SELECT kind, name FROM periodic_stars")] == [
        ("variabile", "R Leo")
    ]
    conn.close()


def test_an_answer_without_rows_has_none():
    assert list(vizier.rows("# solo commenti\n\n")) == []
    assert list(vizier.rows("a\tb\n \n-\t-\n1\t2\n3\n")) == []  # le unita' vuote non sono una riga
    assert list(vizier.rows("a\tb c\nu\tu\n-\t-\n 1 \t2\n3\n")) == [{"a": "1", "b c": "2"}]
