"""Le partenze della Selezione in Impostazioni (selezione.md, passo 40.1 C4c): per setup e filtro,
la formula per setup; i gruppi le seguono finche' la pagina non le cambia per un gruppo."""

import pytest
from fastapi.testclient import TestClient

from astrolog.api.app import create_app
from astrolog.selection import rewrite, starts
from test_selection_rewrite import _object, _rig, _Shots

STARTS = "/api/v1/selection/starts"
TIGHT = {"measure": "fwhm", "enabled": True, "kind": "relative", "comparison": ">", "amount": 0.5}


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


def _setup(api):
    setups = api.get(STARTS).json()["setups"]
    assert len(setups) == 1
    return setups[0]


def _where(api):
    s = _setup(api)
    return {"rig": s["key"], "filter": s["filters"][0]["key"]}


def _rows(api):
    return api.get(f"{STARTS}/rows", params=_where(api)).json()


def _row(body, measure):
    return next(r for r in body["rules"] if r["measure"] == measure)


def _group(api):
    return api.get("/api/v1/selection/groups").json()["groups"][0]


def _group_row(api, measure):
    key = _group(api)["key"]
    rules = api.get("/api/v1/selection/group", params={"key": key}).json()["rules"]
    return next(r for r in rules if r["measure"] == measure)


def test_each_setup_with_its_filters_and_the_starts_of_the_code(api, world):
    setup = _setup(api)
    assert setup["name"]
    assert setup["changed"] is False
    assert len(setup["filters"]) == 1
    body = _rows(api)
    assert [r["measure"] for r in body["rules"]][:4] == ["fwhm", "eccentricity", "stars", "snr"]
    fwhm = _row(body, "fwhm")
    assert (fwhm["enabled"], fwhm["kind"], fwhm["amount"], fwhm["changed"]) == (
        True, "relative", 2.5, False)  # fmt: skip
    assert fwhm["start"] == {"enabled": True, "kind": "relative", "comparison": ">",
                             "amount": 2.5}  # fmt: skip
    assert _row(body, "altitude")["amount"] is None
    assert body["object_low"] == {"extended_deg": 30.0, "star_deg": 45.0}
    assert body["expression"] is None


def test_a_start_saved_here_judges_every_group_that_follows_it(api, world):
    assert _group(api)["discard"] == 1
    out = api.put(f"{STARTS}/rule", params=_where(api), json=TIGHT)
    assert out.status_code == 200
    assert _row(out.json(), "fwhm")["changed"] is True
    assert _setup(api)["changed"] is True
    row = _group_row(api, "fwhm")
    assert (row["origin"], row["amount"], row["changed"]) == ("setup", 0.5, False)
    assert _group(api)["discard"] > 1  # rejudged at once, no Applica


def test_a_start_put_back_to_the_codes_leaves_no_row(api, world):
    api.put(f"{STARTS}/rule", params=_where(api), json=TIGHT)
    back = TIGHT | {"amount": 2.5}
    body = api.put(f"{STARTS}/rule", params=_where(api), json=back).json()
    assert _row(body, "fwhm")["changed"] is False
    assert _setup(api)["changed"] is False
    assert _group_row(api, "fwhm")["origin"] == "start"


def test_a_group_changed_on_the_page_keeps_its_own_row(api, world):
    key = _group(api)["key"]
    own = TIGHT | {"amount": 3.5}
    api.put("/api/v1/selection/group/draft", params={"key": key},
            json={"rules": [own], "expression": None})  # fmt: skip
    api.post("/api/v1/selection/group/apply", params={"key": key})
    api.put(f"{STARTS}/rule", params=_where(api), json=TIGHT)
    row = _group_row(api, "fwhm")
    assert (row["origin"], row["amount"], row["changed"]) == ("group", 3.5, True)
    assert row["setup"]["amount"] == 0.5  # Ripristina brings the new start


def test_the_setups_formula_judges_every_filter(api, world):
    where = _where(api)
    body = api.put(f"{STARTS}/expression", params=where,
                   json={"text": "SNR < 20,05", "enabled": True}).json()  # fmt: skip
    assert body["expression"] == {"text": "SNR < 20,05", "enabled": True}
    detail = api.get("/api/v1/selection/group", params={"key": _group(api)["key"]}).json()
    assert detail["expression"]["origin"] == "setup"
    assert detail["expression_discards"] == 2
    gone = api.put(f"{STARTS}/expression", params=where, json={"text": " ", "enabled": False})
    assert gone.json()["expression"] is None
    assert _setup(api)["changed"] is False


def test_a_formula_that_does_not_read_is_not_saved(api, world):
    out = api.put(f"{STARTS}/expression", params=_where(api),
                  json={"text": "FWHM >", "enabled": True})  # fmt: skip
    assert out.status_code == 422
    assert out.json()["detail"]["code"] == "expression"
    assert _rows(api)["expression"] is None


def test_rimetti_brings_every_filter_and_the_formula_back_to_the_starts(api, world):
    where = _where(api)
    api.put(f"{STARTS}/rule", params=where, json=TIGHT)
    api.put(f"{STARTS}/expression", params=where, json={"text": "SNR < 1", "enabled": True})
    out = api.delete(STARTS, params={"rig": where["rig"]})
    assert out.status_code == 200
    assert out.json()["setups"][0]["changed"] is False
    assert _row(_rows(api), "fwhm")["changed"] is False
    assert _group(api)["discard"] == 1


def test_a_row_the_rules_do_not_allow_is_refused_here_too(api, world):
    down = TIGHT | {"measure": "eccentricity", "comparison": "<"}
    out = api.put(f"{STARTS}/rule", params=_where(api), json=down)
    assert out.status_code == 422
    assert out.json()["detail"] == {"code": "rule_not_allowed", "measure": "eccentricity"}


def test_an_unknown_setup_or_filter_is_a_404(api, world):
    where = _where(api)
    for bad in ({**where, "rig": "nessuno"}, {**where, "filter": "nessuno"}):
        out = api.get(f"{STARTS}/rows", params=bad)
        assert (out.status_code, out.json()["detail"]) == (404, "setup_not_found")
        assert api.put(f"{STARTS}/rule", params=bad, json=TIGHT).status_code == 404
    assert api.delete(STARTS, params={"rig": "nessuno"}).status_code == 404


def test_no_setup_before_the_first_light(api):
    assert api.get(STARTS).json() == {"setups": []}


def test_setups_by_name_the_unnamed_last_each_with_its_own_filters(conn, monkeypatch):
    shots, obj = _Shots(conn), _object(conn, "m31")
    rigs = [_rig(conn) for _ in range(3)]
    for rig in rigs:
        shots.steady(rig, obj)
    rewrite.rewrite(conn)
    conn.execute("UPDATE selection_groups SET arcsec = 1 WHERE rig_id = ?", (rigs[2],))
    named = {rigs[0]: None, rigs[1]: "B", rigs[2]: "A"}  # names against the keys' order
    monkeypatch.setattr(starts, "titles", lambda conn: named)
    found = starts.setups(conn)
    assert [s["name"] for s in found] == ["A", "B", None]
    assert [len(s["filters"]) for s in found] == [1, 1, 1]
    assert [s["filters"][0]["arcsec"] for s in found] == [True, False, False]


def test_a_row_equal_to_the_start_is_no_change(conn, world):
    rig_key, filter_key = conn.execute(
        "SELECT rig_key, filter_key FROM selection_groups"
    ).fetchone()
    conn.execute(
        "INSERT INTO selection_rules VALUES (?, ?, '', 0, 'fwhm', 1, 'relative', '>', 2.5)",
        (rig_key, filter_key),
    )  # as a restored answers file may write it
    rows = {r["measure"]: r for r in starts.starts(conn, rig_key, filter_key).rules}
    assert (rows["fwhm"]["changed"], rows["fwhm"]["amount"]) == (False, 2.5)
