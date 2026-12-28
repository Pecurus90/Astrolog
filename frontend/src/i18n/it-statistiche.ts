/** I testi di **Statistiche** (tavola `Statistiche` v139, contratto `docs/domini/statistiche.md`). */
export const itStatistiche = {
  "stats.failed": "Statistiche non disponibili",
  "stats.loading": "Leggo le statistiche…", // glifo-ok: testo a schermo
  "stats.empty": "Nessun frame ancora: le statistiche nascono con la prima notte.",
  "stats.empty.why": "La scansione legge i frame delle cartelle scelte.",
  "stats.all": "Tutto",
  "stats.compare": "Confronta con",
  "stats.site.home": "{nome} · casa", // glifo-ok: testo a schermo
  "stats.rigs.all": "Tutti i setup",
  "stats.lastYear": "l’anno scorso", // glifo-ok: testo a schermo
  "stats.inYear": "nel {anno}",
  "stats.same": "uguale",
  "stats.hours": "ore",
  "stats.nights": "notti",
  "stats.years": "anni",
  "stats.frames": "frame",
  "stats.filter": "filtro",
  "stats.total": "totale",
  "stats.goodNights": "notti buone",
  "stats.nightsOut": "notti di ripresa",
  "stats.transparency.short": "trasparenza",

  "stats.glance": "L’anno in un colpo", // glifo-ok: testo a schermo
  "stats.glance.used": "notti buone sfruttate {quando}",
  "stats.glance.of": "su {n} notti buone",
  "stats.glance.of.one": "su 1 notte buona",
  "stats.glance.before": "{quando} {sfruttate} su {buone}",
  "stats.glance.integration": "ore integrate",
  "stats.glance.dark": "resa del buio",
  "stats.glance.points": "{n} punti",
  "stats.glance.points.one": "1 punto",
  "stats.glance.until": "Fino al {giorno}.",
  "stats.glance.missing": "Mancano {n} notti: il loro meteo storico è in arrivo.", // glifo-ok: testo a schermo
  "stats.glance.missing.one": "Manca 1 notte: il suo meteo storico è in arrivo.", // glifo-ok: testo a schermo

  "stats.calendar.year": "Anno del calendario",
  "stats.calendar.out": "{n} notti di ripresa",
  "stats.calendar.out.one": "1 notte di ripresa",
  "stats.calendar.missed": "{n} notti buone perse",
  "stats.calendar.missed.one": "1 notte buona persa",
  "stats.calendar.lost": "notte buona persa",
  "stats.calendar.aerosol": "Trasparenza media della notte, senza aerosol.",
  "stats.day.missed": "notte buona, non hai ripreso",
  "stats.day.other_setup": "ripresa con un altro setup",
  "stats.day.elsewhere": "ripresa in un altro sito",
  "stats.day.quiet": "nessuna ripresa",

  "stats.volumes": "Volumi nell’anno", // glifo-ok: testo a schermo
  "stats.volumes.all": "Volumi negli anni",
  "stats.volumes.sub": "{ore} in {notti}",
  "stats.volumes.nightly": "ore integrate, notte per notte",
  "stats.volumes.running": "cumulato, sul giorno dell’anno", // glifo-ok: testo a schermo
  "stats.volumes.running.all": "cumulato, {anni}",
  "stats.volumes.at": "al {giorno}: {ore}",

  "stats.quality": "Capacità", // glifo-ok: testo a schermo
  "stats.quality.sub": "notte per notte",
  "stats.quality.sub.over": "notte per notte, {anno} sul {altro}",
  "stats.quality.sub.rigs": "due setup a confronto, notte per notte, {quando}",
  "stats.quality.what": "Cosa mostrare nella capacità", // glifo-ok: testo a schermo
  "stats.quality.byYear": "con gli anni",
  "stats.quality.byRig": "con i setup",
  "stats.quality.zenith": "{misura} allo zenit",
  "stats.quality.first": "Primo setup",
  "stats.quality.second": "Secondo setup",
  "stats.quality.quartiles": "quartili",
  "stats.quality.median": "mediana {v}",
  "stats.quality.noNight": "nessuna notte nel {anno}",
  "stats.quality.marks": "Punto pieno {uno}, punto vuoto e linea tratteggiata {altro}.",
  "stats.quality.noAirmass": "{n} frame senza massa d’aria esclusi.", // glifo-ok: testo a schermo
  "stats.quality.noAirmass.one": "1 frame senza massa d’aria escluso.", // glifo-ok: testo a schermo
  "stats.quality.none": "Nessuna misura in questo periodo.",
  "stats.unmeasured": "Le misure dei frame non ci sono ancora.",
  "stats.unmeasured.why": "Le notti, le ore e i filtri ci sono già.", // glifo-ok: testo a schermo

  "stats.sky": "Cielo del sito",
  "stats.sky.sub": "SQM {quando}",
  "stats.sky.unit": "mag/arcsec², mediana con la Luna sotto −5°", // glifo-ok: testo a schermo
  "stats.sky.dark": "Luna sotto −5°", // glifo-ok: testo a schermo
  "stats.sky.moon": "Luna su",
  "stats.sky.months": "SQM mese per mese, con la Luna sotto −5° e con la Luna su", // glifo-ok: testo a schermo
  "stats.sky.hourly": "a ogni ora della notte, Luna sotto −5°", // glifo-ok: testo a schermo
  "stats.sky.hour": "alle {ora}",
  "stats.sky.none": "Nessun SQM in questo periodo.",
  "stats.sky.none.why":
    "Lo SQM si legge dai frame L, senza filtro o a colori, col bias della camera.",
  "stats.sky.bortle": "Bortle {n} · misurato su {notti} in {mesi}", // glifo-ok: testo a schermo
  "stats.sky.months.n": "{n} mesi",
  "stats.sky.months.n.one": "1 mese",
  "stats.sky.propose": "In Impostazioni si propone Bortle {n}",
  "stats.sky.how": "Come si misura",
  "stats.sky.how.open": "Come si misura il Bortle",
  "stats.sky.how.period": "periodo",
  "stats.sky.how.period.v": "ultimi 12 mesi, fino all’ultima notte misurata", // glifo-ok: testo a schermo
  "stats.sky.how.months": "mesi",
  "stats.sky.how.months.v": "almeno 4, senza buchi di oltre 3",
  "stats.sky.how.frames.v": "L, senza filtro o a colori, col bias",
  "stats.sky.how.sun.v": "sotto −18°", // glifo-ok: testo a schermo
  "stats.sky.how.moon.v": "sotto −5°", // glifo-ok: testo a schermo
  "stats.sky.how.object": "oggetto",
  "stats.sky.how.object.v": "sopra 30°", // glifo-ok: testo a schermo
  "stats.sky.how.count": "conto",
  "stats.sky.how.count.v": "una mediana per notte, poi delle notti",

  "stats.seasons": "Stagioni",
  "stats.seasons.what": "Cosa mostrare nelle stagioni",
  "stats.seasons.measure": "Misura delle stagioni",
  "stats.seasons.table": "Mesi per anno",
  "stats.seasons.mean": "media",
  "stats.seasons.mean.of": "{mese}, media",
  "stats.seasons.perYear": "{stagione}, media per anno",
  "stats.seasons.others": "gli altri anni",
  "stats.seasons.pixels": "Tutti i setup: in px non confrontabili.",
  "stats.seasons.lines.aria": "{misura} mese per mese, {anno}",
  "stats.group.sky": "Cielo",
  "stats.group.frames": "Frame",
  "stats.group.volumes": "Volumi",
  "stats.view": "Vista",
  "stats.view.grid": "Griglia",
  "stats.view.lines": "Linee",
  "stats.season.winter": "Inverno",
  "stats.season.spring": "Primavera",
  "stats.season.summer": "Estate",
  "stats.season.autumn": "Autunno",
  "stats.measure.nights": "Notti buone",
  "stats.measure.transparency": "Trasparenza",
  "stats.measure.seeing": "Seeing",
  "stats.measure.fwhm": "FWHM",
  "stats.measure.hfd": "HFD",
  "stats.measure.eccentricity": "Eccentricità", // glifo-ok: testo a schermo
  "stats.measure.sqm": "SQM",
  "stats.measure.hours": "Ore integrate",
  "stats.sub.nights": "notti buone · notti di ripresa", // glifo-ok: testo a schermo
  "stats.sub.nights.lines": "notti di ripresa, mese per mese",
  "stats.sub.transparency":
    "trasparenza della notte mediana, da 0 a 100, senza aerosol, tutte le notti",
  "stats.sub.seeing": "seeing mediano, tutte le notti",
  "stats.sub.fwhm": "FWHM mediana allo zenit, ″", // glifo-ok: testo a schermo
  "stats.sub.hfd": "HFD mediana allo zenit, ″", // glifo-ok: testo a schermo
  "stats.sub.eccentricity": "eccentricità mediana", // glifo-ok: testo a schermo
  "stats.sub.sqm": "SQM mediano, mag/arcsec², Luna sotto −5°, frame L o a colori", // glifo-ok: testo a schermo
  "stats.sub.hours": "ore integrate, mese per mese",
  "stats.low.nights": "meno notti",
  "stats.high.nights": "più notti", // glifo-ok: testo a schermo
  "stats.low.transparency": "trasparenza più bassa", // glifo-ok: testo a schermo
  "stats.high.transparency": "più alta", // glifo-ok: testo a schermo
  "stats.low.seeing": "seeing peggiore",
  "stats.high.seeing": "migliore",
  "stats.low.fwhm": "FWHM più alta", // glifo-ok: testo a schermo
  "stats.high.fwhm": "più bassa", // glifo-ok: testo a schermo
  "stats.low.hfd": "HFD più alta", // glifo-ok: testo a schermo
  "stats.high.hfd": "più bassa", // glifo-ok: testo a schermo
  "stats.low.eccentricity": "stelle meno rotonde",
  "stats.high.eccentricity": "più rotonde", // glifo-ok: testo a schermo
  "stats.low.sqm": "cielo più chiaro", // glifo-ok: testo a schermo
  "stats.high.sqm": "più buio", // glifo-ok: testo a schermo
  "stats.low.hours": "meno ore",
  "stats.high.hours": "più ore", // glifo-ok: testo a schermo
  "stats.empty.future": "deve ancora venire",
  "stats.empty.before": "prima della prima notte",
  "stats.empty.waiting": "meteo storico in arrivo",
  "stats.empty.not_archived": "seeing non archiviato",
  "stats.empty.not_archived.since": "seeing non archiviato prima del {giorno}",
  "stats.empty.not_out": "nessuna ripresa",
  "stats.empty.not_measured": "misure dei frame non ancora calcolate",
  "stats.empty.no_data": "nessun dato",

  "stats.filters": "Per filtro",
  "stats.filters.monthly": "mese per mese",
  "stats.filters.yearly": "anno per anno",
  "stats.filters.aria": "Ore per filtro: {filtri}",
  "stats.rigs": "Per setup",
  "stats.rigs.sizes": "FWHM mediana allo zenit.",
  "stats.rigs.unmeasured": "non ancora calcolata",
  "stats.rigs.scale": "{px} px · {scala}″/px", // glifo-ok: testo a schermo
}
