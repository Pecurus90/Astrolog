"""Le regole del cielo del catalogo una per una (planner.md, "Trova", "Stanotte e l'anno").

Versi, orizzonte che morde, notte bianca, culmine di giorno, Luna a mezzanotte, cosa fa
riscrivere il giro: ognuna con un caso che la distingue.
"""

import datetime as dt
import json

import numpy as np
import pytest

from astrolog import units
from astrolog.clock import now_iso
from astrolog.db import config
from astrolog.ephemeris import many
from astrolog.ephemeris.sun import Sky, sky_spans
from astrolog.site_of import home_site
from astrolog.spine import catalog_sky
from conftest import rows
from test_catalog_sky import M31, M42, NOTTE, POLARIS, _casa, _cielo, _minuti, _voce

# a sera, basso a sud-ovest e a ovest: mai a est
SERA = ("sera", 300.0, 0.0)
# culmina a mezzogiorno di dicembre, col Sole
DI_GIORNO = ("di-giorno", 263.0, -10.0)


def _muro(conn, alto):
    punti = [[0.0, alto], [360.0, alto]]
    conn.execute(
        "UPDATE sites SET horizon_window_json = json_object('floor', json(?))",
        (json.dumps(punti),),
    )


def _per_verso(conn, chiave, minima):
    """Minuti per verso calcolati qui: il settore come angolo complesso, non col modulo."""
    casa = home_site(conn)
    assert casa is not None
    oggetti = catalog_sky.objects(conn)
    notte = catalog_sky._night(casa, NOTTE.isoformat(), oggetti)
    k = oggetti.keys.index(chiave)
    alt, az = notte.sky.alt[:, k : k + 1], notte.sky.az[:, k : k + 1]
    buio = sky_spans(notte.bands, Sky.DARK)
    out = []
    for verso in range(8):
        scarto = np.degrees(np.angle(np.exp(1j * np.radians(az - verso * 45.0))))
        margine = np.minimum(alt - minima, 22.5 - np.abs(scarto))
        out.append(int(units.whole_minutes(many.visible_s_many(notte.instants, margine, buio)[0])))
    return out


def test_the_samples_kept_start_at_the_quarter_before_dusk_and_end_at_dawn():
    """Ogni 3 minuti da mezzanotte: dal quarto d'ora prima del tramonto civile al primo
    campione dopo l'alba, campioni sul bordo compresi."""
    zero = dt.datetime(2026, 12, 15, tzinfo=dt.UTC)
    istanti = [zero + dt.timedelta(minutes=3 * i) for i in range(21)]
    al = {m: zero + dt.timedelta(minutes=m) for m in (22, 30, 31, 42, 43, 70)}

    assert catalog_sky._cropped(istanti, [(al[30], al[42])]) == istanti[10:15]
    assert catalog_sky._cropped(istanti, [(al[31], al[43])]) == istanti[10:16]
    assert catalog_sky._cropped(istanti, [(al[22], al[42])]) == istanti[5:15]
    assert catalog_sky._cropped(istanti, [(al[30], al[31]), (al[42], al[43])]) == istanti[10:16]
    assert catalog_sky._cropped(istanti, [(zero - dt.timedelta(hours=1), al[70])]) == istanti
    assert catalog_sky._cropped(istanti, []) == istanti[:2]


def test_each_direction_holds_the_minutes_inside_its_45_degrees(conn):
    _cielo(conn)
    _voce(conn, *SERA)
    catalog_sky.follow(conn, NOTTE)

    for chiave in ("m-42", "m-31", "polaris", "sera"):
        for minima in (10, 30):
            scritti = [_minuti(conn, chiave, verso=v, altezza=minima) for v in range(1, 9)]
            assert scritti == _per_verso(conn, chiave, minima)
    assert _minuti(conn, "sera", verso=6, altezza=10) > 0  # sud-ovest
    assert _minuti(conn, "sera", verso=3, altezza=10) == 0  # est


def test_a_high_horizon_all_round_counts_as_a_higher_minimum(conn):
    """Un muro a 50 gradi tutt'intorno: con la minima a 30 conta come la minima a 50, ogni
    verso, e anche i mesi dell'anno."""
    _cielo(conn)
    catalog_sky.follow(conn, NOTTE)
    anno_senza = catalog_sky.read_part(conn, "year")
    assert anno_senza is not None
    _muro(conn, 50.0)
    config.write(conn, "planner_alt_deg", 50)
    catalog_sky.follow(conn, NOTTE)
    anno_alto = catalog_sky.read_part(conn, "year")
    assert anno_alto is not None
    a_cinquanta = {
        (c, v): _minuti(conn, c, verso=v, altezza=50) for c in ("m-42", "m-31") for v in range(9)
    }

    config.write(conn, "planner_alt_deg", 30)
    catalog_sky.follow(conn, NOTTE)
    for (chiave, verso), minuti in a_cinquanta.items():
        assert _minuti(conn, chiave, verso=verso, altezza=30) == minuti
    anno = catalog_sky.read_part(conn, "year")
    assert anno is not None
    assert np.array_equal(anno.data, anno_alto.data)
    assert np.all(anno.data <= anno_senza.data) and np.any(anno.data < anno_senza.data)


def test_a_horizon_never_gives_more_minutes_than_none(conn):
    _cielo(conn)
    catalog_sky.follow(conn, NOTTE)
    senza = catalog_sky.read_part(conn, "hours")
    _muro(conn, 50.0)
    catalog_sky.follow(conn, NOTTE)
    con = catalog_sky.read_part(conn, "hours")
    assert senza is not None and con is not None

    assert np.all(con.data <= senza.data)
    k = con.keys.index("m-42")
    assert con.data[0, 0, con.grid["altitudes"].index(30), k] < senza.data[0, 0, 6, k]


def test_a_white_night_has_no_hours_no_highest_point_and_no_transit(conn):
    """A 65 gradi nord il 21 giugno il Sole non scende sotto -6: niente da contare."""
    conn.execute(
        "INSERT INTO sites(name, latitude, longitude, timezone, is_default, created_at)"
        " VALUES ('Nord', 65.0, 11.0, 'Europe/Oslo', 1, ?)",
        (now_iso(),),
    )
    _voce(conn, *M42)
    _voce(conn, *POLARIS)
    assert catalog_sky.follow(conn, dt.date(2026, 6, 21))

    ore = catalog_sky.read_part(conn, "hours")
    assert ore is not None
    assert not ore.data.any()
    for riga in rows(conn, "SELECT highest_alt, highest_at, transit_at FROM catalog_tonight"):
        assert (riga["highest_alt"], riga["highest_at"], riga["transit_at"]) == (None, None, None)


def test_a_culmination_by_day_is_none(conn):
    _casa(conn)
    _voce(conn, *DI_GIORNO)
    _voce(conn, *M42)
    catalog_sky.follow(conn, NOTTE)

    per_chiave = {r["key"]: r["transit_at"] for r in rows(conn, "SELECT * FROM catalog_tonight")}
    assert per_chiave["di-giorno"] is None
    assert per_chiave["m-42"] is not None


def test_times_are_written_in_the_sites_zone_and_altitudes_to_a_tenth(conn):
    _cielo(conn)
    catalog_sky.follow(conn, NOTTE)

    m42 = rows(conn, "SELECT * FROM catalog_tonight WHERE key = 'm-42'")[0]
    un_ora = dt.timedelta(hours=1)
    for campo in ("highest_at", "transit_at"):
        assert dt.datetime.fromisoformat(m42[campo]).utcoffset() == un_ora
    for campo in ("highest_alt", "highest_az", "transit_alt"):
        assert m42[campo] == round(m42[campo], 1)
    assert m42["transit_az"] == 180.0
    polaris = rows(conn, "SELECT transit_az FROM catalog_tonight WHERE key = 'polaris'")[0]
    assert polaris["transit_az"] in (0.0, 180.0)

    curva = catalog_sky.read_part(conn, "track")
    finestra = catalog_sky.read_part(conn, "window")
    assert curva is not None and finestra is not None
    for istante in (*curva.grid["instants"], *finestra.grid["instants"]):
        assert dt.datetime.fromisoformat(istante).utcoffset() == un_ora
    k = curva.keys.index("m-42")
    assert curva.data.dtype.kind == "i"
    assert abs(curva.data[:, k].max() / 10 - m42["highest_alt"]) < 1.5


def test_the_moon_is_measured_from_home_at_the_sites_midnight(conn):
    """Un oggetto messo sulla Luna vista da casa a mezzanotte: zero gradi, non quelli dal
    centro della Terra ne' quelli del mezzogiorno."""
    from astrolog.ephemeris import bodies

    _casa(conn)
    mezzanotte = dt.datetime(2026, 12, 20, 23, tzinfo=dt.UTC)
    ra, dec, _ = bodies.astrometric("moon", [mezzanotte], (45.0, 11.0)).radec()  # pyright: ignore[reportAttributeAccessIssue]
    _voce(conn, "sulla-luna", float(ra.hours[0]) * 15, float(dec.degrees[0]))  # pyright: ignore[reportIndexIssue]
    catalog_sky.follow(conn, dt.date(2026, 12, 20))

    riga = rows(conn, "SELECT moon_deg FROM catalog_tonight WHERE key = 'sulla-luna'")[0]
    assert riga["moon_deg"] == 0


def test_nautical_twilight_counts_for_narrow_bands_only(conn):
    """Crepuscolo nautico ammesso: le bande strette contano piu' minuti della larga, ognuna
    come un progetto con quei filtri (planner.md, "Crepuscolo ammesso")."""
    from astrolog.ephemeris.target import Target
    from astrolog.spine.project_sky import Nights, ask_of
    from astrolog.vocab.filters import MoonBand

    _cielo(conn)
    config.write(conn, "planner_twilight", "nautical")
    catalog_sky.follow(conn, NOTTE)

    prefs = config.read(conn)
    casa = home_site(conn)
    assert casa is not None
    notti = Nights(casa, prefs)
    for slug, ra, dec in (M42, M31):
        for banda in MoonBand:
            chiesto = ask_of(Target(ra, dec), frozenset({banda}), prefs)
            atteso = notti.seen(chiesto, NOTTE.isoformat())
            assert _minuti(conn, slug, banda=banda.value) == round(atteso.visible_s / 60)
    # la Polare, mai vicina alla Luna: il nautico aggiunge minuti alle strette, non alla larga
    assert _minuti(conn, "polaris", banda="narrow") > _minuti(conn, "polaris", banda="broad")
    assert _minuti(conn, "polaris", banda="broad") == _minuti(conn, "polaris")


@pytest.mark.parametrize("ultima", ["points", "good"])
def test_a_round_cut_short_is_done_again_by_the_next_one(conn, monkeypatch, ultima):
    """La parte che porta la base si scrive per ultima: un giro interrotto non passa per fatto."""
    _cielo(conn)
    scrivi = catalog_sky._write_part

    def cade(c, parte, valore):
        if parte == ultima:
            raise RuntimeError
        scrivi(c, parte, valore)

    def cade_sui_punti(*_a):
        raise RuntimeError

    with monkeypatch.context() as m:
        m.setattr(catalog_sky, "_write_part", cade)
        if ultima == "points":
            m.setattr(catalog_sky, "_write_points", cade_sui_punti)
        with pytest.raises(RuntimeError):
            catalog_sky.follow(conn, NOTTE)
    assert catalog_sky.follow(conn, NOTTE)
    assert rows(conn, "SELECT 1 FROM catalog_tonight WHERE key = 'm-42'")
    assert catalog_sky.read_part(conn, "good") is not None


def test_the_parts_say_their_night_their_basis_and_their_grid(conn):
    _cielo(conn)
    catalog_sky.follow(conn, NOTTE)
    casa = home_site(conn)
    assert casa is not None
    base = catalog_sky.tonight_basis(conn, casa, NOTTE.isoformat(), config.read(conn))

    ore = catalog_sky.read_part(conn, "hours")
    assert ore is not None
    assert (ore.basis, ore.night) == (base, NOTTE.isoformat())
    assert ore.grid == {
        "bands": list(catalog_sky.BANDS), "sectors": 9, "altitudes": list(range(0, 81, 5)),
    }  # fmt: skip
    assert ore.data.dtype.kind == "i"
    for parte in ("track", "track_az", "window"):
        letta = catalog_sky.read_part(conn, parte)
        assert letta is not None
        assert (letta.basis, letta.night, letta.keys) == (base, NOTTE.isoformat(), ore.keys)
    mesi = {"months": list(range(1, 13))}
    for parte in ("year", "good"):
        letta = catalog_sky.read_part(conn, parte)
        assert letta is not None
        assert (letta.night, letta.keys, letta.grid) == (None, ore.keys, mesi)
        assert letta.data.dtype.kind == "i"
    assert catalog_sky.read_part(conn, "nessuna") is None


def test_the_impostazioni_altitude_sits_between_the_criteri_steps(conn):
    config.write(conn, "planner_alt_deg", 32)
    alte = catalog_sky.altitudes_of(config.read(conn))
    assert alte == [*range(0, 31, 5), 32, *range(35, 81, 5)]


def test_another_night_another_year_and_each_setting_rewrite_their_part(conn):
    _cielo(conn)
    catalog_sky.follow(conn, NOTTE)
    assert not catalog_sky.follow(conn, NOTTE)

    domani = NOTTE + dt.timedelta(days=1)
    assert catalog_sky.follow(conn, domani)
    assert catalog_sky.read_part(conn, "hours").night == domani.isoformat()  # pyright: ignore[reportOptionalMemberAccess]

    # solo stanotte: la Luna per banda, poi il crepuscolo
    for chiave, valore in (("moon_broad_deg", 60), ("moon_above_deg", 10)):
        config.write(conn, chiave, valore)
        assert catalog_sky.follow(conn, domani), chiave

    # solo l'anno: i mesi buoni
    prima = catalog_sky.read_part(conn, "good")
    config.write(conn, "planner_season_pct", 95)
    assert catalog_sky.follow(conn, domani)
    dopo = catalog_sky.read_part(conn, "good")
    assert prima is not None and dopo is not None and dopo.basis != prima.basis

    anno = catalog_sky.read_part(conn, "year")
    assert catalog_sky.follow(conn, dt.date(2027, 1, 2))
    nuovo = catalog_sky.read_part(conn, "year")
    assert anno is not None and nuovo is not None
    assert not np.array_equal(anno.data, nuovo.data)


def test_a_new_catalogue_version_rewrites_tonight(conn):
    _cielo(conn)
    conn.execute(
        "INSERT INTO catalog_version (id, version, entries, loaded_at) VALUES (1, 'a', 3, ?)",
        (now_iso(),),
    )
    catalog_sky.follow(conn, NOTTE)
    assert not catalog_sky.follow(conn, NOTTE)

    conn.execute("UPDATE catalog_version SET version = 'b'")
    assert catalog_sky.follow(conn, NOTTE)


def test_without_a_home_site_follow_says_whether_it_dropped_anything(conn):
    _cielo(conn)
    catalog_sky.follow(conn, NOTTE)
    conn.execute("DELETE FROM catalog_sky WHERE part <> 'hours'")
    conn.execute("DELETE FROM sites")

    assert catalog_sky.follow(conn, NOTTE)  # una parte e tre righe di stanotte
    assert not catalog_sky.follow(conn, NOTTE)

    _casa(conn)
    catalog_sky.follow(conn, NOTTE)
    conn.execute("DELETE FROM catalog_tonight")
    conn.execute("DELETE FROM sites")
    assert catalog_sky.follow(conn, NOTTE)  # solo le parti

    _casa(conn)
    catalog_sky.follow(conn, NOTTE)
    conn.execute("DELETE FROM catalog_sky WHERE part <> 'hours'")
    conn.execute("DELETE FROM catalog_tonight")
    conn.execute("DELETE FROM sites")
    assert catalog_sky.follow(conn, NOTTE)  # una parte sola
