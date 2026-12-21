/** I testi del **guscio**: il nome dell'app e le voci della barra.
 *
 * File suo perche' non appartengono a nessuna pagina: vivono in `Layout.tsx`, che le pagine le
 * contiene. Toglierle da `it.ts` gli ha dato aria -- ogni file di testi nuovo gli costa due righe,
 * e il tetto e' vicino -- ma il tetto non era sfondato: e' un riordino, non una riparazione. Le
 * voci ci sono **tutte**, anche quelle delle pagine che non esistono ancora: la barra ne mostra
 * solo quelle nate (`docs/domini/navigazione.md`).
 *
 * `app.title` porta lo stesso valore in ogni lingua: e' il nome del prodotto, cioe' identita' che
 * non si traduce. Vive nel dizionario lo stesso, perche' una sola regola -- ogni testo passa da
 * `t()` -- e' piu' facile da tenere di una regola con un'eccezione.
 */
export const itGuscio = {
  "app.title": "AstroLog",
  "nav.unknown": "Pagina sconosciuta",
  "notFound.title": "Pagina non trovata",
  "notFound.why":
    "L'indirizzo non corrisponde a nessuna pagina.",
  "notFound.home": "Torna alla Dashboard",
  "lazy.failed": "Questa pagina non si \u00e8 caricata",
  "lazy.failed.why": "Pu\u00f2 succedere se la rete si \u00e8 interrotta o l'app \u00e8 stata aggiornata.",
  "soon.title": "{pagina}: non ancora disponibile",
  "soon.why": "Questa pagina sar\u00e0 disponibile in una prossima versione.",
  "frame.skip": "Vai al contenuto",
  "frame.more": "Altro",
  "nav.home": "Dashboard",
  "nav.archive": "Archivio",
  "nav.nights": "Notti",
  "nav.gear": "Attrezzatura",
  "nav.stats": "Statistiche",
  "nav.review": "Da confermare",
  "nav.planner": "Planner",
  "nav.projects": "Progetti",
  "nav.weather": "Meteo",
  "nav.settings": "Impostazioni",
  // Cerca (Ricerca.tsx, tavola Cerca v77): il dialogo, il campo, l'aiuto, le note, i gruppi.
  "search.open": "Cerca",
  "search.label": "Cerca oggetto, notte, attrezzatura, sito o pagina",
  "search.found": "Trovati",
  "search.help": "Si cercano",
  "search.help.objects.e": "m31, NGC 224, Veil",
  "search.help.nights.e": "25/9, settembre",
  "search.help.settings.e": "Bortle, Meteoblue",
  "search.note.empty":
    "L'archivio \u00e8 vuoto: oggetti, notti, attrezzatura e siti arrivano con la prima scansione. Intanto si trovano le pagine.",
  "search.note.scan": "Scansione in corso, {pct}%: quello che non \u00e8 ancora stato letto non si trova.",
  "search.note.scan.nopct": "Scansione in corso: quello che non \u00e8 ancora stato letto non si trova.",
  "search.project.goal": "{gruppo} \u00b7 {fatte} di {di}",
  "search.set.theme.w": "modo, accento, chiaro, scuro",
  "search.planner": "Planner \u2197",
  "search.planner.aria": "Apri {nome} nel Planner",
  "search.group.pages": "pagine",
  "search.why.objects": "con questi oggetti",
  // Le voci delle Impostazioni che si cercano: il nome e, nascoste, altre parole che le trovano.
  "search.set.coords": "Coordinate del sito",
  "search.set.bortle.w": "cielo, SQM",
  "search.set.default": "Sito predefinito",
  "search.set.folders.w": "NAS",
  "search.set.astap.w": "catalogo, D50, D80, plate solving",
  "search.set.moon": "Regola della Luna",
  "search.set.moon.w": "banda larga, fase",
  "search.set.planner": "Soglie del Planner",
  "search.set.planner.w": "altezza minima, ore visibili, distanza dalla Luna",
  "search.set.night": "Tempi della notte",
  "search.set.night.w": "piano della notte, avvio, fine, flip, flat, temperatura della camera",
  "search.set.services.w": "chiavi",
  "search.nothing": "Nessun risultato per \u00ab{q}\u00bb.",
  "search.none": "Niente per \u00ab{q}\u00bb.",
  "search.searching": "Cerco\u2026",
  "search.nothing.why": "Qui si cercano oggetti, notti, attrezzatura, siti e pagine.",
  "search.keys.choose": "\u2191 \u2193 scegli",
  "search.keys.open": "Invio apre",
  "search.keys.close": "Esc chiude",
  "search.key.enter": "Invio",
  "search.key.esc": "Esc",
  "search.key.shortcut": "Ctrl K",
  "search.key.shortcut.mac": "\u2318 K",
}
