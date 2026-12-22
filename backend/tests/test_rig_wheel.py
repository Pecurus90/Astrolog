"""I filtri del setup, posto per posto della ruota (attrezzatura.md, "I filtri del setup", passo
44.4.2.4): i nomi della ruota di N.I.N.A. abbinati ai filtri di AstroLog, il filtro scelto a mano,
«Senza ruota», e il nome che il piano manda al plugin."""

import pytest

from astrolog.db.connect import connect
from astrolog.spine import (
    backup,
    declarations,
    gear,
    gear_delete,
    night_setup,
    planner_create,
    rig_filters,
    rig_wheel,
    rigs,
)
from astrolog.spine.gear_create import create_filter, filter_declared
from astrolog.spine.rig_filters import Place
from astrolog.vocab.instruments import InstrumentKind
from group_bench import attrezzo, luogo
from night_bench import M42, nella_ruota, progetto, riga, setup

ORA = "2026-12-22T12:00:00+00:00"
PIANO = "/api/v1/stanotte/piano"
CASA = {"lat": 45.5455, "lon": 11.5354}


@pytest.fixture
def db(db_path):
    conn = connect(db_path)
    yield conn
    conn.close()


@pytest.fixture
def app(client_vuoto, db, monkeypatch):
    # the afternoon before a night with M 42 up
    monkeypatch.setattr("astrolog.api.night_plan.now_iso", lambda: "2026-12-12T15:00:00.000Z")
    monkeypatch.setattr("astrolog.spine.night_plan.now_iso", lambda: "2026-12-12T15:00:00.000Z")
    luogo(db)
    return client_vuoto, db


def _gemello(conn, rig, ruolo, nome):
    """Un secondo setup, senza ruota, che cambia solo l'ottica o la camera (`ruolo`) del primo."""
    pezzo = attrezzo(conn, ruolo, nome, **({"camera_type": "mono"} if ruolo == "camera" else {}))
    colonna = {"optics": "?, camera_id", "camera": "optics_id, ?"}[ruolo]
    nuovo = conn.execute(
        "INSERT INTO rigs(optics_id, camera_id, focal_mm, detected, created_at)"  # noqa: S608
        f" SELECT {colonna}, focal_mm, 1, created_at FROM rigs WHERE id = ?",
        (pezzo, rig),
    ).lastrowid
    return nuovo, rigs.key_of(conn, nuovo)


def _filtro(conn, nome, banda):
    return filter_declared(conn, nome, [{"band": banda}], ORA)


def _posti(conn, key):
    """Nome in N.I.N.A., filtro, confermato: un posto per riga."""
    return [(p.nina_name, p.filter_key, p.confirmed) for p in rig_filters.read(conn, key)]


def _nina(conn, key, *nomi):
    rig_wheel.from_nina(conn, key, nomi, ORA)


# ------------------------------------------------------------------ i nomi di N.I.N.A.


def test_the_profile_s_names_become_the_setup_s_filters(db):
    """Un setup fatto a mano, senza filtri in Attrezzatura: i nomi della lista nascono filtri, uno
    ignoto si chiede, un posto vuoto e' vuoto e non si chiede."""
    rig, key = setup(db)
    _nina(db, key, "L", "Ha", "Boh", "None", "Open")
    assert _posti(db, key) == [
        ("L", "lum", True),
        ("Ha", "hα", True),  # glifo-ok
        ("Boh", None, False),
        ("None", None, True),
        ("Open", None, True),
    ]
    assert rig_wheel.to_confirm(db, key) == [(3, "Boh")]
    assert night_setup.wheel_slots(db, rig, key) == 5  # the profile's, over the piece's 7
    crea = planner_create.rig_filters(db, rig)
    assert [f.name for f in crea.filters] == ["Lum", "Hα"]  # glifo-ok
    usi = db.execute("SELECT COUNT(*) FROM gear_usage WHERE subject = 'filter'").fetchone()[0]
    assert usi == 2


def test_the_letter_h_is_the_filter_ha_written_by_hand(db):
    """Il caso del 22/12: ruota «H», filtro «Ha» scritto a mano."""
    _, key = setup(db)
    _filtro(db, "Ha", "HA")
    _nina(db, key, "H")
    assert _posti(db, key) == [("H", "ha", True)]
    assert rig_wheel.names(db, key, False, None) == {"ha": "H"}


def test_a_standard_name_with_only_a_filter_of_yours_of_that_band_is_asked(db):
    """«Ha» con in Attrezzatura solo «Antlia 3nm»: si propone quello, e non nasce un secondo
    filtro; confermato, anche i frame con FILTER=Ha vanno li'."""
    rig, key = setup(db)
    mio = _filtro(db, "Antlia 3nm", "HA")
    _nina(db, key, "Ha", "L")
    assert _posti(db, key)[0] == ("Ha", "antlia 3nm", False)
    elle = rig_filters.owned(db)["lum"][0]
    assert rig_wheel.choose(db, rig, [mio, elle], ORA) == []
    assert _posti(db, key)[0] == ("Ha", "antlia 3nm", True)
    assert db.execute("SELECT standard FROM filters WHERE id = ?", (mio,)).fetchone()[0] == "ha"


def test_a_filter_of_another_band_does_not_take_the_standard_name(db):
    rig, key = setup(db)
    rosso = _filtro(db, "Mio rosso", "R")
    _nina(db, key, "Ha")
    rig_wheel.choose(db, rig, [rosso], ORA)
    assert _posti(db, key) == [("Ha", "mio rosso", True)]
    forma = db.execute("SELECT standard FROM filters WHERE id = ?", (rosso,)).fetchone()[0]
    assert forma is None


def test_a_name_taken_by_another_band_is_asked(db):
    _, key = setup(db)
    create_filter(db, "Hα", "OIII", ORA)  # glifo-ok
    _nina(db, key, "Ha")
    assert _posti(db, key) == [("Ha", None, False)]


def test_two_places_on_one_filter_ask_for_the_second(db):
    _, key = setup(db)
    _nina(db, key, "Ha", "H-alpha")
    assert [c for _, _, c in _posti(db, key)] == [True, False]
    assert rig_wheel.names(db, key, False, None)["hα"] == "Ha"  # glifo-ok


def test_an_unknown_name_confirmed_is_an_answer_for_the_scan_and_the_other_setups(db):
    rig, key = setup(db)
    elle = _filtro(db, "L", "L")
    _nina(db, key, "Pos 1")
    rig_wheel.choose(db, rig, [elle], ORA)
    assert declarations.meaning(db, "pos 1") == (None, "L")
    _, altro = setup(db, ottica="RedCat 51", camera="ASI1600MM")
    _nina(db, altro, "Pos 1")
    assert _posti(db, altro) == [("Pos 1", "l", True)]


def test_a_name_whose_frames_already_wait_takes_them_along(db):
    """I frame con FILTER=F1 hanno gia' fatto nascere «F1», banda ignota: confermare il posto e'
    la stessa risposta di Da confermare."""
    rig, key = setup(db)
    elle = _filtro(db, "L", "L")
    ignoto = create_filter(db, "F1", "UNKNOWN", ORA)
    _nina(db, key, "F1")
    assert _posti(db, key) == [("F1", None, False)]
    rig_wheel.choose(db, rig, [elle], ORA)
    assert db.execute("SELECT 1 FROM filters WHERE id = ?", (ignoto,)).fetchone() is None
    assert declarations.meaning(db, "f1") == (None, "L")


def test_the_same_names_again_change_nothing_and_keep_what_you_chose(db):
    rig, key = setup(db)
    rosso = _filtro(db, "Mio rosso", "R")
    _nina(db, key, "Ha")
    rig_wheel.choose(db, rig, [rosso], ORA)
    _nina(db, key, "Ha")
    assert _posti(db, key) == [("Ha", "mio rosso", True)]


def test_a_new_name_in_a_place_is_asked_and_remembers_the_old_one(db):
    """Riconosciuto vale il suo filtro, ignoto resta quello di prima: sempre da confermare."""
    rig, key = setup(db)
    _nina(db, key, "L", "R")
    _nina(db, key, "Ha", "Narrow")
    assert rig_filters.read(db, key) == [
        Place(0, "Ha", "L", "hα", False),  # glifo-ok
        Place(1, "Narrow", "R", "r", False),
    ]
    _nina(db, key, "Ha", "Narrow 2")  # changed again before the answer: the confirmed name stays
    assert rig_filters.read(db, key)[1] == Place(1, "Narrow 2", "R", "r", False)
    ids = rig_filters.owned(db)
    rig_wheel.choose(db, rig, [ids["hα"][0], ids["r"][0]], ORA)  # glifo-ok
    assert rig_filters.read(db, key)[1] == Place(1, "Narrow 2", None, "r", True)


def test_two_known_names_swapped_bring_their_filters(db):
    """F1 e F2 confermati e poi scambiati in N.I.N.A.: il filtro segue il nome, mai il posto."""
    rig, key = setup(db)
    elle, acca = _filtro(db, "L", "L"), _filtro(db, "Ha", "HA")
    _nina(db, key, "F1", "F2")
    rig_wheel.choose(db, rig, [elle, acca], ORA)
    _nina(db, key, "F2", "F1")
    assert _posti(db, key) == [("F2", "ha", True), ("F1", "l", True)]


def test_two_places_with_the_same_name_never_send_it_for_the_second_filter(db):
    """Il plugin confronta il nome: «Filtro» due volte e' il primo; il secondo resta col suo nome
    e il piano avvisa che nella ruota non c'e'."""
    rig, key = setup(db)
    elle, acca = _filtro(db, "L", "L"), _filtro(db, "Ha", "HA")
    _nina(db, key, "Filtro", "Filtro")
    rig_wheel.choose(db, rig, [elle, acca], ORA)
    nomi = rig_wheel.names(db, key, False, None)
    assert nomi["l"] == "Filtro"
    assert "ha" not in nomi
    assert declarations.meaning(db, "filtro") == (None, "L")  # the frames agree with the plan


def test_a_waiting_filter_put_in_a_place_and_named_by_another_follows_its_answer(db):
    """«F1» confermato L unisce il filtro in attesa «F1»: il posto che teneva quello lo segue."""
    rig, key = setup(db)
    elle = _filtro(db, "L", "L")
    ignoto = create_filter(db, "F1", "UNKNOWN", ORA)
    _nina(db, key, "F1", "F2")
    rig_wheel.choose(db, rig, [elle, ignoto], ORA)
    assert _posti(db, key) == [("F1", "l", True), ("F2", "l", True)]


def test_a_shorter_wheel_drops_its_last_places_and_none_keeps_the_filters(db):
    rig, key = setup(db, ruota=None)
    _nina(db, key, "L", "R", "Boh")
    _nina(db, key, "L", "R")
    assert len(_posti(db, key)) == 2
    _nina(db, key)
    assert _posti(db, key) == [(None, "lum", True), (None, "r", True)]
    assert night_setup.wheel_slots(db, rig, key) is None


# ------------------------------------------------------------------ a mano


def test_filters_by_hand_give_a_setup_without_frames_its_filters(db):
    """Issue #164: ruota scelta, nessun frame, nessun plugin."""
    rig, key = setup(db, ruota=5)
    elle, acca = _filtro(db, "L", "L"), _filtro(db, "Ha", "HA")
    rig_wheel.choose(db, rig, [elle, None, acca], ORA)
    assert rig_filters.read(db, key) == [
        Place(0, None, None, "l", True),
        Place(2, None, None, "ha", True),
    ]
    assert rig_wheel.names(db, key, False, None) is None  # N.I.N.A. never said: the project's name


def test_more_filters_than_places_and_a_strange_filter_are_refused(db):
    rig, key = setup(db, ruota=1)
    elle = _filtro(db, "L", "L")
    with pytest.raises(rig_wheel.PlacesError):
        rig_wheel.choose(db, rig, [elle, elle], ORA)
    with pytest.raises(rigs.NotOfKindError):
        rig_wheel.choose(db, rig, [999], ORA)
    _nina(db, key, "L")
    with pytest.raises(rig_wheel.PlacesError):
        rig_wheel.choose(db, rig, [], ORA)
    with pytest.raises(LookupError):
        rig_wheel.choose(db, 999, [], ORA)


@pytest.mark.parametrize(
    ("nome", "filtro", "sicuro"),
    [("Narrow1", "ha", True), ("H-alpha", "ha", True), ("L", "lum", False), ("None", "ha", False)],
)
def test_the_profile_over_a_place_written_by_hand(db, nome, filtro, sicuro):
    """Ignoto: vale il filtro scritto a mano; uguale: confermato; diverso: vince il profilo, ma si
    chiede; vuoto in N.I.N.A.: si chiede senza perdere cio' che hai scritto."""
    rig, key = setup(db)
    rig_wheel.choose(db, rig, [_filtro(db, "Ha", "HA")], ORA)
    _nina(db, key, nome)
    assert _posti(db, key) == [(nome, filtro, sicuro)]


# ------------------------------------------------------------------ «Senza ruota»


def test_without_wheel_is_an_answer_and_a_wheel_takes_it_back(db):
    rig, key = setup(db)
    _nina(db, key, "Boh", "L")
    rigs.declare_no_wheel(db, rig, ORA)
    assert [p.position for p in rig_filters.read(db, key)] == [0]  # a plain list, no empty places
    p = night_setup.every(db)[0]
    assert (p.wheel, p.no_wheel, p.wheel_unknown, p.takes_wheel) == (False, True, False, False)
    assert _posti(db, key) == [(None, "lum", True)]
    assert night_setup.for_the_night(db, key).filter_s == 0.0
    assert "filter_wheel" not in rigs.chosen_for(db, rig)
    ruota = db.execute("SELECT id FROM instruments WHERE kind = 'filter_wheel'").fetchone()[0]
    rigs.declare_part(db, rig, InstrumentKind.FILTER_WHEEL, ruota)
    assert not rigs.says_no_wheel(db, key)
    assert night_setup.for_the_night(db, key).filter_s is None


@pytest.mark.parametrize(
    ("colore", "prende"), [(False, True), (True, False)], ids=["mono", "a colori"]
)
def test_a_profile_s_wheel_is_taken_by_a_mono_setup_with_none_known(app, colore, prende):
    """Issue #163: su un setup a colori senza ruota nota puo' essere il setup sbagliato."""
    client, conn = app
    rig, key = setup(conn, colore=colore, ruota=None)
    riga(conn, progetto(conn, key, M42, slug="m-42"), "l", 5)
    corpo = {"setup_id": rig, "nina": {**CASA, "filtri": nella_ruota("L")}}
    avvisi = client.post(PIANO, json=corpo).json()["avvisi"]
    assert bool(_posti(conn, key)) is prende
    assert any("non ha ruota" in a for a in avvisi) is not prende
    assert night_setup.every(conn)[0].wheel is prende


# ------------------------------------------------------------------ camera a colori


def test_on_a_colour_camera_the_matrix_keeps_its_place_and_never_red(db):
    rig, key = setup(db, colore=True)
    create_filter(db, "OSC", "OSC", ORA, standard="osc")
    _nina(db, key, "R", "L", "Dual")
    ids = rig_filters.owned(db)
    duo = _filtro(db, "L-eXtreme", "HA")
    rig_wheel.choose(db, rig, [ids["r"][0], ids["lum"][0], duo], ORA)
    nomi = rig_wheel.names(db, key, True, None)
    assert (nomi["osc"], nomi["l-extreme"]) == ("L", "Dual")
    assert [f.name for f in planner_create.rig_filters(db, rig).filters] == ["L-eXtreme"]
    rig_wheel.choose(db, rig, [ids["r"][0], None, duo], ORA)  # an empty place: all the light
    assert rig_wheel.names(db, key, True, None)["osc"] == "L"


def test_a_wheel_s_osc_position_gives_the_matrix_its_filter_before_any_frame(db):
    _, key = setup(db, colore=True)
    _nina(db, key, "OSC", "Ha")
    assert _posti(db, key)[0] == ("OSC", "osc", True)
    assert rig_wheel.names(db, key, True, None)["osc"] == "OSC"


def test_on_a_colour_camera_a_confirmed_filter_of_unknown_band_keeps_its_place(db):
    rig, key = setup(db, colore=True)
    strano = create_filter(db, "Strano", "UNKNOWN", ORA)
    _nina(db, key, "P1")
    rig_wheel.choose(db, rig, [strano], ORA)
    assert rig_wheel.names(db, key, True, None)["strano"] == "P1"


# ------------------------------------------------------------------ il posto giusto nel piano


@pytest.mark.parametrize(
    ("prima", "poi", "nome"),
    [
        (None, ["None", "Ha"], "Ha"),  # written by hand in the place N.I.N.A. calls empty
        (["Ha", "OIII"], ["Boh", "H-alpha"], "H-alpha"),  # the old proposal stays on «Boh»
        (["Ha", "OIII"], ["Boh", "Mah"], "Boh"),  # nobody says Ha: the proposal goes
    ],
)
def test_a_place_that_says_the_filter_comes_before_a_kept_proposal(db, prima, poi, nome):
    """Revisione 22/12: N.I.N.A. riprendeva l'Ha attraverso il posto vuoto."""
    rig, key = setup(db)
    acca = _filtro(db, "Ha", "HA")
    if prima is None:
        rig_wheel.choose(db, rig, [acca], ORA)
    else:
        _nina(db, key, *prima)
    _nina(db, key, *poi)
    assert rig_wheel.names(db, key, False, None)["ha"] == nome


def test_a_smaller_wheel_still_saves_and_a_filter_out_of_it_is_refused(db):
    rig, key = setup(db, ruota=2)
    elle = _filtro(db, "L", "L")
    rig_filters.write(db, key, [Place(3, None, None, "l", True)])  # from a wheel of four
    with pytest.raises(rig_wheel.PlacesError):
        rig_wheel.choose(db, rig, [None, None, None, elle], ORA)
    rig_wheel.choose(db, rig, [elle, None, None, None], ORA)
    assert _posti(db, key) == [(None, "l", True)]


def test_a_corrected_name_teaches_the_scan_the_new_filter(db):
    """Confermato per sbaglio e poi corretto: i frame nuovi seguono la correzione; salvare un altro
    posto non riscrive la risposta."""
    rig, key = setup(db)
    elle, acca = _filtro(db, "L", "L"), _filtro(db, "Ha", "HA")
    _nina(db, key, "Pos 1", "Pos 2")
    rig_wheel.choose(db, rig, [elle, None], ORA)
    rig_wheel.choose(db, rig, [acca, None], ORA)
    assert declarations.meaning(db, "pos 1") == (None, "Ha")
    declarations.learn(db, "filter", "Pos 1", "L", ORA)  # another setup's answer
    rig_wheel.choose(db, rig, [acca, elle], ORA)
    assert declarations.meaning(db, "pos 1") == (None, "L")


# ------------------------------------------------------------------ rinomina, unione, cancellazione


def test_a_merged_filter_without_frames_stays_among_the_setup_s_filters(db):
    rig, _ = setup(db)
    tre, quattro = _filtro(db, "S tre", "SII"), _filtro(db, "S quattro", "SII")
    rig_wheel.choose(db, rig, [tre], ORA)
    db.execute("UPDATE filters SET standard = NULL")
    gear.merge_filter(db, tre, quattro, ORA)
    assert [f.name for f in planner_create.rig_filters(db, rig).filters] == ["S quattro"]


def test_a_renamed_or_deleted_filter_leaves_no_stale_place(db):
    rig, key = setup(db)
    acca = _filtro(db, "Ha", "HA")
    _nina(db, key, "Ha")
    gear.declare_filter(db, acca, {"name": "Antlia Ha"}, now=ORA)
    assert _posti(db, key) == [("Ha", "antlia ha", True)]
    gear_delete.delete_filter(db, acca)
    assert _posti(db, key) == [("Ha", None, False)]
    altro, chiave = _gemello(db, rig, "optics", "RedCat 51")
    rig_wheel.choose(db, altro, [_filtro(db, "S", "SII")], ORA)
    gear_delete.delete_filter(db, rig_filters.owned(db)["s"][0])
    assert _posti(db, chiave) == []


def test_a_merged_camera_keeps_one_wheel_whole(db):
    """Il setup tenuto tiene i suoi posti, e «Senza ruota» non convive con una ruota."""
    rig, key = setup(db)
    altro, chiave = _gemello(db, rig, "camera", "ASI2600")
    rosso, elle = _filtro(db, "R", "R"), _filtro(db, "L", "L")
    rig_wheel.choose(db, rig, [elle], ORA)
    rigs.declare_no_wheel(db, altro, ORA)
    rig_wheel.choose(db, altro, [rosso, elle, rosso], ORA)
    rigs.follow_rename(db, "ASI2600", "ASI2600MM", ORA)
    assert _posti(db, key) == [(None, "l", True)]
    assert _posti(db, chiave) == []
    assert not rigs.says_no_wheel(db, key)


def test_a_renamed_camera_carries_the_places(db):
    rig, _ = setup(db)
    rig_wheel.choose(db, rig, [_filtro(db, "L", "L")], ORA)
    rigs.follow_rename(db, "ASI2600MM", "Nuova", ORA)
    assert _posti(db, "Esprit 100|Nuova|550.0") == [(None, "l", True)]


def test_the_optics_answered_later_carries_wheel_and_filters(db):
    rig, key = setup(db)
    altro, chiave = _gemello(db, rig, "optics", "RedCat 51")
    rigs.declare_no_wheel(db, altro, ORA)
    rig_wheel.choose(db, altro, [_filtro(db, "L", "L")], ORA)
    db.execute("DELETE FROM declarations WHERE entity_key = ?", (key,))
    rigs.carry_declarations(db, chiave, rig, ORA)
    assert rigs.says_no_wheel(db, key)
    assert _posti(db, key) == _posti(db, chiave) == [(None, "l", True)]


def test_the_backup_carries_the_places_and_reads_an_older_file(db):
    _, key = setup(db)
    _nina(db, key, "L", "Boh")
    night_setup.write(db, key, {"flat_panel": True})
    foto = backup.collect(db, this_machine=True)
    assert backup.has_answers({"rig_filters": foto["rig_filters"]})
    prima = rig_filters.read(db, key)
    db.execute("DELETE FROM rig_filters")
    db.execute("DELETE FROM rig_parts")
    for riga_ in foto["rig_night"]:
        riga_.pop("flat_panel")
    backup.restore(db, foto)
    assert rig_filters.read(db, key) == prima
    assert night_setup.read(db, key).flat_panel is None
    # the parts are written with them: without a folder no scan would, and Crea would lack them
    parti = {r[0] for r in db.execute("SELECT kind FROM rig_parts")}
    assert parti == {"filter_wheel", "filter"}


# ------------------------------------------------------------------ la richiesta del plugin


def test_the_plugin_s_old_strings_are_refused(app):
    """La forma a stringhe e' tolta (accordo 22/12, plugin 73c5e6a)."""
    client, conn = app
    rig, key = setup(conn)
    progetto(conn, key, M42, slug="m-42")
    corpo = {"setup_id": rig, "nina": {**CASA, "filtri": ["L"]}}
    assert client.post(PIANO, json=corpo).status_code == 422


def test_an_ask_with_objects_writes_the_wheel_and_sends_its_names_back(app):
    client, conn = app
    rig, key = setup(conn, ruota=None)
    p = progetto(conn, key, M42, slug="m-42")
    _filtro(conn, "Ha", "HA")
    riga(conn, p, "ha", 5)
    alla_rovescia = nella_ruota("L", "H", "Boh")[::-1]  # the position counts, not the order
    corpo = {"setup_id": rig, "nina": {**CASA, "filtri": alla_rovescia}}
    piano = client.post(PIANO, json=corpo).json()
    righe = {r["filtro"] for b in piano["blocchi"] for f in b["fasce"] for r in f["righe"]}
    assert righe == {"H"}
    assert "Ruota: conferma in Attrezzatura il posto 3 (Boh)." in piano["avvisi"]
    (visto,) = client.get("/api/v1/stanotte/setup").json()["setup"]
    assert (visto["ruota"], visto["ruota_posti"]) == (True, 3)
    assert visto["filtri"] == [
        {"posizione": 0, "nome": "L", "filtro": "Lum", "da_confermare": False},
        {"posizione": 1, "nome": "H", "filtro": "Ha", "da_confermare": False},
        {"posizione": 2, "nome": "Boh", "filtro": None, "da_confermare": True},
    ]
    # an ask without the wheel keeps the last names
    piano = client.post(PIANO, json={"setup_id": rig, "nina": CASA}).json()
    righe = {r["filtro"] for b in piano["blocchi"] for f in b["fasce"] for r in f["righe"]}
    assert righe == {"H"}
    assert "Ruota: conferma in Attrezzatura il posto 3 (Boh)." in piano["avvisi"]
    corpo = {"setup_id": rig, "nina": {**CASA, "filtri": nella_ruota("L", "Hx", "Boh")}}
    avvisi = client.post(PIANO, json=corpo).json()["avvisi"]
    assert "Ruota: conferma in Attrezzatura i posti 2 (Hx), 3 (Boh)." in avvisi


def test_during_a_scan_the_plan_is_made_and_the_names_wait(app, monkeypatch):
    client, conn = app
    rig, key = setup(conn)
    riga(conn, progetto(conn, key, M42, slug="m-42"), "ha", 5)
    _filtro(conn, "Ha", "HA")
    monkeypatch.setattr(client.app.state.board, "is_running", lambda: True)
    corpo = {"setup_id": rig, "nina": {**CASA, "filtri": nella_ruota("H")}}
    piano = client.post(PIANO, json=corpo).json()
    righe = {r["filtro"] for b in piano["blocchi"] for f in b["fasce"] for r in f["righe"]}
    assert righe == {"H"}
    assert _posti(conn, key) == []
