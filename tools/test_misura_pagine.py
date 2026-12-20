"""Una pagina portata misura come la sua tavola: la stessa riga, in Chrome, sotto il solo foglio
della consegna (la tavola) e sotto i fogli dell'app nell'ordine di `main.tsx`."""

import sys
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cattura

ROOT = Path(__file__).resolve().parent.parent
STILI = ROOT / "frontend" / "src" / "stili"
NUOVO, TELEFONO_CSS = STILI / "consegna" / "astrolog.css", STILI / "vecchio" / "telefono.css"
V58 = STILI / "vecchio" / "consegna.css"  # the phone's old copy until step 48 (Marco 20/12)
CARATTERI = STILI / "consegna" / "caratteri.css"  # imported by the delivery, no more by V58
APP = [NUOVO, CARATTERI, V58, TELEFONO_CSS]  # main.tsx

# La riga dell'elenco dell'Archivio (min-height 56, padding 10 12), un testo da 12 px e il bottone
# della vista (44 px, border-box del browser come ogni button), sotto il
# data-modo e col carattere che il Tema dell'app e la radice di ogni tavola portano.
CORPO = """<div data-modo="scuro" style="font-family: var(--carattere)">
<div class="al-riquadro__riga" data-formato="desktop">
<div class="al-arch__centro-3 al-arch__elenco-righe al-arch__riga" id="riga">
<span class="al-arch__testo-7" id="testo">1 frame</span></div>
<button type="button" class="al-arch__vista" id="vista"><svg width="18" height="18"></svg></button>
</div></div>"""
# La testa delle tavole (Archivio.dc.html 13): margini a zero, link senza sottolineatura.
TAVOLA = "<style>html,body{margin:0}a{color:inherit;text-decoration:none}</style>"
MISURA = (
    "[riga.getBoundingClientRect().height, testo.getBoundingClientRect().height,"
    " vista.getBoundingClientRect().width]"
)

needs_chrome = pytest.mark.skipif(cattura.find_chrome() is None, reason="Chrome is not installed")


# Planner, carta Pose (Issue #133) come la rende l'app sul foglio nuovo (v139 Planner 199-212):
# l'aside alto 400; sopra e sotto carte fisse, la riga a griglia di un filtro col suo
# gain/offset/binning (53 px) sotto i comandi.
APP_CORPO = f"<body>{CORPO}</body>"
POSE = """<div class="al-riquadro__riga" data-modo="scuro" data-accento="ambra">
<div class="foglio-nuovo al-riquadro__riga" style="font-family: var(--carattere)">
<div style="position: relative; height: 400px; width: 436px">
<aside class="al-plan__strato-46">
<div style="flex: none; height: 300px"></div>
<section class="al-pannello al-pannello--in-colonna" id="crea">
<span class="al-plan__riga-43" style="height: 30px"></span>
<div class="al-plan__griglia-7 al-separato" id="riga">
<span class="al-riga al-spazio-3 al-riducibile" style="height: 32px"></span>
<span style="height: 36px; width: 60px"></span><span style="height: 36px; width: 60px"></span>
<span class="al-plan__riga-47" style="height: 53px"></span></div>
<div class="al-plan__griglia-7 al-separato">
<span class="al-riga al-spazio-3 al-riducibile" style="height: 32px"></span></div>
</section>
<div style="flex: none; height: 120px"></div>
</aside></div></div></div>"""
POSE_MISURA = (
    "[riga.getBoundingClientRect().height, riga.scrollHeight, crea.getBoundingClientRect().height]"
)


# Planner al telefono (Issue #138): la Luna dei Criteri dentro al-plan__blocco-40, in 298 px come
# a 390x844, col markup di PillolaScelta; la linguetta sottile piu' corta (Eventi, 15 px) sotto i
# 44 di bersaglio.
TELEFONO = """<div class="al-riquadro__riga" data-modo="scuro" data-accento="ambra">
<div class="foglio-nuovo al-riquadro__riga" style="font-family: var(--carattere)">
<div data-formato="telefono">
<div class="al-plan__blocco-40" style="width: 298px">
<div class="al-riquadro__riga" data-modo="scuro" data-accento="ambra">
<div class="foglio-nuovo al-riquadro__riga">
<div class="al-riquadro__riga" data-modo="scuro" data-accento="ambra" data-formato="telefono">
<div role="radiogroup" id="luna"
 class="al-scelta al-scelta--segmentato al-scelta--piccola al-scelta__blocco-1">
<a href="#" role="radio" class="al-scelta__voce"><span>Banda larga</span></a>
<a href="#" role="radio" class="al-scelta__voce"><span>OIII</span></a>
<a href="#" role="radio" class="al-scelta__voce"><span>Banda stretta</span></a>
<a href="#" role="radio" class="al-scelta__voce"><span>Non conta</span></a>
</div></div></div></div></div>
<div class="al-scelta al-scelta--sottili"><a href="#" class="al-scelta__voce" id="voce">Eventi</a>
</div></div></div></div>"""
TELEFONO_MISURA = (
    "[luna.getBoundingClientRect().width, luna.scrollWidth, voce.getBoundingClientRect().width]"
)


def _pagina(tmp_path: Path, nome: str, fogli: list[Path], testa: str, corpo: str) -> str:
    link = "".join(f'<link rel="stylesheet" href="{f.as_uri()}">' for f in fogli)
    # piano 44.3.2.5: the v58 copy dresses only inside its scope, as #root in index.html
    apre = corpo.index(">") + 1
    corpo = f'{corpo[:apre]}<div class="foglio-vecchio">{corpo[apre:-7]}</div></body>'
    html = f"<!doctype html><html><head>{link}{testa}</head>{corpo}</html>"
    pagina = tmp_path / f"{nome}.html"
    pagina.write_text(html, encoding="utf-8")
    return pagina.as_uri()


def _misura(url: str, js: str = MISURA) -> list[Any]:
    piano = {"url": url, "carica": 1.0, "passi": [{"js": js, "attesa": 0}]}
    return cattura.run(piano)["values"][0]


@needs_chrome
def test_planner_pose_rows_hold_their_content_and_the_card_keeps_a_floor(tmp_path):
    corpo = f"<body>{POSE}</body>"
    pagina = _pagina(tmp_path, "pose", APP, "", corpo)
    riga, contenuto, crea = _misura(pagina, POSE_MISURA)

    assert riga >= contenuto, (riga, contenuto)  # il gain di una riga non copre la successiva
    assert crea >= 190, crea  # la tavola a 1440x900 con M 31: carta alta 190


@needs_chrome
def test_planner_phone_moon_choice_fits_and_thin_tabs_keep_44(tmp_path):
    corpo = f"<body>{TELEFONO}</body>"
    pagina = _pagina(tmp_path, "telefono", APP, "", corpo)
    luna, contenuto, voce = _misura(pagina, TELEFONO_MISURA)

    assert contenuto <= luna, (luna, contenuto)  # «Non conta» intera, niente scorrere di lato
    assert voce >= 44, voce  # WCAG 2.5.5: bersaglio di 44 x 44 px


@needs_chrome
def test_a_ported_row_measures_as_on_its_board(tmp_path):
    tavola = _misura(_pagina(tmp_path, "tavola", [CARATTERI, V58], TAVOLA, f"<body>{CORPO}</body>"))
    app = _misura(_pagina(tmp_path, "app", APP, "", APP_CORPO))

    assert tavola[0] == 77, tavola  # content-box: 56 di altezza minima, 20 di padding, 1 di bordo
    assert app == tavola, (app, tavola)


# Telefono (fino al passo 48): il link del telaio vecchio (testa v76) prende il colore del testo,
# il link della consegna in una pagina (Misure, MisureSezioni) resta sottolineato come a HEAD.
LINK = """<div class="al-riquadro__riga" data-modo="scuro" data-accento="ambra">
<div data-formato="telefono" style="color: rgb(1, 2, 3)">
<header class="al-c-telaio__riga-11 app-telaio"><a href="#" id="telaio">Notti</a></header>
<div class="foglio-nuovo al-riquadro__riga">
<a href="#" id="pagina" class="al-c-misure-frame__riga-33 al-sottolinea">Apri</a>
</div></div></div>"""
LINK_MISURA = (
    "[telaio, pagina].map(e => [getComputedStyle(e).textDecorationLine, getComputedStyle(e).color])"
)


@needs_chrome
def test_phone_frame_links_take_the_text_and_delivery_links_keep_their_underline(tmp_path):
    pagina = _pagina(tmp_path, "link", APP, "", f"<body>{LINK}</body>")
    telaio, consegna = _misura(pagina, LINK_MISURA)

    assert telaio == ["none", "rgb(1, 2, 3)"], telaio
    assert consegna[0] == "underline", consegna
