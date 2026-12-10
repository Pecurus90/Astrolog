/** I testi di **Impostazioni**. File suo: `it.ts` e' al tetto di righe, e si spezza per area. */
export const itImpostazioni = {
  "settings.sections": "Sezioni",
  // Impostazioni.dc.html `SEZ`: nome e riga di ogni sezione
  "settings.general": "Generale",
  "settings.general.sub": "nome, lingua e tema",
  "settings.site.sub": "coordinate, cielo e orizzonte, uno per sito",
  "settings.folders.sub": "dove sono i file",
  "settings.solver.sub": "identificazione degli oggetti",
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
  "settings.retry": "Riprova",
  "settings.general.name": "Nome utente",
  "settings.general.name.placeholder": "Il tuo nome",
  "settings.general.saved": "✓ Salvato", // glifo-ok: segno della tavola
  "settings.general.language": "Lingua",
  "settings.general.language.why": "Le parole dell'app. I nomi letti dai file restano come sono.",
  "settings.general.theme.sub": "come si vede l'app",
  "settings.folders": "Cartelle e scansione",
  // Impostazioni.dc.html, Meteo (v82)
  "settings.weather": "Meteo",
  "settings.weather.sub": "la previsione",
  "settings.weather.card": "Previsione",
  "settings.weather.opens": "Meteo apre su",
  "settings.weather.deepSky": "Deep sky",
  "settings.weather.sun": "Sole",
  "settings.weather.sunOff": "Sole spento: arriva col Sole, insieme al Sistema solare.",
  "settings.weather.sources": "Fonti: Open-Meteo per il meteo, Meteoblue per il seeing.",
  "settings.weather.sources.phone":
    "Fonti: Open-Meteo per il meteo, Meteoblue per il seeing. La chiave Meteoblue sta in Servizi.",
  "settings.weather.key": "La chiave Meteoblue, per il seeing, sta in Servizi.",
  "settings.weather.openServices": "Apri Servizi",
  // Impostazioni.dc.html, ASTAP (v82)
  "settings.solver": "ASTAP",
  "settings.solver.loading": "Caricamento di ASTAP",
  "settings.solver.sub.card": "il programma che identifica il campo dalle stelle (plate solving)",
  "settings.solver.what": "Il programma che identifica il campo dalle stelle (plate solving).",
  "settings.solver.from": "Da dove viene",
  "settings.solver.channel": "installato a parte, da hnsky.org",
  "settings.solver.channel.sub":
    "ASTAP non \u00e8 nel pacchetto di AstroLog: si installa e si aggiorna da solo.",
  // sul NAS il percorso lo decide ASTROLOG_ASTAP (#95, Marco 19/11)
  "settings.solver.channel.admin": "impostato da chi gestisce il NAS",
  "settings.solver.channel.admin.sub":
    "Qui non si cambia: lo decide la variabile ASTROLOG_ASTAP del container.",
  "settings.solver.path": "Percorso del programma",
  "settings.solver.pathHelp":
    "Il percorso deve terminare con il programma (astap_cli). \u00abCercalo tu\u00bb propone un percorso, non lo scrive.",
  "settings.solver.checking": "Verifica\u2026",
  "settings.solver.notThere": "ASTAP non trovato in questo percorso.",
  "settings.solver.notThere.why": "Il percorso deve terminare con il programma (astap_cli).",
  "settings.solver.none": "ASTAP non trovato.",
  "settings.solver.wrongEnv": "ASTROLOG_ASTAP punta a un file che non esiste: {percorso}",
  "settings.solver.wrongEnv.why":
    "Cercalo tu la salta; l'analisi si ferma qui finch\u00e9 non scegli un percorso.",
  "settings.solver.foundAt": "{percorso} \u00b7 {come}",
  "settings.solver.from.declared": "percorso inserito manualmente",
  "settings.solver.from.env": "variabile ASTROLOG_ASTAP",
  "settings.solver.from.path": "PATH di sistema",
  "settings.solver.from.known_place": "cartella di installazione predefinita",
  "settings.solver.search": "Cercalo tu",
  "settings.solver.searching": "Cerco\u2026",
  "settings.solver.searchedFound": "Trovato in {percorso}",
  "settings.solver.searchedKeeps": "Il percorso non cambia finch\u00e9 non lo scegli.",
  "settings.solver.searchedNothing": "ASTAP non trovato nel PATH n\u00e9 nelle cartelle di installazione predefinite.",
  "settings.solver.adopt": "Usa questo percorso",
  "settings.solver.failed": "Percorso di ASTAP non disponibile.",
  "settings.solver.searchFailed": "Ricerca non riuscita.",
  "settings.solver.cat": "Catalogo {nome}",
  "settings.solver.cat.found": "\u2713 trovato", // glifo-ok: testo della tavola
  "settings.solver.cat.d05": "piccolo, per i campi larghi",
  "settings.solver.cat.d50": "consigliato: va bene per quasi tutti i campi",
  "settings.solver.cat.d80": "per i campi molto stretti",
  "settings.solver.cats": "Cataloghi",
  "settings.solver.cats.none": "? nessun catalogo", // glifo-ok: testo della tavola
  "settings.solver.cats.none.why": "Senza catalogo gli oggetti non vengono identificati.",
  "settings.solver.advice":
    "Consigliato D50, nella cartella di ASTAP; D80 per i campi molto stretti. I cataloghi si riconoscono dal nome dei file.",
  "settings.solver.site": "ASTAP e i cataloghi, sul sito di hnsky.org \u2197", // glifo-ok: testo della tavola
  "settings.site": "Siti",
  // Impostazioni.dc.html, Luna (v82); fonti nel registro (config.py KEYS e MOON_FLOORS)
  "settings.moon": "Luna",
  "settings.moon.good": "Banda larga buona fino a",
  "settings.moon.limit": "Banda larga al limite fino a",
  "settings.moon.aria": "{riga}, in percento",
  "settings.moon.good.source": "regola di ING: buio sotto 0,25",
  "settings.moon.limit.source": "regola di ING: grigio fino a 0,65",
  "settings.moon.above": "La Luna conta sopra",
  "settings.moon.above.tess": "rete TESS: sotto \u22125\u00b0 il cielo non sente la Luna",
  "settings.moon.above.horizon": "dall'orizzonte, quando sorge",
  "settings.moon.above.none": "nessuna convenzione: scegli tu",
  "settings.moon.horizon": "l'orizzonte",
  "settings.moon.deg": "{n}\u00b0",
  "settings.moon.range": "Un numero da {min} a {max}.",
  "settings.moon.atLeast": "Deve essere almeno {n}%.",
  "settings.moon.dark": "Sotto un cielo buio la Luna disturba prima: abbassa le percentuali.",
  "settings.moon.now": "Ora: buona fino al {buona}%, al limite fino al {limite}%, conta sopra {sopra}.",
  // Impostazioni.dc.html, Planner (v82, 191-203 and 400-412): SG, lbR, notteR
  "settings.planner": "Planner",
  "settings.planner.sub": "soglie, con la partenza e la fonte",
  "settings.planner.alt": "Altezza minima, deep sky",
  "settings.planner.alt.source": "massa d'aria 2",
  "settings.planner.min": "Durata minima sopra l'altezza",
  "settings.planner.season": "Mesi buoni: quota delle ore del mese migliore",
  "settings.planner.season.source": "nessuna convenzione: scegli tu (due terzi)",
  "settings.planner.month": "Mesi buoni: ore visibili almeno, il 15 del mese",
  "settings.planner.none": "nessuna convenzione: scegli tu",
  "settings.planner.new": "Progetto nuovo: ore in tutto, divise fra i filtri",
  "settings.planner.new.broad": "Progetto nuovo: posa in banda larga",
  "settings.planner.new.narrow": "Progetto nuovo: posa in banda stretta",
  "settings.planner.new.frame.source": "nessuna convenzione: dipende da cielo e camera",
  "settings.planner.start": "partenza {v} · {fonte}", // glifo-ok: testo della tavola
  "settings.planner.changed": "· cambiato", // glifo-ok: testo della tavola
  "settings.planner.readers": "Il Planner, Progetti e il Piano della notte leggono questi valori.",
  "settings.planner.reset": "Rimetti i valori di partenza",
  "settings.planner.range": "Un numero da {min} a {max}.",
  "settings.planner.deg": "{n}°", // glifo-ok: testo della tavola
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
  "settings.nina.sub": "il plugin: camere, dithering",
  "settings.nina.loading": "Carico le camere dall\u{2019}Attrezzatura\u{2026}",
  "settings.nina.failed": "Le camere non si caricano",
  "settings.nina.failed.why":
    "AstroLog non risponde: gain, offset e binning restano quelli salvati, il Planner li usa lo stesso.",
  "settings.nina.empty": "Nessuna camera in Attrezzatura",
  "settings.nina.empty.why":
    "Gain, offset e binning si danno per camera. Aggiungi la camera in Attrezzatura: la riga compare qui da sola.",
  "settings.nina.empty.gear": "Apri Attrezzatura",
  "settings.nina.dither.note":
    "Parte da {n}, come \u{00ab}Dither after exposures\u{00bb} in N.I.N.A.: un dithering dopo ogni frame.",
  "settings.nina.sequences": "Sequenze del Planner",
  "settings.nina.sequences.sub": "Come il Planner prepara la sequenza di N.I.N.A.",
  "settings.nina.dither": "Dithering",
  "settings.nina.dither.every": "ogni",
  "settings.nina.dither.frames": "frame",
  "settings.nina.dither.aria": "Dithering ogni quanti frame",
  "settings.nina.cameras": "Camere",
  "settings.nina.cameras.sub":
    "Gain, offset e binning di partenza, uno per la banda larga e uno per la banda stretta. Nel Planner ogni riga di filtro parte da qui e si cambia per il progetto.",
  "settings.nina.cameras.table": "Gain, offset e binning per camera",
  "settings.nina.cameras.note":
    "Una camera a colori ha una riga sola: niente filtri a banda stretta separati. Le camere vengono dall\u{2019}Attrezzatura.",
  "settings.nina.col.camera": "Camera",
  "settings.nina.col.band": "Banda",
  "settings.nina.col.gain": "Gain",
  "settings.nina.col.offset": "Offset",
  "settings.nina.col.binning": "Binning",
  "settings.nina.band.broad": "banda larga",
  "settings.nina.band.narrow": "banda stretta",
  "settings.nina.band.colour": "a colori",
  "settings.nina.gain.aria": "Gain, {c}, {b}",
  "settings.nina.offset.aria": "Offset, {c}, {b}",
  "settings.nina.binning.aria": "Binning, {c}, {b}",
  "settings.services": "Servizi",
  // SezioneServizi.dc.html, Servizi (v82); "non vanno nel file esportato": Marco 16/11
  "settings.services.intro":
    "Le chiavi dei servizi in un posto solo: il Meteo e i Siti le leggono da qui. Si vede solo come finisce ogni chiave; le chiavi non escono dal computer e non vanno nel file esportato.",
  "settings.services.where": "Dove si prende ↗", // glifo-ok: testo della tavola
  "settings.services.key": "Chiave",
  "settings.services.change": "Cambia",
  "settings.services.remove": "Togli",
  "settings.services.check": "Verifica",
  "settings.services.paste": "Incolla la chiave",
  "settings.services.aria": "Chiave di {servizio}",
  "settings.services.cancel": "Annulla",
  "settings.services.loading": "Caricamento dei servizi",
  "settings.services.failed": "Servizi non disponibili.",
  "settings.services.meteoblue": "Meteoblue",
  "settings.services.meteoblue.what": "Il seeing della notte in secondi d'arco, nel Meteo.",
  "settings.services.meteoblue.without": "Senza la chiave il seeing è solo una stima dal vento in quota, quando è forte: «scarso».", // glifo-ok: testo della tavola
  "settings.services.sky": "Servizio del cielo · lightpollutionmap.info", // glifo-ok: testo della tavola
  "settings.services.sky.what":
    "Il cielo di un sito dal World Atlas della luce artificiale, senza misure: una delle quattro vie del cielo, in Siti. La chiave è gratuita: si chiede con una email all'autore del sito; vale 500 richieste al giorno.", // glifo-ok: testo della tavola
  "settings.services.sky.without":
    "Senza la chiave, in Siti la via «Dalla mappa» si può scegliere ma non dà un cielo finché non la aggiungi; le altre tre funzionano.", // glifo-ok: testo della tavola
  // Com'e' andata la Verifica: il backend manda il codice, qui la frase.
  "settings.services.ok": "Chiave valida, salvata.",
  "settings.services.removed": "Chiave tolta.",
  "settings.services.refused": "Chiave rifiutata: controlla la chiave sul sito del servizio e incollala di nuovo.",
  "settings.services.limited": "Meteoblue non risponde per ora: crediti o richieste esauriti. La chiave \u00e8 buona, riprovo pi\u00f9 tardi.",
  "settings.services.unreachable": "{servizio} non risponde: chiave non verificata e non salvata. Riprova più tardi.", // glifo-ok: testo della tavola
  "settings.services.bad_answer": "Risposta non valida da {servizio}: chiave non salvata.",
  "settings.services.spent_today":
    "Il servizio del cielo ha finito le richieste di oggi: chiave non verificata e non salvata. Riprova domani.",
  "settings.services.sendFailed": "AstroLog non risponde: chiave non inviata. Riprova.",

  // Impostazioni.dc.html, Cartelle e scansione (v82)
  "settings.folders.title": "Cartelle",
  "settings.folders.count": "{n} cartelle",
  "settings.folders.count.one": "1 cartella",
  "settings.folders.loading": "Caricamento delle cartelle",
  "settings.folders.frames": "{n} frame in archivio",
  "settings.folders.frames.one": "1 frame in archivio",
  "settings.folders.frames.kept": "{n} frame restano in archivio",
  "settings.folders.frames.kept.one": "1 frame resta in archivio",
  "settings.folders.unreachable.line": "non raggiungibile \u00b7 {frame}",
  "settings.folders.empty": "Nessuna cartella: l'archivio \u00e8 vuoto.",
  "settings.folders.failed": "Cartelle non disponibili.",
  "settings.folders.add.title": "Aggiungi una cartella",
  "settings.folders.label": "Percorso della cartella",
  "settings.folders.placeholder": "Dati/Astro/2026",
  "settings.folders.help": "Vengono lette anche le sottocartelle.",
  "settings.folders.help.nas":
    "Percorso interno al container, non quello del computer: scegli dall'elenco o scrivilo.",
  "settings.folders.nas.here": "Cartella corrente:",
  "settings.folders.nas.up": "\u2191 Cartella superiore", // glifo-ok: testo della tavola
  "settings.folders.nas.none": "Nessuna sottocartella.",
  "settings.folders.nas.select": "Seleziona questa cartella",
  "settings.folders.look": "Verifica",
  "settings.folders.checking": "Verifica\u2026",
  "settings.folders.add": "Aggiungi cartella",
  "settings.folders.lookFailed": "Verifica non riuscita.",
  "settings.folders.addFailed": "Aggiunta non riuscita.",
  "settings.folders.removeFailed": "La cartella non si \u00e8 tolta: AstroLog non risponde, riprova.",
  "settings.folders.foundTitle": "File trovati",
  "settings.folders.found": "{n} file FITS",
  "settings.folders.found.one": "1 file FITS",
  "settings.folders.found.where": "{file} \u00b7 {percorso}",
  // Il conteggio si e' fermato al suo tetto di tempo: e' un pavimento, non un totale.
  "settings.folders.atLeastTitle": "Conteggio parziale",
  "settings.folders.atLeast": "Conteggio interrotto a {n}: potrebbero essercene altri.",
  "settings.folders.unreachableTitle": "Cartella non raggiungibile",
  "settings.folders.unreachableHelp":
    "Controlla il percorso o collega il disco, poi riprova.",
  "settings.folders.remove": "Togli",
  "settings.folders.confirm":
    "Togliere {percorso}? I frame restano nell'archivio; la cartella non entra pi\u00f9 nelle scansioni.",
  "settings.folders.cancel": "Annulla",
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
  "settings.scan.never": "Nessuna scansione finora",
  "settings.scan.never.how": "Scansiona legge le cartelle qui accanto.",
  "settings.scan.never.how.phone": "Scansiona legge le cartelle qui sopra.",
  "settings.scan.also":
    "Vengono lette anche le sottocartelle. Si avvia anche da Scansiona, nel menu dell'ingranaggio.",
  "settings.scan.also.phone":
    "Vengono lette anche le sottocartelle. Si avvia anche da Scansiona, nel menu Altro.",
  "folders.move.foundTitle": "Cartella gi\u00e0 registrata",
  "folders.move.found":
    "Corrisponde a {percorso}: stessi file. I dati associati vengono mantenuti.",
  "folders.move.here": "Usa questo percorso",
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
  "folders.holds.replace": "Sostituisci",
  "folders.inside.title": "Già dentro una cartella in elenco", // glifo-ok: testo concordato
  "folders.inside": "{percorso} sta dentro {dentro}: i suoi file si leggono già.", // glifo-ok: testo concordato

  // Impostazioni.dc.html, Siti (v82): Il sito, Il cielo del sito, Nuovo sito
  "sites.add": "+ Aggiungi sito", // glifo-ok: testo della tavola
  "sites.list": "Siti",
  "sites.loading": "Caricamento dei siti",
  "sites.card": "Il sito",
  "sites.rename": "Rinomina",
  "sites.name": "Nome del sito",
  "sites.name.empty": "Scrivi un nome.",
  "sites.name.taken": "C'\u00e8 gi\u00e0 un sito con questo nome.",
  "sites.coords": "Coordinate",
  "sites.coords.place": "dalla ricerca per nome",
  "sites.coords.declared": "scritte a mano",
  "sites.elevation": "Altitudine",
  "sites.elevation.m": "{n} m",
  "sites.elevation.service": "dal modello del terreno",
  "sites.elevation.declared": "scritta a mano",
  "sites.elevation.none": "non nota",
  "sites.elevation.none.why": "il modello del terreno non ha risposto",
  "sites.zone": "Fuso orario",
  "sites.zone.value": "{fuso} \u00b7 {scarto}",
  "sites.zone.from": "dalle coordinate",
  "sites.zone.none": "non riconosciuto",
  "sites.nights": "Notti",
  "sites.nights.n": "{n} notti",
  "sites.nights.one": "1 notte",
  "sites.nights.none": "nessuna",
  "sites.nights.sub": "riprese su questo sito",
  "sites.default": "Predefinito",
  "sites.default.yes": "s\u00ec",
  "sites.default.no": "no",
  "sites.default.use": "Usa come predefinito",
  "sites.default.what": "Il sito dei conti quando una notte non ne ha uno.",
  "sites.delete": "Elimina il sito",
  "sites.delete.hasNights": "Ha {n} notti: non si elimina. Le notti restano col loro sito.",
  "sites.delete.hasNights.one": "Ha 1 notte: non si elimina. La notte resta col suo sito.",
  "sites.delete.isDefault": "\u00c8 il sito predefinito: prima scegline un altro.",
  "sites.delete.free": "Non ha notti: si elimina senza perdere niente.",
  "sites.delete.ask": "Eliminare {nome}? Non ha notti.",
  "sites.delete.yes": "Elimina",
  // Impostazioni.dc.html, l'orizzonte (v82, 51-58 e 79-90)
  "sites.horizon": "Orizzonte",
  "sites.horizon.none": "Nessun orizzonte: conta solo l'altezza minima.",
  "sites.horizon.unreadable": "Il file non si legge: servono almeno due righe azimut altezza.",
  "sites.horizon.read": "{n} punti · importato il {giorno}", // glifo-ok: testo della tavola
  "sites.horizon.read.today": "{n} punti · importato oggi", // glifo-ok: testo della tavola
  "sites.horizon.read.yesterday": "{n} punti · importato ieri", // glifo-ok: testo della tavola
  "sites.horizon.import": "Importa file",
  "sites.horizon.replace": "Sostituisci",
  "sites.horizon.remove": "Togli",
  "sites.horizon.file": "File dell'orizzonte del sito",
  "sites.horizon.what":
    "File dell'orizzonte di N.I.N.A.: azimut e altezza in gradi, una coppia per riga.",
  "sites.horizon.card": "L'orizzonte a 360°", // glifo-ok: testo della tavola
  "sites.horizon.card.sub": "visto dall'alto · N in alto, E a destra", // glifo-ok: testo della tavola
  "sites.horizon.reading": "{direzione} {az}°: ostacolo fino a {h}°", // glifo-ok: testo della tavola
  "sites.horizon.reading.floor": "{direzione} {az}°: ostacolo fino a {h}° · conta l'altezza minima", // glifo-ok: testo della tavola
  "sites.horizon.dir.0": "Nord",
  "sites.horizon.dir.1": "Nord-est",
  "sites.horizon.dir.2": "Est",
  "sites.horizon.dir.3": "Sud-est",
  "sites.horizon.dir.4": "Sud",
  "sites.horizon.dir.5": "Sud-ovest",
  "sites.horizon.dir.6": "Ovest",
  "sites.horizon.dir.7": "Nord-ovest",
  "sites.horizon.n": "N",
  "sites.horizon.e": "E",
  "sites.horizon.s": "S",
  "sites.horizon.w": "O",
  "sites.horizon.legend.shape": "sagoma degli ostacoli",
  "sites.horizon.legend.floor": "altezza minima, deep sky: {n}° · dal Planner", // glifo-ok: testo della tavola
  "sites.horizon.legend.over": "tratto spesso = la sagoma supera la linea: conta la sagoma",
  "sites.horizon.hint": "Passa sul disegno, o usa le frecce, per leggere ogni direzione.",
  "sites.horizon.hint.phone": "Tocca il disegno per leggere ogni direzione.",
  "sites.horizon.aria": "Orizzonte del sito a 360°. Frecce: un grado. Maiusc e frecce: 15°.", // glifo-ok: testo della tavola
  "sites.sky.card": "Il cielo del sito",
  "sites.sky.sub": "quattro vie, una alla volta",
  "sites.sky.now": "Ora",
  "sites.sky.from": "Da dove viene",
  "sites.sky.from.group": "Da dove viene il cielo",
  "sites.sky.class": "Bortle {n} \u2013 {cielo}",
  "sites.sky.none": "nessuno",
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
  "sites.sky.sqm.range": "Un numero da {min} a {max}.",
  "sites.sky.note.frames": "Segue le misure: quando la classe misurata cambia, lo dice.",
  "sites.sky.note.frames.few": "Finch\u00e9 le misure non bastano il sito resta senza cielo.",
  "sites.sky.note.scale": "Da 1, cielo buio, a 9, centro citt\u00e0.",
  "sites.sky.note.measured":
    "Da un misuratore SQM, in magnitudini per secondo d'arco quadrato; la classe si ricava con la tabella di ASTAP.",
  "sites.sky.note.service":
    "La mappa della luce artificiale dice il cielo senza misure; le misure dei frame, quando bastano, propongono di correggerlo.",
  "sites.sky.note.service.nokey": "Serve la chiave del servizio del cielo, in Servizi.",
  "sites.sky.note.empty":
    "Nessun cielo: dove serve, i conti lo dicono. Si sceglie una delle quattro vie.",
  "sites.sky.openServices": "Apri Servizi",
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
  "sites.months": "Le misure dei frame",
  "sites.months.aria": "{n} mesi misurati sugli ultimi 12",
  "sites.month.on": "{mese}: misurato",
  "sites.month.off": "{mese}: nessuna notte",
  "sites.months.none": "Nessuna notte misurata: le misure arrivano con le notti.",
  "sites.months.noBias": "Nessuna notte misurata: serve il bias della camera \u00b7 Bias (ADU) in Attrezzatura.",
  "sites.months.enough": "Misurato su {n} notti in {m} mesi: SQM {sqm}, {classe}.",
  "sites.months.few": "Servono notti in almeno 4 mesi, senza buchi di oltre 3: finora {notti} in {mesi}.",
  "sites.months.nights": "{n} notti",
  "sites.months.nights.one": "1 notte",
  "sites.months.months": "{n} mesi",
  "sites.months.months.one": "1 mese",
  "sites.months.rule":
    "Contano i frame con lo SQM e il bias della camera, Sole sotto \u221218\u00b0, Luna sotto \u22125\u00b0, oggetto sopra 30\u00b0: una mediana per notte, poi la mediana delle notti. Almeno 4 mesi senza buchi di oltre 3, sugli ultimi 12 fino all'ultima notte misurata. L'app propone, tu scegli: non lo cambia da sola.",
  "sites.new": "Nuovo sito",
  "sites.new.sub": "per nome o per coordinate",
  "sites.new.how": "Come trovare il sito",
  "sites.new.byName": "Per nome",
  "sites.new.byCoords": "Per coordinate",
  "sites.new.place": "Nome del luogo",
  "sites.new.place.example": "per esempio Monte Grappa",
  "sites.new.search": "Cerca",
  "sites.new.searching": "Cerco\u2026",
  "sites.new.chosen": "✓ scelto", // glifo-ok: testo della tavola
  "sites.new.choose": "›", // glifo-ok: testo della tavola
  "sites.new.none": "Nessun luogo con questo nome: prova un altro nome o scrivi le coordinate.",
  "sites.new.lat": "Latitudine",
  "sites.new.lon": "Longitudine",
  "sites.new.lat.example": "45,87 N",
  "sites.new.lon.example": "11,80 E",
  "sites.new.coords.help": "Virgola o punto, e la lettera del verso: N, S, E, O.",
  "sites.new.name": "Nome",
  "sites.new.elevation": "Altitudine, in metri",
  "sites.new.elevation.unit": "m",
  "sites.new.elevation.model": "dal modello del terreno: si cambia",
  "sites.new.elevation.hand": "scritta a mano \u00b7 il modello del terreno dice {n} m",
  "sites.new.preview.failed": "Fuso e altitudine non letti: AstroLog non risponde, riprova.",
  "sites.new.save": "Salva sito",
  "sites.new.after": "Il cielo e l'orizzonte si scelgono dopo, nel sito.",
  "settings.site.title": "Siti di osservazione",
  "settings.site.what":
    "Il sito predefinito \u00e8 usato per le notti, Stanotte e il Meteo.",
  "settings.site.failed": "Siti non disponibili.",
  "settings.site.none": "Nessun sito",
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
    "AstroLog non risponde: nessuna risposta e nessuna impostazione \u00e8 cambiata. Riprova.",
  "backup.loading": "Caricamento del backup",
  "backup.export": "Esporta",
  "backup.import": "Importa",
  "backup.imported": "Risposte importate: le cartelle si rileggono.",
  "backup.notABackup": "File di backup non valido.",
  "backup.folderRefused": "Nel file c'\u00e8 una cartella che qui non si pu\u00f2 usare: {percorso}. Non ho importato niente.",
  "backup.exportFailed": "Esportazione non riuscita.",
  "backup.importFailed": "Importazione non riuscita.",
  "backup.failed": "Stato del backup non disponibile.",
  "backup.restoreFailed": "Ripristino non riuscito.",
  "backup.count.answers": "conferme",
  "backup.count.sites": "siti",
  "backup.count.folders": "cartelle",
  "backup.count.gear": "strumenti e filtri",
  "backup.restoring": "Ripristino…", // glifo-ok: testo della tavola
  "backup.found.title": "Backup trovato",
  "backup.found.question": "Ripristinare i dati salvati? Le cartelle si rileggono.",
  "backup.found.restore": "Ripristina",
  "backup.found.decline": "Inizia da zero",
  // Impostazioni.dc.html, Selezione dei frame (v82, 151-172); gruppo con offset e binning (ADR 0050)
  "settings.selection": "Selezione dei frame",
  "settings.selection.sub": "le partenze delle soglie, per setup e filtro",
  "settings.selection.loading": "Caricamento delle partenze",
  "settings.selection.failed": "Partenze non disponibili.",
  "settings.selection.empty":
    "Nessun setup con frame misurati: le partenze si scelgono per setup e filtro. Scansiona le cartelle, poi torna qui.",
  "settings.selection.setup": "Setup",
  "settings.selection.filter": "Filtro",
  "settings.selection.under":
    "{setup} \u00b7 {filtro} \u00b7 valgono per ogni gruppo di questo setup e filtro (oggetto, tempo di posa, guadagno, offset e binning), finch\u00e9 nella Selezione non le cambi per un gruppo.",
  "settings.selection.cmp": "Confronto per {misura}",
  "settings.selection.value": "Valore per {misura}",
  "settings.selection.kind": "Come si conta {misura}",
  "settings.selection.kind.group": "rispetto al gruppo",
  "settings.selection.kind.setup": "rispetto al setup",
  "settings.selection.kind.value": "valore",
  "settings.selection.kind.valueIn": "valore, in {u}",
  "settings.selection.changed": "\u00b7 cambiato",
  "settings.selection.start": "partenza {soglia}{spenta} \u00b7 {fonte}",
  "settings.selection.start.off": ", spenta",
  // Marco 1/12/2026: la riga Altezza parte dalla soglia dell'oggetto (ADR 0039), campo vuoto
  "settings.selection.objectLow": "la soglia dell'oggetto",
  // Marco 1/12: "dell'oggetto" non entra nei 72 px della tavola; lo dice la fonte
  "settings.selection.objectLow.placeholder": "\u2014",
  "settings.selection.src.qn": "Rousseeuw & Croux 1993",
  "settings.selection.src.eccentricity":
    "solo le pi\u00f9 allungate: le allunga il setup \u00b7 Rousseeuw & Croux 1993",
  // la tavola ripete "spenta": la riga lo dice gia' dalla partenza
  "settings.selection.src.background": "cambia con la Luna \u00b7 Rousseeuw & Croux 1993",
  "settings.selection.src.altitude": "esteso sotto {e}\u00b0, stella sotto {s}\u00b0",
  "settings.selection.src.signal_weight":
    "il peso con cui si integra \u00b7 Rousseeuw & Croux 1993",
  "settings.selection.src.trails": "ogni scia trovata dall'app (da 0 a 16 per frame)",
  "settings.selection.src.sky_rate":
    "si confronta fra tempi di posa diversi \u00b7 Rousseeuw & Croux 1993",
  "settings.selection.src.moon_altitude":
    "dall'orizzonte, quando sorge: come la regola della Luna",
  "settings.selection.src.moon_separation": "nessuna convenzione: scegli tu",
  "settings.selection.src.moon_illumination": "il limite della Luna delle Impostazioni (regola di ING)",
  "settings.selection.formula.source":
    "per tutti i filtri del setup \u00b7 si controlla nella Selezione, sui frame",
  "settings.selection.note":
    "La Selezione dei frame parte da questi valori. L\u00ec li cambi solo per il gruppo che guardi; qui si salvano per tutti.",
  "settings.selection.reset": "Rimetti i valori di partenza",
  "settings.selection.how": "Come funzionano",
  "settings.selection.how.mark":
    "Una soglia segna il frame da scartare; lo spostamento in \u00abscartate\u00bb lo fai tu, e si annulla.",
  "settings.selection.how.hand": "La scelta a mano vince sempre, anche se poi cambi la soglia.",
  "settings.selection.how.group":
    "Il gruppo \u00e8 oggetto, setup, filtro, tempo di posa, guadagno, offset e binning, con tutte le notti. Le soglie rispetto al gruppo si contano l\u00ec, sui frame misurati; sotto 10 frame tacciono e lo dicono.",
  "settings.selection.how.relative":
    "Rispetto al gruppo: quanto un frame si allontana dalla mediana, in dispersioni del gruppo; la partenza \u00e8 {k}. L'eccentricit\u00e0 si conta sul setup e solo verso l'alto: le stelle le allunga il setup.",
  "settings.selection.how.limit":
    "Al limite: dalla parte buona, entro una dispersione dalla soglia. Una soglia a valore non ha \u00abal limite\u00bb.",
  "settings.selection.how.here":
    "Qui si salvano le partenze, per tutti i gruppi. Nella Selezione dei frame le cambi solo per il gruppo che guardi: l\u00ec restano \u00abcambiata per questo gruppo\u00bb, con Ripristina.",
  "settings.selection.how.formula":
    "La formula legge tutte le misure dei frame, anche quelle senza soglia: l'elenco \u00abAggiungi\u2026\u00bb della Selezione le mostra.",
  "settings.selection.how.unmeasured":
    "I frame non ancora misurati restano fuori: le soglie non li toccano.",
}
