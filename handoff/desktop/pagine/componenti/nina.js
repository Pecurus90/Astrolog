// AstroLog · plugin N.I.N.A. (v86, 7/12/2026): i dati finti del brief e i conti della notte.
// Lo usano Stanotte NINA v2, Stanotte NINA stati, Stanotte NINA riquadro e il Sistema.
// Regola dei filtri (Marco con AstroLog, 7/12): dentro una fascia i filtri girano, 3 pose per filtro, poi il filtro piu' indietro (dithering: da Impostazioni › N.I.N.A., di partenza 1 come N.I.N.A.);
// le fasce cambiano solo con la Luna o per scelta dell'utente. Rotazione: senza rotatore un avviso per ogni blocco con un angolo diverso dalla camera.
window.ALnina = (() => {
  const T0 = 18 * 60, LUNGO = 750; // asse della notte: 18:00 → 06:30
  const mm = s => { const [h, m] = s.split(':').map(Number); let t = h * 60 + m; if (t < 12 * 60) t += 1440; return t - T0; };
  const pc = s => (mm(s) / LUNGO * 100).toFixed(2) + '%', lp = (a, b) => ((mm(b) - mm(a)) / LUNGO * 100).toFixed(2) + '%';
  const ore = min => { const h = Math.floor(min / 60), m = Math.round(min % 60); return h ? h + ' h' + (m ? ' ' + String(m).padStart(2, '0') : '') : m + ' min'; };
  const num = n => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, '.');
  const FIL = { O: { l: 'OIII', c: 'var(--filtro-1)' }, H: { l: 'H-alfa', c: 'var(--filtro-0)' }, S: { l: 'SII', c: 'var(--filtro-2)' }, L: { l: 'L', c: 'var(--filtro-3)' }, R: { l: 'R', c: 'var(--filtro-5)' }, G: { l: 'G', c: 'var(--filtro-6)' }, B: { l: 'B', c: 'var(--filtro-4)' } };
  const TIPO = { NEO: 'var(--tipo-neo)', variabile: 'var(--tipo-var)', transito: 'var(--tipo-exo)', supernova: 'var(--tipo-sn)' };
  const CAMERA = 158; // angolo della camera dall'ultimo plate solve di N.I.N.A.

  const spark = (alt, a, b) => { const W = 112, H = 28, x = i => (i * 60 / LUNGO * W).toFixed(1), y = v => (H - Math.max(0, v) / 90 * H).toFixed(1);
    return { d: alt.map((v, i) => (i ? 'L' : 'M') + x(i) + ' ' + y(v)).join(' '), fx: (mm(a) / LUNGO * W).toFixed(1), fw: ((mm(b) - mm(a)) / LUNGO * W).toFixed(1) }; };
  const OGG = [
    { id: 'ngc6888', n: 'NGC 6888', c: 'Crescent Nebula', a: '18:41', b: '21:56', alt: [58, 52, 45, 38, 31, 24, 18, 12, 6, 1, -4, -8, -10],
      fatto: 510, tot: 1245, manca: 'H-alfa 4 h · OIII 7 h 30 · stelle R G B 45 min', nota: 'Banda stretta: va bene anche con la Luna. Mancano le stelle RGB.' },
    { id: 'm81', n: 'M 81 · M 82', c: "Bode's Galaxy · Cigar Galaxy", a: '18:41', b: '05:41', alt: [30, 32, 35, 39, 44, 49, 55, 60, 65, 70, 74, 76, 75],
      fatto: 480, tot: 1800, manca: 'L 10 h 30 · R 3 h 40 · G 3 h 55 · B 3 h 55', nota: 'Galassie: banda larga, meglio senza Luna.' },
    { id: 'ldn1400', n: 'LDN 1400', c: 'nebulosa oscura', a: '18:41', b: '05:41', alt: [45, 55, 65, 75, 82, 85, 82, 75, 66, 57, 48, 40, 33],
      fatto: 1890, tot: 3000, manca: 'L 4 h 25 · R 4 h 30 · G 5 h · B 4 h 35', nota: 'Esce di stagione fra 3 settimane: precedenza.' }
  ].map(o => ({ ...o, lib: o.a + ' → ' + o.b, sp: spark(o.alt, o.a, o.b), pct: Math.round(o.fatto / o.tot * 100) + '%', ore: ore(o.fatto) + ' di ' + ore(o.tot) }));

  // I blocchi della notte. fil: [filtro, pose, secondi, stelle?]; pose 0 = filtro della ruota che AstroLog non usa in questa fascia (spento).
  // ok: pose fatte alle 00:35 (notte in corso), a giro.
  const BL0 = [
    { id: 'ngc6888', n: 'NGC 6888', c: 'Crescent Nebula', a: '18:41', b: '21:56', ang: 158,
      perche: 'Prima che sorga la Luna: OIII e le stelle che mancano. L’H-alfa si fa con la Luna alta, un’altra notte.', dopo: 'OIII 2,5 → 5,0 di 10 h · stelle R G B finite',
      fasce: [{ a: '18:41', b: '21:56', m: 'Luna sotto l’orizzonte', fil: [['O', 30, 300, 0, 30], ['R', 30, 30, 1, 30], ['G', 30, 30, 1, 30], ['B', 30, 30, 1, 30], ['H', 0, 300, 0, 0]] }] },
    { id: 'm81', n: 'M 81 · M 82', c: "Bode's Galaxy · Cigar Galaxy", a: '21:56', b: '23:10', ang: 0,
      perche: 'Galassie: banda larga finché la Luna non sorge, alle 23:10.', dopo: 'L 4,5 → 5,2 di 15 h · R, G, B +10 min ciascuno',
      fasce: [{ a: '21:56', b: '23:10', m: 'Luna sotto l’orizzonte', fil: [['L', 8, 300, 0, 8], ['R', 2, 300, 0, 2], ['G', 2, 300, 0, 2], ['B', 2, 300, 0, 2]] }] },
    { id: 'ldn1400', n: 'LDN 1400', c: 'nebulosa oscura', a: '23:10', b: '05:30', ang: 158,
      perche: 'Esce di stagione fra 3 settimane: precedenza, anche con la Luna.', dopo: 'L 15,6 → 18,4 di 20 h · R, G, B +1 h 10 ciascuno',
      avv: [{ t: 'Banda larga con la Luna al 38%, alta.', s: 'AstroLog la sconsiglia, ma è la precedenza di stagione: la proposta resta, decidi tu.' },
            { t: 'Velature previste dalle 02:00.', s: 'Le pose che girano dopo le 02 potrebbero non servire.' }],
      fasce: [{ a: '23:10', b: '05:30', m: 'Luna alta, 38%', fil: [['L', 34, 300, 0, 8], ['R', 14, 300, 0, 3], ['G', 14, 300, 0, 3], ['B', 14, 300, 0, 3]] }] }
  ];

  // «OIII 30 × 300 s = 2 h 30 · stelle R G B 30 × 30 s ciascuno = 45 min»: i totali per filtro, senza «poi»
  const sintesi = fil => { const on = fil.filter(f => f.on), gr = [];
    on.forEach(f => { const g = gr[gr.length - 1]; if (g && g.n === f.n && g.s === f.s && g.st === f.st) g.l.push(f.l); else gr.push({ n: f.n, s: f.s, st: f.st, l: [f.l] }); });
    return gr.map(g => (g.st ? 'stelle ' : '') + g.l.join(' ') + ' ' + g.n + ' × ' + g.s + ' s' + (g.l.length > 1 ? ' ciascuno' : '') + ' = ' + ore(g.n * g.s * g.l.length / 60)).join(' · '); };

  // La notte con le scelte di chi guarda. o: { rotatore, filtroSolo ('L'…), accesi: { 'ngc6888.H': true }, aperto: id, corso: bool }
  const notte = (o = {}) => {
    const accesi = o.accesi || {};
    const blocchi = BL0.map(b0 => {
      const fasce = b0.fasce.map(fa => { const min = mm(fa.b) - mm(fa.a);
        let fil = fa.fil.map(([k, n, s, st, ok]) => { const key = b0.id + '.' + k, on = key in accesi ? accesi[key] : n > 0;
          return { k, key, l: FIL[k].l, lab: FIL[k].l, c: FIL[k].c, st: !!st, n: on && !n ? 6 : n, s, on, ok: o.corso ? ok : 0 }; });
        if (o.filtroSolo) fil = fil.filter(f => f.k === o.filtroSolo).concat(fil.some(f => f.k === o.filtroSolo) ? [] : [{ k: o.filtroSolo, key: b0.id + '.' + o.filtroSolo, l: FIL[o.filtroSolo].l, lab: FIL[o.filtroSolo].l, c: FIL[o.filtroSolo].c, st: false, s: 300, ok: 0 }])
          .map(f => ({ ...f, on: true, n: Math.floor(min * 60 / 300), s: 300, st: false, lab: f.l }));
        fil = fil.map(f => ({ ...f, pose: f.on ? f.n + ' × ' + f.s + ' s' : 'spento', dur: ore(f.n * f.s / 60), aria: f.lab + (f.st ? ' per le stelle' : '') + (f.on ? ', acceso, ' + f.n + ' pose da ' + f.s + ' s' : ', spento'),
          bg: f.on ? 'var(--carta-2)' : 'transparent', bd: f.on ? 'inset 0 0 0 1.5px ' + f.c : 'inset 0 0 0 1.5px var(--linea)', fg: f.on ? 'var(--testo)' : 'var(--tenue)', premuto: String(f.on),
          fatto: f.on && f.ok >= f.n, adesso: false, conto: f.ok + '/' + f.n, bar: f.n ? Math.round(f.ok / f.n * 100) + '%' : '0%' }));
        const on = fil.filter(f => f.on), righe = (on.length || 1);
        const strisce = on.length > 1 ? 'repeating-linear-gradient(90deg,' + on.map((f, i) => f.c + ' ' + i * 5 + 'px ' + (i + 1) * 5 + 'px').join(',') + ')' : (on[0] ? on[0].c : 'var(--linea)');
        const extra = on.find(f => f.k === 'H') && !fa.m.startsWith('Luna alta') ? 'H-alfa con la Luna sotto l’orizzonte: AstroLog lo tiene per la Luna alta. Lo puoi fare lo stesso.' : '';
        return { ...fa, fascia: fa.a + ' → ' + fa.b, fil, on, strisce, nomiF: [on.filter(f => !f.st).map(f => f.lab).join(' '), on.some(f => f.st) ? 'stelle ' + on.filter(f => f.st).map(f => f.lab).join(' ') : ''].filter(Boolean).join(' · '), sint: sintesi(on), min, extra, pose: on.reduce((x, f) => x + f.n * f.s, 0) / 60 }; });
      const avv = (b0.avv || []).slice();
      if (!o.rotatore && b0.ang !== CAMERA) avv.unshift({ t: b0.n + ' vuole ' + b0.ang + '°, la camera è a ' + CAMERA + '°:', s: 'ruotala a mano prima delle ' + b0.a + ', oppure riprendi così.' });
      fasce.forEach(fa => { if (fa.extra) avv.push({ t: 'Contro le regole di AstroLog.', s: fa.extra }); });
      const pose = fasce.reduce((x, f) => x + f.pose, 0), tutte = fasce.flatMap(f => f.on);
      const fatto = o.corso && tutte.every(f => f.ok >= f.n), inCorso = o.corso && !fatto && tutte.some(f => f.ok > 0);
      return { ...b0, fasce, avv, nAvv: avv.length, lib: b0.a + ' → ' + b0.b, piano: fasce.map(f => f.sint).join(' · '), pose, durata: ore(pose),
        aperto: o.aperto === b0.id, idD: 'det-' + b0.id, fatto, inCorso,
        statoL: o.corso ? (fatto ? 'fatto' : inCorso ? 'adesso' : 'dopo') : '', statoI: o.corso && (fatto || inCorso) ? (fatto ? 'spunta' : 'punto') : '', statoC: fatto ? 'var(--buono-testo)' : inCorso ? 'var(--accento)' : 'var(--tenue)',
        avanz: tutte.map(f => ({ fl: f.lab, st: f.st, c: f.c, ok: f.ok, n: f.n, conto: f.ok + '/' + f.n, bar: f.bar, fatto: f.ok >= f.n, adesso: inCorso && f.k === 'L' })) }; });
    const angoli = [...new Set(blocchi.map(b => b.ang))];
    const avvNotte = [];
    if (o.filtroSolo) avvNotte.push({ t: 'Senza ruota portafiltri: un filtro per tutta la notte.', s: 'AstroLog propone ' + FIL[o.filtroSolo].l + ', quello montato adesso. Lo cambi a mano solo a sequenza ferma.' });
    if (!o.rotatore && angoli.length > 1) avvNotte.push({ t: 'Stanotte servirebbero due rotazioni:', s: angoli.map(a => a + '° (' + blocchi.filter(b => b.ang === a).map(b => b.n).join(', ') + ')').join(' e ') + '. Senza rotatore le fai a mano.' });
    const info = o.rotatore && angoli.length > 1 ? 'Rotatore: porta la camera a 0° prima di M 81 · M 82 e la riporta a 158° per LDN 1400, da solo.' : '';
    const poseTot = blocchi.reduce((x, b) => x + b.pose, 0), nAvv = avvNotte.length + blocchi.reduce((x, b) => x + b.nAvv, 0);
    // Linea del tempo: una barra per fascia, coi colori dei suoi filtri a strisce
    const linea = { aria: 'La notte: buio 18:41 → 05:52; ' + blocchi.map(b => b.n + ' ' + b.lib + ' (' + b.fasce.map(f => f.nomiF).join(', ') + ')').join('; ') + '; Luna al 38% dalle 23:10; velature dalle 02:00',
      crep1: { x: '0%', w: pc('18:41') }, crep2: { x: pc('05:52'), w: (100 - mm('05:52') / LUNGO * 100).toFixed(2) + '%' },
      nomi: blocchi.map(b => ({ n: b.n, x: pc(b.a), w: lp(b.a, b.b) })),
      seg: blocchi.flatMap(b => b.fasce.map(f => ({ x: pc(f.a), w: lp(f.a, f.b), bg: f.strisce, top: '44px', h: '16px', t: b.n + ', ' + f.fascia + ': ' + f.nomiF + ' a giro' }))),
      flt: blocchi.flatMap(b => b.fasce.map(f => ({ x: pc(f.a), w: lp(f.a, f.b), l: f.nomiF }))),
      luna: { x: pc('23:10'), w: lp('23:10', '06:30'), l: 'Luna 38%' }, vel: { x: pc('02:00'), w: lp('02:00', '06:30'), l: '! velature' },
      ore: ['19:00', '21:00', '23:00', '01:00', '03:00', '05:00'].map(h => ({ h, x: pc(h) })), ora: o.corso ? { x: pc('00:35'), h: '00:35' } : null, alto: '138px' };
    return { blocchi, linea, avvNotte, info, nAvv,
      sintesi: { pose: ore(poseTot) + ' di pose su 11 h 11 di buio', avv: nAvv ? '! ' + nAvv + (nAvv === 1 ? ' avviso' : ' avvisi') : '', oggetti: blocchi.length + ' oggetti' } };
  };

  // La notte in corso alle 00:35 (LDN 1400, L, a giro)
  const corso = { ogg: 'LDN 1400', f: 'L', c: 'var(--filtro-3)', giro: 'L, posa 2 di 3 del giro', pose: '17 di 76', posePct: '22%', s: '300 s', avvio: 'Avviata alle 18:38',
    prossimo: '00:43 → R', prossimoS: 'Il filtro più indietro: offset di fuoco +7', fine: 'Fine alle 05:30', ultima: '00:32', hfr: '2,1 px', stelle: num(1842),
    invii: '150 pose inviate ad AstroLog, 1 in attesa: ritento fra 40 s', attesa: '1 in attesa' };

  // La notte finita: pose e ore per oggetto e filtro
  const finita = BL0.map(b => ({ n: b.n, righe: b.fasce.flatMap(f => f.fil.filter(x => x[1] > 0).map(([k, n, s, st]) => ({ fl: FIL[k].l, st: !!st, c: FIL[k].c, pose: n + ' × ' + s + ' s', ore: ore(n * s / 60) }))),
    tot: ore(b.fasce.reduce((x, f) => x + f.fil.reduce((y, q) => y + q[1] * q[2], 0), 0) / 60) }));

  // La Ricerca: solo la struttura, dati di prova. Ora fissa o finestra flessibile; pose o cadenza.
  const R0 = [['18:50', '', 'fissa', 'NEO', '2026 XA4', 'L', 20, 30, ''], ['19:20', '20:40', 'flessibile', 'variabile', 'SS Cyg', 'R', 0, 60, 'ogni 20 min'],
    ['20:05', '22:47', 'fissa', 'transito', 'HAT-P-32 b', 'R', 160, 60, ''], ['22:50', '', 'flessibile', 'supernova', 'SN 2026ach in NGC 2403', 'L', 10, 120, ''],
    ['22:00', '02:00', 'flessibile', 'variabile', 'Z UMa (AAVSO)', 'G', 0, 90, 'ogni 30 min'], ['23:15', '', 'fissa', 'NEO', '(3200) Phaethon', 'L', 30, 20, ''],
    ['23:30', '01:30', 'flessibile', 'variabile', 'CH Cyg', 'B', 0, 60, 'ogni 15 min'], ['00:40', '03:05', 'fissa', 'transito', 'WASP-12 b', 'R', 145, 60, ''],
    ['03:20', '', 'fissa', 'NEO', '2026 WB', 'L', 25, 30, ''], ['04:10', '05:30', 'flessibile', 'supernova', 'SN 2026acq in UGC 5104', 'L', 8, 180, '']];
  const ricerca = (() => {
    const righe = R0.map(([a, b, modo, tipo, n, f, pose, s, cad], i) => { const dur = b ? mm(b) - mm(a) : pose * s / 60;
      return { i: String(i + 1), ora: b ? a + ' → ' + b : a, modo, tipo, tc: TIPO[tipo], n, fl: FIL[f].l, c: FIL[f].c, cosa: cad ? s + ' s ' + cad : pose + ' × ' + s + ' s', dur: ore(dur), x: pc(a), w: ((Math.max(dur, 6)) / LUNGO * 100).toFixed(2) + '%', cad: !!cad,
        nota: n.startsWith('SN 2026ach') ? 'Spostata dalle 21:30: si sovrapponeva al transito di HAT-P-32 b.' : '' }; });
    const linea = { aria: 'La notte della Ricerca: 10 oggetti dalle 18:50 alle 05:30', crep1: { x: '0%', w: pc('18:41') }, crep2: { x: pc('05:52'), w: (100 - mm('05:52') / LUNGO * 100).toFixed(2) + '%' }, nomi: [],
      seg: righe.map(r => ({ x: r.x, w: r.w, bg: r.cad ? 'repeating-linear-gradient(90deg,' + r.tc + ' 0 3px, transparent 3px 8px)' : r.tc, top: r.cad ? '60px' : '40px', h: '14px', t: r.n + ', ' + r.ora + ', ' + r.tipo })),
      flt: [], luna: { x: pc('23:10'), w: lp('23:10', '06:30'), l: 'Luna 38%' }, vel: { x: pc('02:00'), w: lp('02:00', '06:30'), l: '! velature' },
      ore: ['19:00', '21:00', '23:00', '01:00', '03:00', '05:00'].map(h => ({ h, x: pc(h) })), ora: null, alto: '128px' };
    const tipi = Object.entries(TIPO).map(([l, c]) => ({ l, c }));
    return { righe, linea, tipi, sint: '10 oggetti, fino a 20 · 4 a ora fissa, 6 flessibili · 3 a cadenza' };
  })();

  return { OGG, notte, corso, finita, ricerca, ore, CAMERA };
})();
