/**
 * I testi del **Meteo in modo Sole** (tavola v139, obiettivo Sole; passo 46.11).
 *
 * Una chiave che finisce in `.day` dice di giorno cio' che la sua base dice della notte: la sceglie
 * `dice` (`MeteoPeriodo.ts`). A schermo "di giorno", non "col Sole alto": si giudica dall'alba al
 * tramonto (Marco, 30/12/2026).
 */
export const itGiorni = {
  "weather.card.mean.day": "media di giorno",
  "weather.card.total.day": "totale di giorno",
  "weather.card.wind.day": "media di giorno \u00b7 a 10 m",
  "weather.card.seeing.day": "media di giorno \u00b7 Meteoblue",
  "weather.card.jet.day": "media di giorno \u00b7 a 250 hPa",
  "weather.card.aerosol.day": "media di giorno \u00b7 spessore ottico",
  "weather.card.lowest.day": "minima di giorno",
  "weather.card.highest": "massima di giorno, alle {ora}",
  "weather.measure.temperature.day": "Temperatura",
  "meteo.value.mean.day": "{v} media di giorno",
  "meteo.value.total.day": "{v} totale di giorno",
  "meteo.value.lowest.day": "{v} minima di giorno",
  "meteo.trend.sky.day": "{cielo} di giorno, {pct}%",
  "meteo.trend.skyNone.day": "Nubi non disponibili di giorno",
  "meteo.chart.hint.day":
    "Passa sul grafico per vedere un'ora \u00b7 frecce per spostarti, Esc per tornare al giorno",
  "meteo.chart.aria.day":
    "Il cielo, dall'alba al tramonto. {top}: {valore}. Frecce per spostarsi di un'ora.",
  "meteo.chart.outside.day": "fuori dal giorno",
  "meteo.chart.trend.day": "{cielo} \u00b7 {pct}% di giorno \u00b7 senza dettaglio orario",
  "meteo.scale.missing.day": "Il servizio non ha mandato questa misura per il giorno",
  "meteo.card.missing.text.day":
    "Il servizio non ha mandato questa misura per il giorno: torna col prossimo aggiornamento.",
  "meteo.cards.title.day": "Le misure del giorno",
  "meteo.cards.sub.day": "di giorno, dall'alba al tramonto",
  "meteo.cards.sub.tel.day":
    "di giorno, sempre nello stesso ordine \u00b7 tocca una carta per aprirla, poi una barretta per l'ora",
  "meteo.cards.at.day": "alle {ora} \u00b7 fuori dal grafico tornano al giorno",
  "dashboard.legend.transparency.day": "Trasparenza del giorno",
  "frame.moon.all.day": "tutto il giorno",
  "ui.nights.next.day": "I prossimi giorni",
  "ui.strip.label.day": "i sette giorni",
  "meteo.day.card": "Il giorno",
  "meteo.day.name": "Giorno di {giorno}",
  "meteo.day.today": "oggi",
  "meteo.day.tomorrow": "domani",
  "meteo.day.good": "ore buone",
  "meteo.day.good.none": "nessuna ora buona di giorno",
  "meteo.day.hours": "{n} ore",
  "meteo.day.hours.one": "1 ora",
  "meteo.day.sunHours": "ore di Sole",
  "meteo.day.strip": "{n} di Sole",
  "meteo.day.seeing": "seeing migliore {da}\u2013{a}",
  "meteo.day.noSun": "Nessun Sole",
  "meteo.day.noSun.why": "Il Sole non sorge: nessuna ora di luce.",
  "meteo.day.up": "Sole sopra l'orizzonte",
  "meteo.day.below": "sotto l'orizzonte",
  "meteo.day.band": "giorno \u00b7 Sole {ore}",
}
