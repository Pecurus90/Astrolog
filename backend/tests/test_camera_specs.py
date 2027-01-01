"""Le specifiche della camera: il pixel fisico e il colore su cui concordano i file, e la parola
dell'utente che nessun ricalcolo tocca. La convenzione di `XPIXSZ` e le sue fonti stanno nel
contratto, `docs/domini/spina-solve.md`.
"""

import sqlite3

import pytest

from astrolog.api.instrument_answer import CARD
from astrolog.spine import (
    camera_specs,
    gear,
    normalize,
    normalize_store,
    signature,
    unfiltered,
)
from astrolog.spine import declarations as decl
from astrolog.spine import signature_page as cards
from astrolog.spine.normalize import normalize_frames
from astrolog.units import most_frequent, physical_pixel_um
from conftest import porta, senza_soggetti, write_light
from test_normalize import one, run_normalize, scan

CAMERA = "ATR2600M"

# (nome, XPIXSZ, binning, pixel fisico atteso)
PIXEL_FISICO = [
    ("bin 1", 3.76, 1, 3.76),
    ("bin 2: XPIXSZ scritto col binning", 7.52, 2, 3.76),
    ("bin 3, senza la coda della divisione", 11.28, 3, 3.76),
    # un double vero non si taglia a 7 cifre: la coda float32 la toglie chi legge (pipeline/values)
    ("double vero, intero", 2.3456789, 1, 2.3456789),
    # in binario 11.4 / 3 fa 3.8000000000000003 e dividerebbe i voti con il 3.8 del bin 1
    ("bin 3, quoziente in decimale", 11.4, 3, 3.8),
    ("bin 3, sotto", 10.35, 3, 3.45),
    ("binning che non si sa", 3.76, None, None),
    ("pixel che non si sa", None, 2, None),
]  # fmt: skip


@pytest.mark.parametrize(
    "scritto, binning, fisico", [c[1:] for c in PIXEL_FISICO], ids=[c[0] for c in PIXEL_FISICO]
)
def test_the_physical_pixel_is_the_written_one_divided_by_the_binning(scritto, binning, fisico):
    assert physical_pixel_um(scritto, binning) == fisico


# (nome, {valore: file che lo dicono}, valore che vince)
PIU_FREQUENTE = [
    ("nessun file", {}, None),
    ("un valore solo", {3.76: 1}, 3.76),
    ("la maggioranza", {3.76: 3, 4.0: 1}, 3.76),
    ("pari in cima: nessuno", {3.76: 2, 4.0: 2}, None),
    ("pari in fondo non conta", {3.76: 3, 4.0: 1, 4.5: 1}, 3.76),
]  # fmt: skip


@pytest.mark.parametrize(
    "voti, vince", [c[1:] for c in PIU_FREQUENTE], ids=[c[0] for c in PIU_FREQUENTE]
)
def test_the_most_frequent_value_wins_and_a_tie_on_top_writes_nothing(voti, vince):
    assert most_frequent(voti) == vince


def scansiona(conn, cartella, *headers):
    """Una cartella nuova con un frame per header, scansionata. Ogni frame ha la sua data: con la
    stessa data, camera ed esposizione sarebbero copie l'una dell'altra."""
    for n, header in enumerate(headers):
        campi = {"INSTRUME": CAMERA, **header}
        write_light(cartella / f"posa{n}.fits", date=f"2024-05-17T21:{n:02d}:00", **campi)
    scan(conn, cartella)


def pose(conn, cartella, *headers):
    """Come `scansiona`, e poi normalizzate."""
    scansiona(conn, cartella, *headers)
    run_normalize(conn)


def colonna(conn, campo):
    return one(conn, f"SELECT {campo} FROM instruments WHERE name = ?", (CAMERA,))  # noqa: S608


def camera_id(conn, name=CAMERA):
    return one(conn, "SELECT id FROM instruments WHERE name = ?", (name,))


BIN1 = {"XPIXSZ": 3.76, "XBINNING": 1}


@pytest.mark.parametrize(
    ("headers", "raffredda"),
    [
        ([{"SET-TEMP": -10.0, "CCD-TEMP": -9.8}, {}], 1),  # one setpoint is enough
        ([{"SET-TEMP": -10.0, "BAYERPAT": "RGGB", "ISO": "800"}], 1),
        ([{"BAYERPAT": "RGGB", "CCD-TEMP": 13.0, "ISO": "800"}], 0),  # a Canon through ASIAIR
        ([{"BAYERPAT": "RGGB"}], 0),
        ([{"BAYERPAT": "RGGB", "CCD-TEMP": 21.0}], None),
        ([{"BAYERPAT": "RGGB"}, {"BAYERPAT": "RGGB", "CCD-TEMP": 21.0}], None),
        ([{}], None),  # mono without a word
        ([{"CCD-TEMP": 21.0}], None),
    ],
)
def test_the_files_say_whether_the_camera_cools(conn, tmp_path, headers, raffredda):
    """Issue #168: SET-TEMP e' il freddo chiesto; ISO, o una matrice a colori senza temperature,
    e' una reflex; il resto non si sa."""
    pose(conn, tmp_path / "lib", *headers)
    assert colonna(conn, "cooled") == raffredda


FREDDA = {"SET-TEMP": -10.0, "CCD-TEMP": -9.8, "BAYERPAT": "RGGB"}
MATRICE = {"BAYERPAT": "RGGB"}


@pytest.mark.parametrize(
    ("primi", "via", "poi", "raffredda"),
    [
        ([FREDDA, FREDDA], [0, 1], [], 1),  # every file gone: what they said stays
        ([FREDDA, MATRICE], [0], [], 1),  # the one with the setpoint gone
        ([MATRICE], [0], [FREDDA], 1),  # a setpoint beats what was said before
        ([MATRICE], [0], [{"CCD-TEMP": 20.0}], 0),
        ([{"CCD-TEMP": 20.0, **MATRICE}], [0], [], None),  # never known: no guess from no card
        ([{"CCD-TEMP": 20.0, **MATRICE}], [0], [MATRICE], None),  # the doubt stays too
        ([MATRICE], [], [{"CCD-TEMP": 20.0}], None),  # every file there: counted again
    ],
)
def test_what_the_files_said_of_cooling_outlives_them(conn, tmp_path, primi, via, poi, raffredda):
    """Tolti i FITS dopo lo stacking, la camera raffreddata resta raffreddata: una scheda che non
    c'e' piu' non e' una scheda senza temperatura."""
    lib = tmp_path / "lib"
    # an emptied folder reads as an unplugged disk: another camera's shot stays there
    write_light(lib / "altra.fits", date="2024-05-18T21:00:00", INSTRUME="Altra")
    pose(conn, lib, *primi)
    for n in via:
        (lib / f"posa{n}.fits").unlink()
    porta.fill(conn, one(conn, "SELECT id FROM pipeline_roots"), porta.Upto.SCANNED)
    if poi:
        altra = "2024-06-01T22:00:00"  # another night, or it is the same shot again
        campi = {"INSTRUME": CAMERA, **poi[0]}
        write_light(tmp_path / "poi" / "nuova.fits", date=altra, **campi)
        scan(conn, tmp_path / "poi")
    run_normalize(conn)
    camera_specs.from_files(conn)
    assert one(conn, "SELECT COUNT(*) FROM pipeline_files WHERE state = 'gone'") == len(via)
    assert colonna(conn, "cooled") == raffredda


def test_the_votes_of_different_binnings_add_up():
    """Bin 1 e bin 2 della stessa camera sono due righe e un voto solo: 2 + 2 battono 3."""
    muta = {"camera_id": 1, "cards": 1, "setpoints": 0, "temps": 0, "isos": 0}
    righe = [
        {**muta, "pixel_size_um": 3.76, "binning": 1, "naxis1": 200, "naxis2": 100, "color": 0,
         "n": 2},
        {**muta, "pixel_size_um": 7.52, "binning": 2, "naxis1": 100, "naxis2": 50, "color": 0,
         "n": 2},
        {**muta, "pixel_size_um": 4.0, "binning": 1, "naxis1": 300, "naxis2": 300, "color": 1,
         "n": 3},
    ]  # fmt: skip
    (detto,) = camera_specs._voted(righe).values()  # type: ignore[arg-type]
    assert (detto.camera_type, detto.pixel_size_um) == (None, 3.76)
    assert (detto.width_px, detto.height_px, detto.cooled) == (200, 100, None)


@pytest.mark.parametrize("raffredda", [True, False, None])
def test_the_cooling_written_from_the_files_reads_back(conn, tmp_path, raffredda):
    """La colonna tiene 0, 1 o niente; chi la rilegge ha si', no o non so."""
    pose(conn, tmp_path / "lib", BIN1)
    detto = normalize_store.CameraFromFiles("mono", 3.76, 200, 100, raffredda)
    normalize_store.set_camera_specs(conn, camera_id(conn), detto)
    assert normalize_store.camera_cooling(conn, camera_id(conn)) is raffredda


def test_your_word_on_cooling_beats_the_files(conn, tmp_path):
    pose(conn, tmp_path / "lib", {"SET-TEMP": -10.0})
    gear.declare_instrument(conn, camera_id(conn), {"cooled": False})
    camera_specs.from_files(conn)
    assert unfiltered.camera_card(conn, CAMERA, "cooled", colonna(conn, "cooled")) in (0, False)
    assert gear.camera_specs(conn)[camera_id(conn)]["cooled"] in (0, False)


def _in_coda(conn):
    return one(conn, "SELECT COUNT(*) FROM frame_stages WHERE stage = 'normalize'"
                     " AND status = 'pending'")  # fmt: skip


def test_a_vote_that_does_not_change_the_colour_requeues_nothing(conn, tmp_path):
    """Il voto rimette in coda i frame senza matrice solo se il colore della camera cambia: rifarlo
    uguale a ogni giro rilavorerebbe per niente, e riaprirebbe anche gli stadi dopo."""
    pose(conn, tmp_path / "lib", {"BAYERPAT": "RGGB"}, {"BAYERPAT": "RGGB"}, {})
    assert colonna(conn, "camera_type") == "color"
    camera_specs.from_files(conn)
    assert _in_coda(conn) == 0


RGGB = {"BAYERPAT": "RGGB"}


def test_the_poses_already_done_follow_a_camera_that_turns_colour(conn, tmp_path):
    """Il frame senza matrice entrato quando la camera non era ancora a colori rientra nel giro che
    la scopre a colori, e ne esce OSC con le altre: non resta un filtro da chiedere per sempre."""
    # (cartella, minuto, matrice): minuti diversi, o sarebbero copie l'una dell'altra
    for folder, poses in [("prima", [(0, {})]), ("poi", [(1, RGGB), (2, RGGB)])]:
        for minute, bayer in poses:
            write_light(tmp_path / folder / f"{minute}.fits", date=f"2024-05-17T21:0{minute}:00",
                        INSTRUME=CAMERA, FILTER="L", **bayer)  # fmt: skip
        scan(conn, tmp_path / folder)
        run_normalize(conn)
    filters = one(
        conn,
        "SELECT GROUP_CONCAT(DISTINCT COALESCE(fl.name, '-')) FROM frames f"
        " LEFT JOIN filters fl ON fl.id = f.filter_id",
    )
    assert filters == "OSC"
    assert _in_coda(conn) == 0


def test_a_final_vote_other_than_the_one_used_requeues(conn, tmp_path):
    """Se il voto di fine corsa non e' quello con cui i frame hanno scelto il filtro -- una corsa
    fermata prima dei frame che lo spostavano -- quelli senza matrice tornano in coda."""
    pose(conn, tmp_path / "lib", {"BAYERPAT": "RGGB"}, {"BAYERPAT": "RGGB"}, {})
    camera_specs.from_files(conn, {CAMERA: None})
    assert _in_coda(conn) == 1


def test_a_vote_under_a_colour_the_user_wrote_requeues_nothing(conn, tmp_path):
    """Se il colore l'ha scritto l'utente sulla scheda, il voto dei file non sposta nessun filtro:
    cambiare voto non rimette in coda niente."""
    pose(conn, tmp_path / "lib", {"BAYERPAT": "RGGB"}, {"BAYERPAT": "RGGB"}, {})
    gear.declare_instrument(conn, camera_id(conn), {"camera_type": "mono"})
    run_normalize(conn)
    conn.execute("UPDATE instruments SET camera_type = NULL WHERE name = ?", (CAMERA,))
    camera_specs.from_files(conn)
    assert colonna(conn, "camera_type") == "color"  # il voto e' cambiato
    assert _in_coda(conn) == 0


def test_the_pixel_follows_the_files_not_the_first_one(conn, tmp_path):
    """Il primo file che capita non decide per sempre: quando arrivano altri file che dicono
    un'altra cosa, vince il valore piu' frequente."""
    pose(conn, tmp_path / "uno", {"XPIXSZ": 4.0, "XBINNING": 1})
    assert colonna(conn, "pixel_size_um") == 4.0
    pose(conn, tmp_path / "due", BIN1, BIN1, BIN1)
    assert colonna(conn, "pixel_size_um") == 3.76


def test_files_at_bin_two_give_the_physical_pixel(conn, tmp_path):
    """Chi riprende a bin 2 ha `XPIXSZ` doppio nell'header: la camera ha il pixel fisico."""
    pose(conn, tmp_path / "lib", {"XPIXSZ": 7.52, "XBINNING": 2}, {"XPIXSZ": 7.52, "XBINNING": 2})
    assert colonna(conn, "pixel_size_um") == 3.76


def test_files_without_binning_do_not_vote(conn, tmp_path):
    """Senza binning non si sa quale pixel fisico dica `XPIXSZ`: quei file non contano."""
    pose(conn, tmp_path / "lib", {"XPIXSZ": 3.76}, {"XPIXSZ": 3.76})
    assert colonna(conn, "pixel_size_um") is None


def test_a_tie_writes_nothing(conn, tmp_path):
    """A pari file non c'e' un valore piu' frequente, e non si sceglie a caso."""
    pose(conn, tmp_path / "lib", BIN1, {"XPIXSZ": 4.0, "XBINNING": 1})
    assert colonna(conn, "pixel_size_um") is None


def test_a_calibrated_copy_does_not_vote(conn, tmp_path):
    """Una copia riscritta non e' un altro frame, e non vota: tolta lei, vince il valore che i
    frame veri dicono piu' spesso, invece di un pari costruito da una copia."""
    quattro = {"XPIXSZ": 4.0, "XBINNING": 1}
    pose(conn, tmp_path / "uno", BIN1, quattro, quattro)
    assert colonna(conn, "pixel_size_um") == 4.0
    ids = [r[0] for r in conn.execute("SELECT id FROM frames WHERE pixel_size_um = 4.0")]
    conn.execute("UPDATE frames SET copy_of = ? WHERE id = ?", (ids[0], ids[1]))
    pose(conn, tmp_path / "due", BIN1)  # un frame nuovo: il suo giro ricalcola la camera
    assert colonna(conn, "pixel_size_um") == 3.76


def test_a_stopped_run_still_writes_the_camera(conn, tmp_path):
    """Fermare la corsa a meta' non lascia la camera senza pixel fino alla prossima
    scansione: i frame gia' collegati votano anche cosi'."""
    scansiona(conn, tmp_path / "lib", BIN1, BIN1, BIN1)
    corsa = normalize_frames(conn)
    next(corsa)
    corsa.close()
    assert colonna(conn, "pixel_size_um") == 3.76


def test_a_run_that_breaks_still_writes_the_camera(conn, tmp_path, monkeypatch):
    """Una corsa che si schianta dopo aver lavorato dei frame li ha gia' scritti, e quelli non
    tornano in coda: la camera si ricalcola anche li', o resterebbe vuota fino al prossimo
    frame che arriva."""
    scansiona(conn, tmp_path / "lib", BIN1, BIN1)
    real, calls = normalize.frame_safely, []

    def breaks_after_one(*args):
        calls.append(1)
        if len(calls) > 1:  # il primo frame si lavora, poi la corsa si schianta
            raise sqlite3.OperationalError("database is locked")
        return real(*args)

    monkeypatch.setattr(normalize, "frame_safely", breaks_after_one)
    with pytest.raises(sqlite3.OperationalError):
        run_normalize(conn)
    assert colonna(conn, "pixel_size_um") == 3.76


def test_a_camera_left_without_files_forgets_what_they_said(conn, tmp_path):
    """Una camera che non ha piu' frame che votano non tiene il pixel di quando li aveva."""
    pose(conn, tmp_path / "uno", BIN1)
    conn.execute("UPDATE frames SET rig_id = NULL")
    pose(conn, tmp_path / "due", {**BIN1, "INSTRUME": "Un'altra camera"})
    assert colonna(conn, "pixel_size_um") is None


def test_the_colour_follows_the_files_too(conn, tmp_path):
    """La matrice di Bayer piu' frequente fa la camera a colori; la sua assenza non fa una
    camera mono, e un primo file senza matrice non decide per tutti."""
    pose(conn, tmp_path / "uno", BIN1)
    assert colonna(conn, "camera_type") is None
    pose(conn, tmp_path / "due", {**BIN1, "BAYERPAT": "RGGB"}, {**BIN1, "BAYERPAT": "RGGB"})
    assert colonna(conn, "camera_type") == "color"


def test_the_card_says_the_sensor_and_the_answer_stays_and_the_pixel_does_nothing(conn, tmp_path):
    """La risposta sui frame che non dicono il filtro parla del FILTRO, la scheda del SENSORE
    (`spine/signature.py`): scrivere "a colori" non la ritira -- la camera non si chiede piu',
    perche' un sensore nudo a colori E' OSC -- e tornando a mono la risposta e' ancora quella. Il
    pixel non c'entra con nessuna delle due."""
    pose(conn, tmp_path / "lib", {**BIN1, "FILTER": ""})
    cam = camera_id(conn)
    nessun_filtro(conn, CAMERA)
    gear.declare_instrument(conn, cam, {"pixel_size_um": 3.8})
    assert risposte(conn) == [(CAMERA, signature.FilterAnswer.NO_FILTER)]
    gear.declare_instrument(conn, cam, {"camera_type": "color"})
    assert risposte(conn) == []
    gear.declare_instrument(conn, cam, {"camera_type": "mono"})
    assert risposte(conn) == [(CAMERA, signature.FilterAnswer.NO_FILTER)]


def risposte(conn):
    """Le schede che chiedono il filtro, come le vede la pagina: camera del file e risposta."""
    return [
        (g["camera"], g["answer"] and g["answer"]["filter"])
        for g in cards.by_signature(conn)
        if g["asks_filter"]
    ]


def nessun_filtro(conn, camera_raw):
    """ "Nessun filtro" sulla firma del primo frame che scrive quella camera."""
    posa = conn.execute("SELECT * FROM frames WHERE instrument_raw = ?", (camera_raw,)).fetchone()
    chiave = signature.key_of(signature.parts_of(posa))
    signature.declare(conn, chiave, signature.Answer(filter=signature.FilterAnswer.NO_FILTER))


def test_the_unfiltered_answer_follows_the_camera_when_renamed(conn, tmp_path):
    """La risposta sui frame che non dicono il filtro e' agganciata alla firma, cioe' alla grafia
    del file: rinominare la camera non la sposta, e la scheda resta con la sua risposta."""
    pose(conn, tmp_path / "lib", {"FILTER": ""})
    nessun_filtro(conn, CAMERA)
    gear.declare_instrument(conn, camera_id(conn), {"name": "La mia mono"})
    assert risposte(conn) == [(CAMERA, signature.FilterAnswer.NO_FILTER)]


def test_merging_into_a_colour_camera_carries_the_answer_even_there(conn, tmp_path):
    """Unita a una camera a colori, la grafia che aveva risposto non si chiede piu', ma la risposta
    resta sulla sua firma: la scheda dice il sensore, la risposta dice il filtro, e tornando a mono
    la risposta e' ancora li' invece di essere sparita."""
    pose(
        conn,
        tmp_path / "lib",
        {"INSTRUME": "CAMA", "FILTER": ""},
        {"INSTRUME": "CAMB", "FILTER": ""},
    )
    a, b = camera_id(conn, "CAMA"), camera_id(conn, "CAMB")
    nessun_filtro(conn, "CAMA")
    gear.declare_instrument(conn, b, {"camera_type": "color"})
    gear.merge_instrument(conn, a, b)
    run_normalize(conn)
    assert risposte(conn) == []
    gear.declare_instrument(conn, b, {"camera_type": "mono"})
    run_normalize(conn)
    assert sorted(risposte(conn), key=str) == [
        ("CAMA", signature.FilterAnswer.NO_FILTER),
        ("CAMB", None),
    ]


# l'ottica scritta, o la scheda chiederebbe anche quella
RC8 = {"TELESCOP": "RC8"}


def test_the_unfiltered_poses_are_asked_per_camera(conn, tmp_path):
    """I frame che non dicono il filtro si raggruppano per firma -- qui una per camera --, la piu'
    numerosa in cima (`spine/signature_page.py`): `open` e' come un filtro che manca, un frame col
    suo filtro non si conta, e un file con la matrice contro uno senza non fa la camera a colori."""
    pose(
        conn,
        tmp_path / "lib",
        {"INSTRUME": "B mono", "FILTER": "open", **RC8},
        {"INSTRUME": "B mono", "FILTER": "", **RC8},
        {"INSTRUME": "B mono", "FILTER": "L", **RC8},
        {"INSTRUME": "A colori", "FILTER": "", **RC8},
        {"INSTRUME": "A colori", "BAYERPAT": "RGGB", **RC8},
    )
    schede = [senza_soggetti(g) for g in cards.by_signature(conn)]
    assert [(g["camera"], g["frames"], g["asks_filter"]) for g in schede] == [
        ("B mono", 2, True),
        ("A colori", 1, True),
    ]


def test_the_colour_normalize_reads_is_the_one_the_card_shows(conn, tmp_path):
    """Il colore con cui `normalize` decide il filtro (`unfiltered.is_colour`) e quello che la
    scheda mostra (`gear.camera_specs`) sono lo stesso fatto: cio' che l'utente ha scritto, poi il
    voto dei file. Se divergessero, la spina deciderebbe il filtro con un colore diverso da quello
    che l'utente sta guardando -- ed e' la meta' "scritto mono vince sul voto" a non avere prove."""
    pose(conn, tmp_path / "lib", {**BIN1, "BAYERPAT": "RGGB"}, {**BIN1, "BAYERPAT": "RGGB"})
    cam = camera_id(conn)

    def concordano():
        scheda = gear.camera_specs(conn)[cam]["camera_type"]
        assert unfiltered.is_colour(conn, CAMERA) == (scheda == "color")
        return scheda

    assert concordano() == "color"  # non c'e' niente di scritto: lo dicono i file
    gear.declare_instrument(conn, cam, {"camera_type": "mono"})
    assert concordano() == "mono"  # scritto mono: vince sul voto dei file
    gear.declare_instrument(conn, cam, {"camera_type": "color"})
    assert concordano() == "color"


def test_what_i_write_on_the_card_is_never_recomputed(conn, tmp_path):
    """Pixel e colore scritti dall'utente vincono su cio' che dicono i file, anche dopo che
    altri file sono arrivati; il rilevato resta nella sua colonna."""
    pose(conn, tmp_path / "uno", BIN1)
    gear.declare_instrument(conn, camera_id(conn), {"pixel_size_um": 3.8, "camera_type": "mono"})
    pose(conn, tmp_path / "due", BIN1, BIN1)
    letti = gear.camera_specs(conn)[camera_id(conn)]
    assert (letti["camera_type"], letti["pixel_size_um"]) == ("mono", 3.8)
    assert colonna(conn, "pixel_size_um") == 3.76


def test_the_resolution_is_the_whole_sensor_most_frequent_among_the_files(conn, tmp_path):
    """ADR 0021: la risoluzione e' il sensore intero, NAXIS per binning, la piu' frequente. Un
    file in bin 2 da 8 x 8 dice un sensore da 16 x 16; un file che non dice il binning non vota,
    perche' un binning ignoto non vale 1."""
    bin2 = {"XPIXSZ": 7.52, "XBINNING": 2}
    pose(conn, tmp_path / "lib", bin2, bin2, BIN1, {"XPIXSZ": 3.76}, {"XPIXSZ": 3.76})
    assert (colonna(conn, "width_px"), colonna(conn, "height_px")) == (16, 16)


@pytest.mark.parametrize(
    "riga",
    [
        {"binning": 1, "naxis1": 8, "naxis2": None},
        {"binning": 1, "naxis1": None, "naxis2": 8},
        {"binning": None, "naxis1": 8, "naxis2": 8},
    ],
)
def test_a_file_missing_one_side_or_its_binning_does_not_vote(riga):
    """Nightly 48778550796: un lato solo mancante non era mai provato."""
    assert camera_specs._whole_sensor(riga) is None
    assert camera_specs._whole_sensor({**riga, "binning": 2, "naxis1": 8, "naxis2": 4}) == (16, 8)


def test_the_resolution_i_write_wins_over_the_files(conn, tmp_path):
    pose(conn, tmp_path / "lib", BIN1)
    gear.declare_instrument(conn, camera_id(conn), {"width_px": 6248, "height_px": 4176})
    pose(conn, tmp_path / "due", BIN1)
    letti = gear.camera_specs(conn)[camera_id(conn)]
    assert (letti["width_px"], letti["height_px"]) == (6248, 4176)
    assert colonna(conn, "width_px") == 8


def test_every_field_i_write_on_the_card_survives_a_new_reading(conn, tmp_path):
    """Non solo pixel e colore: ogni campo della scheda scritto a mano resta com'e' quando altri
    file della stessa camera arrivano e la spina riscrive cio' che e' suo."""
    pose(conn, tmp_path / "uno", BIN1)
    # i campi della scheda di una camera (quelli che l'API accetta) fuori da pixel e colore: un
    # campo nuovo della scheda entra qui da solo, o la prova cade finche' non gli si da' un valore
    valori = {
        "brand": "ZWO", "model": "ASI2600MM", "weight_kg": 0.7, "notes": "la mia",
        "sensor": "IMX571", "adc_bits": 16, "cooling_c": 35.0,
        "thickness_mm": 17.5, "qe_pct": 91.0, "e_per_adu": 0.25, "full_well_e": 50000.0,
    }  # fmt: skip
    campi = [c for c in CARD["camera"] if c not in decl.CAMERA_SPECS]
    assert set(campi) == set(valori), campi
    scritti = {c: valori[c] for c in campi}
    gear.declare_instrument(conn, camera_id(conn), scritti)
    # file che dicono un altro pixel: la spina riscrive la sua colonna, e solo quella
    altro = {"XPIXSZ": 4.63, "XBINNING": 1}
    pose(conn, tmp_path / "due", altro, altro)
    assert colonna(conn, "pixel_size_um") == 4.63
    riga = conn.execute("SELECT * FROM instruments WHERE id = ?", (camera_id(conn),)).fetchone()
    assert {c: riga[c] for c in scritti} == scritti


def test_what_i_write_wins_field_by_field(conn, tmp_path):
    """Scrivere il pixel non spegne il colore letto dai file: si vince campo per campo."""
    pose(conn, tmp_path / "lib", {**BIN1, "BAYERPAT": "RGGB"})
    gear.declare_instrument(conn, camera_id(conn), {"pixel_size_um": 3.8})
    specs = gear.camera_specs(conn)[camera_id(conn)]
    assert (specs["pixel_size_um"], specs["camera_type"]) == (3.8, "color")


def test_merging_two_cameras_keeps_the_card_of_the_one_that_stays(conn, tmp_path):
    """Nell'unione vince la scheda della camera tenuta, e cio' che la camera assorbita diceva
    passa dove la tenuta non ha scritto niente. Non resta niente di orfano: rinominare poi la
    tenuta col nome dell'assorbita non riporta a galla la scheda sparita."""
    pose(conn, tmp_path / "lib", {**BIN1, "INSTRUME": "CAMA"}, {**BIN1, "INSTRUME": "CAMB"})
    a, b = camera_id(conn, "CAMA"), camera_id(conn, "CAMB")
    gear.declare_instrument(conn, a, {"pixel_size_um": 9.9, "camera_type": "mono"})
    gear.declare_instrument(conn, b, {"pixel_size_um": 5.5})
    gear.merge_instrument(conn, a, b)
    tenuta = gear.camera_specs(conn)[b]
    assert (tenuta["pixel_size_um"], tenuta["camera_type"]) == (5.5, "mono")
    orfane = "SELECT COUNT(*) FROM declarations WHERE entity_key = 'camera|CAMA'"
    assert one(conn, orfane) == 0
    gear.declare_instrument(conn, b, {"name": "CAMA"})
    assert gear.camera_specs(conn)[b]["pixel_size_um"] == 5.5


def test_renaming_carries_what_i_wrote_and_beats_leftovers(conn, tmp_path):
    """Rinominando, cio' che ho scritto va con lo strumento, e sotto il nome nuovo vince cio' che si
    sposta: li' non puo' esserci uno strumento vivo, solo resti."""
    pose(conn, tmp_path / "lib", BIN1)
    cam = camera_id(conn)
    gear.declare_instrument(conn, cam, {"pixel_size_um": 3.8})
    decl.write_declaration(conn, "instrument", "camera|Nuova", "pixel_size_um", 1.0)
    gear.declare_instrument(conn, cam, {"name": "Nuova"})
    assert gear.camera_specs(conn)[cam]["pixel_size_um"] == 3.8


def test_renaming_the_camera_keeps_what_i_wrote(conn, tmp_path):
    """La parola dell'utente e' agganciata al nome dello strumento: rinominarlo la porta con se'. E
    i frame che arrivano dopo, con la grafia vecchia nell'header, trovano la camera rinominata
    invece di ricrearne una senza la sua scheda."""
    pose(conn, tmp_path / "uno", BIN1)
    cam = camera_id(conn)
    gear.declare_instrument(conn, cam, {"pixel_size_um": 3.8})
    gear.declare_instrument(conn, cam, {"name": "La mia camera"})
    assert gear.camera_specs(conn)[cam]["pixel_size_um"] == 3.8
    pose(conn, tmp_path / "due", BIN1)
    assert one(conn, "SELECT COUNT(*) FROM instruments WHERE kind = 'camera'") == 1
    assert gear.camera_specs(conn)[cam]["pixel_size_um"] == 3.8
