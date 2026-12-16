// Icone a tratto 24x24, una casa sola: il pezzo Icona (svg.al-icona con use href="#ico-nome").
// Il foglio dei simboli entra nella pagina una volta; tema.js carica questo file.
window.ALicone = (function () {
  const I = {
    spunta: '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    croce: '<path d="M6 6l12 12M18 6L6 18"/>',
    piu: '<path d="M12 6v12M6 12h12"/>',
    meno: '<path d="M6 12h12"/>',
    destra: '<path d="M9 5.5l6.5 6.5L9 18.5"/>',
    sinistra: '<path d="M15 5.5L8.5 12 15 18.5"/>',
    giu: '<path d="M5.5 9l6.5 6.5L18.5 9"/>',
    'su-destra': '<path d="M7 17L17 7M9 7h8v8"/>',
    lente: '<path d="M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM20 20l-4-4"/>',
    'schermo-intero': '<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>',
    avvia: '<path d="M8 5v14l11-7z" fill="currentColor" stroke="none"/>',
    punto: '<circle cx="12" cy="12" r="6" fill="currentColor" stroke="none"/>',
    anello: '<circle cx="12" cy="12" r="7" stroke-dasharray="30 14"/>',
    luna: '<path d="M19 14.5A7.5 7.5 0 0 1 9.5 5a7.5 7.5 0 1 0 9.5 9.5z" fill="currentColor" stroke="none"/>',
    stella: '<path d="M12 3.5l2.5 5.6 6 .6-4.5 4 1.3 6-5.3-3.1-5.3 3.1 1.3-6-4.5-4 6-.6z" fill="currentColor" stroke="none"/>',
    oggetto: '<path d="M12 3l2.2 5.4 5.8.5-4.4 3.8 1.4 5.7L12 15.4l-5 3 1.4-5.7L4 8.9l5.8-.5z"/>',
    lucchetto: '<rect x="5" y="11" width="14" height="9.5" rx="2" fill="currentColor" stroke="none"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>',
    rotatore: '<path d="M19 12a7 7 0 1 1-2.05-4.95M19 4.5V8h-3.5"/>',
    avviso: '<path d="M12 3.5l9.5 16.5h-19z" fill="currentColor" stroke="none"/><path d="M12 10v4.5M12 17.5v.1" stroke="var(--carta)" stroke-width="2.2"/>',
    meridiano: '<path d="M12 3v18" stroke-dasharray="3 3"/><path d="M7 8l5-4 5 4"/>',
    filtri: '<path d="M4 7h10M18 7h2M4 17h4M12 17h8"/><circle cx="16" cy="7" r="2"/><circle cx="10" cy="17" r="2"/>',
    tema: '<path d="M12 3a9 9 0 1 0 0 18V3z"/>',
    sole: '<path d="M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
    ottica: '<path d="M2.8 11.2l12.6-4.4 1.4 4-12.6 4.4zM15.4 6.8l3.6-1.2 1.9 5.3-3.6 1.3M2.4 11.4l-.6.2.9 2.6.6-.2M9 13.6l-2.6 7.2M10.6 13l3 7.8M5.6 20.8h9"/>',
    camera: '<path d="M3.5 12a8.5 8.5 0 1 0 17 0a8.5 8.5 0 1 0 -17 0M6 12a6 6 0 1 0 12 0a6 6 0 1 0 -12 0M9.9 9.8h4.2a0.5 0.5 0 0 1 0.5 0.5v3.4a0.5 0.5 0 0 1 -0.5 0.5h-4.2a0.5 0.5 0 0 1 -0.5 -0.5v-3.4a0.5 0.5 0 0 1 0.5 -0.5zM12 1.8v1.7M12 20.5v1.7"/>',
    'cerchio-spunta': '<path d="M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM8 12l3 3 5-6"/>',
    impostazioni: '<path d="M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6zM19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/>',
    posizione: '<path d="M12 21s7-6.3 7-11.5A7 7 0 0 0 5 9.5C5 14.7 12 21 12 21zM12 7.5a2 2 0 1 0 0 4 2 2 0 0 0 0-4z"/>',
    orologio: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    'senza-carta': '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18M5 5l14 14"/>'
  };
  const metti = () => {
    if (document.getElementById('al-icone')) return;
    const box = document.createElement('div');
    box.innerHTML = '<svg id="al-icone" class="al-icone" width="0" height="0" aria-hidden="true">' + Object.keys(I).map(k => '<symbol id="ico-' + k + '" viewBox="0 0 24 24">' + I[k] + '</symbol>').join('') + '</svg>';
    document.body.appendChild(box.firstChild);
  };
  if (document.body) metti(); else document.addEventListener('DOMContentLoaded', metti);
  return I;
})();
