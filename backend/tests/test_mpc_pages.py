"""Le risposte del Minor Planet Center per la Ricerca (passo 44.6.8): righe come le ha date il
24/12/2026, sigle da confermare inventate (NEOCP: uso personale, mai ripubblicato)."""

import datetime as dt
import math

import pytest

from astrolog.research import mpc_pages

DA_CONFERMARE = """
<p><b>ZZ00001</b>
 <pre>
Date       UT      R.A. (J2000) Decl.  Elong.  V        Motion     Object     Sun         Moon
            h m                                      "/min  "/min  Azi. Alt.  Alt.  Phase Dist. Alt.
... &lt;suppressed&gt; ...
2026 12 24 2030   10 20.67  +43 40.6   125.7  19.3   -4.81   7.79  229  +21   -50    0.99  044  +42   <a href="x">Map</a>/<a href="x">Offsets</a>
2026 12 24 2100   10 20.51  -00 44.5   125.7         -4.83   7.79  233  +25   -55    0.99  044  +47   <a href="x">Map</a>/<a href="x">Offsets</a>
</pre>
"""  # noqa: E501
DESIGNATI = """
 <b>   (433) Eros</b>
<p><a href="x">Further observations?</a>  Not necessary for orbit improvement.
 <p><pre>
00433              [H=10.40]
2026 12 24 160000 19 25 50.7 -22 37 24   2.697   1.782   17.3   9.4  14.4   +1.56    +0.33    047  +08   -04   0.99   171  +00       N/A   N/A / <a href="x">Map</a>
</pre>
 <b>  2026 AB1</b>
<p><a href="x">Further observations?</a>  Useful for orbit improvement. [VI]: Desirable as not numbered VI
 <p><pre>
2026 12 24 170000 19 25 50.7 -00 37 24   0.097   1.082  117.3   9.4  18.4   +1.56    +0.33    047  +08   -04   0.99   171  +00        45 120.7 / <a href="x">Map</a>
</pre>
 <b>  29P/Schwassmann-Wachmann</b>
 <p><pre>
... Suppressed ...
2026 12 25 010000 12 51 43.8 -13 46 13   6.487   6.317   75.7   8.7  16.1   +0.20    -0.15    291  +01   -60   0.99   091  +69
</pre>
"""  # noqa: E501


def test_the_list_to_confirm_is_read_with_its_right_ascension_in_hours():
    riga = {"Temp_Desig": "ZZ00001", "R.A.": 18.184, "Decl.": 75.7695, "V": 19.5, "Score": 100}
    (o,) = mpc_pages.to_confirm([riga | {"NObs": 31, "Arc": 0.15, "Not_Seen_dys": 2.5}])
    assert (o.name, o.dec_deg, o.mag, o.unseen_d) == ("ZZ00001", 75.7695, 19.5, 2.5)
    assert o.ra_deg == pytest.approx(272.76)


@pytest.mark.parametrize("lista", ["<html>", {"a": 1}, [{"Temp_Desig": "ZZ00001"}], [3], None])
def test_a_list_that_changed_its_shape_is_refused_whole(lista):
    with pytest.raises(
        ValueError, match="^NEOCP: (the answer is not a list|a row is not the known one)$"
    ):
        mpc_pages.to_confirm(lista)


def test_an_empty_list_is_a_list():
    assert mpc_pages.to_confirm([]) == []


def test_the_path_of_one_to_confirm():
    (o,) = mpc_pages.ephemerides(DA_CONFERMARE)
    prima, seconda = o.spots
    assert (o.name, o.wanted) == ("ZZ00001", None)
    assert prima.at == dt.datetime(2026, 12, 24, 20, 30, tzinfo=dt.UTC)
    assert prima.ra_deg == pytest.approx(15 * (10 + 20.67 / 60))
    assert prima.dec_deg == pytest.approx(43 + 40.6 / 60)
    assert (prima.mag, prima.sigma_arcsec) == (19.3, None)
    # da 0 a meno 1 grado il segno sta davanti allo zero; la magnitudine puo' mancare
    assert (seconda.dec_deg, seconda.mag) == (pytest.approx(-44.5 / 60), None)


def test_the_motion_counts_the_right_ascension_shrunk_by_the_declination():
    """L'MPC da' il moto di coordinata: in mezz'ora 0,16 minuti d'ora sono 2,4', cioe' 4,8"/min."""
    prima = mpc_pages.ephemerides(DA_CONFERMARE)[0].spots[0]
    atteso = math.hypot(4.81 * math.cos(math.radians(43 + 40.6 / 60)), 7.79)
    assert prima.rate_arcsec_min == pytest.approx(atteso)
    assert prima.rate_arcsec_min < math.hypot(4.81, 7.79) - 0.5


def test_several_designated_objects_come_in_one_answer():
    eros, nuovo, cometa = mpc_pages.ephemerides(DESIGNATI)
    assert [o.name for o in (eros, nuovo, cometa)] == ["433", "2026 AB1", "29P"]
    assert [o.title for o in (eros, nuovo, cometa)] == [
        "(433) Eros", "2026 AB1", "29P/Schwassmann-Wachmann",
    ]  # fmt: skip
    # chi chiede misure lo dice l'MPC; per le comete tace
    assert [o.wanted for o in (eros, nuovo, cometa)] == [False, True, None]
    assert [o.spots[0].sigma_arcsec for o in (eros, nuovo, cometa)] == [None, 15, None]
    s = nuovo.spots[0]
    assert s.at == dt.datetime(2026, 12, 24, 17, tzinfo=dt.UTC)
    assert s.ra_deg == pytest.approx(15 * (19 + 25 / 60 + 50.7 / 3600))
    assert s.dec_deg == pytest.approx(-(37 / 60 + 24 / 3600))
    assert (s.mag, cometa.spots[0].mag) == (18.4, 16.1)


@pytest.mark.parametrize(
    "titolo, sigla",
    [
        ("(433) Eros", "433"),
        ("(4) Vesta", "4 Vesta"),  # sotto tre caratteri il plugin si rompe
        ("(136839)", "136839"),
        ("2026 AB1", "2026 AB1"),
        ("29P/Schwassmann-Wachmann", "29P"),
        ("2P/Encke", "2P/Encke"),
        ("73P-BT/Schwassmann-Wachmann", "73P-BT"),
        ("C/2023 A3 (Tsuchinshan-ATLAS)", "C/2023 A3"),
        ("C/2026 X2 (Liao-Gao) B", "C/2026 X2-B"),  # un pezzo staccato non e' la cometa intera
        ("P/2020 G1", "P/2020 G1"),
    ],
)
def test_the_name_n_i_n_a_finds_it_by(titolo, sigla):
    assert mpc_pages.short_name(titolo) == sigla


AIUTO = """The following object(s) (count = 2) were selected:
<p><input type="checkbox" name="Obj" VALUE="D6839"> (136839)     Pos = (04 38, +38.4), V = 16.5, El. = 154.9, 1-sig unc. =      0.0", b = -05.8, Mot. =    2.38"/min, Amor, fading
<p><input type="checkbox" name="Obj" VALUE="K26A01B"> 2026 AB1     Pos = (07 59, -09.8), V = 17.0, El. = 137.8, 1-sig unc. =    646.4", b = +10.2, Mot. =   13.08"/min, 1-opp Apollo
"""  # noqa: E501


def test_the_planning_aid_says_how_little_each_is_known():
    numerato, nuovo = mpc_pages.wanted(AIUTO)
    assert (numerato.name, numerato.dec_deg, numerato.sigma_arcsec) == ("136839", 38.4, 0)
    assert (nuovo.name, nuovo.dec_deg, nuovo.sigma_arcsec) == ("2026 AB1", -9.8, 646.4)


@pytest.mark.parametrize(
    "pagina", ["Error from WebCS Script", AIUTO.replace("count = 2", "count = 3")]
)
def test_a_planning_aid_that_changed_is_refused(pagina):
    with pytest.raises(ValueError, match="^NEA planning aid: (no count|rows not read)$"):
        mpc_pages.wanted(pagina)


def test_a_name_gone_from_the_confirmation_page_gives_nothing():
    pagina = "I can find no record of an object designated <b>ZZ99999</b>.\n<p><hr>"
    assert mpc_pages.ephemerides(pagina) == []


@pytest.mark.parametrize(
    "tabella",
    [
        "... &lt;suppressed&gt; ...",
        "... Suppressed ...",
        "*** The object was in daylight or below your horizon for every ephemeris date ***",
    ],
)
def test_an_object_never_up_says_so_and_has_no_rows(tabella):
    (o,) = mpc_pages.ephemerides(f"<b>ZZ00001</b><pre>\nDate       UT\n{tabella}\n</pre>")
    assert o.spots == ()


@pytest.mark.parametrize(
    "pagina",
    [
        "",
        "Error from WebCS Script",
        # l'MPC lascia cadere tutta la risposta per un nome solo che non conosce
        "No object found with the name</a> 2026 ZZ99, please reenter it",
        "<b>ZZ00001</b><pre>\nDate       UT\n</pre>",
        "<b>ZZ00001</b><pre>\n... Suppressed ...\n2026 12 24 2030  altre colonne\n</pre>",
    ],
)
def test_a_path_page_that_changed_is_refused(pagina):
    with pytest.raises(ValueError, match="^MPC ephemerides: (no object|rows not) read$"):
        mpc_pages.ephemerides(pagina)


def test_the_comets_come_after_a_heading_and_no_line_is_a_bad_answer():
    encke = (
        "0002P         2027 02  9.9885  0.339000  0.848300  187.3000  334.0000   11.4000"
        "  20261224   5.0  6.0  2P/Encke"
    )
    assert [o.designation for o in mpc_pages.comets(f"{encke}\n{encke}\ncorta")] == ["2P"]
    for pagina in ("<html>", "", encke):
        with pytest.raises(ValueError, match="^MPC comets: no line read$"):
            mpc_pages.comets(pagina)
