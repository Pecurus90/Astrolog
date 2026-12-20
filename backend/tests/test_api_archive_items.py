"""Le righe dell'Archivio fatte dalla rotta, chiamate dirette (Nightly 48778550796: la rotta gira
in un altro filo e mutmut non la lega a `items_of`). Ristrette a una produzione, ogni riga
guarda solo i suoi frame di quella produzione, e la riga di un oggetto solo quelli fuori dal
mosaico."""

from astrolog.api import archive as api_archive
from astrolog.spine import archive, previews
from astrolog.spine.counts import Scope
from group_bench import attrezzo
from group_bench import filtro as nasce_filtro
from test_spine_archive import posa
from test_spine_archive_mosaic import banco as banco_mosaico


def _banco(conn):
    """Il mosaico di IC 405 e IC 405 da solo; il setup R ha ripreso un pannello del mosaico in Ha
    e IC 405 da solo in OIII. Un secondo frame di IC 405 da solo, in Ha, non ha setup."""
    dentro, da_solo, _ = banco_mosaico(conn)
    ottica = attrezzo(conn, "optics", "RedCat 51")
    camera = attrezzo(conn, "camera", "ASI")
    rig = conn.execute(
        "INSERT INTO rigs(optics_id, camera_id, created_at) VALUES(?, ?, 'ora')", (ottica, camera)
    ).lastrowid
    conn.executemany(
        "UPDATE frames SET rig_id = ? WHERE id = ?", [(rig, dentro[0]), (rig, da_solo)]
    )
    ic405 = conn.execute("SELECT object_id FROM frames WHERE id = ?", (da_solo,)).fetchone()[0]
    posa(conn, ic405, filtro=nasce_filtro(conn, "Ha 2", "ha"))
    return ottica, camera


def _righe(conn, scope):
    righe, _ = archive.page(conn, limit=50, offset=0, scope=scope)
    return {
        r.slug if r.panels is None else "mosaico": r
        for r in api_archive.items_of(conn, righe, scope)
    }


def test_a_production_narrows_filters_productions_and_panels_of_each_row(archivio):
    ottica, camera = _banco(archivio)
    tutto = _righe(archivio, Scope())
    stretto = _righe(archivio, Scope(production=(ottica, camera)))

    def filtri(riga):
        return sorted(f.name for f in riga.filters)

    assert filtri(tutto["ic-405"]) == ["Ha 2", "OIII"]
    assert filtri(stretto["ic-405"]) == ["OIII"]
    assert filtri(tutto["mosaico"]) == ["Ha", "OIII"]
    assert filtri(stretto["mosaico"]) == ["Ha"]
    assert [(p.optics, p.camera) for p in stretto["ic-405"].productions] == [("RedCat 51", "ASI")]
    assert [(p.optics, p.camera) for p in stretto["mosaico"].productions] == [("RedCat 51", "ASI")]
    assert stretto["ic-405"].productions[0].frames == 1  # il pannello in Ha e' del mosaico
    assert len(tutto["ic-405"].productions) == 2
    nome = archivio.execute("SELECT common_name FROM catalog_entries WHERE slug = 'ic-405'")
    assert tutto["ic-405"].common_name == nome.fetchone()[0] and tutto["ic-405"].common_name
    pannelli = {p.object: p.frames for p in stretto["mosaico"].panel_list}
    assert sum(pannelli.values()) == 1
    assert sum(p.frames for p in tutto["mosaico"].panel_list) == 4


def test_a_mosaic_row_shows_its_one_photo(archivio, db_path_col_catalogo):
    _banco(archivio)
    chiave = _righe(archivio, Scope())["mosaico"].key
    slot = previews.Slot("mosaic", chiave, None, None)
    previews.put(archivio, db_path_col_catalogo, slot, _jpeg())
    mosaico = _righe(archivio, Scope())["mosaico"]
    assert [p.at for p in mosaico.previews] == [previews.updated_at(archivio, slot)]
    assert mosaico.previews[0].at is not None
    assert chiave in mosaico.previews[0].url


def test_an_object_row_has_one_photo_place_per_production(archivio, db_path_col_catalogo):
    """Un posto per produzione, nel loro ordine: l'indirizzo dice oggetto e produzione per id,
    e la data e' quella della foto messa per oggetto, ottica e camera."""
    ottica, camera = _banco(archivio)
    chiave = _righe(archivio, Scope())["ic-405"].key
    slot = previews.Slot("object", chiave, "RedCat 51", "ASI")
    previews.put(archivio, db_path_col_catalogo, slot, _jpeg())
    riga = _righe(archivio, Scope())["ic-405"]
    indirizzo = f"/api/v1/archive/preview?key={chiave}&production="
    assert [(p.url, p.at) for p in riga.previews] == [
        (f"{indirizzo}{ottica}%3A{camera}", previews.updated_at(archivio, slot)),
        (f"{indirizzo}none%3Anone", None),
    ]
    assert riga.previews[0].at is not None


def _jpeg():
    import io

    from PIL import Image

    out = io.BytesIO()
    Image.new("RGB", (40, 30), (200, 40, 40)).save(out, "JPEG")
    return out.getvalue()
