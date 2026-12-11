"""La pagina **Attrezzatura**: *"con cosa ho ripreso, e quanto"*.

Gli strumenti li scrive la spina leggendo gli header; qui si leggono, raccolti per genere. Ogni
numero viene dai file o da una risposta dell'utente: dove non c'e', la pagina dice **perche'**
invece di scrivere uno zero (`docs/domini/attrezzatura.md`).
"""

import json
from unittest import mock

import pytest
from fastapi.testclient import TestClient

from astrolog.api.app import create_app
from astrolog.clock import now_iso
from astrolog.db import idlist
from astrolog.db.connect import connect
from astrolog.optics_limits import seeing_floor_arcsec
from astrolog.spine import gear_numbers, gear_usage
from astrolog.units import scale_arcsec_px
from conftest import db, insert_frame
from group_bench import ROMA, attrezzo, cielo, corri, filtro, luogo, posa, prepara

SCALA = 1.23  # arcosecondi per pixel, come li misura il riconoscitore


def setup(conn, optics_id, camera_id, focal_mm):
    return conn.execute(
        "INSERT INTO rigs(optics_id, camera_id, focal_mm, detected, created_at)"
        " VALUES(?, ?, ?, 1, ?)",
        (optics_id, camera_id, focal_mm, now_iso()),
    ).lastrowid


def risolta(conn, frame_id, *, scala=SCALA, larghezza=1.5, altezza=1.0):
    """Il cielo misurato su quel frame: e' da qui che esce quanto inquadra un setup."""
    cielo(conn, frame_id, 10.0, 41.0, scale=scala, rotation=None, width=larghezza, height=altezza)


def gear(client):
    risposta = client.get("/api/v1/gear")
    assert risposta.status_code == 200, risposta.text
    return risposta.json()


def pezzi(pagina, kind):
    return [p for p in pagina["instruments"] if p["kind"] == kind]


@pytest.fixture
def archivio(db_path):
    """Un setup che ha ripreso -- ottica, camera, due frame risolti in Ha -- piu' una montatura
    che nessun file lega a niente, che e' il caso su cui la pagina deve dire la verita'."""
    conn = connect(db_path)
    try:
        prepara(conn)
        luogo(conn, ROMA)
        ottica = attrezzo(conn, "optics", "TS 130 APO", aperture_mm=130.0, focal_mm=910.0)
        camera = attrezzo(conn, "camera", "ASI2600MM", camera_type="mono", pixel_size_um=3.76)
        attrezzo(conn, "mount", "EQ6-R", payload_kg=20.0)
        addosso = {
            k: attrezzo(conn, k, f"Il mio {k}") for k in ("filter_wheel", "focuser", "guide_camera")
        }
        rig = setup(conn, ottica, camera, 910.0)
        ha = filtro(conn, "Ha", "HA")
        for n, quando in enumerate(("2024-05-18T22:00:00Z", "2024-05-18T23:00:00Z")):
            f = posa(conn, quando=quando, filtro_id=ha, esposizione=300.0, hash_=f"p{n}")
            conn.execute(
                "UPDATE frames SET rig_id = ?, filter_wheel_id = ?, focuser_id = ?,"
                " guide_camera_id = ? WHERE id = ?",
                (rig, *addosso.values(), f),
            )
            risolta(conn, f)
        corri(conn)
        conn.commit()
    finally:
        conn.close()
    with TestClient(create_app(db_path), base_url="http://localhost") as c:
        yield c


def parti(setup):
    return [(p["kind"], p["name"], p["frames"]) for p in setup["parts"]]


def test_a_rig_says_every_part_its_frames_used(archivio):
    """Il setup completo: oltre a ottica e camera, cio' che i suoi frame dicono di aver usato --
    ruota, focheggiatore, camera di guida, filtri -- ognuno con quanti frame. Nell'ordine fisso
    delle parti; la montatura non c'e' perche' nessun frame la porta."""
    setup_ = gear(archivio)["rigs"][0]  # il piu' usato: quello della fixture
    assert parti(setup_) == [
        ("filter_wheel", "Il mio filter_wheel", 2),
        ("focuser", "Il mio focuser", 2),
        ("guide_camera", "Il mio guide_camera", 2),
        ("filter", "Ha", 2),
    ]
    assert all(p["id"] is not None for p in setup_["parts"])


def test_a_part_carried_only_by_choice_is_counted_like_the_others(archivio):
    """Riduttore e ottica di guida stanno sui frame solo perche' li hai scelti: una volta li',
    il setup li elenca coi loro frame e lo strumento ha le sue ore, dopo gli strumenti che i file
    nominano e prima dei filtri."""
    with db(archivio) as conn:
        riduttore = attrezzo(conn, "reducer", "0,8x")
        guida = attrezzo(conn, "guide_scope", "30 mm f/4")
        conn.execute("UPDATE frames SET reducer_id = ?, guide_scope_id = ?", (riduttore, guida))
        gear_usage.write(conn)  # come a fine giro di uno stadio
        conn.commit()

    pagina = gear(archivio)
    generi = [p["kind"] for p in pagina["rigs"][0]["parts"]]
    assert [g for g in generi if g in ("reducer", "guide_scope", "filter")][:3] == [
        "reducer",
        "guide_scope",
        "filter",
    ]
    assert [
        (p["frames"], p["chosen"]) for p in pagina["rigs"][0]["parts"] if p["kind"] == "reducer"
    ] == [(2, False)]
    assert pezzi(pagina, "reducer")[0]["frames"] == 2
    assert pezzi(pagina, "guide_scope")[0]["no_hours"] is None


def test_a_rig_used_with_two_of_a_kind_lists_both_most_used_first(archivio):
    """Due programmi di ripresa, due ruote: si elencano tutti, dal piu' usato. Nasconderne uno
    farebbe sembrare che non sia mai stato usato (Marco, 11/10/2026). Una copia riscritta non
    conta, come nelle ore."""
    with db(archivio) as conn:
        rig = conn.execute("SELECT id FROM rigs WHERE optics_id IS NOT NULL").fetchone()[0]
        altra = attrezzo(conn, "filter_wheel", "Ruota vecchia")
        for n, (programma, ruota) in enumerate(
            [("N.I.N.A.", None), ("N.I.N.A.", None), ("N.I.N.A.", None), ("ASIAIR", altra)]
        ):
            f = posa(conn, quando=f"2024-05-19T2{n}:00:00Z", esposizione=60.0, hash_=f"s{n}")
            conn.execute(
                "UPDATE frames SET rig_id = ?, software = ?, filter_wheel_id = ? WHERE id = ?",
                (rig, programma, ruota, f),
            )
        copia = posa(conn, quando="2024-05-19T23:30:00Z", hash_="copia", copia_di=f)
        conn.execute("UPDATE frames SET rig_id = ?, software = 'ASIAIR' WHERE id = ?", (rig, copia))
        gear_usage.write(conn)
        conn.commit()
    setup_ = gear(archivio)["rigs"][0]  # il piu' usato: quello della fixture
    assert [p for p in parti(setup_) if p[0] in ("software", "filter_wheel")] == [
        ("filter_wheel", "Il mio filter_wheel", 2),
        ("filter_wheel", "Ruota vecchia", 1),
        ("software", "N.I.N.A.", 3),
        ("software", "ASIAIR", 1),
    ]
    # il programma non e' uno strumento: non ha un id
    assert [p["id"] for p in setup_["parts"] if p["kind"] == "software"] == [None, None]
    # e niente qui e' una scelta tua: lo dicono i file
    assert not any(p["chosen"] for p in setup_["parts"])


def test_a_part_renamed_reads_with_its_new_name(archivio):
    """Il nome di una parte e' quello dello strumento adesso, non quello di quando si e' contato."""
    with db(archivio) as conn:
        conn.execute("UPDATE instruments SET name = 'EAF' WHERE kind = 'focuser'")
        conn.commit()
    setup_ = gear(archivio)["rigs"][0]  # il piu' usato: quello della fixture
    assert ("focuser", "EAF", 2) in parti(setup_)


@pytest.mark.parametrize("genere", ["filter_wheel", "focuser", "guide_camera"])
def test_a_piece_the_files_name_on_every_frame_has_its_hours(archivio, genere):
    """La ruota portafiltri, il focheggiatore e la camera di guida stanno **sul frame**, non sul
    setup: i file dicono quale hai usato per ogni scatto, quindi le loro ore si sanno davvero.

    E' la differenza con la **montatura**, che nessun header lega a un frame e che infatti dice
    perche' non ne ha. Provati tutti e tre: con uno solo si potevano togliere le altre due strade
    senza che niente cadesse."""
    pezzo = pezzi(gear(archivio), genere)[0]

    assert pezzo["frames"] == 2
    assert pezzo["integration_s"] == 600.0


def test_a_kind_no_frame_of_yours_names_has_hours_the_app_cannot_know(db_path):
    """Chi riprende con un programma che la ruota non la scrive se la puo' **scrivere a mano** --
    ma allora le sue ore l'app non le sa, e un bel `0 frame` sarebbe un dato falso, non una misura.

    La regola e' **per archivio**, non per genere: la stessa ruota dice due cose diverse a due
    utenti, e a deciderlo e' cio' che i loro file dicono. Senza questa riga, chi usa un
    programma che non la scrive leggeva zero accanto a uno strumento di cui non si sa niente."""
    conn = connect(db_path)
    try:
        prepara(conn)
        attrezzo(conn, "filter_wheel", "EFW 7x36", slots=7)
        corri(conn)
        gear_usage.write(conn)  # come a fine giro di uno stadio
        conn.commit()
    finally:
        conn.close()
    with TestClient(create_app(db_path), base_url="http://localhost") as client:
        ruota = pezzi(gear(client), "filter_wheel")[0]

    assert ruota["frames"] is None
    assert ruota["integration_s"] is None
    assert ruota["no_hours"] == "files_silent"


def test_a_frame_with_no_rig_still_gives_the_wheel_its_hours(db_path):
    """Un frame che nomina la ruota ma **non ha setup** -- l'header non dice la camera -- conta
    comunque nelle ore della ruota: con una giunzione secca sui setup resterebbe fuori.

    E' il caso di chi riprende con N.I.N.A. senza `INSTRUME`: il setup non nasce, la ruota si'."""
    conn = connect(db_path)
    try:
        prepara(conn)
        luogo(conn, ROMA)
        ruota = attrezzo(conn, "filter_wheel", "EFW 7x36")
        senza = posa(conn, quando="2024-05-18T22:00:00Z", esposizione=300.0, hash_="p0")
        conn.execute(
            "UPDATE frames SET rig_id = NULL, filter_wheel_id = ? WHERE id = ?", (ruota, senza)
        )
        corri(conn)
        gear_usage.write(conn)  # come a fine giro di uno stadio
        conn.commit()
    finally:
        conn.close()
    with TestClient(create_app(db_path), base_url="http://localhost") as client:
        scritta = pezzi(gear(client), "filter_wheel")[0]

    assert scritta["frames"] == 1
    assert scritta["integration_s"] == 300.0


def test_the_shapes_of_the_link_pick_the_same_frames(archivio):
    """Il legame fra un frame e uno strumento ha **tre forme**: una che cerca i setup da se', per
    chi non ce li ha nel `FROM`, una che li usa dove sono gia' -- senza la ricerca correlata -- e le
    coppie (strumento, frame) per chi conta tutti gli strumenti insieme.

    Non sono due legami: li compone la stessa funzione, e questa prova e' la macchina che li tiene
    uguali. Se divergessero, ore e oggetti della stessa riga verrebbero da frame diversi."""
    from astrolog.spine import counts

    with connect(archivio.app.state.db_path) as conn:
        sola = set(
            conn.execute(
                f"SELECT i.id, f.id FROM instruments i JOIN frames f"  # noqa: S608 - frammenti nostri
                f" ON {counts.of('instrument')}"
            )
        )
        giunta = set(
            conn.execute(
                "SELECT i.id, f.id FROM frames f LEFT JOIN rigs g ON g.id = f.rig_id"  # noqa: S608
                f" JOIN instruments i ON {counts.of('instrument', rigs_joined=True)}"
            )
        )

        # e la terza, per chi conta tutti gli strumenti insieme raggruppando (`gear_usage`)
        coppie = {tuple(r) for r in conn.execute(f"SELECT * FROM ({counts.PIECE_FRAMES})")}  # noqa: S608

    assert sola == giunta
    assert {tuple(r) for r in sola} == coppie
    assert sola, "il banco non lega nessun frame a nessuno strumento: la prova non direbbe niente"


def test_the_page_lists_the_gear_you_own(archivio):
    """Gli strumenti che possiedi, **raccolti per genere**: un telescopio e una camera non si
    confrontano, e mescolarli farebbe leggere l'elenco come un mucchio."""
    pagina = gear(archivio)

    assert [p["name"] for p in pezzi(pagina, "optics")] == ["TS 130 APO"]
    assert [p["name"] for p in pezzi(pagina, "camera")] == ["ASI2600MM"]
    assert [p["name"] for p in pezzi(pagina, "mount")] == ["EQ6-R"]
    assert [f["name"] for f in pagina["filters"]] == ["Ha"]
    # il setup che ha ripreso e' in cima: l'ordine lo decide il backend, per tempo dato
    assert pagina["rigs"][0]["optics"] == "TS 130 APO"


def test_a_piece_says_how_much_you_shot_with_it(archivio):
    """Le ore di ogni strumento: e' il consuntivo per cui la pagina esiste. Le ore escono dalla
    stessa casa che le conta per oggetto e per notte, non da un conto suo."""
    setup_letto = gear(archivio)["rigs"][0]

    assert setup_letto["integration_s"] == 600.0


def test_a_rig_a_piece_and_a_filter_say_only_their_hours(archivio):
    """Di setup, strumenti e filtri la pagina dice **solo le ore** (Marco, 11/10 e 24/10/2026):
    notti e oggetti non escono, e il setup non dice i suoi frame. Strumenti e filtri tengono
    `frames` solo per i gesti, Unisci ed Elimina, che dicono quanti frame si spostano o li usano."""
    pagina = gear(archivio)
    righe = [*pagina["rigs"], *pagina["instruments"], *pagina["filters"]]

    assert righe
    assert all("nights" not in r and "objects" not in r for r in righe)
    assert all("frames" not in r for r in pagina["rigs"])


def test_the_hours_of_a_piece_come_from_its_rigs(archivio):
    """Un'ottica e una camera non stanno su un frame: stanno su un **setup**, e le loro ore sono
    quelle dei setup che le portano -- non quelle dell'archivio. (Gli altri tre generi ci
    arrivano per l'altra strada, ed e' la prova qui sopra.)

    Nell'archivio c'e' apposta un frame ripreso con **un altro** setup: senza, un conto che
    prendesse tutti i frame darebbe gli stessi numeri e questa prova direbbe di si' senza
    guardare niente (visto verde sabotando, prima di aggiungerla)."""
    with db(archivio) as conn:
        altra = attrezzo(conn, "optics", "RC8", focal_mm=1624.0)
        camera = attrezzo(conn, "camera", "ASI533", pixel_size_um=3.76)
        altro = setup(conn, altra, camera, 1624.0)
        f = posa(conn, quando="2024-07-01T22:00:00Z", esposizione=900.0, hash_="altro setup")
        conn.execute("UPDATE frames SET rig_id = ? WHERE id = ?", (altro, f))
        gear_usage.write(conn)  # come a fine giro di uno stadio
        conn.commit()

    ottica = next(p for p in pezzi(gear(archivio), "optics") if p["name"] == "TS 130 APO")
    assert (ottica["frames"], ottica["integration_s"]) == (2, 600.0)


def test_a_piece_on_two_rigs_does_not_count_its_hours_twice(archivio):
    """La stessa camera su due setup: le sue ore sono la somma, **una volta sola**. Un conto
    scritto a mano su una giunzione le raddoppierebbe, ed e' il difetto che la casa comune evita."""
    with db(archivio) as conn:
        camera = conn.execute("SELECT id FROM instruments WHERE kind = 'camera'").fetchone()["id"]
        altra = attrezzo(conn, "optics", "RC8", focal_mm=1624.0)
        secondo = setup(conn, altra, camera, 1624.0)
        f = posa(conn, quando="2024-06-01T22:00:00Z", esposizione=120.0, hash_="altro setup")
        conn.execute("UPDATE frames SET rig_id = ? WHERE id = ?", (secondo, f))
        gear_usage.write(conn)  # come a fine giro di uno stadio
        conn.commit()

    letta = pezzi(gear(archivio), "camera")[0]
    assert (letta["frames"], letta["integration_s"]) == (3, 720.0)


def test_the_sky_of_a_rig_is_the_middle_value_not_the_average(archivio):
    """**Mediana, non media**: un frame risolto storto -- capita su un campo povero di stelle --
    sposterebbe la media e lascia ferma la mediana, e qui si descrive com'e' fatto un setup,
    non un caso. Con 1,2 / 1,23 / 6,0 la mediana e' 1,23 e la media 2,81."""
    with db(archivio) as conn:
        rig = conn.execute("SELECT id FROM rigs WHERE focal_mm = 910").fetchone()["id"]
        conn.execute("UPDATE pipeline_solutions SET scale_arcsec_px = 1.2 WHERE frame_id = 1")
        storta = posa(conn, quando="2024-05-19T22:00:00Z", esposizione=300.0, hash_="storta")
        conn.execute("UPDATE frames SET rig_id = ? WHERE id = ?", (rig, storta))
        risolta(conn, storta, scala=6.0)
        gear_usage.write(conn)  # come a fine giro di uno stadio
        conn.commit()

    setup_letto = next(r for r in gear(archivio)["rigs"] if r["focal_mm"] == 910)
    assert setup_letto["scale_arcsec_px"] == pytest.approx(SCALA), "il valore di mezzo"


def test_the_sky_of_a_rig_is_written_as_the_screen_reads_it(archivio):
    """La scala e il campo escono a due decimali: la mediana delle soluzioni ne porta quindici, e
    lo schermo ne mostrerebbe tre che non sono una misura."""
    with db(archivio) as conn:
        conn.execute(
            "UPDATE pipeline_solutions SET scale_arcsec_px = 1.234567, width_deg = 1.498765,"
            " height_deg = 0.987654"
        )
        gear_usage.write(conn)
        conn.commit()

    setup = next(r for r in gear(archivio)["rigs"] if r["focal_mm"] == 910)
    assert (setup["scale_arcsec_px"], setup["width_deg"], setup["height_deg"]) == (
        1.23,
        1.5,
        0.99,
    )


def test_a_frame_that_did_not_say_its_field_does_not_drag_the_others(archivio):
    """Una soluzione buona puo' non portare il rettangolo -- l'header non dice quanti pixel ha il
    sensore -- e quel vuoto **non e' uno zero**: esce dal conto invece di tirare giu' la mediana."""
    with db(archivio) as conn:
        conn.execute("UPDATE pipeline_solutions SET width_deg = NULL WHERE frame_id = 1")
        gear_usage.write(conn)  # come a fine giro di uno stadio
        conn.commit()

    setup_letto = next(r for r in gear(archivio)["rigs"] if r["focal_mm"] == 910)
    assert setup_letto["width_deg"] == pytest.approx(1.5)


def test_a_rig_says_the_sky_it_really_frames(archivio):
    """La scala e il campo **misurati** sui frame risolti, non calcolati da focale e pixel: su
    un setup con un riduttore il conto teorico direbbe un altro numero, giusto sulla carta e
    sbagliato nel cielo."""
    setup_letto = gear(archivio)["rigs"][0]

    assert setup_letto["scale_arcsec_px"] == pytest.approx(SCALA)
    assert setup_letto["width_deg"] == pytest.approx(1.5)
    assert setup_letto["height_deg"] == pytest.approx(1.0)


def test_a_rig_that_never_shot_says_nothing_about_the_sky(archivio):
    """Un setup senza frame risolti non ha una scala: la riga tace, invece di riempirsi con il
    numero che la scheda direbbe."""
    with db(archivio) as conn:
        ottica = attrezzo(conn, "optics", "RC8", aperture_mm=203.0, focal_mm=1624.0)
        camera = attrezzo(conn, "camera", "ASI533", pixel_size_um=3.76)
        setup(conn, ottica, camera, 1624.0)
        gear_usage.write(conn)  # come a fine giro di uno stadio
        conn.commit()

    nuovo = next(r for r in gear(archivio)["rigs"] if r["optics"] == "RC8")
    assert nuovo["scale_arcsec_px"] is None
    assert nuovo["width_deg"] is None and nuovo["integration_s"] == 0


def test_a_mount_has_no_hours_and_the_page_says_why(archivio):
    """Nessun frame porta questa montatura -- i file non la nominano e nessun setup ce l'ha: la
    riga non prende uno zero, che sarebbe un dato, ma dice che nessun setup la porta ancora."""
    montatura = pezzi(gear(archivio), "mount")[0]
    assert montatura["no_hours"] == "no_rig"

    assert montatura["integration_s"] is None
    assert montatura["frames"] is None
    assert montatura["payload_kg"] == 20.0, "la scheda pero' si legge tutta"


def test_no_filter_at_all_is_not_a_filter_you_own(archivio):
    """La riga con cui l'app segna un frame **senza vetro davanti** non e' un filtro che
    possiedi: in un elenco di cose tue sarebbe la prima voce di qualcosa che non hai -- e chi
    riprende a colori ce l'ha in cima."""
    with db(archivio) as conn:
        conn.execute(
            "INSERT INTO filters(name, passband, is_none, created_at) VALUES('None', 'NONE', 1, ?)",
            (now_iso(),),
        )
        gear_usage.write(conn)  # come a fine giro di uno stadio
        conn.commit()

    assert [f["name"] for f in gear(archivio)["filters"]] == ["Ha"]


def test_a_filter_says_which_band_it_passes(archivio):
    """Un filtro porta le bande **dichiarate** e le loro larghezze: e' cio' che distingue due
    filtri che a nome si somigliano. La banda che l'app ricava dal nome non si mostra: per un
    filtro che il vocabolario non riconosce vale `UNKNOWN`, che a schermo non dice niente."""
    with db(archivio) as conn:
        conn.execute(
            "INSERT INTO filter_bands(filter_id, band, width_nm)"
            " SELECT id, 'HA', 3.0 FROM filters WHERE name = 'Ha'"
        )
        gear_usage.write(conn)  # come a fine giro di uno stadio
        conn.commit()

    letto = gear(archivio)["filters"][0]
    assert letto["bands"] == [{"band": "HA", "width_nm": 3.0}]
    assert letto["integration_s"] == 600.0


def test_a_rewritten_copy_is_not_another_hour_of_gear(archivio):
    """La stessa regola dell'Archivio e delle Notti, e la stessa casa: una copia calibrata
    accanto al suo originale non e' un'altra ora di cielo."""
    prima = gear(archivio)["rigs"][0]
    with db(archivio) as conn:
        originale = conn.execute("SELECT id, rig_id FROM frames ORDER BY id LIMIT 1").fetchone()
        copia = posa(
            conn,
            quando="2024-05-18T22:00:00Z",
            esposizione=300.0,
            hash_="copia",
            copia_di=originale["id"],
        )
        conn.execute("UPDATE frames SET rig_id = ? WHERE id = ?", (originale["rig_id"], copia))
        gear_usage.write(conn)  # come a fine giro di uno stadio
        conn.commit()

    dopo = gear(archivio)["rigs"][0]
    assert dopo["integration_s"] == prima["integration_s"]


def test_a_frame_without_a_time_is_not_zero_hours_of_gear(archivio):
    """ "Non lo so" e "zero ore" restano due risposte diverse anche qui: il frame muto esce dalla
    somma e si conta a parte."""
    with db(archivio) as conn:
        conn.execute(
            "UPDATE frames SET exposure_s = NULL"
            " WHERE id = (SELECT id FROM pipeline_frames WHERE fingerprint = 'p1')"
        )
        gear_usage.write(conn)  # come a fine giro di uno stadio
        conn.commit()

    setup_letto = gear(archivio)["rigs"][0]
    assert setup_letto["integration_s"] == 300.0
    assert setup_letto["untimed"] == 1


def test_the_page_counts_nothing_and_the_writer_asks_per_page(archivio):
    """La pagina non conta niente: legge cio' che la spina ha scritto (Marco, 22/9/2026). E chi
    scrive chiede il cielo dei setup **per elenco, non per setup**: una domanda, che ci sia un
    setup o venti.

    La guardia e' sul **numero di chiamate**, non sul tempo: un tempo dipende dalla macchina, il
    conto no -- e cambia subito se un domani la domanda finisse dentro il giro degli strumenti."""
    quante = []
    vero = idlist.grouped

    def contando(conn, sql, ids, key, row):
        quante.append(len(ids))
        return vero(conn, sql, ids, key, row)

    with db(archivio) as conn:
        for n in range(12):
            ottica = attrezzo(conn, "optics", f"telescopio {n}", focal_mm=500.0 + n)
            setup(conn, ottica, None, 500.0 + n)
        gear_usage.write(conn)  # come a fine giro di uno stadio
        conn.commit()

    with mock.patch.object(idlist, "grouped", contando):
        pagina = gear(archivio)
        assert quante == [], "la pagina ha contato"
        with db(archivio) as conn:
            gear_usage.write(conn)

    assert len(pagina["rigs"]) > 10, "servono abbastanza strumenti perche' la domanda abbia senso"
    assert len(quante) == 1, f"il cielo dei setup: {quante}"


def test_an_empty_gear_page_is_an_answer_not_an_error(db_path):
    """A mani vuote non c'e' niente da mostrare, e non e' un guasto: e' lo stato di chi ha appena
    installato l'app."""
    with TestClient(create_app(db_path), base_url="http://localhost") as c:
        pagina = gear(c)

    assert pagina["instruments"] == [] and pagina["filters"] == [] and pagina["rigs"] == []


def test_a_mount_carried_by_the_frames_has_their_hours(archivio):
    """Quando i frame portano la montatura -- perche' il file la nomina o perche' l'hai data al
    setup -- la montatura ha ore, come gli altri strumenti."""
    with db(archivio) as conn:
        montatura = conn.execute("SELECT id FROM instruments WHERE kind = 'mount'").fetchone()[0]
        conn.execute("UPDATE frames SET mount_id = ?", (montatura,))
        gear_usage.write(conn)  # come a fine giro di uno stadio
        conn.commit()

    montata = pezzi(gear(archivio), "mount")[0]
    assert (montata["frames"], montata["integration_s"]) == (2, 600.0)


def test_a_mount_no_frame_carries_says_so_even_where_others_have_hours(archivio):
    """Dove altre montature hanno frame, una che non ne ha non ha fatto "zero ore": nessun setup
    la porta ancora, e la pagina lo dice. Le ore, dove ci sono, non portano un perche'."""
    with db(archivio) as conn:
        altra = conn.execute(
            "INSERT INTO instruments(kind, name, created_at) VALUES('mount', 'AM5', 'ora')"
        ).lastrowid
        conn.execute("UPDATE frames SET mount_id = ?", (altra,))
        gear_usage.write(conn)
        conn.commit()

    per_nome = {p["name"]: p for p in pezzi(gear(archivio), "mount")}
    assert (per_nome["EQ6-R"]["frames"], per_nome["EQ6-R"]["no_hours"]) == (0, "no_rig")
    assert per_nome["AM5"]["no_hours"] is None


@pytest.mark.parametrize("kind", ["reducer", "guide_scope"])
def test_a_piece_only_a_rig_can_carry_says_no_rig_carries_it(archivio, kind):
    """Riduttore e ottica di guida i file non li scrivono mai: "non indicato nei file" non dice
    cosa fare. Senza frame dicono che nessun setup li porta, anche dove un altro ne ha."""
    with db(archivio) as conn:
        attrezzo(conn, kind, "Fermo")
        gear_usage.write(conn)
        conn.commit()
    assert pezzi(gear(archivio), kind)[0]["no_hours"] == "no_rig"

    with db(archivio) as conn:
        usato = attrezzo(conn, kind, "Usato")
        conn.execute(f"UPDATE frames SET {kind}_id = ?", (usato,))  # noqa: S608 - test constant
        gear_usage.write(conn)
        conn.commit()
    per_nome = {p["name"]: p for p in pezzi(gear(archivio), kind)}
    assert (per_nome["Fermo"]["frames"], per_nome["Fermo"]["no_hours"]) == (0, "no_rig")
    assert per_nome["Usato"]["no_hours"] is None


def test_the_rig_floor_reads_the_binning_most_of_its_lights_were_taken_at(db_path):
    """#141: F del setup sulla scala col binning dei suoi light, come i giudizi dei frame; i frame
    di tipo ignoto non votano."""
    conn = connect(db_path)
    try:
        ottica = attrezzo(conn, "optics", "FRA400", aperture_mm=72.0)
        camera = attrezzo(conn, "camera", "ASI2600MM", pixel_size_um=3.76)
        rig = setup(conn, ottica, camera, 400.0)
        for n, (tipo, binning) in enumerate(
            [("light", 2)] * 3 + [("light", 1)] + [("unknown", 1)] * 5
        ):
            insert_frame(conn, f"b{n}", rig_id=rig, image_type=tipo, binning=binning)
        gear_numbers.write(conn)
        scritto = conn.execute(
            "SELECT numbers_json FROM gear_numbers WHERE subject = 'rig' AND subject_id = ?", (rig,)
        ).fetchone()[0]
    finally:
        conn.close()
    atteso = seeing_floor_arcsec(72.0, scale_arcsec_px(3.76, 400.0) * 2)
    assert json.loads(scritto)["seeing_floor"]["value"] == pytest.approx(atteso)
