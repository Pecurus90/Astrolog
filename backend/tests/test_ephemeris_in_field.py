"""**Corpi nel campo** (passo 41.3, ADR 0026): dove stanno la Luna e i sette pianeti a un istante,
visti da un sito, nello stesso sistema del WCS di un plate solving.

Oracolo: astropy sulla STESSA DE421 della ruota, con una riduzione scritta qui a mano (tempo di
luce iterato, sito in GCRS): dati uguali, codice indipendente. Misura del 2/12/2026, 8 corpi per
40 date: scarto massimo 0,06" (la Luna). La soglia e' 1": sotto il pixel di ogni campo risolto.
"""

import datetime as dt
from importlib.resources import files

import astropy.units as u
import numpy as np
import pytest
from astropy.constants import c as light  # pyright: ignore[reportAttributeAccessIssue]
from astropy.coordinates import EarthLocation, get_body_barycentric, solar_system_ephemeris
from astropy.time import Time

from astrolog.ephemeris import in_field

pytestmark = pytest.mark.filterwarnings("ignore:Tried to get polar motions:")

SOGLIA_ARCSEC = 1.0
CASA = (45.5455, 11.5354)
ISTANTI = [
    dt.datetime(2027, 3, 14, 21, tzinfo=dt.UTC) + dt.timedelta(days=97 * k) for k in range(12)
]
DE421 = str(files("skyfield_data") / "data" / "de421.bsp")


def _astropy(corpo: str, istanti: list[dt.datetime], dove: tuple[float, float]) -> np.ndarray:
    """(RA, Dec) gradi: tempo di luce si', aberrazione no, dal sito."""
    sito = EarthLocation(lat=dove[0] * u.deg, lon=dove[1] * u.deg)
    tempi = Time(istanti)
    with solar_system_ephemeris.set(DE421):
        osservatore = get_body_barycentric("earth", tempi) + sito.get_gcrs_posvel(tempi)[0]
        verso = get_body_barycentric(corpo, tempi) - osservatore
        for _ in range(3):  # tempo di luce iterato: tre giri bastano al millesimo di secondo
            verso = get_body_barycentric(corpo, tempi - verso.norm() / light) - osservatore
    x, y, z = (getattr(verso, k).to_value(u.km) for k in "xyz")
    return np.array([np.degrees(np.arctan2(y, x)) % 360, np.degrees(np.arctan2(z, np.hypot(x, y)))])


def _scarto_arcsec(a: tuple[float, float], b: tuple[float, float]) -> float:
    ra1, d1, ra2, d2 = np.radians([a[0], a[1], b[0], b[1]])
    cos = np.sin(d1) * np.sin(d2) + np.cos(d1) * np.cos(d2) * np.cos(ra1 - ra2)
    return float(np.degrees(np.arccos(np.clip(cos, -1, 1))) * 3600)


@pytest.mark.parametrize("corpo", in_field.FIELD_BODIES)
def test_every_body_stands_where_astropy_puts_it_on_the_same_de421(corpo):
    visti = in_field.bodies_seen(ISTANTI, [CASA] * len(ISTANTI))
    loro = _astropy(corpo, ISTANTI, CASA)
    for k, frame in enumerate(visti):
        nostro = next(b for b in frame if b.body == corpo)
        assert _scarto_arcsec((nostro.ra_deg, nostro.dec_deg), tuple(loro[:, k])) < SOGLIA_ARCSEC


def test_the_eight_bodies_are_the_moon_and_the_seven_planets():
    assert set(in_field.FIELD_BODIES) == {
        "moon", "mercury", "venus", "mars", "jupiter", "saturn", "uranus", "neptune"
    }  # fmt: skip


def test_the_moon_moves_by_its_parallax_between_two_sites():
    """Da Reykjavik e da Sydney la Luna non sta nello stesso punto: il sito conta (fino a 1
    grado)."""
    quando = [ISTANTI[0]] * 2
    nord, sud = in_field.bodies_seen(quando, [(64.1, -21.9), (-33.87, 151.21)])
    luna = [next(b for b in f if b.body == "moon") for f in (nord, sud)]
    assert (
        _scarto_arcsec((luna[0].ra_deg, luna[0].dec_deg), (luna[1].ra_deg, luna[1].dec_deg)) > 600
    )


def test_without_a_site_the_moon_is_not_placed_but_the_planets_are():
    (frame,) = in_field.bodies_seen([ISTANTI[0]], [None])
    assert {b.body for b in frame} == set(in_field.FIELD_BODIES) - {"moon"}


def test_without_a_site_a_planet_is_geocentric_within_its_parallax():
    """Senza sito il pianeta e' visto dal centro della Terra: Venere, la piu' vicina, si sposta
    di 33" al massimo (8,794" / 0,27 UA)."""
    senza, con = in_field.bodies_seen([ISTANTI[0]] * 2, [None, CASA])
    for corpo in ("venus", "jupiter"):
        a, b = (next(x for x in f if x.body == corpo) for f in (senza, con))
        assert _scarto_arcsec((a.ra_deg, a.dec_deg), (b.ra_deg, b.dec_deg)) < 33


def test_an_instant_outside_de421_places_no_body():
    """Un orologio sbagliato dice 1970 o 2099: quel frame non ha corpi, gli altri si'."""
    fuori = dt.datetime(2099, 1, 1, tzinfo=dt.UTC)
    vuoto, pieno = in_field.bodies_seen([fuori, ISTANTI[0]], [CASA, CASA])
    assert vuoto == []
    assert len(pieno) == len(in_field.FIELD_BODIES)


def test_frames_of_two_sites_each_get_their_own():
    a, b = in_field.bodies_seen([ISTANTI[0], ISTANTI[0]], [CASA, (-33.87, 151.21)])
    assert [x.body for x in a] == [x.body for x in b]
    assert a != b


@pytest.mark.parametrize(
    ("inizio", "posa", "meta"),
    [
        ("2027-03-14T21:00:00", 120.0, dt.datetime(2027, 3, 14, 21, 1, tzinfo=dt.UTC)),
        ("2027-03-14T21:00:00+00:00", None, dt.datetime(2027, 3, 14, 21, tzinfo=dt.UTC)),
    ],
)
def test_the_instant_of_a_frame_is_the_middle_of_its_exposure_in_utc(inizio, posa, meta):
    assert in_field.mid_instant(inizio, posa) == meta
