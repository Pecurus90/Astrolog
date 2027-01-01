"""L'oggetto che il nome del file dice (ADR 0026, passo 41.1): un indizio. Il cielo lo conferma o
vince; senza cielo il frame resta fra i senza nome, dove il nome si propone. Solo una designazione
mobile decide da sola, come quella dell'header: per coordinate darebbe l'oggetto fisso dietro."""

import pytest

from astrolog.spine import declarations as decl
from astrolog.spine import identify
from astrolog.spine.object_answer import TargetKind
from identify_bench import M31, M45, corri, nomi_di, oggetto_di, posa


def _stadio(conn, frame_id):
    return conn.execute(
        "SELECT status, reason FROM frame_stages WHERE frame_id = ? AND stage = 'identify'",
        (frame_id,),
    ).fetchone()


def test_a_file_name_the_sky_confirms_is_certain(archivio):
    frame = posa(archivio, dal_file="M31", cielo=M31)
    corri(archivio)
    o = oggetto_di(archivio, frame)
    assert (o["catalog_slug"], o["identity_method"], o["identity_confidence"]) == (
        "m-31",
        "coord_confirmed",
        "certain",
    )


@pytest.mark.parametrize("nome", ["M32_1-1", "M32_10-12"])
def test_a_mosaic_panel_in_the_file_name_is_its_target(archivio, nome):
    """`Light_M16_1-1_300.0s_Bin1_...`: ASIAIR attacca il pannello al nome (#185)."""
    frame = posa(archivio, dal_file=nome, cielo=M31)
    corri(archivio)
    o = oggetto_di(archivio, frame)
    assert (o["catalog_slug"], o["identity_method"]) == ("m-32", "coord_confirmed")
    assert nome not in nomi_di(archivio, o["id"])


def test_the_sky_beats_the_file_name_with_no_doubt_raised(archivio):
    # il nome del file dice M 45, il cielo vede M 31: vince il cielo, senza domanda
    frame = posa(archivio, dal_file="M45", cielo=M31)
    ricevuta = corri(archivio)
    o = oggetto_di(archivio, frame)
    assert (o["catalog_slug"], o["identity_confidence"]) == ("m-31", "certain")
    assert ricevuta["review"] == 0


def test_the_file_name_never_becomes_a_name_of_the_object(archivio):
    # le regole s'imparano dalle grafie dell'header: quella del file non ne insegna
    frame = posa(archivio, dal_file="M31", cielo=M31)
    corri(archivio)
    assert "M31" not in nomi_di(archivio, oggetto_di(archivio, frame)["id"])


def test_without_sky_a_file_name_links_nothing(archivio):
    frame = posa(archivio, dal_file="M31", solve="failed", quando="2024-05-17T22:00:00Z")
    corri(archivio)
    assert oggetto_di(archivio, frame) is None
    assert tuple(_stadio(archivio, frame)) == ("skipped", "no_name_no_sky")
    key = archivio.execute("SELECT unnamed_key FROM frames WHERE id = ?", (frame,)).fetchone()[0]
    assert key is not None


def test_a_moving_designation_in_the_file_name_decides_by_itself(archivio):
    # `Light_12P_30.0s_Bin1_...`: la cometa davanti a un campo di stelle
    frame = posa(archivio, dal_file="12P", cielo=M45)
    corri(archivio)
    o = oggetto_di(archivio, frame)
    assert (o["catalog_slug"], o["identity_method"], o["identity_confidence"]) == (
        "minor:12P",
        "file_name",
        "high",
    )


@pytest.mark.parametrize(("nome", "cielo"), [("Foo", None), (None, None), ("Foo", M31)])
def test_a_fingerprint_said_not_an_object_waits_only_for_the_sky(archivio, nome, cielo):
    """La risposta data al gruppo sta sull'impronta: senza cielo vale, col cielo no (ADR 0014)."""
    frame = posa(archivio, obj=nome, cielo=cielo, solve="failed")
    (impronta,) = archivio.execute(
        "SELECT fingerprint FROM pipeline_frames WHERE id = ?", (frame,)
    ).fetchone()
    chi = (decl.EntityType.FRAME, impronta, decl.FRAME_OBJECT)
    decl.write_declaration(archivio, *chi, TargetKind.NONE)
    list(identify.identify_frames(archivio))
    if cielo:
        assert oggetto_di(archivio, frame)["catalog_slug"] == "m-31"
        return
    assert oggetto_di(archivio, frame) is None
    assert tuple(_stadio(archivio, frame)) == ("skipped", "not_an_object")
    trovato = archivio.execute("SELECT found_key FROM frames WHERE id = ?", (frame,)).fetchone()[0]
    assert trovato == nome


def test_the_header_name_beats_the_file_name(archivio):
    frame = posa(archivio, obj="M 45", dal_file="M31", cielo=M45)
    corri(archivio)
    assert oggetto_di(archivio, frame)["catalog_slug"] == "m-45"


def test_the_file_name_picks_among_what_the_sky_sees(archivio):
    # nel campo di M 31 c'e' anche M 32: il nome del file sceglie quello, il cielo lo conferma
    frame = posa(archivio, dal_file="M32", cielo=M31)
    corri(archivio)
    assert oggetto_di(archivio, frame)["catalog_slug"] == "m-32"


def test_the_header_name_beats_a_file_name_the_sky_also_sees(archivio):
    frame = posa(archivio, obj="M 31", dal_file="M32", cielo=M31)
    corri(archivio)
    assert oggetto_di(archivio, frame)["catalog_slug"] == "m-31"
