"""Il cestino di Linux (freedesktop.org Trash spec 1.0): quello di casa se sta sullo stesso disco,
altrimenti quello del volume, `.Trash/$uid` condiviso o `.Trash-$uid`. Nel dubbio, nessuno."""

import os
import stat
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from astrolog.selection import trash

pytestmark = [
    pytest.mark.skipif(sys.platform == "win32", reason="the freedesktop trash: Linux and macOS"),
    pytest.mark.skipif(
        sys.platform != "win32" and os.geteuid() == 0,  # type: ignore[attr-defined,unused-ignore]
        reason="root writes everywhere",
    ),
]

READ_ONLY = 0o500


@pytest.fixture
def archive(tmp_path):
    folder = tmp_path / "archivio"
    folder.mkdir()
    return folder


@pytest.fixture
def elsewhere(monkeypatch):
    """The home's trash on another disk: the volume's own decides."""
    other = SimpleNamespace(stat=lambda: SimpleNamespace(st_dev=-1))
    monkeypatch.setattr(trash, "_existing", lambda path: other)


@pytest.fixture
def volume(monkeypatch, tmp_path, archive):
    top = tmp_path / "volume"
    top.mkdir()
    monkeypatch.setattr(trash, "_top", {archive: top}.__getitem__)  # the archive's volume only
    yield top
    for path in (top, *top.rglob("*")):  # read-only folders, or pytest cannot clean them
        path.chmod(0o700)


def _sticky(top: Path) -> Path:
    shared = top / ".Trash"
    shared.mkdir()
    shared.chmod(0o1777)
    return shared


def test_the_home_trash_on_the_same_disk(monkeypatch, tmp_path, archive):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "dati"))  # not there yet: its parent
    assert trash._xdg(archive) is True


def test_a_home_trash_that_cannot_be_written_is_none(monkeypatch, tmp_path, archive):
    data = tmp_path / "dati"
    data.mkdir()
    data.chmod(READ_ONLY)
    monkeypatch.setenv("XDG_DATA_HOME", str(data))
    try:
        assert trash._xdg(archive) is False
    finally:
        data.chmod(0o700)


def test_without_xdg_data_home_the_home_share_folder(monkeypatch, tmp_path, archive):
    monkeypatch.delenv("XDG_DATA_HOME", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path / "casa"))
    seen = []
    real = trash._existing
    monkeypatch.setattr(trash, "_existing", lambda path: seen.append(path) or real(path))
    assert trash._xdg(archive) is True
    assert seen == [tmp_path / "casa" / ".local" / "share"]


@pytest.mark.usefixtures("elsewhere")
def test_the_shared_volume_trash_with_my_folder(archive, volume):
    mine = _sticky(volume) / str(os.getuid())  # type: ignore[attr-defined,unused-ignore]
    mine.mkdir()
    assert trash._xdg(archive) is True
    mine.chmod(READ_ONLY)
    assert trash._xdg(archive) is False


@pytest.mark.usefixtures("elsewhere")
def test_the_shared_volume_trash_without_my_folder_yet(archive, volume):
    shared = _sticky(volume)
    assert trash._xdg(archive) is True
    shared.chmod(0o1555)
    assert trash._xdg(archive) is False


@pytest.mark.usefixtures("elsewhere")
def test_a_volume_trash_without_the_sticky_bit_is_not_shared(archive, volume):
    shared = volume / ".Trash"
    shared.mkdir()
    shared.chmod(0o555)  # its own folder would be refused: the user's `.Trash-$uid` decides
    own = volume / f".Trash-{os.getuid()}"  # type: ignore[attr-defined,unused-ignore]
    own.mkdir()
    assert trash._xdg(archive) is True
    own.chmod(READ_ONLY)
    assert trash._xdg(archive) is False


@pytest.mark.usefixtures("elsewhere")
def test_a_linked_volume_trash_is_not_shared(archive, volume, tmp_path):
    target = tmp_path / "altrove"
    target.mkdir()
    target.chmod(0o1777)
    (volume / ".Trash").symlink_to(target)
    volume.chmod(READ_ONLY)  # no `.Trash-$uid` can be made: none
    assert trash._xdg(archive) is False


@pytest.mark.usefixtures("elsewhere")
def test_without_any_volume_trash_one_can_be_made_if_the_volume_is_writable(archive, volume):
    assert trash._xdg(archive) is True
    volume.chmod(READ_ONLY)
    assert trash._xdg(archive) is False


def test_the_top_of_a_folder_is_the_highest_one_on_its_disk(tmp_path):
    deep = tmp_path / "a" / "b"
    deep.mkdir(parents=True)
    top = trash._top(deep)
    device = deep.stat().st_dev
    assert deep.resolve().is_relative_to(top)
    assert top.stat().st_dev == device
    assert top.parent == top or top.parent.stat().st_dev != device
    assert stat.S_ISDIR(top.stat().st_mode)
