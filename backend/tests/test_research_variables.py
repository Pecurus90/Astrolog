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
    assert "Type=%3D%2CHADS%2CSXPHE&max=%3C%3D13&" in veloci


@pytest.mark.parametrize("tipo, cambia_di, entra", [("DCEP", 0.31, True), ("RVA", 0.31, True),
    ("DCEP", 0.29, False), ("SRB", 0.31, False)])  # fmt: skip
def test_a_steady_one_is_worth_a_visit_for_three_tenths(tipo, cambia_di, entra):
    riga = R_LEO.replace("\tM  \t", f"\t{tipo}\t").replace("11.000", f"{4.4 + cambia_di:6.3f}")
    altra = R_LEO.replace("R Leo", "Altra")
    trovate = [s.name for s in variables.variables(_vsx(riga, altra))]
    assert trovate == (["R Leo", "Altra"] if entra else ["Altra"])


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
        ("HADS", 0.1, 30),
        ("SXPHE", 0.06, 30),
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
    2-5. Le Cefeidi non ci sono: trenta visite a ciclo, mai due la stessa notte."""
    assert cadence_days(tipo, periodo) == giorni


def test_the_mirror_answers_when_the_cds_does_not(db_path, monkeypatch):
    chiesti = []

    def risponde(url, *, timeout_s):
        assert timeout_s == 60  # VizieR rilegge tutto il VSX: 14-19 s
        chiesti.append(url)
        if "unistra" in url:
            raise _http(404)
        return _vsx(R_LEO)

    monkeypatch.setattr(variables, "_fetch", risponde)
    conn = connect(db_path)
    assert lists.refresh(conn, variables.LIST, ORA) == "ok"
    assert chiesti == [s + q for q in variables.QUERIES for s in vizier.SERVERS]
    assert [tuple(r) for r in conn.execute("SELECT kind, name FROM periodic_stars")] == [
        ("variabile", "R Leo")
    ]
    conn.close()


def test_an_answer_without_rows_has_none():
    assert list(vizier.rows("# solo commenti\n\n")) == []
    assert list(vizier.rows("a\tb\n \n-\t-\n1\t2\n3\n")) == []  # le unita' vuote non sono una riga
    assert list(vizier.rows("a\tb c\nu\tu\n-\t-\n 1 \t2\n3\n")) == [{"a": "1", "b c": "2"}]
