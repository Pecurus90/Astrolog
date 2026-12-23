"""Le funzioni dietro le rotte dell'orizzonte e del sito, chiamate dirette: cio' che una riga del
database diventa per la pagina, e un import che si legge, si rifiuta o si scrive.
"""

import asyncio
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from astrolog.api import site_horizon as rotte
from astrolog.api import sites as rotte_siti
from astrolog.db.connect import connect
from astrolog.spine import site_horizon
from test_site_horizon import ESEMPIO, _casa

TABELLA = b"90;10;basso\n180;20;basso\n100;60;alto\n140;50;alto\n170;60;alto\n"


@pytest.fixture
def casa(db_path):
    c = connect(db_path)
    try:
        sito = _casa(c)
        c.commit()
    finally:
        c.close()
    return db_path, sito


def _sito(casa):
    db, sito = casa
    c = connect(db)
    try:
        return rotte_siti.site_out(rotte_siti.site_row(c, sito))
    finally:
        c.close()


def test_a_site_with_both_sources_is_ready_for_the_page(casa):
    db, sito = casa
    rotte._put(db, site_horizon.put, sito, "Casa.hrz", ESEMPIO)
    scritto = rotte._put(db, site_horizon.put_table, sito, "terrazzo.csv", TABELLA)

    assert scritto == _sito(casa)
    assert (scritto.id, scritto.name, scritto.is_default, scritto.nights) == (sito, "Casa", True, 0)
    assert scritto.utc_offset_minutes in (60, 120)
    assert scritto.unknown == ["site_no_elevation", "site_no_sky"]
    assert scritto.bortle is None
    assert scritto.horizon_margin_deg == 2
    oriz = scritto.horizon
    assert oriz is not None and oriz.file is not None and oriz.table is not None
    assert (oriz.file.name, oriz.file.points, oriz.file.imported_day) == ("Casa.hrz", 5, "today")
    assert (oriz.table.name, oriz.table.imported_day) == ("terrazzo.csv", "today")
    assert oriz.file.imported_at <= oriz.table.imported_at
    assert oriz.low_deg is not None and oriz.from_deg is not None
    assert (oriz.low_deg[180], oriz.from_deg[180]) == (30, 32)
    assert oriz.high_deg is not None and oriz.to_deg is not None
    assert (oriz.high_deg[140], oriz.to_deg[140], oriz.to_deg[0]) == (50, 48, None)


def test_a_point_says_its_place_and_whether_it_can_go(casa):
    db, sito = casa
    tabella = rotte._put(db, site_horizon.put_table, sito, "t.csv", TABELLA).horizon.table
    assert [(p.azimuth_deg, p.altitude_deg, p.edge, p.removable) for p in tabella.points] == [
        (90, 10, "low", False), (100, 60, "high", True), (140, 50, "high", True),
        (170, 60, "high", True), (180, 20, "low", False),
    ]  # fmt: skip


def test_one_source_leaves_the_other_empty(casa):
    db, sito = casa
    assert _sito(casa).horizon is None
    solo_file = rotte._put(db, site_horizon.put, sito, "Casa.hrz", ESEMPIO).horizon
    assert solo_file.table is None and solo_file.file.name == "Casa.hrz"


def test_the_class_of_the_sky_and_the_empty_fields_are_said(casa):
    db, sito = casa
    c = connect(db)
    c.execute(
        "UPDATE sites SET timezone = NULL, sky_sqm = 21.5, sky_source = 'measured',"
        " elevation_m = 0, elevation_source = 'declared', is_default = 0"
    )
    c.commit()
    c.close()
    scritto = _sito(casa)
    assert scritto.bortle == 4
    assert scritto.unknown == ["site_no_timezone"]
    assert scritto.utc_offset_minutes is None
    assert scritto.is_default is False


def _rifiuto(gesto):
    with pytest.raises(HTTPException) as detto:
        gesto()
    return detto.value.status_code, detto.value.detail


def test_a_site_that_is_not_there_is_said(casa):
    db, _ = casa
    atteso = (404, {"code": "site_not_found"})
    assert _rifiuto(lambda: _sito((db, 999))) == atteso
    assert _rifiuto(lambda: rotte._put(db, site_horizon.put, 999, "a.hrz", ESEMPIO)) == atteso


def test_a_file_that_does_not_read_writes_nothing(casa):
    db, sito = casa
    for scrivi in (site_horizon.put, site_horizon.put_table):
        detto = _rifiuto(lambda s=scrivi: rotte._put(db, s, sito, "a", b"niente"))
        assert detto == (422, {"code": "horizon_unreadable"})
    assert _sito(casa).horizon is None


def test_the_refusals_of_a_point_have_their_codes():
    no = rotte._no_point()
    assert (no.status_code, no.detail) == (404, {"code": "horizon_point_not_found"})
    ultimi = rotte._last_points()
    assert (ultimi.status_code, ultimi.detail) == (409, {"code": "horizon_last_points"})


def _richiesta(db, *pezzi):
    async def stream():
        for p in pezzi:
            yield p

    stato = SimpleNamespace(db_path=db)
    return SimpleNamespace(stream=stream, app=SimpleNamespace(state=stato))


def _importa(casa, *pezzi):
    db, sito = casa
    richiesta = _richiesta(db, *pezzi)
    return asyncio.run(rotte._import(site_horizon.put, sito, richiesta, "Casa.hrz"))  # pyright: ignore[reportArgumentType]


def test_a_body_in_pieces_is_one_file(casa):
    file = _importa(casa, ESEMPIO[:20], ESEMPIO[20:]).horizon.file
    assert (file.name, file.points) == ("Casa.hrz", 5)


def test_the_cap_counts_every_piece_and_is_inside_the_limit(casa):
    riga = b"# " + b"x" * (site_horizon.MAX_BYTES - len(ESEMPIO) - 3) + b"\n"
    assert len(riga) + len(ESEMPIO) == site_horizon.MAX_BYTES
    assert _importa(casa, riga, ESEMPIO).horizon.file.points == 5
    assert _rifiuto(lambda: _importa(casa, riga, ESEMPIO, b"\n")) == (413, {"code": "too_large"})
