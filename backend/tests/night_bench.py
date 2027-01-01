"""Banco del Piano della notte: un setup mono con la ruota, un sito di casa, progetti con righe per
filtro. Una funzione per pezzo, come `group_bench`: i test compongono la notte che serve loro."""

from astrolog.clock import now_iso
from astrolog.spine import gear_numbers, rigs
from group_bench import ROMA, attrezzo, luogo

# Centri J2000 veri (SIMBAD): alti a dicembre da Arcugnano, con transiti diversi.
M31 = (10.6847, 41.2690)
M42 = (83.8221, -5.3911)
NGC7000 = (314.75, 44.5)
M81 = (148.8882, 69.0653)


# I pixel di una APS-C, perche' il setup abbia il suo campo.
APS_C = {"pixel_size_um": 3.76, "width_px": 6248, "height_px": 4176}
# Un pozzo che nessuna camera ha: qui le stelle non saturano, la posa vera si prova in
# `test_research_formula.py`.
SENZA_FONDO = {"adc_bits": 16, "qe_pct": 80, "e_per_adu": 20, "full_well_e": 1.3e6}


def setup(
    conn,
    *,
    colore=False,
    ruota=7,
    ottica="Esprit 100",
    camera="ASI2600MM",
    focale=550.0,
    campo=True,
    apertura=130.0,
):
    """Un setup dichiarato (ottica, camera, focale) col `rig_key`; `ruota` posti, None: senza;
    `campo` falso: camera senza pixel."""
    o = attrezzo(conn, "optics", ottica, optical_design="refractor", aperture_mm=apertura)
    # a cooled camera, as most mono ones
    campi = {**(APS_C if campo else {}), **SENZA_FONDO, "cooled": 1}
    c = attrezzo(conn, "camera", camera, camera_type="color" if colore else "mono", **campi)
    rig_id = conn.execute(
        "INSERT INTO rigs(optics_id, camera_id, focal_mm, detected, created_at)"
        " VALUES(?, ?, ?, 1, ?)",
        (o, c, focale, now_iso()),
    ).lastrowid
    if ruota is not None:
        w = attrezzo(conn, "filter_wheel", f"EFW {ruota} {camera}", slots=ruota)
        rigs.declare_part(conn, rig_id, "filter_wheel", w)
    gear_numbers.write(conn)
    return rig_id, f"{ottica}|{camera}|{focale}"


def nella_ruota(*nomi):
    """`nina.filtri` come lo manda il plugin: un oggetto per posto, da 0."""
    return [{"posizione": n, "nome": nome, "offset_fuoco": 12} for n, nome in enumerate(nomi)]


def sito(conn, posto=ROMA, *, casa=True):
    """Il sito di casa di `group_bench` (Arcugnano, Europe/Rome)."""
    return luogo(conn, posto, casa=casa)


def progetto(conn, rig_key, centro, slug="m-31", *, finito=None, cols=1, righe=1):
    """Un progetto aperto sul setup, centrato su `centro`; torna il suo id."""
    return conn.execute(
        "INSERT INTO projects (catalog_slug, rig_key, ra_deg, dec_deg, rotation_deg, cols, rows,"
        " created_at, finished_at) VALUES (?, ?, ?, ?, 0, ?, ?, ?, ?)",
        (slug, rig_key, *centro, cols, righe, now_iso(), finito),
    ).lastrowid


def riga(conn, pid, filtro, ore, posa=300.0, *, pannello=0, ruolo="light", binning=None):
    """Una riga d'obiettivo: `ore` di obiettivo (None: senza), `posa` in secondi."""
    conn.execute(
        "INSERT INTO project_goals (project_id, panel, role, filter_key, goal_s, exposure_s,"
        " binning) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (pid, pannello, ruolo, filtro, None if ore is None else ore * 3600, posa, binning),
    )


def fatte(conn, pid, filtro, ore, *, pannello=0):
    """Ore confermate dalla scansione per un filtro."""
    conn.execute(
        "INSERT INTO project_hours (project_id, panel, filter_key, frames, integration_s, untimed)"
        " VALUES (?, ?, ?, 1, ?, 0)",
        (pid, pannello, filtro, ore * 3600),
    )
