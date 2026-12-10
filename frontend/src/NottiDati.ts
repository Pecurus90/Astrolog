/**
 * Le Notti in parole: cio' che l'API manda, scritto come la tavola v76. Si formatta e basta:
 * esiti, ore di posa, ripresa e conti arrivano gia' fatti (`docs/domini/notti.md`).
 */
import type { components } from "./api/schema"
import type { PezzoFiltro } from "./componenti/BarraFiltri"
import type { EsitoNotte } from "./componenti/CalendarioNotti"
import type { TipoRipresa } from "./componenti/Ripresa"
import {
  type Chiave,
  dataLunga,
  giornoENumero,
  notte as dataBreve,
  numero,
  oreEMinuti,
  t,
  unDecimale,
} from "./i18n"

export type Notte = components["schemas"]["Night"]
export type Elenco = components["schemas"]["NightList"]
export type Mese = components["schemas"]["NightMonth"]

// Quanti oggetti per notte si nominano: gli altri si contano ("e 2 altri").
const OGGETTI_IN_VISTA = 3

// night outcome code for each sky verdict
const ESITI: Record<string, EsitoNotte> = { go: 0, marginal: 1, nogo: 2 }
// word for each night outcome, silent sky included
const PAROLE: Record<EsitoNotte, Chiave> = {
  0: "ui.outcome.good",
  1: "ui.outcome.uncertain",
  2: "ui.outcome.unsuitable",
  [-1]: "nights.sky.silent",
}
// sign for each night outcome: check, warning, cross, question mark
const SEGNI: Record<EsitoNotte, string> = { 0: "\u2713", 1: "!", 2: "\u2715", [-1]: "?" }

// night outcome of a sky verdict, -1 when there is none
export function esitoDi(verdetto: string | null | undefined): EsitoNotte {
  return verdetto ? (ESITI[verdetto] ?? -1) : -1
}

// sign of a night outcome
export const segnoDi = (e: EsitoNotte): string => SEGNI[e]
// word of a night outcome
export const parolaDi = (e: EsitoNotte): string => t(PAROLE[e])

// a night's title: its date written in full
export const titoloDi = (n: Notte): string => dataLunga(n.night_date)

/** \u00ABmer 30\u00BB: il giorno breve della striscia. */
export const giornoBreve = (n: Notte): string => giornoENumero(n.night_date, true)

// words for how a night's site was known: frames, home site, answer
const FONTI: Record<Notte["site_from"], Chiave> = {
  frames: "nights.site.frames",
  home: "nights.site.home",
  answer: "nights.site.answer",
}
// how a night's site was known, in words
export const fonteDelSito = (n: Notte): string => t(FONTI[n.site_from])

/** Le ore di una notte, o null se nessun frame dice quanto e' durato. */
export const oreDi = (secondi: number): string | null => (secondi > 0 ? oreEMinuti(secondi) : null)

export interface Cielo {
  esito: EsitoNotte
  pillola: string
  titolo: string
  sotto: string
  corto: string
  striscia: string
  /** Una tacca per ora di buio, piene quante le ore di posa. */
  tacche: { tutte: number; piene: number } | null
  modificaSito: boolean
  /** Read label of the A confronto row: exposure hours and no-aerosol (board v77, `aria`). */
  letto?: string
}

// a sky text with "no aerosol" appended when the night lacks it
function conAerosol(testo: string, senza: boolean): string {
  return senza ? `${testo} \u00B7 ${t("nights.sky.noAerosol")}` : testo
}

/** Il cielo di una notte passata: verdetto dalla Trasparenza, nuvole in classi okta. */
export function cielo(n: Notte): Cielo {
  const m = n.weather
  const e = esitoDi(m.verdict)
  if (m.state === "unknown") {
    return {
      esito: -1,
      pillola: t("nights.sky.unknown"),
      titolo: t("nights.sky.unknown.title"),
      sotto: t("nights.sky.unknown.why"),
      corto: t("nights.sky.unknown.short"),
      striscia: t("nights.sky.unknown.strip"),
      tacche: null,
      modificaSito: true,
    }
  }
  if (m.state === "unavailable") {
    return {
      esito: -1,
      pillola: t("nights.sky.unavailable"),
      titolo: t("nights.sky.unavailable.title"),
      sotto: t("nights.sky.unavailable.why"),
      corto: t("nights.sky.unavailable.short"),
      striscia: t("nights.sky.unavailable.short"),
      tacche: null,
      modificaSito: false,
    }
  }
  if (m.state === "waiting" || e === -1 || m.exposure_hours == null) {
    const arriva = m.state === "waiting" && m.arrives_on ? dataBreve(m.arrives_on) : null
    return arriva
      ? {
          esito: -1,
          pillola: t("nights.sky.arriving"),
          titolo: t("nights.sky.arriving.title", { data: arriva }),
          sotto: t("nights.sky.arriving.why"),
          corto: t("nights.sky.arriving.short", { data: arriva }),
          striscia: t("nights.sky.arriving.strip"),
          tacche: null,
          modificaSito: false,
        }
      : {
          esito: -1,
          pillola: t("nights.sky.silent"),
          titolo: t("nights.sky.silent.title"),
          sotto: t("nights.sky.silent.why"),
          corto: t("nights.sky.silent.short"),
          striscia: t("nights.sky.silent"),
          tacche: null,
          modificaSito: false,
        }
  }
  const nuvole = m.sky_word
    ? t("nights.sky.mean", {
        cielo: t(`weather.sky.word.${m.sky_word}`),
        pct: numero(m.cloud_shown_pct ?? 0),
      })
    : ""
  const posa = unDecimale(m.exposure_hours)
  const buio = numero(Math.round(m.dark_hours))
  // no astronomical dark: the visible hours, of nautical dark or with the Sun down (ADR 0035)
  const senzaBuio = m.window === "sun_down" || m.window === "nautical"
  const chiave = m.window === "nautical" ? "nights.sky.nautical" : "nights.sky.sunDown"
  const sotto = senzaBuio ? t(chiave, { n: buio }) : t("nights.sky.exposure", { h: posa, b: buio })
  const corto = senzaBuio
    ? t(`${chiave}.short`, { n: buio })
    : t("nights.sky.exposure.short", { h: posa, b: buio })
  return {
    esito: e,
    pillola: parolaDi(e),
    titolo: nuvole,
    sotto: conAerosol(sotto, m.without_aerosol),
    corto,
    striscia: parolaDi(e),
    tacche: senzaBuio
      ? null
      : { tutte: Math.round(m.dark_hours), piene: Math.round(m.exposure_hours) },
    modificaSito: false,
    ...(m.without_aerosol && !senzaBuio ? { letto: conAerosol(corto, true) } : {}),
  }
}

/** Sky column head: says no-aerosol when a listed night has none. */
export function testaDelCielo(notti: Notte[]): string {
  const senza = notti.some((n) => n.weather.without_aerosol)
  return conAerosol(t("nights.list.sky"), senza)
}

// shooting kind the Moon left (broadband, narrowband, mixed) as the badge's type
const TIPI: Record<NonNullable<Notte["shooting"]>["kind"], TipoRipresa> = {
  broadband: "larga",
  narrowband: "stretta",
  mixed: "mista",
}

/** Cosa lasciava la Luna: il segno e le ore di banda larga, o \u00ABsolo banda stretta\u00BB. */
export function ripresa(n: Notte): { tipo: TipoRipresa; testo: string } | null {
  const r = n.shooting
  if (!r) return null
  const testo =
    r.broadband_hours > 0
      ? t("nights.shooting.broad", { h: oreEMinuti(r.broadband_hours * 3600) })
      : t("nights.shooting.narrow")
  return { tipo: TIPI[r.kind], testo }
}

export interface LunaDellaNotte {
  pct: number
  lato: "destra" | "sinistra"
  titolo: string
  testo: string
}

// the night's Moon: illumination, lit side, phase name and lit text
export function luna(n: Notte): LunaDellaNotte | null {
  const l = n.moon
  if (!l) return null
  return {
    pct: l.illumination_pct,
    lato: l.lit_side === "right" ? "destra" : "sinistra",
    titolo: t(`moon.${l.phase_key}`),
    testo: t("nights.moon.lit", { pct: l.illumination_pct }),
  }
}

export interface OggettoDellaNotte {
  nome: string
  ore: string
  larghezza: string
}

// the night's first objects with hours and bar width, and "and n more" for the rest
export function oggetti(n: Notte): { primi: OggettoDellaNotte[]; altri: string | null } {
  const primi = n.objects.slice(0, OGGETTI_IN_VISTA).map((o) => ({
    nome: o.name ?? o.key,
    ore: oreDi(o.integration_s) ?? t("nights.untimed"),
    larghezza: `${o.bar_pct}%`,
  }))
  const resto = n.objects.length - primi.length
  return { primi, altri: resto > 0 ? t("nights.objects.more", { n: resto }) : null }
}

/** I nomi degli oggetti in fila, per la riga dell'elenco. */
export function oggettiInFila(n: Notte): string {
  const { primi, altri } = oggetti(n)
  return [primi.map((o) => o.nome).join(" \u00B7 "), altri].filter(Boolean).join(" ")
}

/** I pezzi della barra dei filtri di una notte o di una riga dell'Archivio: stessa forma, stessa barra. */
export function filtri(n: Pick<Notte, "filters" | "frames" | "integration_s">): PezzoFiltro[] {
  // frame senza filtro nell'header: un pezzo tratteggiato, non una barra muta (tavola, `ignoto`)
  if (!n.filters.length && n.frames > 0) {
    return [
      {
        banda: "UNKNOWN",
        nome: t("filters.none"),
        frame: n.frames,
        secondi: n.integration_s > 0 ? n.integration_s : null,
        peso: 1,
      },
    ]
  }
  return n.filters.map((f) => ({
    banda: f.passband,
    nome: f.name,
    frame: f.frames,
    secondi: f.integration_s > 0 ? f.integration_s : null,
    // una notte senza tempo pesa coi frame, un minuto l'uno (tavola, BarraFiltri)
    peso: f.integration_s > 0 ? f.integration_s : f.frames * 60,
  }))
}

/** Il numero grande della protagonista e la riga sotto. */
export function numeri(n: Notte): { grande: string; parola: string; sotto: string } {
  const ore = oreDi(n.integration_s)
  if (ore === null) {
    return {
      grande: t("nights.frames", { n: n.frames }),
      parola: t("nights.untimed"),
      sotto: t("nights.notime"),
    }
  }
  const frame = t("nights.frames", { n: n.frames })
  return {
    grande: ore,
    parola: t("nights.integration"),
    sotto: n.untimed ? `${frame} \u00B7 ${t("nights.frames.untimed", { n: n.untimed })}` : frame,
  }
}

/** \u00AB2 notti \u00B7 5 h 10\u00BB, o \u00ABnessuna notte\u00BB. */
export function sommaDelMese(notti: number, secondi: number): string {
  if (!notti) return t("nights.month.none")
  const quante = t("nights.month.nights", { n: notti })
  const ore = oreDi(secondi)
  return ore ? `${quante} \u00B7 ${ore}` : quante
}
