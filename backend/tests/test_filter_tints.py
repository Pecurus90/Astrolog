"""Le tinte dei filtri per la ruota del plugin (notte-col-plugin.md par. 5, passo 44.5.2.5): le
stesse che l'app disegna, lette dal foglio e dalla tabella delle bande del frontend."""

import json
import re
from pathlib import Path

import pytest

from astrolog.vocab.filter_tints import tints
from astrolog.vocab.filters import Passband


def _sorgente(nome):
    radici = Path(__file__).resolve().parents
    src = next(p for p in radici if (p / "frontend" / "src").is_dir()) / "frontend" / "src"
    return (src / nome).read_text(encoding="utf-8")


def _tabella(testo, nome):
    """Un oggetto scritto a mano in TypeScript: chiave e valore, riga per riga."""
    trovata = re.search(rf"export const {nome}\b[^=]*= \{{\n(.*?)\n\}}", testo, re.S)
    assert trovata, nome
    corpo = trovata.group(1)
    righe = re.findall(r'^  "?([\w-]+)"?: (.+),$', corpo, re.M)
    assert len(righe) == len(corpo.splitlines())  # una riga che non si legge non si salta
    return {k: json.loads(v) for k, v in righe}


def _foglio(modo):
    """I colori `--filtro-N` di un modo."""
    foglio = _sorgente("stili/consegna/astrolog.css")
    blocchi = re.findall(rf'^\[data-modo="{modo}"\][^{{]*\{{(.*?)\}}', foglio, re.S | re.M)
    return {int(i): v for b in blocchi for i, v in re.findall(r"--filtro-(\d): (#[0-9a-f]{6});", b)}


@pytest.mark.sorgente
@pytest.mark.parametrize("banda", list(Passband))
def test_a_band_has_the_app_s_own_tints(banda):
    testo = _sorgente("FiltriUsati.tsx")
    voce = _tabella(testo, "INCHIOSTRI")[_tabella(testo, "VARIANTE")[banda]]
    indici = voce if isinstance(voce, list) else [voce] if isinstance(voce, int) else []
    scuro, chiaro = _foglio("scuro"), _foglio("chiaro")
    assert tints(banda) == [(scuro[i], chiaro[i]) for i in indici]


def test_a_dual_band_is_two_stripes_in_order():
    assert tints("DUO_SIIOIII") == [("#d24aa0", "#a3207a"), ("#2fd8c4", "#00857f")]


def test_no_filter_and_an_unknown_band_are_grey():
    assert tints("di domani") == []
    assert [b for b in Passband if not tints(b)] == [Passband.NO_FILTER, Passband.UNKNOWN]
