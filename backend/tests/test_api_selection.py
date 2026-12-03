"""Le rotte della Selezione dei frame (selezione.md, passo 40.1 C2b): gruppi per notte, il gruppo
coi frame e le soglie, Scarta/Tieni, bozza, Applica, Annulla, Ripristina; leggono lo scritto."""

import pytest
from fastapi.testclient import TestClient

from astrolog.api.app import create_app
from astrolog.selection import rewrite
from test_selection_rewrite import _object, _rig, _Shots


@pytest.fixture
def world(conn):
    shots, rig, obj = _Shots(conn), _rig(conn), _object(conn, "m31")
    steady = shots.steady(rig, obj)
    soft = shots.shot(rig, obj, fwhm=4.0)
    rewrite.rewrite(conn)
    conn.commit()
    return {"steady": steady, "soft": soft}


@pytest.fixture
def api(db_path):
    with TestClient(create_app(db_path), base_url="http://localhost") as client:
        yield client


def _group(api):
    groups = api.get("/api/v1/selection/groups").json()["groups"]
    assert len(groups) == 1
    return groups[0]


def _detail(api, key):
    return api.get("/api/v1/selection/group", params={"key": key}).json()


def test_the_groups_say_how_many_frames_and_how_many_to_discard(api, world):
    group = _group(api)
    assert (group["frames"], group["measured"], group["discard"]) == (12, 12, 1)
    assert group["draft_discard"] is None
    assert group["exposure_s"] == 300.0


def test_the_group_brings_its_frames_rows_and_stats(api, world):
    body = _detail(api, _group(api)["key"])
    soft = next(f for f in body["frames"] if f["id"] == world["soft"])
    assert soft["state"] == "discard"
    assert [v["rule"] for v in soft["verdicts"]] == ["fwhm"]
    fwhm = next(r for r in body["rules"] if r["measure"] == "fwhm")
    assert (fwhm["enabled"], fwhm["kind"], fwhm["origin"]) == (True, "relative", "start")
    assert fwhm["bound"] == soft["verdicts"][0]["bound"]
    stats = next(s for s in body["stats"] if s["measure"] == "fwhm")
    assert stats["n"] == 12


def test_each_row_and_the_formula_say_how_many_they_discard(api, world):
    """Tavola, «scarta N» per riga: le righe dei motivi gia' scritte, della bozza se c'e'."""
    key = _group(api)["key"]
    fwhm = next(r for r in _detail(api, key)["rules"] if r["measure"] == "fwhm")
    assert fwhm["discards"] == 1
    api.put("/api/v1/selection/group/draft", params={"key": key},
            json={"rules": [], "expression": {"text": "SNR < 20,05", "enabled": True}})  # fmt: skip
    body = _detail(api, key)
    assert body["expression_discards"] == 2  # the first steady one and the soft one, SNR 20
    assert next(r for r in body["rules"] if r["measure"] == "snr")["discards"] == 0


def test_a_row_changed_for_the_group_says_so_and_brings_the_setups_start(api, world):
    key = _group(api)["key"]
    fwhm = next(r for r in _detail(api, key)["rules"] if r["measure"] == "fwhm")
    assert fwhm["changed"] is False
    assert fwhm["setup"] == {"enabled": True, "kind": "relative", "comparison": ">",
                             "amount": 2.5}  # fmt: skip
    tight = {"measure": "fwhm", "enabled": True, "kind": "value", "comparison": ">",
             "amount": 0.1}  # fmt: skip
    api.put("/api/v1/selection/group/draft", params={"key": key},
            json={"rules": [tight], "expression": None})  # fmt: skip
    fwhm = next(r for r in _detail(api, key)["rules"] if r["measure"] == "fwhm")
    assert (fwhm["changed"], fwhm["setup"]["kind"]) == (True, "relative")


def test_a_fwhm_value_under_the_setups_floor_says_it_would_take_all(api, conn):
    shots, rig, obj = _Shots(conn), _rig(conn), _object(conn, "m42")
    ids = shots.steady(rig, obj)
    conn.execute(
        "INSERT INTO pipeline_solutions (frame_id, outcome, ra_deg, dec_deg, scale_arcsec_px,"
        " tried_at) SELECT id, 'solved', 10, 20, 1.0, 'ora' FROM frames"
    )
    conn.executemany(
        "INSERT INTO pipeline_sky (frame_id, solved, fwhm_arcsec, hfd_arcsec, computed_at)"
        " VALUES (?, 1, 2.5, 2.0, 'ora')",
        [(i,) for i in ids],
    )
    rewrite.rewrite(conn)
    conn.commit()
    key = _group(api)["key"]
    floor = _group(api)["floor_arcsec"]
    assert floor is not None
    low = {"measure": "fwhm", "enabled": True, "kind": "value", "comparison": ">",
           "amount": floor / 2}  # fmt: skip
    api.put("/api/v1/selection/group/draft", params={"key": key},
            json={"rules": [low], "expression": None})  # fmt: skip
    fwhm = next(r for r in _detail(api, key)["rules"] if r["measure"] == "fwhm")
    assert fwhm["below_floor"] is True
    snr = next(r for r in _detail(api, key)["rules"] if r["measure"] == "snr")
    assert snr["below_floor"] is False


def test_a_row_switched_off_still_says_the_bound_it_would_have(api, world):
    """Tavola: la riga spenta mostra nel campo la soglia che varrebbe; i frame non la sentono."""
    key = _group(api)["key"]
    off = {"measure": "fwhm", "enabled": False, "kind": "relative", "comparison": ">",
           "amount": 2.5}  # fmt: skip
    api.put("/api/v1/selection/group/draft", params={"key": key},
            json={"rules": [off], "expression": None})  # fmt: skip
    fwhm = next(r for r in _detail(api, key)["rules"] if r["measure"] == "fwhm")
    assert (fwhm["enabled"], fwhm["discards"]) == (False, 0)
    assert fwhm["bound"] is not None


def test_the_group_says_how_many_the_rules_alone_discard(api, world):
    """Tavola, «N da scartare per le soglie applicate»: senza gli scarti a mano."""
    api.put(f"/api/v1/selection/frames/{world['steady'][0]}/choice", json={"choice": "discard"})
    group = _group(api)
    assert (group["discard"], group["discard_by_rules"]) == (2, 1)


def test_a_formula_is_checked_without_writing(api, world):
    answer = api.get("/api/v1/selection/expression", params={"text": "FWHM / > 0,012"})
    assert answer.status_code == 200
    assert answer.json() == {"problem": "missing_operand", "word": ">"}
    ok = api.get("/api/v1/selection/expression", params={"text": "FWHM > 3"}).json()
    assert ok == {"problem": None, "word": ""}
    assert _group(api)["has_draft"] is False


def test_a_silent_row_says_why(api, conn):
    shots, rig, obj = _Shots(conn), _rig(conn), _object(conn, "m42")
    shots.steady(rig, obj, n=8)
    rewrite.rewrite(conn)
    conn.commit()
    body = _detail(api, _group(api)["key"])
    fwhm = next(r for r in body["rules"] if r["measure"] == "fwhm")
    assert (fwhm["bound"], fwhm["silent"]) == (None, "few_frames")


def test_the_hand_choice_is_written_and_wins(api, world):
    answer = api.put(f"/api/v1/selection/frames/{world['soft']}/choice", json={"choice": "keep"})
    assert answer.status_code == 200
    assert answer.json()["state"] == "kept_by_hand"
    assert _group(api)["discard"] == 0
    answer = api.put(f"/api/v1/selection/frames/{world['soft']}/choice", json={"choice": None})
    assert answer.json()["state"] == "discard"


def test_a_choice_on_a_frame_outside_the_selection_is_a_404(api, world):
    answer = api.put("/api/v1/selection/frames/999/choice", json={"choice": "keep"})
    assert (answer.status_code, answer.json()["detail"]) == (404, "frame_not_found")


def test_a_draft_counts_beside_and_apply_makes_it_the_rule(api, world):
    key = _group(api)["key"]
    off = {"measure": "fwhm", "enabled": False, "kind": "relative", "comparison": ">",
           "amount": 2.5}  # fmt: skip
    answer = api.put("/api/v1/selection/group/draft", params={"key": key},
                     json={"rules": [off], "expression": None})  # fmt: skip
    assert answer.status_code == 200
    group = _group(api)
    assert (group["discard"], group["draft_discard"], group["has_draft"]) == (1, 0, True)
    assert answer.json() == group  # la risposta e' il gruppo dopo la bozza
    answer = api.post("/api/v1/selection/group/apply", params={"key": key})
    assert (answer.status_code, answer.json()["discard"]) == (200, 0)
    group = _group(api)
    assert (group["discard"], group["draft_discard"], group["has_draft"]) == (0, None, False)
    fwhm = next(r for r in _detail(api, key)["rules"] if r["measure"] == "fwhm")
    assert (fwhm["enabled"], fwhm["origin"]) == (False, "group")


def test_cancel_drops_the_draft_and_restore_goes_back_to_the_starts(api, world):
    key = _group(api)["key"]
    off = {"measure": "fwhm", "enabled": False, "kind": "relative", "comparison": ">",
           "amount": 2.5}  # fmt: skip
    api.put("/api/v1/selection/group/draft", params={"key": key},
            json={"rules": [off], "expression": None})  # fmt: skip
    assert api.delete("/api/v1/selection/group/draft", params={"key": key}).status_code == 200
    assert _group(api)["has_draft"] is False
    api.put("/api/v1/selection/group/draft", params={"key": key},
            json={"rules": [off], "expression": None})  # fmt: skip
    api.post("/api/v1/selection/group/apply", params={"key": key})
    assert api.delete("/api/v1/selection/group/rules", params={"key": key}).status_code == 200
    assert _group(api)["discard"] == 1


def test_a_formula_that_does_not_read_is_refused_with_the_problem(api, world):
    key = _group(api)["key"]
    wrong = {"rules": [], "expression": {"text": "FWHM >", "enabled": True}}
    answer = api.put("/api/v1/selection/group/draft", params={"key": key}, json=wrong)
    assert answer.status_code == 422
    assert answer.json()["detail"] == {"code": "expression", "problem": "ends_early", "word": ""}


def test_a_formula_in_the_draft_discards_after_apply(api, world):
    key = _group(api)["key"]
    api.put("/api/v1/selection/group/draft", params={"key": key},
            json={"rules": [], "expression": {"text": "SNR < 20,05", "enabled": True}})  # fmt: skip
    assert _group(api)["draft_discard"] == 2  # the soft one by FWHM, the first by the formula
    api.post("/api/v1/selection/group/apply", params={"key": key})
    body = _detail(api, key)
    assert body["expression"] == {"text": "SNR < 20,05", "enabled": True, "origin": "group"}


@pytest.mark.parametrize(
    "rule",
    [
        {"measure": "eccentricity", "enabled": True, "kind": "relative", "comparison": "<",
         "amount": 2.5},
        {"measure": "altitude", "enabled": True, "kind": "value", "comparison": ">",
         "amount": None},
        {"measure": "hfd", "enabled": True, "kind": "value", "comparison": ">", "amount": 3},
        {"measure": "fwhm", "enabled": True, "kind": "relative", "comparison": ">",
         "amount": None},
    ],
)  # fmt: skip
def test_a_row_the_rules_do_not_allow_is_refused(api, world, rule):
    key = _group(api)["key"]
    answer = api.put("/api/v1/selection/group/draft", params={"key": key},
                     json={"rules": [rule], "expression": None})  # fmt: skip
    assert answer.status_code == 422
    assert answer.json()["detail"]["code"] == "rule_not_allowed"


def test_the_rows_and_the_formula_go_into_the_answers_file_and_come_back(api, world, tmp_path):
    """Dichiarato: le soglie e la formula si esportano e tornano su un database nuovo (ADR 0017)."""
    from astrolog.db.connect import connect, create_database
    from astrolog.spine import backup

    key = _group(api)["key"]
    off = {"measure": "fwhm", "enabled": False, "kind": "relative", "comparison": ">",
           "amount": 2.5}  # fmt: skip
    api.put("/api/v1/selection/group/draft", params={"key": key},
            json={"rules": [off], "expression": {"text": "SNR < 3", "enabled": True}})  # fmt: skip
    api.post("/api/v1/selection/group/apply", params={"key": key})
    fresh = tmp_path / "nuovo.db"
    create_database(fresh)
    with connect(fresh) as other:
        source = connect(api.app.state.db_path)
        data = backup.collect(source, this_machine=True)
        source.close()
        backup.restore(other, data)
        assert other.execute("SELECT COUNT(*) FROM selection_rules").fetchone()[0] == 1
        assert other.execute("SELECT text FROM selection_formulas").fetchone()[0] == "SNR < 3"


def test_the_groups_of_the_nights_asked(api, conn):
    shots, rig, obj = _Shots(conn), _rig(conn), _object(conn, "m31")
    conn.execute(
        "INSERT INTO sites (name, latitude, longitude, timezone, is_default, created_at)"
        " VALUES ('Casa', 45.5, 11.5, 'Europe/Rome', 1, 'ora')"
    )
    conn.execute(
        "INSERT INTO nights (site_id, night_date, created_at) VALUES (1, '2026-10-12', 'ora')"
    )
    frame = shots.shot(rig, obj)
    conn.execute("UPDATE frames SET night_id = 1 WHERE id = ?", (frame,))
    rewrite.rewrite(conn)
    conn.commit()
    asked = api.get("/api/v1/selection/groups", params={"night": "2026-10-12"})
    assert (asked.status_code, len(asked.json()["groups"])) == (200, 1)
    other = api.get("/api/v1/selection/groups", params={"night": "2026-10-13"})
    assert other.json()["groups"] == []
    assert api.get("/api/v1/selection/groups", params={"night": "ieri"}).status_code == 422


def test_a_row_twice_in_the_draft_is_refused(api, world):
    key = _group(api)["key"]
    off = {"measure": "fwhm", "enabled": False, "kind": "relative", "comparison": ">",
           "amount": 2.5}  # fmt: skip
    answer = api.put("/api/v1/selection/group/draft", params={"key": key},
                     json={"rules": [off, off], "expression": None})  # fmt: skip
    assert answer.status_code == 422
    assert answer.json()["detail"] == {"code": "rule_repeated", "measure": "fwhm"}


def test_a_draft_without_a_formula_keeps_the_drafts_formula(api, world):
    key = _group(api)["key"]
    off = {"measure": "fwhm", "enabled": False, "kind": "relative", "comparison": ">",
           "amount": 2.5}  # fmt: skip
    formula = {"text": "SNR < 3", "enabled": True}
    api.put("/api/v1/selection/group/draft", params={"key": key},
            json={"rules": [], "expression": formula})  # fmt: skip
    api.put("/api/v1/selection/group/draft", params={"key": key},
            json={"rules": [off], "expression": None})  # fmt: skip
    assert _detail(api, key)["expression"]["text"] == "SNR < 3"


def test_rows_restored_from_the_file_judge_at_once(api, world, tmp_path):
    """Un ripristino scrive soglie dichiarate: chi scrive riscrive la selezione (ADR 0017)."""
    from astrolog.db.connect import connect
    from astrolog.spine import backup

    key = _group(api)["key"]
    off = {"measure": "fwhm", "enabled": False, "kind": "relative", "comparison": ">",
           "amount": 2.5}  # fmt: skip
    api.put("/api/v1/selection/group/draft", params={"key": key},
            json={"rules": [off], "expression": None})  # fmt: skip
    api.post("/api/v1/selection/group/apply", params={"key": key})
    source = connect(api.app.state.db_path)
    data = backup.collect(source, this_machine=True)
    source.execute("DELETE FROM selection_rules")
    source.commit()
    source.close()
    api.delete("/api/v1/selection/group/rules", params={"key": key})
    assert _group(api)["discard"] == 1
    target = connect(api.app.state.db_path)
    backup.restore(target, data)
    target.close()
    assert _group(api)["discard"] == 0


def test_an_unknown_group_is_a_404(api, world):
    for key in ('["a","b","c"]', "non e' una chiave"):
        answer = api.get("/api/v1/selection/group", params={"key": key})
        assert (answer.status_code, answer.json()["detail"]) == (404, "group_not_found")


@pytest.fixture
def on_disk(conn, tmp_path):
    """Il mondo dei file di `test_selection_files`, scritto per le rotte."""
    from test_selection_files import world as files_world

    found = files_world.__wrapped__(conn, tmp_path)
    conn.commit()
    return found


def test_move_then_return_through_the_routes(api, on_disk):
    frame_id = on_disk["ids"][0]
    answer = api.post("/api/v1/selection/frames/move", json={"frame_ids": [frame_id, 999]})
    assert answer.status_code == 200
    body = answer.json()
    assert (body["done"], body["size_bytes"], body["folders"]) == ([frame_id], 100, 1)
    assert body["failed"] == [{"frame_id": 999, "reason": "not_in_selection"}]
    detail = _detail(api, _group(api)["key"])
    assert next(f for f in detail["frames"] if f["id"] == frame_id)["in_scartate"] is True
    answer = api.post("/api/v1/selection/frames/return", json={"frame_ids": [frame_id]})
    assert answer.json()["done"] == [frame_id]
    assert (on_disk["root"] / "M31/notte/L_00.fits").is_file()


def test_the_deletion_plan_says_the_trash_and_a_changed_one_stops(api, on_disk, monkeypatch):
    from astrolog.selection import trash

    monkeypatch.setattr(trash, "has_trash", lambda folder, total: False)
    frame_id, root_id = on_disk["ids"][0], on_disk["root_id"]
    api.post("/api/v1/selection/frames/move", json={"frame_ids": [frame_id]})
    plan = api.post("/api/v1/selection/frames/deletion-plan", json={"frame_ids": [frame_id]})
    body = plan.json()
    assert (body["frames"], body["size_bytes"]) == ([frame_id], 100)
    assert body["trash"] == [{"root_id": root_id, "trash": False}]
    assert (body["forever"], body["folders"][0]["size_bytes"]) == (1, 100)
    assert body["folders"][0]["path"].replace("\\", "/").endswith("archivio/scartate/M31/notte")
    said = {"frame_ids": [frame_id], "trash": [{"root_id": root_id, "trash": True}]}
    answer = api.post("/api/v1/selection/frames/delete", json=said)
    assert answer.status_code == 409
    assert answer.json()["detail"]["code"] == "trash_changed"
    said["trash"][0]["trash"] = False
    answer = api.post("/api/v1/selection/frames/delete", json=said)
    assert (answer.json()["done"], answer.json()["to_trash"]) == ([frame_id], 0)
    assert answer.json()["forever"] == 1
