"""Cio' che si scrive in Attrezzatura resta, o si rifiuta (passo 46.14.4): un campo svuotato si
svuota, un numero impossibile si rifiuta, un setup senza frame si elimina."""

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from astrolog.api import gear_ranges, gear_write, instrument_answer, review_write
from astrolog.api.gear_ranges import RANGES
from astrolog.api.models_gear import InstrumentCorrection, OffsetBiasIn, RigNew
from astrolog.api.models_night_plan import NightSetupIn
from astrolog.api.models_review_apply import BandIn, FilterEdit, FilterSpecs
from astrolog.db.connect import connect
from astrolog.pipeline import sqm_measure
from astrolog.spine import declarations, gear, gear_delete, rigs, unfiltered
from test_api_gear_delete import filtro_nella_pagina
from test_api_gear_write import archivio, cercato, crea, pezzo, vuoto  # noqa: F401

PEZZI = "/api/v1/gear/instruments"


def _correggi(client, piece_id, **campi):
    r = client.patch(f"{PEZZI}/{piece_id}", json=campi)
    assert r.status_code == 200, r.text


@pytest.mark.parametrize("campo", sorted(set(RANGES) - {"bias_adu", "width_nm"}))
def test_every_number_of_a_card_has_its_two_ends(campo):
    basso, alto = RANGES[campo]
    for buono in (basso, alto, None):
        assert getattr(InstrumentCorrection(**{campo: buono}), campo) == buono
    for matto in (basso - 1, alto * 10):
        with pytest.raises(ValidationError):
            InstrumentCorrection(**{campo: matto})


def test_the_other_shapes_refuse_the_same_typos():
    for forma, campi in (
        (RigNew, {"optics_id": 1, "camera_id": 2, "focal_mm": 5_500_000}),
        (OffsetBiasIn, {"offset": 1, "bias_adu": 70_000}),
        (BandIn, {"band": "HA", "width_nm": 0}),
        (BandIn, {"band": "HA", "width_nm": 70_000}),
        (FilterSpecs, {"thickness_mm": 0}),
        (NightSetupIn, {"slew_s": 99_999}),
        (NightSetupIn, {"focus_every_h": 25}),
        (NightSetupIn, {"flip_pause_min": 181}),
    ):
        with pytest.raises(ValidationError):
            forma(**campi)
    assert gear_ranges.checked("focal_mm", None) is None
    limiti = {type(x).__name__: x for x in gear_ranges.within("focal_mm").metadata}
    assert (limiti["Ge"].ge, limiti["Le"].le) == RANGES["focal_mm"]
    NightSetupIn(slew_s=3600, focus_every_h=24, flip_pause_min=180, cool_s=0)


def test_an_emptied_field_is_empty_on_the_page(archivio):  # noqa: F811
    ottica = pezzo(archivio, "optics", "TS 130 APO")["id"]
    _correggi(archivio, ottica, brand="TS", aperture_mm=130, notes="di prova")
    _correggi(archivio, ottica, aperture_mm=None, brand=None, name=None)
    ora = pezzo(archivio, "optics", "TS 130 APO")
    assert (ora["aperture_mm"], ora["brand"], ora["notes"]) == (None, None, "di prova")


def test_an_emptied_field_of_a_camera_says_again_what_its_files_say(archivio):  # noqa: F811
    camera = next(
        p for p in archivio.get("/api/v1/gear").json()["instruments"] if p["kind"] == "camera"
    )
    _correggi(archivio, camera["id"], width_px=9999, adc_bits=14)
    assert pezzo(archivio, "camera", camera["name"])["width_px"] == 9999
    _correggi(archivio, camera["id"], width_px=None, adc_bits=None)
    ora = pezzo(archivio, "camera", camera["name"])
    assert ora["width_px"] == camera["width_px"]
    assert ora["adc_bits"] is None
    assert ora["from_files"] == camera["from_files"]


def test_an_emptied_field_of_a_filter_is_empty(archivio):  # noqa: F811
    nuovo = {"name": "Ha 3", "bands": [{"band": "HA"}], "brand": "Antlia", "thickness_mm": 2}
    fid = archivio.post("/api/v1/gear/filters", json=nuovo).json()["id"]
    r = archivio.patch(
        f"/api/v1/gear/filters/{fid}", json={"brand": None, "thickness_mm": None, "name": None}
    )
    assert r.status_code == 200, r.text
    ora = filtro_nella_pagina(archivio, "Ha 3")
    assert (ora["brand"], ora["thickness_mm"], ora["passband"]) == (None, None, "HA")


def test_a_bias_can_be_taken_back(db_path):
    c = connect(db_path)
    sqm_measure.declare_bias(c, "ASI", 50, 500.0, "ora")
    sqm_measure.declare_bias(c, "ASI", 50, None, "ora")
    assert c.execute("SELECT COUNT(*) FROM pipeline_camera_bias").fetchone()[0] == 0
    c.close()


def test_a_bias_is_followed_by_the_sky_at_the_hour_it_was_given(db_path, monkeypatch):
    ore = []
    monkeypatch.setattr(sqm_measure, "rebuild", lambda _conn, now: ore.append(now))
    c = connect(db_path)
    sqm_measure.declare_bias(c, "ASI", 50, 500.0, "ora")
    c.close()
    assert ore == ["ora"]


def test_a_refused_number_says_how_far_it_may_go():
    basso, alto = RANGES["focal_mm"]
    with pytest.raises(ValueError, match=f"from {basso} to {alto}"):
        gear_ranges.checked("focal_mm", alto * 2)


def test_only_a_new_name_is_learnt_at_the_hour_it_was_given(db_path, monkeypatch):
    c = connect(db_path)
    pezzi = [
        c.execute(
            "INSERT INTO instruments (kind, name, created_at) VALUES (?, ?, 'ora')", p
        ).lastrowid
        for p in (("optics", "TS 130"), ("camera", "ASI"))
    ]
    gear.declare_instrument(c, pezzi[0], {"brand": "TS"}, "ora")
    assert c.execute("SELECT 1 FROM header_aliases").fetchone() is None
    gear.declare_instrument(c, pezzi[0], {"name": "TS 130 APO"}, "ora")
    gear.declare_instrument(c, pezzi[1], {"width_px": 9999}, "ora")
    nomi = c.execute("SELECT DISTINCT target_key, created_at FROM header_aliases").fetchall()
    assert [tuple(r) for r in nomi] == [("TS 130 APO", "ora")]
    assert [r[0] for r in c.execute("SELECT created_at FROM declarations")] == ["ora"]
    with pytest.raises(LookupError, match="9999"):
        gear.declare_instrument(c, 9999, {"brand": "TS"}, "ora")
    # a rename wins over what an old piece of that name left, and the rigs follow at that hour
    avanzo = declarations.instrument_key("camera", "ASI 2")
    c.execute(
        "INSERT INTO declarations VALUES ('instrument', ?, 'width_px', 1, 'prima')", (avanzo,)
    )
    seguiti = []
    monkeypatch.setattr(rigs, "follow_piece", lambda _conn, *dati: seguiti.append(dati))
    gear.declare_instrument(c, pezzi[1], {"name": "ASI 2"}, "ora")
    assert c.execute("SELECT value FROM declarations").fetchone()[0] == 9999
    assert seguiti == [("camera", "ASI", "ASI 2", "ora")]
    c.close()


def test_the_same_colour_again_redoes_no_frame_and_a_merge_keeps_its_hour(db_path, monkeypatch):
    c = connect(db_path)
    camera = c.execute(
        "INSERT INTO instruments (kind, name, created_at) VALUES ('camera', 'ASI', 'ora')"
    ).lastrowid
    a_colori = InstrumentCorrection(camera_type="color")
    instrument_answer.answer(c, camera, a_colori, "ora")
    assert c.execute("SELECT created_at FROM declarations").fetchone()[0] == "ora"
    rifatti = []
    monkeypatch.setattr(unfiltered, "requeue", lambda *dati: rifatti.append(dati) or [])
    assert instrument_answer.answer(c, camera, a_colori, "ora") == set()
    assert rifatti == []
    with pytest.raises(instrument_answer.FieldNotOfKindError):
        instrument_answer.answer(c, camera, InstrumentCorrection(aperture_mm=80), "ora")
    monkeypatch.setattr(instrument_answer, "merge", lambda _conn, *dati: dati)
    assert instrument_answer.answer(c, camera, InstrumentCorrection(merge_into=7), "ora") == (
        camera, 7, "ora",
    )  # fmt: skip
    c.close()


def test_a_pixel_emptied_measures_the_focal_again_at_its_hour(db_path, monkeypatch):
    c = connect(db_path)
    camera = c.execute(
        "INSERT INTO instruments (kind, name, created_at) VALUES ('camera', 'ASI', 'ora')"
    ).lastrowid
    instrument_answer.answer(c, camera, InstrumentCorrection(pixel_size_um=3.76), "ora")
    monkeypatch.setattr(instrument_answer, "focal_again", lambda _conn, *dati: [dati])
    rifatti = instrument_answer.answer(c, camera, InstrumentCorrection(pixel_size_um=None), "ora")
    assert rifatti == {(camera, "ora")}
    c.close()


@pytest.mark.parametrize(
    ("risposta", "scritto", "cambia"),
    [
        ({"id": 9, "merge_into": None}, ({}, None, None), False),
        ({"id": 9, "name": None, "brand": None}, ({"brand": None}, None, None), True),
        ({"id": 9, "is_none": True}, ({}, None, True), True),
        (
            {"id": 9, "bands": [{"band": "HA", "width_nm": 3}]},
            ({}, [{"band": "HA", "width_nm": 3}], None),
            True,
        ),
    ],
)
def test_only_what_is_said_of_a_filter_is_written(monkeypatch, risposta, scritto, cambia):
    chieste = []
    monkeypatch.setattr(gear, "declare_filter", lambda *dati: chieste.append(dati) or [5])
    assert review_write.answer_filter("c", 9, FilterEdit(**risposta), "ora") == ([5], cambia)
    assert chieste == [("c", 9, *scritto, "ora")]


def test_a_filter_said_to_be_another_is_merged_into_it(monkeypatch):
    monkeypatch.setattr(gear, "merge_filter", lambda *dati: list(dati))
    edit = FilterEdit(id=9, merge_into=4, brand="Antlia")
    assert review_write.answer_filter("c", 9, edit, "ora") == (["c", 9, 4, "ora"], True)


@pytest.mark.parametrize(
    ("rifiuto", "detto"),
    [
        (gear_delete.InUseError(3, [1]), {"code": "in_use", "frames": 3, "rigs": [1]}),
        (gear_delete.InRigError([2]), {"code": "in_rig", "rigs": [2]}),
        (gear_delete.InProjectError("a|b|1"), {"code": "in_project"}),
    ],
)
def test_what_uses_a_piece_is_said_with_its_code(db_path, rifiuto, detto):
    c = connect(db_path)

    def elimina():
        raise rifiuto

    with pytest.raises(HTTPException) as no:
        gear_write._deleting(c, elimina)
    assert (no.value.status_code, no.value.detail) == (409, detto)
    c.close()


def test_the_page_says_the_ranges_the_writes_take(vuoto):  # noqa: F811
    assert vuoto.get("/api/v1/gear/ranges").json()["focal_mm"] == list(RANGES["focal_mm"])


# --- un setup scritto a mano ----------------------------------------------------------------------


def _setup(client, focale=750):
    ottica = crea(client, kind="optics", name="Newton 200").json()["id"]
    camera = crea(client, kind="camera", name="ASI533").json()["id"]
    corpo = {"optics_id": ottica, "camera_id": camera, "focal_mm": focale}
    r = client.post("/api/v1/gear/rigs", json=corpo)
    assert r.status_code == 201, r.text
    return r.json()["id"]


def _nella_pagina(client, rig_id):
    return next((r for r in client.get("/api/v1/gear").json()["rigs"] if r["id"] == rig_id), None)


def test_a_rig_by_hand_without_frames_goes_away_with_all_its_answers(vuoto, db_path):  # noqa: F811
    rig = _setup(vuoto)
    vuoto.patch(f"/api/v1/gear/rigs/{rig}", json={"name": "Prova"})
    notte = {"slew_s": 60, "focus_s": 90}
    assert vuoto.put(f"/api/v1/settings/setup/{rig}/night", json=notte).status_code == 200

    assert vuoto.delete(f"/api/v1/gear/rigs/{rig}").status_code == 204

    assert _nella_pagina(vuoto, rig) is None
    assert cercato(vuoto, "optics", "Newton 200") is not None  # i pezzi restano
    c = connect(db_path)
    chiave = declarations.rig_key("Newton 200", "ASI533", 750.0)
    assert chiave not in declarations.name_keyed_rigs(c)
    assert c.execute("SELECT 1 FROM declarations WHERE entity_type = 'rig'").fetchone() is None
    assert rigs.restore_declared(c) == []  # una fusione non lo rifa'
    c.close()


def test_the_numbers_of_a_deleted_rig_go_with_it(vuoto, db_path):  # noqa: F811
    rig = _setup(vuoto)
    c = connect(db_path)
    gear_delete.delete_rig(c, rig)
    resta = c.execute("SELECT 1 FROM gear_usage WHERE subject = 'rig' AND subject_id = ?", (rig,))
    assert resta.fetchone() is None
    c.close()


def test_a_rig_with_frames_or_a_project_stays_and_says_why(archivio, db_path):  # noqa: F811
    con_frame = archivio.get("/api/v1/gear").json()["rigs"][0]
    r = archivio.delete(f"/api/v1/gear/rigs/{con_frame['id']}")
    detto = {"code": "in_use", "frames": 2, "rigs": [con_frame["id"]]}
    assert (r.status_code, r.json()["detail"]) == (409, detto)

    rig = _setup(archivio)
    c = connect(db_path)
    chiave = rigs.key_of(c, rig)
    c.execute(
        'INSERT INTO projects (catalog_slug, rig_key, cols, "rows", overlap_pct, origin,'
        " created_at) VALUES ('m-31', ?, 1, 1, 20, 'planner', 'ora')",
        (chiave,),
    )
    c.commit()
    assert gear_delete.rig_in_projects(c, chiave)
    with pytest.raises(gear_delete.InProjectError) as no:
        gear_delete.delete_rig(c, rig)
    assert chiave in str(no.value)
    c.close()
    r = archivio.delete(f"/api/v1/gear/rigs/{rig}")
    assert (r.status_code, r.json()["detail"]) == (409, {"code": "in_project"})
    assert archivio.delete("/api/v1/gear/rigs/9999").status_code == 404
