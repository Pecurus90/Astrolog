"""The frame previews written (ADR 0051): by measure, by the stage for the frames left without
one, the "same for all" picture on the group's reference curve; and the reference chosen."""

import json

import pytest

from astrolog import frame_previews
from astrolog.frame_previews import View
from astrolog.pipeline import behind, preview_stage
from astrolog.pipeline.measure import measure_root
from astrolog.pipeline.pixels import Unmeasurable, Why
from astrolog.pipeline.preview_stage import preview_root, refresh_same
from astrolog.selection.reference import _chosen
from conftest import LATER
from test_pipeline_measure import _light, _scanned
from test_pipeline_stars import _field

FP = "ab" * 32


def _previews(conn) -> list[dict]:
    return [dict(r) for r in conn.execute("SELECT * FROM pipeline_previews ORDER BY frame_id")]


def _files(conn) -> dict[int, str]:
    return dict(conn.execute("SELECT id, fingerprint FROM pipeline_frames ORDER BY id"))


def _folder(conn):
    folder = frame_previews.folder_here(conn)
    assert folder is not None
    return folder


def test_measure_writes_the_frames_own_picture_and_sheet_beside_the_database(conn, tmp_path):
    _light(tmp_path / "nas" / "a.fits", _field("gauss", 2.5), "ROWORDER= 'TOP-DOWN'")
    root = _scanned(conn, tmp_path / "nas")
    measure_root(conn, root, LATER)
    (row,) = _previews(conn)
    assert row["outcome"] == "written"
    assert row["version"] == frame_previews.VERSION
    assert len(json.loads(row["curve"])) == 1  # mono: one channel, one curve
    assert row["same_curve"] is None
    (fingerprint,) = _files(conn).values()
    folder = _folder(conn)
    assert folder.name.endswith("-anteprime-frame")
    for view in (View.OWN, View.TILES):
        assert frame_previews.read(folder, fingerprint, view)
    assert frame_previews.read(folder, fingerprint, View.SAME) is None


def test_a_frame_left_without_preview_gets_it_from_the_stage(conn, tmp_path, monkeypatch):
    _light(tmp_path / "nas" / "a.fits", _field("gauss", 2.5))
    root = _scanned(conn, tmp_path / "nas")
    with monkeypatch.context() as full:
        full.setattr(frame_previews, "room", lambda folder: False)  # the volume is full
        measure_root(conn, root, LATER)
        assert _previews(conn) == []
        assert preview_root(conn, root, LATER) == 0  # still full: nothing, no row
    assert preview_root(conn, root, LATER) == 1
    assert [r["outcome"] for r in _previews(conn)] == ["written"]
    assert preview_root(conn, root, LATER) == 0  # once


def test_a_new_preview_version_makes_them_again_without_measuring(conn, tmp_path, monkeypatch):
    _light(tmp_path / "nas" / "a.fits", _field("gauss", 2.5))
    root = _scanned(conn, tmp_path / "nas")
    measure_root(conn, root, LATER)
    measured_at = conn.execute("SELECT measured_at FROM pipeline_measures").fetchone()[0]
    monkeypatch.setattr(frame_previews, "VERSION", frame_previews.VERSION + 1)
    assert preview_root(conn, root, LATER) == 1
    assert _previews(conn)[0]["version"] == frame_previews.VERSION
    assert conn.execute("SELECT measured_at FROM pipeline_measures").fetchone()[0] == measured_at
    (fingerprint,) = _files(conn).values()
    old = sorted(p.name for p in _folder(conn).glob("*/*"))
    assert old == [f"{fingerprint}-v{frame_previews.VERSION}-{v}.webp" for v in ("own", "tiles")]


def test_the_sweep_takes_the_files_no_row_keeps(conn, tmp_path):
    _light(tmp_path / "nas" / "a.fits", _field("gauss", 2.5))
    root = _scanned(conn, tmp_path / "nas")
    measure_root(conn, root, LATER)
    folder = _folder(conn)
    (fingerprint,) = _files(conn).values()
    left = frame_previews.path_of(folder, fingerprint, View.OWN).with_suffix(".tmp")
    left.write_bytes(b"half")  # a write fallen halfway
    assert frame_previews.sweep(conn, folder) == 1
    assert sorted(p.name for p in folder.glob("*/*")) == [
        f"{fingerprint}-v{frame_previews.VERSION}-{v}.webp" for v in ("own", "tiles")
    ]
    conn.execute("DELETE FROM pipeline_previews")  # the frame deleted: its row went in cascade
    assert frame_previews.sweep(conn, folder) == 2
    assert list(folder.glob("*/*")) == []


def test_the_job_elimina_asks_takes_the_deleted_frames_files(conn, db_path, tmp_path):
    _light(tmp_path / "nas" / "a.fits", _field("gauss", 2.5))
    root = _scanned(conn, tmp_path / "nas")
    measure_root(conn, root, LATER)
    conn.execute("UPDATE pipeline_files SET state = 'gone', gone_scan_id = seen_scan_id")  # Elimina
    conn.execute("UPDATE frames SET set_aside = 'deleted'")
    conn.commit()
    behind.Behind(db_path, tmp_path, lambda c: None)._same_job()
    assert list(_folder(conn).glob("*/*")) == []


def test_a_folder_emptied_gets_its_pictures_again(conn, tmp_path):
    _, (a, b) = _two_frames(conn, tmp_path)
    _wants(conn, b, a)
    root = conn.execute("SELECT id FROM pipeline_roots").fetchone()[0]
    assert refresh_same(conn) == 1
    folder, fingerprints = _folder(conn), _files(conn)
    frame_previews.path_of(folder, fingerprints[a], View.TILES).unlink()
    frame_previews.path_of(folder, fingerprints[b], View.SAME).unlink()
    assert preview_root(conn, root, LATER) == 1  # a made again; b keeps own and tiles
    assert frame_previews.read(folder, fingerprints[a], View.TILES) is not None
    assert refresh_same(conn) == 1
    assert frame_previews.read(folder, fingerprints[b], View.SAME) is not None


def test_a_write_fallen_on_a_full_volume_leaves_no_tmp(tmp_path, monkeypatch):
    def full(self, target):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(type(tmp_path), "replace", full)
    with pytest.raises(OSError, match="No space"):
        frame_previews.write(tmp_path, FP, View.OWN, b"RIFF")
    assert list(tmp_path.glob("*/*")) == []


def test_a_colour_matrix_not_rgb_says_why_and_writes_nothing(conn, tmp_path):
    _light(tmp_path / "nas" / "a.fits", _field("gauss", 2.5), "BAYERPAT= 'CYGM'")
    root = _scanned(conn, tmp_path / "nas")
    measure_root(conn, root, LATER)
    (row,) = _previews(conn)
    assert (row["outcome"], row["curve"]) == ("colours", None)


def test_pixels_not_read_say_why(tmp_path):
    made = preview_stage.make(tmp_path, FP, Unmeasurable(Why.FZ_UNSUPPORTED), None, True)
    assert made == preview_stage.Made("fz_unsupported", None)


def _two_frames(conn, tmp_path) -> tuple[int, list[int]]:
    _light(tmp_path / "nas" / "a.fits", _field("gauss", 2.5, seed=1))
    _light(tmp_path / "nas" / "b.fits", _field("gauss", 2.5, seed=2) + 300)  # a brighter sky
    root = _scanned(conn, tmp_path / "nas")
    measure_root(conn, root, LATER)
    return root, list(_files(conn))


def _wants(conn, frame_id: int, reference_id: int) -> None:
    curve = conn.execute("SELECT curve FROM pipeline_previews WHERE frame_id = ?",
                         (reference_id,)).fetchone()[0]  # fmt: skip
    conn.execute("INSERT OR REPLACE INTO selection_references VALUES (?, ?, ?)",
                 (frame_id, reference_id, curve))  # fmt: skip
    conn.commit()


def test_the_same_picture_follows_the_reference_curve_and_once(conn, tmp_path):
    _, (a, b) = _two_frames(conn, tmp_path)
    _wants(conn, a, a)  # the reference itself: its own picture
    _wants(conn, b, a)
    assert refresh_same(conn) == 2
    folder, fingerprints = _folder(conn), _files(conn)
    own_a = frame_previews.read(folder, fingerprints[a], View.OWN)
    assert frame_previews.read(folder, fingerprints[a], View.SAME) == own_a
    assert frame_previews.read(folder, fingerprints[b], View.SAME) is not None
    rows = {r["frame_id"]: r for r in _previews(conn)}
    assert rows[b]["same_curve"] == rows[a]["curve"]
    assert refresh_same(conn) == 0  # nothing changed, nothing read


def test_a_file_gone_keeps_the_same_picture_waiting(conn, tmp_path):
    _, (a, b) = _two_frames(conn, tmp_path)
    _wants(conn, b, a)
    (tmp_path / "nas" / "b.fits").unlink()  # gone since the scan: read fails, nothing written
    assert refresh_same(conn) == 0
    assert {r["frame_id"]: r["same_curve"] for r in _previews(conn)}[b] is None


@pytest.mark.parametrize(
    ("backgrounds", "held", "chosen"),
    [
        ({1: 100.0, 2: 110.0, 3: 120.0}, None, 2),  # the median's
        ({1: 100.0, 2: 110.0, 3: 120.0, 4: 130.0}, None, 2),  # two as near: the lower id
        ({1: 100.0, 2: 110.0, 3: 120.0}, 1, 2),  # under 10 frames no spread: the nearest
        ({i: 100.0 + i for i in range(1, 13)}, 5, 5),  # within one Qn: kept
        ({i: 100.0 + i for i in range(1, 13)}, 1, 6),  # beyond: the nearest
        ({1: 100.0, 2: 110.0}, 9, 1),  # the held one left the group
    ],
)
def test_the_reference_is_the_background_nearest_the_median_and_holds_within_a_spread(
    backgrounds, held, chosen
):
    assert _chosen(backgrounds, held) == chosen
