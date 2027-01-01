"""I frame annunciati dal plugin (notte-col-plugin.md par. 2, 8): `POST /stanotte/pose` li prende
sempre, sono ore provvisorie finche' la scansione legge il file, o non trovate se non c'e'."""

import json
import os
import sqlite3
from itertools import count

import pytest

from astrolog.api.models_announced import AnnouncedFrame
from astrolog.clock import now_iso
from astrolog.db.connect import connect
from astrolog.db.transaction import transaction
from astrolog.pipeline.reading import scan_once
from astrolog.pipeline.roots import add_root
from astrolog.spine import (
    announced_arrival,
    announced_frames,
    announced_hours,
    group,
    identify,
    normalize,
    project_frames,
    project_read,
    project_write,
    rig_filters,
)
from astrolog.spine.declarations import answer_key, follow_filter_key
from astrolog.spine.project_panels import Framing
from astrolog.spine.rig_filters import Place
from astrolog.spine.stages import STAGES, mark_pending, set_status
from conftest import insert_frame, nina_light, one, put_file, rows
from group_bench import luogo
from night_bench import M31, progetto, riga, setup

POSE = "/api/v1/stanotte/pose"
SERA = "2026-12-12"
INIZIO = "2026-12-12T21:00:00.123Z"
FINE = "2026-12-12T21:05:00.123Z"  # l'inizio piu' la posa
_id = count(1)


@pytest.fixture
def banco(client_vuoto, db_path):
    """Un setup mono, M 31 con 10 h di Ha e di OIII, un sito a Roma."""
    conn = connect(db_path)
    for nome, banda in (("Ha", "HA"), ("OIII", "OIII"), ("L", "L")):
        conn.execute(
            "INSERT INTO filters(name, passband, created_at) VALUES(?, ?, 'ora')", (nome, banda)
        )
    luogo(conn)
    rig, key = setup(conn)
    p = progetto(conn, key, M31)
    riga(conn, p, "ha", 10)
    riga(conn, p, "oiii", 10)
    yield client_vuoto, conn, rig, p
    conn.close()


def _corpo(rig, p, **altro):
    """Il corpo che manda il plugin (ACCORDO.md, 'Pose ed eventi')."""
    n = next(_id)
    return {
        "id": f"uuid-{n}", "setup_id": rig, "night_id": SERA, "progetto_id": p,
        "blocco": "oggetto", "file": f"D:\\M31\\Light_{n}.fits", "nome_file": f"Light_{n}.fits",
        "oggetto": "M 31", "ra_deg": M31[0], "dec_deg": M31[1], "filtro": "Ha", "posa_s": 300.0,
        "binning": 1, "gain": 100, "offset": 50, "inizio_utc": INIZIO,
        "meta_posa_utc": "2026-12-12T21:02:30.123Z", "larghezza_px": 6248, "altezza_px": 4176,
        "temperatura_camera_c": -10.1, "hfr": 2.1, "stelle": 812, "guida_rms_arcsec": 0.55,
        "guida_rms_ra_arcsec": 0.4, "guida_rms_dec_arcsec": 0.38,
        "mediana_adu": 1240, "sfocata": True,
        **altro,
    }  # fmt: skip


def _manda(client, corpo):
    r = client.post(POSE, json=corpo)
    assert r.status_code == 200, r.text
    return r.json()


def _ore(conn):
    """(filtro, stato) -> (frame, secondi), tutti i pannelli e le notti."""
    trovate = conn.execute(
        "SELECT filter_key, state, SUM(frames), SUM(integration_s) FROM project_announced"
        " GROUP BY filter_key, state"
    )
    return {(r[0], r[1]): (r[2], r[3]) for r in trovate}


def _cartella(conn):
    percorso = f"C:/foto-{next(_id)}"
    return conn.execute(
        "INSERT INTO pipeline_roots (path, written_key, real_key, ancestors, created_at)"
        " VALUES (?, ?, ?, '[]', 'ora')",
        (percorso, percorso, percorso),
    ).lastrowid


def _letta(conn, cartella, quando, *, finita=1, raggiunta=1, scartati="{}", stato="ok"):
    """Un giro di scansione della cartella cominciato a `quando`; `stato` None: giro di Behind."""
    left = "{}" if raggiunta else None
    gesto = None if stato is None else 1
    fine = None if stato is None else quando
    conn.execute(
        "INSERT INTO pipeline_scans (root_id, scanned_at, reachable, volume_changed, new, changed,"
        " reread, unchanged, gone, skipped, unknown_keys, unknown_more, left_out, left_out_more,"
        " not_fits, finished, gesture, status, ended_at, skipped_by_reason)"
        " VALUES (?, ?, ?, 0, 0, 0, 0, 0, 0, '{}', '{}', 0, ?, ?, ?, ?, ?, ?, ?, ?)",
        (cartella, quando, raggiunta, left, left, left, finita, gesto, stato, fine, scartati),
    )


def _frame(conn, rig, cartella, nome, inizio=INIZIO, **altro):
    """Il frame come lo tiene l'archivio, gia' passato da `group`."""
    campi = {
        "date_obs": inizio[:23], "exposure_s": 300.0, "naxis1": 6248, "naxis2": 4176,
        "rig_id": rig, "filter_id": 1, "object_id": _oggetto(conn), "local_night": SERA, **altro,
    }  # fmt: skip
    f = insert_frame(conn, f"fp-{next(_id)}", **campi)
    put_file(conn, f, cartella, f"M31/{nome}")
    conn.execute("INSERT INTO frame_stages VALUES (?, 'group', 'done', NULL, 'ora')", (f,))
    return f


def _oggetto(conn):
    trovato = one(conn, "SELECT id FROM objects WHERE catalog_slug = 'm-31'")
    return (
        trovato
        or conn.execute(
            "INSERT INTO objects(catalog_slug, identity_method, identity_confidence, created_at)"
            " VALUES('m-31', 'coord_confirmed', 'certain', 'ora')"
        ).lastrowid
    )


def _riscrivi(conn):
    project_frames.write(conn)
    announced_hours.write(conn)


def test_an_announced_frame_is_provisional_hours_of_its_project(banco):
    client, conn, rig, p = banco
    corpo = _corpo(rig, p)
    assert _manda(client, corpo) == {"id": corpo["id"], "new": True}
    _manda(client, _corpo(rig, p, filtro="OIII", posa_s=600))
    scheda = client.get(f"/api/v1/projects/{p}").json()
    assert (scheda["provisional_s"], scheda["not_found_s"], scheda["done_s"]) == (900, 0, 0)
    assert (scheda["missing_s"], scheda["goal_reached"]) == (72000, False)
    assert scheda["not_found"] == []
    assert rows(conn, "SELECT * FROM project_announced ORDER BY filter_key") == [
        {"project_id": p, "panel": 0, "filter_key": k, "night_date": SERA, "state": "provisional",
         "frames": 1, "integration_s": s} for k, s in (("ha", 300.0), ("oiii", 600.0))
    ]  # fmt: skip


def test_every_field_is_kept_as_it_was_said(banco):
    client, conn, rig, p = banco
    corpo = _corpo(rig, p)
    _manda(client, corpo)
    (tenuto,) = rows(conn, "SELECT * FROM announced_frames")
    assert tenuto.pop("arrived_at").endswith("Z")
    assert tenuto == {
        "id": corpo["id"], "setup_id": rig, "project_id": p, "night_date": SERA,
        "block": "oggetto", "file_path": corpo["file"], "file_name": corpo["nome_file"],
        "object_name": "M 31", "ra_deg": M31[0], "dec_deg": M31[1], "filter_name": "Ha",
        "filter_key": "ha", "exposure_s": 300.0, "binning": 1, "gain": 100.0, "offset": 50.0,
        "start_utc": INIZIO, "mid_utc": "2026-12-12T21:02:30.123Z", "width_px": 6248,
        "height_px": 4176, "sensor_temp_c": -10.1, "hfr_px": 2.1, "star_count": 812,
        "guide_rms_arcsec": 0.55,
        "guide_ra_arcsec": 0.4,
        "guide_dec_arcsec": 0.38,
        "median_adu": 1240.0,
        "defocused": 1,
    }  # fmt: skip


def test_the_same_id_again_counts_once(banco):
    client, conn, rig, p = banco
    corpo = _corpo(rig, p)
    _manda(client, corpo)
    assert _manda(client, {**corpo, "posa_s": 999})["new"] is False
    assert _ore(conn) == {("ha", "provisional"): (1, 300.0)}


@pytest.mark.parametrize(
    "strano",
    [
        {"blocco": "un tipo di domani"},
        {"blocco": 7, "binning": "due", "gain": [], "setup_id": 10**30, "stelle": 1.5},
        {"inizio_utc": "ieri sera", "meta_posa_utc": 5, "night_id": "2026-13-40"},
        {"inizio_utc": "0001-01-01T00:00:00+14:00", "night_id": None},
        {"oggetto": "M\ud800 31", "nome_file": "", "file": None},
        {"larghezza_px": 10**400, "altezza_px": True, "campo_nuovo": {"a": 1}},
        {"posa_s": float("nan"), "ra_deg": float("inf"), "hfr": float("-inf")},
        {"ra_deg": None, "dec_deg": None, "filtro": None},
    ],
)
def test_a_value_it_cannot_read_never_loses_the_frame(banco, strano):
    client, conn, rig, p = banco
    corpo = _corpo(rig, p, **strano)
    testo = json.dumps(corpo)
    r = client.post(POSE, content=testo, headers={"Content-Type": "application/json"})
    assert r.status_code == 200, r.text
    assert sum(n for n, _ in _ore(conn).values()) == 1


def test_an_unknown_block_is_kept_as_written_and_a_wrong_number_is_unknown(banco):
    client, conn, rig, p = banco
    _manda(client, _corpo(rig, p, blocco="transito", posa_s=-1, gain=True, binning=2.5))
    (r,) = rows(conn, "SELECT block, exposure_s, gain, binning FROM announced_frames")
    assert r == {"block": "transito", "exposure_s": None, "gain": None, "binning": None}
    assert _ore(conn) == {("ha", "provisional"): (1, 0.0)}


@pytest.mark.parametrize("senza", [None, "", "  ", 5])
def test_only_a_frame_without_an_id_is_refused(banco, senza):
    client, _, rig, p = banco
    assert client.post(POSE, json=_corpo(rig, p, id=senza)).status_code == 422


def test_a_frame_out_of_a_plan_is_kept_and_counts_for_nobody(banco):
    client, conn, rig, _ = banco
    _manda(client, _corpo(rig, None, night_id=None, blocco=None, inizio_utc="2026-12-13T02:00:00Z"))
    _manda(client, _corpo(rig, 999))  # il progetto non c'e' piu'
    tenuti = rows(conn, "SELECT project_id, night_date, filter_key FROM announced_frames")
    assert tenuti == [{"project_id": None, "night_date": SERA, "filter_key": "ha"}] * 2
    assert _ore(conn) == {}


def test_stars_belong_to_the_project_and_stay_out_of_every_hour(banco):
    """D4: niente ore provvisorie, e niente ore fatte quando la scansione li legge."""
    client, conn, rig, p = banco
    corpo = _corpo(rig, p, blocco="stelle")
    _manda(client, corpo)
    assert _ore(conn) == {}
    f = _frame(conn, rig, _cartella(conn), corpo["nome_file"], local_night=SERA)
    _riscrivi(conn)
    assert rows(conn, "SELECT frame_id FROM project_frames") == [{"frame_id": f}]
    assert rows(conn, "SELECT * FROM project_hours") == []
    scheda = client.get(f"/api/v1/projects/{p}").json()
    assert (scheda["last_night"], scheda["nights"]) == (None, [])


def test_a_star_frame_announced_after_the_scan_leaves_the_hours_at_once(banco):
    """E le mediane del progetto con le ore."""
    client, conn, rig, p = banco
    f = _frame(conn, rig, _cartella(conn), "Light.fits")
    conn.execute(
        "INSERT INTO pipeline_measures (frame_id, outcome, measured_at, version, hfd_px, stars,"
        " kept, background_adu, noise_adu, ceiling_adu, saturated, median_adu, sigma_adu,"
        " entropy_bits, noise_ratio, trails, shape, shape_stars, fwhm_px, sampling_class,"
        " eccentricity, eccentricity_sigma, psf_snr, psf_count, psf_flux_adu, psf_mean_flux_adu,"
        " mstar_adu, nstar_adu, psf_signal_weight)"
        " VALUES (?, 'measured', 'ora', 1, 2.0, 400, 400, 900, 12, 65535, 0, 900, 12, 5, 0.5, 0,"
        " 'fitted', 50, 3.0, 'ideal', 0.4, 0.01, 20, 50, 1000, 10, 3, 4, 10)",
        (f,),
    )
    project_write.follow(conn)
    assert one(conn, "SELECT fwhm_px FROM project_measures") == 3.0
    assert one(conn, "SELECT integration_s FROM project_hours") == 300
    _manda(client, _corpo(rig, p, blocco="stelle"))
    assert rows(conn, "SELECT * FROM project_hours") == []
    assert rows(conn, "SELECT * FROM project_measures") == []


def test_the_scan_that_reads_the_file_turns_provisional_into_done(banco):
    client, conn, rig, p = banco
    corpo = _corpo(rig, p)
    _manda(client, corpo)
    _manda(client, _corpo(rig, p, inizio_utc="2026-12-12T21:06:00.500Z"))
    _frame(conn, rig, _cartella(conn), corpo["nome_file"])
    _riscrivi(conn)
    riga_p = project_read.rows(conn, p)[0]
    assert (riga_p["done_s"], riga_p["provisional_s"]) == (300, 300)


def test_a_frame_scanned_before_its_announce_counts_once(banco):
    client, conn, rig, p = banco
    _frame(conn, rig, _cartella(conn), "Light.fits")
    _riscrivi(conn)
    _manda(client, _corpo(rig, p))
    assert _ore(conn) == {}


@pytest.mark.parametrize(
    "altro",
    [
        {"date_obs": "2026-12-12T21:00:00.124"},
        {"exposure_s": 299.0},
        {"naxis1": 6200},
        {"naxis2": 4000},
    ],
)
def test_another_shot_does_not_take_the_provisional_hours(banco, altro):
    client, conn, rig, p = banco
    _manda(client, _corpo(rig, p))
    _frame(conn, rig, _cartella(conn), "Altro.fits", **altro)
    _riscrivi(conn)
    assert _ore(conn) == {("ha", "provisional"): (1, 300.0)}


def test_without_fractions_in_the_header_the_file_s_name_decides(banco):
    client, conn, rig, p = banco
    corpo = _corpo(rig, p)
    _manda(client, corpo)
    cartella = _cartella(conn)
    _frame(conn, rig, cartella, "X" + corpo["nome_file"], date_obs="2026-12-12T21:00:00.000")
    _riscrivi(conn)
    assert _ore(conn) == {("ha", "provisional"): (1, 300.0)}
    _frame(conn, rig, cartella, corpo["nome_file"], date_obs="2026-12-12T21:00:00.000")
    _riscrivi(conn)
    assert _ore(conn) == {}


def test_a_frame_without_a_size_is_matched_by_the_rest(banco):
    client, conn, rig, p = banco
    _manda(client, _corpo(rig, p, larghezza_px=None, altezza_px=None))
    _frame(conn, rig, _cartella(conn), "Light.fits")
    _riscrivi(conn)
    assert _ore(conn) == {}


def test_a_frame_still_waiting_in_da_confermare_stays_provisional(banco):
    """Letto ma senza oggetto: le sue ore non sono ancora di nessuno, non spariscono. Messo da
    parte dalla Selezione, invece, e' letto."""
    client, conn, rig, p = banco
    _manda(client, _corpo(rig, p))
    cartella = _cartella(conn)
    f = _frame(conn, rig, cartella, "Light.fits", object_id=None)
    conn.execute("UPDATE frame_stages SET status = 'skipped', reason = 'no_object'")
    _letta(conn, cartella, "2026-12-13T08:00:00.000Z")
    _riscrivi(conn)
    assert _ore(conn) == {("ha", "provisional"): (1, 300.0)}
    conn.execute("UPDATE frames SET set_aside = 'moved' WHERE id = ?", (f,))
    _riscrivi(conn)
    assert _ore(conn) == {}


MATTINA = "2026-12-13T08:00:00.000Z"


def _due(client, conn, rig, p, *, perso=None, trovato=None):
    """Due pose, una sola col file in archivio; torna la cartella."""
    corpo = _corpo(rig, p, inizio_utc="2026-12-12T22:00:00.000Z", **(trovato or {}))
    _manda(client, _corpo(rig, p, **(perso or {})))
    _manda(client, corpo)
    cartella = _cartella(conn)
    _frame(conn, rig, cartella, corpo["nome_file"], inizio=corpo["inizio_utc"])
    return cartella


def test_a_scan_past_the_night_says_the_missing_files_not_found(banco):
    client, conn, rig, p = banco
    cartella = _due(client, conn, rig, p)
    _riscrivi(conn)
    assert _ore(conn) == {("ha", "provisional"): (1, 300.0)}  # nessun giro intero ancora
    _letta(conn, cartella, MATTINA)
    _riscrivi(conn)
    scheda = client.get(f"/api/v1/projects/{p}").json()
    assert (scheda["done_s"], scheda["provisional_s"], scheda["not_found_s"]) == (300, 0, 300)
    assert scheda["not_found"] == [
        {"night_date": SERA, "filters": [{"filter_name": "Ha", "passband": "HA"}]}
    ]


def test_the_file_that_comes_back_is_confirmed_by_the_next_scan(banco):
    client, conn, rig, p = banco
    cartella = _due(client, conn, rig, p)
    _letta(conn, cartella, MATTINA)
    _frame(conn, rig, cartella, "Tornato.fits")
    _riscrivi(conn)
    riga_p = project_read.rows(conn, p)[0]
    assert (riga_p["done_s"], riga_p["not_found_s"], riga_p["provisional_s"]) == (600, 0, 0)


@pytest.mark.parametrize(
    "giro",
    [
        {"quando": "2026-12-12T22:05:00.000Z"},  # l'ultima posa si chiude in quell'istante
        {"quando": MATTINA, "finita": 0, "stato": "stopped"},
        {"quando": MATTINA, "raggiunta": 0, "stato": "aborted"},
        {"quando": MATTINA, "scartati": '{"still_writing": 1}'},
        {"quando": MATTINA, "stato": None},
    ],
)
def test_a_scan_that_did_not_go_over_the_night_says_nothing(banco, giro):
    client, conn, rig, p = banco
    cartella = _due(client, conn, rig, p)
    _letta(conn, cartella, **giro)  # the case is shared: a pop would empty it for a second run
    _riscrivi(conn)
    assert _ore(conn) == {("ha", "provisional"): (1, 300.0)}


def test_another_folder_read_says_nothing_of_this_setup_s_files(banco):
    client, conn, rig, p = banco
    _due(client, conn, rig, p)
    _letta(conn, _cartella(conn), MATTINA)
    _riscrivi(conn)
    assert _ore(conn) == {("ha", "provisional"): (1, 300.0)}


def test_a_whole_night_not_copied_yet_waits_until_a_later_one_is_read(banco):
    client, conn, rig, p = banco
    altro = progetto(conn, one(conn, "SELECT rig_key FROM projects"), M31, slug="m-33")
    prima = {"night_id": "2026-12-11", "inizio_utc": "2026-12-11T21:00:00.000Z"}
    prima["progetto_id"] = altro  # la notte dopo e' di un altro progetto dello stesso setup
    dopo = {"night_id": "2026-12-14", "inizio_utc": "2026-12-14T21:00:00.000Z"}
    _manda(client, _corpo(rig, p, **dopo))
    cartella = _due(client, conn, rig, p, perso=prima)
    _letta(conn, cartella, "2026-12-15T08:00:00.000Z")
    _riscrivi(conn)
    stati = rows(conn, "SELECT night_date, state FROM project_announced ORDER BY night_date")
    assert [tuple(r.values()) for r in stati] == [
        ("2026-12-11", "not_found"),
        ("2026-12-14", "provisional"),
    ]


def test_a_later_night_of_the_project_read_lets_the_not_found_go(banco):
    """Chi cancella a mano i frame brutti non tiene l'avviso per sempre."""
    client, conn, rig, p = banco
    cartella = _due(client, conn, rig, p)
    _letta(conn, cartella, MATTINA)
    _riscrivi(conn)
    assert _ore(conn) == {("ha", "not_found"): (1, 300.0)}  # la sua notte: si dice
    _frame(conn, rig, cartella, "Dopo.fits", inizio="2026-12-14T21:00:00.000Z",
           local_night="2026-12-14")  # fmt: skip
    _riscrivi(conn)
    assert _ore(conn) == {}


def test_only_the_nights_the_folder_got_to_are_over(banco):
    """Letta la notte del 12, poi annunciate l'11: quella del 14 non e' ancora nella cartella."""
    client, conn, rig, p = banco
    altro = progetto(conn, one(conn, "SELECT rig_key FROM projects"), M31, slug="m-33")
    cartella = _cartella(conn)
    for n, sera in enumerate((SERA, "2026-12-10")):  # trovate: la piu' nuova per prima
        inizio = f"{sera}T21:00:00.000Z"
        _manda(client, _corpo(rig, p, night_id=sera, inizio_utc=inizio))
        _frame(conn, rig, cartella, f"{n}.fits", inizio=inizio, local_night=sera)
    for sera in ("2026-12-11", "2026-12-14"):  # perse
        _manda(client, _corpo(rig, altro, night_id=sera, inizio_utc=f"{sera}T21:00:00.000Z"))
    _letta(conn, cartella, "2026-12-15T08:00:00.000Z")
    _riscrivi(conn)
    stati = rows(conn, "SELECT night_date, state FROM project_announced ORDER BY night_date")
    assert [tuple(r.values()) for r in stati] == [
        ("2026-12-11", "not_found"),
        ("2026-12-14", "provisional"),
    ]


def test_the_night_ends_with_its_last_frame_whatever_the_order(banco):
    client, conn, rig, p = banco
    cartella = _due(client, conn, rig, p)  # l'ultima chiude alle 22:05
    _manda(client, _corpo(rig, p, inizio_utc="2026-12-12T20:00:00.000Z"))
    _letta(conn, cartella, "2026-12-12T21:30:00.000Z")
    _riscrivi(conn)
    assert _ore(conn) == {("ha", "provisional"): (2, 600.0)}


def test_the_frames_before_do_not_stop_the_ones_after(banco):
    """Stelle, letta e non trovata superata: la posa annunciata dopo conta lo stesso."""
    client, conn, rig, p = banco
    _manda(client, _corpo(rig, p, blocco="stelle", inizio_utc="2026-12-12T18:00:00.000Z"))
    cartella = _due(client, conn, rig, p)
    dopo = {"night_id": "2026-12-14", "inizio_utc": "2026-12-14T21:00:00.000Z"}
    _frame(conn, rig, cartella, "Dopo.fits", inizio=dopo["inizio_utc"], local_night="2026-12-14")
    _letta(conn, cartella, MATTINA)
    _manda(client, _corpo(rig, p, night_id="2026-12-20", inizio_utc="2026-12-20T21:00:00.000Z"))
    _riscrivi(conn)
    assert _ore(conn) == {("ha", "provisional"): (1, 300.0)}


def test_a_frame_without_a_start_or_a_night_is_counted_with_no_night(banco):
    client, conn, rig, p = banco
    _manda(client, _corpo(rig, p, night_id=None, inizio_utc=None))
    assert rows(conn, "SELECT night_date, state FROM project_announced") == [
        {"night_date": "", "state": "provisional"}
    ]
    assert announced_hours._end({"start_utc": None, "exposure_s": 300}) == ""
    assert announced_hours._end({"start_utc": INIZIO, "exposure_s": None}) == INIZIO
    assert announced_hours._end({"start_utc": INIZIO, "exposure_s": 300}) == FINE


def test_without_the_plan_s_night_the_start_s_at_home_from_noon(banco):
    """Le 11:30 UTC sono le 12:30 a Roma: gia' la notte del 12, in UTC ancora quella dell'11."""
    client, conn, rig, p = banco
    _manda(client, _corpo(rig, p, night_id=None, inizio_utc="2026-12-12T11:30:00Z"))
    assert one(conn, "SELECT night_date FROM announced_frames") == SERA
    _manda(client, _corpo(rig, p, night_id="2026-12-14"))  # detta dal piano: vince
    assert one(conn, "SELECT MAX(night_date) FROM announced_frames") == "2026-12-14"


def test_the_wheel_s_name_on_a_colour_camera_is_the_matrix_s_row(banco):
    """Il piano manda la matrice sul posto «L»: la posa che torna con «L» e' la riga OSC."""
    client, conn, _, _ = banco
    conn.execute(
        "INSERT INTO filters(name, passband, standard, created_at)"
        " VALUES('OSC', 'OSC', 'osc', 'ora')"
    )
    mono = one(conn, "SELECT rig_key FROM projects")
    rig, key = setup(conn, colore=True, ottica="RedCat 51", camera="ASI533MC", focale=250.0)
    assert [announced_arrival._colour(conn, k) for k in (mono, key, "via")] == [False, True, False]
    p = progetto(conn, key, M31, slug="m-33")
    riga(conn, p, "osc", 10)
    rig_filters.write(conn, key, [Place(0, "L", None, "l", True)])
    _manda(client, _corpo(rig, p, filtro="L"))
    assert one(conn, "SELECT filter_key FROM announced_frames") == "osc"


def test_a_name_keeps_its_dots_in_and_out_of_a_plan(banco):
    """La chiave e' quella di un filtro, non di uno strumento, che i punti li perde."""
    client, conn, rig, p = banco
    for progetto_id in (p, None):
        _manda(client, _corpo(rig, progetto_id, filtro="Ha 3.5nm"))
    chiavi = {r["filter_key"] for r in rows(conn, "SELECT filter_key FROM announced_frames")}
    assert chiavi == {answer_key("filter", "Ha 3.5nm")}
    assert answer_key("filter", "Ha 3.5nm") != answer_key("camera", "Ha 3.5nm")


def test_a_project_whose_setup_is_gone_still_takes_its_frames(banco):
    client, conn, rig, _ = banco
    p = progetto(conn, "Via|Via|100.0", M31, slug="m-33")
    riga(conn, p, "ha", 10)
    _manda(client, _corpo(rig, p, filtro="Ha"))
    assert _ore(conn) == {("ha", "provisional"): (1, 300.0)}


def test_the_edges_of_what_is_read_as_a_number_or_an_instant():
    letto = AnnouncedFrame.model_validate(
        {"id": " a ", "posa_s": 0, "gain": 1e15, "offset": -1e14, "hfr": -0.1,
         "inizio_utc": "2026-12-12T22:00:00.1239+01:00", "meta_posa_utc": "2026-12-12T21:00:00"}
    )  # fmt: skip
    assert (letto.id, letto.exposure_s, letto.gain, letto.offset) == ("a", 0, None, -1e14)
    assert (letto.hfr_px, letto.mid_utc) == (None, None)  # senza fuso non e' un istante
    assert letto.start_utc == "2026-12-12T21:00:00.123Z"
    # nessuna notte tiene una posa piu' lunga di un giorno, ne' l'ultimo del calendario
    lunga = {"id": "a", "posa_s": 86400, "inizio_utc": "9999-12-30T23:59:59Z"}
    letto = AnnouncedFrame.model_validate(lunga)
    assert (letto.exposure_s, letto.start_utc) == (86400, "9999-12-30T23:59:59.000Z")
    fuori = {"id": "a", "posa_s": 86400.1, "inizio_utc": "9999-12-31T00:00:00Z"}
    letto = AnnouncedFrame.model_validate(fuori)
    assert (letto.exposure_s, letto.start_utc) == (None, None)


def test_the_hours_of_two_nights_add_up_beside_the_untimed_ones(banco):
    client, conn, rig, p = banco
    _manda(client, _corpo(rig, p))
    _manda(client, _corpo(rig, p, night_id="2026-12-13"))
    _frame(conn, rig, _cartella(conn), "Senza.fits", date_obs=None, exposure_s=None)
    _riscrivi(conn)
    (ha, _) = client.get(f"/api/v1/projects/{p}").json()["filters"]
    assert (ha["filter_key"], ha["untimed"]) == ("ha", 1)
    assert project_read.rows(conn, p)[0]["provisional_s"] == 600


def test_half_a_position_tells_no_panel(banco):
    _, conn, _, p = banco
    conn.execute("UPDATE gear_usage SET width_deg = 2, height_deg = 1 WHERE subject = 'rig'")
    fatto = project_frames._Project(p, Framing(*M31, 0, 2, 1, 10))
    for ra, dec in ((M31[0], None), (None, M31[1])):
        assert project_frames._panel_at(fatto, (2.0, 1.0), ra, dec) == project_frames.NO_PANEL


def test_another_setup_s_night_says_nothing(banco):
    client, conn, rig, p = banco
    cartella = _due(client, conn, rig, p, perso={"setup_id": rig + 1})
    _letta(conn, cartella, MATTINA)
    _riscrivi(conn)
    assert _ore(conn) == {("ha", "provisional"): (1, 300.0)}


def test_a_scan_with_nothing_new_still_writes_the_not_found(banco):
    client, conn, rig, p = banco
    cartella = _due(client, conn, rig, p)
    _riscrivi(conn)
    _letta(conn, cartella, MATTINA)
    list(group.group_frames(conn))
    assert _ore(conn) == {("ha", "not_found"): (1, 300.0)}


@pytest.mark.parametrize(
    ("stadio", "lavoro"),
    [
        ("normalize", normalize.normalize_frames),
        ("identify", identify.identify_frames),
        ("group", group.group_frames),
    ],
)
def test_a_frame_announced_while_a_stage_ends_keeps_its_hours(
    banco, db_path, monkeypatch, stadio, lavoro
):
    """La posa che arriva fra la lettura e la riscrittura: trova occupato e il plugin riprova, non
    si perde."""
    client, conn, rig, p = banco
    _manda(client, _corpo(rig, p))
    f = insert_frame(conn, "fp-stadio", exposure_s=60.0)
    mark_pending(conn, f)
    for prima in STAGES[: STAGES.index(stadio)]:
        set_status(conn, f, prima, "done")
    seconda = AnnouncedFrame(**_corpo(rig, p)).shot()
    plugin = connect(db_path)
    plugin.execute("PRAGMA busy_timeout = 0")
    esiti = []
    riscrive = announced_hours.replace_rows

    def nel_mezzo(c, *resto):
        if c is conn and not esiti:
            try:
                with transaction(plugin):
                    announced_arrival.arrive(plugin, seconda)
                esiti.append("arrivata")
            except sqlite3.OperationalError:
                esiti.append("occupato")
        riscrive(c, *resto)

    monkeypatch.setattr(announced_hours, "replace_rows", nel_mezzo)
    list(lavoro(conn))
    assert esiti == ["occupato"]
    with transaction(plugin):
        announced_arrival.arrive(plugin, seconda)
    plugin.close()
    assert _ore(conn) == {("ha", "provisional"): (2, 600.0)}


def test_a_finished_project_has_no_announced_hours_and_reopened_takes_them_back(banco):
    client, conn, rig, p = banco
    _manda(client, _corpo(rig, p))
    url = f"/api/v1/projects/{p}"
    assert client.patch(url, json={"finished": True}).json()["provisional_s"] == 0
    assert client.patch(url, json={"finished": False}).json()["provisional_s"] == 300


def test_the_filter_is_the_plan_s_row_that_the_wheel_calls_by_that_name(banco):
    """Il plugin rimanda il nome del posto in N.I.N.A.: «H» e' la riga Ha."""
    client, conn, rig, p = banco
    key = one(conn, "SELECT rig_key FROM projects")
    posti = [Place(0, "H", None, "ha", True), Place(1, "Lum", None, "l", True)]
    rig_filters.write(conn, key, posti)
    _manda(client, _corpo(rig, p, filtro="H"))
    _manda(client, _corpo(rig, p, filtro="Lum"))  # fuori dal piano: il filtro del posto
    _manda(client, _corpo(rig, p, filtro="Boh"))
    chiavi = rows(conn, "SELECT filter_key FROM announced_frames ORDER BY rowid")
    assert [r["filter_key"] for r in chiavi] == ["ha", "l", "boh"]


def test_without_a_wheel_the_only_row_takes_the_frame(banco):
    client, conn, rig, p = banco
    _manda(client, _corpo(rig, p, filtro=None))
    conn.execute("DELETE FROM project_goals WHERE filter_key = 'oiii'")
    _manda(client, _corpo(rig, p, filtro=None))
    chiavi = rows(conn, "SELECT filter_key FROM announced_frames ORDER BY rowid")
    assert [r["filter_key"] for r in chiavi] == ["", "ha"]


def test_a_mosaic_counts_the_frame_on_the_panel_it_points_to(banco):
    client, conn, rig, _ = banco
    key = one(conn, "SELECT rig_key FROM projects")
    m = progetto(conn, key, M31, slug="m-33", cols=2)
    riga(conn, m, "ha", 10)
    conn.execute(
        "INSERT INTO gear_usage (subject, subject_id, width_deg, height_deg, position)"
        " VALUES ('rig', ?, 2.0, 1.4, 0)",
        (rig,),
    )
    est, ovest = M31[0] + 1.0, M31[0] - 1.0
    for ra in (est, ovest, ovest, 200.0):  # l'ultimo e' fuori: del progetto, senza pannello
        _manda(client, _corpo(rig, m, ra_deg=ra))
    trovate = rows(conn, "SELECT panel, frames FROM project_announced ORDER BY panel")
    assert sorted(r["frames"] for r in trovate if r["panel"]) == [1, 2]
    assert [r["frames"] for r in trovate if not r["panel"]] == [1]


def test_a_renamed_filter_carries_its_announced_hours(banco):
    client, conn, rig, p = banco
    _manda(client, _corpo(rig, p))
    follow_filter_key(conn, "Ha", "Antlia Ha")
    assert _ore(conn) == {("antlia ha", "provisional"): (1, 300.0)}
    _riscrivi(conn)
    assert _ore(conn) == {("antlia ha", "provisional"): (1, 300.0)}


def test_a_deleted_project_leaves_its_frames_announced(banco):
    client, conn, rig, p = banco
    _manda(client, _corpo(rig, p))
    assert client.delete(f"/api/v1/projects/{p}").status_code == 200
    assert rows(conn, "SELECT project_id FROM announced_frames") == [{"project_id": None}]


def test_the_nights_not_found_say_each_filter_once_oldest_first(banco):
    _, conn, _, p = banco
    conn.executemany(
        "INSERT INTO project_announced VALUES (?, ?, ?, ?, ?, 1, ?)",
        [
            (p, 1, "ha", "2026-12-13", "provisional", 0),
            (p, 1, "ha", "2026-12-14", "not_found", 60),
            (p, 2, "ha", "2026-12-14", "not_found", 60),
            (p, 1, "oiii", "2026-12-14", "not_found", 60),
            (p, 1, "ha", "2026-12-15", "provisional", 40),
            (p, 1, "via", SERA, "not_found", 60),  # un filtro tolto dall'Attrezzatura
            (p, 1, "", "", "not_found", 60),
        ],
    )
    ha = {"filter_name": "Ha", "passband": "HA"}
    assert project_read.not_found(conn, p) == [
        {"night_date": None, "filters": [{"filter_name": None, "passband": None}]},
        {"night_date": SERA, "filters": [{"filter_name": "via", "passband": None}]},
        {"night_date": "2026-12-14", "filters": [ha, {"filter_name": "OIII", "passband": "OIII"}]},
    ]
    stati = {s: project_read.announced_by_filter(conn, p, s) for s in announced_hours.Hours}
    assert stati == {
        "provisional": {"ha": 40.0},
        "not_found": {"ha": 120.0, "oiii": 60.0, "via": 60.0, "": 60.0},
    }


def test_the_scan_of_a_real_header_matches_the_announce(banco, tmp_path):
    """Un file come lo scrive N.I.N.A., letto dalla scansione vera: stesso istante, stessa posa."""
    client, conn, rig, p = banco
    corpo = _corpo(rig, p, larghezza_px=16, altezza_px=16)
    _manda(client, corpo)
    nina_light(
        tmp_path / "foto" / corpo["nome_file"], 1,
        ("DATE-OBS= '2026-12-12T21:00:00.123'", "EXPTIME =                300.0",
         "INSTRUME= 'ASI2600MM'"),
    )  # fmt: skip
    scan_once(conn, add_root(conn, tmp_path / "foto", now_iso()))
    assert list(announced_frames.matches(conn)) == [corpo["id"]]


def test_a_file_too_young_to_be_read_is_not_a_missing_one(banco, tmp_path):
    """La scansione rimanda il file appena scritto: e' nella cartella, non e' «non trovato»."""
    client, conn, rig, p = banco
    foto = tmp_path / "foto"
    vecchia, giovane = (
        _corpo(rig, p, larghezza_px=16, altezza_px=16, inizio_utc=f"2026-12-12T{ora}:00:00.123Z")
        for ora in (21, 22)
    )
    for n, corpo in enumerate((vecchia, giovane), 1):
        _manda(client, corpo)
        nina_light(
            foto / corpo["nome_file"], n,
            (f"DATE-OBS= '{corpo['inizio_utc'][:23]}'", "EXPTIME =                300.0",
             "INSTRUME= 'ASI2600MM'"),
        )  # fmt: skip
    os.utime(foto / giovane["nome_file"])  # scritto adesso
    fine = scan_once(conn, add_root(conn, foto, now_iso()), min_age_s=30)
    conn.execute("UPDATE pipeline_scans SET scanned_at = ?", (MATTINA,))  # qualunque sia oggi
    assert fine["skipped_by_reason"] == [{"reason": "still_writing", "count": 1}]
    assert list(announced_frames.matches(conn)) == [vecchia["id"]]
    announced_hours.write(conn)
    assert _ore(conn) == {("ha", "provisional"): (2, 600.0)}
