/**
 * I testi di **Tutto della notte** e delle misure dei frame, dalla tavola v76
 * (`componenti/Riepilogo.dc.html`, `componenti/MisureFrame.dc.html`). File suo: `it.ts` e' al
 * tetto di righe, e si spezza per area.
 */
export const itMisure = {
  // La finestra e la testa del riepilogo.
  "window.night": "Tutto della notte",
  "window.summary": "Riepilogo",
  "window.span.untimed": "i file non hanno l\u2019ora",
  "window.fwhm": "FWHM mediana",
  "window.snr": "SNR mediano",
  "window.sky": "cielo della notte",
  "window.failed.text": "Nessun dato \u00E8 cambiato.",
  "window.gone": "Notte non trovata",
  "window.gone.text":
    "Nell\u2019archivio non c\u2019\u00E8 pi\u00F9: forse i suoi frame sono stati spostati o uniti a un\u2019altra notte.",

  // Il setup della notte.
  "window.rigs.two": "Due setup",
  "window.rigs.three": "Tre setup",
  "window.rigs.four": "Quattro setup",
  "window.rigs.five": "Cinque setup",
  "window.rigs.six": "Sei setup",
  "window.rigs.seven": "Sette setup",
  "window.rigs.eight": "Otto setup",
  "window.rigs.nine": "Nove setup",
  "window.rigs": "{n} setup",
  "window.rig.gear": "Apri in Attrezzatura",
  "window.rig.unknown": "Setup non disponibile",
  "window.rig.all": "Tutti gli strumenti",
  "window.rig.fewer": "Meno strumenti",
  "window.rig.field.value": "{w}\u00B0 \u00D7 {h}\u00B0 \u00B7 {s}\u2033/px",
  "window.rig.optics.focal": "{ottica}, {mm} mm",

  // Gli oggetti della notte, dal catalogo.
  "window.objects.title": "Gli oggetti",
  "window.objects.sub": "dal catalogo",
  "window.objects.outside": "non \u00E8 nel catalogo",
  "window.objects.project": "Apri {nome} in Progetti",
  "window.fact.extent": "estensione",
  "window.fact.distance.none": "distanza non disponibile",
  "window.fact.ly": "{n} anni luce",
  "window.fact.mly": "{n} milioni di anni luce",
  "window.fact.extent.value": "circa {n} anni luce",

  // Le misure dei frame: le tessere.
  "measures.of": "su {m} di {n} frame",
  "measures.pending": "misura in corso",
  "measures.only": "solo {n} \u00D7",
  "measures.none": "non c\u2019\u00E8 per questi frame",
  // [T] soglie.js `MS.cielo`, MisureFrame.dc.html 358
  "measures.sky.asSite": "come il Bortle del sito",
  "measures.sky.brighter": "pi\u00F9 chiaro del Bortle del sito",
  "measures.sqm.unit.noSite": "mag/arcsec\u00B2 \u00B7 senza Bortle del sito",
  // [T] MisureFrame.dc.html 236
  "measures.sqm.notThisFilter": "nessun frame L o a colori in questa notte",
  "measures.sqm.noLOrColour": "nessun frame L o a colori",
  "measures.sqm.needsBias": "serve il bias della camera \u00B7 Bias (ADU) in Attrezzatura",
  "measures.other.none": "Nessuna altra misura",
  "measures.zenith": "allo zenit {v}",
  "measures.saturated": "{n} sature",
  "measures.per.filter.why": "si confronta per filtro",
  "measures.not.comparable": "non confrontabili",
  "measures.not.comparable.why":
    "frame con {r} diversi: si confronta solo con stessa camera, guadagno e posa",
  "measures.differs.gain": "guadagno",
  "measures.differs.exposure": "posa",
  "measures.axis.ra": "in AR",
  "measures.axis.dec": "in Dec",
  "measures.pier.both": "est e ovest",
  "measures.pier.of": "a ovest {w} di {n} frame",
  "measures.brighter.N": "pi\u00f9 chiaro verso nord",
  "measures.brighter.NE": "pi\u00f9 chiaro verso nord-est",
  "measures.brighter.E": "pi\u00f9 chiaro verso est",
  "measures.brighter.SE": "pi\u00f9 chiaro verso sud-est",
  "measures.brighter.S": "pi\u00f9 chiaro verso sud",
  "measures.brighter.SW": "pi\u00f9 chiaro verso sud-ovest",
  "measures.brighter.W": "pi\u00f9 chiaro verso ovest",
  "measures.brighter.NW": "pi\u00f9 chiaro verso nord-ovest",
  "measures.sqm.unit": "mag/arcsec\u00B2",
  "measures.sampling.under": "sottocampionata",
  "measures.sampling.ideal": "ideale",
  "measures.sampling.over": "sovracampionata",
  "measures.tilt.go": "buono",
  "measures.tilt.marginal": "incerto",
  "measures.tilt.nogo": "non adatto",

  // I gruppi delle altre misure; i nomi delle misure non si traducono (MisureDati.ts).
  "measure.group.stars_shape": "Stelle e forma",
  "measure.group.signal": "Segnale",
  "measure.group.background": "Fondo e pixel",
  "measure.group.moon_sun": "Luna e Sole",
  "measure.name.fwhm": "FWHM",
  "measure.name.eccentricity": "Eccentricit\u00e0",
  "measure.name.stars": "Stelle",
  "measure.name.sky_brightness": "Luminosit\u00e0 del cielo",
  "measure.name.altitude": "Altezza",
  "measure.name.moon_altitude": "Altezza della Luna",
  "measure.name.sun_altitude": "Altezza del Sole",
  "measure.unit.sqm": "SQM {v}",
  "measure.unit.noise": "\u00D7 rumore",

  // Il frame scelto.
  "shot.title": "Frame {i} di {n} \u00B7 {f}",
  "shot.none": "Nessun frame",
  "shot.section": "Il frame",
  "shot.prev": "Frame prima",
  "shot.next": "Frame dopo",
  "shot.few": "troppo poche stelle",
  "shot.estimated": "stimata",
  "shot.estimated.note": "Forma stimata: il fit non \u00E8 riuscito.",
  "shot.no.scale": "Senza scala del cielo: FWHM e HFD in px, niente FWHM allo zenit.",
  "shot.no.site": "Nessun sito: niente FWHM allo zenit.",
  "shot.noise": "\u00B1 {n} di rumore",
  "shot.snr.sub": "si confronta nella notte",
  "shot.snr.sub.object": "si confronta nella notte e nell'oggetto",
  "shot.tilt.sub": "HFD fra gli angoli",
  "shot.curvature.sub": "HFD oltre il 75% verso gli angoli meno HFD al centro",
  // [T] MisureFrame.dc.html 345
  "shot.bias.gear": "Bias (ADU) in Attrezzatura ↗", // glifo-ok: freccia della tavola
  "shot.fwhm.field.sub": "numeri puri: fra gli angoli \u00B7 angoli e centro",

  // Frame per frame.
  "chart.section": "I grafici",
  "chart.title": "Frame per frame",
  "chart.per.filter": "Un grafico per filtro",
  "chart.per.filter.label": "Grafici per filtro",
  "chart.low": "dal valore pi\u00F9 basso",
  "chart.high": "al pi\u00F9 alto, per {m}",
  "chart.view.group": "Vista dei grafici",
  "chart.view.barre": "Barre",
  "chart.view.linee": "Linee",
  "chart.order.time": "per ora",
  "chart.order.value": "per valore",
  "chart.value.measured": "misurata",
  "chart.value.zenith": "allo zenit",
  "chart.moon.on": "Accendi la Luna nei grafici",
  "chart.moon.off": "Spegni la Luna nei grafici",
  "chart.moon.key": "altezza della Luna, da 0\u00B0 a 90\u00B0",
  "chart.medians": "\u00B7 mediane",
  "chart.label": "{f}: {m} di {n} frame",
  "chart.sqm.direction": "il valore cambia anche con la direzione del cielo",
  "chart.sqm.onlyL":
    "la luminosit\u00E0 del cielo c\u2019\u00E8 solo con L, nessun filtro e a colori",
  "chart.sqm.needsBias": "serve il bias della camera",
  "chart.not.comparable": "frame con {r} diversi: fondo e rumore non si confrontano fra loro",
  "chart.not.comparable.rate":
    "frame con {r} diversi: fondo e rumore non si confrontano fra loro; il fondo al secondo s\u00EC",
  "chart.not.comparable.values":
    "frame non confrontabili, {r}: fondo e rumore non si confrontano fra loro",
  "chart.not.comparable.values.rate":
    "frame non confrontabili, {r}: fondo e rumore non si confrontano fra loro; il fondo al secondo s\u00EC",
  "chart.moon.below": "sotto l\u2019orizzonte",
  "chart.window": "frame {a}\u2013{b} di {n}",
  "chart.window.label": "Tratto dei frame in vista",
  "chart.estimated": "forma stimata",

  // Tilt e curvatura.
  "sensor.title": "Tilt e curvatura di campo",
  "sensor.label": "HFD agli angoli {a}, al centro {c}: tilt {t}, curvatura {k}",

  // A confronto e per filtro.
  "compare.objects": "Gli oggetti a confronto",
  "compare.nights": "Le notti a confronto",
  "compare.scale": "stessa scala per tutte le righe",
  "perfilter.title": "Per filtro",
  "perfilter.table": "Mediane per filtro",
  "perfilter.frames": "{m} di {n} frame",
  "perfilter.noise": "\u00B1 {n}",
}
