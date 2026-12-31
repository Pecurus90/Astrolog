"""I tempi dei passi misurati dal plugin (notte-col-plugin.md par. 8, 44.5.2.3): `passo_finito` su
`POST /stanotte/stato`, il tempo che basta nove notti su dieci, la carta e il piano."""

import json
import math
from itertools import count

import pytest

from astrolog.api.app import create_app
from astrolog.db.connect import connect
from astrolog.db.transaction import transaction
from astrolog.spine import backup, night_setup, night_steps, rigs, step_times
from astrolog.spine.planner_list import rig_field
from astrolog.spine.step_times import StepTime
from conftest import correct, one, rows
from group_bench import attrezzo, luogo
from night_bench import setup

STATO = "/api/v1/stanotte/stato"
_id = count(1)


@pytest.fixture
def banco(client_vuoto, db_path):
    """Un setup con la ruota e il suo campo: 2,45 x 1,64 gradi, diagonale 2,95."""
    conn = connect(db_path)
    luogo(conn)
    rig, key = setup(conn)
    conn.commit()
    yield client_vuoto, conn, rig, key
    conn.close()


def _passo(client, rig, passo, durata, notte="2026-12-12", /, **campi):
    corpo = {
        "id": f"passo-{next(_id)}", "setup_id": rig, "night_id": notte, "progetto_id": None,
        "blocco": "oggetto", "quando_utc": "2026-12-12T21:03:00.000Z", "tipo": "passo_finito",
        "livello": "info", "oggetto": "M 31", "istruzione": None, "tentativi": None,
        "motivo": None, "dispositivo": None, "esito": None, "fuoco": None, "passo": passo,
        "inizio_utc": "2026-12-12T21:00:00.120Z", "durata_s": durata, "tentativi_fatti": 1,
        "distanza_deg": None, "filtro": None, "filtro_da": None,
        "prova": False, **campi,
    }  # fmt: skip
    r = client.post(STATO, json=corpo)
    assert r.status_code == 200, r.text
    return r.json()["new"]


def _notti(client, rig, passo, durate, **campi):
    """Una durata per notte, dal primo dicembre."""
    for n, durata in enumerate(durate, start=1):
        assert _passo(client, rig, passo, durata, f"2026-12-{n:02}", **campi)


def _carta(client, rig):
    return client.get(f"/api/v1/settings/setup/{rig}/night").json()


def test_a_step_is_kept_as_it_was_said_and_is_no_line_of_the_diary(banco):
    client, conn, rig, key = banco
    assert _passo(client, rig, "cambio_filtro", 7.52, tentativi_fatti=2, filtro="Ha", filtro_da="L")
    (tenuto,) = map(dict, rows(conn, "SELECT * FROM night_steps"))
    assert tenuto.pop("id").startswith("passo-")
    assert tenuto.pop("arrived_at")
    assert tenuto == {
        "rig_key": key, "night_date": "2026-12-12", "step": "cambio_filtro",
        "started_at": "2026-12-12T21:00:00.120Z", "duration_s": 7.52, "attempts": 2,
        "distance_deg": None, "filter_name": "Ha", "filter_from": "L", "trial": 0,
    }  # fmt: skip
    assert one(conn, "SELECT COUNT(*) FROM night_events") == 0


def test_the_same_step_again_changes_nothing(banco):
    client, conn, rig, _ = banco
    assert _passo(client, rig, "park", 20, id="uguale")
    assert not _passo(client, rig, "park", 90, id="uguale")
    assert _carta(client, rig)["measured"]["park_s"]["seconds"] == 20


@pytest.mark.parametrize(
    "storto",
    [{"setup_id": None}, {"setup_id": 99}, {"passo": None}, {"durata_s": None},
     {"durata_s": -1}, {"durata_s": "tanto"}, {"durata_s": 90000}],
)  # fmt: skip
def test_a_step_of_no_use_is_taken_and_not_kept(banco, storto):
    client, conn, rig, _ = banco
    assert not _passo(client, rig, "park", 20, **storto)
    assert one(conn, "SELECT COUNT(*) FROM night_steps") == 0


def test_without_its_night_the_start_says_it_else_when_it_was_said(banco):
    client, conn, rig, _ = banco
    _passo(client, rig, "park", 20, None, inizio_utc="2026-12-13T02:00:00.000Z")
    _passo(client, rig, "unpark", 3, None, inizio_utc=None, quando_utc="2026-12-14T18:00:00.000Z")
    detto = "SELECT night_date FROM night_steps ORDER BY night_date"
    assert [r["night_date"] for r in rows(conn, detto)] == ["2026-12-12", "2026-12-14"]
    assert not _passo(client, rig, "park", 20, None, inizio_utc=None, quando_utc=None)


@pytest.mark.parametrize(
    ("passo", "campo"),
    [("puntamento", "slew_s"), ("autofocus", "focus_s"), ("cambio_filtro", "filter_s"),
     ("dither", "dither_s"), ("flip", "flip_s"), ("unpark", "unpark_s"), ("park", "park_s"),
     ("apertura_tetto", "open_s"), ("chiusura_tetto", "close_s")],
)  # fmt: skip
def test_each_step_fills_its_empty_field(banco, passo, campo):
    client, conn, rig, key = banco
    assert _passo(client, rig, passo, 41.2)
    carta = _carta(client, rig)
    assert carta[campo] is None
    assert carta["auto"][campo] == 42
    assert carta["measured"] == {campo: {"seconds": 42, "nights": 1, "propose": False}}
    assert getattr(night_setup.for_the_night(conn, key), campo) == 42


def test_the_measured_wins_over_the_profile_and_the_written_over_both(banco):
    client, conn, rig, key = banco
    with transaction(conn):
        night_setup.write_profile(conn, key, {"guide_settle_s": 12.0})
    assert _carta(client, rig)["auto"]["dither_s"] == 12
    _passo(client, rig, "dither", 33.6)
    assert _carta(client, rig)["auto"]["dither_s"] == 34
    client.put(f"/api/v1/settings/setup/{rig}/night", json={"dither_s": 20})
    assert night_setup.for_the_night(conn, key).dither_s == 20


@pytest.mark.parametrize("passo", ["riscaldamento", "flat_pannello", "di_domani"])
def test_the_end_of_the_night_and_an_unknown_step_are_kept_and_measure_no_field(banco, passo):
    """Riscaldamento e flat vengono a fine notte: il loro tempo non cambia il piano."""
    client, _, rig, _ = banco
    assert _passo(client, rig, passo, 25)
    assert _carta(client, rig)["measured"] == {}


def test_a_slew_inside_the_field_is_the_next_panel(banco):
    client, _, rig, _ = banco
    _passo(client, rig, "puntamento", 90, distanza_deg=40.0)
    _passo(client, rig, "puntamento", 70, distanza_deg=None)
    _passo(client, rig, "puntamento", 30, distanza_deg=2.9)
    _passo(client, rig, "puntamento", 100, distanza_deg=3.0)
    misurati = _carta(client, rig)["measured"]
    assert (misurati["slew_s"]["seconds"], misurati["panel_s"]["seconds"]) == (87, 30)


def test_a_panel_as_far_as_the_field_s_diagonal_is_still_one(banco):
    client, conn, rig, _ = banco
    _passo(client, rig, "puntamento", 30, distanza_deg=math.hypot(*rig_field(conn, rig)))
    assert set(_carta(client, rig)["measured"]) == {"panel_s"}


def test_a_setup_s_field_alone_or_of_two_panels_side_by_side(banco):
    _, conn, rig, _ = banco
    lato, alto = rigs.written_field(conn, rig)
    assert lato > alto
    assert rig_field(conn, rig) == (lato, alto)
    assert rig_field(conn, rig, cols=2, rows=2) == pytest.approx((2 * lato, 2 * alto))


@pytest.mark.parametrize("conti", [{}, {"field": {"width": 2.4}}, {"field": {"height": 1.6}}])
def test_a_field_half_written_is_not_one(banco, conti):
    _, conn, rig, _ = banco
    conn.execute("UPDATE gear_numbers SET numbers_json = ?", (json.dumps(conti),))
    assert rigs.written_field(conn, rig) is None
    assert rigs.written_field(conn, rig + 99) is None


def test_without_the_setup_s_field_every_slew_is_an_object_s(client_vuoto, db_path):
    conn = connect(db_path)
    luogo(conn)
    rig, _ = setup(conn, campo=False)
    conn.commit()
    _passo(client_vuoto, rig, "puntamento", 30, distanza_deg=0.0)
    assert set(_carta(client_vuoto, rig)["measured"]) == {"slew_s"}
    conn.close()


def test_only_a_slew_has_a_distance(banco):
    client, _, rig, _ = banco
    _passo(client, rig, "dither", 30, distanza_deg=0.0)
    assert set(_carta(client, rig)["measured"]) == {"dither_s"}


def test_a_night_is_one_vote_its_mean(banco):
    """Il piano moltiplica il tempo per le volte: conta il totale della notte, non il piu' lungo."""
    client, _, rig, _ = banco
    for durata in (20, 30, 61):
        _passo(client, rig, "dither", durata)
    assert _carta(client, rig)["measured"]["dither_s"]["seconds"] == 37


@pytest.mark.parametrize(
    ("notti", "prova", "atteso"),
    [
        ([], None, None),
        ([51.0], None, StepTime(51, 1)),
        ([50.2, 68.0], None, StepTime(68, 2)),
        (list(range(10, 20)), None, StepTime(18, 10)),  # dieci notti: la peggiore resta fuori
        (list(range(10, 19)), None, StepTime(18, 9)),
        ([50.8, 48.6, 81.8, 869.3], None, StepTime(82, 4)),  # la notte di nuvole vera
        ([52.0, 869.3], None, StepTime(52, 2)),
        ([10.0, 30.0], None, StepTime(30, 2)),  # tre volte tanto ci sta ancora
        ([10.0, 30.1], None, StepTime(10, 2)),
        ([], 84.1, StepTime(85, 0)),
        ([50.0, 60.0], 84.1, StepTime(85, 2)),
        ([50.0, 60.0, 55.0], 84.1, StepTime(60, 3)),  # tre notti vere: la prova non conta piu'
        ([7.0004], None, StepTime(7, 1)),  # il millesimo non e' un secondo in piu'
    ],
)
def test_what_nine_nights_in_ten_stay_within(notti, prova, atteso):
    assert step_times.of_nights(notti, prova) == atteso


def test_the_last_ten_nights_of_each_step(banco):
    client, conn, rig, _ = banco
    _notti(client, rig, "park", [90, *[20] * 9])
    _passo(client, rig, "flip", 200, "2026-12-01")
    assert _carta(client, rig)["measured"]["park_s"] == {
        "seconds": 20, "nights": 10, "propose": False}  # fmt: skip
    _passo(client, rig, "park", 21, "2026-12-11")
    tenute = "SELECT COUNT(*), MIN(night_date) FROM night_steps WHERE step = 'park'"
    assert tuple(conn.execute(tenute).fetchone()) == (10, "2026-12-02")
    assert _carta(client, rig)["measured"]["flip_s"]["seconds"] == 200


def test_the_last_trial_speaks_until_three_real_nights(banco):
    client, conn, rig, _ = banco
    _passo(client, rig, "autofocus", 200, "2026-12-01", prova=True)
    _passo(client, rig, "autofocus", 170, "2026-12-02", prova=True)
    assert _carta(client, rig)["measured"]["focus_s"] == {
        "seconds": 170, "nights": 0, "propose": False}  # fmt: skip
    assert one(conn, "SELECT COUNT(*) FROM night_steps") == 1
    for n, atteso in ((3, 170), (4, 170), (5, 150)):
        _passo(client, rig, "autofocus", 150, f"2026-12-0{n}")
        assert _carta(client, rig)["measured"]["focus_s"]["seconds"] == atteso


def test_a_trial_and_the_night_after_it_are_two(banco):
    client, _, rig, _ = banco
    _passo(client, rig, "park", 30, prova=True)
    _passo(client, rig, "park", 20)
    assert _carta(client, rig)["measured"]["park_s"] == {
        "seconds": 30, "nights": 1, "propose": False}  # fmt: skip


@pytest.mark.parametrize(
    ("scritto", "misurato", "lontano"),
    [(None, 84, False), (84, 84, False), (63, 84, False), (62, 84, True), (105, 84, False),
     (106, 84, True), (5, 7, False), (4, 7, True), (0, 2, False), (0, 3, True), (3, 0, True)],
)  # fmt: skip
def test_a_written_number_far_from_the_measured(scritto, misurato, lontano):
    assert StepTime(misurato, 5).far_from(scritto) is lontano


def test_the_card_offers_the_measured_only_when_far(banco):
    client, _, rig, _ = banco
    _passo(client, rig, "puntamento", 84)
    notte = f"/api/v1/settings/setup/{rig}/night"
    assert client.put(notte, json={"slew_s": 180}).json()["measured"]["slew_s"]["propose"]
    dopo = client.put(notte, json={"slew_s": 84}).json()
    assert (dopo["slew_s"], dopo["measured"]["slew_s"]["propose"]) == (84, False)


def test_another_setup_s_steps_stay_its_own(banco):
    client, conn, rig, _ = banco
    altro, _ = setup(conn, ottica="RedCat", camera="ASI533MM", focale=250.0)
    conn.commit()
    _passo(client, rig, "park", 20)
    _passo(client, altro, "park", 45)
    assert _carta(client, rig)["measured"]["park_s"]["seconds"] == 20
    assert _carta(client, altro)["measured"]["park_s"]["seconds"] == 45


def test_a_renamed_camera_keeps_its_times_and_a_merge_puts_the_nights_together(banco):
    client, conn, rig, _ = banco
    tenuta = one(conn, "SELECT camera_id FROM rigs")
    assorbita = attrezzo(conn, "camera", "ASI2600", camera_type="mono", cooled=1)
    altro = conn.execute(
        "INSERT INTO rigs(optics_id, camera_id, focal_mm, detected, created_at)"
        " SELECT optics_id, ?, focal_mm, 1, created_at FROM rigs",
        (assorbita,),
    ).lastrowid
    conn.commit()
    _passo(client, rig, "park", 20, "2026-12-01")
    _passo(client, altro, "park", 30, "2026-12-02")
    assert correct(client, assorbita, name="ASI 2600 MM").status_code == 200
    nuovo = "SELECT seconds FROM rig_step_times WHERE rig_key LIKE '%ASI 2600 MM%'"
    assert one(conn, nuovo) == 30
    assert correct(client, assorbita, merge_into=tenuta).status_code == 200
    assert _carta(client, rig)["measured"]["park_s"] == {
        "seconds": 30, "nights": 2, "propose": False}  # fmt: skip


def test_the_steps_forgotten_leave_no_time(banco):
    client, conn, rig, key = banco
    _passo(client, rig, "park", 20)
    with transaction(conn):
        conn.execute("DELETE FROM night_steps")
        night_steps.follow(conn)
    assert step_times.read(conn, key) == {}


def test_the_backup_brings_the_times_back_and_the_panels_with_the_setup(banco, tmp_path):
    """Su un database nuovo il setup lo rifa' la scansione: fino ad allora il suo campo non si sa,
    e uno spostamento fra pannelli passa per un puntamento."""
    client, conn, rig, key = banco
    _notti(client, rig, "park", [20, 22])
    _passo(client, rig, "autofocus", 150, prova=True)
    _passo(client, rig, "puntamento", 90, distanza_deg=40.0)
    _passo(client, rig, "puntamento", 30, distanza_deg=1.6)
    salvato = json.loads(backup.json_text(backup.collect(conn, this_machine=True)))
    create_app(tmp_path / "nuovo" / "astrolog.db", data_root=str(tmp_path / "nuovo"))
    nuovo = connect(tmp_path / "nuovo" / "astrolog.db")
    backup.restore(nuovo, salvato)
    altri = {"park_s": StepTime(22, 2), "focus_s": StepTime(150, 0)}
    assert step_times.read(nuovo, key) == {**altri, "slew_s": StepTime(60, 1)}
    setup(nuovo)
    attesi = {**altri, "slew_s": StepTime(90, 1), "panel_s": StepTime(30, 1)}
    assert step_times.read(nuovo, key) == attesi == step_times.read(conn, key)
    nuovo.close()
