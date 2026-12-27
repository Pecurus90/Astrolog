"""Le regole dell'accesso (ADR 0058), da sole: la password e il suo file, le attese, le sessioni."""

import datetime as dt
import hashlib
import json
import os
import sys

import pytest

from astrolog.clock import iso_z
from astrolog.db.connect import connect
from astrolog.login import account, sessions, tries
from astrolog.login.account import Refusal
from astrolog.notify import devices

ORA = dt.datetime(2026, 12, 27, 10, tzinfo=dt.UTC)
FCM = "https://fcm.googleapis.com/fcm/send/"


@pytest.fixture
def db(db_path):
    c = connect(db_path)
    yield c
    c.close()


def _dopo(**quanto):
    return ORA + dt.timedelta(**quanto)


@pytest.mark.parametrize(
    ("password", "motivo"),
    [
        ("quattordici 14", Refusal.SHORT),
        ("quindici chars!", None),
        ("a b c d e f g h", None),
        ("cavallo batteria graffetta", None),
        ("z" * 64 + "y" * 64, None),
        ("z" * 64 + "y" * 65, Refusal.LONG),
        ("1q2w3e4r5t6y7u8i", Refusal.COMMON),
        ("1Q2W3E4R5T6Y7U8I", Refusal.COMMON),
        ("aaaaaaaaaaaaaaaa", Refusal.COMMON),
        ("abcdeabcdeabcde", Refusal.COMMON),
        ("abcdefabcdefabcdef", None),
        ("AstroLog astrolog", Refusal.COMMON),
        ("Arcturus Arcturus", Refusal.COMMON),
        ("Arcturus e Vega", None),
        ("e\u0301" * 14, Refusal.SHORT),  # 28 code point che NFC fa 14
    ],
)
def test_a_password_is_long_and_not_everybodys(password, motivo):
    assert account.refusal(" arcturus", password) == motivo


def test_the_hash_is_the_public_one_and_says_its_cost():
    conto = account.made("  Marco ", "una frase lunga e facile")
    assert conto.user == "Marco"
    assert (conto.n, conto.r, conto.p) == (16384, 8, 5)
    assert len(bytes.fromhex(conto.salt)) == 16
    vero = hashlib.scrypt(b"una frase lunga e facile", salt=bytes.fromhex(conto.salt),
                          n=16384, r=8, p=5, dklen=32)  # fmt: skip
    assert conto.hash == vero.hex()
    assert conto.takes("una frase lunga e facile")
    assert not conto.takes("una frase lunga e facile ")
    altro = account.made("Marco", "una frase lunga e facile")
    assert altro.salt != conto.salt
    assert altro.id != conto.id
    assert len(conto.id) == 8


def test_an_accent_is_the_same_from_every_keyboard():
    conto = account.made("José", "perché no, quindici")
    assert conto.takes("perché no, quindici")
    assert conto.is_user("JOSÉ ")
    assert not conto.is_user("jose")


def test_the_file_is_whole_and_its_owners(db_path):
    assert account.read(db_path) is None
    account.forget(db_path)  # non c'e': niente da fare
    conto = account.made("Marco", "una frase lunga e facile")
    account.save(db_path, conto)
    percorso = account.path_for(db_path)
    assert (percorso.name, percorso.parent) == ("accesso.json", db_path.parent)
    assert account.read(db_path) == conto
    assert not percorso.with_suffix(".tmp").exists()
    if sys.platform != "win32":
        assert os.stat(percorso).st_mode & 0o777 == 0o600
    account.forget(db_path)
    assert account.read(db_path) is None


@pytest.mark.parametrize("scritto", ["", "[]", "{}", '{"id": "a"}', '{"altro": 1}', "\x00"])
def test_a_file_that_does_not_read_lets_nobody_in(db_path, scritto):
    account.path_for(db_path).write_text(scritto, encoding="utf-8")
    conto = account.read(db_path)
    assert conto == account.BROKEN
    assert conto is not None
    assert not conto.takes("")


def test_the_common_passwords_are_all_long_enough_to_matter():
    elenco = json.loads(account._COMMON_FILE.read_text(encoding="utf-8"))
    assert len(elenco) == len(set(elenco)) == 5329
    assert all(len(x) == 16 for x in elenco)


@pytest.mark.parametrize(
    ("sbagliati", "attesa"),
    [(1, 0), (4, 0), (5, 30), (6, 60), (7, 120), (11, 1920), (12, 3600), (99, 3600)],
)
def test_the_wait_doubles_up_to_an_hour(db, sbagliati, attesa):
    for _ in range(sbagliati):
        tries.wrong(db, "x", ORA)
    assert tries.wait_s(db, "x", ORA) == attesa
    assert tries.wait_s(db, "x", _dopo(seconds=10)) == max(0, attesa - 10)
    assert tries.wait_s(db, "x", _dopo(seconds=attesa)) == 0
    # l'orologio messo indietro: nessuno aspetta che si rimetta in pari
    assert tries.wait_s(db, "x", _dopo(seconds=-1)) == 0
    assert tries.wait_s(db, "altro", ORA) == 0
    tries.right(db, "x")
    assert tries.wait_s(db, "x", ORA) == 0


def test_at_a_hundred_the_name_is_closed(db):
    chi = tries.of_user("Marco")
    for _ in range(99):
        tries.wrong_name(db, chi, ORA, is_account=True)
        tries.wrong_name(db, tries.of_user("Anna"), ORA, is_account=False)
    assert not tries.is_closed(db)
    tries.wrong_name(db, tries.of_user("Anna"), ORA, is_account=False)
    assert not tries.is_closed(db)
    tries.wrong_name(db, tries.of_user(" mARCO"), ORA, is_account=True)
    assert tries.is_closed(db)
    for nome in (chi, tries.of_user("Anna")):  # vero o no, si vede lo stesso
        with pytest.raises(tries.ClosedError):
            tries.wait_s(db, nome, _dopo(days=300))
    tries.right_name(db, chi)
    assert not tries.is_closed(db)
    assert tries.wait_s(db, chi, ORA) == 0
    tries.forget(db)
    assert db.execute("SELECT 1 FROM login_tries").fetchone() is None


def _ultimi(db, quanti):
    """I nomi piu' vecchi fra i rimasti: a pari istante uno vale l'altro."""
    righe = db.execute(
        "SELECT who FROM login_tries WHERE length(who) = 64 ORDER BY last_at LIMIT ?", (quanti,)
    )
    return [r["who"] for r in righe]


def test_the_oldest_names_go_the_other_counts_stay(db, monkeypatch):
    monkeypatch.setattr(tries, "_KEPT", 3)
    nomi = [tries.of_user(str(i)) for i in range(6)]
    tries.wrong(db, tries.of_session(7), ORA)
    tries.wrong_name(db, tries.of_user("Marco"), ORA, is_account=True)
    for i in range(6):
        tries.wrong_name(db, nomi[i], _dopo(seconds=i // 5), is_account=False)
    assert {r["who"] for r in db.execute("SELECT who FROM login_tries")} == {
        "session 7", "account", "others", nomi[5], *_ultimi(db, 2)}  # fmt: skip
    assert len(list(db.execute("SELECT 1 FROM login_tries WHERE length(who) = 64"))) == 3
    pari = tries.of_user("pari")  # nello stesso istante degli altri: resta chi ha appena scritto
    monkeypatch.setattr(tries, "_KEPT", 1)
    tries.wrong_name(db, pari, _dopo(seconds=1), is_account=False)
    assert [r[0] for r in db.execute("SELECT who FROM login_tries WHERE length(who) = 64")] == [
        pari
    ]


@pytest.mark.parametrize(
    ("resta", "usato_dopo", "poi", "dentro"),
    [
        (True, 29, 29, True),
        (True, 29, 30, False),
        (True, None, 30, False),
        (False, None, 0.99, True),
        (False, 0.9, 0.1, False),
    ],
)
def test_who_stays_is_known_while_used_who_does_not_for_a_day(db, resta, usato_dopo, poi, dentro):
    chiave = sessions.enter(db, "conto", "", resta, ORA)
    adesso = ORA
    if usato_dopo is not None:
        adesso = _dopo(days=usato_dopo)
        visto = sessions.of_key(db, "conto", chiave, adesso)
        assert visto == sessions.Entered(1, resta, renewed=True)
    adesso += dt.timedelta(days=poi)
    assert (sessions.of_key(db, "conto", chiave, adesso) is not None) is dentro
    assert len(sessions.every(db, adesso)) == int(dentro)


def test_a_call_is_dated_once_a_minute(db):
    chiave = sessions.enter(db, "conto", "", True, ORA)
    prima = sessions.of_key(db, "conto", chiave, _dopo(seconds=59))
    assert prima == sessions.Entered(1, True, renewed=False)
    assert sessions.every(db, ORA)[0]["used_at"] == iso_z(ORA)
    dopo = sessions.of_key(db, "conto", chiave, _dopo(seconds=60))
    assert dopo == sessions.Entered(1, True, renewed=True)
    assert sessions.every(db, ORA)[0]["used_at"] == iso_z(_dopo(seconds=60))
    assert sessions.of_key(db, "altro", chiave, ORA) is None
    assert sessions.of_key(db, "conto", "altra", ORA) is None


def test_a_busy_database_lets_the_date_go_not_the_device(db, db_path):
    chiave = sessions.enter(db, "conto", "", True, ORA)
    altro = connect(db_path)
    altro.execute("BEGIN IMMEDIATE")
    db.execute("PRAGMA busy_timeout = 1")
    assert sessions.of_key(db, "conto", chiave, _dopo(days=1)) == sessions.Entered(1, True, False)
    altro.execute("ROLLBACK")
    altro.close()


def test_the_key_is_not_in_the_database(db):
    chiave = sessions.enter(db, "conto", "", True, ORA)
    assert len(chiave) >= 43  # 32 byte
    assert chiave not in str([tuple(r) for r in db.execute("SELECT * FROM login_sessions")])


def test_the_devices_that_are_over_go_at_the_next_entrance_their_notifications_stay(db):
    sessions.enter(db, "conto", "", True, ORA)
    sessions.enter(db, "conto", "", False, ORA)
    devices.add(db, FCM + "a", "P", "A", "", None, 1)
    sessions.enter(db, "conto", "", True, _dopo(days=2))
    assert [r["id"] for r in db.execute("SELECT id FROM login_sessions ORDER BY id")] == [1, 3]
    sessions.enter(db, "conto", "", True, _dopo(days=31))
    assert [r["id"] for r in db.execute("SELECT id FROM login_sessions ORDER BY id")] == [3, 4]
    (resta,) = db.execute("SELECT session_id FROM push_devices")
    assert resta["session_id"] is None


def test_the_last_used_is_first(db):
    _, _, ultima = (sessions.enter(db, "conto", "Firefox/1 Windows", True, ORA) for _ in range(3))
    assert [s["id"] for s in sessions.every(db, ORA)] == [3, 2, 1]
    prima = sessions.enter(db, "conto", "", True, ORA)
    sessions.of_key(db, "conto", ultima, _dopo(minutes=5))
    assert [s["id"] for s in sessions.every(db, ORA)] == [3, 4, 2, 1]
    assert prima != ultima
    assert sessions.every(db, ORA)[0]["browser"] == "Firefox"


def test_an_unknown_push_service_is_named_in_the_error(db):
    with pytest.raises(devices.UnknownServiceError, match="https://altrove/x"):
        devices.add(db, "https://altrove/x", "P", "A", "")


def test_at_start_the_devices_of_another_account_are_out(db):
    sessions.enter(db, "vecchio", "", True, ORA)
    sessions.enter(db, "nuovo", "", True, ORA)
    for i in (1, 2):
        devices.add(db, FCM + str(i), "P", "A", "", None, i)
    sessions.follow(db, "nuovo")
    assert [s["id"] for s in sessions.every(db, ORA)] == [2]
    assert [d.endpoint for d in devices.every(db)] == [FCM + "2"]
    sessions.follow(db, None)
    assert sessions.every(db, ORA) == []
