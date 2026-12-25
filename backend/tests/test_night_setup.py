"""La notte di un setup (piano-della-notte.md, "Impostazioni > Planner e setup"; notte-col-plugin.md
par. 5): tempi, flip e flat scritti dall'utente per setup; l'elenco dei setup per la tendina del
plugin (Marco, 12/12/2026)."""

import pytest

from astrolog.api import settings_nina
from astrolog.db.connect import connect
from astrolog.spine import backup, night_setup, planner_create, rigs
from astrolog.vocab.instruments import InstrumentKind
from group_bench import attrezzo
from night_bench import M31, progetto, setup


@pytest.fixture
def db(db_path):
    conn = connect(db_path)
    yield conn
    conn.close()


def test_the_dropdown_lists_the_plannable_or_with_none_every_setup_by_name(db):
    """Tavola v100, nessun progetto: la tendina tiene ogni setup, per nome."""
    tardi, chiave_tardi = setup(db, ottica="TS 130", camera="ASI294MM", focale=910.0)
    primo, chiave_primo = setup(db)
    assert [(s.id, s.rig_key) for s in night_setup.listed(db)] == [
        (primo, chiave_primo),
        (tardi, chiave_tardi),
    ]
    progetto(db, chiave_tardi, M31)
    assert [s.id for s in night_setup.listed(db)] == [tardi]


def test_a_wheel_seen_in_the_setup_s_frames_is_its_wheel(db):
    """Issue #165: la ruota letta dai FITS (FWHEEL) e' la ruota del setup anche senza sceglierla;
    i posti non noti restano null. Quella scelta vince sulla piu' usata."""
    rig, key = setup(db, ruota=None)
    progetto(db, key, M31)
    vista = attrezzo(db, "filter_wheel", "ZWO EFW")
    altra = attrezzo(db, "filter_wheel", "EFW 7", slots=7)
    db.executemany(
        "INSERT INTO rig_parts(rig_id, kind, piece_id, frames, chosen, position)"
        " VALUES(?, 'filter_wheel', ?, ?, 0, ?)",
        [(rig, vista, 40, 0), (rig, altra, 3, 1)],
    )
    (p,) = night_setup.plannable(db)
    assert p.wheel_slots is None and p.wheel
    assert p.sub_line == "mono · ruota"
    rigs.declare_part(db, rig, "filter_wheel", altra)
    (p,) = night_setup.plannable(db)
    assert (p.wheel_slots, p.wheel) == (7, True)


def test_a_chosen_wheel_without_its_slots_is_still_a_wheel(db):
    """Issue #170: i posti non scritti non tolgono la ruota dal piano."""
    rig, key = setup(db, ruota=None)
    progetto(db, key, M31)
    rigs.declare_part(db, rig, "filter_wheel", attrezzo(db, "filter_wheel", "Senza posti"))
    (p,) = night_setup.plannable(db)
    assert (p.wheel, p.wheel_slots, p.sub_line) == (True, None, "mono · ruota")
    assert (p.camera, p.colour, p.cooled) == ("ASI2600MM", False, True)


def test_a_night_of_an_unknown_setup_has_no_cooling(db):
    vuota = night_setup.for_the_night(db, "Mai|Vista|1.0")
    assert (vuota.cool_s, vuota.warm_s, vuota.slew_s) == (0.0, 0.0, None)


def test_a_setup_said_without_a_wheel_never_changes_filter(db):
    rig, key = setup(db, ruota=None)
    night_setup.write(db, key, {"filter_s": 8.0})
    assert night_setup.for_the_night(db, key).filter_s == 8.0
    rigs.declare_no_wheel(db, rig, "2026-12-12T00:00:00Z")
    assert night_setup.for_the_night(db, key).filter_s == 0.0


def test_a_setup_without_written_times_has_none(db):
    _, key = setup(db)
    got = night_setup.read(db, key)
    assert got.slew_s is None
    assert got.flat_on is None
    assert got.start_event is None


def test_written_times_come_back_and_a_rewrite_replaces_them(db):
    _, key = setup(db)
    night_setup.write(
        db,
        key,
        {"slew_s": 240.0, "flat_on": True, "start_event": "nautical", "start_offset_min": 10},
    )
    night_setup.write(db, key, {"slew_s": 300.0})
    got = night_setup.read(db, key)
    assert got.slew_s == 300.0
    assert got.flat_on is None  # whole: what is not sent is cleared
    assert got.start_event is None


def test_an_event_without_its_offset_is_refused(db):
    _, key = setup(db)
    with pytest.raises(ValueError, match="start"):
        night_setup.write(db, key, {"start_event": "nautical"})
    with pytest.raises(ValueError, match="end"):
        night_setup.write(db, key, {"end_offset_min": 5})


def test_only_setups_with_open_projects_are_plannable(db):
    rig, key = setup(db)
    altro, altra_key = setup(
        db, ottica="RedCat 51", camera="ASI533MC", colore=True, ruota=None, focale=250.0
    )
    setup(db, ottica="TS 130", camera="ASI294MM", focale=910.0)
    progetto(db, key, M31)
    progetto(db, altra_key, M31, slug="m-42")
    progetto(db, altra_key, M31, slug="m-45", finito="2026-12-01T10:00:00Z")
    got = {s.id: s for s in night_setup.plannable(db)}
    assert set(got) == {rig, altro}
    assert got[rig].rig_key == key
    assert (got[rig].colour, got[rig].wheel_slots) == (False, 7)
    assert (got[altro].colour, got[altro].wheel_slots) == (True, None)


def test_the_backup_brings_the_setup_night_back(db):
    _, key = setup(db)
    night_setup.write(db, key, {"slew_s": 240.0, "flat_on": False})
    data = backup.collect(db, this_machine=True)
    db.execute("DELETE FROM rig_night")
    backup.restore(db, data)
    got = night_setup.read(db, key)
    assert (got.slew_s, got.flat_on) == (240.0, False)


def test_a_renamed_camera_keeps_the_setup_night(db):
    _, key = setup(db)
    night_setup.write(db, key, {"slew_s": 240.0})
    rigs.follow_piece(db, InstrumentKind.CAMERA, "ASI2600MM", "ZWO ASI2600MM Pro")
    assert night_setup.read(db, "Esprit 100|ZWO ASI2600MM Pro|550.0").slew_s == 240.0


@pytest.mark.parametrize(
    ("colore", "ruota", "sotto"),
    [
        (False, 7, "mono · ruota 7 filtri"),
        (True, None, "a colori · senza ruota"),
        (False, None, "mono · senza ruota"),
        (None, 5, "camera · ruota 5 filtri"),
    ],
)
def test_the_line_under_the_name(colore, ruota, sotto):
    assert night_setup.sub_line(colore, ruota) == sotto


def test_settings_route_reads_and_writes_whole(client_vuoto, db_path):
    with connect(db_path) as conn:
        rig, key = setup(conn)
    r = client_vuoto.put(f"/api/v1/settings/setup/{rig}/night", json={"slew_s": 180, "flip_s": 240})
    assert r.status_code == 200
    got = client_vuoto.get(f"/api/v1/settings/setup/{rig}/night").json()
    assert got["slew_s"] == 180
    assert got["flip_s"] == 240
    assert got["park_s"] is None


def test_settings_route_refuses_an_unknown_setup_and_bad_numbers(client_vuoto, db_path):
    assert client_vuoto.get("/api/v1/settings/setup/99/night").status_code == 404
    with connect(db_path) as conn:
        rig, _ = setup(conn)
    assert (
        client_vuoto.put(f"/api/v1/settings/setup/{rig}/night", json={"slew_s": -1}).status_code
        == 422
    )
    r = client_vuoto.put(f"/api/v1/settings/setup/{rig}/night", json={"start_event": "nautical"})
    assert r.status_code == 422


def test_settings_list_every_setup_even_without_projects(client_vuoto, db_path):
    """Impostazioni › N.I.N.A. (Marco 21/12): i tempi si scrivono anche prima del primo progetto."""
    with connect(db_path) as conn:
        tardi, _ = setup(conn, ottica="TS 130", camera="ASI294MM", focale=910.0)
        primo, chiave = setup(conn)
        progetto(conn, chiave, M31)
    got = client_vuoto.get("/api/v1/settings/setup/night").json()
    assert [s["id"] for s in got["setups"]] == [primo, tardi]
    assert got["setups"][0]["sub_line"] == "mono · ruota 7 filtri"


def test_settings_list_says_the_limits_of_the_written_model(client_vuoto):
    """I limiti a schermo sono quelli che il PUT controlla: una casa sola, il modello."""
    limits = client_vuoto.get("/api/v1/settings/setup/night").json()["limits"]
    assert limits["slew_s"] == {"min": 0, "min_in": True, "max": None, "max_in": True}
    assert limits["focus_every_h"] == {"min": 0, "min_in": True, "max": None, "max_in": True}
    assert limits["winter_temp_c"] == {"min": -50, "min_in": True, "max": 30, "max_in": True}
    assert limits["sky_flat_sun_deg"] == {"min": -20, "min_in": True, "max": 0, "max_in": False}
    assert limits["start_offset_min"] == {"min": -180, "min_in": True, "max": 180, "max_in": True}
    assert "start_event" not in limits
    assert "flat_on" not in limits


@pytest.mark.parametrize(
    ("guardie", "limite"),
    [
        ({"lt": 0}, {"min": None, "min_in": True, "max": 0, "max_in": False}),
        ({"le": 5}, {"min": None, "min_in": True, "max": 5, "max_in": True}),
        ({"gt": 0}, {"min": 0, "min_in": False, "max": None, "max_in": True}),
        ({"gt": 1}, {"min": 1, "min_in": False, "max": None, "max_in": True}),
        ({}, None),
    ],
)
def test_a_limit_with_one_side_keeps_the_other_open(guardie, limite):
    """Un lato solo: l'altro resta aperto e compreso; nessuna guardia, nessun limite."""
    from pydantic import Field

    from astrolog.api.night_setup import _limit

    got = _limit(Field(default=None, **guardie))
    assert (None if got is None else got.model_dump()) == limite


def test_settings_list_says_what_an_empty_field_means(client_vuoto):
    """Vuoto = automatico col suo valore (accordo col plugin 14/12): civile, -10 gradi."""
    auto = client_vuoto.get("/api/v1/settings/setup/night").json()["auto"]
    assert auto == {"start_event": "civil", "end_event": "civil", "sky_flat_sun_deg": -10}


def test_a_camera_type_written_on_the_card_reaches_the_dropdown(client_vuoto, db_path):
    gear = "/api/v1/gear"
    ottica = client_vuoto.post(f"{gear}/instruments", json={"kind": "optics", "name": "Banco A"})
    camera = client_vuoto.post(
        f"{gear}/instruments", json={"kind": "camera", "name": "Cam A", "camera_type": "mono"}
    )
    rig = client_vuoto.post(
        f"{gear}/rigs",
        json={"optics_id": ottica.json()["id"], "camera_id": camera.json()["id"], "focal_mm": 560},
    )
    assert rig.status_code in (200, 201)
    with connect(db_path) as conn:
        progetto(conn, "Banco A|Cam A|560.0", M31)
    (riga,) = client_vuoto.get("/api/v1/stanotte/setup").json()["setup"]
    assert (riga["colore"], riga["sotto"]) == (False, "mono")  # nobody said of its wheel yet
    with connect(db_path) as conn:  # Crea reads the same fact
        crea = planner_create.rig_filters(conn, rig.json()["id"])
    assert crea is not None and crea.mono is True


def test_a_colour_written_on_the_card_reaches_the_nina_camera_starts(client_vuoto, db_path):
    body = {"kind": "camera", "name": "Cam C", "camera_type": "color"}
    assert client_vuoto.post("/api/v1/gear/instruments", json=body).status_code in (200, 201)
    (cam,) = client_vuoto.get("/api/v1/settings/nina/cameras").json()["cameras"]
    assert cam["colour"] is True
    cid = cam["camera_id"]
    for banda, binning in (("broad", 1), ("narrow", 2)):
        corpo = {"camera_id": cid, "band": banda, "binning": binning}
        assert client_vuoto.put("/api/v1/settings/nina/cameras", json=corpo).status_code == 200
    with connect(db_path) as conn:
        (riga,) = settings_nina.camera_starts(conn).cameras
    assert (riga.camera_id, riga.camera_name, riga.colour) == (cid, "Cam C", True)
    assert (riga.broad.binning, riga.narrow.binning) == (1, 2)


def test_a_camera_of_unknown_type_or_no_camera_says_not_known(db):
    o = attrezzo(db, "optics", "Banco O")
    c = attrezzo(db, "camera", "Cam X")  # neither card nor files say its type
    con = db.execute(
        "INSERT INTO rigs(optics_id, camera_id, focal_mm, detected, created_at)"
        " VALUES(?, ?, 400, 1, 'ora')",
        (o, c),
    ).lastrowid
    senza = db.execute(
        "INSERT INTO rigs(optics_id, camera_id, focal_mm, detected, created_at)"
        " VALUES(?, NULL, 300, 1, 'ora')",
        (o,),
    ).lastrowid
    keys = dict((row["id"], key) for key, row in rigs.rigs_with_keys(db))
    for i, rig in enumerate((con, senza)):
        progetto(db, keys[rig], M31, slug=f"m-31-{i}")
    got = {s.id: s for s in night_setup.plannable(db)}
    assert (got[con].colour, got[con].cooled) == (None, None)
    assert (got[senza].colour, got[senza].cooled) == (None, None)
    crea = planner_create.rig_filters(db, con)
    assert crea is not None and crea.mono is None


def test_cooling_comes_from_the_column_and_the_card_wins(db):
    rig, key = setup(db)
    progetto(db, key, M31)
    db.execute("UPDATE instruments SET cooled = 1 WHERE name = 'ASI2600MM'")
    assert night_setup.plannable(db)[0].cooled is True
    db.execute(
        "INSERT INTO declarations (entity_type, entity_key, field, value, created_at)"
        " VALUES ('instrument', 'camera|ASI2600MM', 'cooled', 0, 'ora')"
    )
    assert night_setup.plannable(db)[0].cooled is False


def test_the_plugin_dropdown_lists_the_plannable_setups(client_vuoto, db_path):
    with connect(db_path) as conn:
        rig, key = setup(conn)
        progetto(conn, key, M31)
    got = client_vuoto.get("/api/v1/stanotte/setup").json()
    assert got == {
        "setup": [
            {
                "id": rig,
                "nome": "Esprit 100 · ASI2600MM",
                "sotto": "mono · ruota 7 filtri",
                "colore": False,
                "ruota": True,
                "ruota_posti": 7,
                "filtri": [],
            }
        ]
    }
