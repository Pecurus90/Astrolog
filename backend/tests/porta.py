"""La porta sola fra le prove e la pipeline che riempie un archivio (passo 40.2): `populate`,
`scan`, `run_normalize` e la fixture `archive` del conftest passano tutte da qui. Una fetta del 40
che toglie uno stadio vecchio cambia questo file, non le prove."""

import sqlite3
from enum import IntEnum
from typing import Any

from astrolog.pipeline.reading import scan_once
from astrolog.spine import stages, typeless_folders
from astrolog.spine.identify import identify_frames
from astrolog.spine.normalize import normalize_frames


class Upto(IntEnum):
    """Fin dove si riempie: ogni passo comprende quelli prima."""

    SCANNED = 1
    NORMALIZED = 2
    IDENTIFIED = 3


def fill(conn: sqlite3.Connection, folder_id: int | None, upto: Upto) -> Any:
    """Porta l'archivio fino a `upto` e torna la ricevuta dell'ultimo stadio girato. Senza
    `folder_id` non si scansiona: si riprendono gli stadi sui frame che ci sono."""
    receipt = None
    if folder_id is not None:
        receipt = scan_once(conn, folder_id)  # the new pipeline's scan (step 40.4)
    if upto >= Upto.NORMALIZED:
        receipt = list(normalize_frames(conn))[-1]
    if upto >= Upto.IDENTIFIED:
        # Nella suite il solver non gira: le pose ancora da provare restano "nessuna soluzione",
        # il cielo che non sa dire (`stages.SKY_TRIED`).
        untried = stages.SKY_TRIED.format(frame="f.id")
        conn.execute(
            "INSERT INTO pipeline_solutions (frame_id, outcome, tried_at)"  # noqa: S608 - costante
            f" SELECT f.id, 'no_solution', '2026-03-15T00:00:00Z' FROM frames f WHERE NOT {untried}"
        )
        typeless_folders.write(conn)  # come a fine cielo
        receipt = identify(conn)
    return receipt


def identify(conn: sqlite3.Connection) -> Any:
    """Solo il riconoscimento, per i banchi che scrivono le pose a mano col loro cielo."""
    return list(identify_frames(conn))[-1]
