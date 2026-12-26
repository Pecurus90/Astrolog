/** I testi del **registro** della Ricerca: la scheda Oggetti, la sua finestra, l'importazione. */
export const itRegistro = {
  "research.tab.tonight": "Stanotte",
  "research.tab.objects": "Oggetti",
  "research.tab.measures": "Misure",
  "research.measures.none": "Nessuna misura, ancora.",
  "research.measures.none.why": "Misuri col tuo programma, poi importi qui il file.",
  "research.measures.genre": "Genere di misura",
  "research.measures.places": "Astrometria",
  "research.measures.places.file": "astrometria.csv",
  "research.measures.series": "Curve di luce",
  "research.measures.series.file": "curve-di-luce.csv",
  "research.measures.series.what": "una riga per notte e filtro; la curva si apre dall’oggetto", // glifo-ok: testo
  "research.measures.object.all": "Tutti gli oggetti",
  "research.measures.year": "Anno",
  "research.measures.year.all": "Ogni anno",
  "research.measures.when": "Data UTC",
  "research.measures.night": "Notte",
  "research.measures.ra": "AR",
  "research.measures.dec": "Dec",
  "research.measures.residual": "Residuo",
  "research.measures.points": "Punti",
  "research.measures.error": "Errore tipico",
  "research.measures.nothing": "Nessuna misura con questi criteri.",
  "research.measures.residuals": "Residui",
  "research.measures.residuals.what": "posizione misurata meno orbita, in secondi d’arco", // glifo-ok: testo
  "research.measures.rms.of": "scarto quadratico medio di {n} misure",
  "research.measures.unsure.one": "1 fuori, con l’orbita incerta", // glifo-ok: testo
  "research.measures.unsure": "{n} fuori, con l’orbita incerta", // glifo-ok: testo
  "research.measures.target.aria": "Residui di {n} misure in ascensione retta e declinazione",
  "research.measures.near": "entro un secondo d’arco", // glifo-ok: testo
  "research.measures.far": "oltre",
  "research.measures.mean.ra": "Media in AR",
  "research.measures.mean.dec": "Media in Dec",
  "research.measures.clock": "Ritardo dell’orologio", // glifo-ok: testo
  "research.measures.clock.value": "{ritardo} ± {errore} s", // glifo-ok: testo
  "research.measures.clock.slow": "non si misura: oggetti troppo lenti o poche misure",
  "research.measures.source": "Orbite di JPL Horizons, chieste il {giorno}.",
  "research.measures.source.never": "Orbite di JPL Horizons, non ancora chieste.",
  "research.measures.ask": "Chiedi ora",
  "research.measures.asking": "Chiedo…", // glifo-ok: testo
  "research.measures.askFailed": "JPL Horizons non ha risposto. AstroLog riprova da solo.",
  "research.measures.noCode": "Per i residui serve il codice MPC della stazione.",
  "research.measures.noCode.why": "Dice da dove hai misurato. Si scrive nel sito, in Impostazioni.",
  "research.measures.noCode.go": "Apri i siti",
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
