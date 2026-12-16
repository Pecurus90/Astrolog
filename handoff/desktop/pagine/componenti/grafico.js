// AstroLog · il Grafico della notte, un pezzo solo (piano 44.3.2.8.1): fondo del buio, griglia, curve, cursore e punto.
// Le tavole che disegnano in script lo chiamano al posto di scriversi il proprio; aspetto nel foglio (al-grafico-notte).
window.ALgrafico = (function () {
  const ce = (...a) => React.createElement(...a);
  const GRIGLIA = [10, 102.5, 195];
  const DRAW = r => ({ pathLength: 1, strokeDasharray: 1, style: { animation: 'alDraw .8s cubic-bezier(.3,.6,.2,1) ' + (r || 0) + 's both' } });
  const FADE = r => ({ style: { animation: 'alFade .6s ease-out ' + (r || 0) + 's both' } });
  const moto = (anima, r) => anima === 'disegna' ? DRAW(r) : anima === 'appare' ? FADE(r) : {};
  // Fondo: bande del buio (B.edges, B.lvl 0-4), linee del crepuscolo (B.TW: {x}), griglia orizzontale.
  // o.w, o.h: misure del viewBox (1000 x 200 il grande); o.griglia false nel grafico in riga
  const bande = (B, H) => (B.lvl || []).map((l, k) => ce('rect', { key: 'b' + k, className: 'al-grafico-notte__banda', x: B.edges[k], y: 0, width: B.edges[k + 1] - B.edges[k], height: H, style: { fillOpacity: 'var(--banda-' + l + ')' } }));
  const crepuscoli = (B, H) => (B.TW || []).map(b => ce('line', { key: 't' + b.x, className: 'al-grafico-notte__crepuscolo', x1: b.x, x2: b.x, y1: 0, y2: H, vectorEffect: 'non-scaling-stroke' }));
  const griglia = (W, H) => GRIGLIA.map(y => ce('line', { key: 'g' + y, className: 'al-grafico-notte__griglia', x1: 0, x2: W, y1: y * H / 200, y2: y * H / 200, vectorEffect: 'non-scaling-stroke' }));
  const fondo = (B, o) => {
    const p = o || {}, W = p.w || 1000, H = p.h || 200, b = B || {};
    return [...bande(b, H), ...crepuscoli(b, H), ...(p.griglia === false ? [] : griglia(W, H))];
  };
  // Una curva: d, colore c; principale = 1.75 (seconde 1.25); alone = traccia larga e tenue sotto; tratteggio = serie di confronto
  const linea = o => {
    const w = o.w || (o.principale === false ? 1.25 : 1.75), base = { fill: 'none', stroke: o.c, vectorEffect: 'non-scaling-stroke', strokeLinecap: 'round', strokeLinejoin: 'round' };
    const out = [];
    if (o.alone) out.push(ce('path', { key: o.key + '-a', ...base, d: o.d, strokeWidth: o.principale === false ? 4 : 6, strokeOpacity: 0.14, ...FADE(0.4) }));
    out.push(ce('path', { key: o.key, ...base, d: o.d, strokeWidth: w, ...(o.tratteggio ? { strokeDasharray: '4 4' } : {}), ...(o.tratteggio ? FADE(0.2) : moto(o.anima || 'disegna', o.ritardo)) }));
    return out;
  };
  // Area sotto la curva principale: il suo colore che sfuma verso il fondo
  const area = o => [ce('defs', { key: o.id + '-d' }, ce('linearGradient', { id: o.id, x1: 0, y1: 0, x2: 0, y2: 1 }, ce('stop', { offset: '0%', stopColor: o.c, stopOpacity: 0.32 }), ce('stop', { offset: '100%', stopColor: o.c, stopOpacity: 0 }))),
    ce('path', { key: o.id, d: o.d, fill: 'url(#' + o.id + ')', ...FADE(0.35) })];
  const svg = (key, kids, o) => ce('svg', { key, className: 'al-grafico-notte', viewBox: '0 0 ' + ((o && o.w) || 1000) + ' ' + ((o && o.h) || 200), preserveAspectRatio: 'none', 'aria-hidden': true }, kids);
  // Sopra il disegno: la riga del momento scelto e il punto sul valore (left e top in %)
  const cursore = left => ce('span', { key: 'cur', className: 'al-grafico-notte__cursore', style: { left: left + '%' } });
  const punto = (left, top, c, k, primo) => ce('span', { key: 'p' + k, className: 'al-grafico-notte__punto' + (primo === false ? '' : ' al-grafico-notte__punto--primo'), style: { left: left + '%', top: top + '%', '--grafico-colore': c } },
    ce('span', { className: 'al-grafico-notte__alone' }), ce('span', { className: 'al-grafico-notte__centro' }));
  return { GRIGLIA, DRAW, FADE, fondo, linea, area, svg, cursore, punto };
})();
