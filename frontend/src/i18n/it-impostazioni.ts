/** I testi di **Impostazioni**. File suo: `it.ts` e' al tetto di righe, e si spezza per area. */
export const itImpostazioni = {
  // Impostazioni.dc.html `SEZ`: nome e riga di ogni sezione
  "settings.general": "Generale",
  "settings.general.sub": "nome, lingua e tema",
  "settings.site.sub": "coordinate, cielo e orizzonte, uno per sito",
  "settings.folders.sub": "dove sono i file",
  "settings.moon.sub": "la regola della banda larga, in tutta l'app",
  // la tavola: "soglie e tempi della notte, con la fonte"; i tempi arrivano col Piano della notte
  "settings.planner.index": "soglie, con la fonte",
  "settings.services.sub": "le chiavi dei servizi, in un posto solo",
  "settings.readings.sub": "le scansioni passate e cosa è rimasto fuori", // glifo-ok: testo della tavola
  "settings.backup.sub": "il file delle risposte",
  "settings.index.general": "{nome} · modo {modo}", // glifo-ok: testo della tavola
  "settings.index.general.noname": "modo {modo}",
  "settings.index.sites": "{n} siti · {sito} predefinito", // glifo-ok: testo della tavola
  "settings.index.sites.one": "1 sito · {sito} predefinito", // glifo-ok: testo della tavola
  "settings.index.sites.nohome": "{n} siti",
  "settings.index.sites.nohome.one": "1 sito",
  "settings.saveFailed": "Impostazione non salvata: AstroLog non risponde, riprova.",
  "settings.general.name": "Nome utente",
  "settings.general.name.placeholder": "Il tuo nome",
  "settings.general.saved": "✓ Salvato", // glifo-ok: segno della tavola
  "settings.general.language": "Lingua",
  "settings.general.language.why": "Le parole dell'app. I nomi letti dai file restano come sono.",
  "settings.folders": "Cartelle e scansione",
  // Impostazioni.dc.html, Meteo (v82)
  "settings.weather.sub": "la previsione",
  "settings.weather.card": "Previsione",
  "settings.weather.opens": "Meteo apre su",
  "settings.weather.sunOff": "Sole: non ancora attivo",
  "settings.weather.sources": "Open-Meteo · Meteoblue per il seeing", // glifo-ok: testo della tavola
  "settings.weather.sources.phone":
    "Fonti: Open-Meteo per il meteo, Meteoblue per il seeing. La chiave Meteoblue sta in Servizi.",
  // Impostazioni.dc.html, ASTAP (v82)
  "settings.solver": "ASTAP",
  "settings.solver.what": "Il programma che identifica il campo dalle stelle (plate solving).",
  "settings.solver.channel": "installato a parte, da hnsky.org",
  "settings.solver.channel.sub":
    "ASTAP non \u00e8 nel pacchetto di AstroLog: si installa e si aggiorna da solo.",
  // sul NAS il percorso lo decide ASTROLOG_ASTAP (#95, Marco 19/11)
  "settings.solver.channel.admin": "impostato da chi gestisce il NAS",
  "settings.solver.channel.admin.sub":
    "Qui non si cambia: lo decide la variabile ASTROLOG_ASTAP del container.",
  "settings.solver.path": "Percorso del programma",
  "settings.solver.pathHelp": "Percorso fino ad astap_cli.",
  "settings.solver.notThere": "ASTAP non trovato in questo percorso.",
  "settings.solver.notThere.why": "Il percorso deve terminare con il programma (astap_cli).",
  "settings.solver.none": "ASTAP non trovato.",
  "settings.solver.wrongEnv": "ASTROLOG_ASTAP punta a un file che non esiste: {percorso}",
  "settings.solver.wrongEnv.why":
    "Cercalo tu la salta; l'analisi si ferma qui finch\u00e9 non selezioni un percorso.",
  "settings.solver.foundAt": "{percorso} \u00b7 {come}",
  "settings.solver.from.declared": "percorso inserito manualmente",
  "settings.solver.from.env": "variabile ASTROLOG_ASTAP",
  "settings.solver.from.path": "PATH di sistema",
  "settings.solver.from.known_place": "cartella di installazione predefinita",
  "settings.solver.search": "Cercalo tu",
  "settings.solver.searchedFound": "Trovato in {percorso}",
  "settings.solver.searchedKeeps": "Il percorso non cambia finch\u00e9 non lo selezioni.",
  "settings.solver.searchedNothing": "ASTAP non trovato nel PATH n\u00e9 nelle cartelle di installazione predefinite.",
  "settings.solver.adopt": "Usa questo percorso",
  "settings.solver.failed": "Percorso di ASTAP non disponibile",
  "settings.solver.cat": "Catalogo {nome}",
  "settings.solver.cat.d05": "piccolo, per i campi larghi",
  "settings.solver.cat.d50": "consigliato: va bene per quasi tutti i campi",
  "settings.solver.cat.d80": "per i campi molto stretti",
  "settings.solver.cats": "Cataloghi",
  "settings.solver.cats.none": "nessun catalogo",
  "settings.solver.cats.none.why": "Senza catalogo gli oggetti non vengono identificati.",
  "settings.solver.advice": "D50; D80 per campi stretti.",
  "settings.solver.site": "hnsky.org \u2197", // glifo-ok: testo della tavola
  // Impostazioni.dc.html, Luna (v82); fonti nel registro (config.py KEYS e MOON_FLOORS)
  "settings.moon.good": "Banda larga buona fino a",
  "settings.moon.limit": "Banda larga al limite fino a",
  "settings.moon.aria": "{riga}, in percento",
  "settings.moon.good.source": "regola di ING: buio sotto 0,25",
  "settings.moon.limit.source": "regola di ING: grigio fino a 0,65",
  "settings.moon.above": "La Luna conta sopra",
  "settings.moon.above.tess": "rete TESS: sotto \u22125\u00b0 il cielo non sente la Luna",
  "settings.moon.above.horizon": "dall'orizzonte, quando sorge",
  "settings.moon.horizon": "l'orizzonte",
  "settings.moon.range": "Un numero da {min} a {max}.",
  "settings.moon.atLeast": "Deve essere almeno {n}%.",
  "settings.moon.dark": "Sotto un cielo buio la Luna disturba prima: abbassa le percentuali.",
  "settings.moon.now": "Ora: buona fino al {buona}%, al limite fino al {limite}%, conta sopra {sopra}.",
  // Impostazioni.dc.html, Planner (v82, 191-203 and 400-412): SG, lbR, notteR
  "settings.planner.sub": "soglie, con la partenza e la fonte",
  "settings.planner.alt": "Altezza minima, deep sky",
  "settings.planner.alt.source": "massa d'aria 2",
  "settings.planner.min": "Durata minima sopra l'altezza",
  "settings.planner.season": "Mesi buoni: quota delle ore del mese migliore",
  "settings.planner.season.source": "nessuna convenzione: scegli tu (due terzi)",
  "settings.planner.month": "Mesi buoni: ore visibili almeno, il 15 del mese",
  "settings.planner.new": "Progetto nuovo: ore in tutto, divise fra i filtri",
  "settings.planner.new.broad": "Progetto nuovo: posa in banda larga",
  "settings.planner.new.narrow": "Progetto nuovo: posa in banda stretta",
  "settings.planner.new.frame.source": "nessuna convenzione: dipende da cielo e camera",
  "settings.planner.margin": "Margine per gli scarti, su ogni filtro",
  "settings.planner.margin.source": "Target Scheduler: Exposure Throttle 125%",
  "settings.planner.start": "partenza {v} · {fonte}", // glifo-ok: testo della tavola
  "settings.planner.changed": "· cambiato", // glifo-ok: testo della tavola
  "settings.planner.readers": "Il Planner, Progetti e il Piano della notte leggono questi valori.",
  "settings.planner.reset": "Rimetti i valori di partenza",
  "settings.planner.hours": "{n} h",
  "settings.planner.pct": "{n} %",
  "settings.planner.seconds": "{n} s",
  "settings.planner.moon": "Luna per oggetto",
  "settings.planner.moon.sub": "per la banda del filtro · al posto della distanza fissa", // glifo-ok: testo della tavola
  "settings.planner.moon.broad": "Luna, banda larga (L, RGB, colore)",
  "settings.planner.moon.broad.source": "ACP e Telescopius; giorni: nessuna convenzione, scegli tu",
  "settings.planner.moon.oiii": "Luna, OIII",
  "settings.planner.moon.oiii.source": "Telescopius; giorni: nessuna convenzione, scegli tu",
  "settings.planner.moon.narrow": "Luna, Hα, SII, dual band", // glifo-ok: testo della tavola
  "settings.planner.moon.narrow.source": "Target Scheduler",
  "settings.planner.moon.full": "° a Luna piena", // glifo-ok: testo della tavola
  "settings.planner.moon.half": "metà a", // glifo-ok: testo della tavola
  "settings.planner.moon.days": "giorni",
  "settings.planner.moon.aria.deg": "{riga}, gradi a Luna piena",
  "settings.planner.moon.aria.days": "{riga}, giorni per la metà", // glifo-ok: testo della tavola
  "settings.planner.moon.start": "partenza {deg}° · metà a {giorni} giorni · {fonte}", // glifo-ok: testo della tavola
  "settings.planner.moon.note":
    "Più la Luna è piena, più l'oggetto deve stare lontano. Sotto {sopra} la Luna non conta.", // glifo-ok: testo della tavola
  "settings.planner.night": "La notte del piano",
  "settings.planner.night.sub": "crepuscolo",
  "settings.planner.twilight.broad": "Crepuscolo ammesso, banda larga",
  "settings.planner.twilight.narrow": "Crepuscolo ammesso, banda stretta",
  "settings.planner.twilight.fixed": "fisso",
  "settings.planner.twilight.astronomical": "buio astronomico",
  "settings.planner.twilight.nautical": "crepuscolo nautico · Sole sotto −6°", // glifo-ok: testo della tavola
  "settings.planner.twilight.start": "partenza {v}",
  "settings.readings": "Scansioni",
  "settings.nina": "N.I.N.A.",
  "settings.nina.sub": "il plugin: piano della notte, camere, dithering",
  // [T] SezioneServizi v99, "Computer col plugin"; indirizzo e nome: passo 44.5 (Marco 22/12)
  "settings.nina.pc": "Computer col plugin",
  "settings.nina.pc.add": "Aggiungi un computer",
  "settings.nina.pc.failed": "Computer col plugin non disponibili",
  "settings.nina.pc.taken": "C\u{2019}\u{00e8} gi\u{00e0} un computer con questo nome.",
  "settings.nina.pc.name": "Nome del computer",
  "settings.nina.pc.name.hint": "PC dell\u{2019}osservatorio",
  "settings.nina.pc.create": "Crea la chiave",
  "settings.nina.pc.address": "Indirizzo, rete di casa",
  "settings.nina.pc.address.tailscale": "Indirizzo, Tailscale",
  "settings.nina.pc.address.other": "Indirizzo, altra rete",
  "settings.nina.pc.address.here": "Indirizzo, solo da questo PC",
  "settings.nina.pc.address.copy": "Copia l\u{2019}indirizzo {a}",
  "settings.nina.pc.key": "chiave",
  "settings.nina.pc.key.of": "Chiave di {n}",
  "settings.nina.pc.key.copy": "Copia la chiave di {n}",
  "settings.nina.pc.key.once":
    "Incollala adesso nella pagina Astrolog di N.I.N.A., su quel PC. Quando chiudi, qui resta solo \u{00ab}\u{2026}{fine}\u{00bb}.",
  "settings.nina.pc.key.done": "Fatto, l\u{2019}ho copiata",
  "settings.nina.pc.key.dead": " \u{00b7} non vale pi\u{00f9}",
  "settings.nina.pc.heard": "sentito {q}",
  "settings.nina.pc.never": "mai sentito: aspetta la chiave nel plugin",
  "settings.nina.pc.off.since": "spento il {d}",
  "settings.nina.pc.unused": "setup e sito: arrivano al primo piano",
  "settings.nina.pc.renew": "Nuova chiave",
  "settings.nina.pc.renew.aria": "Nuova chiave per {n}",
  "settings.nina.pc.renew.ask": "Nuova chiave per {n}: la vecchia smette di valere.",
  "settings.nina.pc.renew.do": "Crea la nuova chiave",
  "settings.nina.pc.off": "Spegni",
  "settings.nina.pc.off.aria": "Spegni {n}",
  "settings.nina.pc.off.ask":
    "Spegnere la chiave di {n}? AstroLog rifiuta quello che manda.",
  "settings.nina.pc.on": "Riaccendi",
  "settings.nina.pc.on.aria": "Riaccendi {n}",
  "settings.nina.pc.note":
    "Una chiave per ogni PC con N.I.N.A.; l\u{2019}indirizzo \u{00e8} lo stesso per tutti. Se Windows chiede il permesso di rete per AstroLog, consenti le reti private.",
  "settings.nina.pc.note.nas":
    "Qui la chiave non serve: nel plugin puoi lasciarla vuota. Con una chiave vedi quando quel PC si \u{00e8} fatto sentire.",
  "settings.nina.failed": "Le camere non si caricano",
  "settings.nina.failed.why":
    "AstroLog non risponde: il binning resta quello salvato, il Planner lo usa lo stesso.",
  "settings.nina.empty": "Nessuna camera in Attrezzatura",
  "settings.nina.empty.why":
    "Il binning si d\u{00e0} per camera. Aggiungi la camera in Attrezzatura: la riga compare qui da sola.",
  "settings.nina.empty.gear": "Apri Attrezzatura",
  "settings.nina.dither.note": "Come \u{00ab}Dither after exposures\u{00bb} in N.I.N.A.",
  "settings.nina.sequences": "Conto dei blocchi",
  "settings.nina.dither": "Dithering",
  "settings.nina.dither.every": "ogni",
  "settings.nina.dither.frames": "frame",
  "settings.nina.dither.aria": "Dithering ogni quanti frame",
  "settings.nina.cameras.table": "Binning per camera",
  "settings.nina.cameras.sub": "Binning di partenza nel Planner; vuoto, quello del profilo di N.I.N.A.",
  "settings.nina.cameras.note":
    "Una camera a colori ha una riga sola: niente filtri a banda stretta separati. Le camere vengono dall\u{2019}Attrezzatura.",
  "settings.nina.binning.aria": "Binning, {c}, {b}",
  // Piano della notte per setup (passo 44.4.2.2, Marco 21/12); righe della tavola v139 planner.tempi
  "settings.night.sub": "per setup \u{00b7} {setup} \u{00b7} {riga}",
  "settings.night.setup": "Setup",
  "settings.night.failed": "La notte dei setup non si carica",
  "settings.night.failed.why":
    "AstroLog non risponde: i tempi restano quelli salvati, il Piano della notte li usa lo stesso.",
  "settings.night.empty": "Nessun setup in Attrezzatura",
  "settings.night.empty.why":
    "La notte si scrive per setup. Aggiungi il setup in Attrezzatura: compare qui da solo.",
  "settings.night.none":
    "Nessun tempo scritto per {setup}: nel piano valgono zero. Scrivi tempi larghi: il margine sta dentro il numero.",
  "settings.night.group.window": "Avvio e fine",
  "settings.night.group.window.u": "evento del Sole e minuti",
  "settings.night.group.startStop": "Avvio e chiusura",
  "settings.night.group.minutes": "minuti",
  "settings.night.group.object": "Per oggetto",
  "settings.night.group.frames": "Durante i frame",
  "settings.night.group.frames.u": "secondi, minuti, ore",
  "settings.night.group.temp": "Temperatura della camera",
  "settings.night.group.temp.u": "\u{00b0}C per stagione \u{00b7} vuoto: quella del profilo di N.I.N.A.",
  "settings.night.start": "Avvio",
  "settings.night.end": "Fine",
  "settings.night.offset.hint": "\u{00b1} minuti dall\u{2019}evento",
  "settings.night.offset.aria": "{evento}, scarto in minuti",
  "settings.night.start.sunset": "tramonto",
  "settings.night.start.civil": "fine del civile \u{00b7} Sole \u{2212}6\u{00b0}",
  "settings.night.start.nautical": "fine del nautico \u{00b7} \u{2212}12\u{00b0}",
  "settings.night.start.astronomical": "fine dell\u{2019}astronomico \u{00b7} \u{2212}18\u{00b0}",
  "settings.night.end.astronomical": "inizio dell\u{2019}astronomico \u{00b7} \u{2212}18\u{00b0}",
  "settings.night.end.nautical": "inizio del nautico \u{00b7} \u{2212}12\u{00b0}",
  "settings.night.end.civil": "inizio del civile \u{00b7} Sole \u{2212}6\u{00b0}",
  "settings.night.end.sunrise": "levata",
  "settings.night.auto": "automatico ({v})",
  "settings.night.auto.empty": "vuoto: automatico ({v})",
  "settings.night.auto.from": "automatico ({v}) \u{00b7} {da}",
  "settings.night.auto.frames": "dal profilo di N.I.N.A., solo i frame",
  "settings.night.auto.announced": "dai frame annunciati",
  "settings.night.profile": "dal profilo di N.I.N.A.",
  "settings.night.roof": "0 se non c\u{2019}\u{00e8} il tetto",
  "settings.night.focusEvery.hint": "stima; 0 = mai",
  "settings.night.panel": "Spostamento fra pannelli",
  "settings.night.flipAfter": "Minuti dopo il meridiano",
  "settings.night.flipMax": "Minuti massimi dopo il meridiano",
  "settings.night.fromProfile": "li scrivi tu finch\u{00e9} il plugin non li manda dal profilo di N.I.N.A.",
  "settings.night.flat": "Flat a fine notte",
  "settings.night.flat.hint": "solo i filtri usati",
  "settings.night.flat.yes": "S\u{00ec}",
  "settings.night.flat.no": "No",
  "settings.night.flatPanel": "Pannello flat",
  "settings.night.flatEach": "Flat per filtro",
  "settings.night.flatEach.hint":
    "al cielo: numero \u{00d7} (posa + 3 s) + fino a un minuto di ricerca",
  "settings.night.skySun": "Sole per i flat al cielo",
  "settings.night.skySun.hint": "senza pannello nel profilo di N.I.N.A.",
  "settings.night.winter": "Inverno",
  "settings.night.spring": "Primavera",
  "settings.night.summer": "Estate",
  "settings.night.autumn": "Autunno",
  "settings.night.aria": "{campo}, in {u}",
  "settings.night.unit.min": "min",
  "settings.night.unit.min.long": "minuti",
  "settings.night.unit.s": "s",
  "settings.night.unit.s.long": "secondi",
  "settings.night.unit.h": "ore",
  "settings.night.unit.h.long": "ore",
  "settings.night.unit.deg": "\u{00b0}",
  "settings.night.unit.deg.long": "gradi",
  "settings.night.unit.c": "\u{00b0}C",
  "settings.night.range.from": "da {a} in su",
  "settings.night.range.over": "pi\u{00f9} di {a}",
  "settings.night.range.both": "da {a} a {b}",
  "settings.night.range.below": "da {a} a meno di {b}",
  "settings.night.notNumber": "non \u{00e8} un numero",
  "settings.night.notWhole": "minuti interi",
  "settings.services": "Servizi",
  // SezioneServizi.dc.html, Servizi (v82); "non vanno nel file esportato": Marco 16/11
  "settings.services.intro":
    "Le chiavi dei servizi in un posto solo: il Meteo e i Siti le leggono da qui. Si vede solo come finisce ogni chiave; le chiavi non escono dal computer e non vanno nel file esportato.",
  "settings.services.where": "Dove si prende ↗", // glifo-ok: testo della tavola
  "settings.services.key": "Chiave",
  "settings.services.paste": "Incolla la chiave",
  "settings.services.aria": "Chiave di {servizio}",
  "settings.services.failed": "Servizi non disponibili",
  "settings.services.meteoblue": "Meteoblue",
  "settings.services.meteoblue.what": "Seeing della notte, nel Meteo.",
  "settings.services.meteoblue.without": "Senza chiave: solo una stima dal vento in quota.",
  "settings.services.sky": "Servizio del cielo · lightpollutionmap.info", // glifo-ok: testo della tavola
  "settings.services.sky.what": "Cielo dal World Atlas. Chiave gratuita, 500 richieste al giorno.",
  "settings.services.sky.without": "Senza chiave «Dalla mappa» non dà un cielo.", // glifo-ok: testo della tavola
  // Com'e' andata la Verifica: il backend manda il codice, qui la frase.
  "settings.services.ok": "Chiave valida, salvata.",
  "settings.services.removed": "Chiave tolta.",
  "settings.services.refused": "Chiave rifiutata: controlla la chiave sul sito del servizio e incollala di nuovo.",
  "settings.services.unreachable": "{servizio} non risponde: chiave non verificata e non salvata. Riprova più tardi.", // glifo-ok: testo della tavola
  "settings.services.bad_answer": "Risposta non valida da {servizio}: chiave non salvata.",
  "settings.services.spent_today":
    "Il servizio del cielo ha finito le richieste di oggi: chiave non verificata e non salvata. Riprova domani.",
  "settings.services.sendFailed": "Chiave non inviata: AstroLog non risponde, riprova.",
  "settings.orbits": "Orbite di comete e asteroidi",
  "settings.orbits.on": "acceso",
  "settings.orbits.off": "spento",
  "settings.orbits.offNote": "Spento: niente comete e asteroidi. Prima volta 95 MB.",
  "settings.orbits.state": "Stato",
  "settings.orbits.last": "Ultimo",
  "settings.orbits.never": "mai scaricate",
  "settings.orbits.ok": "scaricate",
  "settings.orbits.failed": "non riuscito",
  "settings.orbits.counts": "{quando} · {comete} comete · {asteroidi} asteroidi", // glifo-ok: testo della tavola
  "settings.orbits.kept": "{quando} · Restano quelle del {giorno}.", // glifo-ok: testo della tavola
  "settings.orbits.next": "Prossimo scaricamento: {quando}.",
  "settings.orbits.retry": "Prossimo tentativo: {quando}.",
  "settings.orbits.now": "Scarica ora",
  "settings.orbits.unavailable": "Orbite non disponibili",
  "settings.orbits.sendFailed": "Scaricamento non chiesto: AstroLog non risponde, riprova.",

  // Impostazioni.dc.html, Cartelle e scansione (v82)
  "settings.folders.frames": "{n} frame in archivio",
  "settings.folders.frames.one": "1 frame in archivio",
  "settings.folders.frames.kept": "{n} frame restano in archivio",
  "settings.folders.frames.kept.one": "1 frame resta in archivio",
  "settings.folders.unreachable.line": "non raggiungibile \u00b7 {frame}",
  "settings.folders.empty": "Nessuna cartella: l'archivio \u00e8 vuoto.",
  "settings.folders.failed": "Cartelle non disponibili",
  "settings.folders.add.title": "Aggiungi una cartella",
  "settings.folders.label": "Percorso della cartella",
  "settings.folders.placeholder": "Dati/Astro/2026",
  "settings.folders.help": "Vengono lette anche le sottocartelle.",
  "settings.folders.help.nas":
    "Percorso interno al container, non quello del computer: seleziona dall'elenco o scrivilo.",
  "settings.folders.nas.here": "Cartella corrente:",
  "settings.folders.nas.up": "\u2191 Cartella superiore", // glifo-ok: testo della tavola
  "settings.folders.nas.none": "Nessuna sottocartella.",
  "settings.folders.lookFailed": "Verifica non riuscita.",
  "settings.folders.addFailed": "Aggiunta non riuscita.",
  "settings.folders.removeFailed": "Cartella non tolta: AstroLog non risponde, riprova.",
  "settings.folders.foundTitle": "File trovati",
  "settings.folders.found.where": "{file} \u00b7 {percorso}",
  // Il conteggio si e' fermato al suo tetto di tempo: e' un pavimento, non un totale.
  "settings.folders.atLeastTitle": "Conteggio parziale",
  "settings.folders.atLeast": "Conteggio interrotto a {n}: potrebbero essercene altri.",
  "settings.folders.unreachableTitle": "Cartella non raggiungibile",
  "settings.folders.unreachableHelp":
    "Controlla il percorso o collega il disco, poi riprova.",
  "settings.folders.confirm":
    "Togliere {percorso}? I frame restano nell'archivio; la cartella non entra pi\u00f9 nelle scansioni.",
  "settings.folders.stop": "Togli la cartella",
  // Chi ha spostato le foto (un altro disco, un'altra lettera, il NAS): stessa cartella, posto nuovo.
  "settings.folders.move": "Sposta",
  "settings.folders.move.what":
    "Il nuovo percorso di {percorso}, se i file si sono spostati: i frame restano.",
  "settings.folders.move.label": "Nuovo percorso",
  "settings.folders.move.placeholder": "Dati/Astro/Archivio",
  "settings.folders.already": "{percorso} \u00e8 gi\u00e0 fra le cartelle qui sopra: i suoi file si leggono gi\u00e0.",
  "settings.folders.move.same": "Stessi file in {percorso}",
  "settings.folders.move.keeps":
    "Cambia solo il percorso: i frame, le notti e le risposte restano.",
  "settings.scan.last": "Ultima scansione {giorno}, {ora}",
  "settings.scan.last.ok": "{nuovi}, nessun problema",
  "settings.scan.last.unread": "{nuovi} \u00b7 {nonLetti}",
  "settings.scan.never.how": "Scansiona legge le cartelle qui accanto.",
  "settings.scan.never.how.phone": "Scansiona legge le cartelle qui sopra.",
  "settings.scan.also.phone":
    "Vengono lette anche le sottocartelle. Si avvia anche da Scansiona, nel menu Altro.",
  "folders.move.foundTitle": "Cartella gi\u00e0 registrata",
  "folders.move.found":
    "Corrisponde a {percorso}: stessi file. I dati associati vengono mantenuti.",
  "folders.move.notSame": "I file non corrispondono: percorso non modificato.",
  "folders.move.exists": "Percorso gi\u00e0 presente.",
  "folders.move.unreachable": "Percorso non raggiungibile.",
  "folders.move.failed": "Modifica del percorso non riuscita.",
  // passo 38, testi concordati con Marco il 25/11/2026
  "folders.holds.titleOne": "Contiene una cartella già in elenco", // glifo-ok: testo concordato
  "folders.holds.title": "Contiene cartelle già in elenco", // glifo-ok: testo concordato
  "folders.holds.one":
    "{percorso} contiene {cartelle}. Sostituirla con {percorso}? I suoi frame e le tue risposte restano; si leggono solo i file nuovi.",
  "folders.holds.many":
    "{percorso} contiene {cartelle}. Sostituirle con {percorso}? I loro frame e le tue risposte restano; si leggono solo i file nuovi.",
  "folders.holds.item": "{percorso} ({n} frame)",
  "folders.inside.title": "Già dentro una cartella in elenco", // glifo-ok: testo concordato
  "folders.inside": "{percorso} sta dentro {dentro}: i suoi file si leggono già.", // glifo-ok: testo concordato

  // Impostazioni.dc.html, Siti (v82): Il sito, Il cielo del sito, Nuovo sito
  "sites.add": "+ Aggiungi sito", // glifo-ok: testo della tavola
  "sites.card": "Il sito",
  "sites.name.empty": "Scrivi un nome.",
  "sites.name.taken": "C'\u00e8 gi\u00e0 un sito con questo nome.",
  "sites.coords.place": "dalla ricerca per nome",
  "sites.coords.declared": "scritte a mano",
  "sites.elevation": "Altitudine",
  "sites.elevation.m": "{n} m",
  "sites.elevation.service": "dal modello del terreno",
  "sites.elevation.declared": "scritta a mano",
  "sites.elevation.none.why": "il modello del terreno non ha risposto",
  "sites.zone": "Fuso orario",
  "sites.zone.value": "{fuso} \u00b7 {scarto}",
  "sites.zone.from": "dalle coordinate",
  "sites.zone.none": "non riconosciuto",
  "sites.nights.sub": "riprese su questo sito",
  "sites.default.use": "Usa come predefinito",
  "sites.default.what": "Il sito dei conti quando una notte non ne ha uno.",
  "sites.delete": "Elimina il sito",
  "sites.delete.hasNights": "Ha {n} notti: non si elimina. Le notti restano col loro sito.",
  "sites.delete.hasNights.one": "Ha 1 notte: non si elimina. La notte resta col suo sito.",
  "sites.delete.isDefault": "\u00c8 il sito predefinito: prima selezionane un altro.",
  "sites.delete.free": "Non ha notti: si elimina senza perdere niente.",
  "sites.delete.ask": "Eliminare {nome}? Non ha notti.",
  // Impostazioni.dc.html, l'orizzonte (v139, 51-66 e 87-103)
  "sites.horizon": "Orizzonte",
  "sites.horizon.none": "Nessun orizzonte.",
  "sites.horizon.today": "importato oggi",
  "sites.horizon.yesterday": "importato ieri",
  "sites.horizon.on": "importato il {giorno}",
  "sites.horizon.file.lines": "{n} righe",
  "sites.horizon.file.import": "Importa il .hrz",
  "sites.horizon.file.replace": "Sostituisci il .hrz",
  "sites.horizon.file.remove": "Togli il .hrz",
  "sites.horizon.file.aria": "File .hrz dell'orizzonte del sito",
  "sites.horizon.file.what": ".hrz di N.I.N.A. · bordo basso", // glifo-ok: testo della tavola
  "sites.horizon.file.unreadable": "File non leggibile: servono righe «azimut altezza».", // glifo-ok: testo della tavola
  "sites.horizon.fileOnly": "Solo .hrz: niente bordo alto.",
  "sites.horizon.points": "Punti dei bordi",
  "sites.horizon.points.count": "{b} punti del bordo basso, {a} del bordo alto",
  "sites.horizon.points.import": "Importa i punti",
  "sites.horizon.points.replace": "Sostituisci i punti",
  "sites.horizon.points.remove": "Togli i punti",
  "sites.horizon.points.aria": "Tabella dei punti dei bordi",
  "sites.horizon.points.what": "azimut; altezza; basso|alto · una riga per punto", // glifo-ok: testo della tavola
  "sites.horizon.points.unreadable":
    "Tabella non leggibile: righe «azimut; altezza; basso|alto», almeno due per bordo.", // glifo-ok: testo della tavola
  "sites.horizon.joined": ".hrz e punti uniti: bordo basso il più alto dei due.", // glifo-ok: testo della tavola
  "sites.horizon.margin": "Margine dai bordi",
  "sites.horizon.margin.aria": "Margine dai bordi, in gradi",
  "sites.horizon.margin.start": "partenza 2°", // glifo-ok: testo della tavola
  "sites.horizon.low": "basso",
  "sites.horizon.high": "alto",
  "sites.horizon.point": "{direzione} {az}° · bordo {bordo} {h}°", // glifo-ok: testo della tavola
  "sites.horizon.point.remove": "Togli il punto {az}°, bordo {bordo}", // glifo-ok: testo della tavola
  "sites.horizon.point.last": "A un bordo servono almeno due punti.",
  "sites.horizon.point.removed": "Punto tolto.",
  "sites.horizon.point.undo": "Annulla",
  "sites.horizon.card": "L'orizzonte a 360°", // glifo-ok: testo della tavola
  "sites.horizon.card.sub": "visto dall'alto · N in alto, E a destra", // glifo-ok: testo della tavola
  "sites.horizon.reading.low": "bordo basso {h}", // glifo-ok: testo della tavola
  "sites.horizon.reading.floor": "bordo basso {h} (conta l'altezza minima, {n})", // glifo-ok: testo della tavola
  "sites.horizon.reading.noLow": "nessun bordo basso",
  "sites.horizon.reading.free": "libero fino allo zenit",
  "sites.horizon.reading.walled": "nessun cielo utile",
  "sites.horizon.reading.high": "bordo alto {h}: il cielo utile va da {da} a {a}", // glifo-ok: testo della tavola
  "sites.horizon.reading.closed": "bordo alto {h}: nessun cielo utile", // glifo-ok: testo della tavola
  "sites.horizon.legend.shape": "sagoma degli ostacoli",
  "sites.horizon.legend.covered": "sotto il bordo basso e sopra il bordo alto: coperto",
  "sites.horizon.legend.points": "punti segnati: pieno = bordo basso, vuoto = bordo alto",
  "sites.horizon.legend.floor": "altezza minima, deep sky: {n}° · dal Planner", // glifo-ok: testo della tavola
  "sites.horizon.legend.over": "tratto spesso = la sagoma supera la linea: conta la sagoma",
  "sites.horizon.aria": "Orizzonte del sito a 360°. Frecce: un grado. Maiusc e frecce: 15°.", // glifo-ok: testo della tavola
  "sites.sky.card": "Il cielo del sito",
  "sites.sky.sub": "quattro vie, una alla volta",
  "sites.sky.now": "Ora",
  "sites.sky.from": "Da dove viene",
  "sites.sky.from.group": "Da dove viene il cielo",
  "sites.sky.class": "Bortle {n} \u2013 {cielo}",
  "sites.sky.da.frames": "dalle misure dei frame: SQM {sqm}, {n} notti",
  "sites.sky.da.scale": "scritto a mano",
  "sites.sky.da.measured": "SQM {sqm} scritto a mano",
  "sites.sky.da.service": "SQM {sqm} dalla mappa del servizio del cielo",
  "sites.sky.da.empty": "lasciato vuoto",
  "sites.sky.way.frames": "Dalle misure",
  "sites.sky.way.scale": "Bortle a mano",
  "sites.sky.way.measured": "SQM a mano",
  "sites.sky.way.service": "Dalla mappa",
  "sites.sky.leaveEmpty": "Lascia vuoto",
  "sites.sky.classes": "Classe di Bortle",
  "sites.sky.sqm": "SQM del sito, in magnitudini per secondo d'arco quadrato",
  "sites.sky.sqm.example": "21,4",
  "sites.sky.sqm.unit": "mag/\u2033\u00b2",
  "sites.sky.note.frames": "Segue le misure: quando la classe misurata cambia, lo dice.",
  "sites.sky.note.frames.few": "Finch\u00e9 le misure non bastano il sito resta senza cielo.",
  "sites.sky.note.scale": "Da 1, cielo buio, a 9, centro citt\u00e0.",
  "sites.sky.note.measured":
    "Da un misuratore SQM, in magnitudini per secondo d'arco quadrato; la classe si ricava con la tabella di ASTAP.",
  "sites.sky.note.service":
    "La mappa della luce artificiale dice il cielo senza misure; le misure dei frame, quando bastano, propongono di correggerlo.",
  "sites.sky.note.service.nokey": "Serve la chiave del servizio del cielo, in Servizi.",
  "sites.sky.note.empty":
    "Nessun cielo: dove serve, i conti lo dicono. Si seleziona una delle quattro vie.",
  "sites.sky.map.failed":
    "La mappa del servizio del cielo non ha risposto: il cielo resta com'era.",
  "sites.sky.prop": "Le misure di {sito} dicono {classe} (SQM {sqm}, {n} notti in {m} mesi).",
  "sites.sky.prop.has": "Nel sito c'\u00e8 Bortle {b}.",
  "sites.sky.prop.none": "Il sito non ha un cielo.",
  "sites.sky.use": "Usa Bortle {b}",
  "sites.sky.keep": "Lascia Bortle {b}",
  "sites.sky.done.use": "Bortle {b} nel sito, dalle misure.",
  "sites.sky.done.keep": "Resta Bortle {b}; si propone di nuovo solo se la classe misurata cambia.",
  "sites.sky.done.keepEmpty":
    "Il sito resta senza cielo; si propone di nuovo solo se la classe misurata cambia.",
  "sites.months.aria": "{n} mesi misurati sugli ultimi 12",
  "sites.month.on": "{mese}: misurato",
  "sites.month.off": "{mese}: nessuna notte",
  "sites.months.none": "Nessuna notte misurata: le misure arrivano con le notti.",
  "sites.months.noBias": "Nessuna notte misurata: serve il bias della camera \u00b7 Bias (ADU) in Attrezzatura.",
  "sites.months.enough": "Misurato su {n} notti in {m} mesi: SQM {sqm}, {classe}.",
  "sites.months.few": "Servono notti in almeno 4 mesi, senza buchi di oltre 3: finora {notti} in {mesi}.",
  "sites.months.rule":
    "Contano i frame con lo SQM e il bias della camera, Sole sotto \u221218\u00b0, Luna sotto \u22125\u00b0, oggetto sopra 30\u00b0: una mediana per notte, poi la mediana delle notti. Almeno 4 mesi senza buchi di oltre 3, sugli ultimi 12 fino all'ultima notte misurata. L'app propone, tu scegli: non lo cambia da sola.",
  "sites.new": "Nuovo sito",
  "sites.new.sub": "per nome o per coordinate",
  "sites.new.how": "Come trovare il sito",
  "sites.new.byCoords": "Per coordinate",
  "sites.new.place": "Nome del luogo",
  "sites.new.place.example": "per esempio Monte Grappa",
  "sites.new.chosen": "✓ scelto", // glifo-ok: testo della tavola
  "sites.new.choose": "›", // glifo-ok: testo della tavola
  "sites.new.none": "Nessun risultato per \u00ab{q}\u00bb: prova un altro nome o scrivi le coordinate.",
  "sites.new.lat.example": "45,87 N",
  "sites.new.lon.example": "11,80 E",
  "sites.new.elevation": "Altitudine, in metri",
  "sites.new.elevation.unit": "m",
  "sites.new.elevation.model": "dal modello del terreno: si cambia",
  "sites.new.elevation.hand": "scritta a mano \u00b7 il modello del terreno dice {n} m",
  "sites.new.preview.failed": "Fuso e altitudine non letti: AstroLog non risponde, riprova.",
  "sites.new.after": "Il cielo e l'orizzonte si scelgono dopo, nel sito.",
  "settings.site.failed": "Siti non disponibili",
  "settings.backup": "Backup",
  // SezioneServizi.dc.html, Backup (v82); la nota corretta: le chiavi restano nel file (Marco 16/11)
  "backup.intro":
    "Le tue risposte (siti, attrezzatura, quello che hai confermato) e le impostazioni stanno in un file accanto al database: se il database si rovina, si rimettono da l\u00ec.",
  "backup.when": "Ultimo backup: {giorno}, {ora}",
  "backup.file": "File",
  "backup.written": "Scritto l'ultima volta",
  "backup.written.when": "{giorno}, {ora} \u00b7 {kb} KB",
  "backup.written.never": "non ancora: si scrive alla prima risposta",
  "backup.note":
    "Il file porta le risposte e le impostazioni. Esporta non porta le chiavi dei servizi n\u00e9 il percorso di ASTAP; Importa fa lo stesso ripristino del primo avvio.",
  "backup.unreadable.title": "Il file delle risposte non si legge",
  "backup.unreadable.text":
    "{file} \u00e8 rovinato o non \u00e8 un file di AstroLog. Il database non cambia: si scrive un file nuovo alla prossima risposta.",
  "backup.notRestored.title": "Ripristino non riuscito",
  "backup.notRestored.text":
    "Nessuna risposta e nessuna impostazione \u00e8 cambiata: AstroLog non risponde, riprova.",
  "backup.export": "Esporta",
  "backup.import": "Importa",
  "backup.imported": "Risposte importate: le cartelle si rileggono.",
  "backup.notABackup": "File di backup non valido.",
  "backup.folderRefused": "Nel file c'\u00e8 una cartella che qui non si pu\u00f2 usare: {percorso}. Non ho importato niente.",
  "backup.exportFailed": "Esportazione non riuscita.",
  "backup.importFailed": "Importazione non riuscita.",
  "backup.failed": "Stato del backup non disponibile",
  "backup.count.answers": "conferme",
  "backup.count.gear": "strumenti e filtri",
  "backup.restoring": "Ripristino…", // glifo-ok: testo della tavola
  "backup.found.title": "Backup trovato",
  "backup.found.question": "Ripristinare i dati salvati? Le cartelle si rileggono.",
  "backup.found.decline": "Inizia da zero",
  // Impostazioni.dc.html, Selezione dei frame (v82, 151-172); gruppo con offset e binning (ADR 0050)
  "settings.selection.sub": "le partenze delle soglie, per setup e filtro",
  "settings.selection.failed": "Partenze non disponibili",
  "settings.selection.empty":
    "Nessun setup con frame misurati: le partenze si scelgono per setup e filtro. Scansiona le cartelle, poi torna qui.",
  "settings.selection.under":
    "{setup} \u00b7 {filtro} \u00b7 valgono per ogni gruppo di questo setup e filtro (oggetto, posa, guadagno, offset e binning), finch\u00e9 nella Selezione non le cambi per un gruppo.",
  "settings.selection.cmp": "Confronto per {misura}",
  "settings.selection.value": "Valore per {misura}",
  "settings.selection.kind": "Come si conta {misura}",
  "settings.selection.kind.group": "rispetto al gruppo",
  "settings.selection.kind.setup": "rispetto al setup",
  "settings.selection.kind.valueIn": "valore, in {u}",
  "settings.selection.start": "partenza {soglia}{spenta} \u00b7 {fonte}",
  "settings.selection.start.off": ", spenta",
  "settings.selection.src.qn": "Rousseeuw & Croux 1993",
  "settings.selection.src.eccentricity":
    "solo le pi\u00f9 allungate: le allunga il setup \u00b7 Rousseeuw & Croux 1993",
  // la tavola ripete "spenta": la riga lo dice gia' dalla partenza
  "settings.selection.src.background": "cambia con la Luna \u00b7 Rousseeuw & Croux 1993",
  "settings.selection.src.altitude": "come il Planner (di fabbrica 30°, massa d'aria 2, AAVSO)", // glifo-ok: gradi
  "settings.selection.src.signal_weight":
    "il peso con cui si integra \u00b7 Rousseeuw & Croux 1993",
  "settings.selection.src.trails": "ogni scia trovata dall'app (da 0 a 16 per frame)",
  "settings.selection.src.sky_rate":
    "si confronta fra frame con posa diversa \u00b7 Rousseeuw & Croux 1993",
  "settings.selection.src.moon_altitude":
    "dall'orizzonte, quando sorge: come la regola della Luna",
  "settings.selection.src.moon_illumination": "il limite della Luna delle Impostazioni (regola di ING)",
  "settings.selection.formula.source":
    "per tutti i filtri del setup \u00b7 si controlla nella Selezione, sui frame",
  "settings.selection.note":
    "La Selezione dei frame parte da questi valori. L\u00ec li cambi solo per il gruppo che guardi; qui si salvano per tutti.",
  "settings.selection.how": "Come funzionano",
  "settings.selection.how.mark": "soglia: frame da scartare",
  "settings.selection.how.hand": "a mano: vince sempre",
  "settings.selection.how.group": "gruppo: oggetto, setup, filtro, posa, gain, offset, binning",
  "settings.selection.how.relative": "rispetto al gruppo: dispersioni dalla mediana, partenza {k}",
  "settings.selection.how.limit": "al limite: entro una dispersione",
  "settings.selection.how.here": "qui: partenze per tutti i gruppi",
  "settings.selection.how.formula": "formula: tutte le misure",
  "settings.selection.how.unmeasured": "non misurati: fuori",
}
