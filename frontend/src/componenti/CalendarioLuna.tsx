import type { ReactNode } from "react"

import { dueCifre, meseEAnno, t } from "../i18n"
import {
  GIORNO,
  giorniNelMese,
  MeseDelCalendario,
  type NavigaMese,
  type VoceDelCalendario,
  vuotiPrima,
} from "./CalendarioNotti"
import { gesto } from "./gesto"
import { Luna } from "./Luna"
import { Ripresa } from "./Ripresa"

/** The Moon's step on a day: 0 broadband good, 1 broadband marginal, 2 narrowband only. */
type GradinoLuna = 0 | 1 | 2

/** A day of the Moon calendar, as the page writes it from the API. */
export interface GiornoLuna {
  d: number
  g: GradinoLuna
  /** Dark hours without the Moon, already written ("4 h"). */
  ore: string
  /** New or full Moon. */
  evento?: "nuova" | "piena"
  /** A night was shot that day. */
  stella?: boolean
  sel?: boolean
  on?: () => void
  /** What a screen reader says of the day. */
  aria: string
}

// The day's tint by step (board `CalendarioNotti`, luna): good, at the limit, narrowband plain.
const TINTA: Record<GradinoLuna, string> = { 0: "su", 1: "limite", 2: "" }
// The step's sign; narrowband only is the Ripresa sign, drawn, not written.
const SEGNO: Record<0 | 1, string> = { 0: "\u2713", 1: "!" }

/** New and full Moon as the disc in the line (board `FASE`: 0 and 100 percent). */
const fase = (evento: "nuova" | "piena") => (
  <Luna percento={evento === "nuova" ? 0 : 100} lato="destra" misura="riga" />
)
// narrowband only: the Ripresa sign inside the line
const STRETTA = <Ripresa tipo="stretta" testo="" forma="in-riga" />

/** The signs of a day: the event's disc or the step's sign, then the dark hours without Moon. */
function segniDi(g: GiornoLuna): ReactNode {
  const disegno = g.evento ? fase(g.evento) : g.g === 2 ? STRETTA : null
  const scritto = !g.evento && g.g !== 2 ? `${SEGNO[g.g]} ` : " "
  return (
    <>
      {disegno}
      {`${scritto}${g.ore}`}
    </>
  )
}

/**
 * The month's Moon (board v139 `CalendarioNotti`, `tipo="luna"`): each day its step on the Moon
 * scale and the dark hours without the Moon, a star where a night was shot, the two events. The
 * whole month: the Moon looks ahead too.
 */
export function CalendarioLuna({
  anno,
  mese,
  giorni,
  oggi,
  buona,
  limite,
  nuova,
  piena,
  ...nav
}: {
  anno: number
  /** Month, 0-11. */
  mese: number
  giorni: GiornoLuna[]
  oggi?: number
  /** The Moon scale's two bounds, in percent, for the legend. */
  buona: string
  limite: string
  /** The legend's events, already written: new Moon and full Moon with their day. */
  nuova: string
  piena: string
} & NavigaMese) {
  const perGiorno = new Map(giorni.map((g) => [g.d, g]))
  const celle = vuotiPrima(anno, mese)
  for (let d = 1; d <= giorniNelMese(anno, mese); d++) {
    const g = perGiorno.get(d)
    const adesso = d === oggi ? " al-calendario__giorno--oggi" : ""
    const dentro = (
      <>
        <span>{d}</span>
        <span className="al-calendario__segni al-testo al-testo--nota al-testo--forte al-testo--compatto">
          {g && segniDi(g)}
        </span>
        {g?.stella && (
          <span
            className="al-calendario__stella al-testo al-testo--nota al-testo--compatto"
            aria-hidden="true"
          >
            {"\u2605"}
          </span>
        )}
      </>
    )
    const tinta = g?.sel ? "scelto-luna" : g ? TINTA[g.g] : ""
    celle.push(
      g?.on ? (
        <a
          key={d}
          className={`${GIORNO}${adesso}`}
          data-tinta={tinta}
          href="#"
          role="button"
          onClick={gesto(g.on)}
          aria-pressed={g.sel ? "true" : "false"}
          aria-label={g.aria}
        >
          {dentro}
        </a>
      ) : (
        <span key={d} className={`${GIORNO}${adesso}`} data-tinta={tinta} aria-label={g?.aria}>
          {dentro}
        </span>
      ),
    )
  }
  const legenda: VoceDelCalendario[] = [
    { k: "su", segno: SEGNO[0], tinta: "su", l: t("ui.moonCalendar.good", { pct: buona }) },
    {
      k: "limite",
      segno: SEGNO[1],
      tinta: "limite",
      l: t("ui.moonCalendar.marginal", { pct: limite }),
    },
    { k: "stretta", segno: STRETTA, tinta: "", l: t("weather.word.moon.nogo") },
    { k: "ore", segno: "h", tinta: "", l: t("ui.moonCalendar.hours") },
    { k: "stella", segno: "\u2605", tinta: "", l: t("ui.moonCalendar.shot") },
    { k: "nuova", segno: fase("nuova"), tinta: "", l: nuova },
    { k: "piena", segno: fase("piena"), tinta: "", l: piena },
  ].filter((v) => v.l)
  const scritto = meseEAnno(`${anno}-${dueCifre(mese + 1)}`)
  return (
    <MeseDelCalendario
      titolo={scritto.charAt(0).toUpperCase() + scritto.slice(1)}
      celle={celle}
      legenda={legenda}
      {...nav}
    />
  )
}
