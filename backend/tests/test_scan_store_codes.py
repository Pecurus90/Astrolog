"""La chiusura di una scansione rifiuta un esito fuori dal vocabolario e dice quale
(`spine/scan_store.py`, `finish_run`)."""

import pytest

from astrolog.spine import scan_store


def test_an_outcome_out_of_the_vocabulary_is_refused_by_name(conn):
    with pytest.raises(ValueError, match="^esito fuori dal vocabolario: finito/None$"):
        scan_store.finish_run(conn, 1, 1, "finito", None, {}, {}, [], "ora")
