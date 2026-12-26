"""I file di misure letti (ricerca-registro.md, "Il registro"): 80 colonne, ADES, AAVSO. Righe
inventate nei formati veri; la stazione X99 e l'osservatore XYZ non esistono."""

import datetime as dt

import pytest

from astrolog.research import reports
from astrolog.research.reports import Format

QUANDO = dt.datetime(2026, 12, 9, 2, 8, 9, 600_000, tzinfo=dt.UTC)  # 0,089 di giorno


def riga80(numero="", sigla="", *, nota="C", giorno="2026 12 09.08900", ar="10 30 00.00",
           dec="-00 30 00.0", mag="18.2", banda="V", stazione="X99"):  # fmt: skip
    """Una riga di 80 colonne, ogni campo al suo posto."""
    testa = f"{numero:<5}{sigla:<7}  {nota}{giorno:<17}{ar:<12}{dec:<12}"
    return f"{testa:<65}{mag:>5}{banda}      {stazione}"


def una(testo):
    r = reports.read(testo)
    assert r.unread == []
    (m,) = r.measures
    return m


def test_a_line_of_eighty_columns():
    riga = riga80("03202")
    assert len(riga) == 80
    m = una(riga)
    assert (m.names, m.own, m.station, m.at) == (("(3202)",), None, "X99", QUANDO)
    assert (m.ra_deg, m.dec_deg, m.mag, m.band) == (157.5, -0.5, 18.2, "V")
    assert (m.mag_err, m.fainter, m.heliocentric, m.raw) == (None, False, False, riga)


@pytest.mark.parametrize(
    "numero, sigla, nomi, suo",
    [
        ("", "K26X91A", ("2026 XA91",), None),
        ("03202", "K26X91A", ("(3202)", "2026 XA91"), None),
        ("03202", "MIO0001", ("(3202)",), "MIO0001"),
        ("", "MIO0001", (), "MIO0001"),
        ("0002P", "", ("2P",), None),
        ("0003I", "", ("3I",), None),
        ("C", "K26X090", ("C/2026 X9",), None),
        ("0073P", "      b", ("73P-B",), None),
        ("0073P", "     aa", ("73P-AA",), None),
        ("P", "K26X09b", ("P/2026 X9-B",), None),
    ],
)
def test_who_the_line_is_about(numero, sigla, nomi, suo):
    numero = f"{numero:>5}" if len(numero) == 1 else numero
    m = una(riga80(numero, sigla))
    assert (m.names, m.own) == (nomi, suo)


@pytest.mark.parametrize("numero, sigla", [("J013S", ""), ("    S", "K03J010"), ("0003X", "")])
def test_a_satellite_or_nobody_is_given_back(numero, sigla):
    r = reports.read(riga80(numero, sigla))
    assert (len(r.measures), len(r.unread)) == (0, 1)


def test_the_header_and_what_is_not_a_measure_are_passed_over():
    testo = "\n".join(
        ["COD X99", "OBS A. Nessuno", "ACK prova", "NET Gaia-DR3", "", riga80("00001"),
         riga80("00001", nota="s"), riga80("00001", nota="R"), riga80("00001", nota="X"),
         "----- end -----"]
    )  # fmt: skip
    assert una(testo).names == ("(1)",)


@pytest.mark.parametrize(
    "riga",
    [
        "una frase qualunque",
        riga80("00001", giorno="2026 13 09.08900"),
        riga80("00001", giorno="ieri"),
        riga80("00001", ar="25 30 00.00"),
        riga80("00001", ar="dieci"),
        riga80("00001", dec="-95 30 00.0"),
        riga80("00001", dec=""),
        riga80("00001", stazione="  9"),
        riga80(),
    ],
)
def test_a_line_that_does_not_read_is_given_back(riga):
    r = reports.read(f"{riga80('00001')}\n{riga}")
    assert (r.format, len(r.measures), r.unread) == (Format.MPC80, 1, [riga.rstrip()])


def test_without_a_magnitude_the_place_is_still_a_measure():
    m = una(riga80("00001", mag="", banda=" "))
    assert (m.mag, m.band) == (None, None)


COLONNE = "permID |provID |trkSub |stn |obsTime |ra |dec |mag |rmsMag |band"
PSV = f"""# version=2017
# observatory
! mpcCode X99
{COLONNE}
3202 | | |X99 |2026-12-09T02:08:09.6Z |157.5 |-0.5 |18.2 |0.12 |G
"""


def test_what_a_record_has_beyond_its_fields():
    """L'asterisco di scoperta in colonna 13, un commento dopo la 80, la magnitudine piena."""
    riga = riga80("", "K26X91A", mag="18.25")
    m = una(riga[:12] + "*" + riga[13:] + " commento")
    assert (m.names, m.station, m.mag) == (("2026 XA91",), "X99", 18.25)
    assert una("\ufeff" + riga).names == ("2026 XA91",)


@pytest.mark.parametrize(
    "ra, dec, va",
    [("0", "90", True), ("0.5", "-90", True), ("359.9", "0", True), ("360", "0", False),
     ("-0.1", "0", False), ("10", "90.5", False), ("nan", "0", False), ("10", "nan", False),
     ("10", "", False)],
)  # fmt: skip
def test_a_place_is_on_the_sky(ra, dec, va):
    r = reports.read(f"provID|obsTime|stn|ra|dec\n2026 XA91|2026-12-09T03:00:00Z|X99|{ra}|{dec}")
    assert len(r.measures) == va


def test_an_instant_without_its_zone_is_universal_and_one_of_no_time_is_given_back():
    assert una(PSV.replace("09.6Z", "09.6")).at == QUANDO
    for anno in ("0001", "1799", "2100", "9999"):
        assert reports.read(PSV.replace("2026-12-09", f"{anno}-12-09")).measures == []
        assert reports.read(riga80("00001", giorno=f"{anno} 12 09.08900")).measures == []
    assert una(PSV.replace("2026-12-09", "1800-12-09")).at.year == 1800


def test_a_heading_too_wide_to_keep_with_each_row_is_not_read():
    larga = COLONNE + "".join(f"|colonna{k}" for k in range(200))
    r = reports.read(PSV.replace(COLONNE, larga))
    assert (r.measures, len(r.unread)) == ([], 1)


def test_a_heading_as_wide_as_it_may_be_is_read():
    assert len(reports.read(PSV.replace(COLONNE, COLONNE.ljust(1000))).measures) == 1
    assert (
        reports.read(PSV.replace(COLONNE, COLONNE + "|".rjust(1001 - len(COLONNE)))).measures == []
    )


def test_a_line_is_kept_as_it_is_written():
    riga = STELLA.replace("note, con virgola", "X")
    assert una(aavso(riga + "  ")).raw == riga


def test_ades_with_pipes():
    m = una(PSV)
    assert (m.names, m.own, m.station, m.at) == (("(3202)",), None, "X99", QUANDO)
    assert (m.ra_deg, m.dec_deg, m.mag, m.mag_err, m.band) == (157.5, -0.5, 18.2, 0.12, "G")
    testa, valori = m.raw.split("\n")
    assert testa.split("|")[3] == "stn" and valori.split("|")[3] == "X99"


@pytest.mark.parametrize(
    "tre, nomi, suo",
    [
        ("|2026 XA91 |mio1", ("2026 XA91",), "mio1"),
        ("||mio1", (), "mio1"),
        ("2P ||", ("2P",), None),
        ("73P-B ||", ("73P-B",), None),
        ("3202 |2026 XA91 |mio1", ("(3202)", "2026 XA91"), "mio1"),
    ],
)
def test_who_an_ades_row_is_about(tre, nomi, suo):
    m = una(f"{COLONNE}\n{tre} |x99 |2026-12-09T02:08:09.6Z |157.5 |-0.5 | | |")
    assert (m.names, m.own, m.station, m.mag) == (nomi, suo, "X99", None)


def test_a_new_heading_changes_the_columns_and_a_bad_row_is_given_back():
    testo = (
        PSV + "provID|obsTime|stn|dec|ra\n2026 XA91|2026-12-09T03:00:00Z|X99|10|20\n"
        "2026 XA91|2026-12-09T03:00:00Z|X99|10|400\n2026 XA91|ieri|X99|10|20\n"
        "|2026-12-09T03:00:00Z|X99|10|20\n2026 XA91|2026-12-09T03:00:00Z||10|20\n"
    )
    r = reports.read(testo)
    assert r.format == Format.ADES_PSV
    assert [(m.names, m.ra_deg, m.dec_deg) for m in r.measures][1:] == [(("2026 XA91",), 20, 10)]
    assert len(r.unread) == 4


XML = """<?xml version="1.0" encoding="UTF-8"?>
<ades version="2017"><obsBlock><obsContext><observatory><mpcCode>X99</mpcCode></observatory>
</obsContext><obsData><optical><permID>3202</permID><stn>X99</stn>
<obsTime>2026-12-09T02:08:09.6Z</obsTime><ra>157.5</ra><dec>-0.5</dec><mag> 18.2 </mag><band/>
</optical><optical><permID>3202</permID></optical></obsData></obsBlock></ades>"""


def test_ades_as_xml():
    r = reports.read("\ufeff" + XML)
    (m,) = r.measures
    assert (r.format, m.names, m.at, m.mag, m.band) == (
        Format.ADES_XML, ("(3202)",), QUANDO, 18.2, None,
    )  # fmt: skip
    assert m.raw.split("\n")[0] == "permID|stn|obsTime|ra|dec|mag"
    assert r.unread == ["permID\n3202"]


def test_a_document_may_have_a_namespace():
    (m,) = reports.read(XML.replace("<ades ", '<ades xmlns="http://esempio.test/ades" ')).measures
    assert m.raw.split("\n")[0] == "permID|stn|obsTime|ra|dec|mag"


@pytest.mark.parametrize(
    "testo",
    [XML.replace("</ades>", ""), '<!DOCTYPE a [<!ENTITY b "c">]>' + XML.split("\n", 1)[1]],
)  # fmt: skip
def test_xml_that_is_broken_or_with_entities_is_refused(testo):
    with pytest.raises(ValueError):
        reports.read(testo)


def aavso(*righe, delim=",", data="JD"):
    testa = f"#TYPE=Extended\n#OBSCODE=xyz\n#SOFTWARE=prova\n#DELIM={delim}\n#DATE={data}\n"
    return testa + "#NAME,DATE,MAG,MERR,FILT\n" + "\n".join(righe)


STELLA = "SS CYG,2461383.589,11.135,0.003,V,NO,STD,105,-7.8,110,-7.1,1.561,na,X1,note, con virgola"


def test_an_aavso_observation():
    m = una(aavso(STELLA))
    assert (m.names, m.station, m.at, m.heliocentric) == (("SS CYG",), "XYZ", QUANDO, False)
    assert (m.mag, m.mag_err, m.band, m.fainter) == (11.135, 0.003, "V", False)
    assert (m.ra_deg, m.dec_deg, m.raw) == (None, None, STELLA)


def test_fainter_than_without_an_error_and_seen_from_the_sun():
    riga = STELLA.replace("11.135,0.003,V", "<14.5,na,na")
    m = una(aavso(riga, data="hjd"))
    assert (m.mag, m.mag_err, m.band, m.fainter, m.heliocentric) == (14.5, None, None, True, True)


@pytest.mark.parametrize(
    "nome, segno", [("comma", ","), ("tab", "\t"), ("Semicolon", ";"), ("!", "!")]
)
def test_the_delimiter_may_have_a_name(nome, segno):
    assert una(aavso(STELLA.replace(",", segno, 14), delim=nome)).names == ("SS CYG",)


def test_a_file_without_delimiter_nor_date_has_the_usual_ones():
    nudo = f"#TYPE=EXTENDED\n#OBSCODE=XYZ\n#DELIM=\n{STELLA}"
    assert una(nudo).at == QUANDO
    m = una(nudo.replace("#DELIM=\n", "").replace(",V,", ",,"))
    assert (m.at, m.band) == (QUANDO, None)


@pytest.mark.parametrize(
    "jd, va", [("2400000.5", True), ("2400000.4", False), ("2499999.9", True), ("2500000.0", False)]
)
def test_a_julian_day_is_of_our_time(jd, va):
    assert len(reports.read(aavso(STELLA.replace("2461383.589", jd))).measures) == va


def test_an_empty_last_cell_is_still_a_cell():
    vuota = STELLA.rpartition(",note")[0].replace(",", "\t") + "\t"
    assert una(aavso(vuota, delim="tab")).mag == 11.135


def test_the_observer_may_change_along_the_file():
    r = reports.read(aavso(STELLA, "#OBSCODE=ABC", STELLA))
    assert (r.format, [m.station for m in r.measures]) == (Format.AAVSO, ["XYZ", "ABC"])


@pytest.mark.parametrize(
    "riga, data",
    [
        (STELLA, "EXCEL"),
        (STELLA.replace("2461383.589", "61383.089"), "JD"),
        (STELLA.replace("2461383.589", "ieri"), "JD"),
        (STELLA.replace("11.135", "na"), "JD"),
        (STELLA.replace("SS CYG", "na"), "JD"),
        (STELLA.replace("STD", "dif"), "JD"),  # contata dal confronto: non e' una luminosita'
        ("SS CYG,2461383.589", "JD"),
        ("SS CYG,2461383.589,11.135,0.003,V", "JD"),
    ],
)
def test_an_observation_that_does_not_read_is_given_back(riga, data):
    r = reports.read(aavso(riga, data=data))
    assert (r.measures, r.unread) == ([], [riga])


def test_without_an_observer_nobody_made_it():
    assert reports.read(aavso(STELLA).replace("#OBSCODE=xyz\n", "")).unread == [STELLA]


def test_an_instant_is_rounded_to_the_millisecond():
    m = una(PSV.replace("09.6Z", "09.9996Z"))
    assert m.at == QUANDO.replace(second=10, microsecond=0)
