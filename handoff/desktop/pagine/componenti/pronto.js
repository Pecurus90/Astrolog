// A component opened alone sits in componenti/: its nested "componenti/X" import means the sibling X.
// Set after the runtime boot, so boot still re-reads its own template.
if (/\/componenti\/[^/]*$/.test(location.pathname)) document.addEventListener('DOMContentLoaded', () => { window.__resources = new Proxy(window.__resources || {}, { get: (o, k) => o[k] ?? (typeof k === 'string' && k.startsWith('./componenti%2F') ? './' + k.slice(15) : undefined) }); });

// A board that follows the window width keeps it in state.w (board._rs reads it again), until it unmounts.
window.ALlarghezza = (board) => {
  const rs = board._rs = () => board.setState({ w: window.innerWidth });
  const own = board.componentWillUnmount;
  window.addEventListener('resize', rs);
  board.componentWillUnmount = () => { window.removeEventListener('resize', rs); if (own) own.call(board); };
};

// A page board that follows the window and lets the board pick its mode (class Component extends
// ALpagina(DCLogic)): valori() draws once the shared scripts are ready; tema() reads props, mode, theme.
window.ALpagina = (Base) => class extends Base {
  state = { w: window.innerWidth, modo: null };
  componentDidMount() { ALlarghezza(this); }
  renderVals() { return ALpronto(this) ? this.valori() : { pronto: false }; }
  tema() {
    const p = this.props, modo = this.state.modo || p.modo || 'scuro';
    return { p, modo, t: AL.tema(modo, p.accento), tel: AL.telefono(AL.formatoScelto(p.formato), this.state.w) };
  }
};

// A states board (class Component extends ALstati(DCLogic)) draws a screen only near the view:
// rif(k) is screen k's ref, state.on[k] says it is drawn.
window.ALstati = (Base) => class extends Base {
  state = { on: {} };
  refs = {}; els = {};
  componentDidMount() {
    this._io = typeof IntersectionObserver !== 'undefined' ? new IntersectionObserver((es) => {
      const add = {}; es.forEach((e) => { if (e.isIntersecting) add[e.target.dataset.k] = true; });
      if (Object.keys(add).length) this.setState((s) => ({ on: { ...s.on, ...add } }));
    }, { rootMargin: '300px' }) : null;
    Object.values(this.els).forEach((el) => this.osserva(el));
    if (!this._io) this.setState({ on: new Proxy({}, { get: () => true }) });
  }
  componentWillUnmount() { if (this._io) this._io.disconnect(); }
  osserva(el) { if (el instanceof Element && this._io && !el._oss) { el._oss = 1; this._io.observe(el); } }
  rif(k) {
    if (!this.refs[k]) this.refs[k] = (el) => { if (!el) return; el.dataset.k = k; this.els[k] = el; this.osserva(el); };
    return this.refs[k];
  }
};

// A component's props, theme and phone flag, read the same way everywhere.
window.ALbase = (board) => {
  const p = board.props;
  return { p, t: AL.tema(p.modo, p.accento), tel: p.formato === 'telefono' };
};

// Pills built from the theme's colours (P = t.pills) get the outcome Pillola reads, in place.
window.ALesiti = (() => {
  const ESITI = ['buona', 'incerta', 'non adatta'];
  const pillola = (o) => o.bg && o.segno !== undefined && o.l !== undefined && !o.es;
  const dentro = (v) => v && typeof v === 'object' && !(typeof Element !== 'undefined' && v instanceof Element);
  const esiti = (o, P, d = 0) => {
    if (!dentro(o) || d > 7) return;
    if (pillola(o)) o.es = ESITI[P.findIndex((p) => p[0] === o.bg)] || 'neutra';
    Object.values(o).forEach((v) => esiti(v, P, d + 1));
  };
  return esiti;
})();

// A page's state: ?stato= in the address wins over the prop.
window.ALstato = (board) => new URLSearchParams(location.search).get('stato') || board.props.stato || '';
// The frame's state for a page state; `carica`: the frame shows the loading too.
window.ALapp = (st, carica) => (st === "errore dell'app" ? 'errore' : carica && st === 'caricamento' ? 'caricamento' : 'normale');
// A page's values (its renderVals0) with the frame's state as appSt.
window.ALtelaio = (board, carica) => ({ ...board.renderVals0(), appSt: ALapp(ALstato(board), carica) });

// Shared scripts of the boards, loaded once; a board waits for them, then redraws.
// ALpronto(board, more, then): base scripts plus `more`; `then` runs once ready, default a redraw.
window.ALpronto = (() => {
  const BASE = /\/componenti\/[^/]*$/.test(location.pathname) ? './' : './componenti/';
  const GLOBALS = {
    'tema.js': ['AL'], 'soglie.js': ['ALsoglie'], 'catalogo.js': ['ALcat', 'ALnome'], 'dati.js': ['ALdati'],
    'dati-cielo.js': ['ALcielo'], 'cupola.js': ['ALcupola'], 'grafico.js': ['ALgrafico'], 'dati-statistiche.js': ['ALstat'], 'dati-ricerca.js': ['ALricerca'],
  };
  const COMMON = ['tema.js', 'soglie.js', 'catalogo.js', 'dati.js'];
  const ready = (files) => files.every((f) => GLOBALS[f].every((g) => window[g]));
  const load = (f) => {
    if (document.querySelector('script[data-al="' + f + '"]')) return;
    const s = document.createElement('script');
    s.src = BASE + f + '?v116';
    s.setAttribute('data-al', f);
    s.async = false;
    document.head.appendChild(s);
  };
  return (board, more = [], then) => {
    const files = COMMON.concat(more);
    if (ready(files)) return true;
    files.forEach(load);
    if (board._alw) return false;
    board._alw = true;
    const wait = () => {
      if (!ready(files)) { setTimeout(wait, 25); return; }
      board._alw = false;
      if (then) then(); else board.forceUpdate();
    };
    wait();
    return false;
  };
})();
