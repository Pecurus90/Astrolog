"""Iterative, sorted: repeatable scans. Links followed, each real folder walked once: no cycles.
What stays out is reported, not dropped."""

import math
import os
import re
import stat
import sys
import time
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, field
from enum import StrEnum

# SBIG convention extensions, plus tile-compressed `.fz` (fpack)
FITS_EXTENSION_RE = re.compile(r"\.(fits|fit|fts)(\.fz)?$", re.IGNORECASE | re.ASCII)

# Tests set it to exercise every branch on any machine.
PLATFORM = sys.platform

# Online-only placeholder downloads when opened. Windows, *File Attribute Constants* (Microsoft):
# RECALL_ON_OPEN shows only in listing: flag read from it, not from separate stat.
FILE_ATTRIBUTE_RECALL_ON_OPEN = 0x00040000  # [C Microsoft File Attribute Constants]
# Windows attribute of a file whose data downloads when read.
FILE_ATTRIBUTE_RECALL_ON_DATA_ACCESS = 0x00400000  # [C Microsoft File Attribute Constants]
SF_DATALESS = 0x40000000  # [C Apple TN3150; xnu sys/stat.h] Mac, in `st_flags`
# Before macOS Sonoma iCloud left hidden `.Name.fits.icloud` stub, no flag (The Eclectic Light
# Company, *How iCloud Drive works in macOS Sonoma*): matched by name on any system.
ICLOUD_STUB_RE = re.compile(
    r"^\.(.+\.(?:fits|fit|fts)(?:\.fz)?)\.icloud$", re.IGNORECASE | re.ASCII
)

# Per system: stat field, bits meaning "not on disk". Linux has none.
_NOT_ON_DISK = {
    "win32": (
        "st_file_attributes",
        FILE_ATTRIBUTE_RECALL_ON_OPEN
        | FILE_ATTRIBUTE_RECALL_ON_DATA_ACCESS
        | stat.FILE_ATTRIBUTE_OFFLINE,
    ),
    "darwin": ("st_flags", SF_DATALESS),
}

# Windows MAX_PATH: 260 chars; 20 below it leaves room for file names under folder. Past margin:
# `\\?\` form; shorter stays plain, readable in logs.
LONG_PATH_THRESHOLD = 240  # [T] under MAX_PATH 260 (Microsoft)


def long_path(path: str | os.PathLike[str]) -> str:
    """Network folder needs `\\\\?\\UNC\\server\\share\\...`, not `\\\\?\\\\\\server\\share`; with
    prefix, forward slashes aren't separators (Windows, *Maximum Path Length Limitation*)."""
    p = str(path)
    if os.name != "nt" or p.startswith("\\\\?\\"):
        return p
    if len(p) <= LONG_PATH_THRESHOLD and not trailing_dot_or_space(p):
        return p
    full = absolute(p)
    if full.startswith("\\\\"):  # \\server\share -> \\?\UNC\server\share
        return "\\\\?\\UNC" + full[1:]
    return "\\\\?\\" + full


def plain(path: str) -> str:
    """Undoes long_path: `\\\\?\\UNC\\srv` is `\\\\srv` (Maximum Path Length)."""
    if path.startswith("\\\\?\\UNC\\"):
        return "\\" + path[len("\\\\?\\UNC") :]
    return path.removeprefix("\\\\?\\")


def relative(path: str, root: str) -> str:
    """Walk builds every path from root: cut it, `/` between. relpath strips a trailing dot."""
    return path[len(root) :].lstrip(os.sep).replace(os.sep, "/")


def absolute(path: str) -> str:
    """abspath (GetFullPathName) strips trailing dots and spaces: there normpath keeps them."""
    if trailing_dot_or_space(path):
        return os.path.normpath(os.path.join(os.getcwd(), path))
    return os.path.abspath(path)


def trailing_dot_or_space(path: str) -> bool:
    """'night.' made on Mac or Linux: Win32 strips the dot and opens 'night' (Naming Files)."""
    return any(
        part.endswith((".", " ")) and part not in (".", "..") for part in re.split(r"[\\/]", path)
    )


def _apple_double(name: str) -> bool:
    """`._M42.fits` twin macOS writes beside each file on stick or NAS: Finder metadata, not FITS.
    Without this, every frame passed through a Mac counts unread."""
    return name.startswith("._")


_PACKED = frozenset({".gz", ".bz2", ".xz", ".zip", ".7z"})  # `.fits.gz` names its content too


def _extension(name: str) -> str:
    """A file's extension casefolded, both parts for a packed one (`.fits.gz`)."""
    stem, last = os.path.splitext(name.casefold())
    return os.path.splitext(stem)[1] + last if last in _PACKED else last


# Bins and snapshots that carry no dot nor attribute (NAS over Docker, Windows disk on Linux):
# by documented name, owner's exception to ADR 0031. Bin holds deleted frames, snapshot copies.
SERVICE_FOLDERS = frozenset({
    "#recycle",  # Synology KB, How do I recover files deleted from Synology NAS
    "#snapshot",  # Synology KB, Snapshot Replication: '#snapshot folders of the shared folder'
    "@recycle",  # QNAP QTS docs, Network Recycle Bin
    "@recently-snapshot",  # QNAP FAQ, How to Hide the @Recently-Snapshot Folder
    "lost+found",  # e2fsprogs mklost+found(8): root of each ext2/3/4 file system
    "$recycle.bin",  # Microsoft Learn, Recycle Bin is corrupted: root of each drive
})  # fmt: skip


def _hidden(entry: os.DirEntry[str]) -> bool:
    """Trash, service folders, hidden files: out on all three systems; trash holds frames user
    DELETED. Property first; NAS ones by documented name. Root user picks never passes here."""
    if entry.name.startswith(".") or entry.name.casefold() in SERVICE_FOLDERS:
        return True
    if PLATFORM != "win32":  # attribute exists only there; elsewhere it costs an lstat per folder
        return False
    try:
        attributes = getattr(entry.stat(follow_symlinks=False), "st_file_attributes", 0)
    except OSError:
        return False
    return bool(attributes & stat.FILE_ATTRIBUTE_HIDDEN)


def _online_only(entry: os.DirEntry[str]) -> bool:
    """Flag comes with listing (free on Windows, lstat on Mac); system without one: not asked.
    Unreadable flag: on disk."""
    sign = _NOT_ON_DISK.get(PLATFORM)
    if sign is None:
        return False
    field, mask = sign
    try:
        return bool(getattr(entry.stat(follow_symlinks=False), field, 0) & mask)
    except OSError:
        return False


class EntryKind(StrEnum):
    """What walk does with listing entry."""

    HIDDEN = "hidden"
    WALKED = "walked"
    LINKED = "linked"
    FILE = "file"


def _kind(entry: os.DirEntry[str]) -> EntryKind:
    """Linked folder (symlink, Windows junction) walked too, after real ones: `is_dir` follows
    it. Entry not answering: looked at as file."""
    try:
        is_dir = entry.is_dir()
    except OSError:
        return EntryKind.FILE
    if not is_dir:
        return EntryKind.FILE
    if _hidden(entry):
        return EntryKind.HIDDEN
    try:
        linked = entry.is_symlink() or entry.is_junction()
    except OSError:
        linked = False
    return EntryKind.LINKED if linked else EntryKind.WALKED


def _dangling(entry: os.DirEntry[str], full: str) -> bool:
    """Symlink with target gone (unplugged disk): `is_dir` False (Python, `os.DirEntry.is_dir`);
    junction still True, fails at `scandir`."""
    try:
        return entry.is_symlink() and not os.path.exists(long_path(full))
    except OSError:
        return False


@dataclass
class Walk:
    """What walk saw: FITS on disk and what it left out, each sorted. `unreachable`: folders not
    opening, links with target gone (file or folder: unknowable)."""

    found: list[str] = field(default_factory=list)
    unreachable: list[str] = field(default_factory=list)
    hidden: list[str] = field(default_factory=list)
    online_only: list[str] = field(default_factory=list)
    not_fits: Counter[str] = field(default_factory=Counter)  # by extension, "" for none
    # folders not looked at when the deadline came: the count is partial
    unvisited: list[str] = field(default_factory=list)


def real_key(path: str) -> str:
    """A path's comparison key on this disk: links resolved, case folded by os.path.normcase
    (Windows only); roots._keys folds the rest."""
    return os.path.normcase(os.path.realpath(long_path(path)))


def _list_folder(
    current: str, scan: Iterable[os.DirEntry[str]], result: Walk
) -> tuple[list[str], list[str]]:
    """Sorts one folder's entries into `result`; returns subfolders and linked ones to walk."""
    subdirs: list[str] = []
    links: list[str] = []
    fits_here: set[str] = set()
    stubs: list[str] = []
    folders_by_kind = {
        EntryKind.HIDDEN: result.hidden,
        EntryKind.WALKED: subdirs,
        EntryKind.LINKED: links,
    }
    for entry in scan:
        full = os.path.join(current, entry.name)
        kind = _kind(entry)
        if kind != EntryKind.FILE:
            folders_by_kind[kind].append(full)
        elif _apple_double(entry.name):
            continue  # placeholder's twin too: not one more file
        elif FITS_EXTENSION_RE.search(entry.name):
            fits_here.add(entry.name.casefold())
            if _hidden(entry):  # same rule as folders: user hid it
                result.hidden.append(full)
            else:
                (result.online_only if _online_only(entry) else result.found).append(full)
        elif stub := ICLOUD_STUB_RE.match(entry.name):
            stubs.append(stub.group(1))
        elif _dangling(entry, full):
            result.unreachable.append(full)
        elif not _hidden(entry):
            result.not_fits[_extension(entry.name)] += 1
    # placeholder beside its real file: not second file, that one is on disk
    result.online_only.extend(
        os.path.join(current, name) for name in stubs if name.casefold() not in fits_here
    )
    return subdirs, links


def subfolders(path: str) -> list[str]:
    """The subfolders the walk enters, links too, sorted; a folder that does not open raises."""
    with os.scandir(long_path(path)) as scan:
        return sorted(e.name for e in scan if _kind(e) in (EntryKind.WALKED, EntryKind.LINKED))


def walk_dir(root: str, deadline: float = math.inf) -> Walk:
    """Missing root: nothing found. Folder reached again via link: walked once, real path first,
    links by name. Past `deadline` (`time.monotonic`) folders not seen go in `unvisited`."""
    result = Walk()
    seen: set[str] = set()
    stack = [root]
    links: list[str] = []
    while stack or links:
        if time.monotonic() >= deadline:
            result.unvisited.extend(sorted([*stack, *links]))
            break
        current = stack.pop() if stack else links.pop()
        try:
            scan = os.scandir(long_path(current))
        except OSError:
            result.unreachable.append(current)
            continue
        real = real_key(current)
        if real in seen:
            scan.close()
            continue
        seen.add(real)
        try:  # listing can break midway (NAS gone): folder not answering, files under it not judged
            with scan:
                subdirs, linked = _list_folder(current, scan, result)
            stack.extend(subdirs)
            links.extend(linked)
            links.sort(reverse=True)  # whole pile: listing order never picks the winner
        except OSError:
            result.unreachable.append(current)
    for items in (result.found, result.unreachable, result.hidden, result.online_only):
        items.sort()
    return result
