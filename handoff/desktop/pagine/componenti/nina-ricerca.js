// AstroLog · plugin N.I.N.A., la Ricerca (v87, 7/12/2026): dati di prova e conti. Lo usano Ricerca NINA A e Ricerca NINA B.
// Parole di AstroLog: «oggetto», mai «bersaglio». Il piano lo fa AstroLog; il plugin lo esegue. Stessa notte del Deep sky: buio 18:41 → 05:52, Luna 38% dalle 23:10, velature dalle 02.
window.ALninaR = (() => {
  const T0 = 18 * 60, LUNGO = 750; // 18:00 → 06:30
  const mm = s => { const [h, m] = s.split(':').map(Number); let t = h * 60 + m; if (t < 12 * 60) t += 1440; return t - T0; };
  const pc = s => (mm(s) / LUNGO * 100).toFixed(2) + '%', lp = (a, b) => (Math.max(mm(b) - mm(a), 5) / LUNGO * 100).toFixed(2) + '%';
  const ore = min => { const h = Math.floor(min / 60), m = Math.round(min % 60); return h ? h + ' h' + (m ? ' ' + String(m).padStart(2, '0') : '') : m + ' min'; };
  // Tipi coi colori di AstroLog (token del foglio); la campagna AAVSO e' nuova (v87)
  const TIPI = { neo: ['NEO', 'var(--tipo-neo)'], exo: ['esopianeta', 'var(--tipo-exo)'], evento: ['evento', 'var(--tipo-evento)'], ecl: ['minimo', 'var(--tipo-ecl)'],
    aavso: ['campagna', 'var(--tipo-aavso)'], var: ['variabile', 'var(--tipo-var)'], sn: ['supernova', 'var(--tipo-sn)'] };
  const FIL = { R: ['R', 'var(--filtro-5)'], V: ['V', 'var(--filtro-v)'], B: ['B', 'var(--filtro-4)'], C: ['Trasparente', 'var(--filtro-trasparente)'] };
  const O0 = [
    { id: 'neo', t: 'neo', n: '2026 XA4', a: '18:50', b: '19:20', fissa: false, f: 'C', cosa: 'C 80 × 20 s · segue l’oggetto', nota: 'Si muove di 1,8′ al minuto: il plugin ricentra oltre 2′.',
      det: [['Designazione', '2026 XA4'], ['Codice osservatorio', 'X00 (di prova)'], ['Magnitudine', '17,9'], ['Moto', '1,8′ al minuto verso sud-est'], ['Pose e centro', 'li calcola AstroLog']],
      corso: ['fatto', 'ricentrato 3 volte · ultimo alle 19:04'], fine: ['fatto', '80 × 20 s', 'ricentrato 3 volte'] },
    { id: 'tr', t: 'exo', n: 'TrES-3 b', a: '19:29', b: '22:47', fissa: true, f: 'R', cosa: 'R · 60 s stimati, corretti sulla stella · serie senza interruzioni', nota: 'Transito intero con la base: buono per la curva.',
      det: [['Ingresso', '20:29'], ['Metà', '21:08'], ['Uscita', '21:47'], ['Profondità', '2,7%'], ['Base', '1 h prima dell’ingresso e dopo l’uscita'], ['Posa', '60 s stimati da AstroLog: prima della serie 2–5 pose di prova sulla stella, finché il picco arriva al 60% della saturazione']],
      ing: '20:29', usc: '21:47', mer: '21:58', avv: [{ t: 'Passa il meridiano alle 21:58, nella base:', s: 'il flip interrompe la serie per qualche minuto.' }],
      corso: ['adesso', 'serie dalle 19:29 · uscita alle 21:47'], fine: ['fatto', '268 × 42 s', 'posa fissata a 42 s (AstroLog 60 s) · flip alle 21:58, 4 min fermi nella base'] },
    { id: 'ev', t: 'evento', n: 'Occultazione di (319) Leona', a: '22:53', b: '22:56', fissa: true, f: '', cosa: 'N.I.N.A. si ferma e aspetta la fine dell’evento', nota: 'Dal modo Eventi: video a 50 fotogrammi al secondo.',
      det: [['Stella', 'TYC 1878-01123-1 (di prova)'], ['Durata attesa', '12 s'], ['N.I.N.A.', 'non riprende: si ferma'], ['N.I.N.A.', 'aspetta fino alle 22:56, poi passa all’oggetto dopo']],
      corso: ['dopo', 'N.I.N.A. fermo per l’evento · riparto alle 22:56'], fine: ['fatto', 'a video', 'N.I.N.A. ha aspettato 3 min'] },
    { id: 'min', t: 'ecl', n: 'AR Lac', a: '23:10', b: '01:15', fissa: true, f: 'V', cosa: 'V · 45 s stimati, corretti sulla stella · serie senza interruzioni', nota: 'Minimo previsto alle 00:12; O-C recente +3 min.',
      det: [['Minimo', '00:12'], ['O-C', '+3 min'], ['Serie', 'minimo ± 1 h'], ['Posa', '45 s stimati, corretti sulla stella come per il transito']],
      mer: '00:05', avv: [{ t: 'Passa il meridiano alle 00:05, durante il minimo:', s: 'il flip taglia la serie.' }],
      corso: ['dopo', 'serie dalle 23:10 · minimo alle 00:12'], fine: ['fatto', '158 × 45 s', 'flip alle 00:05: 4 min persi vicino al minimo'] },
    { id: 'aavso', t: 'aavso', n: 'RS Oph', a: '01:30', b: '02:30', fissa: false, f: 'V', cosa: 'ogni 2 min: V 1 × 30 s', nota: 'Campagna AAVSO: le tacche perse non si recuperano.', tacche: 30,
      det: [['AUID', '000-BBR-533 (di prova)'], ['Cadenza', 'ogni 2 min per 1 h · 30 tacche'], ['A ogni tacca', 'V 1 × 30 s']],
      corso: ['dopo', '30 tacche dalle 01:30'], fine: ['fatto', '24 di 30 tacche · V 30 s', '6 tacche perse dopo le 02:18: velature'] },
    { id: 'var', t: 'var', n: 'SS Cyg', a: '03:00', b: '03:21', fissa: false, f: 'V', cosa: 'V 3 × 60 s · B 3 × 90 s', nota: 'In quiescenza da 40 giorni: AstroLog la tiene d’occhio.',
      det: [['Magnitudine', '12,1 V'], ['Pose', 'V 3 × 60 s, poi B 3 × 90 s'], ['Finestra', 'flessibile, fra le 02:40 e le 04:00']],
      corso: ['dopo', ''], fine: ['saltato', '—', 'velature dalle 02:40: AstroLog l’ha tolta alle 02:52'] },
    { id: 'sn', t: 'sn', n: 'SN 2026ach', a: '04:00', b: '04:10', fissa: false, f: 'C', cosa: 'C 4 × 120 s', nota: 'In NGC 2403, mag 15,8: in calo.',
      det: [['Galassia', 'NGC 2403'], ['Magnitudine', '15,8'], ['Pose', 'C 4 × 120 s']],
      corso: ['dopo', ''], fine: ['fatto', '4 × 120 s', ''] }
  ];
  const conta = { neo: 0, exo: 0, evento: 0, ecl: 0, aavso: 0, var: 0, sn: 0 }; O0.forEach(o => conta[o.t]++);
  const ST = { fatto: ['fatto', 'spunta', 'var(--buono-testo)'], adesso: ['adesso', 'punto', 'var(--accento)'], dopo: ['dopo', '', 'var(--tenue)'], saltato: ['saltato', 'croce', 'var(--incerto-testo)'] };

  // o: { aperto: id, scelto: id, tolti: {}, corso: bool, fine: bool, corsie: bool }
  const notte = (o = {}) => {
    const tolti = o.tolti || {};
    // In corso lo stato viene dall'ora (o.ora): fatto se finito, adesso se dentro la sua finestra, dopo se non e' cominciato
    const oraM = o.corso ? mm(o.ora || '21:20') : null;
    const stDi = x => o.fine ? x.fine[0] : o.corso ? (mm(x.b) <= oraM ? 'fatto' : mm(x.a) <= oraM ? 'adesso' : 'dopo') : '';
    const subDi = (x, st) => o.fine ? x.fine[2] : !o.corso ? '' : x.id === 'neo' ? 'ricentrato 3 volte · ultimo alle 19:04' : x.id === 'tr' ? (st === 'fatto' ? '268 pose da 42 s' : 'serie dalle 19:29 · uscita alle 21:47') : x.id === 'ev' ? (st === 'fatto' ? 'N.I.N.A. ha aspettato la fine' : 'N.I.N.A. fermo per l’evento · riparto alle 22:56') : x.id === 'min' ? (st === 'fatto' ? '158 pose da 45 s' : 'serie dalle 23:10 · minimo alle 00:12') : x.id === 'aavso' ? (st === 'adesso' ? 'tacca 7 di 30' : '30 tacche dalle 01:30') : '';
    const oggetti = O0.map((x, i) => { const T = TIPI[x.t], dentro = !tolti[x.id], st = stDi(x), S = ST[st] || null;
      return { ...x, det: x.det.map(([k, v]) => ({ k, v })), i, tl: T[0], c: T[1], ora: x.a + ' → ' + x.b, modo: x.fissa ? 'ora fissa' : 'flessibile', dur: ore(mm(x.b) - mm(x.a)), dentro,
        aperto: o.aperto === x.id, scelto: o.scelto === x.id, bordo: i ? '1px solid var(--linea)' : 'none', fl: x.f ? FIL[x.f][0] : '', fc: x.f ? FIL[x.f][1] : 'transparent',
        stL: S ? S[0] : '', stI: S ? S[1] : '', stC: S ? S[2] : '', stSub: subDi(x, st), poseFine: x.fine[1], nota: o.offline ? '' : x.nota, avv: o.offline ? [] : (x.avv || []),
        chipL: dentro ? 'Dentro' : 'Fuori', chipBg: dentro ? 'var(--accento-14)' : 'transparent', chipFg: dentro ? 'var(--accento)' : 'var(--tenue)', chipBd: dentro ? 'none' : 'inset 0 0 0 1.5px var(--linea)', onS: String(dentro),
        opac: dentro ? 1 : 0.4 }; });
    // Linea del tempo: un blocco per oggetto col colore del tipo; transito con la base piu' chiara e ingresso e uscita; campagna a tacche; evento a righe
    const pezzi = x => { const c = TIPI[x.t][1], salta = o.fine && x.fine[0] === 'saltato', base = { op: x.dentro ? 1 : 0.3, bd: salta ? 'inset 0 0 0 1.5px ' + c : 'none' };
      if (x.ing) return [{ ...base, x: pc(x.a), w: lp(x.a, x.ing), bg: c, op: base.op * 0.45 }, { ...base, x: pc(x.ing), w: lp(x.ing, x.usc), bg: c }, { ...base, x: pc(x.usc), w: lp(x.usc, x.b), bg: c, op: base.op * 0.45 }];
      const bg = salta ? 'transparent' : x.t === 'evento' ? 'repeating-linear-gradient(135deg,' + c + ' 0 3px,transparent 3px 6px)' : x.t === 'aavso' ? 'repeating-linear-gradient(90deg,' + c + ' 0 1.5px,transparent 1.5px calc(100% / ' + x.tacche + '))' : c;
      return [{ ...base, x: pc(x.a), w: lp(x.a, x.b), bg }]; };
    const corsie = !!o.corsie, rowH = corsie ? 22 : 24, gap = corsie ? 8 : 0, y0 = 26;
    const ordineC = ['neo', 'exo', 'evento', 'ecl', 'aavso', 'var', 'sn'];
    const righe = corsie ? ordineC.map((t, i) => ({ t, lab: TIPI[t][0], c: TIPI[t][1], top: (y0 + i * (rowH + gap)) + 'px' })) : [{ t: '*', lab: '', c: '', top: y0 + 'px' }];
    const items = oggetti.flatMap(x => { const r = corsie ? ordineC.indexOf(x.t) : 0, top = y0 + r * (rowH + gap);
      return pezzi(x).map(p => ({ ...p, top: top + 'px', h: rowH + 'px', t: x.n + ', ' + x.tl + ', ' + x.ora + (x.dentro ? '' : ', fuori'), id: x.id, sel: x.scelto ? '0 0 0 2px var(--accento)' : 'none' })); });
    const tocchi = oggetti.map(x => { const r = corsie ? ordineC.indexOf(x.t) : 0, top = y0 + r * (rowH + gap), m = (mm(x.a) + mm(x.b)) / 2;
      return { id: x.id, t: x.n + ', ' + x.tl + ', ' + x.ora, cx: (m / LUNGO * 100).toFixed(2) + '%', w: 'max(24px, ' + lp(x.a, x.b) + ')', top: (top - 4) + 'px', h: (rowH + 8) + 'px', cur: x.scelto ? 'true' : undefined }; });
    const rowsH = righe.length * rowH + (righe.length - 1) * gap, yL = y0 + rowsH + 10;
    const segni = oggetti.filter(x => x.ing).flatMap(x => { const top = y0 + (corsie ? ordineC.indexOf(x.t) * (rowH + gap) : 0);
      return [['ingresso', x.ing], ['uscita', x.usc]].map(([l, h]) => ({ x: pc(h), top: (top - 3) + 'px', h: (rowH + 6) + 'px', l: l + ' ' + h, lt: (top + rowH + 2) + 'px', vis: corsie })); });
    const mer = oggetti.filter(x => x.mer).map(x => ({ x: pc(x.mer), l: 'meridiano ' + x.mer }));
    const linea = { aria: 'La notte della Ricerca: ' + oggetti.map(x => x.n + ' ' + x.ora).join('; ') + '; Luna al 38% dalle 23:10',
      corsie, righe, items, tocchi, segni, mer, altoTrack: (yL + 40) + 'px', y0: (y0 - 4) + 'px', rowsH: (rowsH + 8) + 'px',
      crep1: { x: '0%', w: pc('18:41') }, crep2: { x: pc('05:52'), w: (100 - mm('05:52') / LUNGO * 100).toFixed(2) + '%' },
      luna: { x: pc('23:10'), w: lp('23:10', '06:30'), top: yL + 'px', lt: (yL + 10) + 'px', l: 'Luna 38%' }, vel: { x: pc('02:00'), w: lp('02:00', '06:30'), l: '! velature' },
      ore: ['19:00', '21:00', '23:00', '01:00', '03:00', '05:00'].map(h => ({ h, x: pc(h) })), ora: o.corso ? { x: pc(o.ora || '21:20'), h: o.ora || '21:20' } : null };
    const dentro = oggetti.filter(x => x.dentro), fisse = dentro.filter(x => x.fissa).length;
    const cnt = {}; dentro.forEach(x => cnt[x.t] = (cnt[x.t] || 0) + 1);
    const sintesi = dentro.length + ' oggetti · ' + fisse + ' a ora fissa · ' + ordineC.filter(t => cnt[t]).map(t => cnt[t] + ' ' + TIPI[t][0]).join(' · ');
    const legenda = ordineC.map(t => ({ l: TIPI[t][0], c: TIPI[t][1], forma: t === 'evento' ? 'repeating-linear-gradient(135deg,' + TIPI[t][1] + ' 0 2px,transparent 2px 4px)' : t === 'aavso' ? 'repeating-linear-gradient(90deg,' + TIPI[t][1] + ' 0 1.5px,transparent 1.5px 4px)' : TIPI[t][1] }));
    return { oggetti, linea, sintesi, sotto: 'Fotometria senza dithering né autofocus durante le serie · Start lo premi tu, nel Sequencer avanzato', legenda,
      avvisi: o.offline || o.pulita ? [] : [{ rosso: true, t: 'Il filtro V non è associato a nessun filtro della ruota.', s: 'Associalo nella tabella dei filtri delle opzioni del plugin: senza, la sequenza non si crea.', az: 'Apri le opzioni del plugin' },
               { rosso: false, t: 'Senza cartella, i frame di ricerca finiscono nella cartella del Deep sky.', s: 'Scegline una nelle opzioni del plugin, sezione Ricerca.', az: 'Scegli la cartella' }] };
  };

  // La notte in corso: quattro momenti, uno per tipo che ha uno stato suo (Adesso sopra la linea del tempo)
  const frac = (a, b, h) => ((mm(h) - mm(a)) / (mm(b) - mm(a)) * 100).toFixed(1) + '%';
  const CORSO = {
    '21:20': { tipo: 'serie', n: 'TrES-3 b', tl: 'esopianeta', c: 'var(--tipo-exo)', f: 'R', fc: 'var(--filtro-5)', ultima: '21:19 · picco 61% · HFR 2,4 px',
      grande: 'posa fissata a 42 s (AstroLog 60 s) · picco 61%', sub: '150 pose · la serie continua fino alle 22:47 · meridiano alle 21:58, nella base',
      serie: { a: '19:29', b: '22:47', base1: { x: '0%', w: frac('19:29', '22:47', '20:29') }, tr: { x: frac('19:29', '22:47', '20:29'), w: ((mm('21:47') - mm('20:29')) / (mm('22:47') - mm('19:29')) * 100).toFixed(1) + '%' },
        base2: { x: frac('19:29', '22:47', '21:47'), w: ((mm('22:47') - mm('21:47')) / (mm('22:47') - mm('19:29')) * 100).toFixed(1) + '%' }, ora: frac('19:29', '22:47', '21:20'), mer: frac('19:29', '22:47', '21:58'),
        segni: [['ingresso 20:29', '20:29'], ['uscita 21:47', '21:47']].map(([l, h]) => ({ l, x: frac('19:29', '22:47', h) })) },
      riquadro: 'serie 150 · uscita alle 21:47', avvio: 'Avviata alle 18:47', invii: '231 pose inviate ad AstroLog, nessuna in attesa' },
    '19:04': { tipo: 'neo', n: '2026 XA4', tl: 'NEO', c: 'var(--tipo-neo)', f: 'Trasparente', fc: 'var(--filtro-trasparente)', ultima: '19:04 · 20 s · HFR 2,2 px',
      grande: 'ricentrato 3 volte · ultimo alle 19:04', sub: 'posa 42 di 80 · si muove di 1,8′ al minuto: ricentra oltre 2′', pose: { pct: '52%', l: '42 di 80' },
      riquadro: 'ricentrato 3 volte · posa 42 di 80', avvio: 'Avviata alle 18:47', invii: '42 pose inviate ad AstroLog, nessuna in attesa' },
    '22:54': { tipo: 'evento', n: 'Occultazione di (319) Leona', tl: 'evento', c: 'var(--tipo-evento)', f: '', fc: 'transparent', ultima: '22:47 · TrES-3 b, ultima della serie',
      grande: 'N.I.N.A. fermo per l’evento · riparto alle 22:56', sub: 'N.I.N.A. aspetta, poi passa ad AR Lac', attesa: { pct: frac('22:53', '22:56', '22:54'), a: '22:53', b: '22:56' },
      riquadro: 'evento · riparto alle 22:56', avvio: 'Avviata alle 18:47', invii: '348 pose inviate ad AstroLog, nessuna in attesa' },
    '01:42': { tipo: 'campagna', n: 'RS Oph', tl: 'campagna', c: 'var(--tipo-aavso)', f: 'V', fc: 'var(--filtro-v)', ultima: '01:40 · V 30 s · picco 48%',
      grande: 'tacca 7 di 30', sub: '5 fatte · 1 persa (01:34, nuvola) · 23 mancano · ogni 2 min fino alle 02:30',
      tacche: Array.from({ length: 30 }, (_, k) => k < 6 ? (k === 2 ? 'persa' : 'fatta') : k === 6 ? 'adesso' : 'manca').map(st => ({ st, bg: st === 'fatta' ? 'var(--tipo-aavso)' : st === 'adesso' ? 'var(--accento)' : 'transparent', bd: st === 'persa' ? 'inset 0 0 0 1.5px var(--incerto-testo)' : st === 'manca' ? 'inset 0 0 0 1.5px var(--linea)' : 'none', x: st === 'persa' })),
      riquadro: 'tacca 7 di 30 · 1 persa', avvio: 'Avviata alle 18:47', invii: '508 pose inviate ad AstroLog, 1 in attesa: ritento fra 30 s' }
  };
  const corso = CORSO['21:20'];
  const fine = { titolo: 'Finita alle 04:10 · avviata alle 18:47', grande: '6 oggetti fatti · 1 saltato', sub: '534 pose e un video · tutte inviate ad AstroLog' };
  return { notte, corso, CORSO, fine, TIPI, FIL: { R: '#ff7a45', V: '#e8c547', B: '#4a78f0', C: '#dfe4ee' } };
})();
