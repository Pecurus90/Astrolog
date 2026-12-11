"""I file della Selezione (selezione.md, "I file" e "Le ore", passo 40.1 C3): Sposta in «scartate»
con lo stesso percorso, Riporta indietro, Elimina dal disco col cestino saputo prima; mai
sovrascrivere; la riga del file resta la stessa, e il frame tolto lo dice."""

import os

import pytest

from astrolog.pipeline.reading import scan_once
from astrolog.selection import aside, files, hours, rewrite, trash
from astrolog.selection.disk import Failure
from conftest import absorb_folder, add_folder, one, put_file, write_light
from test_selection_rewrite import _object, _rig, _Shots


@pytest.fixture
def world(conn, tmp_path):
    """Undici frame in M31/notte di una radice vera, i file scritti sul disco."""
    root = tmp_path / "archivio"
    root_id = add_folder(conn, root)
    shots, rig, obj = _Shots(conn), _rig(conn), _object(conn, "m31")
    ids = shots.steady(rig, obj)
    for i, frame_id in enumerate(ids):
        rel = f"M31/notte/L_{i:02}.fits"
        put_file(conn, frame_id, root_id, rel)
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_bytes(b"x" * (100 + i))
        conn.execute("UPDATE pipeline_files SET size = ? WHERE frame_id = ?", (100 + i, frame_id))
    rewrite.rewrite(conn)
    return {"root": root, "root_id": root_id, "ids": ids}


def _rel(conn, frame_id):
    return one(conn, "SELECT rel_path FROM pipeline_files WHERE frame_id = ?", (frame_id,))


def _aside(conn, frame_id):
    return one(conn, "SELECT set_aside FROM frames WHERE id = ?", (frame_id,))


def test_move_takes_every_file_to_scartate_with_the_same_path_and_the_same_row(conn, world):
    frame_id, root = world["ids"][0], world["root"]
    file_id = one(conn, "SELECT id FROM pipeline_files WHERE frame_id = ?", (frame_id,))
    out = files.move_out(conn, [frame_id], "ora")
    assert (out.done, out.failed, out.size) == ([frame_id], {}, 100)
    assert out.folders == {(world["root_id"], "M31/notte")}
    assert (root / "scartate/M31/notte/L_00.fits").is_file()
    assert not (root / "M31/notte/L_00.fits").exists()
    assert one(conn, "SELECT id FROM pipeline_files WHERE frame_id = ?", (frame_id,)) == file_id
    assert _rel(conn, frame_id) == "scartate/M31/notte/L_00.fits"
    assert _aside(conn, frame_id) == "moved"


def test_a_frame_in_scartate_stays_in_its_group_and_moves_no_median(conn, world):
    median = one(conn, "SELECT median FROM selection_group_stats WHERE measure = 'fwhm'")
    files.move_out(conn, world["ids"][:3], "ora")
    assert one(conn, "SELECT frames FROM selection_groups") == 11
    assert one(conn, "SELECT median FROM selection_group_stats WHERE measure = 'fwhm'") == median


def _rig_frames(conn):
    return one(conn, "SELECT frames FROM gear_usage WHERE subject = 'rig'")


def test_a_gesture_rewrites_the_hours_already_written(conn, world):
    """Selezione, "Le ore": Sposta toglie il frame dai conti scritti (uso, Archivio), Riporta
    lo rimette, senza aspettare un giro degli stadi."""
    from astrolog.db import derived_fresh
    from astrolog.spine import gear_usage

    gear_usage.write(conn)
    assert _rig_frames(conn) == 11
    files.move_out(conn, world["ids"][:2], "ora")
    assert (_rig_frames(conn), derived_fresh.is_fresh(conn)) == (9, True)
    files.bring_back(conn, world["ids"][:1])
    assert _rig_frames(conn) == 10


def test_move_never_overwrites_a_file_already_there(conn, world):
    frame_id, root = world["ids"][0], world["root"]
    (root / "scartate/M31/notte").mkdir(parents=True)
    (root / "scartate/M31/notte/L_00.fits").write_bytes(b"suo")
    out = files.move_out(conn, [frame_id], "ora")
    assert out.failed == {frame_id: Failure.EXISTS}
    assert (root / "scartate/M31/notte/L_00.fits").read_bytes() == b"suo"
    assert (root / "M31/notte/L_00.fits").is_file()
    assert _aside(conn, frame_id) is None


def test_a_frame_with_a_file_left_outside_is_not_in_scartate(conn, world, tmp_path):
    frame_id = world["ids"][0]
    other = tmp_path / "copia"
    other_id = add_folder(conn, other)
    put_file(conn, frame_id, other_id, "L_00.fits")
    (other / "scartate").mkdir(parents=True)
    (other / "L_00.fits").write_bytes(b"x")
    (other / "scartate/L_00.fits").write_bytes(b"suo")
    out = files.move_out(conn, [frame_id], "ora")
    assert out.failed == {frame_id: Failure.EXISTS}
    assert (world["root"] / "scartate/M31/notte/L_00.fits").is_file()  # the first one went
    assert _aside(conn, frame_id) is None


def test_a_detached_root_says_so_and_touches_nothing(conn, world):
    frame_id = world["ids"][0]
    conn.execute("UPDATE pipeline_roots SET path = path || '-staccato'")
    out = files.move_out(conn, [frame_id], "ora")
    assert out.failed == {frame_id: Failure.DETACHED}


def test_bring_back_retraces_the_path_and_remakes_the_folder(conn, world):
    frame_id, root = world["ids"][0], world["root"]
    files.move_out(conn, [frame_id], "ora")
    (root / "M31/notte").rename(root / "altrove")  # the origin folder vanished
    out = files.bring_back(conn, [frame_id])
    assert out.done == [frame_id]
    assert (root / "M31/notte/L_00.fits").is_file()
    assert not (root / "scartate").exists()  # the emptied folders of «scartate» go
    assert _rel(conn, frame_id) == "M31/notte/L_00.fits"
    assert _aside(conn, frame_id) is None
    assert one(conn, "SELECT COUNT(*) FROM selection_moves") == 0


def test_bring_back_onto_a_taken_place_is_an_error(conn, world):
    frame_id, root = world["ids"][0], world["root"]
    files.move_out(conn, [frame_id], "ora")
    (root / "M31/notte/L_00.fits").write_bytes(b"nuovo")
    out = files.bring_back(conn, [frame_id])
    assert out.failed == {frame_id: Failure.EXISTS}
    assert (root / "M31/notte/L_00.fits").read_bytes() == b"nuovo"
    assert _aside(conn, frame_id) == "moved"


def test_only_frames_of_the_selection_move_and_only_moved_ones_come_back(conn, world):
    out = files.move_out(conn, [999], "ora")
    assert out.failed == {999: files.Refusal.NOT_IN_SELECTION}
    out = files.bring_back(conn, [world["ids"][0]])
    assert out.failed == {world["ids"][0]: files.Refusal.NOT_MOVED}


def test_delete_without_trash_removes_for_good_and_the_frame_leaves_its_group(
    conn, world, monkeypatch
):
    monkeypatch.setattr(trash, "has_trash", lambda folder, total: False)
    frame_id, root = world["ids"][0], world["root"]
    files.move_out(conn, [frame_id], "ora")
    plan = files.deletion_plan(conn, [frame_id, world["ids"][1]])
    assert (plan.frames, plan.size, plan.trash) == ([frame_id], 100, {world["root_id"]: False})
    assert plan.folders == [(world["root_id"], "scartate/M31/notte", 1, 100)]
    assert plan.forever == 1  # no trash on this root
    out = files.delete(conn, [frame_id], {world["root_id"]: False}, "ora")
    assert (out.done, out.to_trash) == ([frame_id], 0)
    assert not (root / "scartate").exists()
    assert _aside(conn, frame_id) == "deleted"
    assert one(conn, "SELECT frames FROM selection_groups") == 10  # out of the group too


def test_deleting_a_frame_in_scartate_rewrites_the_judgments_and_the_rules(
    conn, world, monkeypatch
):
    """Marco (#141): un frame eliminato esce da ogni mediana, anche dalle Misure: da «moved» a
    «deleted» il frame era gia' fuori dalle ore, ma giudizi e regole si riscrivono."""
    monkeypatch.setattr(trash, "has_trash", lambda folder, total: False)
    frame_id = world["ids"][0]
    files.move_out(conn, [frame_id], "ora")
    rebuilt: list[str] = []
    monkeypatch.setattr(hours.frame_judgments, "rebuild", lambda c: rebuilt.append("judgments"))
    monkeypatch.setattr(hours.frame_suggestions, "rebuild", lambda c: rebuilt.append("rules"))
    files.delete(conn, [frame_id], {world["root_id"]: False}, "ora")
    assert _aside(conn, frame_id) == "deleted"
    assert rebuilt == ["judgments", "rules"]


def test_delete_with_the_trash_sends_it_there(conn, world, monkeypatch):
    sent = []
    monkeypatch.setattr(trash, "has_trash", lambda folder, total: True)
    monkeypatch.setattr(trash, "send", lambda path: (sent.append(path.name), os.remove(path)))
    frame_id = world["ids"][0]
    files.move_out(conn, [frame_id], "ora")
    out = files.delete(conn, [frame_id], {world["root_id"]: True}, "ora")
    assert (out.done, out.to_trash, sent) == ([frame_id], 1, ["L_00.fits"])
    assert one(conn, "SELECT trash FROM selection_deletions") == 1


def test_retry_after_a_frame_deleted_halfway_deletes_the_rest(conn, world, monkeypatch):
    monkeypatch.setattr(trash, "has_trash", lambda folder, total: False)
    frame_id, root, root_id = world["ids"][0], world["root"], world["root_id"]
    put_file(conn, frame_id, root_id, "M31/notte/L_00_copia.fits")
    (root / "M31/notte/L_00_copia.fits").write_bytes(b"copia")
    files.move_out(conn, [frame_id], "ora")
    remove, refused = os.remove, []

    def once_read_only(path):
        if "copia" in str(path) and not refused:
            refused.append(path)
            raise PermissionError(13, "sola lettura")
        remove(path)

    monkeypatch.setattr(os, "remove", once_read_only)
    first = files.delete(conn, [frame_id], {root_id: False}, "ora")
    assert first.failed == {frame_id: Failure.READ_ONLY}
    again = files.delete(conn, [frame_id], {root_id: False}, "ora")
    assert (again.done, again.failed) == ([frame_id], {})
    assert not (root / "scartate").exists()
    assert _aside(conn, frame_id) == "deleted"


def test_a_frame_back_from_the_trash_before_a_scan_is_in_scartate_again(
    conn, tmp_path, monkeypatch
):
    root, bin_ = tmp_path / "lib", tmp_path / "cestino"
    bin_.mkdir()
    write_light(root / "M31/L_0.fits")
    root_id = add_folder(conn, root)
    scan_once(conn, root_id)
    frame_id = one(conn, "SELECT frame_id FROM pipeline_files")
    files._move_one_out(conn, files._files(conn, frame_id)[0], "ora")
    rewrite.rewrite(conn)
    monkeypatch.setattr(trash, "has_trash", lambda folder, total: True)
    monkeypatch.setattr(trash, "send", lambda path: os.replace(path, bin_ / path.name))
    assert files.delete(conn, [frame_id], {root_id: True}, "ora").done == [frame_id]
    assert _aside(conn, frame_id) == "deleted"
    (root / "scartate/M31").mkdir(parents=True)
    os.replace(bin_ / "L_0.fits", root / "scartate/M31/L_0.fits")  # «Ripristina» of the bin
    scan_once(conn, root_id)
    rewrite.rewrite(conn)
    assert _aside(conn, frame_id) == "moved"


def test_the_bin_must_hold_every_file_of_the_root_together(conn, world, monkeypatch):
    seen = []
    monkeypatch.setattr(trash, "has_trash", lambda folder, total: seen.append(total) or True)
    files.move_out(conn, world["ids"][:2], "ora")
    files.deletion_plan(conn, world["ids"][:2])
    assert seen == [100 + 101]  # Windows empties the oldest past its size: the batch, not one


def test_a_frame_of_two_files_counts_both(conn, world):
    frame_id, root, root_id = world["ids"][0], world["root"], world["root_id"]
    put_file(conn, frame_id, root_id, "M31/notte/L_00_copia.fits")
    (root / "M31/notte/L_00_copia.fits").write_bytes(b"copia")
    conn.execute("UPDATE pipeline_files SET size = 5 WHERE rel_path LIKE '%copia%'")
    assert files.move_out(conn, [frame_id], "ora").size == 105


def test_a_refused_frame_never_stops_the_others(conn, world, monkeypatch):
    first, second = world["ids"][:2]
    assert files.move_out(conn, [999, first], "ora").done == [first]
    assert files.move_out(conn, [first], "ora").failed == {first: files.Refusal.NOT_IN_SELECTION}
    assert files.bring_back(conn, [second, first]).done == [first]
    monkeypatch.setattr(trash, "has_trash", lambda folder, total: False)
    files.move_out(conn, [first], "ora")
    assert files.deletion_plan(conn, [second, first]).frames == [first]
    assert files.delete(conn, [second, first], {world["root_id"]: False}, "ora").done == [first]


def test_the_plan_adds_every_frame_and_asks_the_roots_own_folder(conn, world, monkeypatch):
    seen = []
    monkeypatch.setattr(trash, "has_trash", lambda folder, total: seen.append(folder) or False)
    ids, root_id = world["ids"][:2], world["root_id"]
    files.move_out(conn, ids, "ora")
    plan = files.deletion_plan(conn, ids)
    assert (plan.size, plan.forever, seen) == (201, 2, [str(world["root"])])
    assert plan.folders == [(root_id, "scartate/M31/notte", 2, 201)]
    out = files.delete(conn, ids, {root_id: False}, "ora")
    assert (out.to_trash, out.forever) == (0, 2)


def test_every_frame_sent_to_the_trash_is_counted(conn, world, monkeypatch):
    monkeypatch.setattr(trash, "has_trash", lambda folder, total: True)
    monkeypatch.setattr(trash, "send", os.remove)
    ids = world["ids"][:2]
    files.move_out(conn, ids, "ora")
    out = files.delete(conn, ids, {world["root_id"]: True}, "ora")
    assert (out.to_trash, out.forever) == (2, 0)


def test_a_file_gone_before_the_deletion_says_missing(conn, world, monkeypatch):
    monkeypatch.setattr(trash, "has_trash", lambda folder, total: False)
    frame_id, root = world["ids"][0], world["root"]
    files.move_out(conn, [frame_id], "ora")
    (root / "scartate/M31/notte/L_00.fits").unlink()
    out = files.delete(conn, [frame_id], {world["root_id"]: False}, "ora")
    assert out.failed == {frame_id: Failure.MISSING}


def test_a_trash_that_changed_since_the_confirmation_stops_everything(conn, world, monkeypatch):
    monkeypatch.setattr(trash, "has_trash", lambda folder, total: False)
    frame_id, root = world["ids"][0], world["root"]
    files.move_out(conn, [frame_id], "ora")
    with pytest.raises(files.TrashChangedError) as raised:
        files.delete(conn, [frame_id], {world["root_id"]: True}, "ora")
    assert raised.value.plan.trash == {world["root_id"]: False}
    assert str(raised.value) == "trash_changed"
    assert (root / "scartate/M31/notte/L_00.fits").is_file()


def test_only_frames_in_scartate_are_deleted(conn, world, monkeypatch):
    monkeypatch.setattr(trash, "has_trash", lambda folder, total: False)
    frame_id = world["ids"][0]
    out = files.delete(conn, [frame_id], {}, "ora")
    assert out.failed == {frame_id: files.Refusal.NOT_MOVED}
    assert (world["root"] / "M31/notte/L_00.fits").is_file()


def test_an_absorbed_root_keeps_the_way_back(conn, world, tmp_path):
    frame_id = world["ids"][0]
    files.move_out(conn, [frame_id], "ora")
    outer_id = add_folder(conn, tmp_path)
    absorb_folder(conn, outer_id)
    assert _rel(conn, frame_id) == "archivio/scartate/M31/notte/L_00.fits"
    out = files.bring_back(conn, [frame_id])
    assert out.done == [frame_id]
    assert (tmp_path / "archivio/M31/notte/L_00.fits").is_file()


@pytest.mark.parametrize(
    ("drive", "nuke", "max_mb", "total", "has"),
    [
        (3, 0, 100, 1024, True),  # fixed, on, big enough
        (3, 1, 100, 1024, False),  # «Don't move files to the Recycle Bin»
        (3, 0, 1, 2 * 1024 * 1024, False),  # the files are over the bin's size
        (2, 0, 100, 1024, False),  # removable: a USB stick has no bin
        (4, 0, 100, 1024, False),  # remote: a share has none
        (3, None, None, 1024, False),  # no key for the volume: in doubt, none
        (3, 0, None, 1024, False),  # no size: in doubt, none
        (3, 0, 1, 1024 * 1024, True),  # just as big as the bin
        (3, 0, 1, 1024 * 1024 + 1, False),
    ],
)
def test_the_windows_bin_only_on_a_fixed_volume_switched_on(drive, nuke, max_mb, total, has):
    assert trash.windows_verdict(drive, nuke, max_mb, total) is has


def test_docker_has_no_trash(monkeypatch, tmp_path):
    monkeypatch.setenv("ASTROLOG_TRASH", "0")
    assert trash.has_trash(str(tmp_path), 1) is False


def test_inside_a_container_there_is_no_trash(monkeypatch):
    monkeypatch.delenv("ASTROLOG_TRASH", raising=False)
    monkeypatch.setattr(trash.os.path, "exists", lambda path: path == "/.dockerenv")
    monkeypatch.setattr(trash, "_xdg", lambda folder: True)
    assert trash.has_trash("/dati", 1) is False


@pytest.mark.parametrize(
    ("platform", "asked"),
    [("win32", ("windows", "/dati", 7)), ("darwin", ("mac", "/dati")), ("linux", ("xdg", "/dati"))],
)
def test_each_system_asks_its_own_trash(monkeypatch, platform, asked):
    calls = []
    monkeypatch.delenv("ASTROLOG_TRASH", raising=False)
    monkeypatch.setattr(trash.os.path, "exists", lambda path: False)
    monkeypatch.setattr(trash.sys, "platform", platform)

    def asks(*called):
        calls.append(called)
        return True

    monkeypatch.setattr(trash, "_windows", lambda folder, total: asks("windows", folder, total))
    monkeypatch.setattr(trash, "_mac_local", lambda folder: asks("mac", folder))
    monkeypatch.setattr(trash, "_xdg", lambda folder: asks("xdg", folder.as_posix()))
    assert trash.has_trash("/dati", 7) is True
    assert calls == [asked]


def test_a_system_that_will_not_say_has_no_trash(monkeypatch):
    def refused(folder):
        raise PermissionError(13, "negato")

    monkeypatch.delenv("ASTROLOG_TRASH", raising=False)
    monkeypatch.setattr(trash.os.path, "exists", lambda path: False)
    monkeypatch.setattr(trash.sys, "platform", "linux")
    monkeypatch.setattr(trash, "_xdg", refused)
    assert trash.has_trash("/dati", 7) is False


def test_a_real_scan_after_the_move_finds_the_file_unchanged_and_a_hand_move_counts(conn, tmp_path):
    root = tmp_path / "lib"
    for i in range(3):
        write_light(root / f"M31/L_{i}.fits", date=f"2024-05-17T21:0{i}:00")
    root_id = add_folder(conn, root)
    scan_once(conn, root_id)
    frame_id = one(conn, "SELECT frame_id FROM pipeline_files WHERE rel_path = 'M31/L_0.fits'")
    files._move_one_out(conn, files._files(conn, frame_id)[0], "ora")  # not in a group: no rig
    aside.mark(conn)
    assert _aside(conn, frame_id) == "moved"
    scan_once(conn, root_id)
    assert one(conn, "SELECT COUNT(*) FROM pipeline_files WHERE state = 'gone'") == 0
    assert _rel(conn, frame_id) == "scartate/M31/L_0.fits"
    os.replace(root / "scartate/M31/L_0.fits", root / "M31/L_0.fits")  # back by hand
    scan_once(conn, root_id)
    aside.mark(conn)
    assert _aside(conn, frame_id) is None
