import type { components } from "./api/schema"
import type { TonightOut as Stanotte, WeatherOut as Meteo } from "./api/tipi"
import { TIPO_RIPRESA, type TipoRipresa } from "./componenti/Ripresa"
import { ESITO, type Livello, PAROLA, SEGNO } from "./componenti/esito"
import type { Esito } from "./componenti/Pillola"
import { POSA_MINIMA_S, giornoENumero, numero, oraDelSito, oreEMinuti, t, maiuscola } from "./i18n"
import { buioDellaNotte, fraseDellaLuna } from "./Stanotte"

/**
 * The Dashboard's words (board v79), from what `/tonight` and `/weather` wrote: here a sentence
 * is chosen, never a number made. Each empty is a sentence, never a dash.
 */

// One forecast night of `/weather`, with its measures and hours: the Dashboard's weather card.
export type NotteMeteo = Meteo["nights"][number]
// A forecast night in brief, as `/tonight` carries it: sky, models' agreement, upper-air wind.
export type Breve = components["schemas"]["WeatherBriefOut"]

/** The head's pill: sign, then "notte buona". */
export function pillolaDellaNotte(verdetto: Livello): { esito: 0 | 1 | 2; testo: string } {
  const e = ESITO[verdetto]
  return { esito: e, testo: t("dashboard.night.pill", { segno: SEGNO[e], parola: t(PAROLA[e]) }) }
}

/** "4 h 36" or "Nessuna ora" (board `posaOre`: under 0,05 h nothing is written). */
export function orePosa(secondi: number): string {
  return secondi < POSA_MINIMA_S ? maiuscola(t("ui.word.noHours")) : oreEMinuti(secondi)
}

/** "3 h 06 in banda larga, 1 h 30 consigliata banda stretta", "consigliata banda stretta" or nothing (board `posaBande`). */
export function bandeDellaPosa(
  b: Pick<Breve, "exposure_s" | "broadband_exposure_s" | "narrowband_exposure_s">,
): string {
  const tot = b.exposure_s ?? 0
  const larga = b.broadband_exposure_s ?? 0
  const stretta = b.narrowband_exposure_s ?? 0
  if (larga >= POSA_MINIMA_S && stretta >= POSA_MINIMA_S) {
    return t("band.split", { larga: oreEMinuti(larga), stretta: oreEMinuti(stretta) })
  }
  return tot >= POSA_MINIMA_S && stretta >= POSA_MINIMA_S ? t("weather.word.moon.nogo") : ""
}

/** The night's Moon in one line under the big number (board `lunaNotte`): kind and words. */
export function ripresaDiStanotte(s: Stanotte): { tipo: TipoRipresa; testo: string } | null {
  if (!s.moon_in_dark || !s.shooting_kind) return null
  return { tipo: TIPO_RIPRESA[s.shooting_kind], testo: fraseDellaLuna(s) }
}

/** The head's line under the number: next good night (nogo), bands, dark, Transparency, models, wind. */
export function sottoDellaNotte(s: Stanotte, w: Breve): string {
  const parti = [bandeDellaPosa(w), buioDellaNotte(s)]
  if (w.transparency != null)
    parti.push(t("dashboard.transparency.mean", { v: numero(Math.round(w.transparency)) }))
  if (w.without_aerosol) parti.push(t("dashboard.transparency.noAerosol"))
  if (w.verdict)
    parti.push(
      t("dashboard.agreement", {
        n: numero(w.agreement[w.verdict]),
        su: numero(w.agreement.total),
      }),
    )
  if (w.wind_700hpa_kmh != null) {
    const v = numero(w.wind_700hpa_kmh)
    parti.push(
      w.wind_700hpa_tenths == null
        ? t("dashboard.wind700.nobase", { v })
        : t("dashboard.wind700", { v, n: numero(w.wind_700hpa_tenths) }),
    )
  }
  // first: the line is cut at the head's width, the board shows it whole
  if (w.verdict === "nogo" && s.next_good) parti.unshift(prossimaBuona(s.next_good))
  return parti.filter(Boolean).join(" \u00b7 ")
}

/** "la prossima notte buona \u00e8 venerd\u00ec 2, con 8 h 24 di posa": without hours on a trend night. */
function prossimaBuona(b: NonNullable<Stanotte["next_good"]>): string {
  const giorno = giornoENumero(b.night)
  return b.exposure_s == null
    ? t("dashboard.head.nextGood", { giorno })
    : t("dashboard.head.nextGood.hours", { giorno, ore: oreEMinuti(b.exposure_s) })
}

/** A dark stretch's band words: "banda larga" or "consigliata banda stretta". */
export const nomeDellaBanda = (band: "broadband" | "narrowband"): string =>
  t(band === "broadband" ? "band.broad" : "weather.word.moon.nogo")

/** The two Moon tiles: hours of each band in the dark and their stretches. */
export function latiDellaRipresa(
  s: Stanotte,
): { tipo: TipoRipresa; nome: string; v: string; sotto: string }[] {
  const tratti = s.shooting ?? []
  const lato = (band: "broadband" | "narrowband", secondi: number | null | undefined) => {
    const suoi = tratti.filter((x) => x.band === band)
    return {
      tipo: (band === "broadband" ? "larga" : "stretta") as TipoRipresa,
      nome: nomeDellaBanda(band),
      v: secondi ? oreEMinuti(secondi) : t("ui.word.noHours"),
      sotto: suoi.length
        ? suoi
            .map((x) =>
              t("frame.tonight.stretch", { da: oraDelSito(x.starts_at), a: oraDelSito(x.ends_at) }),
            )
            .join(" \u00b7 ")
        : "",
    }
  }
  return [lato("broadband", s.broadband_dark_s), lato("narrowband", s.narrowband_dark_s)]
}

/** The next nights' shooting sign: the kind the forecast wrote, beside its exposure split. */
export function ripresaDellaNotte(n: Breve): { tipo: TipoRipresa; testo: string } | null {
  // board `posaOre`: under 0,05 h of exposure nothing is written
  if (!n.shooting || (n.exposure_s ?? 0) < POSA_MINIMA_S) return null
  const larga = n.broadband_exposure_s ?? 0
  const stretta = n.narrowband_exposure_s ?? 0
  const testo = {
    broadband: t("dashboard.band.broadAll"),
    narrowband: t("weather.word.moon.nogo"),
    mixed: t("band.split", { larga: oreEMinuti(larga), stretta: oreEMinuti(stretta) }),
  }[n.shooting]
  return { tipo: TIPO_RIPRESA[n.shooting], testo }
}

/** The outcome pill of a forecast night, or "senza meteo". */
export function esitoDellaNotte(n: Pick<Breve, "verdict">): { esito: Esito; testo: string } {
  if (!n.verdict) return { esito: "mancante", testo: t("state.noWeather") }
  const e = ESITO[n.verdict]
  return { esito: e, testo: t(PAROLA[e]) }
}

/** "8 h 24 di posa, 21-06", "nessuna ora di posa", "9 h di buio, tendenza". */
export function oreDellaNotte(n: NotteMeteo): string {
  if (n.trend) return t("dashboard.next.trend", { ore: oreEMinuti(n.dark_s) })
  const secondi = n.exposure_s ?? 0
  if (secondi < POSA_MINIMA_S) return t("dashboard.next.none")
  const tra =
    n.usable_since && n.usable_until
      ? t("dashboard.next.span", {
          da: oraDelSito(n.usable_since).slice(0, 2),
          a: oraDelSito(n.usable_until).slice(0, 2),
        })
      : ""
  return `${t("dashboard.next.hours", { ore: oreEMinuti(secondi) })}${tra}`
}

/** "Sereno, 4%", "Coperto, 96%, pioggia dalle 17". */
export function cieloDellaNotte(n: NotteMeteo): string {
  if (!n.sky_word) return t("ui.word.noClouds")
  const pioggia = n.measures.find((m) => m.code === "rain" && m.level === "nogo")?.since ?? null
  const pct =
    n.cloud_shown_pct == null ? "" : t("dashboard.next.pct", { pct: numero(n.cloud_shown_pct) })
  const piove = pioggia ? t("dashboard.nights.rain", { ora: oraDelSito(pioggia).slice(0, 2) }) : ""
  return `${t(`weather.sky.word.${n.sky_word}`)}${pct}${piove}`
}
