"""Catalogue of the standard pieces, for Marco before the swap (piano 44.3.2.8.1).

Per family: each variant drawn live by the sheet alone, dark and light side by side, with the
proposal (kept, or what it becomes) and how many elements of the boards wear it today.
Usage: python tools/catalogo_pezzi.py INVENTORY.json  (looks per class set, from the browser)
"""

import html
import json
import shutil
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import catalogo_aspetti as ca

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "handoff" / "desktop" / "catalogo" / "Catalogo dei pezzi.html"
SHEET = "../pagine/astrolog.css"
FONTS = "../pagine/caratteri.css"


@dataclass(frozen=True)
class Variant:
    mods: tuple[str, ...]
    label: str
    note: str = ""
    into: tuple[str, ...] | None = None  # None kept; () dropped; else the kept variant it becomes
    text: str = ""  # sample text when the family's does not fit
    on_image: bool = False
    markup: str = ""  # whole sample, for pieces whose look is not a modifier


@dataclass(frozen=True)
class Family:
    key: str
    title: str
    block: str
    sample: str  # markup with {cls} and {txt}
    text: str
    variants: tuple[Variant, ...]
    layout: frozenset[str] = frozenset()


V = Variant
SURFACE = "il fondo lo sceglie la superficie sotto"
SCELTA = (
    '<span class="{cls}" role="radiogroup"><button type="button" class="al-scelta__voce" '
    'role="radio" aria-checked="true">{txt}</button><button type="button" role="radio" '
    'aria-checked="false" class="al-scelta__voce">Mese</button><button type="button" '
    'role="radio" aria-checked="false" class="al-scelta__voce">Anno</button></span>'
)
INSIDE = (
    '<span class="al-testo al-testo--forte al-testo--medio">Stanotte</span>'
    '<span class="al-testo al-testo--piccolo al-testo--tenue">3 oggetti in finestra</span>'
)
CARD = (
    '<div class="cat-terreno"><section class="al-c-carta__blocco-1"{attr}>'
    + INSIDE
    + "</section></div>"
)
# Icona: one drawing per name, 24 grid, stroke unless the path says fill
ICONS = {
    "spunta": '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    "croce": '<path d="M6 6l12 12M18 6L6 18"/>',
    "piu": '<path d="M12 6v12M6 12h12"/>',
    "meno": '<path d="M6 12h12"/>',
    "destra": '<path d="M9 5.5l6.5 6.5L9 18.5"/>',
    "sinistra": '<path d="M15 5.5L8.5 12 15 18.5"/>',
    "giu": '<path d="M5.5 9l6.5 6.5L18.5 9"/>',
    "su-destra": '<path d="M7 17L17 7M9 7h8v8"/>',
    "lente": '<path d="M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM20 20l-4-4"/>',
    "schermo-intero": '<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>',
    "avvia": '<path d="M8 5v14l11-7z" fill="currentColor" stroke="none"/>',
    "punto": '<circle cx="12" cy="12" r="6" fill="currentColor" stroke="none"/>',
    "anello": '<circle cx="12" cy="12" r="7" stroke-dasharray="30 14"/>',
    "luna": '<path d="M19 14.5A7.5 7.5 0 0 1 9.5 5a7.5 7.5 0 1 0 9.5 9.5z" '
    'fill="currentColor" stroke="none"/>',
    "stella": '<path d="M12 3.5l2.5 5.6 6 .6-4.5 4 1.3 6-5.3-3.1-5.3 3.1 1.3-6-4.5-4 6-.6z" '
    'fill="currentColor" stroke="none"/>',
    "oggetto": '<path d="M12 3l2.2 5.4 5.8.5-4.4 3.8 1.4 5.7L12 15.4l-5 3 1.4-5.7L4 8.9l5.8-.5z"/>',
    "lucchetto": '<rect x="5" y="11" width="14" height="9.5" rx="2" fill="currentColor" '
    'stroke="none"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>',
    "rotatore": '<path d="M19 12a7 7 0 1 1-2.05-4.95M19 4.5V8h-3.5"/>',
    "avviso": '<path d="M12 3.5l9.5 16.5h-19z" fill="currentColor" stroke="none"/>'
    '<path d="M12 10v4.5M12 17.5v.1" stroke="var(--carta)" stroke-width="2.2"/>',
    "meridiano": '<path d="M12 3v18" stroke-dasharray="3 3"/><path d="M7 8l5-4 5 4"/>',
    "filtri": '<path d="M4 7h10M18 7h2M4 17h4M12 17h8"/><circle cx="16" cy="7" r="2"/>'
    '<circle cx="10" cy="17" r="2"/>',
    "tema": '<path d="M12 3a9 9 0 1 0 0 18V3z"/>',
    "sole": '<path d="M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 '
    '17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
    "ottica": '<path d="M2.8 11.2l12.6-4.4 1.4 4-12.6 4.4zM15.4 6.8l3.6-1.2 1.9 5.3-3.6 1.3M2.4 '
    '11.4l-.6.2.9 2.6.6-.2M9 13.6l-2.6 7.2M10.6 13l3 7.8M5.6 20.8h9"/>',
    "camera": '<path d="M3.5 12a8.5 8.5 0 1 0 17 0a8.5 8.5 0 1 0 -17 0M6 12a6 6 0 1 0 12 0a6 6 0 '
    "1 0 -12 0M9.9 9.8h4.2a0.5 0.5 0 0 1 0.5 0.5v3.4a0.5 0.5 0 0 1 -0.5 0.5h-4.2a0.5 0.5 0 0 1 "
    '-0.5 -0.5v-3.4a0.5 0.5 0 0 1 0.5 -0.5zM12 1.8v1.7M12 20.5v1.7"/>',
}
SPRITE = (
    '<svg width="0" height="0" style="position: absolute" aria-hidden="true">'
    + "".join(f'<symbol id="ico-{k}" viewBox="0 0 24 24">{v}</symbol>' for k, v in ICONS.items())
    + "</svg>"
)


def ico(name: str, small: bool = False) -> str:
    size = " al-icona--piccola" if small else ""
    return f'<svg class="al-icona{size}" aria-hidden="true"><use href="#ico-{name}"></use></svg>'


ICON_SET = (
    '<span class="al-riga al-a-capo al-spazio-4">'
    + "".join(
        f'<span class="al-colonna al-colonna--al-centro al-spazio-1">{ico(k)}'
        f'<span class="al-testo al-testo--nota al-testo--tenue">{k}</span></span>'
        for k in ICONS
    )
    + "</span>"
)
FILTERS = ("--filtro-3", "--filtro-0", "--filtro-1", "--filtro-5", "--filtro-6", "--filtro-4")
PIECES = "".join(
    f'<span class="al-barra__pieno" style="flex: {n}; background: var({c})"></span>'
    for n, c in zip((1, 4, 2, 1, 1, 1), FILTERS, strict=True)
)
HOURS = "".join(
    f'<span class="al-barrette__ora{t}" style="height: {h}%"></span>'
    for t, h in (
        ("", 100),
        ("", 100),
        (" al-barrette__ora--buona", 30),
        (" al-barrette__ora--buona", 20),
        (" al-barrette__ora--incerta", 55),
        (" al-barrette__ora--non-adatta", 90),
        (" al-barrette__ora--vuota", 100),
        ("", 100),
    )
)
STEPS = (
    '<ol class="al-passi">'
    '<li class="al-passi__passo"><span class="al-segno al-segno--buona">\u2713</span>'
    '<span class="al-testo al-testo--testo">Fatto</span></li>'
    '<li class="al-passi__passo" aria-current="step"><span class="al-segno al-segno--neutra '
    'al-segno--anello">2</span><span class="al-testo al-testo--testo al-testo--forte">Ora</span>'
    '</li><li class="al-passi__passo"><span class="al-segno al-segno--avviso">!</span>'
    '<span class="al-testo al-testo--testo">Fermo</span></li>'
    '<li class="al-passi__passo"><span class="al-segno al-segno--neutra">4</span>'
    '<span class="al-testo al-testo--testo al-testo--tenue">Dopo</span></li></ol>'
)
COUNTER = (
    '<span class="al-contatore"><button type="button" class="al-bottone al-bottone--tenue '
    f'al-bottone--icona" aria-label="Meno">{ico("meno")}</button>'
    '<b class="al-contatore__valore">2</b><button type="button" class="al-bottone '
    f'al-bottone--tenue al-bottone--icona" aria-label="Pi\u00f9">{ico("piu")}</button></span>'
)
FAMILIES: tuple[Family, ...] = (
    Family(
        "pulsanti",
        "Pulsanti",
        "al-bottone",
        '<button type="button" class="{cls}">{txt}</button>',
        "Salva",
        (
            V(("pieno",), "Principale", "una per riquadro"),
            V(("contorno",), "Secondaria"),
            V(("tenue",), "Terza", "fondo tenue pieno"),
            V(("testo",), "Come un collegamento"),
            V(("pericolo",), "Cancella o toglie"),
            V(("cielo", "pieno"), "Sul cielo disegnato", on_image=True),
            V((), "Senza variante", "oggi trasparente come il collegamento", ("testo",)),
            V(("copia",), "Sopra un'immagine", "uguale a Terza (Marco)", ("tenue",), on_image=True),
            V(("rovescio",), "Rovescio", SURFACE, ("tenue",)),
            V(("tessera",), "Tessera", "rara nelle tavole", ("tenue",), on_image=True),
        ),
        # icona, riga, mosaico: shape and size, the look is the kind's (Marco 14/12)
        frozenset({"blocco", "a-sinistra", "a-filo", "in-riga", "icona", "riga", "mosaico"}),
    ),
    Family(
        "pillole",
        "Pillole",
        "al-pillola",
        '<span class="{cls}">{txt}</span>',
        "Adatta",
        (
            V(("buona",), "Buona"),
            V(("incerta",), "Incerta"),
            V(("non-adatta",), "Non adatta"),
            V(("neutra",), "Neutra", "anche il dato che manca"),
            V(("mancante",), "Manca il dato", "uguale a Neutra", ("neutra",)),
            V(("scelta",), "Scelta attiva"),
            V(("contorno",), "Contorno"),
            V(("piccola",), "Piccola", "misura sola, si somma al tono"),
            V(("spenta",), "Spenta", "testo tenue senza fondo", ("neutra",)),
            V(("avviso",), "Avviso", "stesso giallo di Incerta", ("incerta",)),
            V(("contorno-accento",), "Contorno accento", "rara: 1", ("contorno",)),
            V(("minima",), "Minima", "uguale a Micro", ("piccola",)),
            V(("micro",), "Micro", "un passo sotto Piccola", ("piccola",)),
            V(("su-carta",), "Su carta", SURFACE, ()),
        ),
        frozenset({"acapo"}),
    ),
    Family(
        "segni",
        "Segni",
        "al-segno",
        '<span class="{cls}">{txt}</span>',
        "?",
        (
            V(("buona",), "Buono"),
            V(("avviso",), "Avviso"),
            V(("non-adatta",), "Non adatto"),
            V(("neutra",), "Neutro", "anche il dato che manca"),
            V(("mancante",), "Manca il dato", "uguale a Neutro", ("neutra",)),
            V(("spenta",), "Spento", into=("neutra",)),
            V(("carta-2",), "Su carta tenue", SURFACE, ()),
            V(("neutra", "anello"), "Con anello", "proposta: il passo in corso, anello accento"),
        ),
    ),
    Family(
        "testi",
        "Testi",
        "al-testo",
        '<span class="{cls}">{txt}</span>',
        "M 31 \u00b7 12,4 h",
        (
            V(("nota",), "Nota", "12 px"),
            V(("piccolo",), "Piccolo", "13 px"),
            V(("testo",), "Testo", "14 px"),
            V(("medio",), "Medio", "16 px"),
            V(("grande",), "Grande", "18 px"),
            V(("titolo",), "Titolo", "22 px"),
            V(("titolo-grande",), "Titolo grande", "28 px"),
            V(("numero",), "Numero", "34 px"),
            V(("numero-enorme",), "Numero enorme", "64 px"),
            V(("forte",), "Forte", "peso, si somma alla misura"),
            V(("leggero",), "Leggero", "peso dei numeri grandi"),
            V(("tenue",), "Tenue", "colore, si somma"),
            V(("su-cielo",), "Sul cielo", on_image=True),
            V(("su-cielo-tenue",), "Sul cielo, tenue", on_image=True),
            V(("micro",), "Micro", "stessa misura di Nota", ("nota",)),
            V(("numero-grande",), "Numero grande", "64 px leggero", ("numero-enorme",)),
            V(("normale",), "Normale", "e' il peso di partenza", ()),
            V(("pieno",), "Pieno", "nessun aspetto nel set base", ()),
        ),
        frozenset({"compatto", "una-riga", "di-fila", "a-destra"}),
    ),
    Family(
        "scelte",
        "Scelte",
        "al-scelta",
        SCELTA,
        "Notte",
        (
            V(("segmentato",), "Segmentata", "2-5 voci, una scelta"),
            V(("linguette",), "Linguette", "sezioni di una pagina"),
            V(("pillole",), "Pillole", "filtri, piu' scelte"),
            V(("spunta",), "Spunta", "elenco con spunte"),
            V(("sottili",), "Sottili", "linguette a riga sottile", ("linguette",)),
            V(("icone",), "Icone", "segmentata con icone", ("segmentato",)),
            V(("risposta",), "Risposta", "uguale a Spunta", ("spunta",)),
            V(("piccola",), "Piccola", "una misura sola", ()),
            V(("fondo-carta-2",), "Fondo tenue", SURFACE, ()),
            V(("fondo-vuoto",), "Fondo vuoto", SURFACE, ()),
            V(("su-protagonista",), "Sul protagonista", SURFACE, ()),
        ),
        frozenset({"colonna", "scorre", "riempie"}),
    ),
    Family(
        "campi",
        "Campi di testo",
        "al-campo",
        '<input class="{cls}" value="{txt}">',
        "M 31",
        (
            V((), "Campo"),
            V(("numero",), "Numero", "cifre allineate a destra"),
            V(("tondo",), "Tondo", "la ricerca", ()),
            V(("vuoto",), "Senza fondo", SURFACE, ()),
        ),
        frozenset({"piena", "stretto"}),
    ),
    Family(
        "tendine",
        "Tendine",
        "al-tendina",
        '<select class="{cls}"><option>{txt}</option></select>',
        "Per data",
        (
            V(("freccia",), "Tendina", "freccia disegnata, uguale ovunque"),
            V((), "Freccia del sistema", "cambia con browser e sistema", ("freccia",)),
            V(("tondo",), "Tonda", into=("freccia",)),
            V(("vuoto",), "Senza fondo", SURFACE, ()),
        ),
        frozenset({"piena"}),
    ),
    Family(
        "contenitori",
        "Carte",
        "al-c-carta__blocco-1",
        "",
        "",
        (
            V(
                (),
                "Carta",
                "un margine e uno spazio soli: oggi 20 margini e 9 spazi",
                markup=CARD.format(attr=""),
            ),
            V(
                ("protagonista",),
                "Protagonista",
                "oggi stesso fondo della Carta in tutti e due i modi",
                (),
                markup=CARD.format(attr=' data-tono="protagonista"'),
            ),
            V(
                ("impostazioni",),
                "Carta delle Impostazioni",
                "al-imp-carta",
                (),
                markup=CARD.replace("al-c-carta__blocco-1", "al-imp-carta").format(attr=""),
            ),
        ),
    ),
    Family(
        "carte",
        "Pannelli",
        "al-pannello",
        '<div class="{cls}">' + INSIDE + "</div>",
        "",
        (
            V((), "Pannello", "sopra la pagina, con ombra e bordo"),
            V(("in-colonna",), "Appoggiato", "dentro una colonna, senza ombra"),
            V(("sopra",), "Sopra, senza bordo", "ombra piu' forte", ()),
        ),
    ),
    Family(
        "carte",
        "Riquadri sul grafico",
        "al-riquadro",
        '<div class="{cls}" style="position: static">'
        "<span>Altezza</span><b>42 gradi</b><span>Luna</span><b>18%</b></div>",
        "",
        (V((), "Riquadro", "il valore sotto il puntatore"),),
        frozenset({"lista"}),
    ),
    Family(
        "carte",
        "Tessere",
        "al-tessera",
        '<a class="{cls}"><span class="al-tessera__nome">Seeing</span>'
        '<span class="al-tessera__valore">2,1 sec</span>'
        '<span class="al-tessera__sotto">buono</span></a>',
        "",
        (
            V((), "Tessera", "una misura"),
            V(("piccola",), "Piccola", "misura sola, si somma"),
            V(("prima",), "Accesa", "la prima del confronto"),
            V(("seconda",), "Tratteggiata", "la seconda del confronto"),
            V(("riga",), "In riga", "proposta: le parti in riga"),
            V(("a-sinistra",), "A sinistra", "proposta: in colonna, allineata a sinistra"),
            V(("scelta",), "Scelta", "proposta: pieno nel colore dell'accento = scelto"),
            V(("buona",), "Buona", "proposta: colori della Pillola"),
            V(("incerta",), "Incerta", "proposta: colori della Pillola"),
            V(("non-adatta",), "Non adatta", "proposta: colori della Pillola"),
        ),
        frozenset({"fissa"}),
    ),
    Family(
        "tessere",
        "Griglia di tessere",
        "al-tessere",
        '<div class="{cls}">'
        + '<a class="al-tessera al-tessera--piccola"><span class="al-tessera__nome">FWHM</span>'
        '<span class="al-tessera__valore">3,1</span></a>' * 4 + "</div>",
        "",
        (V((), "Griglia", "proposta: quattro colonne, 8 px fra le tessere"),),
    ),
    Family(
        "barre",
        "Barre",
        "al-barra",
        '<span class="{cls}" style="width: 240px"><span class="al-barra__pieno" '
        'style="width: 62%"></span></span>',
        "",
        (
            V((), "Barra", "4 px"),
            V(("spessa",), "Spessa", "proposta: 8 px (oggi esce 4)"),
            V(
                ("spessa", "a-pezzi"),
                "Spessa a pezzi",
                "proposta: un pezzo per filtro",
                markup='<span class="{cls}" style="width: 240px">' + PIECES + "</span>",
            ),
        ),
    ),
    Family(
        "barrette",
        "Barrette delle ore",
        "al-barrette",
        '<span class="{cls}" style="width: 120px">' + HOURS + "</span>",
        "",
        (V((), "Barrette", "proposta: una per ora; tono e altezza dai dati"),),
    ),
    Family(
        "passi",
        "Passi",
        "al-passi",
        STEPS,
        "",
        (V((), "Passi", "proposta: fatto, ora, fermo, dopo"),),
    ),
    Family(
        "icone",
        "Icone",
        "al-icona",
        ICON_SET,
        "",
        (
            V((), "Icona", "proposta: 16 px, un tratto solo"),
            V(
                ("piccola",),
                "Piccola",
                "12 px",
                markup=ICON_SET.replace("al-icona", "al-icona al-icona--piccola"),
            ),
        ),
    ),
    Family(
        "in-corso",
        "In corso",
        "al-in-corso",
        '<span class="al-riga al-spazio-3 al-testo al-testo--testo"><span class="{cls}" '
        'aria-hidden="true"></span>conteggio in corso</span>',
        "",
        (
            V((), "Rotella", "proposta: aspetta senza durata"),
            V(("punto",), "Punto", "proposta: dato che arriva in diretta"),
        ),
    ),
    Family(
        "contatori",
        "Contatore",
        "al-contatore",
        COUNTER,
        "",
        (V((), "Contatore", "meno, valore, piu'"),),
    ),
    Family(
        "titoli",
        "Titolo della pagina",
        "al-titolo-pagina",
        '<h1 class="{cls}">Statistiche</h1>',
        "",
        (V((), "Titolo della pagina", "34 px"),),
    ),
    Family(
        "interruttori",
        "Interruttori",
        "al-interruttore",
        '<button type="button" class="{cls}" role="switch" aria-checked="true">'
        '<span class="al-interruttore__binario" aria-hidden="true">'
        '<span class="al-interruttore__pomello"></span></span>'
        '<span class="al-interruttore__nome">Orbite</span></button>',
        "",
        (V((), "Interruttore"),),
    ),
)
LOOK_LIMIT = 12


def family(key: str) -> Family:
    return next(f for f in FAMILIES if f.key == key)


def modifiers(classes: str, block: str) -> tuple[str, ...]:
    head = block + "--"
    return tuple(sorted(c[len(head) :] for c in classes.split() if c.startswith(head)))


def target(fam: Family, classes: str) -> tuple[str, ...] | None:
    """The kept variant a class set becomes; None for a control without the piece's class."""
    if fam.block not in classes.split():
        return None
    fused = {v.mods[0]: v.into for v in fam.variants if v.into is not None and len(v.mods) == 1}
    out: set[str] = set()
    for mod in modifiers(classes, fam.block):
        if mod in fam.layout:
            continue
        out.update(fused.get(mod, (mod,)))
    bare = next((v.into for v in fam.variants if not v.mods and v.into), ())
    return tuple(sorted(out)) if out else bare


def _classes(fam: Family, mods: tuple[str, ...]) -> str:
    return " ".join([fam.block, *(f"{fam.block}--{m}" for m in mods)])


def _uses(fam: Family, looks: list[dict]) -> Counter[tuple[str, ...]]:
    """Elements wearing each variant: all its modifiers; the bare variant, none but layout."""
    found: Counter[tuple[str, ...]] = Counter()
    for look in looks:
        if look["family"] != fam.key:
            continue
        for classes, n in look["classes"].items():
            if fam.block not in classes.split():
                continue
            worn = set(modifiers(classes, fam.block)) - fam.layout
            for v in fam.variants:
                if set(v.mods) <= worn and (v.mods or not worn):
                    found[v.mods] += n
    return found


def _bare(fam: Family, looks: list[dict]) -> str:
    bare: Counter[str] = Counter()
    for look in looks:
        if look["family"] == fam.key:
            for classes, n in look["classes"].items():
                if classes.startswith("("):
                    bare[classes] += n
    if not bare:
        return ""
    listed = ", ".join(f"{n} {html.escape(c)}" for c, n in bare.most_common())
    said = f"Senza la classe del pezzo: {listed}. Diventano pezzi nel cambio."
    return f'<p class="cat-nota">{said}</p>'


def _cell(fam: Family, v: Variant, mode: str) -> str:
    sample = v.markup or fam.sample
    live = sample.format(cls=_classes(fam, v.mods), txt=html.escape(v.text or fam.text))
    ground = " cat-immagine" if v.on_image else ""
    return f'<td class="cat-campione{ground}" data-modo="{mode}" data-accento="ambra">{live}</td>'


def _row(fam: Family, v: Variant, uses: Counter[tuple[str, ...]]) -> str:
    n = f"{uses.get(v.mods, 0)} elementi" if uses else "non contate"
    # into () lands on the kept bare variant, when the family has one
    name = next((x.label for x in fam.variants if x.mods == v.into and x.into is None), "")
    if v.into is None:
        verdict = '<b class="cat-tieni">tieni</b>'
    elif name:
        verdict = f'<b class="cat-diventa">diventa {html.escape(name)}</b>'
    else:
        verdict = '<b class="cat-diventa">si toglie</b>'
    note = f'<span class="cat-nota">{html.escape(v.note)}</span>' if v.note else ""
    mods = html.escape(" ".join(f"--{m}" for m in v.mods) or "(nessuna)")
    return (
        f"<tr><th>{html.escape(v.label)}<code>{mods}</code>{note}</th>"
        f"{_cell(fam, v, 'scuro')}{_cell(fam, v, 'chiaro')}"
        f'<td>{verdict}</td><td class="cat-num">{n}</td></tr>'
    )


def _section(fam: Family, looks: list[dict]) -> str:
    uses = _uses(fam, looks)
    kept = sum(v.into is None for v in fam.variants)
    aspects = sum(
        1
        for look in looks
        if look["family"] == fam.key
        and any(c.startswith(("(", fam.block)) for c in look["classes"])
    )
    rows = "".join(_row(fam, v, uses) for v in fam.variants)
    layout = ", ".join(f"--{m}" for m in sorted(fam.layout))
    lay = f'<p class="cat-nota">Impaginazione, non aspetto: {layout}.</p>' if layout else ""
    if not uses:
        lay += (
            '<p class="cat-nota">Non contate: l\'inventario del browser non vede la classe '
            "che porta la variante (sta sul contenitore o in un componente).</p>"
        )
    return (
        f'<section><h2>{fam.title} <span class="cat-nota">oggi {aspects or "non contati"} aspetti, '
        f"proposta {kept} varianti</span></h2><table>"
        "<tr><th></th><th>Scuro</th><th>Chiaro</th><th>Proposta</th><th>Sulle tavole</th></tr>"
        f"{rows}</table>{lay}{_bare(fam, looks)}</section>"
    )


STYLE = """
body { margin: 0; padding: 32px; background: #3a3a3e; color: #f4f4f6;
  font: 14px 'Outfit', sans-serif; }
h1 { font-size: 28px; margin: 0 0 8px; } h2 { font-size: 20px; margin: 40px 0 12px; }
table { border-collapse: collapse; width: 100%; max-width: 1280px; }
th, td { text-align: left; vertical-align: middle; padding: 8px 12px;
  border-top: 1px solid #55555c; }
th code { display: block; color: #c4c4cc; font-size: 12px; }
.cat-campione { padding: 16px; width: 300px; }
/* proposed variants, not yet in the sheet */
.al-tessera--riga { flex-direction: row; align-items: center;
  justify-content: flex-start; text-align: left; gap: var(--s-4); }
.al-separato { padding-top: var(--s-4); }
.al-separato--riga { padding-top: 0; }
.al-c-carta__blocco-1 { display: flex; flex-direction: column; gap: var(--s-5);
  padding: var(--s-6) 28px; }
.al-testo, .al-titolo-pagina, .al-riga-elenco { margin: 0; }
.al-elenco { margin: 0; padding: 0; list-style: none; }
.al-tessera--a-sinistra { align-items: stretch; text-align: left; gap: var(--s-3); }
.al-tessera--scelta { background: var(--scelta); color: var(--scelta-testo); }
.al-tessera--scelta .al-testo--tenue, .al-tessera--scelta .al-tessera__nome,
.al-tessera--scelta .al-tessera__sotto { color: inherit; opacity: .72; }
.al-tessera--buona { background: var(--buono-fondo); color: var(--buono-testo); }
.al-tessera--incerta { background: var(--incerto-fondo); color: var(--incerto-testo); }
.al-tessera--non-adatta { background: var(--non-adatto-fondo); color: var(--non-adatto-testo); }
.al-tessere { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: var(--s-3); }
.al-segno--neutra { box-shadow: inset 0 0 0 1.5px var(--linea); }
.al-segno--anello { box-shadow: inset 0 0 0 1.5px var(--accento); }
.al-barra--spessa { height: var(--s-3); }
.al-barra--a-pezzi { display: flex; gap: 2px; overflow: hidden; }
.al-barra--a-pezzi .al-barra__pieno { border-radius: 0; }
.al-barrette { display: flex; align-items: flex-end; gap: 2px; height: var(--s-6); }
.al-barrette__ora { flex: none; width: 6px; border-radius: 2px;
  background: var(--barretta-spenta); }
.al-barrette__ora--buona { background: var(--buono-testo); }
.al-barrette__ora--incerta { background: var(--incerto-testo); }
.al-barrette__ora--non-adatta { background: var(--non-adatto-testo); }
.al-barrette__ora--vuota { background: var(--traccia); }
.al-tessera--scelta .al-barrette__ora:not([class*="--"]) {
  background: color-mix(in srgb, var(--nero) 25%, transparent); }
.al-icona { width: 16px; height: 16px; flex: none; fill: none; stroke: currentColor;
  stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }
.al-icona--piccola { width: 12px; height: 12px; }
.al-in-corso { flex: none; width: 14px; height: 14px; border-radius: 50%;
  border: 2px solid currentColor; border-bottom-color: transparent;
  animation: alSpin 1s linear infinite; }
.al-in-corso--punto { width: var(--s-3); height: var(--s-3); border: 0;
  background: var(--accento); animation: skPulse 1.4s ease-in-out infinite; }
.al-passi { margin: 0; padding: 0; list-style: none; display: flex;
  flex-direction: column; gap: var(--s-3); }
.al-passi__passo { display: flex; align-items: center; gap: var(--s-4); }
.al-anello { background: var(--anello-background, conic-gradient(var(--anello) 0
  calc(var(--anello-parte) * 1%), var(--traccia) 0)); }
.al-anello--piccolo { width: 42px; height: 42px; --anello-spessore: 5px; }
.al-anello--grande { width: 150px; height: 150px; --anello-spessore: 21px; }
.cat-terreno { background: var(--telaio); padding: 16px; }
.cat-velo { background: var(--nero-50); padding: 32px; }
/* timeline line breaks around each mark */
.al-eventi__asse .al-segno, .al-eventi__segno { position: relative; z-index: 1; }
.al-eventi__asse .al-segno, .al-eventi__segno[data-tipo="punto"] {
  box-shadow: 0 0 0 4px var(--carta); }
.al-eventi__segno[data-tipo="anello"] {
  box-shadow: inset 0 0 0 1.5px var(--tenue), 0 0 0 4px var(--carta); }
.cat-campione[data-modo] { background: var(--carta); color: var(--testo); }
.cat-campione.cat-immagine { background: var(--cielo-fondo); }
.cat-nota { display: block; color: #c4c4cc; font-size: 12px; font-weight: 400; }
.cat-ritaglio { background: #1b1b1f; padding: 8px; }
.cat-ritaglio img { display: block; max-width: 480px; max-height: 160px; }
.cat-tieni { color: #8fe3b0; } .cat-diventa { color: #ff9d8f; } .cat-num { color: #c4c4cc; }
.cat-dubbio { color: #f5d76e; }
"""


EXTRACTED = OUT.parent / "estratti.json"


def _samples(r: dict) -> str:
    # Wide piece: dark over light in one cell spanning both columns.
    tag = "div" if r.get("largo") else "td"
    cells = "".join(
        f'<{tag} class="cat-campione" data-modo="{m}" data-accento="ambra">'
        f'<div style="width: {r["w"]}px">{r.get("nuovo", r[m])}</div></{tag}>'
        for m in ("scuro", "chiaro")
    )
    return "<td></td><td></td>" if tag == "div" else cells


def _wide(r: dict) -> str:
    # Wide piece gets its own full row under the verdict row.
    if not r.get("largo"):
        return ""
    cells = "".join(
        f'<div class="cat-campione" data-modo="{m}" data-accento="ambra" '
        'style="display: block; width: auto">'
        f'<div style="width: {r["w"]}px">{r.get("nuovo", r[m])}</div></div>'
        for m in ("scuro", "chiaro")
    )
    return f'<tr><td colspan="5">{cells}</td></tr>'


def _count(r: dict) -> str:
    n = r["n"]
    return f"{n} elementi" if isinstance(n, int) else html.escape(str(n))


def _inside(r: dict) -> str:
    """Catalogue pieces the piece carries, text left out: it is everywhere."""
    if "dentro" not in r:
        return ""
    return f'<span class="cat-nota">dentro: {html.escape(r["dentro"])}</span>'


def _extracted() -> str:
    """Pieces taken from the boards one at a time, their rendered HTML in dark and light."""
    if not EXTRACTED.exists():
        return ""
    out = []
    for item in json.loads(EXTRACTED.read_text(encoding="utf-8")):
        rows = "".join(
            f"<tr><th>{html.escape(r['label'])}</th>"
            + _samples(r)
            + f'<td>{r["verdict"]}{_inside(r)}</td><td class="cat-num">{_count(r)}</td></tr>'
            + _wide(r)
            for r in item["rows"]
        )
        changes = "".join(f"<li>{c}</li>" for c in item.get("cambi", []))
        if changes:
            item = {**item, "note": item["note"] + f'</p><ul class="cat-nota">{changes}</ul><p>'}
        out.append(
            f"<section><h2>{html.escape(item['title'])}</h2>"
            f'<p class="cat-nota">{item["note"]}</p><table>'
            "<tr><th></th><th>Scuro</th><th>Chiaro</th><th>Proposta</th><th>Sulla tavola</th></tr>"
            f"{rows}</table></section>"
        )
    return "".join(out)


def page(looks: list[dict], crops: ca.Crops | None = None) -> str:
    body = "".join(_section(f, looks) for f in FAMILIES)
    if crops is not None:
        body += _extracted()
    return (
        '<!DOCTYPE html>\n<html lang="it"><head><meta charset="utf-8"><title>Catalogo dei pezzi'
        f'</title><link rel="stylesheet" href="{FONTS}"><link rel="stylesheet" href="{SHEET}">'
        f"<style>{STYLE}</style></head><body>{SPRITE}<h1>Catalogo dei pezzi</h1>"
        '<p class="cat-nota">Ogni pezzo disegnato dal solo foglio, senza ritocchi di pagina. '
        "Togli cio' che non vuoi: nel cambio ogni controllo delle tavole diventa una variante "
        f"tenuta.</p>{body}</body></html>\n"
    )


def main(argv: list[str]) -> int:
    source = Path(argv[0]) if argv else None
    looks = json.loads(source.read_text(encoding="utf-8")) if source else []
    OUT.parent.mkdir(parents=True, exist_ok=True)
    crops = ca.Crops(source.parent if source else None, OUT.parent / "ritagli")
    shutil.rmtree(crops.dest, ignore_errors=True)
    OUT.write_text(page(looks, crops), encoding="utf-8")
    print(OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
