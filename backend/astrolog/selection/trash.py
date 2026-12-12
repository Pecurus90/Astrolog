"""Whether a folder has the computer's trash, and sending a file there (selezione.md, Elimina).
In doubt: no trash, so the stronger warning, never the opposite."""

import ctypes
import os
import stat
import sys
from pathlib import Path

DRIVE_FIXED = 3  # [C Microsoft fileapi.h GetDriveTypeW]: removable, remote, RAM have none
MNT_LOCAL = 0x1000  # [C Apple sys/mount.h MNT_LOCAL]: a local volume, not a share
# Registry key of the Recycle Bin's settings, one subkey per volume GUID.
_BIT_BUCKET = r"Software\Microsoft\Windows\CurrentVersion\Explorer\BitBucket\Volume"
_POLICY = r"Software\Microsoft\Windows\CurrentVersion\Policies\Explorer"  # NoRecycleFiles


def has_trash(folder: str, total: int) -> bool:
    """`total`: bytes to delete there; past the bin's size Windows empties the oldest for good."""
    if os.environ.get("ASTROLOG_TRASH") == "0" or os.path.exists("/.dockerenv"):
        return False  # Docker (the NAS): nobody empties a trash inside the container
    try:
        if sys.platform == "win32":
            return _windows(folder, total)
        if sys.platform == "darwin":
            return _mac_local(folder)
        return _xdg(Path(folder))
    except OSError:
        return False


def send(path: Path) -> None:
    """Raises OSError when the system refuses."""
    from send2trash import send2trash

    send2trash(path)


def windows_verdict(drive_type: int, nuke: int | None, max_mb: int | None, total: int) -> bool:
    """The bin of a fixed volume, switched on, big enough: Explorer's own settings per volume."""
    if drive_type != DRIVE_FIXED or nuke is None or max_mb is None:
        return False
    return nuke == 0 and total <= max_mb * 1024 * 1024


# Mutation runs on Linux only: Windows and macOS code never runs there, so never mutated.
# pragma: no mutate start
def _windows(folder: str, total: int) -> bool:  # pragma: no cover - Windows only
    """Whether the folder's volume has a Recycle Bin, on and big enough for `total` bytes."""
    if sys.platform != "win32":  # the type checker runs as Linux too
        return False
    import winreg

    kernel = ctypes.windll.kernel32  # type: ignore[attr-defined]
    mount = ctypes.create_unicode_buffer(1024)
    volume = ctypes.create_unicode_buffer(1024)
    if not kernel.GetVolumePathNameW(folder, mount, 1024):
        return False
    if not kernel.GetVolumeNameForVolumeMountPointW(mount.value, volume, 1024):
        return False
    guid = volume.value.rstrip("\\").rsplit("\\", 1)[-1].removeprefix("Volume")
    for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        if _value(hive, _POLICY, "NoRecycleFiles") == 1:
            return False
    key = f"{_BIT_BUCKET}\\{guid}"
    nuke = _value(winreg.HKEY_CURRENT_USER, key, "NukeOnDelete")
    max_mb = _value(winreg.HKEY_CURRENT_USER, key, "MaxCapacity")
    return windows_verdict(kernel.GetDriveTypeW(mount.value), nuke, max_mb, total)


def _value(hive: int, key: str, name: str) -> int | None:  # pragma: no cover - Windows only
    """A whole-number registry value; None if the key or value is missing or not a number."""
    if sys.platform != "win32":
        return None
    import winreg

    try:
        with winreg.OpenKey(hive, key) as opened:
            found, _ = winreg.QueryValueEx(opened, name)
    except OSError:
        return None
    return found if isinstance(found, int) else None


class _StatFs(ctypes.Structure):
    """The macOS statfs record, read for the flag saying a folder is on a local volume."""

    # [C Apple sys/mount.h: struct statfs with 64-bit inodes]
    _fields_ = [("f_bsize", ctypes.c_uint32), ("f_iosize", ctypes.c_int32),
                ("f_blocks", ctypes.c_uint64), ("f_bfree", ctypes.c_uint64),
                ("f_bavail", ctypes.c_uint64), ("f_files", ctypes.c_uint64),
                ("f_ffree", ctypes.c_uint64), ("f_fsid", ctypes.c_int32 * 2),
                ("f_owner", ctypes.c_uint32), ("f_type", ctypes.c_uint32),
                ("f_flags", ctypes.c_uint32), ("f_fssubtype", ctypes.c_uint32),
                ("f_fstypename", ctypes.c_char * 16), ("f_mntonname", ctypes.c_char * 1024),
                ("f_mntfromname", ctypes.c_char * 1024), ("f_flags_ext", ctypes.c_uint32),
                ("f_reserved", ctypes.c_uint32 * 7)]  # fmt: skip


def _mac_local(folder: str) -> bool:  # pragma: no cover - macOS only
    """Whether the folder is on a local macOS volume, not a share: then it has the Trash."""
    libc = ctypes.CDLL("/usr/lib/libc.dylib", use_errno=True)
    found = _StatFs()
    if libc.statfs(os.fsencode(folder), ctypes.byref(found)) != 0:
        return False
    return bool(found.f_flags & MNT_LOCAL)


# pragma: no mutate end
def _xdg(folder: Path) -> bool:
    """freedesktop.org Trash spec 1.0: the home trash on the home's disk, else the volume's
    `.Trash/$uid` (sticky, not a link) or `.Trash-$uid`."""
    data = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
    device = folder.stat().st_dev
    home = _existing(data)
    if home is not None and home.stat().st_dev == device:
        return os.access(home, os.W_OK)
    top = _top(folder)
    uid = os.getuid()  # type: ignore[attr-defined,unused-ignore]
    shared = top / ".Trash"
    if shared.is_dir() and not shared.is_symlink() and shared.stat().st_mode & stat.S_ISVTX:
        mine = shared / str(uid)
        return os.access(mine if mine.exists() else shared, os.W_OK)
    own = top / f".Trash-{uid}"
    return os.access(own if own.exists() else top, os.W_OK)


def _existing(path: Path) -> Path | None:
    """The path itself or its nearest parent that exists; None if none does."""
    for candidate in (path, *path.parents):
        if candidate.exists():
            return candidate
    return None


def _top(folder: Path) -> Path:
    """The mount point: the highest folder on the same device."""
    device = folder.stat().st_dev
    current = folder.resolve()
    while current.parent != current and current.parent.stat().st_dev == device:
        current = current.parent
    return current
