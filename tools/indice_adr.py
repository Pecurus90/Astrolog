"""Index of the ADRs: each one's state, read from its head; the state lives only there (Nygard).

`python tools/indice_adr.py` prints it; `faults()` lists heads that do not say if the ADR holds.
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ADR = ROOT / "docs" / "adr"
# longest first: "in vigore in parte" must not read as "in vigore"
STATES = ("in vigore in parte", "in vigore", "superato")
HEAD = re.compile(r"^\*\*Stato:\*\* (.+?)(?:\n\n|\Z)", re.MULTILINE | re.DOTALL)


def heads() -> list[tuple[str, str]]:
    """(file, state paragraph) for every ADR, in number order."""
    found = []
    for path in sorted(ADR.glob("[0-9][0-9][0-9][0-9]-*.md")):
        match = HEAD.search(path.read_text(encoding="utf-8"))
        found.append((path.name, " ".join(match.group(1).split()) if match else ""))
    return found


def state_of(paragraph: str) -> str | None:
    return next((s for s in STATES if paragraph.startswith(s)), None)


def faults() -> list[str]:
    return [
        f"{name}: lo **Stato:** non apre con {' / '.join(STATES)}"
        for name, paragraph in heads()
        if state_of(paragraph) is None
    ]


def main() -> int:
    for name, paragraph in heads():
        print(f"{name[:4]}  {state_of(paragraph) or '?':<19} {name[5:-3]}")
    problems = faults()
    print("\n".join(problems), file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
