#!/usr/bin/env python3
"""Controllo delle pagine AstroLog sul design system.

Uso:  python3 controllo.py <cartella pagine> [pagina.dc.html ...]
Senza pagine controlla quelle dell'elenco PORTATE. Esce con 1 se trova errori.

ERRORE = da correggere prima di dire «fatto» o pubblicare.
VEDI   = da guardare a occhio (può essere giusto: colori che vengono dai dati).
"""
import re, sys, os, glob, json, subprocess, tempfile

# Pagine già portate sul design system (si aggiunge qui ogni pagina nuova).
PORTATE = [
    'Planner.dc.html', 'Archivio.dc.html', 'Archivio Ricerca.dc.html', 'Dashboard.dc.html', 'Crediti.dc.html', 'Attrezzatura.dc.html', 'componenti/Modulo.dc.html',
    'componenti/PlannerSolare2.dc.html', 'componenti/PlannerEventi2.dc.html', 'componenti/CieloLista.dc.html',
    'componenti/Filtri.dc.html', 'componenti/RigaElenco.dc.html', 'componenti/Pillola.dc.html',
    'componenti/Telaio.dc.html', 'componenti/Menu.dc.html', 'Progetti.dc.html', 'componenti/Avanzamento.dc.html', 'Impostazioni.dc.html', 'componenti/SezioneServizi.dc.html', 'Notti.dc.html', 'componenti/Riepilogo.dc.html', 'componenti/MisureFrame.dc.html', 'componenti/FinestraRiepilogo.dc.html', 'componenti/CalendarioNotti.dc.html', 'componenti/Ripresa.dc.html', 'componenti/Striscia.dc.html', 'componenti/BarraFiltri.dc.html', 'Statistiche.dc.html', 'Meteo.dc.html', 'componenti/CardMeteo.dc.html', 'Selezione dei frame.dc.html', 'Primo avvio.dc.html', 'Sistema.dc.html', 'Torre di controllo.dc.html', 'componenti/TesseraMisura.dc.html', 'componenti/Eventi.dc.html', 'componenti/Avviso.dc.html', 'componenti/PillolaScelta.dc.html', 'componenti/Carta.dc.html', 'componenti/Finestra.dc.html', 'componenti/Anello.dc.html', 'componenti/Luna.dc.html', 'componenti/Mesi.dc.html','componenti/Quartili.dc.html', 'componenti/RigaProgetto.dc.html', 'componenti/SceltaTema.dc.html', 'componenti/Cerca.dc.html', 'componenti/Scheletro.dc.html', 'Misure dei frame.dc.html', 'Planner Cielo senza carta.dc.html', 'Cerca.dc.html', 'Da confermare.dc.html', 'componenti/DaConfermare.dc.html',
]
# Testi vietati a schermo (markup e stringhe del codice, commenti esclusi).
VIETATI = [r'simulat\w*', r'come si usa', r'come si inquadra', r'ho capito', r'dati di prova', r'lorem']
# Classi che appartengono a un componente: fuori dal suo file sono un pezzo fatto a mano.
DEL_COMPONENTE = {'al-pillola': 'componenti/Pillola.dc.html', 'al-riga-elenco': 'componenti/RigaElenco.dc.html'}
# Proprietà di colore: in linea solo se il valore viene dai dati (VEDI).
COLORE = re.compile(r'^(background|background-color|color|border(-left|-right|-top|-bottom)?(-color)?|fill|stroke)$')
# Classi tenute anche se non usate (modificatori del design system pronti).
TENUTE = {'al-pannello--in-basso', 'al-barra--spessa', 'al-tendina--rovescio', 'al-riquadro--etichetta'}

# Le pagine sono in UTF-8 anche dove il sistema legge in un'altra codifica (Windows).
def leggi(p):
    with open(p, encoding='utf-8') as h: return h.read()

# Valori che la tavola riceve da un aiuto comune di componenti/pronto.js, non dal suo codice.
DAI_COMUNI = {'ALtelaio(': {'appSt'}}

R = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '.').replace(os.sep, '/') + '/'
pagine = [x for x in sys.argv[2:] if not x.startswith('--')] or PORTATE
css = leggi(R + 'astrolog.css')
definite = set(re.findall(r'\.(al-[a-z0-9_-]+)', re.sub(r'/\*[\s\S]*?\*/', '', css)))
err, vedi = [], []

def senza_commenti(js):
    js = re.sub(r'/\*[\s\S]*?\*/', '', js)
    return re.sub(r'(?m)(^|[^:\\\'"])//.*$', r'\1', js)

def stringhe(js):
    return [m.group(2) for m in re.finditer(r'([\'"`])((?:\\.|(?!\1)[^\\\n])*)\1', js)]

for f in pagine:
    if not os.path.exists(R + f): err.append((f, 'pagina non trovata')); continue
    t = leggi(R + f)
    mk = (re.search(r'<x-dc>([\s\S]*?)</x-dc>', t) or re.search(r'()$', t)).group(1)
    js = (re.search(r'data-dc-script[^>]*>([\s\S]*?)</script>', t) or re.search(r'()$', t)).group(1)
    jsc = senza_commenti(js)
    # 1b testi dal codice: le chiavi usate come font-size:{{ x }} prendono la scala (var(--t-…)), mai 'NNpx'
    for k in set(x.split('.')[-1] for x in re.findall(r'font-size:\{\{ ([\w.]+) \}\}', mk)):
        for m in re.finditer(r'(?<![\w.])' + k + r'\s*[:=]\s*[^,;}\n]{1,90}', jsc):
            if re.search(r"'\d+(?:\.\d+)?px'", m.group(0)): err.append((f, 'testo fuori scala nel codice: ' + m.group(0)[:60]))
    # 1 sintassi
    if js.strip():
        with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False, encoding='utf-8') as q: q.write(js)
        r = subprocess.run(['node', '--check', q.name], capture_output=True, text=True); os.unlink(q.name)
        if r.returncode: err.append((f, 'sintassi: ' + r.stderr.strip().splitlines()[-1][:120]))
    # 2 classi senza regola
    usate = set()
    for v in re.findall(r'class="([^"]*)"', mk) + re.findall(r'classe="([^"{]*)"', mk):
        usate |= {x for x in re.sub(r'\{\{[^}]*\}\}', '', v).split() if x.startswith('al-')}
    usate |= set(re.findall(r"['\" ](al-[a-z0-9_-]+)(?=['\" ])", jsc))
    for c in sorted(usate - definite):
        if not c.endswith(('-', '_')): err.append((f, 'classe senza regola: ' + c))
    # 3 style= : ogni dichiarazione senza {{ }} è fissa
    for s in re.findall(r'style="([^"]*)"', mk):
        for d in filter(None, (x.strip() for x in s.split(';'))):
            prop = d.split(':', 1)[0].strip()
            if '{{' not in d: err.append((f, 'style fisso: ' + d[:90]))
            elif COLORE.match(prop): vedi.append((f, 'colore in linea dai dati: ' + d[:90]))
    # 3b stili scritti nel codice (ce(..., { style: {...} })) con colori del tema
    for m in re.finditer(r'style: \{([^{}]*)\}', jsc):
        if re.search(r'\bt\.[a-zA-Z]+|#[0-9a-fA-F]{3,6}\b|var\(--', m.group(1)):
            vedi.append((f, 'stile nel codice con colori: ' + m.group(1)[:80]))
    # 4 pezzi fatti a mano
    for cl, comp in DEL_COMPONENTE.items():
        if f != comp and re.search(r'class="[^"]*\b' + cl + r'\b(?!-)', mk):
            err.append((f, cl + ' fatto a mano: usa ' + comp))
    # 5 testi vietati (markup senza commenti + stringhe del codice)
    vis = re.sub(r'<!--[\s\S]*?-->', '', mk) + '\n' + '\n'.join(stringhe(jsc))
    for p in VIETATI:
        for m in set(x.lower() for x in re.findall(p, vis, re.I)):
            err.append((f, 'testo vietato: «' + m + '»'))
    # 6 const mai usate
    for m in re.finditer(r'\bconst ([A-Za-z_$][\w$]*)\s*=', jsc):
        n = m.group(1)
        if len(re.findall(r'(?<![\w$]|(?<![.])\.)' + re.escape(n) + r'(?![\w$])', jsc)) == 1 and n not in mk:
            err.append((f, 'const mai usata: ' + n))
    # 7 radici della tavola senza origine nel codice
    if js.strip():
        anelli = set(re.findall(r'<sc-for[^>]*\bas="([\w$]+)"', mk))
        anelli |= set().union(*[v for k, v in DAI_COMUNI.items() if k in jsc])
        for r0 in sorted(set(re.findall(r'\{\{\s*([A-Za-z_$][\w$]*)', mk)) - anelli):
            if r0 in ('true', 'false', 'null'): continue
            if not re.search(r'(?<![\w.$])' + r0 + r'(?![\w$])', jsc): err.append((f, 'nella tavola ma non nel codice: ' + r0))

# 8 classi morte nel foglio (su tutte le pagine e i js)
tutto = ''.join(leggi(x) for x in glob.glob(R + '**/*.html', recursive=True) + glob.glob(R + 'componenti/*.js'))
prefissi = set(re.findall(r"(al-[a-z0-9_-]*?[-_])['\"`]\s*\+", tutto)) | set(re.findall(r"(al-[a-z0-9_-]*?[-_])(?:\$\{|\{\{)", tutto))
prefissi = {p for p in prefissi if p.count('-') >= 2 or '__' in p}
for c in sorted(definite - TENUTE):
    if not re.search(re.escape(c) + r'(?![\w-])', tutto):
        # costruite da un prefisso nel codice ('al-x--' + v): non si possono vedere, vanno a occhio
        if not any(c.startswith(p) for p in prefissi):
            err.append(('astrolog.css', 'classe morta: ' + c))
# 9b testi: ogni font-size del foglio usa la scala (--t-…); niente dimensioni scritte a mano
for m in re.finditer(r'font-size:\s*([^;}]+)', re.sub(r'/\*[\s\S]*?\*/', '', css)):
    v = m.group(1).strip()
    if not v.startswith('var(--t-') and v != 'inherit': err.append(('astrolog.css', 'dimensione del testo fuori scala: ' + v))
# 9c spazi e angoli: distanze, margini e angoli usano la scala (--s-*, --r-*); restano liberi 0-1.5px, oltre 64px, 999px, 50%, calc()
for m in re.finditer(r'(?<![\w-])(gap|row-gap|column-gap|padding(?:-[a-z]+)?|margin(?:-[a-z]+)?|border-radius)\s*:\s*([^;}]+)', re.sub(r'/\*[\s\S]*?\*/', '', css)):
    if 'calc(' in m.group(2): continue
    for x in re.findall(r'(\d+(?:\.\d+)?)px', m.group(2)):
        if 1.5 < float(x) <= 64: err.append(('astrolog.css', 'misura fuori scala: ' + m.group(1) + ': ' + m.group(2).strip()))
# 9 graffe del foglio
# Classi che i componenti costruiscono col codice ('al-pillola--' + tipo): ognuna deve avere la sua regola.
COSTRUITE = ['al-pillola--' + x for x in ('buona', 'incerta', 'non-adatta', 'mancante', 'neutra', 'avviso', 'spenta', 'scelta', 'contorno', 'contorno-accento')] + ['al-segno--' + x for x in ('buona', 'avviso', 'non-adatta', 'mancante', 'neutra', 'spenta')]
for c in COSTRUITE:
    if not re.search(r'\.' + re.escape(c) + r'(?![\w-])', css): err.append(('astrolog.css', 'classe costruita senza regola: ' + c))
if css.count('{') != css.count('}'): err.append(('astrolog.css', 'graffe non pari: %d / %d' % (css.count('{'), css.count('}'))))

# 10 pezzi rifatti a mano: classi usate da una pagina sola. Molte = la pagina si rifà dei pezzi invece di usare i componenti.
# Sopra SOGLIA_PROPRIE la pagina va in RIUSO (elenco delle pagine da ripassare, non blocca finche' non e' ripassata): prima di aggiungere classi a una pagina si cerca il componente che c'e' gia' (o lo si crea nel design system).
SOGLIA_PROPRIE = 45
VETRINA = {'Sistema.dc.html'}  # la vetrina del design system: le sue classi mostrano i pezzi
riuso = []
file_tutti = {x.replace(os.sep, '/'): leggi(x) for x in glob.glob(R + '**/*.dc.html', recursive=True)}
def usate_in(testo):
    s = set()
    for v in re.findall(r'class="([^"]*)"', testo) + re.findall(r'classe="([^"{]*)"', testo):
        s |= {x for x in re.sub(r'\{\{[^}]*\}\}', '', v).split() if x.startswith('al-')}
    return s | set(re.findall(r"['\" ](al-[a-z0-9_-]+)(?=['\" ])", testo))
uso = {x: usate_in(v) for x, v in file_tutti.items()}
proprie = {}
for f in pagine:
    if f.startswith('componenti/') or R + f not in uso: continue
    altre = set().union(*[u for x, u in uso.items() if x != R + f])
    proprie[f] = sorted(c for c in uso[R + f] - altre if c in definite)
# Solo le classi di aspetto contano per il RIUSO: una classe che mette soltanto posizione e misure
# (proprieta' sotto, col comportamento: cursore, tocco, trasformazioni) e' impaginazione e puo' restare. Le --variabili non contano.
POSIZIONE = re.compile(r'^(display|position|inset|top|right|bottom|left|z-index|(min-|max-)?(width|height)|aspect-ratio'
                       r'|margin(-\w+)*|padding(-\w+)*|(row-|column-)?gap|flex(-\w+)*|grid(-\w+)*|order'
                       r'|(align|justify|place)-\w+|overflow(-\w+)?|box-sizing'
                       r'|cursor|pointer-events|touch-action|(-webkit-)?user-select|list-style(-\w+)?|isolation'
                       r'|transform(-\w+)?|white-space|scroll(bar)?(-\w+)*)$')
props_di = {}
for sel, corpo in re.findall(r'([^{}]+)\{([^{}]*)\}', re.sub(r'/\*[\s\S]*?\*/', '', css)):
    props = {d.split(':', 1)[0].strip() for d in corpo.split(';') if ':' in d}
    for c in set(re.findall(r'\.(al-[a-z0-9_-]+)', sel)):
        props_di.setdefault(c, set()).update(p for p in props if not p.startswith('--'))
def di_aspetto(c):
    return any(not POSIZIONE.match(p) for p in props_di.get(c, ()))
proprie = {f: [c for c in cl if di_aspetto(c)] for f, cl in proprie.items()}
for f, cl in sorted(proprie.items(), key=lambda x: -len(x[1])):
    if f in VETRINA: continue
    if len(cl) > SOGLIA_PROPRIE: riuso.append((f, '%d classi solo sue (soglia %d): cerca i componenti da riusare' % (len(cl), SOGLIA_PROPRIE)))
    elif len(cl) > 15: vedi.append((f, '%d classi solo sue' % len(cl)))
if '--proprie' in sys.argv:
    for f, cl in sorted(proprie.items(), key=lambda x: -len(x[1])): print('%4d  %s' % (len(cl), f))
for f, m in err: print('ERRORE', f, '·', m)
for f, m in vedi: print('VEDI  ', f, '·', m)
for f, m in riuso: print('RIUSO ', f, '·', m)
print('\n%d errori, %d da vedere, %d da ripassare per il riuso, %d pagine' % (len(err), len(vedi), len(riuso), len(pagine)))
sys.exit(1 if err else 0)
