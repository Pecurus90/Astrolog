"""La chiave di avvio: chi la riceve, chi la impone, e chi puo' leggerla sul disco.

Sta fuori da `__main__.py` perche' li' non la guardava nessuno: quel file e' escluso dalla
copertura con la sua ragione scritta ("l'avvio del processo: si collauda lanciandolo, non con un
test"), e la ragione vale per `uvicorn.run`, non per **queste** decisioni -- quale host conta
come locale, che la chiave si genera solo per lui, e che il file si scrive in modo che lo legga
solo l'utente. Sono tre regole, e fino al 14/9/2026 erano scritte in un commento.
"""

import os
import socket
import subprocess
import sys

import pytest

import astrolog.__main__ as avvio
from astrolog import startup
from astrolog.startup import (
    AlreadyRunningError,
    desktop_sockets,
    home_sockets,
    single_instance,
    token_for,
)


def test_the_app_starts_without_the_measuring_pipeline():
    """Passo 6.14: la misura (scipy, numba) si carica nel thread che la usa, non all'avvio."""
    codice = "import sys, astrolog.api.app; print('astrolog.pipeline.measure' in sys.modules)"
    uscita = subprocess.run(
        [sys.executable, "-c", codice], capture_output=True, text=True, check=True
    )
    assert uscita.stdout.strip() == "False"


def test_the_key_is_born_only_for_who_listens_at_home(tmp_path):
    """Sul NAS non nasce nessuna chiave: la rete di casa e' fidata, e una chiave scritta su un
    disco condiviso sarebbe un segreto in piu' senza un difetto in meno."""
    assert token_for("0.0.0.0", tmp_path) is None  # noqa: S104 - qui non si lega niente: si prova che su quell'host la chiave NON nasce
    assert not (tmp_path / "token").exists()

    for casa in ("127.0.0.1", "localhost"):
        assert token_for(casa, tmp_path)


def test_who_starts_the_process_can_impose_the_key(tmp_path, monkeypatch):
    """Serve a `tools/dev.py`, che accende backend e server di sviluppo e deve dare **la stessa**
    chiave a tutti e due: altrimenti la pagina servita da Vite ne porta una che il backend non
    riconosce, e ogni richiesta prende 401."""
    monkeypatch.setenv("ASTROLOG_TOKEN", "la-mia-chiave")
    assert token_for("127.0.0.1", tmp_path) == "la-mia-chiave"
    assert (tmp_path / "token").read_text(encoding="utf-8") == "la-mia-chiave"


def test_without_the_variable_the_key_is_born_here_and_is_not_guessable(tmp_path, monkeypatch):
    monkeypatch.delenv("ASTROLOG_TOKEN", raising=False)
    chiave = token_for("127.0.0.1", tmp_path)
    assert chiave and len(chiave) >= 32
    assert (tmp_path / "token").read_text(encoding="utf-8") == chiave
    # Due avvii, due chiavi: una chiave che si ripete non e' una chiave per avvio.
    assert token_for("127.0.0.1", tmp_path) != chiave


@pytest.mark.parametrize(("minuti", "secondi"), [("60", 3600.0), ("0.5", 30.0), (None, None)])
def test_the_nas_scan_cadence_reaches_the_app(monkeypatch, minuti, secondi):
    """`ASTROLOG_SCAN_EVERY_MIN` e' l'unico modo di accendere la scansione a cadenza sul NAS: se
    l'avvio la leggesse storta, la scansione si spegnerebbe in silenzio. Senza, nessuna cadenza."""
    chiesto = {}
    monkeypatch.setattr(avvio, "setup_logging", lambda *a: None)
    monkeypatch.setattr(avvio, "create_app", lambda *a, **k: chiesto.update(k))
    monkeypatch.setattr(avvio.uvicorn, "Server", _Fermo)
    monkeypatch.setenv("ASTROLOG_HOST", "0.0.0.0")  # noqa: S104 - nothing listens, `_Fermo`
    monkeypatch.setattr(avvio, "single_instance", lambda *a: None)  # not the real data folder
    monkeypatch.delenv("ASTROLOG_SCAN_EVERY_MIN", raising=False)
    if minuti is not None:
        monkeypatch.setenv("ASTROLOG_SCAN_EVERY_MIN", minuti)
    avvio.main()
    assert chiesto["scan_every_s"] == secondi
    assert _Fermo.prese is None and chiesto["token"] is None  # the NAS: uvicorn binds, no key
    assert chiesto["proxy_port"] is None


class _Fermo:
    """Il server che non parte: tiene le prese che gli danno."""

    prese: object = "mai partito"
    started = True

    def __init__(self, _config):
        pass

    def run(self, sockets=None):
        type(self).prese = sockets


def _avvia(monkeypatch, tmp_path, prese):
    chiesto = {}
    monkeypatch.setattr(avvio, "setup_logging", lambda *a: None)
    monkeypatch.setattr(avvio, "data_dir", lambda: tmp_path)
    monkeypatch.setattr(avvio, "create_app", lambda *a, **k: chiesto.update(k))
    monkeypatch.setattr(avvio.uvicorn, "Server", _Fermo)
    monkeypatch.setattr(avvio, "desktop_sockets", lambda _host, porta: (prese(porta), porta + 1))
    monkeypatch.setenv("ASTROLOG_PORT", "9123")
    monkeypatch.delenv("ASTROLOG_HOST", raising=False)
    avvio.main()
    return chiesto


def test_the_desktop_listens_to_the_house_and_still_has_its_key(monkeypatch, tmp_path):
    """ADR 0055: aperto alla rete di casa, ma con la chiave di avvio, che il NAS non ha."""
    chiesto = _avvia(monkeypatch, tmp_path, lambda porta: [f"presa {porta}"])
    assert _Fermo.prese == ["presa 9123"]
    assert chiesto["token"] and chiesto["port"] == 9123 and chiesto["alone"] is False
    assert chiesto["proxy_port"] == 9124


def test_a_start_that_failed_is_an_error_and_ctrl_c_is_not(monkeypatch, tmp_path):
    """Come `uvicorn.run`: Docker riavvia solo su un'uscita diversa da zero."""
    monkeypatch.setattr(_Fermo, "started", False)
    with pytest.raises(SystemExit) as fallito:
        _avvia(monkeypatch, tmp_path, lambda _porta: [])
    assert fallito.value.code == 3

    def interrotto(_self, sockets=None):
        raise KeyboardInterrupt

    monkeypatch.setattr(_Fermo, "run", interrotto)
    altra = tmp_path / "altra"  # the first start still holds its folder
    altra.mkdir()
    _avvia(monkeypatch, altra, lambda _porta: [])


def test_a_taken_port_is_said_in_words(monkeypatch, tmp_path):
    def occupata(_porta):
        raise OSError

    with pytest.raises(SystemExit) as stopped:
        _avvia(monkeypatch, tmp_path, occupata)
    assert stopped.value.code == "La porta 9123 e' occupata da un altro programma."


def _ha_ipv6():
    """Un contenitore puo' non averlo: li' la seconda presa non c'e' davvero."""
    try:
        with socket.socket(socket.AF_INET6) as s:
            s.bind(("::1", 0))
    except OSError:
        return False
    return True


def test_the_desktop_sockets_take_every_address_and_nobody_shares_them():
    """IPv4 e IPv6 sulla stessa porta; una seconda presa sulla stessa porta e' rifiutata."""
    with socket.socket() as libera:
        libera.bind(("127.0.0.1", 0))
        porta = libera.getsockname()[1]
    prese = home_sockets(porta)
    try:
        indirizzi = [p.getsockname()[:2] for p in prese]
        assert indirizzi == [("0.0.0.0", porta), *([("::", porta)] if _ha_ipv6() else [])]  # noqa: S104
        opzione = (socket.SOL_SOCKET, startup._OWN_PORT)
        assert all(p.getsockopt(*opzione) for p in prese)
        prese[0].listen()
        with pytest.raises(OSError):
            home_sockets(porta)
    finally:
        for p in prese:
            p.close()


@pytest.mark.parametrize("host, da", [(None, "0.0.0.0"), ("127.0.0.1", "127.0.0.1")])  # noqa: S104
def test_the_proxy_has_a_port_of_its_own_reached_from_this_pc_alone(host, da):
    # another program or test may take either port in between: then another pair
    for _ in range(20):
        with socket.socket() as libera:
            libera.bind(("127.0.0.1", 0))
            porta = libera.getsockname()[1]
        try:
            prese, del_proxy = desktop_sockets(host, porta)
        except OSError:
            continue
        if del_proxy is not None:
            break
        for p in prese:
            p.close()
    else:
        pytest.fail("no pair of free ports in 20 tries")
    try:
        assert del_proxy == porta + 1
        assert prese[0].getsockname() == (da, porta)
        assert prese[-1].getsockname() == ("127.0.0.1", porta + 1)
    finally:
        for p in prese:
            p.close()


def test_the_proxys_port_taken_does_not_stop_the_app(caplog):
    with socket.socket() as occupata:
        occupata.bind(("127.0.0.1", 0))
        occupata.listen()
        prese, del_proxy = desktop_sockets("127.0.0.1", occupata.getsockname()[1] - 1)
        assert del_proxy is None
        assert len(prese) == 1
        prese[0].close()
    assert "no https proxy" in caplog.text


def test_without_ipv6_the_desktop_listens_on_ipv4_alone(monkeypatch):
    vera = startup._listener

    def solo_v4(famiglia, indirizzo, porta):
        if famiglia == socket.AF_INET6:
            raise OSError
        return vera(famiglia, indirizzo, porta)

    monkeypatch.setattr(startup, "_listener", solo_v4)
    (presa,) = home_sockets(0)
    presa.close()


def test_a_second_copy_of_the_app_on_the_same_data_does_not_start(tmp_path):
    """Due copie sugli stessi dati: le scansioni si accavallano e i frame risultano spariti.
    Il lucchetto e' del sistema: un processo morto lo lascia libero."""
    first = single_instance(tmp_path)
    with pytest.raises(AlreadyRunningError):
        single_instance(tmp_path)
    first.close()
    single_instance(tmp_path).close()


def test_the_second_copy_says_astrolog_is_already_open(monkeypatch):
    monkeypatch.setattr(avvio, "setup_logging", lambda *a: None)

    def taken(_folder):
        raise AlreadyRunningError

    monkeypatch.setattr(avvio, "single_instance", taken)
    with pytest.raises(SystemExit) as stopped:
        avvio.main()
    assert stopped.value.code == "AstroLog e' gia' aperto."


@pytest.mark.skipif(sys.platform == "win32", reason="i permessi POSIX su Windows non significano")
def test_only_the_user_can_read_the_key_file(tmp_path, monkeypatch):
    """Il default (0644) la darebbe a chiunque abbia un account sulla macchina. Su un NAS o su un
    Mac di famiglia e' la differenza fra una chiave e un file pubblico."""
    monkeypatch.delenv("ASTROLOG_TOKEN", raising=False)
    token_for("127.0.0.1", tmp_path)
    assert oct(os.stat(tmp_path / "token").st_mode & 0o777) == oct(0o600)
