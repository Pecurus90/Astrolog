"""Le classi della veste e il foglio della consegna: chi le scrive, e che sia quello.

Vincoli non ovvi:

* **L'impronta e' un gesto, non una prova**: chi cambia il foglio puo' cambiare anche l'impronta.
  Serve a questo: renderlo un gesto **visibile nel diff**, perche' il CSS si porta alla lettera e
  una correzione fatta qui la cancellerebbe la consegna dopo (ADR 0012).
* **Una classe sbagliata non rompe niente**: non si applica, e la pagina resta nuda in quel punto
  senza che nessun test cada. Per questo la si cerca a mano di macchina.
"""

import hashlib
import os
import re

from controlli_contrasto import below

STILI = ("frontend", "src", "stili")

# L'impronta della consegna portata alla lettera. Si cambia SOLO riportando una consegna nuova
# dal progetto Claude Design, o per un difetto della tavola corretto e scritto in
# handoff/differenze-dalle-tavole.md (20/12: --accento-50 a 3:1, WCAG 1.4.11, e i due "col testo"
# di chiaro/originale; 21/12: i livelli posizionati del Piano della notte, che la tavola mette in
# linea e il foglio non portava; 26/12: il report della Ricerca sulla carta, che la tavola non
# stampa; 27/12: gli oggetti sopra la foto del cielo, che la tavola non ha; 28/12: il
# colore delle scoperte recenti fra quegli oggetti); mai per far passare una modifica
# qualsiasi. Resta una **mappa**: quanti fogli lo decide la consegna.
CONSEGNA = "consegna/astrolog.css"
VECCHIO = "vecchio/consegna.css"  # the phone's until step 48 (Marco 20/12)
IMPRONTE = {
    CONSEGNA: "e87342235be6c14264c94194814273d9a2e89fbc8e40d354f8ddf79cd3b36ccc",
    "consegna/caratteri.css": "edf0e4ef85f0a477a69bb683f68ef01d1264a2176724602ee40e353290c4ba5d",
}


# I fondi su cui l'app scrive: tutte le superfici, non solo quella dove un colore si e' visto la
# prima volta.
def _sorgenti(root):
    """I file dove una classe puo' essere scritta: il codice della pagina **e la pagina**
    (`frontend/index.html`: in jsdom il body e' un altro, e nessuna prova del frontend lo vede)."""
    yield os.path.join(root, "frontend", "index.html")
    for cartella, _, files in os.walk(os.path.join(root, "frontend", "src")):
        if "stili" in cartella:
            continue
        for nome in sorted(files):
            if nome.endswith((".tsx", ".ts")):
                yield os.path.join(cartella, nome)


# I mattoni che un ruolo lo scrivono **di mestiere**, e che portano gia' il segno non cromatico
# che il foglio da' loro, come `Avviso` (spunta e `!`). Non e' una allowlist di comodo -- ci entra
# un mattone, e per la stessa ragione per cui la regola esiste: il segno c'e'.
MATTONI_CHE_PARLANO = {
    # the v58 bricks: Avviso with its sign, Scheletro saying "Caricamento" to who listens
    "frontend/src/componenti/Avviso.tsx",
    "frontend/src/componenti/Scheletro.tsx",
    # v82 Modulo: its refusal row carries the board's "!" round (al-c-modulo__tondo-3)
    "frontend/src/componenti/Modulo.tsx",
    # the outcome of Apply in To confirm: board v82 draws it as its own block, not an Avviso
    "frontend/src/ConfermareGuscio.tsx",
    # unreadable horizon file: board v139 (Impostazioni 56) draws its own al-imp__riga-7 alert row
    "frontend/src/ImpostazioniSitiBordi.tsx",
    # point removed: board v139 (Impostazioni 99) draws its status line with Annulla, no sign
    "frontend/src/ImpostazioniSitiOrizzonte.tsx",
    # folder over listed ones: board v139 (Primo avvio) draws al-avvio__sovra with its "!" Pillola
    "frontend/src/WizardFolders.tsx",
    # list waiting line: board v139 (Planner Cielo senza carta 27) draws its al-in-corso status
    "frontend/src/CieloLista.tsx",
    # note on the field: board v139 (Planner 134) draws al-plan__strato-32 status, no sign
    "frontend/src/PlannerInquadra.tsx",
    # save toast: board v139 (Planner 223) draws al-plan__strato-47 status with Annulla
    "frontend/src/PlannerInquadraSalva.tsx",
    # map that stays DSS2: board v139 (Planner 165) draws al-plan__strato-39 in words, no sign
    "frontend/src/CieloFotografato.tsx",
    # why no image: board v139 (Planner 168) writes it as a line of the Schema card, no sign
    "frontend/src/PlannerInquadraComandi.tsx",
    # frames to rework: board v139 (Attrezzatura) draws al-attr__riga-3 status with its rework round
    "frontend/src/Attrezzatura.tsx",
    # goal reached: board v139 (Progetti 52) draws al-prog__riga-11 status with its check round
    "frontend/src/ProgettiScheda.tsx",
    # load more failed: board v139 (Notti) draws its own alert row with the "!" Pillola
    "frontend/src/NottiCarte.tsx",
    # the dome: board v139 (Planner 23, 52, 98) draws its own status over the sky
    "frontend/src/Cupola.tsx",
    "frontend/src/CupolaCielo.tsx",
    "frontend/src/CupolaComandi.tsx",
    # the body: board v139 (PlannerSolare2 18-19) draws crater name and field note in words, no sign
    "frontend/src/PlannerSolareScena.tsx",
}


def avvisi_a_mano(root):
    """Gli avvisi scritti senza passare da `Avviso`.

    E' la stessa regola delle classi, su un'altra cosa: il mattone c'e', e chi non lo usa perde
    cio' che il mattone porta -- qui il **segno non cromatico** (spunta o punto esclamativo),
    senza il quale l'esito e' detto dal colore soltanto e chi non distingue verde e rosso non lo
    legge (WCAG 2.2, 1.4.1). Dodici volte in nove file, mentre la regola era scritta in prosa.

    Si cercano i **due ruoli che `Avviso` sa fare**, `alert` e `status`, e non ogni `role`: la
    barra ne ha uno, una sezione un altro, e una guardia che gridasse su quelli verrebbe spenta.

    Ma un ruolo **scritto in un modo che non so leggere** si dice, invece di tacere: `Avviso`
    stesso scrive `role={ruolo}`, quindi chi lo ricopia parte da li'. Un `role={...}` da cui non
    esce nessun ruolo scritto e' una colpa col suo nome.

    **Dove non arriva**: un ruolo passato per attributi sparsi (`{...{role: "alert"}}`) o composto
    a pezzi da una variabile. Dichiararlo e' meglio che lasciar credere che sia stato guardato."""
    fuori = []
    for percorso in _sorgenti(root):
        detto = os.path.relpath(percorso, root).replace("\\", "/")
        if detto in MATTONI_CHE_PARLANO or not os.path.isfile(percorso):
            continue
        with open(percorso, encoding="utf-8") as h:
            testo = h.read()
        # whole attribute name: parole=, data-role= are not roles
        detti = re.findall(r"""(?<![\w-])role\s*=\s*["'](\w+)["']""", testo)
        graffe = re.findall(r"(?<![\w-])role\s*=\s*\{([^}]*)\}", testo)
        detti += [r for pezzo in graffe for r in re.findall(r"""["'](\w+)["']""", pezzo)]
        if {"alert", "status"} & set(detti):
            fuori.append(f"{detto}: un avviso a mano (usa Avviso)")
            continue
        for pezzo in graffe:
            if not re.search(r"""["']\w+["']""", pezzo):
                fuori.append(f"{detto}: un ruolo che non so leggere (role={{{pezzo.strip()}}})")
    return sorted(fuori)


def tutti(root: str) -> list[tuple[str, list[str]]]:
    """I controlli della veste, gia' col loro titolo: `[(cosa si guarda, cio' che non va)]`.

    L'elenco sta qui e non nel cancello perche' e' un fatto di questo modulo -- chi aggiunge un
    controllo lo aggiunge dove lo scrive, e il cancello resta un ciclo di due righe."""
    return [
        ("contrasto dei colori della consegna (WCAG 1.4.3 e 1.4.11)", below(root)),
        ("classi al-* che i fogli non hanno", classi_al_inventate(root)),
        ("avvisi scritti senza il mattone Avviso", avvisi_a_mano(root)),
        ("fogli della consegna toccati a mano", fogli_cambiati(root)),
    ]


def classi_usate(root: str, prefisso: str = "al-") -> tuple[set[str], list[str]]:
    """Le classi `al-*` scritte nel codice, e i posti dove non si riesce a leggerle.

    Si leggono le classi **scritte per esteso**, anche dentro le graffe (`className={... "al-x"}`),
    che e' come nascono gli stati di una riga. Dove da un `className={...}` non esce **nessuna**
    classe scritta -- una variabile, una funzione che la compone, un pezzo attaccato a un altro --
    si **dice**, e si dice anche se li' dentro la parola `al-` non compare affatto: e' proprio la
    forma in cui una classe sfugge (`className={classeRiga(stato)}`). Una guardia che tace dove non
    arriva e' peggio di una che non c'e', perche' sembra che abbia guardato."""
    usate: set[str] = set()
    illeggibili: list[str] = []
    for percorso in _sorgenti(root):
        if not os.path.isfile(percorso):
            continue
        with open(percorso, encoding="utf-8") as h:
            testo = h.read()
        detto = os.path.relpath(percorso, root).replace("\\", "/")
        del_file, non_lette = classi_del_file(testo, detto, prefisso)
        usate |= del_file
        illeggibili += non_lette
    return usate, illeggibili


def classi_del_file(testo: str, detto: str, prefisso: str) -> tuple[set[str], list[str]]:
    """The classes one source file writes, and where it writes one that cannot be read."""
    usate: set[str] = set()
    illeggibili: list[str] = []
    nelle_stringhe = re.compile(rf"""["']([^"'\n]*\b{prefisso}[a-z0-9_-]+[^"'\n]*)["']""")
    # ogni stringa con una classe: un mattone le tiene in una mappa, non nell'attributo.
    # Apici soltanto, mai i backtick: in una docstring `as-campo*` e' prosa, non una classe.
    for stringa in nelle_stringhe.findall(testo):
        usate |= {c for c in stringa.split() if c.startswith(prefisso)}
    for scritto in re.findall(r'class(?:Name)?="([^"]*)"', testo):
        usate |= {c for c in scritto.split() if c.startswith(prefisso)}
    for dentro_graffe in _fra_graffe(testo):
        parole = []
        for stringa in re.findall(r'["\'`]([^"\'`]*)["\'`]', dentro_graffe):
            parole += stringa.split()
        if not parole:
            illeggibili.append(
                f"{detto}: una classe che non so leggere ({dentro_graffe.strip()[:40]})"
            )
        usate |= {c for c in parole if c.startswith(prefisso)}
    return usate, illeggibili


def _classi_del_foglio(testo: str, prefisso: str) -> set[str]:
    """Classes the sheet really dresses: outside comments, plus the BEM blocks of its elements."""
    nel_foglio = set(
        re.findall(rf"\.({prefisso}[a-z0-9_-]+)", re.sub(r"/\*.*?\*/", "", testo, flags=re.S))
    )
    return nel_foglio | {c.split("__")[0] for c in nel_foglio if "__" in c}


def classi_al_inventate(root: str) -> list[str]:
    """The `al-*` classes written in the code that the sheets lack, and where one cannot be read.

    A typo leaves a class bare and no test falls. The scoped v58 copy dresses the phone until step
    48 (Marco 20/12), so its classes count too."""
    nel_foglio: set[str] = set()
    for foglio in (CONSEGNA, VECCHIO):
        percorso = os.path.join(root, *STILI, *foglio.split("/"))
        if foglio == VECCHIO and not os.path.isfile(percorso):
            continue
        if not os.path.isfile(percorso):
            return [f"{'/'.join((*STILI, foglio))}: non c'e', e allora non si e' guardato niente"]
        with open(percorso, encoding="utf-8") as h:
            nel_foglio |= _classi_del_foglio(h.read(), "al-")
    usate, illeggibili = classi_usate(root, "al-")
    return sorted(set(illeggibili) | (usate - nel_foglio))


def _fra_graffe(testo):
    """Il contenuto di ogni `className={...}`, **con le graffe bilanciate**.

    Una regex si ferma alla prima graffa chiusa, e su una classe composta -- `` `${VERSI[verso]}` ``
    -- taglia a meta' e fa dire alla guardia che non sa leggere cio' che invece e' li'. Un falso
    allarme costa quanto un silenzio: si smette di dare retta alla macchina."""
    for apre in re.finditer(r"class(?:Name)?=\{", testo):
        i, aperte = apre.end(), 1
        while i < len(testo) and aperte:
            aperte += {"{": 1, "}": -1}.get(testo[i], 0)
            i += 1
        yield testo[apre.end() : i - 1]


def fogli_cambiati(root):
    """I fogli della consegna che non sono piu' quelli consegnati -- o che non ci sono."""
    fuori = []
    for nome, impronta in IMPRONTE.items():
        percorso = os.path.join(root, *STILI, nome)
        detto = "/".join((*STILI, nome))
        if not os.path.isfile(percorso):
            fuori.append(detto)
            continue
        with open(percorso, "rb") as h:
            byte = h.read()
        if hashlib.sha256(byte).hexdigest() == impronta:
            continue
        # Il caso che altrimenti si presenta come "qualcuno ha toccato il foglio" senza che
        # nessuno l'abbia toccato: i fine riga riscritti al checkout. Sta chiuso in
        # `.gitattributes`, ma se quella riga sparisse il rosso direbbe la cosa sbagliata.
        raddrizzato = hashlib.sha256(byte.replace(b"\r\n", b"\n")).hexdigest()
        perche = " (sono i fine riga: guarda .gitattributes)" if raddrizzato == impronta else ""
        fuori.append(detto + perche)
    return fuori
