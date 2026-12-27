"""Cosa c'e' qui, le due rotte (carta.md): gli oggetti di una vista del cielo, coi filtri della
pagina, e tutto cio' che sta sotto un punto."""

import json
from dataclasses import replace

import pytest
from fastapi.testclient import TestClient

from astrolog.api.app import create_app
from astrolog.api.sky_objects import SkyQuery
from astrolog.catalog import load
from astrolog.catalog.sky_labels import SkyGroup
from astrolog.clock import now_iso
from astrolog.db import config
from astrolog.db.connect import connect
from astrolog.site_of import home_tonight
from astrolog.spine import catalog_sky, sky_objects
from astrolog.spine.planner_list import SkyState, TonightSky
from astrolog.spine.sky_objects import Field, SkyObject, least_mosaic

VIEW, AT = "/api/v1/sky/objects", "/api/v1/sky/objects/at"
ADESSO = "2026-12-09T15:00:00.000Z"  # new Moon: the Moon rule takes nobody away
TUTTI = [str(g) for g in SkyGroup]


def _voce(slug, sigla, ra, dec, tipo="EMISSION_NEBULA", **altro):
    return {"slug": slug, "name": " ".join(sigla), "ra": ra, "dec": dec, "constellation": "Ori",
            "type_code": tipo, "n": [list(sigla)], **altro}  # fmt: skip


VOCI = [
    _voce("m-42", ("M", "42"), 83.82, -5.39, "HII_REGION", common_name="Orion Nebula",
          magnitude=4.0, magnitude_band="V", size_major_arcmin=90.0, size_minor_arcmin=60.0,
          position_angle_deg=0.0),
    _voce("m-43", ("M", "43"), 83.88, -5.27, magnitude=9.0, magnitude_band="V",
          size_major_arcmin=20.0, size_minor_arcmin=15.0),
    _voce("ngc-1977", ("NGC", "1977"), 83.85, -4.85, size_major_arcmin=20.0),
    # Barnard's Loop, 20 degrees wide: its centre is out of a view on M 42
    _voce("sh2-276", ("Sh2", "276"), 87.0, 1.0, size_major_arcmin=1200.0),
    _voce("wr-1", ("WR", "1"), 83.0, -5.0, "NOVA_WR"),
    # never rises at 45 north
    _voce("ngc-2070", ("NGC", "2070"), 84.68, -69.1, size_major_arcmin=30.0),
    # a thin one, its axis 45 degrees toward East
    _voce("ngc-1", ("NGC", "1"), 200.0, 0.0, "GALAXY", size_major_arcmin=120.0,
          size_minor_arcmin=12.0, position_angle_deg=45.0),
]  # fmt: skip


@pytest.fixture
def app(db_path, tmp_path, monkeypatch):
    monkeypatch.setattr("astrolog.site_of.now_iso", lambda: ADESSO)
    file = tmp_path / "catalogo-prova-1.json"
    file.write_text(json.dumps({"version": "prova-1", "objects": VOCI}), encoding="utf-8")
    conn = connect(db_path)
    load.load_catalog(conn, file)
    conn.commit()
    yield conn
    conn.close()


def _casa(conn):
    conn.execute(
        "INSERT INTO sites(name, latitude, longitude, timezone, is_default, created_at)"
        " VALUES ('Casa', 45.0, 11.0, 'Europe/Rome', 1, ?)",
        (now_iso(),),
    )
    catalog_sky.follow(conn, home_tonight(conn))
    conn.commit()


def _ripreso(conn, slug):
    conn.execute(
        "INSERT INTO archive_rows (row_key, catalog_slug, frames, integration_s, untimed)"
        " VALUES (?, ?, 40, 7200, 0)",
        (f"o:{slug}", slug),
    )
    conn.commit()


@pytest.fixture
def client(app, db_path):
    with TestClient(create_app(db_path), base_url="http://localhost") as c:
        yield c


def _vista(client, ra=83.82, dec=-5.39, raggio=2.0, posto=0.0, **altro):
    q = {"ra_deg": ra, "dec_deg": dec, "radius_deg": raggio, "spacing_deg": posto, "group": TUTTI}
    r = client.get(VIEW, params={**q, **altro})
    assert r.status_code == 200, r.text
    return r.json()


def _qui(client, ra, dec, tolleranza=0.05, **altro):
    q = {"ra_deg": ra, "dec_deg": dec, "tolerance_deg": tolleranza, "group": TUTTI}
    r = client.get(AT, params={**q, **altro})
    assert r.status_code == 200, r.text
    return r.json()["objects"]


def _chiavi(righe):
    return [r["key"] for r in righe]


def test_an_object_as_it_is_drawn(client):
    m42 = next(o for o in _vista(client)["objects"] if o["key"] == "m-42")
    assert m42 == {
        "key": "m-42", "label": "M 42", "group": "messier", "ra_deg": 83.82, "dec_deg": -5.39,
        "size_major_arcmin": 90.0, "size_minor_arcmin": 60.0, "angle_deg": 0.0,
        "good_tonight": None, "mosaic": None,
    }  # fmt: skip


def test_coming_closer_only_adds(client):
    """Da lontano M 43 non ha posto accanto a M 42; da vicino si'."""
    lontano = set(_chiavi(_vista(client, posto=1.0)["objects"]))
    vicino = set(_chiavi(_vista(client, posto=0.1)["objects"]))
    assert "m-42" in lontano and "m-43" not in lontano
    assert vicino == lontano | {"m-43"}


def test_the_first_of_each_group_is_in_front(client):
    assert _chiavi(_vista(client)["objects"])[-1] == "m-43"


def test_a_huge_object_enters_with_its_centre_outside(client):
    """L'Anello di Barnard e' largo 20 gradi: il centro e' a 7 da M 42, il bordo passa di qui."""
    assert "sh2-276" in _chiavi(_vista(client)["objects"])
    assert "sh2-276" not in _chiavi(_vista(client, ra=110.0, dec=-5.39)["objects"])
    assert "m-42" not in _chiavi(_vista(client, ra=87.0, dec=-5.39)["objects"])


def test_a_group_put_out_is_not_there(client):
    assert _chiavi(_vista(client, group=["ngc"])["objects"]) == ["ngc-1977"]
    assert _vista(client, group=[])["objects"] == []
    assert _chiavi(_qui(client, 83.82, -5.39, group=["sharpless"])) == ["sh2-276"]


def test_never_shot_takes_away_the_archives(app, client):
    assert _vista(client)["archive_empty"] is True
    _ripreso(app, "m-42")
    tutti = _vista(client)
    assert tutti["archive_empty"] is False and "m-42" in _chiavi(tutti["objects"])
    assert "m-42" not in _chiavi(_vista(client, never=True)["objects"])
    assert "m-42" not in _chiavi(_qui(client, 83.82, -5.39, never=True))


def test_good_tonight_is_the_lists_rule(app, client):
    _casa(app)
    detto = {o["key"]: o["good_tonight"] for o in _vista(client)["objects"]}
    assert detto["m-42"] is True
    sud = _vista(client, ra=84.68, dec=-69.1)
    assert sud["state"] == "ready"
    assert {o["key"]: o["good_tonight"] for o in sud["objects"]} == {"ngc-2070": False}
    migliori = client.get("/api/v1/planner/list", params={"limit": 50}).json()["rows"]
    assert {k for k, v in detto.items() if v} <= set(_chiavi(migliori))


def test_without_a_home_nobody_says_good_or_bad(client):
    v = _vista(client)
    assert v["state"] == "no_site" and {o["good_tonight"] for o in v["objects"]} == {None}


def test_the_small_ones_go_the_large_ones_stay_with_their_panels(app, client):
    """Campo 4 x 3 gradi: il 10% del lato corto e' 18'. Chi non ha una dimensione resta."""
    campo = {"width_deg": 4.0, "height_deg": 3.0}
    config.write(app, "planner_small_pct", 12)  # 21,6'
    app.commit()
    tutti = _vista(client, **campo)["objects"]
    assert {"m-43", "ngc-1977"} <= set(_chiavi(tutti))
    resta = {o["key"]: o["mosaic"] for o in _vista(client, **campo, fits=True)["objects"]}
    assert set(resta) == {"m-42", "sh2-276", "wr-1"}
    assert resta["m-42"] == {"cols": 1, "rows": 1} and resta["wr-1"] is None
    assert resta["sh2-276"] is None  # 20 gradi: oltre 6 x 6 pannelli sul lato di 3
    config.write(app, "planner_small_pct", 10)
    app.commit()
    assert "m-43" in _chiavi(_vista(client, **campo, fits=True)["objects"])


def test_fits_without_a_field_keeps_everything(client):
    assert _vista(client, fits=True)["objects"] == _vista(client)["objects"]
    assert _vista(client, fits=True, width_deg=4)["objects"] == _vista(client)["objects"]


@pytest.mark.parametrize(("lati", "campo"), [
    ({"width_deg": 4, "height_deg": 3}, Field(4, 3)),
    ({"width_deg": 4}, None),
    ({"height_deg": 3}, None),
    ({}, None),
])  # fmt: skip
def test_a_field_needs_both_its_sides(lati, campo):
    w = SkyQuery(ra_deg=0, dec_deg=0, group=[SkyGroup.IC], never=True, **lati).wanted()
    assert (w.field, w.groups, w.never_shot, w.fits_field) == (campo, {SkyGroup.IC}, True, False)


def test_the_panels_are_columns_by_rows(client):
    """NGC 1, 2 gradi sottile, su pannelli di 1,2 x 0,3: due colonne, una riga."""
    (o,) = _vista(client, ra=200, dec=0, width_deg=1.2, height_deg=0.3)["objects"]
    assert o["mosaic"] == {"cols": 2, "rows": 1}


def _forma(maggiore, minore=None, angolo=None):
    return SkyObject("x", "x", SkyGroup.NGC, 0, 0, 0, maggiore, minore, angolo)


@pytest.mark.parametrize(
    ("oggetto", "griglia"),
    [
        (_forma(60), (1, 1)),
        (_forma(100), (1, 2)),  # a circle of 1.67 degrees: 2 x 1 leaves the short side at 1
        (_forma(200, 30, 10), (2, 1)),
        (_forma(150, 6, 10), (1, 2)),  # across either pair of panels: the first pair
        (_forma(3000), None),
        (_forma(None), None),
    ],
)
def test_the_fewest_panels(oggetto, griglia):
    assert least_mosaic(oggetto, Field(2.0, 1.0)) == griglia


@pytest.mark.parametrize(("gradi", "griglia"), [(4.5, (6, 6)), (5.3, None)])
def test_the_largest_mosaic_is_six_by_six(gradi, griglia):
    """Pannelli di 1 grado al 20%: sei ne coprono 5, cinque 4,2."""
    assert least_mosaic(_forma(gradi * 60), Field(1.0, 1.0)) == griglia


@pytest.mark.parametrize(("lato", "resta"), [(15.0, True), (15.1, False)])
def test_the_small_threshold_to_the_hair(client, lato, resta):
    """M 42 e' larga 1,5 gradi: il 10% di 15 la tiene, quello di 15,1 no; anche sotto il dito."""
    campo = {"width_deg": 20.0, "height_deg": lato, "fits": True}
    assert ("m-42" in _chiavi(_vista(client, **campo)["objects"])) is resta
    assert ("m-42" in _chiavi(_qui(client, 83.82, -5.39, **campo))) is resta


@pytest.mark.parametrize(("minuti", "buono"), [({"x": 30}, True), ({"x": 29}, False), ({}, False)])
def test_good_is_the_minutes_asked_and_none_written_is_none(conn, minuti, buono):
    cielo = TonightSky(SkyState.READY, "2026-12-09", [30], minuti, {})
    w = sky_objects.Wanted(frozenset(SkyGroup))
    prefs = replace(config.read(conn), planner_min_min=30)
    assert sky_objects._seen(_forma(60), w, cielo, prefs).good_tonight is buono
    prefs = replace(prefs, planner_min_min=1)
    assert sky_objects._seen(_forma(60), w, cielo, prefs).good_tonight is bool(minuti)


@pytest.mark.parametrize("oggetto", [_forma(None), _forma(60, 0, 10)])
def test_no_size_or_no_width_holds_nothing(oggetto):
    assert sky_objects._holds(oggetto, 0, 0) is False


def test_under_a_point_the_largest_first_and_the_hidden_ones_too(client):
    righe = _qui(client, 83.88, -5.27)
    assert _chiavi(righe) == ["sh2-276", "m-42", "m-43"]
    r = righe[1]["row"]
    assert (r["name"], r["common_name"], r["type_code"]) == ("M 42", "Orion Nebula", "HII_REGION")


def test_under_a_point_the_ellipse_counts_with_its_angle(client):
    """NGC 1, 120' x 12' a 45 gradi da nord verso est: est e' a RA maggiore."""
    assert _chiavi(_qui(client, 200.6, 0.6)) == ["ngc-1"]
    assert _chiavi(_qui(client, 199.4, 0.6)) == []
    assert _chiavi(_qui(client, 200.8, 0.8)) == []
    assert _chiavi(_qui(client, 200.73, 0.73)) == []  # just past the tip, 1.03 of 1 degree


def test_at_equal_size_the_one_with_more_room_goes_first(client):
    """NGC 1977 e M 43, 20' tutte e due: M 43 sta a ridosso di M 42."""
    righe = _chiavi(_qui(client, 83.86, -5.06, tolleranza=0.3, group=["messier", "ngc"]))
    assert [k for k in righe if k != "m-42"] == ["ngc-1977", "m-43"]


def test_under_a_point_tonight_is_there_too(app, client):
    _casa(app)
    m42 = next(r for r in _qui(client, 83.82, -5.39) if r["key"] == "m-42")
    assert m42["good_tonight"] is True and m42["row"]["highest_alt"] > 30


def test_an_object_without_a_size_answers_near_its_centre(client):
    assert "wr-1" in _chiavi(_qui(client, 83.04, -5.0))
    assert "wr-1" not in _chiavi(_qui(client, 83.1, -5.0))


def test_a_shot_object_says_its_hours(app, client):
    _ripreso(app, "m-42")
    riga = next(r for r in _qui(client, 83.82, -5.39) if r["key"] == "m-42")
    assert riga["row"]["shot"]["integration_s"] == 7200


def test_an_added_object_is_always_there(app, client):
    app.execute(
        "INSERT INTO added_objects (key, name, oname, ra_deg, dec_deg, resolver, added_at)"
        " VALUES ('ou4', 'Ou 4', 'Ou 4', 83.9, -5.4, 'simbad', ?)",
        (now_iso(),),
    )
    app.commit()
    v = _vista(client, posto=100.0)["objects"]
    assert ("added:ou4", "Ou 4", "other") in {(o["key"], o["label"], o["group"]) for o in v}
    assert "added:ou4" in _chiavi(_qui(client, 83.9, -5.4))
    assert "added:ou4" not in _chiavi(_vista(client, ra=200, dec=0)["objects"])


def test_the_view_crosses_the_zero_and_the_pole(client):
    assert _vista(client, ra=0.0, dec=90.0, raggio=90.0)["objects"]
    # a field wider than half the sky reaches the other side
    opposite = {"ra": 263.0, "dec": 5.0}
    assert "m-42" not in _chiavi(_vista(client, **opposite, raggio=90.0)["objects"])
    assert "m-42" in _chiavi(_vista(client, **opposite, raggio=180.0)["objects"])
    assert client.get(VIEW, params={"ra_deg": 0, "dec_deg": 0, "radius_deg": 181,
                                    "spacing_deg": 0}).status_code == 422  # fmt: skip


def test_an_empty_catalogue_has_nothing(conn):
    w = sky_objects.Wanted(frozenset(SkyGroup))
    assert sky_objects.view(conn, sky_objects.Sight(0, 0, 90, 0), w, home_tonight(conn)).seen == []
    assert sky_objects.under(conn, (0, 0), 1, w, home_tonight(conn)) == []
