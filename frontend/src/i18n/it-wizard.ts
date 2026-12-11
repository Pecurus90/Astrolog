/**
 * I testi del **primo avvio**, italiani.
 *
 * Stanno in un file loro perche' sono un terzo di tutto il dizionario: il primo avvio e' la
 * schermata che parla di piu' -- ogni passo dice cosa chiede e perche' -- e chi va a correggere
 * una di quelle frasi non deve scorrere i testi di tutte le altre pagine per trovarla.
 */
export const itWizard = {
  "wizard.passo": "Passo {n} di {tot}",
  "wizard.name.why": "Usato per intestare le statistiche.",
  "wizard.name.placeholder": "Nome",
  "wizard.closed.title": "Primo avvio completato",
  "wizard.closed.folders": "Cartelle",
  "wizard.closed.noFolders": "Nessuna",
  "wizard.closed.scanStarted": "scansione avviata",
  "wizard.closed.seeing": "Seeing",
  "wizard.closed.key": "Chiave salvata",
  "wizard.closed.noKey": "Senza chiave",
  "wizard.closed.open": "Apri AstroLog",
  "wizard.site.searchGroup": "Cerca per nome",
  "wizard.site.manualWhy": "Si scrivono anche senza rete.",
  "wizard.site.none.title": "Nessun risultato",
  "wizard.site.none.text": "Controlla il nome o la connessione, oppure inserisci le coordinate.",
  "wizard.folders.atLeast.short": "almeno {n} file FITS",
  "wizard.folders.subfolders": "Sottocartelle",
  "wizard.services.where": "Come ottenere una chiave ↗", // glifo-ok: freccia della tavola
  "wizard.solver.foundNoDatabase": "ASTAP trovato, catalogo mancante",
  // D50 per ADR 0036 (manuale: copre 0,2-10 gradi), testo della tavola v82
  "wizard.solver.which": "Catalogo consigliato: D50, nella stessa cartella di ASTAP; D80 per i campi molto stretti.",
  "wizard.site.failedTitle": "Sito non salvato",
  "wizard.folders.intro": "Indica una cartella: vengono lette anche le sottocartelle. Se ne possono aggiungere pi\u00f9 di una.",
  "wizard.folders.introNas": "L'app \u00e8 in un container e vede percorsi diversi da quelli del computer. Seleziona la cartella dall'elenco.",
  "wizard.folders.open": "Apri",
  // Il nome per chi ascolta e per chi comanda a voce: venti cartelle in elenco sono venti
  // bottoni che si chiamano tutti "Apri", e "clicca Notti" non trova niente. Comincia con la
  // parola che si vede, cosi' chi la pronuncia la ritrova.
  "wizard.folders.openOne": "Apri {nome}",
  "wizard.folders.pathHelp": "Percorso interno al container, non quello del computer.",
  "wizard.folders.browseFailedTitle": "Elenco delle cartelle non disponibile",
  "wizard.solver.intro": "ASTAP non \u00e8 installato. \u00c8 il programma che identifica il campo inquadrato dalle stelle (plate solving). Si pu\u00f2 installare anche dopo.",
  "wizard.solver.state": "Non trovato",
  "wizard.solver.state.noDatabase": "Catalogo mancante",
  "wizard.solver.introNoDatabase":
    "ASTAP \u00e8 installato, ma manca il catalogo stellare. Si scarica a parte, anche dopo.",
  "wizard.title": "Primo avvio",
  "wizard.steps": "I passi del primo avvio",
  // what a step's sign says in words: under the name, and for whoever listens
  "wizard.mark.done": "fatto",
  "wizard.mark.skipped": "saltato",
  "wizard.mark.here": "passo attuale",
  "wizard.mark.later": "da fare",
  "wizard.theme.why": "Come si vede l'app. Si cambia quando si vuole dalle Impostazioni.",
  "wizard.unreachable.text": "Le impostazioni non si leggono. Nessun dato è cambiato.", // glifo-ok: testo della tavola
  "wizard.solver.state.found": "Trovato",
  "wizard.closed.why": "Tutto si cambia dalle Impostazioni.",
  "wizard.closed.notStarted": "La scansione non è partita: si avvia da Scansiona, nel menu dell'ingranaggio.", // glifo-ok: testo della tavola
  "wizard.step.site": "Sito di osservazione",
  "wizard.step.folders": "Cartelle",
  "wizard.step.services": "Seeing (Meteoblue)",
  "wizard.services.why": "Con una chiave Meteoblue il seeing \u00e8 disponibile ora per ora, per sette notti. Senza chiave il resto del meteo funziona. Si pu\u00f2 aggiungere dalle Impostazioni.",
  "wizard.skip": "Salta",
  "wizard.next": "Avanti",
  "wizard.back": "Indietro",
  "wizard.reassure": "Tutti i passi sono facoltativi.",
  "wizard.done": "Fine",
  "wizard.name.label": "Nome",
  "wizard.name.hint": "Facoltativo.",
  "wizard.site.why": "Serve a calcolare le notti e l'altezza degli oggetti. Altri siti si aggiungono dalle Impostazioni.",
  "wizard.folders.choose": "Scegli una cartella",
  "wizard.folders.up": "Cartella superiore",
  "wizard.folders.useThis": "Seleziona cartella",
  "wizard.folders.backToRoot": "Cartella dei dati",
  "wizard.folders.browseFailed": "Inserisci il percorso.",
  "wizard.folders.added": "Cartelle aggiunte",
  "wizard.folders.failed": "Cartella non aggiunta",
}
