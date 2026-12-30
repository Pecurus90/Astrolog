import { type Fascia, LIVELLO } from "./CieloFasce"
import { ESITO } from "./componenti/esito"
import type { NotteStriscia } from "./componenti/Striscia"
import { esitoDellaNotte } from "./DashboardDati"
import { giornoENumero, maiuscola, minuscola, numero, oraDelSito, oreEMinuti, t } from "./i18n"
import { accordo, celleDelleNuvole, type Protagonista } from "./MeteoDati"
import { dice, type Giorno } from "./MeteoPeriodo"

/**
 * The words of a day for the Sun (board v139, objective Sole), from what `/weather` wrote in
 * `days`: chosen and written here, never computed.
 */

// "4 ore", "1 ora"
const ore = (n: number): string =>
  t(n === 1 ? "meteo.day.hours.one" : "meteo.day.hours", { n: numero(n) })

/** "oggi", "domani", or nothing. */
const quando = (g: Giorno): string => (g.relative ? t(`meteo.day.${g.relative}`) : "")

/** "Giorno di sabato 3 \u00b7 oggi", "\u00b7 tendenza" from the fourth. */
function nomeDelGiorno(g: Giorno): string {
  const coda = quando(g) || (g.trend ? t("ui.strip.trend") : "")
  const nome = t("meteo.day.name", { giorno: giornoENumero(g.day) })
  return coda ? `${nome} \u00b7 ${coda}` : nome
}

/** The day the "Come va" card names: "oggi", or "domenica 4". */
export const giornoDelSole = (g: Giorno): string => quando(g) || giornoENumero(g.day)

/** From sunrise to sunset; where one is missing, only the other; the whole day up there. */
export function capiDelSole(g: Giorno): string {
  const da = g.sunrise && oraDelSito(g.sunrise)
  const a = g.sunset && oraDelSito(g.sunset)
  if (da && a) return `${da}\u2013${a}`
  if (da) return t("meteo.moon.from", { da })
  return a ? t("unit.until", { a }) : t("frame.moon.all.day")
}

// "Nuvole sparse di giorno, 12%", or that the clouds are not there
function cieloDellaTendenza(g: Giorno): string {
  if (!g.sky_word || g.cloud_shown_pct === null) return dice(g, "meteo.trend.skyNone")
  return dice(g, "meteo.trend.sky", {
    cielo: t(`weather.sky.word.${g.sky_word}`),
    pct: numero(g.cloud_shown_pct),
  })
}

// good from midnight to midnight, where the Sun does not set: "00:00-00:00" would say nothing
const tuttoBuono = (g: Giorno): boolean =>
  !g.sunrise && !g.sunset && g.good_hours !== null && g.good_hours === g.window_hours

// when the good hours are, the best seeing among them, the models
function sottoLeOreBuone(g: Giorno): string {
  const tratti = tuttoBuono(g)
    ? [t("frame.moon.all.day")]
    : g.good_spans.map((s) => t("unit.span", { da: oraDelSito(s.since), a: oraDelSito(s.until) }))
  const seeing = g.seeing_best
  return [
    tratti.length ? tratti.join(t("unit.and")) : t("meteo.day.good.none"),
    ...(seeing
      ? [t("meteo.day.seeing", { da: oraDelSito(seeing.since), a: oraDelSito(seeing.until) })]
      : []),
    accordo(g),
    ...(g.without_aerosol ? [t("dashboard.transparency.noAerosol")] : []),
  ].join(" \u00b7 ")
}

/** The big number of a day: its good hours, or the hours of Sun of a trend day. */
export function protagonistaDelGiorno(g: Giorno): Protagonista {
  const nome = nomeDelGiorno(g)
  const conTop = (label: string) => `${maiuscola(label)} \u00b7 ${minuscola(nome)}`
  const muto = { top: nome, pillola: null, ripresa: null, grande: false }
  if (g.window_hours === 0) {
    return {
      ...muto,
      valore: t("meteo.day.noSun"),
      sotto: t("meteo.day.noSun.why"),
      grafico: false,
    }
  }
  const pillola = g.verdict ? { esito: ESITO[g.verdict], testo: esitoDellaNotte(g).testo } : null
  const pieno = { pillola, ripresa: null, grande: true, grafico: true }
  if (g.trend) {
    return {
      ...pieno,
      top: conTop(t("meteo.day.sunHours")),
      valore: oreEMinuti(g.sun_up_s),
      sotto: `${cieloDellaTendenza(g)} \u00b7 ${accordo(g)}`,
    }
  }
  if (g.good_hours === null) {
    return {
      ...muto,
      valore: maiuscola(t("state.unavailable.word")),
      sotto: t("weather.verdict.none"),
      grafico: true,
    }
  }
  return {
    ...pieno,
    top: conTop(t("meteo.day.good")),
    valore: g.good_hours === 0 ? maiuscola(t("ui.word.noHours")) : ore(g.good_hours),
    sotto: sottoLeOreBuone(g),
  }
}

// the tile's hours: of Sun for a trend, the good ones, or that they are not known
function oreDellaTessera(g: Giorno): string {
  if (g.window_hours === 0) return t("ui.word.noHours")
  if (g.trend) return t("meteo.day.strip", { n: oreEMinuti(g.sun_up_s) })
  if (g.good_hours === null) return "\u2014"
  return g.good_hours === 0 ? t("ui.word.noHours") : ore(g.good_hours)
}

// the tile's second line: when the good hours are, or the sky's word
function rigaDellaTessera(g: Giorno): string {
  if (tuttoBuono(g)) return t("frame.moon.all.day")
  if (g.good_spans.length)
    return g.good_spans
      .map((s) => `${oraDelSito(s.since).slice(0, 2)}\u2013${oraDelSito(s.until).slice(0, 2)}`)
      .join(" \u00b7 ")
  if (!g.sky_word) return ""
  const cielo = t(`weather.sky.word.${g.sky_word}`)
  return g.trend ? `${cielo} \u00b7 ${numero(g.cloud_shown_pct ?? 0)}%` : cielo.toLowerCase()
}

/** A day's tile in the strip (board `tiles`, objective Sole). */
export function tesseraDelGiorno(g: Giorno, sel: boolean, on: () => void): NotteStriscia {
  const tag = quando(g)
  return {
    day: giornoENumero(g.day, true),
    tag,
    tagS: g.trend ? t("ui.strip.trend") : tag,
    tend: g.trend,
    sel,
    esito: g.verdict ? ESITO[g.verdict] : "mancante",
    // no Sun is a known reason, not a forecast that lacks
    ...(g.verdict
      ? {}
      : { pillT: g.window_hours ? t("state.unavailable.word") : minuscola(t("meteo.day.noSun")) }),
    hours: oreDellaTessera(g),
    range: rigaDellaTessera(g),
    cells: celleDelleNuvole(g),
    on,
  }
}

/** The key under a day's chart: the day with its hours of Sun, then the twilights it has, in the
 *  night's order (board `BANDS.key`, objective Sole). */
export function chiaveDelGiorno(g: Giorno): { n: string; o: number }[] {
  const ci = (k: Fascia["kind"]) => g.sky_bands.some((f) => f.kind === k)
  const crepuscoli = (["civil", "nautical", "astronomical"] as const).filter(ci)
  return [
    { n: t("meteo.day.band", { ore: capiDelSole(g) }), o: 0 },
    ...crepuscoli.map((k) => ({ n: t(`dashboard.band.${k}`), o: LIVELLO[k] })),
  ]
}

/** The day's facts below the factors: the Sun over the horizon, and the Transparency outside a
 *  trend. */
export function fattiDelGiorno(g: Giorno): { k: string; v: string; s: string }[] {
  return [
    { k: t("meteo.day.up"), v: capiDelSole(g), s: oreEMinuti(g.sun_up_s) },
    ...(!g.trend && g.transparency !== null
      ? [
          {
            k: dice(g, "dashboard.legend.transparency"),
            v: t("unit.outOf100", { v: numero(g.transparency) }),
            s: dice(g, "weather.card.mean"),
          },
        ]
      : []),
  ]
}
