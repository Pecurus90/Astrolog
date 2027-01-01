"""Le liste del Planner (planner.md, "Trova"; tavola v84 Planner:826-906): Migliori di stanotte
coi Criteri, Progetti in corso, Le mie riprese. Le ore sono quelle scritte dal giro del cielo."""

import datetime as dt
import json

import pytest

from astrolog.catalog import load
from astrolog.clock import now_iso
from astrolog.db import config
from astrolog.spine import catalog_sky, planner_list
from astrolog.spine.planner_list import (
    ArchiveChoice,
    CatalogueGroup,
    Criteria,
    Direction,
    Entry,
    ListName,
    Order,
    SkyState,
    TypeGroup,
)

NOTTE = dt.date(2026, 12, 15)

VOCI = [
    {"slug": "m-31", "name": "M 31", "common_name": "Andromeda Galaxy", "ra": 10.68,
     "dec": 41.27, "constellation": "And", "type_code": "GALAXY", "kind": "galaxy",
     "magnitude": 3.44, "magnitude_band": "V", "size_major_arcmin": 190.0,
     "size_minor_arcmin": 60.0, "position_angle_deg": 35.0, "surface_brightness": 13.5,
     "n": [["M", "31"], ["NGC", "224"]]},
    {"slug": "m-42", "name": "M 42", "common_name": "Orion Nebula", "ra": 83.82, "dec": -5.39,
     "constellation": "Ori", "type_code": "HII_REGION", "kind": "emission", "magnitude": 4.0,
     "magnitude_band": "V", "size_major_arcmin": 85.0, "size_minor_arcmin": 60.0,
     "position_angle_deg": 0.0, "n": [["M", "42"], ["NGC", "1976"]]},
    {"slug": "ngc-1499", "name": "NGC 1499", "common_name": "California Nebula", "ra": 60.2,
     "dec": 36.4, "constellation": "Per", "type_code": "EMISSION_NEBULA", "kind": "emission",
     "size_major_arcmin": 160.0, "n": [["NGC", "1499"]]},
    {"slug": "ngc-1501", "name": "NGC 1501", "ra": 61.75, "dec": 60.92, "constellation": "Cam",
     "type_code": "PLANETARY_NEBULA", "kind": "planetary", "magnitude": 11.5,
     "magnitude_band": "V", "size_major_arcmin": 0.9, "n": [["NGC", "1501"]]},
    {"slug": "sh2-155", "name": "Sh2-155", "common_name": "Cave Nebula", "ra": 344.4,
     "dec": 62.6, "constellation": "Cep", "type_code": "EMISSION_NEBULA", "kind": "emission",
     "size_major_arcmin": 50.0, "n": [["Sh2", "155"]]},
    {"slug": "ngc-2070", "name": "NGC 2070", "common_name": "Tarantula Nebula", "ra": 84.68,
     "dec": -69.1, "constellation": "Dor", "type_code": "EMISSION_NEBULA", "kind": "emission",
     "n": [["NGC", "2070"]]},
    {"slug": "m-13", "name": "M 13", "common_name": "Hercules Cluster", "ra": 250.42,
     "dec": 36.46, "constellation": "Her", "type_code": "GLOBULAR_CLUSTER",
     "kind": "star_cluster", "magnitude": 5.8, "magnitude_band": "V", "size_major_arcmin": 20.0,
     "n": [["M", "13"], ["NGC", "6205"]]},
]  # fmt: skip


@pytest.fixture
def cielo(conn, tmp_path):
    file = tmp_path / "catalogo-prova-1.json"
    file.write_text(json.dumps({"version": "prova-1", "objects": VOCI}), encoding="utf-8")
    load.load_catalog(conn, file)
    conn.execute(
        "INSERT INTO sites(name, latitude, longitude, timezone, is_default, created_at)"
        " VALUES ('Casa', 45.0, 11.0, 'Europe/Rome', 1, ?)",
        (now_iso(),),
    )
    catalog_sky.follow(conn, NOTTE)
    return conn


def _criteri(**kw):
    return Criteria(**{"altitude_deg": 30, "duration_min": 60, **kw})


def _migliori(conn, order=Order.HOURS, **kw):
    return planner_list.listing(conn, ListName.BEST, _criteri(**kw), night=NOTTE, order=order)


def _chiavi(found):
    return [r.entry.key for r in found.rows]


def _minuti(conn, chiave, banda="broad", verso=0, altezza=30):
    ore = catalog_sky.read_part(conn, "hours")
    assert ore is not None
    k = ore.keys.index(chiave)
    a = ore.grid["altitudes"].index(altezza)
    return int(ore.data[ore.grid["bands"].index(banda), verso, a, k])


def test_the_hours_of_a_row_are_the_ones_the_sky_round_wrote(cielo):
    """Una lettura non calcola: le ore della riga sono la cella della matrice scritta."""
    found = _migliori(cielo, duration_min=1)
    assert found.state is SkyState.READY
    for r in found.rows:
        assert r.visible_min == _minuti(cielo, r.entry.key)


def test_the_duration_keeps_only_who_stays_long_enough(cielo):
    """Durata minima = ore visibili >= durata (tavola v84 Planner:847)."""
    for durata in (0, 60, 240, 480):
        tenuti = set(_chiavi(_migliori(cielo, duration_min=durata)))
        attesi = {v["slug"] for v in VOCI if _minuti(cielo, v["slug"]) >= durata}
        assert tenuti == attesi
    assert "ngc-2070" not in _chiavi(_migliori(cielo, duration_min=1))  # non sorge mai


def test_chosen_directions_add_their_sectors(cielo):
    """Ogni campione cade in un settore solo: due versi sommano i loro minuti."""
    found = _migliori(cielo, duration_min=1, directions=frozenset({Direction.N, Direction.E}))
    for r in found.rows:
        assert r.visible_min == _minuti(cielo, r.entry.key, verso=1) + _minuti(
            cielo, r.entry.key, verso=3
        )


def test_the_moon_choice_reads_its_band(cielo):
    for banda in catalog_sky.BANDS:
        for r in _migliori(cielo, duration_min=1, moon=banda).rows:
            assert r.visible_min == _minuti(cielo, r.entry.key, banda=banda)


def test_an_altitude_not_written_reads_the_nearest_written(cielo):
    """Impostazioni appena cambiate fuori griglia: righe vecchie, l'altezza scritta piu' vicina."""
    found = _migliori(cielo, duration_min=1, altitude_deg=33)
    assert found.rows and found.altitudes[:3] == [0, 5, 10]
    for r in found.rows:
        assert r.visible_min == _minuti(cielo, r.entry.key, altezza=35)


def test_kinds_are_the_tavolas_six(cielo):
    assert _chiavi(_migliori(cielo, duration_min=1, types=frozenset({TypeGroup.PLANETARY}))) == [
        "ngc-1501"
    ]
    nebulose = set(_chiavi(_migliori(cielo, duration_min=1, types=frozenset({TypeGroup.NEBULAE}))))
    assert nebulose == {"m-42", "ngc-1499", "sh2-155"}
    assert planner_list.type_groups("STAR_CLUSTER") == {TypeGroup.OPEN}
    assert planner_list.type_groups("STAR") == planner_list.type_groups(None) == frozenset()
    assert planner_list.type_groups("TIPO_INVENTATO") == frozenset()


@pytest.mark.parametrize("tipo", [TypeGroup.OPEN, TypeGroup.NEBULAE])
def test_a_cluster_with_its_nebula_is_in_both_kinds(cielo, tipo):
    """#187: M 42 e' `Cl+N` per OpenNGC."""
    cielo.execute("UPDATE catalog_entries SET type_code = 'CLUSTER_NEBULA' WHERE slug = 'm-42'")
    assert "m-42" in _chiavi(_migliori(cielo, duration_min=1, types=frozenset({tipo})))
    assert "m-42" not in _chiavi(
        _migliori(cielo, duration_min=1, types=frozenset({TypeGroup.GLOBULAR}))
    )


def test_a_catalogue_counts_every_designation(cielo):
    """M 31 e' anche NGC 224 (tavola Planner:849, id e alt)."""
    ngc = set(_chiavi(_migliori(cielo, duration_min=1, catalogues=frozenset({CatalogueGroup.NGC}))))
    assert {"m-31", "m-42", "ngc-1499"} <= ngc and "sh2-155" not in ngc
    sh2 = _chiavi(_migliori(cielo, duration_min=1, catalogues=frozenset({CatalogueGroup.SH2})))
    assert sh2 == ["sh2-155"]


def _archivio(conn, slug, frames, secondi, produzioni=1):
    conn.execute(
        "INSERT INTO archive_rows (row_key, catalog_slug, frames, integration_s, untimed)"
        " VALUES (?, ?, ?, ?, 0)",
        (f"o:{slug}", slug, frames, secondi),
    )
    for i in range(produzioni):
        conn.execute(
            "INSERT INTO archive_productions (row_key, optics_id, camera_id, frames, integration_s)"
            " VALUES (?, ?, 1, 1, 1)",
            (f"o:{slug}", i),
        )


def test_archive_choice_never_and_already(cielo):
    _archivio(cielo, "m-42", 100, 36000)
    mai = _chiavi(_migliori(cielo, duration_min=1, archive=ArchiveChoice.NEVER))
    gia = _chiavi(_migliori(cielo, duration_min=1, archive=ArchiveChoice.SHOT))
    assert "m-42" not in mai and gia == ["m-42"]
    assert not _migliori(cielo).archive_empty


def test_an_empty_archive_is_said(cielo):
    assert _migliori(cielo).archive_empty


def _voce(maggiore=None, minore=None, angolo=None):
    return Entry(
        "x",
        "X 1",
        None,
        None,
        None,
        0.0,
        0.0,
        maggiore,
        minore,
        angolo,
        None,
        None,
        frozenset(),
        False,
    )


def test_the_ellipse_fits_at_some_angle():
    """100′ x 20′ non entra dritta in 1,5° x 1°, entra girata (a² + b² <= w² + h²)."""
    assert planner_list.fits(_voce(100, 20, 30), 1.5, 1.0)
    assert not planner_list.fits(_voce(100, 20), 1.5, 1.0)  # senza angolo: maggiore e lato corto
    assert not planner_list.fits(_voce(100, 70, 30), 1.5, 1.0)  # il minore non entra
    assert not planner_list.fits(_voce(110, 50, 30), 1.5, 1.0)  # a² + b² > w² + h²
    assert not planner_list.fits(_voce(), 5, 5)  # senza dimensione il criterio la esclude
    assert planner_list.fits(_voce(60, 60, 0), 1.0, 1.0)  # sul filo, tutti e due i limiti
    assert not planner_list.fits(_voce(150, 30, 0), 1.0, 2.0)  # 2,5² + 0,5² > 1² + 2²


def test_the_best_carry_their_shots_and_need_written_minutes():
    e = _voce(60)
    ripreso = planner_list.Shot(40, 7200, 0, 1)
    cielo = planner_list.TonightSky(SkyState.READY, "2026-12-15", [30], {e.key: 60}, {})
    (riga,) = planner_list._best({e.key: e}, cielo, {e.key: ripreso}, _criteri())
    assert riga.shot == ripreso and riga.visible_min == 60
    vuoto = planner_list.TonightSky(SkyState.READY, "2026-12-15", [30], {}, {})
    assert planner_list._best({e.key: e}, vuoto, {}, _criteri(duration_min=1)) == []


def test_every_field_must_hold_it(cielo):
    """Due setup: deve entrare in tutti e due; M 31 (190′) entra in 3,5° x 2,5°, non in 1,2°."""
    largo = set(_chiavi(_migliori(cielo, duration_min=1, fields=((3.5, 2.5),))))
    entrambi = set(_chiavi(_migliori(cielo, duration_min=1, fields=((3.5, 2.5), (1.2, 0.8)))))
    assert "m-31" in largo and "m-31" not in entrambi
    assert "m-13" in entrambi and "sh2-155" in largo and "sh2-155" not in entrambi


def test_limits_drop_who_lacks_the_number(cielo):
    """Magnitudine o luminosita' superficiale chieste: chi non le ha esce (tavola Planner:852)."""
    assert set(_chiavi(_migliori(cielo, duration_min=1, magnitude_max=5.0))) <= {
        "m-31", "m-42", "m-13"
    }  # fmt: skip
    assert _chiavi(_migliori(cielo, duration_min=1, surface_max=14.0)) == ["m-31"]
    grandi = set(_chiavi(_migliori(cielo, duration_min=1, size_min=80)))
    assert grandi == {"m-31", "m-42", "ngc-1499"}


def test_ra_goes_round_through_zero(cielo):
    tenuti = set(_chiavi(_migliori(cielo, duration_min=1, ra_min=300.0, ra_max=20.0)))
    assert tenuti == {"m-31", "sh2-155"}


def test_constellation(cielo):
    assert _chiavi(_migliori(cielo, duration_min=1, constellation="Per")) == ["ngc-1499"]


def test_hours_order_falls_back_on_the_known_then_the_brighter(cielo):
    righe = _migliori(cielo, duration_min=1).rows
    chiavi = [(-(r.visible_min or 0), not r.entry.known) for r in righe]
    assert chiavi == sorted(chiavi)


@pytest.mark.parametrize("order", list(Order))
def test_every_order_puts_the_missing_last(cielo, order):
    righe = _migliori(cielo, order, duration_min=1).rows
    assert {r.entry.key for r in righe} == {v["slug"] for v in VOCI} - {"ngc-2070"}
    if order is Order.MAGNITUDE:
        mag = [r.entry.magnitude for r in righe]
        noti = [m for m in mag if m is not None]
        assert noti == sorted(noti) and mag[: len(noti)] == noti
    if order is Order.CATALOGUE:
        assert [r.entry.name for r in righe][:2] == ["M 13", "M 31"]


def _progetto(conn, slug, finito=None):
    conn.execute(
        "INSERT INTO projects (catalog_slug, rig_key, created_at, finished_at)"
        " VALUES (?, 'o|c|500.0', ?, ?)",
        (slug, now_iso(), finito),
    )


def test_projects_are_the_running_ones_with_their_hours(cielo):
    _progetto(cielo, "m-42")
    _progetto(cielo, "m-31")
    _progetto(cielo, "ngc-1499", finito=now_iso())
    found = planner_list.listing(cielo, ListName.PROJECTS, _criteri(), night=NOTTE)
    assert set(_chiavi(found)) == {"m-42", "m-31"}
    ore = [r.visible_min for r in found.rows]
    assert ore == sorted(ore, reverse=True)
    assert all(r.project is not None for r in found.rows)


@pytest.mark.parametrize("lista", [ListName.PROJECTS, ListName.SHOTS])
def test_projects_and_shots_count_every_direction(cielo, lista):
    """Versi dei Criteri solo per Migliori: progetti e riprese contano ogni verso (planner.md)."""
    _progetto(cielo, "m-42")
    _archivio(cielo, "m-42", 10, 3600)
    nord = _criteri(directions=frozenset({Direction.N}))
    found = planner_list.listing(cielo, lista, nord, night=NOTTE)
    assert [r.visible_min for r in found.rows] == [_minuti(cielo, "m-42")]
    assert _minuti(cielo, "m-42") > _minuti(cielo, "m-42", verso=1)


def test_shots_are_the_archive_longest_first(cielo):
    _archivio(cielo, "m-42", 100, 3600)
    _archivio(cielo, "m-31", 50, 36000, produzioni=2)
    found = planner_list.listing(cielo, ListName.SHOTS, _criteri(), night=NOTTE)
    assert _chiavi(found) == ["m-31", "m-42"]
    assert found.rows[0].shot == planner_list.Shot(50, 36000.0, 0, 2)


def test_without_home_site_no_sky(conn):
    found = planner_list.listing(conn, ListName.BEST, _criteri(), night=NOTTE)
    assert found.state is SkyState.NO_SITE and found.rows == []


def test_another_night_is_pending(cielo):
    found = planner_list.listing(cielo, ListName.BEST, _criteri(), night=NOTTE + dt.timedelta(1))
    assert found.state is SkyState.PENDING


def test_thresholds_changed_are_stale_but_shown(cielo):
    config.write(cielo, "planner_alt_deg", 45)
    found = _migliori(cielo, duration_min=1)
    assert found.state is SkyState.STALE and found.rows
    config.write(cielo, "planner_alt_deg", 33)  # fuori dalla griglia scritta
    found = planner_list.listing(cielo, ListName.BEST, _criteri(altitude_deg=33), night=NOTTE)
    assert found.state is SkyState.STALE and found.rows
