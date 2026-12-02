"""**Comete e asteroidi** (passo 41.4, ADR 0026): righe vere del Minor Planet Center, posizioni
contro JPL Horizons.

Oracolo: JPL Horizons, API del 2/12/2026, osservatore al centro della Terra (500@399),
quantita' 1 (RA e Dec astrometriche ICRF), EXTRA_PREC. La soluzione JPL di ogni corpo e' scritta
accanto al numero. Elementi: `AllCometEls.txt` e `MPCORB.DAT` scaricati lo stesso giorno.

Misura del 2/12/2026: integrando coi pianeti lo scarto massimo e' 0,33' (67P), con due corpi soli
NEOWISE sbagliava di 205'. La soglia e' 1': sotto il raggio di ogni campo, sopra la misura.
"""

import datetime as dt

import numpy as np
import pytest

from astrolog.ephemeris import kepler, minor, mpc

SOGLIA_ARCMIN = 1.0

DODICI_P = "0012P         2024 04 21.1947  0.781720  0.954741  199.0302  255.8644   74.1628  20260609   5.0  6.0  12P/Pons-Brooks                                          MPEC 2026-TI5"  # noqa: E501 - colonne fisse MPC
NEOWISE = "    CK20F030  2020 07  5.1107  0.293448  0.999285   37.3150   61.0673  129.1048  20251121   7.5  5.2  C/2020 F3 (NEOWISE)                                      MPC194166"  # noqa: E501 - colonne fisse MPC
ZTF = "    CK22E030  2023 01 12.4173  1.115308  1.000007  145.8448  302.4940  109.1793  20251121   7.5  4.0  C/2022 E3 (ZTF)                                          MPC194179"  # noqa: E501 - colonne fisse MPC
CG = "0067P         2028 04  9.4936  1.212130  0.649560   22.2371   36.2921    3.8664  20260609  12.3  4.0  67P/Churyumov-Gerasimenko                                MPEC 2026-R26"  # noqa: E501 - colonne fisse MPC
TSUCHINSHAN = "    CK23A030  2024 09 27.7980  0.391476  1.000172  308.5665   21.6467  139.1036  20260609   6.5  3.2  C/2023 A3 (Tsuchinshan-ATLAS)                            MPEC 2026-O98"  # noqa: E501 - colonne fisse MPC
HALE_BOPP = "    CJ95O010  1997 03 29.0501  0.915037  0.994922  130.6378  281.7342   89.7709  20251121  -2.0  4.0  C/1995 O1 (Hale-Bopp)                                    MPC194091"  # noqa: E501 - colonne fisse MPC
WIRTANEN = "0046P         2024 05 19.0913  1.055620  0.658655  356.3540   82.1630   11.7493  20251121  14.0  6.0  46P/Wirtanen                                             MPC191596"  # noqa: E501 - colonne fisse MPC
VESTA = "00004    3.25  0.15 K2669  81.19019  151.46856  103.70135    7.14393  0.0902037  0.27161836   2.3613660  0 E2026-U73  7672 113 1821-2026 0.84 M-p 18k MPCORBFIT  4000      (4) Vesta              20261023"  # noqa: E501 - colonne fisse MPC
PIAZZIA = "01000   10.62  0.15 K2669  82.58804  280.29797  323.70554   20.58354  0.2583852  0.17452786   3.1712188  0 E2026-WF0  6920  43 1923-2026 0.61 M-v 3Ek MPCORBFIT  0000   (1000) Piazzia            20261128"  # noqa: E501 - colonne fisse MPC
PLUTONE = "D4340   -0.59  0.15 K2669  53.93388  113.07070  110.33632   17.17591  0.2476521  0.00399461  39.3386680  0 E2026-WG3 11505 103 1914-2026 0.50 M-v 3Ek MPCORBFIT  000A (134340) Pluto              20261129"  # noqa: E501 - colonne fisse MPC


def _utc(testo: str) -> dt.datetime:
    return dt.datetime.fromisoformat(testo).replace(tzinfo=dt.UTC)


# (riga, istante UTC, RA, Dec di Horizons, soluzione JPL)
HORIZONS = [
    (DODICI_P, "2024-03-11 18:10:50", 8.296967265, 32.666335348, "JPL#K242/85"),
    (NEOWISE, "2020-07-20 00:00", 140.935729995, 47.733804521, "JPL#31"),
    (ZTF, "2023-02-01 00:00", 107.038287284, 75.336072737, "JPL#82"),
    (CG, "2021-11-02 00:00", 110.307818254, 26.352190013, "JPL#K284/1"),
    (TSUCHINSHAN, "2024-10-15 00:00", 224.648668922, 0.290291522, "JPL#113"),
    (HALE_BOPP, "1997-04-01 00:00", 26.873264993, 44.556202432, "JPL#226"),
    (VESTA, "2024-03-11 18:10:50", 84.392275863, 23.928317445, "JPL#36"),
    (PIAZZIA, "2024-03-11 00:00", 145.843112541, 7.968550524, "JPL#79"),
    (PLUTONE, "2024-07-01 00:00", 304.010507423, -23.033237912, "plu060_merged"),
]


def _orbita(riga: str) -> mpc.Orbit:
    letta = mpc.asteroid(riga) or mpc.comet(riga)  # una riga di cometa e' piu' corta di 194
    assert letta is not None
    return letta


def _scarto_arcmin(a: tuple[float, float], b: tuple[float, float]) -> float:
    ra1, d1, ra2, d2 = np.radians([a[0], a[1], b[0], b[1]])
    cos = np.sin(d1) * np.sin(d2) + np.cos(d1) * np.cos(d2) * np.cos(ra1 - ra2)
    return float(np.degrees(np.arccos(np.clip(cos, -1, 1))) * 60)


def test_a_numbered_comet_reads_its_designation_name_and_elements():
    o = mpc.comet(DODICI_P)
    assert o is not None
    assert (o.designation, o.name, o.kind) == ("12P", "12P/Pons-Brooks", mpc.Kind.COMET)
    assert (o.q_au, o.e, o.incl_deg) == (0.781720, 0.954741, 74.1628)
    assert o.perihelion_jd == pytest.approx(mpc.julian_day(2024, 4, 21.1947))
    assert o.epoch_jd == mpc.julian_day(2026, 6, 9)
    assert o.perturbed


def test_a_comet_without_number_keeps_its_provisional_designation():
    o = mpc.comet(TSUCHINSHAN)
    assert o is not None
    assert (o.designation, o.name) == ("C/2023 A3", "C/2023 A3 (Tsuchinshan-ATLAS)")


def test_a_comet_without_epoch_is_the_mpc_two_body_fit_at_perihelion():
    riga = DODICI_P[:81] + " " * 8 + DODICI_P[89:]
    o = mpc.comet(riga)
    assert o is not None
    assert not o.perturbed
    assert o.epoch_jd == o.perihelion_jd


def test_an_asteroid_reads_its_number_name_h_and_g():
    o = mpc.asteroid(VESTA)
    assert o is not None
    assert (o.designation, o.name, o.kind) == ("4", "(4) Vesta", mpc.Kind.ASTEROID)
    assert (o.h, o.slope) == (3.25, 0.15)
    assert o.q_au == pytest.approx(2.3613660 * (1 - 0.0902037))


def test_the_packed_epoch_is_the_mpc_date():
    # MPOrbitFormat.html: K = 20xx, 6 = June, 9 = 9th
    assert mpc.packed_epoch("K2669") == mpc.julian_day(2026, 6, 9)
    assert mpc.julian_day(2000, 1, 1.5) == 2451545.0  # J2000.0, Meeus ch. 7


def test_a_header_line_is_not_an_orbit():
    assert mpc.asteroid("MPCORB.DAT: Minor Planet Center Orbit Database") is None
    assert mpc.comet("") is None


@pytest.mark.parametrize(("riga", "quando", "ra", "dec", "soluzione"), HORIZONS)
def test_every_body_stands_where_jpl_horizons_puts_it(riga, quando, ra, dec, soluzione):
    istante = _utc(quando)
    cono = minor.Cone(ra, dec, 5.0)
    [visti] = minor.minor_seen([_orbita(riga)], [istante], [None], [cono])
    assert len(visti) == 1, soluzione
    assert _scarto_arcmin((visti[0].ra_deg, visti[0].dec_deg), (ra, dec)) < SOGLIA_ARCMIN, soluzione


def test_a_comet_is_not_looked_for_across_another_perihelion():
    # Horizons JPL#K243/4: 46P il 16/12/2018 a 59.0157 +20.2308; gli elementi sono del 2024,
    # e il perielio del 2024 sta in mezzo: integrandoci attraverso sbaglia di 216'.
    istante = _utc("2018-12-16 00:00")
    o = mpc.comet(WIRTANEN)
    assert o is not None
    assert not minor.valid(o, np.array([mpc.julian_day(2018, 12, 16)]))[0]
    cono = minor.Cone(59.015660782, 20.230753450, 90.0)
    assert minor.minor_seen([o], [istante], [None], [cono]) == [[]]


def test_a_perihelion_closer_than_the_measured_ones_is_not_crossed():
    # NEOWISE col perielio portato a 0,1 au: il passo di un giorno non lo segue
    radente = mpc.comet(NEOWISE[:30] + " 0.100000" + NEOWISE[39:])
    assert radente is not None
    assert radente.q_au == 0.1
    prima, dopo = mpc.julian_day(2020, 6, 20), mpc.julian_day(2020, 7, 20)  # perielio il 5/7
    assert list(minor.valid(radente, np.array([prima, dopo]))) == [False, True]


def test_the_same_comet_is_looked_for_in_its_own_apparition():
    o = mpc.comet(WIRTANEN)
    assert o is not None
    assert minor.valid(o, np.array([mpc.julian_day(2024, 5, 19)]))[0]


@pytest.mark.parametrize(
    ("riga", "quando", "ra", "dec", "soluzione"),
    [  # prima del perielio, oltre 2,808 au, con il perielio fra il frame e l'epoca
        (DODICI_P, "2023-07-20 00:00", 274.898377322, 55.814410555, "JPL#K242/85"),
        (HALE_BOPP, "1996-09-01 00:00", 264.732307674, -6.563440096, "JPL#226"),
    ],
)
def test_a_comet_far_out_before_its_own_perihelion_is_found(
    riga: str, quando: str, ra: float, dec: float, soluzione: str
) -> None:
    cono = minor.Cone(ra, dec, 30.0)
    visti = minor.minor_seen([_orbita(riga)], [_utc(quando)], [None], [cono])[0]
    assert len(visti) == 1, soluzione
    assert _scarto_arcmin((visti[0].ra_deg, visti[0].dec_deg), (ra, dec)) < SOGLIA_ARCMIN, soluzione


MESSIER_1771 = "    CH71G010  1771 04 19.6349  0.901835  1.000000   76.2251   30.9963   11.2891  17710420             C/1771 G1 (Messier)                                       86,  764"  # noqa: E501 - colonne fisse MPC


def test_a_comet_whose_epoch_is_outside_de421_does_not_sink_the_others():
    """Nel file vero del MPC 26 comete hanno l'epoca prima del 1899: integrarle esce dalla DE421
    (il collaudo sui frame di 12P cadeva qui). Si lasciano fuori, le altre restano."""
    istante = _utc("2024-03-11 18:10:50")
    cono = minor.Cone(8.296967265, 32.666335348, 1.0)
    orbite = [_orbita(MESSIER_1771), _orbita(DODICI_P)]
    [visti] = minor.minor_seen(orbite, [istante], [None], [cono])
    assert [v.designation for v in visti] == ["12P"]


def test_a_body_outside_the_cone_does_not_come_back():
    o = _orbita(VESTA)
    lontano = minor.Cone(84.392275863 + 10, 23.928317445, 1.0)
    assert minor.minor_seen([o], [_utc("2024-03-11 18:10:50")], [None], [lontano]) == [[]]


def test_a_frame_outside_de421_sees_nothing():
    o = _orbita(VESTA)
    tutto = minor.Cone(0.0, 0.0, 180.0)
    assert minor.minor_seen([o], [_utc("1850-01-01 00:00")], [None], [tutto]) == [[]]


def test_the_asteroid_magnitude_is_the_h_g_system():
    # Bowell et al. 1989: all'opposizione (fase 0) V = H + 5 log10(r Delta)
    v = minor.magnitude_hg(3.25, 0.15, np.array([2.5]), np.array([1.5]), np.array([1.0]))
    assert v[0] == pytest.approx(3.25 + 5 * np.log10(2.5 * 1.5))


def test_the_comet_magnitude_is_the_mpc_h_and_k():
    # H + 5 log Delta + 2,5 K log r: a r = Delta = 1 au e' H; il K1 della BAA e' 2,5 K
    assert minor.comet_magnitude(5.0, 6.0, 1.0, 1.0) == pytest.approx(5.0)
    assert minor.comet_magnitude(5.0, 6.0, 10.0, 1.0) == pytest.approx(5.0 + 15.0)
    assert minor.comet_magnitude(5.0, 6.0, 1.0, 10.0) == pytest.approx(5.0 + 5.0)


def test_a_comet_and_an_asteroid_both_say_their_magnitude_and_kind():
    istante = _utc("2024-03-11 18:10:50")
    coni = [minor.Cone(8.296967265, 32.666335348, 1.0)]
    [[cometa]] = minor.minor_seen([_orbita(DODICI_P)], [istante], [None], coni)
    # 12P a quell'ora, Horizons JPL#K242/85: r 1,077374 au, Delta 1,644272 au; H 5,0 e K 6,0
    # del MPC danno 5 + 5 log 1,644272 + 15 log 1,077374 = 6,5654
    assert cometa.magnitude == pytest.approx(6.5654, abs=0.002)
    assert cometa.kind == mpc.Kind.COMET
    coni = [minor.Cone(84.392275863, 23.928317445, 1.0)]
    [[vesta]] = minor.minor_seen([_orbita(VESTA)], [istante], [None], coni)
    assert vesta.magnitude is not None


def test_the_h_g_magnitude_is_jpl_horizons_own():
    # Horizons JPL#36, Vesta 2024-03-11 18:10:50: H 3.25, G 0.32, r 2.533880461523,
    # delta 2.27030215410623, fase 23.0367 gradi, APmag 7.929 (stessa formula H, G)
    r, delta, fase = 2.533880461523, 2.27030215410623, np.radians(23.0367)
    sole = np.sqrt(r**2 + delta**2 - 2 * r * delta * np.cos(fase))
    v = minor.magnitude_hg(3.25, 0.32, np.array([r]), np.array([delta]), np.array([sole]))
    assert v[0] == pytest.approx(7.929, abs=0.002)


def test_two_body_motion_agrees_with_skyfield_on_every_conic():
    """Oracolo indipendente: il Kepler di skyfield (keplerlib), stessi elementi, 1" di soglia."""
    from skyfield.api import load
    from skyfield.constants import GM_SUN_DE440_km3_s2
    from skyfield.data.spice import inertial_frames
    from skyfield.keplerlib import _KeplerOrbit

    ts = load.timescale(builtin=True)
    for riga in (DODICI_P, TSUCHINSHAN, HALE_BOPP, NEOWISE):
        o = mpc.comet(riga)
        assert o is not None
        # semilatus rectum q (1 + e), per ogni conica: come skyfield.data.mpc.comet_orbit
        theirs = _KeplerOrbit._from_periapsis(  # oracolo dei test
            o.q_au * (1 + o.e), o.e, o.incl_deg, o.node_deg, o.perihelion_arg_deg,
            ts.tt_jd(o.perihelion_jd), GM_SUN_DE440_km3_s2, 10, o.name,
        )  # fmt: skip
        theirs._rotation = inertial_frames["ECLIPJ2000"].T  # pyright: ignore[reportAttributeAccessIssue]
        rp, vp = minor.perihelion_states([o])
        for giorni in (-400.0, -30.0, 0.5, 60.0, 900.0):
            r, _ = kepler.propagate(rp, vp, np.array([giorni]))
            loro = np.asarray(theirs.at(ts.tt_jd(o.perihelion_jd + giorni)).position.au)  # pyright: ignore[reportArgumentType]
            errore = np.linalg.norm(r[0] - loro) / np.linalg.norm(loro)
            assert errore < 5e-9, (o.name, giorni)  # 1" e' 4,8e-6 rad
