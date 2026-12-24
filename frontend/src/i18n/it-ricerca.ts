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
  "research.add.placeholder": "Algol, 29P…", // glifo-ok: testo
  "research.minimum": "minimo {ora} · binaria a eclisse", // glifo-ok: testo
  "research.star": "mag {da}–{a} · ultimo minimo misurato nel {anno}", // glifo-ok: testo
  "research.planned": "✓ nel piano", // glifo-ok: segno della tavola
  "research.clash": "Si sovrappone a {nome}: escluso.",
  "research.clash.change": "Manca il tempo del cambio con {nome}: escluso.",
  "research.more": "Carica altre",
  "research.found.none":
    "«{nome}» non è fra le binarie a eclisse, né fra asteroidi e comete di stanotte.", // glifo-ok: testo
  "research.found.done": "{nome} è già fatta, il {giorno}: si può rifare.", // glifo-ok: testo
  "research.found.planned": "{nome} è nel piano, minimo alle {ora}.", // glifo-ok: testo
  "research.found.tonight": "Il minimo di {nome} è alle {ora}.", // glifo-ok: testo
  "research.found.clash": "Il minimo delle {ora} si sovrappone a {altro}.",
  "research.found.change": "Fra il minimo delle {ora} e {altro} manca il tempo del cambio.",
  "research.miss.no_minimum": "{nome} non ha un minimo questa notte.",
  "research.miss.day": "Il minimo di {nome} alle {ora} non cade tutto nel buio.",
  "research.miss.low":
    "Il minimo di {nome} alle {ora} è troppo basso, o dietro gli ostacoli del sito.", // glifo-ok: testo
  "research.miss.base":
    "Il minimo di {nome} alle {ora} non ha mezz’ora di base prima e dopo l’eclisse.", // glifo-ok: testo
  "research.miss.flip": "Il flip al meridiano cade nel minimo di {nome} delle {ora}.",
  "research.miss.exposure": "{nome} è troppo luminosa o troppo debole per questo setup.", // glifo-ok: testo
  "research.next": "Il prossimo che si riprende intero è il {giorno} alle {ora}.", // glifo-ok: testo
  "research.next.none": "Nei prossimi dodici mesi nessun suo minimo si riprende intero da qui.",
  "research.timeline.how": "Ogni minimo alla sua ora: i blocchi non si spostano.",
  "research.timeline.howMoving": "I minimi stanno alla loro ora. NEO e comete si trascinano.",
  "research.block.aria": "{nome}, minimo {ora}, dalle {da} alle {a}",
  "research.block.minimum": "minimo {ora}",
  "research.legend.altitude": "altezza sull’orizzonte", // glifo-ok: testo
  "research.legend.minimum": "minimo previsto",
  "research.editor": "minimo {ora} ± {err} min · blocco {blocco}, ora fissa · altezza {da}°–{a}°", // glifo-ok: testo
  "research.exposure": "Posa",
  "research.exposure.aria": "Posa di {nome}, secondi",
  "research.series": "{n} frame in {filtro}, senza dither",
  "research.series.bare": "{n} frame, senza dither",
  "research.exposure.frames":
    "Posa dai tuoi frame in {filtro}: punto zero, FWHM e rumore. Se la cambi, vale per questa notte.",
  "research.exposure.start":
    "Posa di partenza: non ci sono ancora abbastanza frame misurati con questo filtro. Se la cambi, vale per questa notte.",
  "research.exposure.hand":
    "Posa scritta da te, vale per questa notte. Vuota torna quella dell’app.", // glifo-ok: testo
  "research.exposure.refused": "La posa va da 1 secondo a 30 minuti.",
  "research.dropped.one": "Tolto dal piano 1 minimo che non si riprende più per intero.", // glifo-ok: testo
  "research.dropped": "Tolti dal piano {n} minimi che non si riprendono più per intero.", // glifo-ok: testo
  "research.kind.binaries": "Binarie a eclisse",
  "research.kind.moving": "Asteroidi e comete",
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
