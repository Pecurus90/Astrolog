"""Le notti per setup di Statistiche (docs/domini/statistiche.md, ADR 0024): ore per oggetto e
filtro, misure allo zenit, cielo con e senza Luna, scritte insieme alle misure delle notti."""

import pytest

from astrolog.measure_list import RigMeasure
from astrolog.pipeline import night_measures, night_rigs
from conftest import LATER
from test_night_measures import _World


@pytest.fixture
def world(conn, tmp_path):
    return _World(conn, tmp_path)


def rig(world, focal: float) -> int:
    return world.conn.execute(
        "INSERT INTO rigs (focal_mm, detected, created_at) VALUES (?, 1, ?)", (focal, LATER)
    ).lastrowid


def shot(world, *, setup=None, seconds: float | None = 300.0, **frame) -> int:
    """Un frame misurato col suo setup e la sua posa."""
    made = world.shot(3.0, **frame)
    world.conn.execute(
        "UPDATE frames SET rig_id = ?, exposure_s = ? WHERE id = ?", (setup, seconds, made)
    )
    return made


def sky(world, frame: int, *, at="2026-10-12T21:30:00.000000+00:00", **said) -> None:
    """Le misure col cielo di un frame, dove si dice; il resto e' una notte buona senza Luna."""
    row = {
        "altitude_deg": 60.0, "airmass": 1.15, "fwhm_arcsec": 2.2, "fwhm_zenith_arcsec": 2.0,
        "moon_altitude_deg": -20.0, "sun_altitude_deg": -40.0, "sqm": 21.0, "bias_adu": 500.0,
        **said,
    }  # fmt: skip
    sqm, bias = row.pop("sqm"), row.pop("bias_adu")
    world.conn.execute(
        "INSERT INTO pipeline_sky (frame_id, solved, mid_utc, azimuth_deg, hour_angle_h,"  # noqa: S608
        f" moon_illumination, computed_at, {', '.join(row)})"
        f" VALUES (?, 1, ?, 10, 1, 0.5, ?, {', '.join('?' * len(row))})",
        (frame, at, LATER, *row.values()),
    )
    world.conn.execute(
        "INSERT INTO pipeline_sqm (frame_id, outcome, catalogue, zero_point_mag,"
        " calibration_stars, sky_adu, colour, bias_adu, sqm, computed_at)"
        " VALUES (?, 'measured', 'd80', 20, 50, 900, 0, ?, ?, ?)",
        (frame, bias, sqm, LATER),
    )


def rows(world, table: str, columns: str) -> list[tuple]:
    night_measures.rebuild(world.conn)
    found = world.conn.execute(f"SELECT {columns} FROM {table} ORDER BY {columns}")  # noqa: S608
    return [tuple(r) for r in found]


def test_a_night_s_hours_are_split_by_setup_object_and_filter(world):
    """Due setup nella stessa notte: due righe, mai una somma sola."""
    one, two, m31, ha = rig(world, 400), rig(world, 800), world.object("M 31"), world.filter("Ha")
    shot(world, setup=one, obj=m31, flt=ha)
    shot(world, setup=one, obj=m31, flt=ha, seconds=600.0)
    shot(world, setup=two, obj=m31, flt=ha, seconds=None)
    shot(world, setup=None)
    assert rows(
        world, "night_rig_shots", "rig_id, object_id, filter_id, frames, integration_s, untimed"
    ) == [
        (None, None, None, 1, 300.0, 0),
        (one, m31, ha, 2, 900.0, 0),
        (two, m31, ha, 1, 0.0, 1),
    ]


def test_every_untimed_frame_is_counted(world):
    for seconds in (None, None, 60.0):
        shot(world, seconds=seconds)
    assert rows(world, "night_rig_shots", "frames, integration_s, untimed") == [(3, 60.0, 2)]


def test_copies_and_frames_set_aside_do_not_count(world):
    """Gli stessi frame della pagina Notti."""
    first = shot(world)
    world.shot(3.0, copy_of=first)
    world.conn.execute("UPDATE frames SET set_aside = 'moved' WHERE id = ?", (shot(world),))
    assert rows(world, "night_rig_shots", "frames") == [(1,)]


def test_each_setup_has_its_own_median_and_quartiles_at_the_zenith(world):
    """Mescolare due strumenti e' l'errore che la pagina esiste per non fare."""
    one, two = rig(world, 400), rig(world, 800)
    for value in (1.0, 2.0, 3.0, 4.0, 5.0):
        sky(world, shot(world, setup=one), fwhm_zenith_arcsec=value)
    sky(world, shot(world, setup=two), fwhm_zenith_arcsec=9.0)
    found = rows(world, "night_rig_measures", "rig_id, key, measured, median, q1, q3")
    assert [r for r in found if r[1] == "fwhm_zenith_arcsec"] == [
        (one, "fwhm_zenith_arcsec", 5, 3.0, 2.0, 4.0),
        (two, "fwhm_zenith_arcsec", 1, 9.0, 9.0, 9.0),
    ]


def test_a_frame_out_of_focus_on_purpose_does_not_say_how_the_setup_sees(world):
    """46.13.7: la stella sfocata conta nelle ore e nel cielo, non nella FWHM del setup."""
    sky(world, shot(world))
    larga = shot(world)
    sky(world, larga, fwhm_zenith_arcsec=12.0, sqm=20.0)
    world.conn.execute(
        "UPDATE frames SET date_obs = '2026-10-12T21:30:00.000' WHERE id = ?", (larga,)
    )
    for id_, sfocata, attesa in (("a", None, 2), ("b", 0, 2), ("c", 1, 1)):
        world.conn.execute(
            "INSERT INTO announced_frames (id, filter_key, exposure_s, start_utc, defocused,"
            " arrived_at) VALUES (?, '', 300, '2026-10-12T21:30:00.000Z', ?, 'x')",
            (id_, sfocata),
        )
        found = dict(rows(world, "night_rig_measures", "key, measured"))
        assert (found["fwhm_zenith_arcsec"], found["sqm_dark"]) == (attesa, 2)


def test_frames_without_airmass_stay_out_and_are_counted(world):
    """Mai dentro col loro valore grezzo: la pagina dice quanti sono."""
    sky(world, shot(world))
    for _ in range(2):
        sky(world, shot(world), airmass=None, fwhm_zenith_arcsec=None)
    found = rows(world, "night_rig_measures", "key, measured, median, no_airmass")
    assert ("fwhm_zenith_arcsec", 1, 2.0, 2) in found


def test_a_night_with_no_airmass_at_all_says_only_how_many(world):
    sky(world, shot(world), airmass=None, fwhm_zenith_arcsec=None)
    found = rows(world, "night_rig_measures", "key, measured, median, no_airmass")
    assert ("fwhm_zenith_arcsec", 0, None, 1) in found


def test_the_sky_is_split_by_the_moon(world):
    """Sotto -5 gradi senza Luna, sopra l'orizzonte con la Luna; in mezzo, nessuna delle due."""
    for moon, sqm in ((-20.0, 21.0), (-5.0, 20.5), (-1.0, 20.4), (0.0, 20.3), (0.5, 19.0)):
        sky(world, shot(world), moon_altitude_deg=moon, sqm=sqm)
    found = rows(world, "night_rig_measures", "key, measured, median, no_airmass")
    assert [r for r in found if r[0].startswith("sqm")] == [
        ("sqm_dark", 1, 21.0, 0),
        ("sqm_moon", 1, 19.0, 0),
    ]


@pytest.mark.parametrize(
    ("moon", "sky_"),
    [
        (-5.1, RigMeasure.SQM_DARK),
        (-5.0, None),
        (0.0, None),
        (0.1, RigMeasure.SQM_MOON),
        (None, None),
    ],
)
def test_the_moon_s_two_limits(moon, sky_):
    row = {
        "sqm": 21.0, "bias_adu": 500.0, "sun_altitude_deg": -18.1, "altitude_deg": 30.1,
        "moon_altitude_deg": moon,
    }  # fmt: skip
    assert night_rigs._sky_of(row) == sky_


@pytest.mark.parametrize(
    "said",
    [
        {"bias_adu": None},
        {"sqm": None},
        {"sun_altitude_deg": -18.0},
        {"altitude_deg": 30.0},
        {"moon_altitude_deg": None, "sun_altitude_deg": None},
    ],
)
def test_the_sky_counts_by_the_site_s_rule(world, said):
    """La regola del Bortle misurato (site_sky.py): bias noto, buio, oggetto non basso."""
    frame = shot(world)
    if "sun_altitude_deg" in said and said["sun_altitude_deg"] is None:
        sky(world, frame)
        world.conn.execute(
            "UPDATE pipeline_sky SET moon_altitude_deg = NULL, sun_altitude_deg = NULL,"
            " moon_illumination = NULL"
        )
    else:
        sky(world, frame, **said)
    keys = [r[0] for r in rows(world, "night_rig_measures", "key")]
    assert not [k for k in keys if k.startswith("sqm")]
    assert rows(world, "night_sky_hours", "hour") == []


def test_the_moonless_sky_is_kept_by_the_hour_of_the_site(world):
    """Le 21:30 UTC del 12 ottobre a Roma sono le 23; la Luna su non entra nella curva."""
    sky(world, shot(world), sqm=21.0)
    sky(world, shot(world), sqm=21.4)
    sky(world, shot(world), at="2026-10-12T23:10:00.000000+00:00", sqm=20.8)
    sky(world, shot(world), sqm=18.0, moon_altitude_deg=40.0)
    assert rows(world, "night_sky_hours", "hour, frames, sqm") == [(1, 1, 20.8), (23, 2, 21.2)]
