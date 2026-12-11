"""Un errore dell'API ha una forma sola: `detail={"code": ...}` (#141, gruppo 9)."""

import re
from pathlib import Path

import astrolog.api

API = Path(astrolog.api.__file__).parent


def test_every_error_says_its_code_in_one_shape():
    """Una stringa nuda in `detail` costringe chi legge a due forme: il codice sta in `code`."""
    bare = [
        f"{p.name}:{i}"
        for p in sorted(API.glob("*.py"))
        for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1)
        if re.search(r"""detail\s*=\s*f?["']""", line)
    ]
    assert bare == []
