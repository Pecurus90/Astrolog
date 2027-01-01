"""La posa senza frame misurati (passo 46.13.6): la formula standard sui numeri del setup, il lato
sicuro dove un numero manca, e nessun tipo di Ricerca che satura la stella."""

import datetime as dt
import math
from dataclasses import replace

import pytest

from astrolog.db.connect import connect
from astrolog.research import campaigns as servizio
from astrolog.research import supernovae
from astrolog.spine import (
    night_plan,
    night_setup,
    research_events,
    research_search,
    research_view,
    research_visits,
    research_words,
    rigs,
)
from astrolog.spine import research_campaigns as campaigns
from astrolog.spine import research_exposure as exposure
from astrolog.spine import research_formula as formula
from astrolog.spine.night_view import planned
from astrolog.spine.planner_create import Filter
from group_bench import luogo
from test_research_blocks import _oggetto
from test_research_campaigns import _elenco, _riga
from test_research_events import CIRCOMPOLARE, MEZZANOTTE, _notte, _setup, _stella
from test_research_exposure import _misurati
from test_research_supernovae import _pagina
from test_research_supernovae import _riga as _supernova
from test_research_visits import _mira

# Lati che nessun sensore dell'elenco ha: niente si compila da solo.
NESSUN_SENSORE = {"width_px": 1000, "height_px": 1000}
V = Filter("V", "OTHER")
L = Filter("L", "L")
# L'esempio rifatto a parte dal plugin (docs/ricerche/2027-01-01-posa-saturazione.py): rifrattore
# da 103 mm f/5,4, ASI2600MM a guadagno 100, V = 9, FWHM 3", bias 101,4 ADU: 6,2 s.
SCALA = 206.265 * 3.76 / (103 * 5.4)
ESEMPIO = formula.Gear(
    focal_mm=103 * 5.4,
    pixel_um=3.76,
    aperture_mm=103.0,
    obstruction=0.0,
    qe=0.82,
    range_e=0.25 * 65536,
    full_well_e=50000.0,
    bias_e=101.4 * 0.25,
    star_px=3 / SCALA,
)


@pytest.fixture(autouse=True)
def _poche(monkeypatch):
    monkeypatch.setattr(servizio, "LEAST_STARS", 1)
    monkeypatch.setattr(supernovae, "LEAST_ROWS", 1)


@pytest.fixture
def db(db_path):
    c = connect(db_path)
    luogo(c)
    yield c
    c.close()


def _scheda(db, kind="camera", **campi):
    for nome, valore in campi.items():
        db.execute(f"UPDATE instruments SET {nome} = ? WHERE kind = ?", (valore, kind))  # noqa: S608


def _portata(db, key, vetro):
    return formula.reach(db, night_plan.rig_of(db, key), vetro)


def _vero(db, *filtri):
    """Il setup dell'esempio, scritto a mano in Attrezzatura: nessun frame, nessun plugin."""
    rig, key = _setup(db, *(filtri or (("V", "OTHER"),)))
    _scheda(db, "optics", aperture_mm=103.0, optical_design="refractor")
    _scheda(db, adc_bits=16, qe_pct=82.0, e_per_adu=0.25, full_well_e=50000.0, **NESSUN_SENSORE)
    return rig, key


@pytest.mark.parametrize(
    "mag, secondi", [(8, 2.5), (9, 6.2), (10, 15.6), (11, 39), (12, 98), (13, 243)]
)
def test_the_example_worked_apart_comes_back(mag, secondi):
    r = formula.estimate(ESEMPIO, V)
    assert r.fills_s(mag) == pytest.approx(secondi, rel=0.03)  # il cielo qui e' di periferia
    assert r.measured is False


def test_the_example_written_in_gear_gives_the_same_seconds(db):
    """Dalle schede: la FWHM dai frame di un altro filtro, il bias da quelli che lo dicono."""
    rig, key = _vero(db)
    db.execute("UPDATE rigs SET focal_mm = ?", (103 * 5.4,))
    _misurati(db, 10, rig=rig, fwhm=3 / SCALA)
    db.execute("UPDATE pipeline_sqm SET bias_adu = 101.4")
    r = _portata(db, rigs.key_of(db, rig), V)  # la focale sta nella chiave
    assert r.fills_s(9) == pytest.approx(6.2, rel=0.02)
    assert formula.read(db, rig, key)[1] == ()


@pytest.mark.parametrize(
    "manca",
    [("aperture_mm",), ("obstruction",), ("qe",), ("range_e",), ("full_well_e",), ("star_px",),
     ("bias_e",), ("pixel_um", "star_px"), ("focal_mm", "star_px")],
)  # fmt: skip
def test_a_number_missing_is_taken_on_the_safe_side(manca):
    """Un tetto piu' basso o piu' luce nel pixel: mai una posa piu' lunga di quella vera."""
    vero = replace(ESEMPIO, obstruction=0.4)
    assert formula.estimate(replace(vero, **dict.fromkeys(manca)), L).full_s < (
        formula.estimate(vero, L).full_s
    )


@pytest.mark.parametrize(
    "vero",
    [
        {"range_e": 0.16 * 4096, "full_well_e": 15000.0},  # 12 bit a guadagno alto
        {"range_e": 1638.0},  # 16 bit, trenta decibel sopra lo zero
        {"range_e": 32768.0, "full_well_e": 25500.0},  # un CCD: il pozzo sotto il convertitore
        {"focal_mm": 135.0, "aperture_mm": 67.5, "star_px": None},  # un obiettivo a f/2
    ],
)
def test_the_safe_side_holds_for_the_cameras_that_hold_least(vero):
    """Senza elettroni, pozzo ne' pixel: mai oltre la posa che quella camera regge davvero."""
    camera = replace(ESEMPIO, bias_e=0.0, **vero)
    ignota = replace(camera, range_e=None, full_well_e=None, bias_e=None, pixel_um=None)
    assert formula.estimate(ignota, V).full_s < formula.estimate(camera, V).full_s


def test_with_nothing_written_only_faint_stars_are_left():
    """Ne' focale ne' pixel: la stella sta tutta su un pixel, davanti allo specchio piu' veloce."""
    r = formula.estimate(formula.Gear(), V)
    assert (exposure.too_bright(r, 16), exposure.too_bright(r, 30)) == (True, True)  # solo cielo
    con_focale = formula.estimate(formula.Gear(focal_mm=540.0, pixel_um=3.76), V)
    assert exposure.too_bright(con_focale, 17) and not exposure.too_bright(con_focale, 21)


def test_a_full_well_under_the_converter_s_top_is_the_ceiling():
    senza = formula.estimate(replace(ESEMPIO, bias_e=0.0, full_well_e=1e6), V)
    mezzo = formula.estimate(replace(ESEMPIO, bias_e=0.0, full_well_e=0.125 * 65536), V)
    alto = formula.estimate(replace(ESEMPIO, bias_e=0.0, full_well_e=50000.0), V)
    assert mezzo.full_s == pytest.approx(senza.full_s / 2)
    assert alto == senza


def test_the_sky_alone_fills_the_pixel_in_the_end():
    r = exposure.Reach(1.0, 1e6, 3.0, measured=False, sky_s=100.0)
    assert r.fills_s(0) == pytest.approx(100 / 101)
    assert r.fills_s(40) == pytest.approx(100)


@pytest.mark.parametrize(
    "nome, banda, chi",
    [
        ("V", "OTHER", "V"), ("Bessell V", "G", "V"), ("Ic", "OTHER", "I"), ("U", "OTHER", "U"),
        ("Rosso", "R", "R"), ("Verde", "G", "V"), ("Blu", "B", "B"), ("OSC", "OSC", "V"),
        ("L", "L", None), ("", "NONE", None),
    ],
)  # fmt: skip
def test_a_filter_stands_for_a_band(nome, banda, chi):
    assert formula.band_of(Filter(nome, banda)) == chi


def test_each_term_of_the_formula_weighs_as_it_should():
    r = formula.estimate(ESEMPIO, V)
    assert r.fwhm_px == ESEMPIO.star_px
    coperto = formula.estimate(replace(ESEMPIO, obstruction=0.4), V)
    assert coperto.full_s == pytest.approx(r.full_s / (1 - 0.4**2))
    # una stella comune in R: 0,44 magnitudini piu' luminosa che in V, nella banda di Bessell
    rosso = formula.estimate(ESEMPIO, Filter("R", "R"))
    assert r.full_s / rosso.full_s == pytest.approx(1.114e6 * 10**0.176 / 8.88e5)
    # il cielo di magnitudine 19 per secondo d'arco quadrato, tutto nel suo pixel
    picco = math.erf(math.sqrt(math.log(2)) / ESEMPIO.star_px) ** 2
    assert r.sky_s / r.full_s == pytest.approx(picco * 10 ** (0.4 * 19) / SCALA**2, rel=1e-4)


def test_the_setup_of_a_night_carries_its_wheel_and_its_profile(db):
    rig, key = _vero(db)
    assert night_plan.rig_of(db, key).wheel is True
    rigs.declare_no_wheel(db, rig)
    _scheda(db, e_per_adu=None)
    night_setup.write_profile(db, key, {"camera_bit": 16, "camera_e_adu": 0.5})
    chi = night_plan.rig_of(db, key)
    assert (chi.id, chi.key, chi.wheel, chi.gear.range_e) == (rig, key, False, 32768)
    assert night_plan.rig_of(db, "nessuno") is None


def test_a_setup_without_a_camera_or_half_a_profile_asks_and_breaks_nothing(db):
    rig, key = _vero(db)
    _scheda(db, "optics", aperture_mm=None)
    for detto in ({"focal_mm": 540.0}, {"focal_mm": None, "focal_ratio": 5.4}):
        night_setup.write_profile(db, key, detto)
        assert formula.read(db, rig, key)[1] == ("aperture_mm",)
    db.execute("UPDATE rigs SET camera_id = NULL")
    assert formula.read(db, rig, key)[1] == (
        "aperture_mm", "pixel_size_um", "qe_pct", "e_per_adu", "full_well_e",
    )  # fmt: skip


def test_more_light_through_a_filter_is_less_time():
    def pieno(nome, banda):
        return formula.estimate(ESEMPIO, Filter(nome, banda)).full_s

    nudo, chiaro, rosso = pieno("", "NONE"), pieno("L", "L"), pieno("R", "R")
    assert nudo < chiaro < rosso < pieno("B", "B") < pieno("V", "OTHER") < pieno("U", "OTHER")


@pytest.mark.parametrize(
    "nome, banda, tipo, quanto",
    [("R", "R", "M", 1.01), ("Ic", "OTHER", "SRB", 2.43), ("V", "OTHER", "M", 0),
     ("R", "R", "EA", 0), ("L", "L", "M", 0), ("R", "R", "", 0),
     ("OSC", "OSC", "M", 1.2), ("OSC", "OSC_UVIR", "SRA", 1.2), ("OSC", "OSC", "DCEP", 0),
     ("", "NONE", "M", 1.6), ("", "NONE", "EA", 0), ("Ic", "OTHER", "NR+ELL", 2.43),
     *(("Ic", "OTHER", t, 2.43) for t in ("ZAND+SR", "LB", "SRD", "SR:", "M:", "NR+ELL+SR")),
     *(("Ic", "OTHER", t, 0) for t in ("UGSS", "EA+DSCT", "NL/VY", "RRAB"))],
)  # fmt: skip
def test_a_red_star_is_brighter_in_r_and_i(nome, banda, tipo, quanto):
    assert formula.redder_mag(Filter(nome, banda), tipo) == pytest.approx(quanto)


@pytest.mark.parametrize("bit, elettroni", [(16, 0.25), (14, 1.0), (12, 4.0)])
def test_the_maker_s_step_needs_no_scale_of_the_files(db, bit, elettroni):
    """Lo stesso tetto in elettroni: un file portato a 16 bit ha passi piu' piccoli, non di piu'."""
    rig, key = _vero(db)
    _scheda(db, adc_bits=bit, e_per_adu=elettroni)
    assert formula.read(db, rig, key)[0].range_e == 16384


def test_the_bias_is_in_the_steps_of_the_files(db):
    rig, key = _vero(db)
    _misurati(db, 2, rig=rig)
    db.execute("UPDATE pipeline_sqm SET bias_adu = 512")
    assert formula.read(db, rig, key)[0].bias_e == 128
    night_setup.write_profile(db, key, {"camera_bit": 12})
    assert formula.read(db, rig, key)[0].bias_e == 2048


def test_what_n_i_n_a_says_fills_what_nobody_wrote(db):
    rig, key = _setup(db, ("V", "OTHER"))
    _scheda(db, "optics", aperture_mm=None, optical_design=None)
    vuota = dict.fromkeys(("adc_bits", "qe_pct", "e_per_adu", "full_well_e", "pixel_size_um"))
    _scheda(db, **vuota, **NESSUN_SENSORE)
    db.execute("UPDATE rigs SET focal_mm = NULL")
    tutti = ("focal_mm", "aperture_mm", "obstruction_pct", "pixel_size_um", "qe_pct", "e_per_adu",
             "full_well_e")  # fmt: skip
    assert formula.read(db, rig, key) == (formula.Gear(), tutti)
    night_setup.write_profile(
        db, key,
        {"focal_mm": 540.0, "focal_ratio": 5.4, "pixel_um": 3.8, "camera_bit": 16,
         "camera_e_adu": 0.5},
    )  # fmt: skip
    g, manca = formula.read(db, rig, key)
    assert (g.focal_mm, g.aperture_mm, g.pixel_um) == (540, pytest.approx(100), 3.8)
    assert (g.range_e, manca) == (32768, ("obstruction_pct", "qe_pct", "full_well_e"))
    # vince cio' che l'utente scrive
    _scheda(db, "optics", aperture_mm=90.0, obstruction_pct=30.0)
    _scheda(db, e_per_adu=1.0, pixel_size_um=5.0, qe_pct=50.0, full_well_e=20000.0)
    db.execute("UPDATE rigs SET focal_mm = 600")
    g, manca = formula.read(db, rig, key)
    assert (g.focal_mm, g.aperture_mm, g.pixel_um, g.obstruction, g.qe) == (600, 90, 5, 0.3, 0.5)
    assert (g.range_e, manca) == (4096, ("adc_bits",))  # dodici bit: il meno


def test_a_known_sensor_fills_what_the_card_leaves_empty(db):
    """Dal nome scritto o dalla geometria della camera; cio' che e' scritto sulla scheda vince."""
    rig, key = _vero(db)
    _scheda(db, adc_bits=None, qe_pct=None, full_well_e=None)
    assert formula.read(db, rig, key)[1] == ("adc_bits", "qe_pct", "full_well_e")
    _scheda(db, sensor="Sony imx571 BSI")
    g, manca = formula.read(db, rig, key)
    assert (g.qe, g.range_e, g.full_well_e, manca) == (0.91, 16384, 50000, ())
    _scheda(db, sensor=None, width_px=6248, height_px=4176)
    assert formula.read(db, rig, key) == (g, ())
    _scheda(db, qe_pct=80.0, adc_bits=14, full_well_e=40000.0)
    g, _ = formula.read(db, rig, key)
    assert (g.qe, g.range_e, g.full_well_e) == (0.8, 4096, 40000)


def test_a_reflector_s_secondary_is_asked_a_lens_has_none(db):
    rig, key = _vero(db)
    assert formula.read(db, rig, key)[0].obstruction == 0
    _scheda(db, "optics", optical_design="newtonian")
    assert formula.read(db, rig, key)[1] == ("obstruction_pct",)
    _scheda(db, "optics", obstruction_pct=0.0)
    assert formula.read(db, rig, key)[1] == ()


def test_the_setup_s_own_frames_in_the_filter_win(db):
    rig, key = _vero(db, ("L", "L"))
    _misurati(db, 9, rig=rig)
    assert _portata(db, key, L).measured is False
    _misurati(db, 1, rig=rig, giorno=11)
    assert _portata(db, key, L) == exposure.reach(db, rig, "L")


def _solo_sicuri(db, key):
    """Ogni candidato della notte col suo picco: mai sopra il 65 % del tetto."""
    n = _notte(db, key)
    for c in n.candidates:
        for riga in c.lines:
            vetro = Filter(riga.filter_name or "", riga.passband)
            yield c, riga.exposure_s, _portata(db, key, vetro)


def test_no_kind_fills_the_pixel_without_measured_frames(db):
    """Ogni posa sta in cio' che la formula regge; una luminosa resta fuori se non e' una serie, che
    N.I.N.A. puo' sfocare."""
    _, key = _vero(db, ("V", "OTHER"), ("B", "B"), ("R", "R"))
    for nome, mag in (("chiara", 9.0), ("giusta", 12.0)):
        _stella(db, nome, MEZZANOTTE, dove=CIRCOMPOLARE, mag_max=mag, mag_min=mag + 0.5)
        pianeta = {"priority": "low", "recent": 0, "oc_min": 0.0, "aperture_in": 4.0}
        _stella(db, f"{nome} b", MEZZANOTTE, dove=CIRCOMPOLARE, kind="transito", mag_max=mag,
                mag_min=mag + 0.01, **pianeta)  # fmt: skip
        _mira(db, f"{nome} M", mag_max=mag, mag_min=mag)
        _oggetto(db, f"{nome} neo", mag=mag, moto=1.0)
    _elenco(
        db,
        _riga("chiara c", max_mag=9.0, min_mag=14.0),
        _riga("giusta c", max_mag=12.0, min_mag=13.0),
    )
    visti = {}
    for c, posa, portata in _solo_sicuri(db, key):
        visti[c.name] = posa
        mag = 9.0 if c.name.startswith("chiara") else 12.0
        assert posa <= portata.fills_s(mag), c.name
    # un NEO non ha curva ne' scintillazione: la sua posa scende sotto i dieci secondi
    serie = {"chiara", "giusta", "giusta b", "giusta c"}  # in R la chiara regge 1,6 s
    assert set(visti) == serie | {"giusta M", "giusta neo", "chiara neo"}
    assert visti["chiara"] == 2


def test_a_bright_comet_keeps_a_second(db):
    """La sua magnitudine e' di tutta la chioma: il centro e' tre magnitudini piu' debole."""
    _, key = _vero(db)
    _oggetto(db, "C/2026 A1", kind="cometa", mag=10.0, moto=1.0)
    (c,) = _notte(db, key).candidates
    regge = _portata(db, key, V).fills_s(13.0)
    assert c.moving.exposure_s == min(60, int(regge))
    db.execute("DELETE FROM moving_targets")
    _oggetto(db, "C/2026 A2", kind="cometa", mag=1.0, moto=1.0)
    (c,) = _notte(db, key).candidates
    assert c.moving.exposure_s == 1
    db.execute("DELETE FROM moving_targets")
    _oggetto(db, "99942", mag=1.0, moto=1.0)
    assert _notte(db, key).candidates == ()


def test_a_red_star_s_i_gets_a_shorter_frame(db):
    """Una Mira di V = 14 in I e' come una stella di V = 11,6."""
    _, key = _vero(db, ("Ic", "OTHER"))
    _elenco(db, _riga("mira", "I", var_type="EA", max_mag=14.0, min_mag=14.5))
    (c,) = _notte(db, key).candidates
    assert c.campaign.exposure_s == 60
    db.execute("UPDATE campaigns SET type = 'M'")
    (c,) = _notte(db, key).candidates
    assert c.campaign.exposure_s < 60


def test_the_setup_s_numbers_are_read_once_a_night_and_once_a_search(db, monkeypatch):
    """Con 50.000 frame la lettura costa 20 ms: una per notte, non una per filtro e per notte."""
    _, key = _vero(db, ("V", "OTHER"), ("B", "B"))
    _stella(db, "RZ Cas", MEZZANOTTE + dt.timedelta(hours=12), dove=CIRCOMPOLARE, mag_max=12.0,
            mag_min=13.0, periodo=1.25)  # fmt: skip
    _mira(db, mag_max=12.0, mag_min=12.0)
    letture, vera = [], formula.read
    monkeypatch.setattr(formula, "read", lambda *a: letture.append(a) or vera(*a))
    n = _notte(db, key)
    assert len(letture) == 1
    letture.clear()
    vuoto = night_plan.Saved((), None, "x", None)
    assert research_search.search(db, n, vuoto, "RZ Cas")["next"] is not None
    assert len(letture) == 2  # il perche' di stanotte, e tutte le notti dopo


def _detta(db, key, nome):
    vuoto = night_plan.Saved((), None, "x", None)
    return research_search.search(db, _notte(db, key), vuoto, nome)


def test_a_star_too_bright_is_said_whatever_it_is(db):
    _, key = _vero(db)
    _stella(db, "RZ Cas", MEZZANOTTE, dove=CIRCOMPOLARE, mag_max=6.0, mag_min=7.0)
    _mira(db, "R Leo", mag_max=5.0, mag_min=5.0)
    _mira(db, "VX Hya", type="HADS", period_d=0.1, mag_max=6.0, mag_min=6.5)
    _elenco(db, _riga("CH Cyg", max_mag=6.0, min_mag=8.0), _riga("buia", max_mag=20.0))
    for nome in ("RZ Cas", "R Leo", "VX Hya", "CH Cyg"):
        r = _detta(db, key, nome)
        assert (r["name"], r["miss"], r["due"]) == (nome, "bright", None)
    assert _detta(db, key, "buia")["miss"] is None


@pytest.mark.parametrize(
    "stella, filtri, limiti, luminosa",
    [
        # fra 11 e 15, in mezzo al calo: stanotte al piu' 13,6, che in R valgono 12,6
        ({"fase": 0.5}, ("L", "R"), {"R": 12.7}, True),
        ({"fase": 0.5}, ("L", "R"), {"R": 12.5, "L": 20.0}, False),
        # una veloce passa per tutto il suo ciclo: conta il massimo, e si puo' sfocare: 2 s
        ({"type": "HADS", "periodo": 0.1, "fase": 0.5, "mag_max": 10.0, "mag_min": 14.0},
         ("L", "R"), {"L": 11.8}, True),
        ({"type": "HADS", "periodo": 0.1, "fase": 0.5, "mag_max": 10.0, "mag_min": 14.0},
         ("L", "R"), {"L": 11.7, "R": 20.0}, False),
        ({}, ("HA",), {"HA": 20.0}, False),  # senza un filtro adatto non si giudica
    ],
)  # fmt: skip
def test_a_variable_is_too_bright_at_its_brightest_tonight(
    db, monkeypatch, stella, filtri, limiti, luminosa
):
    _, key = _vero(db, *((f, f) for f in filtri))
    _mira(db, "X", **stella)
    (riga,) = research_events.stars(db, "variabile")

    def portata(_conn, _rig, nome):  # tiene dieci secondi a quella magnitudine, non di piu'
        return exposure.Reach(10 * 10 ** (-0.4 * limiti.get(nome, 0.0)), 1e9, 3.0)

    monkeypatch.setattr(exposure, "reach", portata)
    n = _notte(db, key)
    rig = night_plan.rig_of(db, key)
    assert research_visits.too_bright(db, rig, riga, n.sky) is luminosa


def test_a_red_variable_through_r_is_exposed_for_its_r(db, monkeypatch):
    _, key = _vero(db, ("R", "R"))
    _mira(db, fase=0.5)
    chieste = []
    monkeypatch.setattr(
        exposure,
        "start_exposure",
        lambda r, chiara, debole, s, stacked: chieste.append((chiara, debole)),
    )
    assert _notte(db, key).candidates == ()
    ((chiara, debole),) = chieste
    assert (round(chiara, 1), round(debole, 1)) == (12.6, 15.0)


@pytest.mark.parametrize("mag, perche", [("5.0", "bright"), ("19.5", None)])
def test_a_supernova_too_bright_is_said(db, mag, perche):
    _, key = _vero(db, ("V", "OTHER"), ("B", "B"))
    righe = supernovae.supernovae(_pagina(_supernova(**{"Latest Mag": mag})))
    supernovae.write(db, righe)
    assert _detta(db, key, "2026ahvu")["miss"] == perche


def test_the_next_night_is_the_site_s_own(db):
    """Alle Hawaii il buio passa il mezzogiorno UTC: e' ancora la notte della sera prima."""
    db.execute("DELETE FROM sites")
    luogo(db, ("Vulcano", 19.8, -155.5, "Pacific/Honolulu"))
    _, key = _vero(db)
    alba = MEZZANOTTE.replace(hour=13, minute=30) + dt.timedelta(days=2)
    _stella(db, "RZ Cas", alba, dove=(190.0, 20.0), eclisse_h=0.5, mag_max=12.0, mag_min=13.0,
            periodo=50.0)  # fmt: skip
    assert _detta(db, key, "RZ Cas")["next"] is not None


def test_a_night_is_tried_once_and_the_one_after_follows(db, monkeypatch):
    """Quattro minimi al giorno: la prima notte non va bene, la seconda si', e nessuna due volte."""
    _, key = _vero(db)
    _stella(db, "corta", MEZZANOTTE, dove=CIRCOMPOLARE, periodo=0.1, eclisse_h=None, mag_max=12.0,
            mag_min=13.0)  # fmt: skip
    n, vera, provate, ore = _notte(db, key), night_plan.research, [], []

    def una(conn, chiave, sito, giorno, **altro):
        provate.append(giorno)
        notte = vera(conn, chiave, sito, giorno, **altro)
        ore[:] = [c.event.at for c in notte.candidates]
        return replace(notte, candidates=notte.candidates[::-1] if len(provate) > 2 else ())

    monkeypatch.setattr(night_plan, "research", una)
    (riga,) = research_events.stars(db, "minimo")
    trovato = research_search.next_whole(db, n, riga)
    assert len(ore) > 1 and trovato.event.at == min(ore) != ore[-1]  # il primo, in qualunque ordine
    oggi = dt.date.fromisoformat(n.sky.frame.day)
    assert provate == [(oggi + dt.timedelta(days=k)).isoformat() for k in (1, 2, 3)]


def test_a_setup_gone_says_nothing_of_the_star(db):
    _, key = _vero(db)
    _elenco(db, _riga("CH Cyg", max_mag=6.0, min_mag=8.0))
    n = replace(_notte(db, key), rig_key="nessuno")
    vuoto = night_plan.Saved((), None, "x", None)
    assert research_search.search(db, n, vuoto, "CH Cyg")["miss"] is None


@pytest.mark.parametrize(
    "mancano, guadagno, frase",
    [
        (["focal_mm"], None, "la focale"),
        (["e_per_adu"], None, "gli elettroni per ADU al guadagno che usi"),
        (["focal_mm", "qe_pct", "e_per_adu"], 0,
         "la focale, l'efficienza della camera e gli elettroni per ADU al guadagno 0"),
    ],
)  # fmt: skip
def test_the_numbers_to_write_are_listed_as_one_speaks(mancano, guadagno, frase):
    assert research_words._listed(mancano, guadagno) == frase


def _avvisi(db, key):
    altri = ("transit_gap", "visit_gap", "campaign_gap", "supernova_gap", "moving_gap")
    n = replace(_notte(db, key), **dict.fromkeys(altri, "not_asked"))
    saved = night_plan.opened(db, n)
    blocchi, tolti = planned(n, saved)
    return research_words.warnings(n, blocchi, tolti), research_view.page(n, saved)["unwritten"]


def test_the_plan_says_which_numbers_to_write(db):
    rig, key = _vero(db)
    _stella(db, "RZ Cas", MEZZANOTTE, dove=CIRCOMPOLARE, mag_max=12.0, mag_min=13.0)
    assert _avvisi(db, key)[1] == []
    _scheda(db, qe_pct=None)
    avvisi, manca = _avvisi(db, key)
    assert avvisi[-1] == (
        "Posa corta per sicurezza, e le stelle luminose restano fuori. Da scrivere in"
        " Attrezzatura: l'efficienza della camera."
    )
    assert manca == ["qe_pct"]
    _scheda(db, e_per_adu=None)
    night_setup.write_profile(db, key, {"camera_gain": 100})
    assert _avvisi(db, key)[0][-1].endswith(
        ": l'efficienza della camera e gli elettroni per ADU al guadagno 100."
    )
    # dove manca l'elenco stesso, il setup non c'entra
    n = replace(_notte(db, key), gap="no_list", transit_gap="no_list", visit_gap="no_list",
                campaign_gap="no_key", supernova_gap="no_list", moving_gap="no_list")  # fmt: skip
    assert research_words.unwritten(n, []) == ()
    # senza nessuno da riprendere si dice lo stesso: e' forse per quello
    db.execute("DELETE FROM night_plans")
    db.execute("UPDATE periodic_stars SET mag_max = 6, mag_min = 7")
    avvisi, manca = _avvisi(db, key)
    assert manca == ["qe_pct", "e_per_adu"] and avvisi[-1].startswith("Posa corta")
    assert not any(a.startswith("Posa dai dati") for a in avvisi)
    # coi frame di quel filtro non serve piu' niente
    db.execute("DELETE FROM night_plans")
    db.execute("UPDATE periodic_stars SET mag_max = 12, mag_min = 13")
    _misurati(db, 10, rig=rig, zero=24.0)
    db.execute("UPDATE frames SET filter_id = (SELECT id FROM filters WHERE name = 'V')")
    avvisi, manca = _avvisi(db, key)
    assert manca == [] and not any("Attrezzatura" in a for a in avvisi)


def test_a_campaign_is_spared_at_its_brightest_and_measured_halfway():
    riga = {"mag_max": 8.0, "mag_min": 12.0, "type": "M"}
    assert campaigns._star(riga) == campaigns.Star(8.0, 10.0, "M")
    assert campaigns._star(riga | {"mag_min": None}) == campaigns.Star(8.0, 8.0, "M")


def test_the_signal_grows_with_the_aperture():
    grande = formula.estimate(replace(ESEMPIO, aperture_mm=206.0), V)
    assert grande.snr_1s == pytest.approx(2 * formula.estimate(ESEMPIO, V).snr_1s)
    assert math.isclose(formula.estimate(formula.Gear(), V).snr_1s, 5.8e6)
