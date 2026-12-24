"""La chiamata verso i servizi esterni (`net.fetch`): cosa parte e come si legge cio' che torna."""

import io

import pytest

from astrolog import net


@pytest.fixture
def rete(monkeypatch):
    """Una rete finta: torna il corpo messo in `corpo`, tiene la richiesta partita."""

    class Rete:
        corpo = b"{}"
        chiesta = None

        def __call__(self, req, timeout=None):
            self.chiesta = req
            return io.BytesIO(self.corpo)

    finta = Rete()
    monkeypatch.setattr(net.urllib.request, "urlopen", finta)
    return finta


def test_a_form_goes_out_encoded_and_without_one_it_is_a_get(rete):
    net.fetch("https://x/y", {"obj": "2P/Encke\r\n433", "lat": "+45.50"})
    assert rete.chiesta.get_method() == "POST"
    assert rete.chiesta.data == b"obj=2P%2FEncke%0D%0A433&lat=%2B45.50"
    net.fetch("https://x/y")
    assert (rete.chiesta.get_method(), rete.chiesta.data) == ("GET", None)


def test_a_byte_that_is_not_text_does_not_lose_the_answer(rete):
    rete.corpo = b"Observatoire de la C\xf4te"  # latin-1, come scrivono certe pagine
    assert net.fetch("https://x/y") == "Observatoire de la C�te"
