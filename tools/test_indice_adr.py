"""Ogni ADR dice in testa se vale: in vigore, in vigore in parte, superato (Nygard)."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import indice_adr


def test_every_adr_says_in_its_head_whether_it_holds():
    assert not indice_adr.faults(), indice_adr.faults()


def test_a_head_in_part_is_not_read_as_whole():
    assert indice_adr.state_of("in vigore in parte; accettata") == "in vigore in parte"
    assert indice_adr.state_of("in vigore; accettata") == "in vigore"
    assert indice_adr.state_of("superato da ADR 0049") == "superato"


def test_a_head_without_its_state_is_a_fault(tmp_path, monkeypatch):
    (tmp_path / "0001-prova.md").write_text("# 0001\n\n**Stato:** accettata, 1/1/2026.\n")
    monkeypatch.setattr(indice_adr, "ADR", tmp_path)
    assert indice_adr.faults() == [
        "0001-prova.md: lo **Stato:** non apre con in vigore in parte / in vigore / superato"
    ]
