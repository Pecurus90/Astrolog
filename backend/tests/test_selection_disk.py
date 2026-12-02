"""Un file spostato per la Selezione (selezione.md, "I file"): mai sopra un altro file, mai fra due
dischi; ogni fallimento col suo motivo, su Windows e altrove."""

import errno
import os

import pytest

from astrolog.selection import disk
from astrolog.selection.disk import DiskError, Failure


def _pair(tmp_path):
    source, target = tmp_path / "a.fits", tmp_path / "b.fits"
    source.write_bytes(b"suo")
    return source, target


def test_the_error_says_its_reason():
    assert str(DiskError(Failure.MISSING)) == "missing"


@pytest.mark.parametrize(
    ("winerror", "err_no", "failure"),
    [
        (32, errno.EACCES, Failure.IN_USE),  # winerror first: sharing violation
        (None, errno.EXDEV, Failure.OTHER_DISK),
        (None, 9999, Failure.FAILED),
        (None, None, Failure.FAILED),  # no errno at all: not errno 1 (EPERM)
    ],
)
def test_each_system_error_has_its_reason(winerror, err_no, failure):
    err = OSError("x") if err_no is None else OSError(err_no, "x")
    if winerror is not None:
        err.winerror = winerror
    assert disk.failure_of(err) is failure


def test_a_missing_source_says_missing(tmp_path):
    with pytest.raises(DiskError) as raised:
        disk.move(tmp_path / "nessuno.fits", tmp_path / "b.fits")
    assert raised.value.failure is Failure.MISSING


def test_a_failure_on_the_way_says_its_reason(tmp_path, monkeypatch):
    def refused(source, target):
        raise PermissionError(errno.EACCES, "sola lettura")

    monkeypatch.setattr(disk, "_move_no_replace", refused)
    with pytest.raises(DiskError) as raised:
        disk.move(*_pair(tmp_path))
    assert raised.value.failure is Failure.READ_ONLY


def test_the_move_never_replaces_a_file_there(tmp_path):
    source, target = _pair(tmp_path)
    target.write_bytes(b"altro")
    with pytest.raises(FileExistsError):
        disk._move_no_replace(source, target)
    assert (source.read_bytes(), target.read_bytes()) == (b"suo", b"altro")


def test_windows_renames_and_never_links(tmp_path, monkeypatch):
    monkeypatch.setattr(disk.sys, "platform", "win32")
    monkeypatch.setattr(os, "link", lambda *a: pytest.fail("no hard link on Windows"))
    source, target = _pair(tmp_path)
    disk._move_no_replace(source, target)
    assert (source.exists(), target.read_bytes()) == (False, b"suo")


def _no_links(monkeypatch):
    monkeypatch.setattr(disk.sys, "platform", "linux")

    def refused(source, target):
        raise OSError(errno.ENOTSUP, "no hard links")

    monkeypatch.setattr(os, "link", refused)


def test_a_disk_without_links_falls_back_to_a_rename(tmp_path, monkeypatch):
    _no_links(monkeypatch)
    source, target = _pair(tmp_path)
    disk._move_no_replace(source, target)
    assert (source.exists(), target.read_bytes()) == (False, b"suo")


def test_a_disk_without_links_still_never_replaces(tmp_path, monkeypatch):
    _no_links(monkeypatch)
    source, target = _pair(tmp_path)
    target.write_bytes(b"altro")
    with pytest.raises(FileExistsError) as raised:
        disk._move_no_replace(source, target)
    err = raised.value
    assert (err.errno, err.strerror, err.filename) == (errno.EEXIST, "exists", str(target))
    assert target.read_bytes() == b"altro"


def test_a_source_that_will_not_go_leaves_no_copy_behind(tmp_path, monkeypatch):
    monkeypatch.setattr(disk.sys, "platform", "linux")
    source, target = _pair(tmp_path)
    unlink = os.unlink

    def held(path):
        if os.fspath(path) == os.fspath(source):
            raise PermissionError(errno.EBUSY, "in uso")
        unlink(path)

    monkeypatch.setattr(os, "unlink", held)
    with pytest.raises(PermissionError):
        disk._move_no_replace(source, target)
    assert (source.read_bytes(), target.exists()) == (b"suo", False)
