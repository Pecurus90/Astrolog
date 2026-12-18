// AstroLog · token del linguaggio bento. La fonte dei colori e' il foglio (astrolog.css, sez. 1): qui i colori
// con un significato sono var(--…) del foglio; restano qui solo i valori che servono ai conti (testo, carte, accento, esiti).
// Due modi × cinque accenti. I colori con un significato (esiti, filtri, pianeti, Luna) non cambiano con l'accento.
(function () {
  // I colori del modo e dell'accento sono del foglio (data-modo, data-accento sull'involucro): qui solo i nomi
  const BASE = { page: 'var(--pagina)', frame: 'var(--telaio)', card: 'var(--carta)', card2: 'var(--carta-2)', line: 'var(--linea)', text: 'var(--testo)', muted: 'var(--tenue)', navOn: 'var(--nav-su)', navOnFg: 'var(--nav-su-testo)',
    hFg: 'var(--prot-testo)', hMu: 'var(--prot-tenue)', hTrack: 'var(--prot-traccia)', tipBg: 'var(--riquadro-fondo)', sparkOff: 'var(--barretta-spenta)', track: 'var(--traccia)',
    pills: [['var(--buono-fondo)', 'var(--buono-testo)'], ['var(--incerto-fondo)', 'var(--incerto-testo)'], ['var(--non-adatto-fondo)', 'var(--non-adatto-testo)']], warn: 'var(--avviso)', bad: 'var(--male)',
    pal: ['var(--setup-2)', 'var(--setup-3)', 'var(--setup-4)', 'var(--setup-5)'], pl: ['var(--pianeta-0)', 'var(--pianeta-1)', 'var(--pianeta-2)', 'var(--pianeta-3)', 'var(--pianeta-4)', 'var(--pianeta-5)', 'var(--pianeta-6)'], band: { c: 'var(--banda-colore)', o: ['var(--banda-0)', 'var(--banda-1)', 'var(--banda-2)', 'var(--banda-3)', 'var(--banda-4)'] },
    tipi: { exo: 'var(--tipo-exo)', ecl: 'var(--tipo-ecl)', var: 'var(--tipo-var)', aavso: 'var(--tipo-aavso)', neo: 'var(--tipo-neo)', sn: 'var(--tipo-sn)', cometa: 'var(--tipo-cometa)', evento: 'var(--tipo-evento)' }, FC: ['var(--filtro-0)', 'var(--filtro-1)', 'var(--filtro-2)', 'var(--filtro-3)', 'var(--filtro-4)', 'var(--filtro-5)', 'var(--filtro-6)', 'var(--filtro-7)', 'var(--filtro-8)', 'var(--filtro-9)'], spot: 'var(--macchia)',
    foto: 'var(--foto-fondo)', umid: 'var(--umidita)', strum: ['var(--strumento-1)', 'var(--strumento-2)', 'var(--strumento-3)', 'var(--strumento-4)'], inchiostro: 'var(--inchiostro)' };
  const ACC = ['originale', 'ambra · blu notte', 'turchese · petrolio', 'corallo · terracotta', 'ghiaccio · indaco'];
  const PREDEFINITO = 'ambra · blu notte';
  // v112.1: l'accento si riconosce anche dal nome corto («ambra», come in data-accento)
  const chiave = accento => ACC.includes(accento ?? PREDEFINITO) ? (accento ?? PREDEFINITO) : (ACC.find(k => k.split(' ')[0] === accento) || PREDEFINITO);
  function tema(modo, accento) {
    const accK = chiave(accento);
    const dk = (modo || 'scuro') === 'scuro';
    const t = { ...BASE, accent: 'var(--accento)', hPill: 'var(--accento)', hPillFg: 'var(--scelta-testo)', calOnFg: 'var(--giorno-su-testo)', monthBar: 'var(--barra-mese)' };
    // Dal foglio (var): cambiano con modo e accento sull'involucro data-modo / data-accento
    Object.assign(t, { hBar: 'var(--prot-barra)', spark: 'var(--barretta)', calOn: 'var(--giorno-su)', ring: 'var(--anello)', todoBg: 'var(--da-confermare-fondo)', todoFg: 'var(--da-confermare-testo)' });
    t.pal = ['var(--setup-1)', ...t.pal]; t.warnFg = 'var(--avviso-testo)'; t.pillOkBg = t.pills[0][0]; t.pillOkFg = t.pills[0][1]; t.dk = dk;
    t.modo = dk ? 'scuro' : 'chiaro'; t.acc = accK.split(' ')[0];
    return t;
  }
  // Filtri: etichetta e tinta (indice in FC, piu' indici = strisce oblique da 3 px, null = sconosciuto tratteggiato, 'tenue' = nessun filtro)
  const FD = { l: ['L', 3], r: ['R', 5], g: ['G', 6], b: ['B', 4], ha: ['Hα', 0], hb: ['Hβ', 7], oiii: ['OIII', 1], sii: ['SII', 2], colori: ['a colori', [5, 6, 4]], 'colori-lp': ['a colori LP', 8], 'colori-uvir': ['a colori UV/IR', 9], 'ha-oiii': ['Hα + OIII', [0, 1]], 'sii-oiii': ['SII + OIII', [2, 1]], tri: ['tri band', [0, 7, 1]], quad: ['quad band', [0, 7, 1, 2]], ignoto: ['Filtro non indicato', null], senza: ['nessun filtro', 'tenue'] };
  // Colore della curva di un filtro (una linea ha un colore solo): la prima banda, quad band in Hβ per distinguerla da Hα
  const FL = { colori: 5, 'ha-oiii': 0, 'sii-oiii': 2, tri: 0, quad: 7 };
  const strisce = (t, k) => 'repeating-linear-gradient(135deg,' + k.map((j, i) => t.FC[j] + ' calc(' + i + ' * var(--z-3)) calc(' + (i + 1) + ' * var(--z-3))').join(',') + ')';
  const tinta = (t, k) => { const c = (FD[k] || FD.ignoto)[1]; return { bg: c == null ? 'transparent' : c === 'tenue' ? t.muted : Array.isArray(c) ? strisce(t, c) : t.FC[c], bd: c == null ? 'var(--z-1-5) dashed ' + t.muted : '0', vuoto: String(c == null) }; };
  const linea = (t, k) => { const c = k in FL ? FL[k] : (FD[k] || FD.ignoto)[1]; return typeof c === 'number' ? t.FC[c] : t.muted; };
  // Tratteggio dei vuoti e delle tendenze
  const tratteggio = c => 'repeating-linear-gradient(135deg, ' + c + ' 0 var(--z-3), transparent var(--z-3) var(--s-3))';
  // Luna: falce disegnata dalla frazione illuminata, nel disco di raggio 10
  const lunaD = (pct, cresce) => { const k = pct / 100, rx = (10 * Math.abs(1 - 2 * k)).toFixed(2), o = cresce ? 1 : 0, s = (k < 0.5) === !!cresce ? 0 : 1; return 'M0 -10A10 10 0 0 ' + o + ' 0 10A' + rx + ' 10 0 0 ' + s + ' 0 -10Z'; };
  // Numeri: decimali col punto, migliaia con lo spazio sottile da 10 000; ore coi minuti, mai "0 h"
  const al = n => { n = Math.round(Number(n)); return n === 8 || n === 11 || (n >= 80 && n <= 89) ? 'all\u0027' : 'al '; };
  const num = n => { const s = String(n), [i, d] = s.split('.'); return Math.abs(parseInt(i, 10)) < 10000 ? s : i.replace(/\B(?=(\d{3})+(?!\d))/g, '\u202F') + (d ? '.' + d : ''); };
  // Numeri all'italiana (Marco, 6/11): virgola decimale e segno meno vero. La sola casa: ALsoglie.num rimanda qui.
  const virg = (v, d) => (+v).toFixed(d ?? 1).replace('.', ',').replace('-', '\u2212');
  const ore = x => { if (x == null) return 'senza durata'; if (x < 0.1) return '< 6 min'; if (x < 1) return Math.round(x * 60) + ' min'; const h = Math.floor(x + 1e-9), m = Math.round((x - h) * 60); return m ? h + ' h ' + String(m).padStart(2, '0') : h + ' h'; };
  // Trasparenza: color-mix sul colore (anche l'opacita' puo' essere un token)
  const rgba = (c, o) => 'color-mix(in srgb, ' + c + ' calc(' + o + ' * 100%), transparent)';
  // Il valore di un token del foglio, per i conti (contrasto, miscele): legge il foglio per modo e accento
  let sonda = null; const giaLetti = {}; const hexDi = (v, modo, accento) => { if (typeof v !== 'string' || !v.startsWith('var(')) return v; if (typeof document === 'undefined') return '';
    const ch = (modo || 'scuro') + '|' + (accento ?? PREDEFINITO) + '|' + v; if (giaLetti[ch]) return giaLetti[ch];
    if (!sonda) { sonda = document.createElement('i'); sonda.hidden = true; document.body.appendChild(sonda); }
    sonda.setAttribute('data-modo', modo || 'scuro'); sonda.setAttribute('data-accento', chiave(accento).split(' ')[0]);
    const r = getComputedStyle(sonda).getPropertyValue(v.slice(4, -1).trim()).trim(); if (r) giaLetti[ch] = r; return r; };
  // Desktop only (Marco 14/12): phone boards redrawn in step 44.3.2.11
  const formatoScelto = () => 'desktop';
  const telefono = () => false;
  window.AL = { tema, formatoScelto, telefono, ACCENTI: ACC, PREDEFINITO, rgba, hexDi, FD, tinta, linea, tratteggio, lunaD, num, virg, ore, al,
    LUNA: { dark: 'var(--luna-scura)', lit: 'var(--luna-chiara)', line: 'var(--luna-linea)' }, SOLE: 'var(--sole)', BIANCO: 'var(--bianco)', NERO: 'var(--nero)',
    // Il cielo disegnato (Planner, PlannerSolare, PlannerEventi): fissi, sul fondo --cielo
    CIELO_D: { testo: 'var(--cielo-testo)', accento: 'var(--cielo-accento)', stella: 'var(--cielo-stella)', orizzonte: 'var(--cielo-orizzonte)', traccia: 'var(--cielo-traccia)', segno: 'var(--cielo-segno)', disco: 'var(--cielo-disco)', lunaEclisse: 'var(--cielo-luna-eclisse)', lunaBordo: 'var(--cielo-luna-bordo)', eclisse: 'var(--cielo-eclisse)', penombra: 'var(--cielo-penombra)', anelli: 'var(--cielo-anelli)', anelliChiari: 'var(--cielo-anelli-chiari)', macchia: 'var(--cielo-macchia)' },
    CORPI: { mercurio: 'var(--corpo-mercurio)', venere: 'var(--corpo-venere)', marte: 'var(--corpo-marte)', giove: 'var(--corpo-giove)', saturno: 'var(--corpo-saturno)', urano: 'var(--corpo-urano)', nettuno: 'var(--corpo-nettuno)' },
    SEGNI: ['✓', '!', '✕'], PAROLE: ['buona', 'incerta', 'non adatta'],
    // alignment prop of the pieces: the boards pass flex words, the sheet reads these states
    ALLINEA: { 'flex-start': 'inizio', center: 'centro', 'flex-end': 'fine' } };
})();
// Il foglio unico (astrolog.css, accanto alla cartella componenti): lo carica chi carica i token.
(() => { if (typeof document === 'undefined' || document.querySelector('link[data-al="astrolog.css"]')) return;
  const s = document.currentScript && document.currentScript.src; const u = s ? new URL('../astrolog.css?v116', s).href : 'astrolog.css?v116';
  const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = u; l.setAttribute('data-al', 'astrolog.css'); document.head.appendChild(l); })();
// Il foglio delle icone (icone.js, accanto): lo carica chi carica i token.
(() => { if (typeof document === 'undefined' || document.querySelector('script[data-al="icone.js"]')) return;
  const s = document.currentScript && document.currentScript.src; const e = document.createElement('script');
  e.src = s ? new URL('icone.js?v116', s).href : 'componenti/icone.js?v116'; e.setAttribute('data-al', 'icone.js'); document.head.appendChild(e); })();
// Strisce che scorrono di lato: sfumatura sul bordo che continua (destra all'inizio, sinistra alla fine, entrambe in mezzo).
(() => { if (typeof window === 'undefined' || window.__alSfuma) return; window.__alSfuma = 1;
  const fa = el => { const max = el.scrollWidth - el.clientWidth, x = el.scrollLeft, m = max <= 2 ? '' : x <= 2 ? 'destra' : x >= max - 2 ? 'sinistra' : 'entrambe';
    if ((el.dataset.sfuma || '') !== m) { if (m) el.dataset.sfuma = m; else delete el.dataset.sfuma; } };
  const scorre = el => { const o = getComputedStyle(el).overflowX; return o === 'auto' || o === 'scroll'; };
  let tm; const giro = () => { clearTimeout(tm); tm = setTimeout(() => document.querySelectorAll('div,span,nav').forEach(el => { if ((el.scrollWidth > el.clientWidth + 2 || el.dataset.sfuma) && scorre(el)) fa(el); }), 250); };
  document.addEventListener('scroll', e => { const el = e.target; if (el && el.nodeType === 1 && scorre(el)) fa(el); }, true);
  window.addEventListener('resize', giro);
  const via = () => { new MutationObserver(giro).observe(document.body, { childList: true, subtree: true }); giro(); };
  document.body ? via() : document.addEventListener('DOMContentLoaded', via);
})();
