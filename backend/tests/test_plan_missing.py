"""Cosa manca ai piani di N.I.N.A. (attrezzatura.md, "Cosa manca ai piani", passo 44.4.2.4): il
pallino sul setup e sul pezzo, e un setup fatto a mano che si completa da solo in Attrezzatura."""

import pytest

from astrolog.api import gear as gear_page
from astrolog.db.connect import connect
from astrolog.spine import (
    gear_usage,
    inventory,
    night_setup,
    plan_missing,
    rig_filters,
    rig_wheel,
    rigs,
)
from astrolog.spine.plan_missing import Missing, Where
from group_bench import attrezzo, luogo
from night_bench import M42, progetto, riga, setup

ORA = "2026-12-22T12:00:00+00:00"
TEMPI = {
    "cool_min": 5, "unpark_min": 1, "open_min": 0, "park_min": 1, "close_min": 0, "warm_min": 5,
    "slew_min": 2, "focus_min": 3, "filter_s": 5, "dither_s": 10, "download_s": 2,
    "focus_every_h": 0, "flip_min": 2, "flip_pause_min": 0, "flip_after_min": 5,
    "flip_max_min": 10, "flat_on": False, "winter_temp_c": -10, "spring_temp_c": -10,
    "summer_temp_c": 0, "autumn_temp_c": -5,
}  # fmt: skip


@pytest.fixture
def app(client_vuoto, db_path, monkeypatch):
    # the afternoon before a night with M 42 up
    monkeypatch.setattr("astrolog.api.night_plan.now_iso", lambda: "2026-12-12T15:00:00.000Z")
    monkeypatch.setattr("astrolog.spine.night_plan.now_iso", lambda: "2026-12-12T15:00:00.000Z")
    conn = connect(db_path)
    luogo(conn)
    yield client_vuoto, conn
    conn.close()


def _manca(client, rig):
    pagina = client.get("/api/v1/gear").json()
    (r,) = [r for r in pagina["rigs"] if r["id"] == rig]
    return [m["what"] for m in r["plan_missing"]], r, pagina


def _notte(client, rig, **campi):
    r = client.put(f"/api/v1/settings/setup/{rig}/night", json={**TEMPI, **campi})
    assert r.status_code == 200, r.text


def test_a_setup_made_by_hand_is_completed_in_gear_and_its_plan_is_written(app):
    """Fatto quando del passo: senza frame ne' plugin, dal niente al piano, solo con le rotte
    della pagina; alla fine non manca niente."""
    client, conn = app

    def crea(rotta, **corpo):
        r = client.post(f"/api/v1/gear/{rotta}", json=corpo)
        assert r.status_code == 201, r.text
        return r.json()["id"]

    ottica = crea("instruments", kind="optics", name="Esprit 100")
    camera = crea("instruments", kind="camera", name="ASI2600MM")
    ruota = crea("instruments", kind="filter_wheel", name="EFW")
    rig = crea("rigs", optics_id=ottica, camera_id=camera, focal_mm=550)
    acca = crea("filters", name="Ha", bands=[{"band": "HA"}])
    manca, r, pagina = _manca(client, rig)
    assert manca[:5] == ["camera_type", "cooled", "pixel_size_um", "resolution", "filter_wheel"]
    assert {m["where"] for m in r["plan_missing"][:4]} == {"piece"}
    assert {m["piece_id"] for m in r["plan_missing"][:4]} == {camera}
    (scheda,) = [p for p in pagina["instruments"] if p["id"] == camera]
    assert scheda["plan_missing"] == manca[:4]
    scritto = {"camera_type": "mono", "cooled": True, "pixel_size_um": 3.76}
    scritto |= {"width_px": 6248, "height_px": 4176}
    assert client.patch(f"/api/v1/gear/instruments/{camera}", json=scritto).status_code == 200
    parte = f"/api/v1/gear/rigs/{rig}/parts/filter_wheel"
    assert client.put(parte, json={"piece_id": ruota}).status_code == 200
    manca, r, _ = _manca(client, rig)
    assert manca[:2] == ["slots", "filters"]
    assert r["plan_missing"][0]["piece_id"] == ruota
    client.patch(f"/api/v1/gear/instruments/{ruota}", json={"slots": 5})
    posti = f"/api/v1/gear/rigs/{rig}/filters"
    assert client.put(posti, json={"filter_ids": [None, acca]}).status_code == 200
    manca, r, _ = _manca(client, rig)
    assert {m["where"] for m in r["plan_missing"]} == {"night"}
    assert [(p["position"], p["filter_id"]) for p in r["places"]] == [
        (1, None), (2, acca), (3, None), (4, None), (5, None)]  # fmt: skip
    _notte(client, rig)
    assert _manca(client, rig)[0] == []
    key = rigs.key_of(conn, rig)
    riga(conn, progetto(conn, key, M42, slug="m-42"), "ha", 5)
    piano = client.post("/api/v1/stanotte/piano", json={"setup_id": rig}).json()
    righe = {x["filtro"] for b in piano["blocchi"] for f in b["fasce"] for x in f["righe"]}
    assert righe == {"Ha"}


def test_the_night_s_data_are_missing_only_when_nobody_gives_them(app):
    """Avvio e fine no: il crepuscolo civile. Flip e temperatura si', finche' non ci sono."""
    client, conn = app
    rig, key = setup(conn, ruota=None)
    rigs.declare_no_wheel(conn, rig, ORA)
    assert _manca(client, rig)[0] == [
        "cool_min", "unpark_min", "open_min", "park_min", "close_min", "warm_min", "slew_min",
        "focus_min", "dither_s", "download_s", "focus_every_h", "flip_min",
        "flip_pause_min", "flip_after_min", "flip_max_min", "flat_on", "temperature",
    ]  # fmt: skip
    _notte(client, rig, flat_on=True, summer_temp_c=None, flip_max_min=None)
    assert _manca(client, rig)[0] == ["flip_max_min", "flat_min", "flat_panel", "temperature"]
    detto = {"flip_pause_min": 1, "flip_after_min": 5, "flip_max_min": 9}
    detto |= {"flat_panel": True, "camera_temp_c": -10}
    night_setup.write_profile(conn, key, detto)
    assert _manca(client, rig)[0] == ["flat_min"]


def test_a_camera_that_does_not_cool_asks_no_temperature(app):
    client, conn = app
    rig, _ = setup(conn)
    conn.execute("UPDATE instruments SET cooled = 0 WHERE kind = 'camera'")
    rigs.declare_no_wheel(conn, rig, ORA)
    _notte(client, rig, winter_temp_c=None)
    assert _manca(client, rig)[0] == []


def test_a_setup_without_camera_says_so_and_a_focal_nobody_can_write_is_not_asked(app):
    """La focale la danno i file o il cielo, nessuna pagina la scrive: l'avviso resterebbe."""
    client, conn = app
    ottica = attrezzo(conn, "optics", "Nuda")
    rig = conn.execute(
        "INSERT INTO rigs(optics_id, detected, created_at) VALUES(?, 1, ?)", (ottica, ORA)
    ).lastrowid
    manca, r, _ = _manca(client, rig)
    assert manca[:2] == ["camera", "filter_wheel"]
    assert {m["where"] for m in r["plan_missing"][:2]} == {"rig"}
    assert "focal_mm" not in manca


def test_each_place_to_confirm_is_missing_with_its_number(app):
    client, conn = app
    rig, key = setup(conn)
    _notte(client, rig)
    rig_wheel.from_nina(conn, key, ["Boh", "L", "Mah"], ORA)
    _, r, _ = _manca(client, rig)
    assert [(m["what"], m["position"]) for m in r["plan_missing"]] == [("place", 1), ("place", 3)]
    assert r["places"][0] == {
        "position": 1, "nina_name": "Boh", "nina_was": None, "filter_id": None, "confirmed": False,
    }  # fmt: skip
    elle = rig_filters.owned(conn)["lum"][0]
    corpo = {"filter_ids": [None, elle, None]}
    assert client.put(f"/api/v1/gear/rigs/{rig}/filters", json=corpo).status_code == 200
    assert _manca(client, rig)[0] == []


def test_without_places_the_filters_are_a_plain_list(app):
    """La ruota tolta dal profilo (`[]`): nessuna riga vuota in mezzo."""
    client, conn = app
    rig, key = setup(conn, ruota=None)
    rig_wheel.from_nina(conn, key, ["L", "Boh", "R"], ORA)
    rig_wheel.from_nina(conn, key, [], ORA)
    _, r, _ = _manca(client, rig)
    ids = rig_filters.owned(conn)
    assert [(p["position"], p["filter_id"]) for p in r["places"]] == [
        (1, ids["lum"][0]),
        (2, ids["r"][0]),
    ]


def test_the_places_of_the_page_and_the_missing_data_in_full(app):
    """La pagina e la regola dette per intero: posti da 1, nome di N.I.N.A., quello di prima; ogni
    dato con dove si scrive, e sul pezzo solo i suoi, una volta anche con due setup."""
    _, conn = app
    rig, key = setup(conn)
    conn.execute("UPDATE instruments SET cooled = NULL, width_px = NULL WHERE kind = 'camera'")
    conn.execute("UPDATE instruments SET slots = NULL WHERE kind = 'filter_wheel'")
    ottica = attrezzo(conn, "optics", "RedCat 51")
    conn.execute(
        "INSERT INTO rigs(optics_id, camera_id, focal_mm, detected, created_at)"
        " SELECT ?, camera_id, 250, 1, created_at FROM rigs",
        (ottica,),
    )
    night_setup.write(conn, key, {**TEMPI, "flat_on": False})
    camera, ruota = (
        conn.execute("SELECT id FROM instruments WHERE kind = ?", (k,)).fetchone()[0]
        for k in ("camera", "filter_wheel")
    )
    pezzi = {p["id"]: p for p in inventory.instruments(conn)}
    primo = next(r for r in inventory.rigs(conn) if r["id"] == rig)
    assert plan_missing.of_rigs(conn, [primo], pezzi) == {
        rig: [
            Missing("cooled", Where.PIECE, camera),
            Missing("resolution", Where.PIECE, camera),
            Missing("slots", Where.PIECE, ruota),
            Missing("filters", Where.RIG),
        ]
    }
    rig_wheel.from_nina(conn, key, ["L", "Boh"], ORA)
    rig_wheel.from_nina(conn, key, ["Ha", "Boh"], ORA)
    assert plan_missing.of_rigs(conn, [primo], pezzi)[rig][2:] == [
        Missing("place", Where.RIG, position=1),
        Missing("place", Where.RIG, position=2),
    ]
    pagina = gear_page.gear_list(conn)
    visto = next(r for r in pagina.rigs if r.id == rig)
    ha = rig_filters.owned(conn)["hα"][0]  # glifo-ok
    assert [p.model_dump() for p in visto.places] == [
        {"position": 1, "nina_name": "Ha", "nina_was": "L", "filter_id": ha, "confirmed": False},
        {
            "position": 2,
            "nina_name": "Boh",
            "nina_was": None,
            "filter_id": None,
            "confirmed": False,
        },
    ]
    assert (visto.wheel_slots, visto.no_wheel) == (2, False)
    per_pezzo = {p.id: p.plan_missing for p in pagina.instruments}
    assert per_pezzo[camera] == ["cooled", "resolution"]
    assert per_pezzo[ottica] == []


def test_the_wheel_s_places_show_empty_ones_too_and_a_filter_past_them(app):
    """Ruota da due posti e un filtro rimasto al quarto da una piu' grande: si vede per toglierlo.
    La montatura che nessuno porta si offre al setup che non ne ha una."""
    _, conn = app
    rig, key = setup(conn, ruota=2)
    monta = attrezzo(conn, "mount", "AM5")
    conn.execute("INSERT INTO filters(name, passband, created_at) VALUES('L', 'L', 'ora')")
    elle = rig_filters.owned(conn)["l"][0]
    rig_filters.write(conn, key, [rig_filters.Place(3, None, None, "l", True)])
    gear_usage.write(conn)

    def letta():
        pagina = gear_page.gear_list(conn)
        (r,) = [r for r in pagina.rigs if r.id == rig]
        (m,) = [p for p in pagina.instruments if p.id == monta]
        return [(p.position, p.filter_id, p.confirmed) for p in r.places], r, m

    posti, r, m = letta()
    assert posti == [(1, None, True), (2, None, True), (3, None, True), (4, elle, True)]
    assert {s.kind for s in r.slots if s.filled} == {"optics", "camera", "filter_wheel"}
    assert m.rig_for_mount == rig
    rigs.declare_no_wheel(conn, rig, ORA)
    rigs.declare_part(conn, rig, "mount", monta, ORA)
    gear_usage.write_parts(conn)
    posti, r, m = letta()
    assert posti == [(1, elle, True)]
    assert {s.kind for s in r.slots if s.filled} == {"optics", "camera", "filter_wheel", "mount"}
    assert m.rig_for_mount is None


def test_the_filters_of_the_frames_are_enough(app):
    """Chi ha un archivio non riscrive i filtri che i file dicono."""
    client, conn = app
    rig, _ = setup(conn)
    _notte(client, rig)
    assert _manca(client, rig)[0] == ["filters"]
    conn.execute("INSERT INTO filters(name, passband, created_at) VALUES('L', 'L', 'ora')")
    conn.execute(
        "INSERT INTO rig_parts(rig_id, kind, piece_id, frames, chosen, position)"
        " VALUES(?, 'filter', (SELECT id FROM filters WHERE name = 'L'), 9, 0, 5)",
        (rig,),
    )
    assert _manca(client, rig)[0] == []


def test_without_wheel_is_said_only_of_the_wheel_and_fills_its_part(app):
    client, conn = app
    rig, _ = setup(conn)
    parti = f"/api/v1/gear/rigs/{rig}/parts"
    r = client.put(f"{parti}/mount", json={"piece_id": None, "none": True})
    assert (r.status_code, r.json()["detail"]["code"]) == (422, "not_of_kind")
    ruota = conn.execute("SELECT id FROM instruments WHERE kind = 'filter_wheel'").fetchone()[0]
    r = client.put(f"{parti}/filter_wheel", json={"piece_id": ruota, "none": True})
    assert r.status_code == 422
    r = client.put(f"{parti}/filter_wheel", json={"piece_id": None, "none": True})
    assert r.status_code == 200
    _, r, _ = _manca(client, rig)
    assert (r["no_wheel"], r["wheel_slots"], r["places"]) == (True, None, [])
    assert {"kind": "filter_wheel", "filled": True} in r["slots"]


def test_the_places_that_do_not_fit_are_refused_with_a_code(app):
    client, conn = app
    rig, _ = setup(conn, ruota=1)
    rotta = f"/api/v1/gear/rigs/{rig}/filters"
    corpo = {"name": "L", "bands": [{"band": "L"}]}
    elle = client.post("/api/v1/gear/filters", json=corpo).json()["id"]
    r = client.put(rotta, json={"filter_ids": [None, elle]})
    assert (r.status_code, r.json()["detail"]["code"]) == (422, "places_do_not_fit")
    assert client.put("/api/v1/gear/rigs/99/filters", json={"filter_ids": []}).status_code == 404


def test_the_flat_panel_by_hand_holds_until_the_profile_says_it(app):
    client, conn = app
    rig, key = setup(conn)
    notte = f"/api/v1/settings/setup/{rig}/night"
    _notte(client, rig, flat_on=True, flat_panel=True)
    assert night_setup.for_the_night(conn, key).flat_panel is True
    assert client.get(notte).json()["from_profile"] == {}  # by hand: still written on the card
    night_setup.write_profile(conn, key, {"flat_panel": False})
    assert night_setup.for_the_night(conn, key).flat_panel is False
    _notte(client, rig, flat_on=True, flat_panel=True)  # read only now
    visto = client.get(notte).json()
    assert (visto["flat_panel"], visto["from_profile"]) == (False, {"flat_panel": False})
