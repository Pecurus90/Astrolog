"""Cio' che la pagina della Selezione legge di un gruppo (selezione.md, passo 40.1): il setup per
nome, i frame col nome del file, i valori nell'unita' del gruppo, la bozza accanto, le anteprime;
le righe giudicano nell'unita' del gruppo e la formula legge le statistiche del gruppo."""

import pytest
from fastapi.testclient import TestClient

from astrolog.api.app import create_app
from astrolog.selection import rewrite
from conftest import add_folder, file_present, insert_frame, put_file
from test_selection_rewrite import _object, _rig, _Shots

DRAFT = "/api/v1/selection/group/draft"


@pytest.fixture
def api(db_path):
    with TestClient(create_app(db_path), base_url="http://localhost") as client:
        yield client


def _groups(api):
    return api.get("/api/v1/selection/groups").json()["groups"]


def _detail(api, key):
    return api.get("/api/v1/selection/group", params={"key": key}).json()


def _frame(body, frame_id):
    return next(f for f in body["frames"] if f["id"] == frame_id)


def _sky(conn, frame_id, **values):
    names = ", ".join(values)
    marks = ", ".join("?" * len(values))
    conn.execute(
        f"INSERT INTO pipeline_sky (frame_id, solved, computed_at, {names})"  # noqa: S608
        f" VALUES (?, 1, 'ora', {marks})",
        (frame_id, *values.values()),
    )


@pytest.fixture
def world(conn):
    shots, rig, obj = _Shots(conn), _rig(conn), _object(conn, "m31")
    steady = shots.steady(rig, obj)
    soft = shots.shot(rig, obj, fwhm=4.0)
    return {"conn": conn, "shots": shots, "rig": rig, "obj": obj, "steady": steady, "soft": soft}


def _written(world):
    rewrite.rewrite(world["conn"])
    world["conn"].commit()


def test_the_group_and_its_detail_name_the_setup(api, world):
    _written(world)
    (group,) = _groups(api)
    assert group["setup_name"]
    assert _detail(api, group["key"])["group"]["setup_name"] == group["setup_name"]


def test_each_frame_says_its_file_name_or_none(api, world, tmp_path):
    conn, first = world["conn"], world["steady"][0]
    file_id = put_file(conn, first, add_folder(conn, tmp_path), "M31/notte/L_01.fits")
    conn.execute("UPDATE pipeline_frames SET card_file_id = ? WHERE id = ?", (file_id, first))
    _written(world)
    body = _detail(api, _groups(api)[0]["key"])
    assert _frame(body, first)["name"] == "L_01.fits"
    assert _frame(body, world["soft"])["name"] is None


def test_a_file_gone_has_no_preview_and_says_why(api, world, tmp_path):
    conn, first = world["conn"], world["steady"][0]
    root_id = add_folder(conn, tmp_path)
    file_id = put_file(conn, first, root_id, "M31/L_01.fits")
    conn.execute("UPDATE pipeline_frames SET card_file_id = ? WHERE id = ?", (file_id, first))
    file_present(conn, root_id, "M31/L_01.fits", False)
    _written(world)
    preview = _frame(_detail(api, _groups(api)[0]["key"]), first)["preview"]
    assert preview == {"state": "none", "reason": "missing", "same": "none"}


def test_a_group_without_exposure_says_none(api, world):
    insert_frame(world["conn"], "senza", rig_id=world["rig"], exposure_s=None,
                 object_id=world["obj"])  # fmt: skip
    _written(world)
    assert sorted(g["exposure_s"] is None for g in _groups(api)) == [False, True]


def test_a_group_in_arcsec_judges_and_shows_arcsec(api, world):
    conn = world["conn"]
    wide = world["shots"].shot(world["rig"], world["obj"], fwhm=2.55)
    ids = [*world["steady"], world["soft"], wide]
    conn.executemany(
        "INSERT INTO pipeline_solutions (frame_id, outcome, ra_deg, dec_deg, scale_arcsec_px,"
        " tried_at) VALUES (?, 'solved', 10, 20, 4.0, 'ora')",
        [(i,) for i in ids],
    )
    for i, frame_id in enumerate(ids):
        arcsec = 20.0 if frame_id == wide else 10.0 + i / 10
        _sky(conn, frame_id, fwhm_arcsec=arcsec, hfd_arcsec=arcsec)
    _written(world)
    (group,) = _groups(api)
    assert group["arcsec"] is True
    body = _detail(api, group["key"])
    assert _frame(body, world["steady"][0])["values"]["fwhm"] == 10.0
    assert [(v["rule"], v["value"]) for v in _frame(body, wide)["verdicts"]] == [("fwhm", 20.0)]
    off = {"measure": "fwhm", "enabled": False, "kind": "relative", "comparison": ">",
           "amount": 2.5}  # fmt: skip
    formula = {"text": "FWHM > 15", "enabled": True}
    api.put(DRAFT, params={"key": group["key"]}, json={"rules": [off], "expression": formula})
    assert _frame(_detail(api, group["key"]), wide)["draft_state"] == "discard"
    assert _groups(api)[0]["draft_discard"] == 1


def test_the_draft_sits_beside_every_frame_with_its_own_comparison(api, world):
    _written(world)
    key = _groups(api)[0]["key"]
    over = {"measure": "fwhm", "enabled": True, "kind": "value", "comparison": ">=", "amount": 3}
    api.put(DRAFT, params={"key": key}, json={"rules": [over], "expression": None})
    body = _detail(api, key)
    assert len(body["frames"]) == 12
    soft = _frame(body, world["soft"])
    assert (soft["state"], soft["draft_state"]) == ("discard", "discard")
    assert [v["comparison"] for v in soft["verdicts"]] == [">"]
    assert [v["comparison"] for v in soft["draft_verdicts"]] == [">="]
    assert _frame(body, world["steady"][0])["draft_state"] == "kept"


def test_the_formula_reads_the_groups_median(api, world):
    _written(world)
    key = _groups(api)[0]["key"]
    off = {"measure": "fwhm", "enabled": False, "kind": "relative", "comparison": ">",
           "amount": 2.5}  # fmt: skip
    api.put(DRAFT, params={"key": key},
            json={"rules": [off], "expression": {"text": "FWHM > FWHM_mediana + 1",
                                                 "enabled": True}})  # fmt: skip
    assert _groups(api)[0]["draft_discard"] == 1
    assert _frame(_detail(api, key), world["soft"])["draft_state"] == "discard"


def test_the_altitude_row_by_value_and_by_the_objects_mark_say_the_altitude(api, world):
    conn = world["conn"]
    low = world["shots"].shot(world["rig"], world["obj"], fwhm=2.55, low=True)
    where = {"mid_utc": "2026-10-12T21:00:00.000000+00:00", "azimuth_deg": 100, "hour_angle_h": 1}
    for frame_id in [*world["steady"], world["soft"]]:
        _sky(conn, frame_id, altitude_deg=60.0, **where)
    _sky(conn, low, altitude_deg=35.0, **where)
    _written(world)
    key = _groups(api)[0]["key"]
    by_value = {"measure": "altitude", "enabled": True, "kind": "value", "comparison": "<",
                "amount": 40}  # fmt: skip
    api.put(DRAFT, params={"key": key}, json={"rules": [by_value], "expression": None})
    verdicts = _frame(_detail(api, key), low)["draft_verdicts"]
    assert [(v["rule"], v["value"], v["bound"]) for v in verdicts] == [("altitude", 35.0, 40.0)]
    by_mark = by_value | {"amount": None}
    api.put(DRAFT, params={"key": key}, json={"rules": [by_mark], "expression": None})
    verdicts = _frame(_detail(api, key), low)["draft_verdicts"]
    assert [(v["rule"], v["value"], v["bound"]) for v in verdicts] == [("altitude", 35.0, None)]


def test_a_frame_discarded_by_one_row_stays_discarded_at_the_limit_of_the_next(api, world):
    # SNR median 20.4, Qn 0.4: bound 19.4, at the limit up to 19.8
    edge = world["shots"].shot(world["rig"], world["obj"], fwhm=4.5, snr=19.6)
    _written(world)
    body = _detail(api, _groups(api)[0]["key"])
    frame = _frame(body, edge)
    assert [(v["rule"], v["at_limit"]) for v in frame["verdicts"]] == [
        ("fwhm", False), ("snr", True)]  # fmt: skip
    assert frame["state"] == "discard"
