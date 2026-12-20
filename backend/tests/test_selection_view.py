"""La pagina della Selezione per le notti scelte (selezione.md, passo 40.1 C4): il calendario, il
resoconto per oggetto e setup, «Da scartare», cosa resta, «In scartate» per cartella, le linguette
dei filtri e i frame del grafico; somme di righe scritte, nessuna soglia rifatta."""

import pytest
from fastapi.testclient import TestClient

from astrolog.api.app import create_app
from astrolog.selection import files, gestures, rewrite, view
from conftest import add_folder, put_file
from test_selection_rewrite import _object, _rig, _Shots

N1, N2 = "2026-10-05", "2026-10-12"


def _night(conn, date):
    conn.execute(
        "INSERT INTO nights (site_id, night_date, created_at) VALUES (1, ?, 'ora')", (date,)
    )
    return conn.execute("SELECT MAX(id) FROM nights").fetchone()[0]


@pytest.fixture
def world(conn, tmp_path):
    """M31 senza filtro, 300 s: 11 frame la prima notte e uno sfocato la seconda; M42 tre frame la
    seconda. File veri su una radice, 100 byte ciascuno."""
    conn.execute(
        "INSERT INTO sites (name, latitude, longitude, timezone, is_default, created_at)"
        " VALUES ('Casa', 45.5, 11.5, 'Europe/Rome', 1, 'ora')"
    )
    first, second = _night(conn, N1), _night(conn, N2)
    root = tmp_path / "archivio"
    root_id = add_folder(conn, root)
    shots, rig = _Shots(conn), _rig(conn)
    m31, m42 = _object(conn, "m31"), _object(conn, "m42")
    steady = shots.steady(rig, m31)
    soft = shots.shot(rig, m31, fwhm=4.0)
    other = [shots.shot(rig, m42, fwhm=2.5 + i / 100) for i in range(3)]
    placed = [(f, first, "M31") for f in steady] + [(soft, second, "M31")]
    placed += [(f, second, "M42") for f in other]
    for i, (frame_id, night, folder) in enumerate(placed):
        conn.execute("UPDATE frames SET night_id = ? WHERE id = ?", (night, frame_id))
        rel = f"{folder}/L_{i:02}.fits"
        put_file(conn, frame_id, root_id, rel)
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_bytes(b"x" * 100)
        conn.execute("UPDATE pipeline_files SET size = 100 WHERE frame_id = ?", (frame_id,))
    rewrite.rewrite(conn)
    conn.commit()
    return {"steady": steady, "soft": soft, "other": other, "root": root}


@pytest.fixture
def api(db_path):
    with TestClient(create_app(db_path), base_url="http://localhost") as client:
        yield client


def _view(conn, *nights):
    """La pagina chiamata diretta: la rotta gira in un altro filo, che mutmut non lega."""
    body = view.view(conn, list(nights))
    assert body is not None
    return body


def _chart(conn, tab, *nights):
    """I frame di una linguetta, chiamati diretti come `_view`."""
    body = view.chart(conn, list(nights), tab)
    assert body is not None
    return body


def test_the_calendar_has_every_night_with_frames_and_the_last_is_chosen(conn, world):
    body = _view(conn)
    assert body["nights"] == [{"date": N1, "frames": 11}, {"date": N2, "frames": 4}]
    assert body["chosen"] == [N2]


def test_the_summary_counts_kept_frames_and_hours_per_object_and_setup(conn, world):
    body = _view(conn, N1, N2)
    assert body["chosen"] == [N1, N2]
    m31 = next(b for b in body["blocks"] if b["object_key"] == "m31")
    (row,) = m31["rows"]
    assert (row["kept"], row["frames"], row["kept_s"], row["total_s"]) == (11, 12, 3300.0, 3600.0)
    assert (row["shows_exposure"], row["shows_gain"]) == (False, False)
    m42 = next(b for b in body["blocks"] if b["object_key"] == "m42")
    assert (m42["rows"][0]["kept"], m42["rows"][0]["frames"]) == (3, 3)


def test_two_setups_with_the_same_title_are_two_blocks(world, conn):
    """Stessa ottica, focale col riduttore: stesso titolo a schermo, due setup."""
    optics = conn.execute("SELECT optics_id FROM rigs").fetchone()[0]
    conn.execute(
        "INSERT INTO rigs (focal_mm, optics_id, detected, created_at) VALUES (448, ?, 1, 'ora')",
        (optics,),
    )
    rig = conn.execute("SELECT MAX(id) FROM rigs").fetchone()[0]
    m31 = conn.execute("SELECT id FROM objects WHERE catalog_slug = 'm31'").fetchone()[0]
    shots = _Shots(conn)
    shots.n = 100  # the world's fingerprints are s1..s15
    frame = shots.shot(rig, m31)
    conn.execute("UPDATE frames SET night_id = 1 WHERE id = ?", (frame,))
    rewrite.rewrite(conn)
    conn.commit()
    blocks = [b for b in _view(conn, N1)["blocks"] if b["object_key"] == "m31"]
    assert sorted(b["rows"][0]["frames"] for b in blocks) == [1, 11]


def test_discard_and_what_remains_for_stacking(conn, world):
    body = _view(conn, N1, N2)
    discard = body["discard"]
    assert (discard["frames"], discard["seconds"], discard["size_bytes"]) == (1, 300.0, 100)
    assert (discard["by_hand"], discard["frame_ids"]) == (0, [world["soft"]])
    assert [(f["filter_name"], f["frames"]) for f in discard["by_filter"]] == [(None, 1)]
    (folder,) = discard["folders"]
    assert folder["path"].replace("\\", "/").endswith("archivio/M31")
    assert folder["to"].replace("\\", "/").endswith("archivio/scartate/M31")
    remain = body["remain"]
    assert (remain["frames"], remain["seconds"], remain["total_s"]) == (14, 4200.0, 4500.0)
    assert remain["total_frames"] == 15
    assert remain["not_measured"] == 0


def test_a_hand_choice_counts_by_hand(world, conn):
    gestures.set_choice(conn, world["other"][0], gestures.Choice.DISCARD, "ora")
    conn.commit()
    discard = _view(conn, N2)["discard"]
    assert (discard["frames"], discard["by_hand"]) == (2, 1)


def test_a_frame_in_scartate_is_neither_kept_nor_to_discard(world, conn):
    files.move_out(conn, [world["soft"]], "ora")
    conn.commit()
    body = _view(conn, N2)
    assert body["discard"]["frames"] == 0
    aside = body["aside"]
    assert (aside["frames"], aside["size_bytes"], aside["frame_ids"]) == (1, 100, [world["soft"]])
    (folder,) = aside["folders"]
    assert folder["path"].replace("\\", "/").endswith("archivio/scartate/M31")
    assert folder["came_from"].replace("\\", "/").endswith("archivio/M31")
    assert folder["frame_ids"] == [world["soft"]]
    m31 = next(b for b in body["blocks"] if b["object_key"] == "m31")
    assert (m31["rows"][0]["kept"], m31["rows"][0]["frames"]) == (0, 1)


def test_one_tab_per_filter_and_exposure_with_both_objects(conn, world):
    (tab,) = _view(conn, N1, N2)["tabs"]
    assert (tab["filter_name"], tab["exposure_s"], tab["frames"]) == (None, 300.0, 15)
    assert len(tab["groups"]) == 2


def test_the_chart_has_the_frames_of_the_chosen_nights_with_their_group(conn, world):
    tab = _view(conn, N2)["tabs"][0]["key"]
    body = _chart(conn, tab, N2)
    assert {f["id"] for f in body["frames"]} == {world["soft"], *world["other"]}
    assert len(body["groups"]) == 2
    soft = next(f for f in body["frames"] if f["id"] == world["soft"])
    (verdict,) = soft["verdicts"]
    assert (verdict["rule"], verdict["comparison"]) == ("fwhm", ">")
    assert soft["group"] in {g["key"] for g in body["groups"]}
    rules = next(g for g in body["groups"] if g["key"] == soft["group"])["rules"]
    assert next(r for r in rules if r["measure"] == "fwhm")["discards"] == 1


def test_an_unknown_tab_is_a_404(api, world):
    answer = api.get("/api/v1/selection/frames", params={"night": [N2], "tab": "[1]"})
    assert (answer.status_code, answer.json()["detail"]["code"]) == (404, "tab_not_found")


def test_the_frames_start_is_in_the_sites_zone(world, conn):
    conn.execute(
        "UPDATE frames SET date_obs = '2026-10-12T21:00:00' WHERE id = ?", (world["soft"],)
    )
    conn.commit()
    tab = _view(conn, N2)["tabs"][0]["key"]
    body = _chart(conn, tab, N2)
    soft = next(f for f in body["frames"] if f["id"] == world["soft"])
    assert soft["start"] == "2026-10-12T23:00:00+02:00"


def test_the_chart_keeps_the_true_order_across_the_clock_change(world, conn):
    """25/10/2026 a Roma: 00:30Z e' 02:30+02:00, 01:10Z e' 02:10+01:00; l'ora locale mente. Il
    primo scatto ha l'id piu' alto: conta l'ora, non l'ordine d'inserimento."""
    later, first = world["other"][0], world["other"][1]
    conn.execute("UPDATE frames SET date_obs = '2026-10-25T00:30:00' WHERE id = ?", (first,))
    conn.execute("UPDATE frames SET date_obs = '2026-10-25T01:10:00' WHERE id = ?", (later,))
    conn.commit()
    tab = _view(conn, N2)["tabs"][0]["key"]
    ids = [f["id"] for f in _chart(conn, tab, N2)["frames"]]
    assert ids.index(first) < ids.index(later)


def test_a_frame_without_a_start_comes_first_in_the_chart(world, conn):
    """Senza DATE-OBS l'ora e' vuota: il frame va in testa, poi gli altri per ora."""
    soft, (late, early, bare) = world["soft"], world["other"]
    for frame_id, at in ((soft, "21:00"), (late, "22:00"), (early, "21:30"), (bare, None)):
        stamp = None if at is None else f"2026-10-12T{at}:00"
        conn.execute("UPDATE frames SET date_obs = ? WHERE id = ?", (stamp, frame_id))
    conn.commit()
    tab = _view(conn, N2)["tabs"][0]["key"]
    assert [f["id"] for f in _chart(conn, tab, N2)["frames"]] == [bare, soft, early, late]


def test_the_chart_of_a_tab_holds_every_group_of_it_in_the_nights(world, conn):
    """Due gruppi nella linguetta di N2 (M31 sfocato, M42): i frame di entrambi, non dell'ultimo."""
    tab = _view(conn, N2)["tabs"][0]["key"]
    body = _chart(conn, tab, N2)
    assert sorted(len([f for f in body["frames"] if f["group"] == g["key"]])
                  for g in body["groups"]) == [1, 3]  # fmt: skip


def test_the_chart_has_the_airmass_of_the_sky(world, conn):
    conn.execute(
        "INSERT INTO pipeline_sky (frame_id, solved, mid_utc, altitude_deg, airmass, azimuth_deg,"
        " hour_angle_h, computed_at) VALUES (?, 0, '2026-10-12T21:00:00.000000+00:00', 30, 1.99,"
        " 100, 1, 'ora')",
        (world["soft"],),
    )
    conn.commit()
    tab = _view(conn, N2)["tabs"][0]["key"]
    soft = next(f for f in _chart(conn, tab, N2)["frames"] if f["id"] == world["soft"])
    assert soft["values"]["airmass"] == 1.99
