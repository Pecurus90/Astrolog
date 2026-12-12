"""Il catalogo che arriva dopo la parola dell'utente (#14, passo 40.8).

Senza catalogo un oggetto si chiama col nome dell'header ("M 31") e la correzione sta sotto quel
nome; col catalogo `identify` trova lo slug (`m-31`). La correzione deve valere lo stesso, e un
bersaglio scritto come nome che il catalogo conosce deve andare alla sua voce.
"""

from astrolog.catalog import load
from astrolog.db.connect import connect
from astrolog.spine import declarations as decl
from astrolog.spine import identify
from astrolog.spine import object_answer as risposta
from astrolog.spine.stages import StageName, invalidate
from conftest import real_bundle
from identify_bench import M31, M83, corri, oggetto_di, posa


def _arriva_il_catalogo(conn, frames):
    """Come `api.app._load_catalog`: il catalogo entra e i frame tornano a identify."""
    assert load.load_catalog(conn, real_bundle()) > 20000
    invalidate(conn, frames, StageName.IDENTIFY)
    corri(conn)


def test_a_correction_made_without_the_catalog_holds_when_the_sky_names_the_object(db_path):
    conn = connect(db_path)
    frame = posa(conn, obj="M 31", cielo=M31, hash_="a")
    corri(conn)
    risposta.declare_object(conn, "M 31", name="M 45")
    _arriva_il_catalogo(conn, [frame])
    assert oggetto_di(conn, frame)["catalog_slug"] == "m-45"


def test_a_free_header_name_corrected_without_the_catalog_holds_too(db_path):
    """Non solo le sigle: "Andromeda" non e' una designazione, il cielo col catalogo dice m-31; la
    correzione scritta senza catalogo lo ricorda (Marco, 29/11/2026)."""
    conn = connect(db_path)
    frame = posa(conn, obj="Andromeda", cielo=M31, hash_="a")
    corri(conn)
    risposta.declare_object(conn, "Andromeda", name="M 45")
    _arriva_il_catalogo(conn, [frame])
    assert oggetto_di(conn, frame)["catalog_slug"] == "m-45"


def test_a_new_frame_with_the_designation_follows_it_as_with_the_catalog_in(db_path):
    """Corretto "M 31" senza catalogo; dopo arriva una posa "M 31" col cielo su M 83. La sigla
    decide (`sky_disagrees` tiene m-31 come ipotesi), quindi e' la card corretta: come col
    catalogo gia' dentro, segue la correzione."""
    conn = connect(db_path)
    vecchio = posa(conn, obj="M 31", cielo=M31, hash_="a")
    corri(conn)
    risposta.declare_object(conn, "M 31", name="M 45")
    _arriva_il_catalogo(conn, [vecchio])
    nuovo = posa(conn, obj="M 31", cielo=M83, hash_="b")
    corri(conn)
    assert oggetto_di(conn, vecchio)["catalog_slug"] == "m-45"
    assert oggetto_di(conn, nuovo)["catalog_slug"] == "m-45"


def test_a_correction_rewritten_with_the_catalog_forgets_it_was_made_without(db_path):
    conn = connect(db_path)
    posa(conn, obj="Andromeda", hash_="a")
    corri(conn)
    risposta.correct_object(conn, "Andromeda", name="M 45")
    assert risposta.made_without_catalog(conn, "Andromeda")
    assert load.load_catalog(conn, real_bundle()) > 20000
    risposta.correct_object(conn, "Andromeda", name="M 83")
    assert not risposta.made_without_catalog(conn, "Andromeda")


def test_a_correction_on_a_card_of_names_leaves_the_frames_the_sky_put_elsewhere(db_path):
    """Col catalogo gia' dentro: la card "Andromeda" e' dei frame senza cielo; quello che il
    cielo mette su m-31, con lo stesso header, non la segue."""
    conn = connect(db_path)
    assert load.load_catalog(conn, real_bundle()) > 20000
    senza = posa(conn, obj="Andromeda", hash_="a")
    col_cielo = posa(conn, obj="Andromeda", cielo=M31, hash_="b")
    corri(conn)
    risposta.declare_object(conn, "Andromeda", name="M 45")
    invalidate(conn, [senza, col_cielo], StageName.IDENTIFY)
    corri(conn)
    assert oggetto_di(conn, senza)["catalog_slug"] == "m-45"
    assert oggetto_di(conn, col_cielo)["catalog_slug"] == "m-31"


def test_a_rule_pointing_at_a_name_goes_to_its_catalog_entry(db_path):
    """Regola appresa senza catalogo, bersaglio "M 45" come nome; frame senza cielo."""
    conn = connect(db_path)
    frame = posa(conn, obj="M 31", hash_="a")
    decl.learn(conn, "object", "M 31", "M 45")
    _arriva_il_catalogo(conn, [frame])
    obj = oggetto_di(conn, frame)
    assert obj["catalog_slug"] == "m-45"
    assert (obj["identity_method"], obj["identity_confidence"]) == ("user", "user")
    # la proposta dal nome del file legge la stessa regola
    voce = identify.catalog_entry_of_name(conn, "M 31")
    assert voce is not None and voce.slug == "m-45"


def _foto(conn, chiave, sha="a"):
    conn.execute(
        "INSERT INTO production_previews (owner_kind, owner_key, optics, camera, sha256,"
        " updated_at) VALUES ('object', ?, 'RedCat', 'ASI', ?, 'x')",
        (chiave, sha * 64),
    )


def _chiavi_delle_foto(conn):
    return sorted(r[0] for r in conn.execute("SELECT owner_key FROM production_previews"))


def test_a_photo_put_without_the_catalog_follows_the_object_to_its_slug(db_path):
    """#112: la foto messa su "M 31" senza catalogo va su `m-31` quando il catalogo arriva."""
    conn = connect(db_path)
    frame = posa(conn, obj="M 31", cielo=M31, hash_="a")
    corri(conn)
    _foto(conn, "M 31")
    _arriva_il_catalogo(conn, [frame])
    assert oggetto_di(conn, frame)["catalog_slug"] == "m-31"
    assert _chiavi_delle_foto(conn) == ["m-31"]


def test_a_photo_on_a_card_answered_with_its_own_name_follows_it_too(db_path):
    """Rispondere a "M 31" con "M 31" non sposta niente: la foto segue lo slug come senza
    risposta (revisore di #112)."""
    conn = connect(db_path)
    frame = posa(conn, obj="M 31", cielo=M31, hash_="a")
    corri(conn)
    _foto(conn, "M 31")
    risposta.declare_object(conn, "M 31", name="M 31")
    corri(conn)
    _arriva_il_catalogo(conn, [frame])
    assert oggetto_di(conn, frame)["catalog_slug"] == "m-31"
    assert _chiavi_delle_foto(conn) == ["m-31"]


def test_a_photo_stays_on_the_name_another_object_still_carries(db_path):
    """Due pose "Andromeda": una il cielo la porta su m-31, l'altra senza cielo resta la card
    "Andromeda". La foto e' ancora di quella card: non si sposta."""
    conn = connect(db_path)
    senza = posa(conn, obj="Andromeda", hash_="a")
    col_cielo = posa(conn, obj="Andromeda", cielo=M31, hash_="b")
    corri(conn)
    _foto(conn, "Andromeda")
    _arriva_il_catalogo(conn, [senza, col_cielo])
    assert oggetto_di(conn, col_cielo)["catalog_slug"] == "m-31"
    assert oggetto_di(conn, senza)["catalog_slug"] is None
    assert _chiavi_delle_foto(conn) == ["Andromeda"]


def test_a_photo_left_by_a_merge_does_not_come_back_when_the_kept_one_goes(db_path):
    """Unione "Pippo" in "Pluto": resta la foto di Pluto, quella di Pippo no. Tolta la foto di
    Pluto, quella scartata non deve ricomparire al giro dopo (revisore di #112)."""
    conn = connect(db_path)
    frames = [posa(conn, obj="Pippo", hash_="a"), posa(conn, obj="Pluto", hash_="b")]
    corri(conn)
    _foto(conn, "Pippo", "a")
    _foto(conn, "Pluto", "b")
    risposta.declare_object(conn, "Pippo", name="Pluto")
    corri(conn)
    conn.execute("DELETE FROM production_previews WHERE owner_key = 'Pluto'")
    invalidate(conn, frames, StageName.IDENTIFY)
    corri(conn)
    assert _chiavi_delle_foto(conn) == ["Pippo"]


def test_the_correction_under_the_slug_beats_the_one_under_the_old_name(db_path):
    conn = connect(db_path)
    frame = posa(conn, obj="M 31", cielo=M31, hash_="a")
    corri(conn)
    risposta.correct_object(conn, "M 31", name="M 45")
    assert load.load_catalog(conn, real_bundle()) > 20000
    risposta.correct_object(conn, "m-31", slug="m-83")
    invalidate(conn, [frame], StageName.IDENTIFY)
    corri(conn)
    assert oggetto_di(conn, frame)["catalog_slug"] == "m-83"
