/**
 * I testi della **Ricerca** (tavola `Ricerca` del 24/12, contratto `ricerca.md`): la scheda
 * Stanotte coi minimi delle binarie a eclisse.
 */
export const itRicerca = {
  "research.filter": "Stazione e setup",
  "research.site": "Stazione",
  "research.also.deepsky": "Questa notte il setup ha anche un piano Deep sky: il telescopio è uno.", // glifo-ok: testo
  "research.also.research":
    "Questa notte il setup ha anche un piano di Ricerca: il telescopio è uno.", // glifo-ok: testo
  "research.also.openDeepsky": "Apri il Deep sky",
  "research.also.openResearch": "Apri la Ricerca",
  "research.list.missing": "Manca l’elenco delle binarie a eclisse.", // glifo-ok: testo
  "research.list.missing.why":
    "Si scarica da Cracovia e dal GCVS, poi si aggiorna da solo ogni mese.",
  "research.list.download": "Scarica l’elenco", // glifo-ok: testo
  "research.list.downloading": "Scarico l’elenco…", // glifo-ok: testo
  "research.list.failed.unreachable":
    "Elenco non scaricato: il servizio non risponde. Controlla la rete e riprova.",
  "research.list.failed.limited":
    "Elenco non scaricato: il servizio ha ricevuto troppe richieste. Riprova più tardi.", // glifo-ok: testo
  "research.list.failed.refused": "Elenco non scaricato: il servizio ha rifiutato la richiesta.",
  "research.list.failed.bad_answer":
    "Elenco non scaricato: la risposta non è quella attesa. Riprova domani.", // glifo-ok: testo
  "research.list.credit": "Elenco del {giorno} · Osservatorio di Cracovia, GCVS", // glifo-ok: testo
  "research.filterNeeded": "Serve un filtro per la fotometria.",
  "research.filterNeeded.why":
    "I minimi si riprendono in V, o in L, G, R. Nella ruota di questo setup non ce n’è nessuno.", // glifo-ok: testo
  "research.waiting.why":
    "Un filtro della ruota aspetta la tua conferma: rispondi in Attrezzatura.", // glifo-ok: testo
  "research.waiting": "Da confermare nella ruota: {posti}.",
  "research.waiting.place": "posto {n} ({nome})",
  "research.gear": "Apri Attrezzatura",
  "research.how": "Prima chi ha l’ultimo minimo misurato più vecchio.", // glifo-ok: testo
  "research.none": "Stanotte nessun minimo si riprende per intero.",
  "research.empty": "Il piano di stanotte è vuoto.", // glifo-ok: testo
  "research.none.why": "Prova un’altra notte, o cerca una stella per nome.", // glifo-ok: testo
  "research.add": "Aggiungi oggetto",
  "research.add.placeholder": "Algol, HAT-P-32b, 29P…", // glifo-ok: testo
  "research.minimum": "minimo {ora} · binaria a eclisse", // glifo-ok: testo
  "research.star": "mag {da}–{a} · ultimo minimo misurato nel {anno}", // glifo-ok: testo
  "research.planned": "✓ nel piano", // glifo-ok: segno della tavola
  "research.clash": "Si sovrappone a {nome}: escluso.",
  "research.clash.change": "Manca il tempo del cambio con {nome}: escluso.",
  "research.more": "Carica altre",
  "research.found.none":
    "«{nome}» non è fra le binarie, gli esopianeti, le variabili, le campagne, le supernove, gli asteroidi e le comete di stanotte.", // glifo-ok: testo
  "research.found.done": "{nome} è già fatta, il {giorno}: si può rifare.", // glifo-ok: testo
  "research.found.planned": "{nome} è nel piano, {evento} alle {ora}.", // glifo-ok: testo
  "research.found.tonight": "Il {evento} di {nome} è alle {ora}.", // glifo-ok: testo
  "research.found.clash": "Il {evento} delle {ora} si sovrappone a {altro}.",
  "research.found.change": "Fra il {evento} delle {ora} e {altro} manca il tempo del cambio.",
  "research.miss.no_minimum": "{nome} non ha un {evento} questa notte.",
  "research.miss.day": "Il {evento} di {nome} alle {ora} non cade tutto nel buio.",
  "research.miss.low":
    "Il {evento} di {nome} alle {ora} è troppo basso, o dietro gli ostacoli del sito.", // glifo-ok: testo
  "research.miss.base": "Il {evento} di {nome} alle {ora} non ha mezz’ora di base prima e dopo.", // glifo-ok: testo
  "research.miss.flip": "Il flip al meridiano cade nel {evento} di {nome} delle {ora}.",
  "research.miss.bright":
    "{nome} è troppo luminosa per questo setup: satura anche con la posa più corta.", // glifo-ok: testo
  "research.miss.faint": "{nome} è troppo debole per questo setup.", // glifo-ok: testo
  "research.miss.short": "Il {evento} di {nome} è troppo breve: non ci stanno 50 frame.", // glifo-ok: testo
  "research.unwritten":
    "Posa corta per sicurezza, e le stelle luminose restano fuori. Da scrivere in Attrezzatura: {cosa}.",
  "research.unwritten.focal_mm": "la focale",
  "research.unwritten.aperture_mm": "l’apertura", // glifo-ok: testo
  "research.unwritten.obstruction_pct": "l’ostruzione", // glifo-ok: testo
  "research.unwritten.pixel_size_um": "il pixel",
  "research.unwritten.adc_bits": "i bit del convertitore",
  "research.unwritten.qe_pct": "l’efficienza della camera", // glifo-ok: testo
  "research.unwritten.full_well_e": "il pozzo pieno",
  "research.unwritten.e_per_adu": "gli elettroni per ADU al guadagno che usi",
  "research.unwritten.e_per_adu.gain": "gli elettroni per ADU al guadagno {gain}",
  "research.next": "Il prossimo che si riprende intero è il {giorno} alle {ora}.", // glifo-ok: testo
  "research.next.none": "Nei prossimi dodici mesi nessun suo {evento} si riprende intero da qui.",
  "research.timeline.how": "Minimi e transiti alla loro ora: i blocchi non si spostano.",
  "research.timeline.howMoving":
    "Minimi e transiti stanno alla loro ora. Gli altri blocchi si trascinano.",
  "research.block.aria": "{nome}, {evento} {ora}, dalle {da} alle {a}",
  "research.block.minimum": "{evento} {ora}",
  "research.legend.altitude": "altezza sull’orizzonte", // glifo-ok: testo
  "research.legend.minimum": "minimo previsto",
  "research.editor": "{evento} {ora} ± {err} min · blocco {blocco}, ora fissa · altezza {da}°–{a}°", // glifo-ok: testo
  "research.exposure": "Posa",
  "research.exposure.aria": "Posa di {nome}, secondi",
  "research.series": "{n} frame in {filtro}, senza dither",
  "research.series.bare": "{n} frame, senza dither",
  "research.series.binning": "binning {n}",
  "research.exposure.frames":
    "Posa dai tuoi frame in {filtro}: punto zero, FWHM e rumore. Se la cambi, vale per questa notte.",
  "research.exposure.start":
    "Posa dai dati del setup: non ci sono ancora abbastanza frame misurati con questo filtro. Se la cambi, vale per questa notte.",
  "research.exposure.hand":
    "Posa scritta da te, vale per questa notte. Vuota torna quella dell’app.", // glifo-ok: testo
  "research.exposure.refused": "La posa va da 1 secondo a 30 minuti.",
  "research.dropped.one": "Tolto dal piano 1 evento che non si riprende più per intero.", // glifo-ok: testo
  "research.dropped": "Tolti dal piano {n} eventi che non si riprendono più per intero.", // glifo-ok: testo
  "research.event.minimum": "minimo",
  "research.event.transit": "transito",
  "research.miss.aperture": "{nome} chiede un telescopio più grande di questo.", // glifo-ok: testo
  "research.kind.planets": "Esopianeti",
  "research.planets.how": "Prima quelli che ExoClock chiede di più, poi chi è meno osservato.", // glifo-ok: testo
  "research.planets.howUnknown":
    "Prima chi chiede un telescopio più piccolo: scrivi il diametro del tuo in Attrezzatura.", // glifo-ok: testo
  "research.planets.none": "Stanotte nessun transito si riprende per intero.",
  "research.planets.none.why": "Prova un’altra notte, o cerca un pianeta per nome.", // glifo-ok: testo
  "research.planets.missing": "Manca l’elenco degli esopianeti.", // glifo-ok: testo
  "research.planets.missing.why":
    "Si scarica da ExoClock e dall’archivio NASA, poi si aggiorna da solo ogni settimana.", // glifo-ok: testo
  "research.planets.filterNeeded": "Serve un filtro rosso o trasparente.",
  "research.planets.filterNeeded.why":
    "I transiti si riprendono in R, o in L. Nella ruota di questo setup non ce n’è nessuno.", // glifo-ok: testo
  "research.planets.credit": "Elenco del {giorno} · ExoClock, NASA Exoplanet Archive", // glifo-ok: testo
  "research.transit": "transito {ora} · dalle {da} alle {a}", // glifo-ok: testo
  "research.planet": "{priorita} · cala di {prof} mmag · mag {mag}", // glifo-ok: testo
  "research.priority.alert": "da misurare subito",
  "research.priority.high": "priorità alta", // glifo-ok: testo
  "research.priority.medium": "priorità media", // glifo-ok: testo
  "research.priority.low": "priorità bassa", // glifo-ok: testo
  "research.priority.unfollowed": "ExoClock non lo segue",
  "research.planet.late":
    "Le ultime misure lo danno in ritardo di {min} min: il blocco copre le due ore.",
  "research.planet.early":
    "Le ultime misure lo danno in anticipo di {min} min: il blocco copre le due ore.",
  "research.planet.aperture":
    "Serve un telescopio da almeno {mm} mm: scrivi il diametro del tuo in Attrezzatura.",
  "research.legend.transit": "transito previsto",
  "research.kind.binaries": "Binarie a eclisse",
  "research.kind.moving": "Asteroidi e comete",
  "research.kind.variables": "Variabili pulsanti",
  "research.visit": "{tipo} · mag {da}–{a} · periodo {giorni} giorni", // glifo-ok: testo
  "research.visit.mira": "Mira",
  "research.visit.semiregular": "semiregolare",
  "research.visit.now": "Stanotte fra mag {chiara} e {debole} · una visita ogni {n} giorni", // glifo-ok: testo
  "research.visit.last": "Ultima ripresa il {giorno}.",
  "research.visit.how":
    "Prima chi segui già e aspetta da più tempo, poi chi cambia di più, i tipi a turno. Mire e semiregolari vogliono un filtro: solo con L non ci sono.", // glifo-ok: testo
  "research.visit.none": "Stanotte nessuna variabile pulsante è da riprendere.", // glifo-ok: testo
  "research.visit.none.why": "Prova un’altra notte.", // glifo-ok: testo
  "research.visit.missing": "Manca l’elenco delle variabili pulsanti.", // glifo-ok: testo
  "research.visit.missing.why": "Si scarica dal VSX dell’AAVSO, poi si aggiorna da solo ogni mese.", // glifo-ok: testo
  "research.visit.filterNeeded.why":
    "Le variabili si riprendono in V, o in L, G, B, R, I. Nella ruota di questo setup non ce n’è nessuno.", // glifo-ok: testo
  "research.visit.credit": "Elenco del {giorno} · AAVSO VSX, Gaia, VizieR", // glifo-ok: testo
  "research.visit.editor":
    "blocco {blocco} · altezza {da}°–{a}° · stanotte fra mag {chiara} e {debole}", // glifo-ok: testo
  "research.exposure.most": "Al massimo {s} s per frame.",
  "research.rounds.most": "Al massimo {s} s: oltre, nel blocco non ci stanno tre giri di filtri.",
  "research.visit.most": "Al massimo {s} s: oltre, nel blocco non ci stanno tre frame.",
  "research.visit.back": "{nome} è già ripresa il {giorno}: torna utile dal {torna}.", // glifo-ok: testo
  "research.visit.out":
    "{nome} stanotte non si riprende: è troppo bassa, troppo luminosa o troppo debole.", // glifo-ok: testo
  "research.visit.dropped.one":
    "Tolta dal piano 1 variabile: quella notte non è più da riprendere.", // glifo-ok: testo
  "research.visit.dropped":
    "Tolte dal piano {n} variabili: quella notte non sono più da riprendere.", // glifo-ok: testo
  "research.legend.variable": "variabile pulsante",
  "research.visit.hads": "Delta Scuti di grande ampiezza",
  "research.visit.sxphe": "SX Phoenicis",
  "research.visit.fast": "{tipo} · mag {da}–{a} · un ciclo in {ore} ore", // glifo-ok: testo
  "research.visit.cycle":
    "Un ciclo intero, con dentro un massimo: l’AAVSO lo chiede ogni qualche anno.", // glifo-ok: testo
  "research.visit.editor.fast": "blocco {blocco}, un ciclo intero · altezza {da}°–{a}°", // glifo-ok: testo
  "research.visit.most.fast": "Al massimo {s} s: oltre, la curva ha troppo pochi punti.",
  "research.visit.notUp": "A quell’ora la stella non si riprende: è bassa o non c’è buio.", // glifo-ok: testo
  "research.visit.cepheid": "Cefeide",
  "research.visit.cepheid2": "Cefeide di popolazione II",
  "research.visit.rvTauri": "RV Tauri",
  "research.visit.now.nightly": "Stanotte fra mag {chiara} e {debole} · una visita ogni notte", // glifo-ok: testo
  "research.visit.rrLyrae": "RR Lyrae",
  "research.visit.peak": "{tipo} · mag {da}–{a} · massimo verso le {ora}", // glifo-ok: testo
  "research.visit.around":
    "Una serie attorno al massimo, che l’AAVSO chiede ogni qualche anno: l’ora può sbagliare di un’ora e mezza.", // glifo-ok: testo
  "research.visit.editor.peak":
    "blocco {blocco}, attorno al massimo delle {ora} · altezza {da}°–{a}°", // glifo-ok: testo
  "research.visit.notPeak": "Il suo massimo è a un’altra ora: il blocco resta lì.", // glifo-ok: testo
  "research.kind.campaigns": "Campagne AAVSO",
  "research.campaign.range": "mag {da}–{a}", // glifo-ok: testo
  "research.campaign.bands": "in {filtri}",
  "research.campaign.every": "Un’osservazione ogni {n} giorni", // glifo-ok: testo
  "research.campaign.nightly": "Un’osservazione ogni notte", // glifo-ok: testo
  "research.campaign.series":
    "Una serie di {ore} ore: l’AAVSO chiede di seguirla, non una misura sola", // glifo-ok: testo
  "research.campaign.editor.series": "blocco {blocco} · altezza {da}°–{a}° · una serie in {filtri}", // glifo-ok: testo
  "research.campaign.lately": "l’ultima di chiunque il {giorno}", // glifo-ok: testo
  "research.campaign.priority": "Chiesta con priorità.", // glifo-ok: testo
  "research.campaign.note": "L’AAVSO scrive: «{testo}»", // glifo-ok: testo
  "research.campaign.how": "Prima le prioritarie, poi chi nessuno osserva da più tempo.", // glifo-ok: testo
  "research.campaign.none": "Stanotte nessuna campagna è alla portata di questo setup.", // glifo-ok: testo
  "research.campaign.key": "Serve la chiave del Target Tool.",
  "research.campaign.key.why":
    "È gratuita: si chiede sul sito dell’AAVSO e si incolla in Impostazioni.", // glifo-ok: testo
  "research.campaign.key.where": "Apri Servizi",
  "research.campaign.missing": "Mancano le campagne AAVSO.",
  "research.campaign.missing.why":
    "Si scaricano dal Target Tool con la tua chiave, poi si aggiornano da sole ogni giorno.",
  "research.campaign.filterNeeded.why":
    "Le campagne si riprendono in V, B, R, I o U; il verde vale come V. Nella ruota di questo setup non ce n’è nessuno.", // glifo-ok: testo
  "research.campaign.credit": "Elenco del {giorno} · AAVSO Target Tool", // glifo-ok: testo
  "research.campaign.editor": "blocco {blocco} · altezza {da}°–{a}° · {filtri} a turno", // glifo-ok: testo
  "research.campaign.dropped.one":
    "Tolta dal piano 1 campagna: quella notte non è più da riprendere.", // glifo-ok: testo
  "research.campaign.dropped":
    "Tolte dal piano {n} campagne: quella notte non sono più da riprendere.", // glifo-ok: testo
  "research.legend.campaign": "campagna AAVSO",
  "research.kind.supernovae": "Supernove",
  "research.supernova.unknown": "non ancora classificata",
  "research.supernova.mag": "mag {mag} il {giorno}",
  "research.supernova.peak": "Massimo finora mag {mag}, il {giorno}. Una visita ogni {n} giorni.",
  "research.supernova.page": "Transient Name Server",
  "research.supernova.alone":
    "È sparita da un anno: si riprende la sua galassia da sola, da togliere ai tuoi frame di allora.", // glifo-ok: testo
  "research.supernova.galaxy": "La sua galassia senza di lei è già nel tuo archivio: {giorno}.", // glifo-ok: testo
  "research.supernova.galaxy.later":
    "La sua galassia da sola te la propone l’app un anno dopo l’ultima visita.", // glifo-ok: testo
  "research.filters": "Filtri nel rapporto AAVSO: {filtri}.",
  "research.filters.one": "{nome} ({codice}) {s} s",
  "research.filters.bare": "nessun filtro",
  "research.supernova.how":
    "Prima chi segui già, poi le classificate vicine al massimo, poi le più luminose.", // glifo-ok: testo
  "research.supernova.none": "Stanotte nessuna supernova è alla portata di questo setup.", // glifo-ok: testo
  "research.supernova.out":
    "{nome} stanotte resta fuori: troppo bassa, troppo luminosa o troppo debole per questo setup, o nessuno la misura da un mese.",
  "research.supernova.missing": "Manca l’elenco delle supernove.", // glifo-ok: testo
  "research.supernova.missing.why":
    "Si scarica dalle pagine Bright Supernova, 3 MB, e poi si aggiorna da solo ogni giorno.",
  "research.supernova.filterNeeded.why":
    "Le supernove si riprendono in V, B, R o I; il verde vale come V. Nella ruota di questo setup non ce n’è nessuno.", // glifo-ok: testo
  "research.supernova.credit": "Elenco del {giorno} · Bright Supernova, D. Bishop", // glifo-ok: testo
  "research.supernova.dropped.one":
    "Tolta dal piano 1 supernova: quella notte non è più da riprendere.", // glifo-ok: testo
  "research.supernova.dropped":
    "Tolte dal piano {n} supernove: quella notte non sono più da riprendere.", // glifo-ok: testo
  "research.legend.supernova": "supernova",
  "research.kinds": "Tipi",
  "research.kinds.none": "Nessun tipo scelto.",
  "research.kinds.none.why": "Spunta almeno un tipo qui sopra.",
  "research.moving.how": "Prima chi serve misurare, poi chi tramonta prima.",
  "research.moving.neo": "asteroide",
  "research.moving.comet": "cometa",
  "research.moving.mag": "mag {mag}",
  "research.moving.rate": "{moto}″/min", // glifo-ok: testo
  "research.moving.wanted": "Altre misure sono utili per la sua orbita.",
  "research.moving.done": "Già ripreso il {giorno}: torna utile, ma dopo gli altri.", // glifo-ok: testo
  "research.moving.toConfirm": "Da confermare: dati solo per uso personale, non si pubblicano.",
  "research.moving.noRoom": "Nelle ore libere del piano non si riprende.", // glifo-ok: testo
  "research.moving.planned": "{nome} è nel piano.", // glifo-ok: testo
  "research.moving.noRoomFor": "Nelle ore libere del piano {nome} non si riprende.", // glifo-ok: testo
  "research.moving.none": "Stanotte nessun asteroide né cometa è alla portata di questo setup.", // glifo-ok: testo
  "research.moving.none.why": "Prova un’altra notte.", // glifo-ok: testo
  "research.moving.noFilter": "Per NEO e comete serve un filtro L, V, G o R nella ruota.",
  "research.moving.noField": "Per NEO e comete mancano focale o camera di questo setup.",
  "research.moving.missing": "Mancano NEO e comete.",
  "research.moving.missing.why":
    "Si scaricano dal Minor Planet Center, poi si aggiornano da soli ogni 6 ore. Per calcolare le posizioni gli si mandano le coordinate della stazione, arrotondate a circa 1 km.",
  "research.moving.download": "Scarica NEO e comete",
  "research.moving.downloading": "Scarico NEO e comete…", // glifo-ok: testo
  "research.moving.failed.unreachable":
    "NEO e comete non scaricati: il servizio non risponde. Controlla la rete e riprova.",
  "research.moving.failed.limited":
    "NEO e comete non scaricati: il servizio ha ricevuto troppe richieste. Riprova più tardi.", // glifo-ok: testo
  "research.moving.failed.refused":
    "NEO e comete non scaricati: il servizio ha rifiutato la richiesta.",
  "research.moving.failed.bad_answer":
    "NEO e comete non scaricati: la risposta non è quella attesa. Riprova più tardi.", // glifo-ok: testo
  "research.moving.credit": "NEO e comete letti {quando} · Minor Planet Center", // glifo-ok: testo
  "research.moving.stale": "(l’ultimo tentativo non è riuscito)", // glifo-ok: testo
  "research.moving.aria": "{nome}, {ore}",
  "research.moving.editor": "blocco {blocco} · altezza {da}°–{a}° · {moto}″/min", // glifo-ok: testo
  "research.moving.most":
    "Al massimo {s} s: oltre, l’oggetto lascia la scia o non ci stanno tre frame.", // glifo-ok: testo
  "research.moving.exposure": "La posa di {nome} va da 1 a {s} secondi.",
  "research.moving.dropped.one":
    "Tolto dal piano 1 fra NEO e comete: a quell’ora non si riprende più.", // glifo-ok: testo
  "research.moving.dropped":
    "Tolti dal piano {n} fra NEO e comete: a quell’ora non si riprendono più.", // glifo-ok: testo
  "research.refused.noRoom": "Lì non c’è posto: serve anche il tempo del cambio, fuori dal flip.", // glifo-ok: testo
  "research.refused.notUp":
    "A quell’ora l’oggetto non si riprende: è basso, vicino alla Luna o non c’è buio.", // glifo-ok: testo
  "research.total": "pianificate su {buio} di buio",
  "research.nina": "N.I.N.A. legge questo piano col pulsante Genera sequenza Ricerca del plugin.",
  "research.nina.label": "Il piano per N.I.N.A.",
  "settings.night.group.research.u": "NEO e comete, serie",
  "settings.night.streak": "Scia ammessa su un frame",
  "settings.night.auto.streak": "dalla scala e dai tuoi frame",
  "settings.night.field": "Parte del campo che può attraversare", // glifo-ok: testo
  "settings.night.auto.field": "del lato corto",
  "settings.night.unit.px": "px",
  "settings.night.unit.px.long": "pixel",
  "settings.night.unit.pct": "%",
  "settings.night.unit.pct.long": "per cento",
  "settings.night.researchFlip": "Flip al meridiano durante le serie di Ricerca",
  "settings.night.researchFlip.hint":
    "No: la serie si ferma prima del flip. Sì: il flip può cadere fuori dall’eclisse, mai dentro.", // glifo-ok: testo
}
