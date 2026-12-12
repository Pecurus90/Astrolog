"""One file moved on the disk for the selection (selezione.md, "I file"): never over another file,
never across disks; each failure has its reason."""

import errno
import os
import sys
from enum import StrEnum
from pathlib import Path


class Failure(StrEnum):
    """Why a file move on the disk failed: a file in the way, other disk, read only, in use,
    gone."""

    EXISTS = "exists"  # c'e' gia' un file al suo posto
    OTHER_DISK = "other_disk"  # "scartate" su un altro disco
    READ_ONLY = "read_only"
    IN_USE = "in_use"  # aperto da un altro programma
    DETACHED = "detached"  # la cartella non c'e': disco staccato
    MISSING = "missing"  # il file non e' piu' dove l'app lo sa
    FAILED = "failed"  # altro: il sistema non dice perche'


class DiskError(Exception):
    """Raised when a file move on the disk fails; carries the failure's reason."""

    def __init__(self, failure: Failure) -> None:
        """Keeps the failure, its code as the message."""
        super().__init__(failure.value)
        self.failure = failure


# [C Microsoft winerror.h]: access denied 5, not same device 17, write protect 19, sharing
# violation 32, lock violation 33
_WINDOWS = {5: Failure.READ_ONLY, 17: Failure.OTHER_DISK, 19: Failure.READ_ONLY,
            32: Failure.IN_USE, 33: Failure.IN_USE}  # fmt: skip
# POSIX errno of a failed move, as the failure the page says.
_POSIX = {errno.EXDEV: Failure.OTHER_DISK, errno.EROFS: Failure.READ_ONLY,
          errno.EACCES: Failure.READ_ONLY, errno.EPERM: Failure.READ_ONLY,
          errno.EEXIST: Failure.EXISTS, errno.ENOENT: Failure.MISSING,
          errno.EBUSY: Failure.IN_USE, errno.ETXTBSY: Failure.IN_USE}  # fmt: skip
# a disk without hard links (FAT, exFAT, some shares): the move falls back to a rename
_NO_LINKS = {errno.EPERM, errno.ENOTSUP, errno.EOPNOTSUPP, errno.EMLINK, errno.ENOSYS}


def failure_of(err: OSError) -> Failure:
    """The reason a disk operation failed, from its Windows error or errno; `failed` if unknown."""
    winerror = getattr(err, "winerror", None)
    if winerror in _WINDOWS:
        return _WINDOWS[winerror]
    return _POSIX.get(err.errno or 0, Failure.FAILED)


def move(source: Path, target: Path) -> None:
    """Raises DiskError. The target's folders are made; nothing is ever overwritten."""
    if not source.is_file():
        raise DiskError(Failure.MISSING)
    if os.path.lexists(target):
        raise DiskError(Failure.EXISTS)
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        _move_no_replace(source, target)
    except OSError as err:
        raise DiskError(failure_of(err)) from err


def _move_no_replace(source: Path, target: Path) -> None:
    """Moves a file without ever replacing an existing target: rename on Windows, else hard link
    then unlink, or rename where the disk has no links."""
    if sys.platform == "win32":
        os.rename(source, target)  # Windows never replaces: FileExistsError
        return
    try:
        os.link(source, target)  # fails on an existing target: the atomic no-replace
    except OSError as err:
        if err.errno not in _NO_LINKS:
            raise
        if os.path.lexists(target):  # pragma: no cover - a race between check and rename
            raise FileExistsError(errno.EEXIST, "exists", str(target)) from err
        os.rename(source, target)
        return
    try:
        os.unlink(source)
    except OSError:
        os.unlink(target)  # the source stays where it was
        raise


def prune(folder: Path, stop: Path) -> None:
    """Empty folders from `folder` up, `stop` included; a full one or `stop`'s parent halts."""
    current = folder
    while current == stop or stop in current.parents:
        try:
            current.rmdir()
        except OSError:
            return
        current = current.parent
