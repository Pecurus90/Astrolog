// A board that follows the window width keeps it in state.w (board._rs reads it again), until it unmounts.
window.ALlarghezza = (board) => {
  const rs = board._rs = () => board.setState({ w: window.innerWidth });
  const own = board.componentWillUnmount;
  window.addEventListener('resize', rs);
  board.componentWillUnmount = () => { window.removeEventListener('resize', rs); if (own) own.call(board); };
};

// Shared scripts of the boards, loaded once; a board waits for them, then redraws.
// ALpronto(board, more, then): base scripts plus `more`; `then` runs once ready, default a redraw.
window.ALpronto = (() => {
  const BASE = /\/componenti\/[^/]*$/.test(location.pathname) ? './' : './componenti/';
  const GLOBALS = {
    'tema.js': ['AL'], 'soglie.js': ['ALsoglie'], 'catalogo.js': ['ALcat', 'ALnome'], 'dati.js': ['ALdati'],
    'dati-cielo.js': ['ALcielo'], 'cupola.js': ['ALcupola'], 'grafico.js': ['ALgrafico'], 'dati-statistiche.js': ['ALstat'],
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
