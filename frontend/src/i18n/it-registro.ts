/** I testi del **registro** della Ricerca: la scheda Oggetti, la sua finestra, l'importazione. */
export const itRegistro = {
  "research.tab.tonight": "Stanotte",
  "research.tab.objects": "Oggetti",
  "register.none": "Nessun oggetto di ricerca, ancora.",
  "register.none.why": "Un oggetto compare qui con la prima misura importata.",
  "register.import": "Importa",
  "register.station": "Stazione",
  "register.station.all": "Tutte le stazioni",
  "register.station.with": "{codice} · {sito}", // glifo-ok: testo
  "register.count.one": "oggetto",
  "register.count.many": "oggetti",
  "register.search.example": "Cerca: AR Lac, 2026 XA912…", // glifo-ok: testo
  "register.kind": "Tipo",
  "register.kind.all": "Tutti",
  "register.kind.asteroid.many": "Asteroidi",
  "register.kind.comet.many": "Comete",
  "register.kind.star.many": "Stelle",
  "register.kind.asteroid": "asteroide",
  "register.kind.comet": "cometa",
  "register.kind.star": "stella",
  "register.state": "Stato",
  "register.state.all": "Ogni stato",
  "register.state.confirmed.many": "Confermate",
  "register.state.provisional.many": "Provvisorie",
  "register.state.rejected.many": "Rifiutate",
  "register.state.confirmed": "confermata",
  "register.state.provisional": "provvisoria",
  "register.state.rejected": "rifiutata",
  "register.col.name": "Oggetto",
  "register.col.measures": "Misure",
  "register.col.first": "Prima",
  "register.col.last": "Ultima",
  "register.col.mag": "Mag",
  "register.csv": "Esporta in CSV",
  "register.csv.name": "oggetti-ricerca.csv",
  "register.failed": "Il registro non si legge.",
  "register.loading": "Leggo il registro…", // glifo-ok: testo
  "register.measures.one": "1 misura",
  "register.measures": "{n} misure",
  "register.line.one": "{misure}, la notte del {giorno}",
  "register.line.many": "{misure} in {notti} notti, dal {da} al {a}",
  "register.curve": "Curva di luce",
  "register.curve.in": "Curva di luce · magnitudine {banda}", // glifo-ok: testo
  "register.curve.aria": "Magnitudine {banda}, {misure}: da {chiara} a {debole}",
  "register.curve.none": "Nessuna magnitudine nelle misure di questo oggetto.",
  "register.curve.band": "Filtro",
  "register.curve.point": "{giorno}, {ora}: {mag}",
  "register.curve.fainter": "non vista, più debole di", // glifo-ok: testo
  "register.curve.seen": "le tue misure",
  "register.curve.notSeen": "non vista",
  "register.curve.hour": "{ora} UT",
  "register.data": "Dati",
  "register.data.names": "Altri nomi",
  "register.data.mag": "Magnitudine",
  "register.data.states": "Stato delle misure",
  "register.data.published": "Pubblicate in",
  "register.data.rejected": "Perché rifiutate", // glifo-ok: testo
  "register.words": "I tuoi appunti",
  "register.words.note": "Note",
  "register.words.names": "Altre sigle",
  "register.words.failed": "Appunti non salvati: riprova.",
  "register.join": "È lo stesso oggetto di…", // glifo-ok: testo
  "register.join.choose": "Scegli l’altro oggetto", // glifo-ok: testo
  "register.join.why":
    "Le misure di {uno} e {altro} diventano di un oggetto solo, che tiene tutti e due i nomi. Non si torna indietro.",
  "register.join.do": "Sì, unisci", // glifo-ok: testo
  "register.join.failed": "Oggetti non uniti: riprova.",
  "register.gone": "Questo oggetto non c’è più.", // glifo-ok: testo
  "register.import.title": "Importa misure",
  "register.import.sub": "dal programma con cui misuri",
  "register.import.choose": "Scegli i file",
  "register.import.reading": "Leggo i file…", // glifo-ok: testo
  "register.import.failed": "I file non sono arrivati ad AstroLog: riprova.",
  "register.import.done": "File letti",
  "register.import.new.one": "1 misura nuova",
  "register.import.new": "{n} misure nuove",
  "register.import.known.one": "1 già nel registro", // glifo-ok: testo
  "register.import.known": "{n} già nel registro", // glifo-ok: testo
  "register.import.unread.one": "1 riga non letta",
  "register.import.unread": "{n} righe non lette",
  "register.import.refused": "nessuna misura leggibile",
  "register.import.lines": "Le righe non lette",
  "register.import.moving": "Asteroidi, comete",
  "register.import.moving.what": "MPC 80 colonne, ADES (PSV, XML)",
  "register.import.stars": "Stelle variabili",
  "register.import.stars.what": "file AAVSO Extended",
  "register.import.once": "Una misura già nel registro non si ripete.", // glifo-ok: testo
  "register.files": "I file importati",
  "register.files.remove": "Togli {nome}",
  "register.files.sure": "Togli {nome} e le misure che stanno solo lì?", // glifo-ok: testo
  "register.files.failed": "File non tolto: riprova.",
} as const
