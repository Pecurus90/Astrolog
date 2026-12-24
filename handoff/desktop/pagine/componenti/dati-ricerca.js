// AstroLog · dati inventati della Ricerca (piano 44.6.9): stazioni, conteggi, qualita', classifiche, ricevute, report.
// La tavola Ricerca.dc.html li legge e li mostra; codici, nomi e numeri non esistono.
window.ALricerca = (function () {
  const MESI = ['gen', 'feb', 'mar', 'apr', 'mag', 'giu', 'lug', 'ago', 'set', 'ott', 'nov', 'dic'];
  const STAZIONI = [{ n: 'Cima Ekar', c: 'QA7', s: 'FRA400 · ASI2600MM Pro' }, { n: 'Monte Falco', c: 'QF8', s: 'RedCat 51 · ASI294MC Pro' }];
  // z stazione, si/att/no misure confermate, provvisorie, rifiutate, notti, mesi: misure per mese (0 gennaio)
  const CONTI = {
    'AR Lac': { z: 0, si: 3, att: 0, no: 0, notti: 3, mesi: { 7: 1, 9: 1, 11: 1 } }, 'WASP-912 b': { z: 0, si: 1, att: 0, no: 0, notti: 1, mesi: { 11: 1 } },
    '2026 XA912': { z: 0, si: 11, att: 0, no: 1, notti: 3, mesi: { 11: 12 } }, '(999123)': { z: 0, si: 0, att: 8, no: 0, notti: 2, mesi: { 10: 8 } },
    'C/2026 X99': { z: 0, si: 0, att: 9, no: 0, notti: 3, mesi: { 11: 9 } }, 'SS Cyg': { z: 1, si: 38, att: 0, no: 0, notti: 6, mesi: { 10: 18, 11: 20 } },
    'SN 2026zzz': { z: 0, si: 0, att: 0, no: 3, notti: 3, mesi: { 10: 2, 11: 1 } }, 'R Leo': { z: 1, si: 22, att: 0, no: 0, notti: 9, mesi: { 0: 5, 1: 5, 2: 4, 3: 4, 4: 3, 5: 1 } },
    '(999456)': { z: 1, si: 14, att: 0, no: 0, notti: 3, mesi: { 2: 6, 3: 8 } }, 'BX And': { z: 0, si: 2, att: 0, no: 0, notti: 2, mesi: { 1: 1, 2: 1 } },
  };
  const somma = (L, k) => L.reduce((a, x) => a + CONTI[x.n][k], 0);
  const misure = L => somma(L, 'si') + somma(L, 'att') + somma(L, 'no');
  const dellaZona = (L, z) => L.filter(x => z === 'tutte' || CONTI[x.n].z === +z);
  const quando = d => { const [g, m] = d.split(' '); return MESI.indexOf(m.slice(0, 3)) * 31 + +g; };
  const perMese = L => MESI.map((_, i) => L.reduce((a, x) => a + (CONTI[x.n].mesi[i] || 0), 0));
  // Un filtro solo per la sezione: stazione, poi i suoi setup; Stanotte (uno) lavora su un setup alla volta
  const filtro = (z, scegli, uno) => (uno ? filtri(z === 'tutte' ? '0' : z, scegli).map(f => ({ ...f, o: f.o.slice(1) })) : filtri(z, scegli));
  const filtri = (z, scegli) => [['n', 'Stazione', 'Tutte le stazioni', x => x.n + ' · ' + x.c], ['s', 'Setup', 'Tutti i setup', x => x.s]].map(([k, l, tutti, nome]) => ({ k, l, v: z, on: e => scegli(e.target.value),
    o: [{ v: 'tutte', l: tutti }, ...STAZIONI.map((x, i) => ({ v: String(i), l: nome(x) })).filter(x => k === 'n' || z === 'tutte' || z === x.v)] }));

  // Residui: NEODyS e AstDyS danno quelli di tutte le stazioni, da li' il confronto
  const RESIDUI = { tutte: ['0,34″', '34', '+0,05″', '−0,03″', '−0,3 ± 0,2 s', 43], 0: ['0,27″', '20', '+0,04″', '−0,02″', '+0,2 ± 0,3 s', 29], 1: ['0,46″', '14', '+0,09″', '−0,06″', '−1,4 ± 0,4 s', 14] };
  const residui = z => { const [rms, n, ar, dec, tempi, tot] = RESIDUI[z]; return { rms, quante: 'scarto quadratico medio, ' + n + ' misure', conta: 'le ultime, su ' + tot, medie: [['Media in AR', ar], ['Media in Dec', dec], ['Errore dei tempi', tempi]].map(([k, v]) => ({ k, v })) }; };
  const QUALITA = {
    '2026 XA912': ['buona', [['buona', 'residui', '0,29″, meglio di 7 stazioni su 10 nelle stesse notti'], ['buona', 'tempi', 'errore lungo il moto +0,2 ± 0,3 s: orologio a posto'], ['incerta', 'scartate', '1 misura su 12, il 9 dicembre alle 02:08'], ['buona', 'orbita', 'aggiornata con le tue misure']]],
    '(999123)': ['buona', [['buona', 'residui', '0,24″, come la mediana delle altre stazioni'], ['neutra', 'tempi', 'non si misurano: l’oggetto è troppo lento']]],
    '(999456)': ['incerta', [['incerta', 'residui', '0,46″; la mediana delle altre stazioni è 0,31″'], ['incerta', 'tempi', 'errore lungo il moto −1,4 ± 0,4 s: controlla l’orologio del computer']]],
  };
  const FASCE = {
    Magnitudine: [[['fino a 16', 0.21], ['16–17', 0.27], ['17–18', 0.33], ['oltre 18', 0.52]], 'Oltre la magnitudine 18 lo scarto quasi raddoppia: servono pose più lunghe o più pose sommate.'],
    Altezza: [[['oltre 60°', 0.24], ['45–60°', 0.27], ['30–45°', 0.35], ['sotto 30°', 0.58]], 'Sotto 30° le misure peggiorano: meglio aspettare che l’oggetto salga.'],
    Velocità: [[['fino a 1″/min', 0.26], ['1–5″/min', 0.31], ['oltre 5″/min', 0.49]], 'Sugli oggetti veloci pesa l’errore dei tempi: pose più corte e orologio sincronizzato.'],
    Notte: [[['18 marzo', 0.41], ['22 aprile', 0.51], ['18 novembre', 0.24], ['7 dicembre', 0.26], ['9 dicembre', 0.31]], 'Da novembre in poi le misure sono migliori.'],
    'Altre stazioni': [[['tu', 0.34], ['mediana delle altre', 0.37], ['la migliore', 0.12]], 'Sugli stessi oggetti e nelle stesse notti fai meglio di 7 stazioni su 13.'],
  };
  const fasce = k => ({ dice: FASCE[k][1], fasce: FASCE[k][0].map(([l, v]) => ({ l, n: v.toFixed(2).replace('.', ',') + '″', w: v / 0.6 * 100 + '%' })) });

  const IO = ['QA7', 'Cima Ekar'], POSTI = {
    mpc: { cosa: 'MPEC del 2026 in cui compare il codice della stazione', chi: 'Stazione', conta: 'MPEC', fonte: 'Conteggi di MPEC Watch, aggiornati il 20 dicembre.',
      paese: [[1, 'QB2', 'Colle Alto', 212], [2, 'QC5', 'Monte Sereno', 164], ['…'], [11, 'QD1', 'Pian del Lago', 5], [12, ...IO, 3, true], [13, 'QE4', 'Val Chiara', 2]],
      mondo: [[1, 'QX0', 'Southern Ridge', 9480], [2, 'QY3', 'Mesa Station', 8125], ['…'], [241, 'QZ8', 'Blue Hill', 4], [242, ...IO, 3, true], [243, 'QW6', 'Nordlund', 2]] },
    aavso: { cosa: 'osservazioni mandate all’AAVSO, da ottobre 2025 a settembre 2026', chi: 'Osservatore', conta: 'Osservazioni', fonte: 'Totali dell’AAVSO: escono una volta l’anno.',
      paese: [[1, 'QAAA', 'Osservatore A', 14210], [2, 'QBBB', 'Osservatore B', 9033], ['…'], [17, 'XYZA', 'Tu', 339, true], [18, 'QCCC', 'Osservatore C', 301]],
      mondo: [[1, 'QDDD', 'Osservatore D', 612400], [2, 'QEEE', 'Osservatore E', 388120], ['…'], [404, 'XYZA', 'Tu', 339, true], [405, 'QFFF', 'Osservatore F', 338]] },
  };
  const posto = (ente, dove) => { const { cosa, chi, conta, fonte } = POSTI[ente]; return { cosa, chi, conta, fonte, staz: POSTI[ente][dove].map(([p, c, n, m, mio]) => ({ p, c: c || '', n: n || '', m: m ? m.toLocaleString('it-IT') : '', tu: !!mio, altra: !mio })) }; };

  const LOTTI = [['22 dicembre', 'cometa_X99.psv', 'ADES', 'C/2026 X99', '3 misure'], ['9 dicembre', 'XA912_notte3.txt', 'MPC 80 colonne', '2026 XA912', '6 misure'], ['4 dicembre', 'WASP-912b_R.csv', 'tabella', 'WASP-912 b', '212 punti'], ['23 aprile', '999456.rwo', 'residui AstDyS', '(999456)', '14 residui']].map(([d, f, t, o, m]) => ({ d, f, t, o, m }));
  const letti = inv => inv ? { t: 'Ricevuta letta: 6 misure, tutte già in archivio', r: [['2026 XA912', '6 misure', 'MPC']], b: 'Salva la ricevuta' }
    : { t: 'Lette 14 misure di 2 oggetti: 11 nuove, 3 già in archivio', r: [['2026 XA912', '8 misure', '3 già in archivio'], ['C/2026 X99', '6 misure', 'tutte nuove']], b: 'Salva 11 misure' };
  // Lo stato sta sulla misura: una ricevuta puo' essere confermata in parte
  const ricevuta = (r, si, no) => ({ t: 'Ricevuta del ' + r.d, s: r.e + ' · ' + r.o, d: [['Numero dell’ente', r.e === 'MPC' ? '2026-12-09T03:20:11.000_0000Q999' : '—'], ['Confermate', r.c], ['Pubblicata in', r.p], ['Ultimo controllo', 'oggi, 07:12']].map(([k, v]) => ({ k, v })),
    r: ['02:55:18', '02:31:44', '02:08:11', '01:52:30', '01:33:02', '01:12:47'].slice(0, Math.min(6, parseInt(r.c.split(' di ')[1], 10))).map((o, i) => ({ m: r.o + ' · ' + o + ' UTC', ...(r.parte ? (i === 2 ? no : si) : { st: r.st, es: r.es }) })) });

  const LINK = { orbita: [['MPC', 'https://www.minorplanetcenter.net/db_search'], ['JPL', 'https://ssd.jpl.nasa.gov/tools/sbdb_lookup.html'], ['NEODyS', 'https://newton.spacedys.com/neodys/'], ['ESA', 'https://neo.ssa.esa.int/']], exo: [['ExoClock', 'https://www.exoclock.space/']], sn: [['TNS', 'https://www.wis-tns.org/']], stella: [['VSX', 'https://vsx.aavso.org/']] };
  const link = o => (LINK[o.orb ? 'orbita' : o.k] || LINK.stella).map(([l, h]) => ({ l, h }));
  // La tabella accanto al disegno: passaggi vicini, minimi, transiti o massimi dell'oggetto
  const minimi = r => ({ t: 'I tuoi minimi', h: ['Notte', 'Minimo UTC', 'O−C', 'Errore'], r });
  const TABELLE = {
    '2026 XA912': { t: 'Passaggi vicini alla Terra', h: ['Data', 'Distanza', 'Volte la Luna', 'Velocità'], r: [['11 gennaio 2027', '0,034 ua', '13', '9,8 km/s'], ['4 febbraio 2029', '0,121 ua', '47', '12,1 km/s'], ['19 gennaio 2031', '0,208 ua', '81', '13,4 km/s']] },
    'AR Lac': minimi([['21 dicembre', '20:14:06', '+0,0021 d', '40 s'], ['2 ottobre', '21:36:40', '+0,0018 d', '45 s'], ['14 agosto', '22:51:12', '+0,0019 d', '50 s']]), 'BX And': minimi([['3 marzo', '21:02:41', '−0,0008 d', '55 s'], ['14 febbraio', '19:47:20', '−0,0010 d', '60 s']]),
    'WASP-912 b': { t: 'Misurato e atteso', h: ['', 'Tuo', 'ExoClock'], r: [['Metà transito', '23:41:20', '23:43:08'], ['Profondità', '2,31 ± 0,06%', '2,28%'], ['Durata', '3 h 06', '3 h 05']] },
    'SS Cyg': { t: 'Outburst seguiti', h: ['Inizio', 'Massimo', 'Durata'], r: [['29 novembre', '8,4 V', '10 giorni']] }, 'R Leo': { t: 'Le tue stime, mese per mese', h: ['Mese', 'Stime', 'Media'], r: [['gennaio', '5', '7,1 V'], ['febbraio', '5', '6,3 V'], ['marzo', '4', '5,7 V'], ['aprile', '4', '6,4 V'], ['maggio', '3', '7,8 V'], ['giugno', '1', '8,7 V']] },
    'SN 2026zzz': { t: 'Le tue stime', h: ['Notte', 'Mag', 'Errore'], r: [['27 novembre', '15,8 V', '0,07'], ['30 novembre', '15,6 V', '0,06'], ['6 dicembre', '15,9 V', '0,08']] },
  };

  const riga = (n, s, L) => [n, s, somma(L, 'notti'), L.length, misure(L), somma(L, 'si'), somma(L, 'att'), somma(L, 'no')].map(String);
  const QUAL_REPORT = [['Cima Ekar', '20', '19 · 0 · 1', '0,27″', '+0,2 ± 0,3 s', 'meglio di 7 su 10'], ['Monte Falco', '14', '13 · 1 · 0', '0,46″', '−1,4 ± 0,4 s', 'meglio di 3 su 10']];
  const NOTE = [['0', 'Tre MPEC con le nostre misure, tutte su 2026 XA912.'], ['0', 'Aspettano ancora l’ente 17 misure: (999123) e C/2026 X99.'], ['1', 'L’orologio di Monte Falco è in ritardo di 1,4 s: da sincronizzare.']];
  // Il modello del report: parte dai colori del foglio, poi li sceglie l'utente; ?c1=024f6d&c2=fde875&font=Work Sans lo prova
  const modello = () => {
    const u = new URLSearchParams(location.search), prova = document.body.appendChild(Object.assign(document.createElement('i'), { hidden: true }));
    prova.dataset.modo = 'chiaro';
    const foglio = getComputedStyle(prova), colore = (k, nome) => (u.get(k) ? '#' + u.get(k) : foglio.getPropertyValue(nome).trim());
    const m = { c1: colore('c1', '--accento'), c2: colore('c2', '--sole'), font: u.get('font') || 'Outfit' };
    prova.remove();
    return m;
  };
  const report = (tutti, z) => {
    const L = dellaZona(tutti, z), qui = STAZIONI.map((x, i) => ({ ...x, i: String(i) })).filter(x => z === 'tutte' || x.i === z), righe = qui.map(x => riga(x.n + ' · ' + x.c, x.s, dellaZona(tutti, x.i)));
    return { dove: qui.map(x => x.n + ' (' + x.c + ')').join(', '), frase: somma(L, 'notti') + ' notti, ' + L.length + ' oggetti, ' + misure(L) + ' misure: ' + somma(L, 'si') + ' già confermate dagli enti.',
      parti: [{ t: 'Per stazione', h: ['Stazione', 'Setup', 'Notti', 'Oggetti', 'Misure', 'Confermate', 'Provvisorie', 'Rifiutate'], r: righe.length > 1 ? [...righe, riga('Totale', '', L)] : righe },
        { t: 'Qualità delle posizioni', h: ['Stazione', 'Misure', 'Usate · al limite · scartate', 'Scarto quadratico medio', 'Errore dei tempi', 'Rispetto alle altre'], r: QUAL_REPORT.filter((_, i) => z === 'tutte' || i === +z) },
        { t: 'Oggetti', h: ['Oggetto', 'Tipo', 'Notti', 'Misure', 'Stato'], r: L.map(x => [x.n, x.tl, String(CONTI[x.n].notti), x.m, x.s.st]) }],
      note: NOTE.filter(([i]) => z === 'tutte' || i === z).map(x => x[1]) };
  };
  return { MESI, modello,STAZIONI, QUALITA, FASCE, LOTTI, TABELLE, somma, misure, dellaZona, quando, perMese, filtro, residui, fasce, posto, letti, ricevuta, link, report };
})();
