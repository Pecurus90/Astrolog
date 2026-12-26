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
  "research.measures.residual": "Dall’orbita", // glifo-ok: testo
  "research.measures.points": "Punti",
  "research.measures.error": "Errore tipico",
  "research.measures.nothing": "Nessuna misura con questi criteri.",
  "research.measures.residuals": "Residui",
  "research.measures.residuals.what":
    "distanza dalle misure degli altri osservatori negli stessi giorni, in secondi d’arco; dove mancano, dall’orbita", // glifo-ok: testo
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
  "research.tab.sent": "Invii",
  "research.sent.none": "Nessun invio, ancora.",
  "research.sent.none.why": "Gli invii si leggono dalle misure che importi.",
  "research.sent.nothing": "Nessun invio risulta.",
  "research.sent.agencies": "Gli enti",
  "research.sent.agencies.what":
    "AstroLog chiede da solo, ogni giorno, cosa hanno fatto delle tue misure",
  "research.sent.agency": "Ente",
  "research.sent.code": "Il tuo codice",
  "research.sent.last": "Ultimo controllo",
  "research.sent.outcome": "Esito",
  "research.sent.for.jpl": "le orbite per i residui",
  "research.sent.for.aavso": "stelle variabili",
  "research.sent.never": "non ancora chiesto",
  "research.sent.read": "letto",
  "research.sent.silent": "non risponde",
  "research.sent.byHand": "si segna a mano",
  "research.sent.check": "Controlla ora",
  "research.sent.checking": "Controllo…", // glifo-ok: testo
  "research.sent.checkFailed": "Controllo non riuscito: riprova.",
  "research.sent.codes": "I codici, in Impostazioni",
  "research.sent.writeCode": "Scrivi il codice della stazione, in Impostazioni",
  "research.sent.what": "l’invio lo fai tu, dal tuo programma o dal sito dell’ente", // glifo-ok: testo
  "research.sent.unsent.one": "1 misura non risulta inviata: {oggetti}.",
  "research.sent.unsent": "{n} misure non risultano inviate: {oggetti}.",
  "research.sent.unsent.why":
    "Il Minor Planet Center non le conosce, o le ha avute con un altro nome.",
  "research.sent.when": "Inviata",
  "research.sent.count": "{n} di {tutte}",
  "research.sent.more": "e altri {n}",
  "research.sent.outcome.confirmed": "confermata",
  "research.sent.outcome.partial": "confermata in parte",
  "research.sent.outcome.provisional": "provvisoria",
  "research.sent.outcome.rejected": "rifiutata",
  "research.sent.mark": "Segna pubblicata",
  "research.sent.mark.file": "Segna pubblicata: {file}",
  "research.sent.unmark": "Togli il segno",
  "research.sent.unmark.file": "Togli il segno: {file}",
  "research.sent.markFailed": "Segno non salvato: riprova.",
  "research.sent.of": "Invio del {giorno}",
  "research.sent.number": "Numero dell’ente", // glifo-ok: testo
  "research.tab.overview": "Panoramica",
  "research.overview.none": "Nessuna misura di ricerca, ancora.",
  "research.overview.confirmed.one": "misura confermata",
  "research.overview.confirmed.many": "misure confermate",
  "research.overview.of": "su {n} fatte",
  "research.overview.circulars": "in {n} MPEC",
  "research.overview.waiting": "aspettano l’ente", // glifo-ok: testo
  "research.overview.rejected": "da rivedere",
  "research.overview.objects": "misurati",
  "research.overview.nights": "di ricerca",
  "research.news": "Novità dai controlli", // glifo-ok: testo
  "research.news.never": "non ancora controllato",
  "research.news.checked": "ultimo controllo il {giorno}, alle {ora}",
  "research.news.read": "Segna come lette",
  "research.news.none": "Nessuna novità dagli enti.", // glifo-ok: testo
  "research.news.fresh": "nuova",
  "research.news.confirmed.one": "1 misura confermata, {dove}",
  "research.news.confirmed": "{n} misure confermate, {dove}",
  "research.news.rejected.one": "1 misura rifiutata",
  "research.news.rejected": "{n} misure rifiutate",
  "research.watched": "Da osservare",
  "research.watched.what": "quelli che hai segnato tu",
  "research.watched.none": "Segna un oggetto dalla sua finestra: comparirà qui.", // glifo-ok: testo
  "research.watched.priority": "priorità alta", // glifo-ok: testo
  "research.watched.last": "ultima notte",
  "research.lastNights": "Ultime notti",
  "register.mark.watched": "Da osservare",
  "register.mark.priority": "Priorità alta", // glifo-ok: testo
  "register.mark.archived": "Archiviato",
  "register.mark.uncounted": "Fuori dalle statistiche",
  "register.archived.show": "Mostra gli archiviati",
  "research.tab.stats": "Statistiche",
  "research.stats.none": "Nessuna statistica, ancora.",
  "research.stats.none.why": "I conteggi nascono con la prima misura importata.",
  "research.stats.byMonth": "Misure per mese",
  "research.stats.byMonth.aria": "Misure per mese nel {anno}: {n} in tutto",
  "research.stats.against": "{n} contro {prima} nello stesso periodo del {anno}",
  "research.stats.byKind": "Per tipo",
  "research.stats.byKind.what": "{n} misure in tutto",
  "research.stats.objects.one": "1 oggetto",
  "research.stats.objects": "{n} oggetti",
  "research.stats.quality": "Da cosa dipende la qualità", // glifo-ok: testo
  "research.stats.quality.what":
    "scarto quadratico medio dagli altri osservatori, o dall’orbita dove mancano, in secondi d’arco", // glifo-ok: testo
  "research.stats.factor.magnitude": "Magnitudine",
  "research.stats.factor.altitude": "Altezza",
  "research.stats.factor.speed": "Velocità", // glifo-ok: testo
  "research.stats.factor.night": "Notte",
  "research.stats.unit.magnitude": "mag {fascia}",
  "research.stats.unit.altitude": "{fascia}°", // glifo-ok: testo
  "research.stats.unit.speed": "{fascia}″/min", // glifo-ok: testo
  "research.stats.difference":
    "Le misure migliori: {meglio}, {scarto}. Le peggiori: {peggio}, {altro}.",
  "research.stats.noDifference": "Qui non si vede una differenza sicura.",
  "research.stats.tooFew": "Servono più residui: almeno due notti da tre misure, o sedici misure.", // glifo-ok: testo
  "research.orbit": "Orbita",
  "research.orbit.show": "Cosa mostrare",
  "research.orbit.on": "Il Sistema solare · {giorno}", // glifo-ok: testo
  "research.orbit.aria": "Orbita di {nome} e dove si trova, vista dall’alto", // glifo-ok: testo
  "research.orbit.before": "‹ Un mese prima", // glifo-ok: testo
  "research.orbit.today": "Oggi",
  "research.orbit.after": "Un mese dopo ›", // glifo-ok: testo
  "research.orbit.source": "Orbita dal JPL, letta il {giorno}.",
  "research.orbit.unread":
    "L’orbita non c’è ancora: AstroLog la chiede al JPL da solo, un po’ alla volta.", // glifo-ok: testo
  "research.orbit.ask": "Chiedi ora",
  "research.orbit.asking": "Chiedo…", // glifo-ok: testo
  "research.orbit.failed": "Adesso l’orbita non arriva. AstroLog riprova da solo, entro un giorno.", // glifo-ok: testo
  "research.orbit.unknown":
    "Il JPL non conosce ancora questo oggetto. AstroLog lo richiede ogni giorno.",
  "research.orbit.unnamed":
    "Questo oggetto ha solo il nome che gli hai dato tu: l’orbita arriva con la sigla ufficiale.", // glifo-ok: testo
  "research.orbit.far": "Per questa data i pianeti non si calcolano.",
  "research.orbit.kind": "Tipo di orbita",
  "research.orbit.hazardous": "potenzialmente pericoloso",
  "research.orbit.where": "{terra} dalla Terra, {sole} dal Sole",
  "research.orbit.au": "{n} ua",
  "research.orbit.speed": "Velocità in cielo", // glifo-ok: testo
  "research.orbit.sizes": "Grandezza",
  "research.orbit.size.likely": "fra {meno} e {piu}, stimata dalla luminosità", // glifo-ok: testo
  "research.orbit.moid": "Distanza minima fra le orbite",
  "research.orbit.perihelion": "Perielio",
  "research.orbit.period": "periodo {n} anni",
  "research.orbit.open": "aperta: non torna",
  "research.orbit.incl": "inclinazione {n}°", // glifo-ok: testo
  "research.orbit.ecc": "eccentricità {n}", // glifo-ok: testo
  "research.orbit.class.IEO": "NEO, Atira",
  "research.orbit.class.ATE": "NEO, Aten",
  "research.orbit.class.APO": "NEO, Apollo",
  "research.orbit.class.AMO": "NEO, Amor",
  "research.orbit.class.MCA": "incrocia Marte",
  "research.orbit.class.IMB": "fascia principale interna",
  "research.orbit.class.MBA": "fascia principale",
  "research.orbit.class.OMB": "fascia principale esterna",
  "research.orbit.class.TJN": "troiano di Giove",
  "research.orbit.class.CEN": "centauro",
  "research.orbit.class.TNO": "transnettuniano",
  "research.orbit.class.PAA": "asteroide parabolico",
  "research.orbit.class.HYA": "asteroide iperbolico",
  "research.orbit.class.ETc": "cometa di tipo Encke",
  "research.orbit.class.JFc": "cometa della famiglia di Giove",
  "research.orbit.class.HTC": "cometa di tipo Halley",
  "research.orbit.class.CTc": "cometa di tipo Chirone",
  "research.orbit.class.COM": "cometa",
  "research.orbit.class.PAR": "cometa parabolica",
  "research.orbit.class.HYP": "cometa iperbolica",
  "research.planet.mercury": "Mercurio",
  "research.planet.venus": "Venere",
  "research.planet.earth": "Terra",
  "research.planet.mars": "Marte",
  "research.planet.jupiter": "Giove",
  "research.planet.saturn": "Saturno",
  "research.planet.uranus": "Urano",
  "research.planet.neptune": "Nettuno",
  "research.report": "Report del periodo",
  "research.report.what": "un PDF coi tuoi colori, stazione per stazione",
  "research.report.period": "Periodo",
  "research.report.period.last_month": "Mese scorso",
  "research.report.period.three_months": "Ultimi 3 mesi",
  "research.report.period.this_year": "Quest’anno", // glifo-ok: testo
  "research.report.period.last_year": "Anno scorso",
  "research.report.dal": "Dal",
  "research.report.al": "al",
  "research.report.open": "Apri il report",
  "research.report.title": "Report di ricerca",
  "research.report.owner": "Nome in testa",
  "research.report.heading": "Titoli",
  "research.report.accent": "Evidenza",
  "research.report.letters": "Carattere",
  "research.report.letters.outfit": "Outfit",
  "research.report.letters.jakarta": "Plus Jakarta Sans",
  "research.report.letters.serif": "Con le grazie",
  "research.report.logo": "Scegli il logo",
  "research.report.logo.change": "Cambia logo",
  "research.report.logo.remove": "Togli il logo",
  "research.report.import": "Importa modello",
  "research.report.import.failed": "Questo file non è un modello di report.", // glifo-ok: testo
  "research.report.save": "Salva modello",
  "research.report.print": "Salva in PDF",
  "research.report.rifiutato":
    "Il modello non si è salvato: colori come #1e3a6e, logo PNG o JPEG sotto i 5 MB.", // glifo-ok: testo
  "research.report.fermo":
    "Le tue scelte non sono ancora salvate: AstroLog non risponde. Si salvano alla prossima modifica.",
  "research.report.preview": "Anteprima del report",
  "research.report.objects": "Oggetti",
  "research.report.none": "Niente in questo periodo.",
  "research.report.nights": "Notti",
  "research.report.confirmed": "Confermate",
  "research.report.provisional": "Provvisorie",
  "research.report.rejected": "Rifiutate",
  "research.report.rms": "Scarto quadratico medio",
  "research.report.total": "Totale",
  "research.report.count.nights.one": "1 notte",
  "research.report.count.nights": "{n} notti",
  "research.report.circulars.one": "Una MPEC con le nostre misure: {quali}.",
  "research.report.circulars": "{n} MPEC con le nostre misure: {quali}.",
  "research.report.waiting.one": "Una misura aspetta ancora l’ente.", // glifo-ok: testo
  "research.report.waiting": "{n} misure aspettano ancora l’ente.", // glifo-ok: testo
  "research.report.clock": "L’orologio di {dove} non è a posto: ritardo {ritardo}.", // glifo-ok: testo
  "research.report.sources": "Stati dal Minor Planet Center, orbite dal JPL · fatto con AstroLog", // glifo-ok: testo
  "research.report.words": "Due righe a chi legge: compaiono in copertina",
  "research.report.parts": "Cosa mettere nel report",
  "research.report.part.activity": "L’attività", // glifo-ok: testo
  "research.report.part.stars": "I protagonisti",
  "research.report.part.precision": "Quanto siamo precisi",
  "research.report.part.standing": "Il nostro posto",
  "research.report.part.stations": "Le stazioni",
  "research.report.part.objects": "Gli oggetti, uno per uno",
  "research.report.part.notes": "Da sapere",
  "research.report.star.add": "Aggiungi un oggetto…", // glifo-ok: testo
  "research.report.star.remove": "Togli {nome} dai protagonisti",
  "research.report.big.nights.one": "notte",
  "research.report.big.nights": "notti",
  "research.report.big.objects.one": "oggetto",
  "research.report.big.objects": "oggetti",
  "research.report.big.measures.one": "misura",
  "research.report.big.measures": "misure",
  "research.report.big.circulars": "MPEC con le nostre misure",
  "research.report.bars": "Le misure nel tempo",
  "research.report.bars.aria": "Misure nel tempo, {n} barre",
  "research.report.bars.before": "Il tratteggio è lo stesso periodo dell’anno prima.", // glifo-ok: testo
  "research.report.calendar": "Le notti del {anno}",
  "research.report.calendar.aria.one": "Calendario del {anno}: una notte di misure",
  "research.report.calendar.aria": "Calendario del {anno}: {n} notti di misure",
  "research.report.star.followed": "{misure} in {notti}, {quando}.",
  "research.report.star.on": "il {giorno}",
  "research.report.star.between": "dal {dal} al {al}",
  "research.report.star.where": "All’ultima misura era a {terra} dalla Terra.", // glifo-ok: testo
  "research.report.star.published": "Pubblicato con le nostre misure in {quali}.",
  "research.report.star.confirmed": "Misure confermate dagli enti.",
  "research.report.star.provisional": "Le misure aspettano ancora la risposta dell’ente.", // glifo-ok: testo
  "research.report.star.rejected": "Le misure non sono state accettate.",
  "research.report.star.quality": "Posizioni con uno scarto quadratico medio di {scarto}.",
  "research.report.precision":
    "Le nostre {n} posizioni hanno uno scarto quadratico medio di {scarto}. Al centro del bersaglio c’è l’orbita.", // glifo-ok: testo
  "research.report.standing.source":
    "MPEC del {anno} in cui compare il codice della stazione. Conteggi di MPEC Watch, aggiornati il {giorno}.",
  "research.report.country": "Nel nostro paese",
  "research.report.world": "Nel mondo",
  "research.report.star.size": "Grandezza: {grandezza}.",
  "research.report.star.mixed": "Le misure: {parti}.",
  "research.report.star.some.confirmed.one": "1 confermata",
  "research.report.star.some.confirmed": "{n} confermate",
  "research.report.star.some.provisional.one": "1 in attesa dell’ente", // glifo-ok: testo
  "research.report.star.some.provisional": "{n} in attesa dell’ente", // glifo-ok: testo
  "research.report.star.some.rejected.one": "1 rifiutata",
  "research.report.star.some.rejected": "{n} rifiutate",
  "research.report.month": "Un mese",
  "research.measures.others": "Dagli altri",
  "research.measures.others.of": "Da {n} misure di {m} osservatori, negli stessi giorni",
  "research.measures.others.none":
    "In quei giorni gli altri osservatori hanno misurato troppo poco",
  "research.measures.compared.one": "1 confrontata con gli altri osservatori",
  "research.measures.compared": "{n} confrontate con gli altri osservatori",
  "research.report.precision.others":
    "Le nostre {n} posizioni hanno uno scarto quadratico medio di {scarto}. {k} sono confrontate con gli altri osservatori degli stessi giorni, le altre con l’orbita.", // glifo-ok: testo
  "research.report.precision.all":
    "Le nostre {n} posizioni hanno uno scarto quadratico medio di {scarto} da quelle degli altri osservatori negli stessi giorni.",
  "research.pages.back": "\u2039 Indietro",
  "research.pages.on": "Avanti \u203a",
  "research.pages.which": "{da}\u2013{a} di {n}",
  "research.rank": "Il tuo posto fra gli altri",
  "research.rank.what": "MPEC del {anno} in cui compare il codice della stazione",
  "research.rank.where": "Dove",
  "research.rank.country": "Nel tuo paese",
  "research.rank.world": "Nel mondo",
  "research.rank.place": "Posto",
  "research.rank.code": "Codice",
  "research.rank.station": "Stazione",
  "research.rank.mpecs": "MPEC",
  "research.rank.source": "Conteggi di MPEC Watch, aggiornati il {giorno}.",
  "research.rank.unread":
    "I conteggi del {anno} non ci sono ancora. AstroLog li legge da solo, un anno all’ora e dal 1993 in poi, se nel sito c’è il codice MPC.", // glifo-ok: testo
  "research.rank.unknown":
    "MPEC Watch non conosce questa stazione, o nel sito manca il codice MPC.",
  "research.quality": "Qualità", // glifo-ok: testo
  "research.quality.mine": "Qualità delle tue misure", // glifo-ok: testo
  "research.quality.residuals.value": "scarto quadratico medio {scarto}, su {n} misure",
  "research.quality.clock": "Orologio",
  "research.quality.clock.fine": "ritardo {ritardo}: a posto",
  "research.quality.clock.off": "ritardo {ritardo}: controlla l’ora del computer", // glifo-ok: testo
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
