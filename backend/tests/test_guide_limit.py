"""Il limite della guida (notte-col-plugin.md par. 6, passo 44.5.2.2): la foto a guida perfetta di
ogni setup dalle sue ultime notti, quanto la guida puo' allargarla, e la soglia che ne esce."""

import math
from itertools import count

import pytest

from astrolog.db.connect import connect
from astrolog.pipeline import behind
from astrolog.spine import guide_limit, research_moving
from conftest import insert_frame
from group_bench import luogo
from night_bench import M31, progetto, setup

PIANO = "/api/v1/stanotte/piano"
PER_RMS = math.sqrt(4 * math.log(2))  # FWHM di una guida uguale sui due assi, per RMS totale
_id = count(1)


@pytest.fixture
def banco(client_vuoto, db_path, monkeypatch):
    adesso = "2026-12-12T15:00:00.000Z"
    monkeypatch.setattr("astrolog.api.night_plan.now_iso", lambda: adesso)
    monkeypatch.setattr("astrolog.spine.night_plan.now_iso", lambda: adesso)
    conn = connect(db_path)
    luogo(conn)
    rig, key = setup(conn)
    yield client_vuoto, conn, rig, key
    conn.close()


def _notte(conn, rig, giorno, quanti=5, *, perfetta=2.0, rms=0.6, posa=300.0, **campi):
    """`quanti` frame ripresi e poi letti: stelle larghe `perfetta` piu' la loro guida."""
    for _ in range(quanti):
        n = next(_id)
        inizio = f"{giorno}T{n // 3600 % 24:02d}:{n // 60 % 60:02d}:{n % 60:02d}.500"
        frame = insert_frame(
            conn, f"impronta-{n}", rig_id=rig, date_obs=inizio, exposure_s=posa,
            local_night=giorno, **campi,
        )  # fmt: skip
        larga = None if perfetta is None else math.hypot(perfetta, PER_RMS * (rms or 0))
        conn.execute(
            "INSERT INTO pipeline_measures (frame_id, outcome, measured_at, version)"
            " VALUES (?, 'unreadable', 'ora', 1)",
            (frame,),
        )
        conn.execute(
            "INSERT INTO pipeline_sky (frame_id, solved, fwhm_arcsec, computed_at)"
            " VALUES (?, 1, ?, 'ora')",
            (frame, larga),
        )
        conn.execute(
            "INSERT INTO announced_frames (id, setup_id, filter_key, exposure_s, start_utc,"
            " guide_rms_arcsec, arrived_at) VALUES (?, ?, '', ?, ?, ?, 'ora')",
            (f"uuid-{n}", rig, posa, f"{inizio}Z", rms),
        )


def _riga(conn, rig):
    guide_limit.rebuild(conn)
    riga = conn.execute(
        "SELECT perfect_fwhm_arcsec, guide_rms_arcsec, nights FROM rig_guide WHERE rig_id = ?",
        (rig,),
    ).fetchone()
    return None if riga is None else (round(riga[0], 3), round(riga[1], 3), riga[2])


def test_the_perfect_picture_is_the_frames_without_their_guiding(banco):
    _, conn, rig, _ = banco
    for g, rms in (("2026-12-01", 0.8), ("2026-12-02", 1.0), ("2026-12-03", 0.9)):
        _notte(conn, rig, g, rms=rms)
    assert _riga(conn, rig) == (2.0, 0.9, 3)
    for g in (4, 5, 6, 7):  # stelle piu' strette di un secondo d'arco: valgono come le altre
        _notte(conn, rig, f"2026-12-0{g}", perfetta=0.9, rms=0.3)
    assert _riga(conn, rig) == (0.9, 0.3, 7)


def test_a_night_out_of_focus_on_purpose_does_not_count(banco):
    _, conn, rig, _ = banco
    for g in ("2026-12-01", "2026-12-02", "2026-12-03"):
        _notte(conn, rig, g)
    conn.execute("UPDATE announced_frames SET defocused = 0")
    assert _riga(conn, rig) == (2.0, 0.6, 3)
    conn.execute("UPDATE announced_frames SET defocused = 1 WHERE start_utc < '2026-12-02'")
    assert _riga(conn, rig) is None


def test_each_night_has_one_vote_and_only_the_last_ten_count(banco):
    _, conn, rig, _ = banco
    for g in range(1, 9):
        _notte(conn, rig, f"2026-11-0{g}", perfetta=5.0)  # oltre le ultime dieci
    for g in range(10, 16):
        _notte(conn, rig, f"2026-11-{g}", perfetta=2.0)
    for g in range(16, 20):
        _notte(conn, rig, f"2026-11-{g}", 20, perfetta=3.0)  # tanti frame, un voto per notte
    assert _riga(conn, rig) == (2.0, 0.6, 10)


@pytest.mark.parametrize(
    "terza",
    [
        {"quanti": 4},  # troppo pochi frame per una notte
        {"rms": None},  # il plugin non dice la guida
        {"perfetta": None},  # non misurato
        {"posa": 59.0},  # posa breve: la guida non si vede
        {"set_aside": "moved"},  # scartato in Selezione
    ],
)
def test_two_good_nights_are_not_enough(banco, terza):
    _, conn, rig, _ = banco
    _notte(conn, rig, "2026-12-01")
    _notte(conn, rig, "2026-12-02")
    _notte(conn, rig, "2026-12-03", **terza)
    assert _riga(conn, rig) is None


def test_a_sixty_second_exposure_counts(banco):
    _, conn, rig, _ = banco
    for g in (1, 2, 3):
        _notte(conn, rig, f"2026-12-0{g}", posa=60.0)
    assert _riga(conn, rig) == (2.0, 0.6, 3)


def test_guiding_wider_than_the_stars_gives_no_limit(banco):
    """Scala di PHD2 sbagliata: la guida detta e' piu' larga delle stelle."""
    _, conn, rig, _ = banco
    for g in (1, 2, 3):
        _notte(conn, rig, f"2026-12-0{g}")
    conn.execute("UPDATE pipeline_sky SET fwhm_arcsec = 0.5")
    assert _riga(conn, rig) is None


def test_a_setup_that_lost_its_nights_loses_its_row(banco):
    _, conn, rig, _ = banco
    for g in (1, 2, 3):
        _notte(conn, rig, f"2026-12-0{g}")
    assert _riga(conn, rig) is not None
    conn.execute("DELETE FROM announced_frames")
    assert _riga(conn, rig) is None


@pytest.mark.parametrize(
    ("perfetta", "guida", "perdita", "atteso"),
    [
        (2.04, 0.54, 30, 1.02),  # l'Askar di Marco, 13 notti
        (2.04, 0.54, 20, 0.81),
        (2.04, 0.54, 10, 0.81),  # 0,56 sarebbe la sua guida di sempre: 1,5 volte la tipica
        (2.0, 1.2, 30, 1.8),  # montatura larga: mai sotto 1,5 volte la tipica
        (1.2, 0.2, 30, 0.8),  # mai sotto 0,8
        (6.0, 0.5, 100, 3.0),  # mai sopra 3
    ],
)
def test_the_limit_from_the_accepted_loss(perfetta, guida, perdita, atteso):
    assert guide_limit.limit_arcsec(perfetta, guida, perdita) == atteso


def _limite(client, rig, **corpo):
    r = client.post(PIANO, json={"setup_id": rig, **corpo})
    assert r.status_code == 200
    return r.json()["notte"]["limite_guida"]


def test_the_plan_carries_the_limit_and_a_written_number_wins(banco):
    client, conn, rig, key = banco
    progetto(conn, key, M31)
    notte = f"/api/v1/settings/setup/{rig}/night"
    assert _limite(client, rig) is None  # niente dati, niente limite
    assert client.get(notte).json()["auto"]["guide_loss_pct"] == 30
    assert "guide_limit_arcsec" not in client.get(notte).json()["auto"]
    for g in (1, 2, 3):
        _notte(conn, rig, f"2026-12-0{g}")
    behind._end_of_round(conn, "ora")  # chi scrive la riga
    assert client.get(notte).json()["auto"]["guide_limit_arcsec"] == 1.0
    assert _limite(client, rig) == {"rms_arcsec": 1.0, "punti_minimi": 30}
    assert _limite(client, rig, notte="ricerca") == {"rms_arcsec": 1.0, "punti_minimi": 30}
    # un'altra perdita: l'automatico la segue
    assert client.put(notte, json={"guide_loss_pct": 40}).json()["auto"] == {
        "guide_loss_pct": 30, "guide_limit_arcsec": 1.18, "field_pct": 80, "streak_px": 4,
    }  # fmt: skip
    assert _limite(client, rig)["rms_arcsec"] == 1.18
    # la soglia scritta a mano vince, anche sotto 0,8
    client.put(notte, json={"guide_loss_pct": 40, "guide_limit_arcsec": 0.55})
    assert client.get(notte).json()["auto"]["guide_limit_arcsec"] == 1.18
    assert _limite(client, rig)["rms_arcsec"] == 0.55


def test_the_card_says_when_the_lowest_limit_wins_over_the_loss(banco):
    client, conn, rig, _ = banco
    notte = f"/api/v1/settings/setup/{rig}/night"
    assert client.get(notte).json()["guide_at_least"] is False  # niente notti, niente minimo
    for g in (1, 2, 3):
        _notte(conn, rig, f"2026-12-0{g}")
    guide_limit.rebuild(conn)
    assert client.get(notte).json()["guide_at_least"] is False
    basso = client.put(notte, json={"guide_loss_pct": 20}).json()  # chiederebbe 0,80
    assert (basso["guide_at_least"], basso["auto"]["guide_limit_arcsec"]) == (True, 0.9)


def test_the_card_asks_every_automatic_of_its_own_setup(banco, monkeypatch):
    client, _, rig, key = banco
    chiesti = []

    def finto(_, *chi):
        chiesti.append(chi)
        return {}

    monkeypatch.setattr(research_moving, "automatic", finto)
    assert client.get(f"/api/v1/settings/setup/{rig}/night").json()["auto"] == {
        "guide_loss_pct": 30
    }
    assert chiesti == [(rig, key)]


def test_a_written_limit_needs_no_nights(banco):
    client, conn, rig, key = banco
    progetto(conn, key, M31)
    client.put(f"/api/v1/settings/setup/{rig}/night", json={"guide_limit_arcsec": 1.234})
    assert _limite(client, rig) == {"rms_arcsec": 1.234, "punti_minimi": 30}


@pytest.mark.parametrize(
    "corpo",
    [
        {"guide_limit_arcsec": 0.49},  # il plugin rifiuterebbe il piano
        {"guide_limit_arcsec": 3.01},
        {"guide_loss_pct": 4},
        {"guide_loss_pct": 101},
    ],
)
def test_a_number_the_plugin_would_refuse_is_not_written(banco, corpo):
    client, _, rig, _ = banco
    assert client.put(f"/api/v1/settings/setup/{rig}/night", json=corpo).status_code == 422


def test_a_loss_that_asks_exactly_for_the_lowest_limit_is_not_overruled(banco):
    _, conn, rig, _ = banco
    chiesto = guide_limit._widening_rms(2.0, 30)
    solita = chiesto / 1.5
    assert guide_limit._least(solita) == chiesto  # pari, fino all'ultima cifra
    conn.execute("INSERT INTO rig_guide VALUES (?, 2.0, ?, 3)", (rig, solita))
    assert guide_limit.at_least(conn, rig, None) is False
    assert guide_limit.at_least(conn, rig, 29) is True
