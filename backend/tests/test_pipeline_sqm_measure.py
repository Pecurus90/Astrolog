"""Stadio sqm: la luminosita' del cielo di un frame risolto, col catalogo accanto ad ASTAP e il
bias della camera a quell'offset (ADR 0022 punto 8, ADR 0021)."""

from typing import Any

import pytest

from astrolog.pipeline import sqm_measure
from astrolog.pipeline.measure import measure_root
from astrolog.pipeline.run import without_brightness
from astrolog.pipeline.sky_measure import follow_sites, sky_root
from astrolog.pipeline.solve import forget
from astrolog.pipeline.sqm import sky_brightness
from astrolog.pipeline.sqm_measure import declare_bias, sqm_root
from astrolog.spine import declarations, gear_create
from conftest import LATER
from group_bench import luogo
from test_pipeline_measure import _light, _scanned
from test_pipeline_sqm import WCS, ZERO_POINT, sky_field

# RA 100, Dec 20 dal sito della scheda a meta' gennaio, verso mezzanotte: alto
_CARDS = (
    "DATE-OBS= '2025-01-15T23:00:00.000'", "EXPTIME =                120.0",
    "SITELAT =               45.494", "SITELONG=              11.5218",
    "INSTRUME= 'ZWO ASI2600MM Pro'", "OFFSET  =                   50",
)  # fmt: skip


def _shot(conn, tmp_path, *cards: str, sky: bool = True) -> int:
    catalogue = tmp_path / "astap"
    catalogue.mkdir(exist_ok=True)
    _light(tmp_path / "nas" / "a.fits", sky_field(catalogue), *cards)
    root = _scanned(conn, tmp_path / "nas")
    measure_root(conn, root, LATER)
    (frame_id,) = conn.execute("SELECT frame_id FROM pipeline_measures").fetchone()
    conn.execute(
        "INSERT INTO pipeline_solutions (frame_id, outcome, ra_deg, dec_deg, scale_arcsec_px,"
        " cd1_1, cd1_2, cd2_1, cd2_2, crpix1, crpix2, tried_at)"
        " VALUES (?, 'solved', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (frame_id, WCS.ra_deg, WCS.dec_deg, WCS.scale_arcsec, *WCS.cd, *WCS.crpix, LATER),
    )
    if sky:
        sky_root(conn, root, LATER)
    return root


def _row(conn) -> Any:
    row = conn.execute("SELECT * FROM pipeline_sqm").fetchone()
    return None if row is None else dict(row)


def _airmass(conn) -> float:
    return conn.execute("SELECT airmass FROM pipeline_sky").fetchone()[0]


def test_a_mono_l_shot_gets_its_sky_brightness_without_bias(conn, tmp_path):
    root = _shot(conn, tmp_path, *_CARDS, "FILTER  = 'L'")
    assert sqm_root(conn, root, LATER, tmp_path / "astap").written == 1
    row = _row(conn)
    assert row is not None
    assert (row["outcome"], row["catalogue"], row["colour"]) == ("measured", "d80", 0)
    assert row["zero_point_mag"] == pytest.approx(ZERO_POINT, abs=0.01)
    assert row["sky_adu"] == pytest.approx(1000, abs=2)
    assert row["bias_adu"] is None
    expected = sky_brightness(row["zero_point_mag"], row["sky_adu"], 0.0, 2.0, _airmass(conn))
    assert row["sqm"] == pytest.approx(expected)
    assert row["computed_at"] == LATER


def test_a_bias_declared_before_is_taken_off(conn, tmp_path):
    root = _shot(conn, tmp_path, *_CARDS, "FILTER  = 'L'")
    declare_bias(conn, "ZWO ASI2600MM Pro", 50, 500.0, LATER)
    sqm_root(conn, root, LATER, tmp_path / "astap")
    row = _row(conn)
    assert row is not None and row["bias_adu"] == 500.0
    expected = sky_brightness(row["zero_point_mag"], row["sky_adu"], 500.0, 2.0, _airmass(conn))
    assert row["sqm"] == pytest.approx(expected)


def test_a_bias_declared_after_rewrites_the_shots_of_that_camera_and_offset(conn, tmp_path):
    root = _shot(conn, tmp_path, *_CARDS, "FILTER  = 'L'")
    sqm_root(conn, root, LATER, tmp_path / "astap")
    before = _row(conn)
    declare_bias(conn, "ZWO ASI2600MM Pro", 30, 500.0, LATER)  # altro offset: niente
    assert _row(conn) == before
    declare_bias(conn, "ZWO ASI2600MM Pro", 50, 500.0, LATER)
    after = _row(conn)
    assert after is not None and before is not None
    assert after["bias_adu"] == 500.0 and after["sqm"] > before["sqm"]


def test_a_bias_declared_writes_the_measures_of_the_nights_again(conn, monkeypatch):
    """Its shots' sky brightness changed: the nights' medians with it (night_measures.py)."""
    rebuilt = []
    monkeypatch.setattr(sqm_measure.night_measures, "rebuild", rebuilt.append)
    declare_bias(conn, "ZWO ASI2600MM Pro", 50, 500.0, LATER)
    assert rebuilt == [conn]


def test_a_bias_over_the_sky_leaves_no_brightness(conn, tmp_path):
    root = _shot(conn, tmp_path, *_CARDS, "FILTER  = 'L'")
    declare_bias(conn, "ZWO ASI2600MM Pro", 50, 5000.0, LATER)
    sqm_root(conn, root, LATER, tmp_path / "astap")
    row = _row(conn)
    assert row is not None and row["outcome"] == "measured" and row["sqm"] is None


def test_a_colour_shot_needs_the_bias(conn, tmp_path):
    root = _shot(conn, tmp_path, *_CARDS, "BAYERPAT= 'RGGB'")
    sqm_root(conn, root, LATER, tmp_path / "astap")
    row = _row(conn)
    assert row is not None
    assert (row["outcome"], row["colour"], row["sqm"]) == ("measured", 1, None)
    declare_bias(conn, "ZWO ASI2600MM Pro", 50, 100.0, LATER)
    row = _row(conn)
    assert row is not None and row["sqm"] is not None


@pytest.mark.parametrize("filter_card", ["FILTER  = 'R'", "FILTER  = 'Ha'", None])
def test_a_mono_shot_counts_only_with_the_l_filter(conn, tmp_path, filter_card):
    """ADR 0022 punto 8: mono solo col filtro L; senza filtro scritto non si sa cosa c'era."""
    cards = _CARDS if filter_card is None else (*_CARDS, filter_card)
    root = _shot(conn, tmp_path, *cards)
    assert sqm_root(conn, root, LATER, tmp_path / "astap").written == 0
    assert _row(conn) is None


def test_a_colour_shot_behind_a_narrow_filter_does_not_count(conn, tmp_path):
    root = _shot(conn, tmp_path, *_CARDS, "BAYERPAT= 'RGGB'", "FILTER  = 'Ha'")
    assert sqm_root(conn, root, LATER, tmp_path / "astap").written == 0


def test_your_own_l_filter_counts(conn, tmp_path):
    root = _shot(conn, tmp_path, *_CARDS, "FILTER  = 'Lum Astronomik'")
    gear_create.filter_declared(conn, "Astronomik L-3", [{"band": "L"}], LATER)
    declarations.learn(conn, "filter", "Lum Astronomik", "Astronomik L-3", LATER)
    assert sqm_root(conn, root, LATER, tmp_path / "astap").written == 1


def test_without_a_catalogue_shots_wait(conn, tmp_path):
    root = _shot(conn, tmp_path, *_CARDS, "FILTER  = 'L'")
    assert sqm_root(conn, root, LATER, None).written == 0
    assert sqm_root(conn, root, LATER, tmp_path / "empty").written == 0
    assert _row(conn) is None
    assert sqm_root(conn, root, LATER, tmp_path / "astap").written == 1


def test_a_shot_without_altitude_is_said_without_reading_it(conn, tmp_path):
    root = _shot(conn, tmp_path, "FILTER  = 'L'", "INSTRUME= 'ZWO ASI2600MM Pro'")
    sqm_root(conn, root, LATER, tmp_path / "astap")
    row = _row(conn)
    assert row is not None
    assert (row["outcome"], row["zero_point_mag"], row["file_id"]) == ("no_altitude", None, None)


# La scheda di un ASIAIR: nessun posto.
_SENZA_SITO = tuple(c for c in _CARDS if not c.startswith("SITEL"))
CASA = ("Casa", 45.494, 11.5218, "Europe/Rome")
LONTANO = ("Lontano", 40.0, 20.0, "Europe/Athens")


def _cielo(conn) -> dict:
    return dict(conn.execute("SELECT * FROM pipeline_sky").fetchone())


def _in_notte(conn, sito_id) -> None:
    conn.execute(
        "INSERT INTO nights(id, site_id, night_date, created_at) VALUES (7, ?, '2025-01-15', 'x')",
        (sito_id,),
    )
    conn.execute("UPDATE frames SET night_id = 7")


def test_a_shot_that_does_not_say_where_is_taken_from_home(conn, tmp_path):
    """46.13.5: come con le coordinate di casa nella scheda."""
    luogo(conn, CASA)
    root = _shot(conn, tmp_path, *_SENZA_SITO, "FILTER  = 'L'")
    sqm_root(conn, root, LATER, tmp_path / "astap")
    senza, luce = _cielo(conn), _row(conn)
    assert (senza["site_lat_deg"], senza["site_lon_deg"]) == CASA[1:3]
    for tabella in ("pipeline_sqm", "pipeline_sky"):
        conn.execute(f"DELETE FROM {tabella}")  # noqa: S608
    conn.execute("UPDATE pipeline_cards SET site_lat_deg = ?, site_lon_deg = ?", CASA[1:3])
    sky_root(conn, root, LATER)
    sqm_root(conn, root, LATER, tmp_path / "astap")
    assert _cielo(conn) == senza
    assert luce is not None and _row(conn)["sqm"] == luce["sqm"]


def test_its_night_s_site_wins_over_home_and_its_card_over_both(conn, tmp_path):
    luogo(conn, CASA)
    lontano = luogo(conn, LONTANO, casa=False)
    root = _shot(conn, tmp_path, *_SENZA_SITO, "FILTER  = 'L'")
    sqm_root(conn, root, LATER, tmp_path / "astap")
    casa, prima = _cielo(conn), _row(conn)
    assert follow_sites(conn, LATER) == 0
    _in_notte(conn, lontano)
    assert follow_sites(conn, "poi") == 1
    dopo = _cielo(conn)
    assert (dopo["site_lat_deg"], dopo["site_lon_deg"]) == LONTANO[1:3]
    assert dopo["computed_at"] == "poi" and abs(dopo["altitude_deg"] - casa["altitude_deg"]) > 0.5
    assert dopo["moon_altitude_deg"] != casa["moon_altitude_deg"]
    riga = _row(conn)
    atteso = sky_brightness(riga["zero_point_mag"], riga["sky_adu"], 0.0, 2.0, dopo["airmass"])
    assert riga["sqm"] == pytest.approx(atteso) and riga["sqm"] != prima["sqm"]
    assert riga["zero_point_mag"] == prima["zero_point_mag"]  # nessun pixel riletto
    assert follow_sites(conn, LATER) == 0
    conn.execute("UPDATE pipeline_cards SET site_lat_deg = 1, site_lon_deg = 2")
    assert follow_sites(conn, LATER) == 0  # chi dice dove non segue nessuno


def test_a_moved_home_moves_the_shots_that_lean_on_it(conn, tmp_path):
    luogo(conn, CASA)
    root = _shot(conn, tmp_path, *_SENZA_SITO, "BAYERPAT= 'RGGB'")
    declare_bias(conn, "ZWO ASI2600MM Pro", 50, 100.0, LATER)
    sqm_root(conn, root, LATER, tmp_path / "astap")
    prima = _row(conn)
    conn.execute("UPDATE sites SET longitude = 12.5")
    assert follow_sites(conn, LATER) == 1
    dopo = _row(conn)
    assert dopo["bias_adu"] == 100.0 and dopo["sqm"] != prima["sqm"] is not None


def test_a_home_written_later_gives_the_altitude_and_the_brightness_waits_its_round(conn, tmp_path):
    root = _shot(conn, tmp_path, *_SENZA_SITO, "FILTER  = 'L'")
    sqm_root(conn, root, LATER, tmp_path / "astap")
    assert _cielo(conn)["altitude_deg"] is None and _row(conn)["outcome"] == "no_altitude"
    assert without_brightness(conn) == []
    luogo(conn, CASA)
    assert follow_sites(conn, LATER) == 1
    assert _cielo(conn)["altitude_deg"] is not None and _row(conn) is None
    assert without_brightness(conn) == [root]
    sqm_root(conn, root, LATER, tmp_path / "astap")
    assert _row(conn)["outcome"] == "measured" and without_brightness(conn) == []
    conn.execute("UPDATE sites SET latitude = -80")  # di la' il campo non sorge
    assert follow_sites(conn, LATER) == 1
    assert _cielo(conn)["airmass"] is None and _row(conn) is None


def test_skies_half_written_are_taken_back(conn, tmp_path, monkeypatch):
    luogo(conn, CASA)
    _shot(conn, tmp_path, *_SENZA_SITO, "FILTER  = 'L'")
    prima = _cielo(conn)
    conn.execute("UPDATE sites SET longitude = 12.5")

    def rotto(*_):
        raise RuntimeError("rotto")

    monkeypatch.setattr(sqm_measure, "follow_altitude", rotto)
    with pytest.raises(RuntimeError):
        follow_sites(conn, LATER)
    assert _cielo(conn) == prima


def test_a_shot_waits_for_its_sky_row(conn, tmp_path):
    root = _shot(conn, tmp_path, *_CARDS, "FILTER  = 'L'", sky=False)
    assert sqm_root(conn, root, LATER, tmp_path / "astap").written == 0


def test_a_forgotten_solution_takes_the_sky_brightness_with_it(conn, tmp_path):
    root = _shot(conn, tmp_path, *_CARDS, "FILTER  = 'L'")
    sqm_root(conn, root, LATER, tmp_path / "astap")
    (frame_id,) = conn.execute("SELECT frame_id FROM pipeline_sqm").fetchone()
    forget(conn, frame_id)
    assert _row(conn) is None


def test_a_shot_is_measured_once(conn, tmp_path):
    root = _shot(conn, tmp_path, *_CARDS, "FILTER  = 'L'")
    sqm_root(conn, root, LATER, tmp_path / "astap")
    assert sqm_root(conn, root, LATER, tmp_path / "astap").written == 0


def test_a_bias_is_one_per_camera_and_offset(conn):
    declare_bias(conn, "ZWO ASI2600MM Pro", None, 500.0, LATER)
    declare_bias(conn, "ZWO ASI2600MM Pro", None, 510.0, LATER)
    rows = conn.execute("SELECT offset, bias_adu FROM pipeline_camera_bias").fetchall()
    assert [tuple(r) for r in rows] == [(None, 510.0)]
