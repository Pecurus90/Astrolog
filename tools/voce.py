"""One finding of the order tools: the line of `tools/ordine_elenco.txt` (piano 44.3.2.1)."""

from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Entry:
    """One finding: the tool, the files it sits on, and what it is."""

    tool: str
    files: tuple[str, ...]
    text: str

    def line(self) -> str:
        return f"{self.tool}\t{' | '.join(self.files)}\t{self.text}"


def relative(path: str) -> str:
    """Repo-relative POSIX path from what a tool prints (absolute, Windows, long-path prefix)."""
    path = path.removeprefix("\\\\?\\").replace("\\", "/")
    candidate = Path(path)
    if candidate.is_absolute():
        return candidate.resolve().relative_to(ROOT).as_posix()
    return path
