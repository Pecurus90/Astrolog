"""Lo scaricamento del frame ricavato dai frame annunciati (notte-col-plugin.md par. 5, 44.5.5):
le pause fra due frame di fila, senza dither, cambi filtro ne' autofocus."""

import datetime as dt
from itertools import count

import pytest

from astrolog.clock import iso_z
from astrolog.db import config
from astrolog.db.connect import connect
from astrolog.db.transaction import transaction
from astrolog.spine import download_times, night_setup
from group_bench import luogo
from night_bench import M31, setup

POSE = "/api/v1/stanotte/pose"
IMPOSTAZIONI = "/api/v1/settings"
SERA = dt.datetime(2026, 12, 12, 20, tzinfo=dt.UTC)
_id = count(1)


@pytest.fixture
def banco(client_vuoto, db_path):
    """Un setup senza progetti, un dither ogni 3 frame."""
    conn = connect(db_path)
    luogo(conn)
    rig, key = setup(conn)
    with transaction(conn):
        config.write(conn, "nina_dither_every", 3)
    yield client_vuoto, conn, rig, key
    conn.close()


def _serie(client, rig, pause, *, inizio=SERA, **campi):
    """Un frame, poi uno dopo ogni pausa; `pause` in secondi fra la fine e l'inizio."""
    quando = inizio
    for pausa in (0, *pause):
        quando += dt.timedelta(seconds=pausa)
        corpo = {
            "id": f"uuid-{next(_id)}", "setup_id": rig, "oggetto": "M 31", "ra_deg": M31[0],
            "dec_deg": M31[1], "filtro": "Ha", "posa_s": 300.0, "binning": 1,
            "inizio_utc": iso_z(quando), **campi,
        }  # fmt: skip
        assert client.post(POSE, json=corpo).status_code == 200
        quando += dt.timedelta(seconds=corpo["posa_s"] or 0)
    return quando


def _letto(conn, key):
    return night_setup.read_profile(conn, key).frame_gap_s


def test_the_card_shows_the_download_and_a_written_number_wins(banco):
    """Tre dither e un autofocus fra le pause: contano solo quelle pulite."""
    client, conn, rig, key = banco
    notte = f"/api/v1/settings/setup/{rig}/night"
    assert "download_s" not in client.get(notte).json()["auto"]
    _serie(client, rig, [2.1, 2.0, 25, 2.2, 2.1, 27, 2.0, 2.2, 24, 180, 2.1, 2.1])
    auto = {"download_s": 2.1, "field_pct": 80, "streak_px": 4, "guide_loss_pct": 30}
    assert client.get(notte).json()["auto"] == auto
    assert night_setup.for_the_night(conn, key).download_s == 2.1
    scritta = client.put(notte, json={"download_s": 5}).json()
    assert scritta["download_s"] == 5
    assert scritta["auto"]["download_s"] == 2.1
    assert night_setup.for_the_night(conn, key).download_s == 5


@pytest.mark.parametrize(
    ("ogni", "pause", "atteso"),
    [
        (2, [1, 30, 2, 31, 3, 32, 4, 33, 5, 34, 3], 3.0),  # meta' pulite: la mediana e' a 1/4
        (3, [1, 2, 30, 3, 4, 31, 5, 6, 32, 7], 4.0),  # due su tre: a 1/3
        (6, [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11], 5.2),  # cinque su sei: a 5/12
        (1, [2.0] * 20, None),  # ogni pausa ha il suo dither: non si separa
    ],
)
def test_the_middle_of_the_gaps_without_a_dither(banco, ogni, pause, atteso):
    client, conn, rig, key = banco
    with transaction(conn):
        config.write(conn, "nina_dither_every", ogni)
    _serie(client, rig, pause)
    assert _letto(conn, key) == atteso


def test_ten_gaps_at_least(banco):
    client, conn, rig, key = banco
    fine = _serie(client, rig, [2.0] * 9)
    assert _letto(conn, key) is None
    _serie(client, rig, [], inizio=fine + dt.timedelta(seconds=2))
    assert _letto(conn, key) == 2.0


@pytest.mark.parametrize(
    "altro",
    [
        {"filtro": "OIII"},
        {"binning": 2},
        {"oggetto": "M 33"},
        {"ra_deg": 11.9},
        {"dec_deg": 40.0},
        {"blocco": "stelle"},
        {"night_id": "2026-12-13"},
    ],
)
def test_a_gap_across_a_change_is_not_a_download(banco, altro):
    """Un frame diverso in mezzo: ne' la pausa prima ne' quella dopo, ne' quella a cavallo."""
    client, conn, rig, key = banco
    quando = _serie(client, rig, [2.0] * 9, night_id="2026-12-12")
    corpo = {"night_id": "2026-12-12"} | altro
    fine = _serie(client, rig, [], inizio=quando + dt.timedelta(seconds=2), **corpo)
    _serie(client, rig, [], inizio=fine + dt.timedelta(seconds=2), night_id="2026-12-12")
    assert _letto(conn, key) is None


@pytest.mark.parametrize("ignoto", [{"posa_s": None}, {"inizio_utc": None}])
def test_a_frame_without_its_times_opens_no_gap(banco, ignoto):
    client, conn, rig, key = banco
    quando = _serie(client, rig, [2.0] * 8)
    fine = _serie(client, rig, [], inizio=quando + dt.timedelta(seconds=2), **ignoto)
    _serie(client, rig, [], inizio=fine + dt.timedelta(seconds=2))
    assert _letto(conn, key) is None


def test_a_start_that_does_not_read_opens_no_gap(banco):
    _, conn, _, _ = banco
    colonne = "".join(f", 1 AS {k}" for k in download_times._SAME)
    buona, storta = (
        conn.execute(f"SELECT ? AS start_utc, 300.0 AS exposure_s{colonne}", (inizio,)).fetchone()
        for inizio in (iso_z(SERA), "ieri")
    )
    assert download_times._gap_s(buona, storta) is None
    assert download_times._gap_s(storta, buona) is None


@pytest.mark.parametrize("pausa", [0.0, 0.4])
def test_a_camera_with_no_download_to_speak_of(banco, pausa):
    client, conn, rig, key = banco
    _serie(client, rig, [pausa] * 10)
    assert _letto(conn, key) == pausa


def test_the_profile_s_times_in_tenths_of_a_second():
    p = night_setup.Profile(focus_steps=3, focus_exposure_s=1.04, solve_exposure_s=10.03)
    assert night_setup.automatic(p, cooled=True) == {"focus_s": 7.3, "slew_s": 20.1}


def test_a_clock_gone_back_is_not_a_gap(banco):
    """Un orologio tornato indietro da' una pausa negativa: non conta."""
    client, conn, rig, key = banco
    fine = _serie(client, rig, [2.0] * 9)
    _serie(client, rig, [], inizio=fine - dt.timedelta(seconds=100))
    assert _letto(conn, key) is None


def test_the_slowest_binning_with_enough_gaps(banco):
    """Il campo e' uno: vale il binning piu' lento, tempi larghi; uno con poche pause no."""
    client, conn, rig, key = banco
    ora = dt.timedelta(hours=2)
    _serie(client, rig, [1.0] * 10, binning=2)
    assert _letto(conn, key) == 1.0
    _serie(client, rig, [3.0] * 10, inizio=SERA + ora)
    assert _letto(conn, key) == 3.0
    _serie(client, rig, [9.0] * 5, inizio=SERA + 2 * ora, binning=4)
    assert _letto(conn, key) == 3.0


def test_the_last_ten_nights_of_the_setup_alone(banco):
    """Un cavo o un driver cambiato si vede: le notti vecchie escono; un altro setup non entra."""
    client, conn, rig, key = banco
    _serie(client, rig, [8.0] * 40)
    altro, chiave = setup(conn, ottica="RedCat", camera="ASI533MM", focale=250.0)
    _serie(client, altro, [5.0] * 10, inizio=SERA + dt.timedelta(minutes=1))
    assert (_letto(conn, key), _letto(conn, chiave)) == (8.0, 5.0)
    for n in range(1, 10):
        _serie(client, rig, [2.0] * 2, inizio=SERA + dt.timedelta(days=n))
    assert _letto(conn, key) == 8.0
    _serie(client, rig, [2.0] * 2, inizio=SERA + dt.timedelta(days=10))
    assert _letto(conn, key) == 2.0


def test_too_few_gaps_keep_the_last_known(banco):
    client, conn, rig, key = banco
    _serie(client, rig, [2.0] * 10)
    for n in range(1, 11):
        _serie(client, rig, [], inizio=SERA + dt.timedelta(days=n))
    assert _letto(conn, key) == 2.0


def test_the_dither_setting_changed_writes_every_setup_again(banco):
    """Il conto dipende da «Dithering ogni»: si riscrive col valore, non alla lettura."""
    client, conn, rig, key = banco
    _serie(client, rig, [1, 2, 30, 3, 4, 31, 5, 6, 32, 7])
    assert _letto(conn, key) == 4.0
    for ogni, atteso in ((1, None), (2, 3.2), (3, 4.0)):
        r = client.patch(IMPOSTAZIONI, json={"values": {"nina_dither_every": ogni}})
        assert r.status_code == 200, r.text
        assert _letto(conn, key) == atteso


def test_a_frame_without_a_known_setup_writes_nothing(banco):
    client, conn, rig, key = banco
    _serie(client, None, [2.0] * 10)
    _serie(client, rig + 99, [2.0] * 10)
    assert _letto(conn, key) is None
    download_times.follow(conn)
    assert conn.execute("SELECT COUNT(*) FROM rig_profile").fetchone()[0] == 0


def test_the_download_leaves_the_profile_s_words(banco):
    client, conn, rig, key = banco
    night_setup.write_profile(conn, key, {"guide_settle_s": 12.0})
    _serie(client, rig, [2.0] * 10)
    p = night_setup.read_profile(conn, key)
    assert (p.guide_settle_s, p.frame_gap_s) == (12.0, 2.0)
    night_setup.write_profile(conn, key, {"guide_settle_s": 10.0})
    assert night_setup.read_profile(conn, key).frame_gap_s == 2.0
