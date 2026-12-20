import type { ReactNode } from "react"

import { type Chiave, dueCifre, giornoDelMese, meseEAnno, t } from "../i18n"
import { type EsitoNotte, PAROLA, SEGNO } from "./esito"
import { gesto } from "./gesto"
import { type Formato, Tema } from "./Tema"

/** A day with nights, as the app sends it. */
export interface GiornoNotti {
  /** Day of the month. */
  d: number
  /** The outcome of each night that day, one sign each. */
  esiti: EsitoNotte[]
  /** The outcome that colours the day, chosen by the app. */
  esito: EsitoNotte
  sel?: boolean
  on?: () => void
  aria?: string
}

// Legend of the nights calendar: each outcome with its words.
const LEGENDA: [EsitoNotte, Chiave][] = [
  [0, PAROLA[0]],
  [1, PAROLA[1]],
  [2, PAROLA[2]],
  [-1, "state.noWeather"],
]
// Weekday heads of the nights calendar, Monday first.
export const SETTIMANA: Chiave[] = [
  "ui.calendar.mon",
  "ui.calendar.tue",
  "ui.calendar.wed",
  "ui.calendar.thu",
  "ui.calendar.fri",
  "ui.calendar.sat",
  "ui.calendar.sun",
]

/** Monday-first column of a date: grid geometry, not a judgement. */
export const colonna = (anno: number, mese: number, giorno: number): number =>
  (new Date(Date.UTC(anno, mese, giorno)).getUTCDay() + 6) % 7

/** Days in a month (0-11): calendar geometry. */
export const giorniNelMese = (anno: number, mese: number): number =>
  new Date(Date.UTC(anno, mese + 1, 0)).getUTCDate()

// An outcome's tint on the sheet's calendar; no weather is the plain paper.
const TINTA_GIORNO: Record<EsitoNotte, string> = {
  0: "buona",
  1: "incerta",
  2: "non-adatta",
  [-1]: "",
}
// the sheet's day cell, the base of every day's classes
export const GIORNO = "al-calendario__giorno"

/**
 * The month's nights (board v139 `CalendarioNotti`, `tipo="notti"`): a day per cell, its
 * nights' signs, tinted by the outcome the app chose. In the current month the grid stops at
 * today's week.
 */
export function CalendarioNotti({
  anno,
  mese,
  giorni = [],
  oggi,
  titolo,
  sub,
  numero,
  numeroL,
  conta,
  onPrima,
  onDopo,
  primaNo = false,
  dopoNo = false,
  formato = "desktop",
}: {
  anno: number
  /** Month, 0-11. */
  mese: number
  giorni?: GiornoNotti[]
  /** Today's day of the month in the site's time zone, only when the month shown is the current one. */
  oggi?: number
  /** Without it, month and year. */
  titolo?: string
  sub?: string
  /** The big number above the grid, its word, and the line below. */
  numero?: string
  numeroL?: string
  conta?: string
} & NavigaMese) {
  const perGiorno = new Map(giorni.map((g) => [g.d, g]))
  const nelMese = giorniNelMese(anno, mese)
  const chiusa = oggi === undefined ? nelMese : oggi + 6 - colonna(anno, mese, oggi)
  const fine = chiusa < nelMese ? chiusa : nelMese
  const mese2 = `${anno}-${dueCifre(mese + 1)}`
  const celle = vuotiPrima(anno, mese)

  for (let d = 1; d <= fine; d++) {
    const g = perGiorno.get(d)
    const adesso = d === oggi ? " al-calendario__giorno--oggi" : ""
    if (!g) {
      const dopo = oggi !== undefined && d > oggi
      celle.push(
        <span
          key={d}
          className={`${GIORNO} ${dopo ? "al-calendario__giorno--vuoto" : "al-calendario__giorno--spento"}${adesso}`}
          aria-hidden={dopo ? "true" : undefined}
        >
          <span aria-hidden={adesso ? "true" : undefined}>{dopo ? "" : d}</span>
          <SegniDelGiorno />
          {adesso && (
            <span className="al-solo-voce">
              {t("ui.calendar.today", { giorno: giornoDelMese(`${mese2}-${dueCifre(d)}`) })}
            </span>
          )}
        </span>,
      )
      continue
    }
    celle.push(
      <GiornoCliccabile
        key={d}
        piu={`${adesso} al-calendario__giorno--esito`}
        tinta={g.sel ? "scelta" : TINTA_GIORNO[g.esito]}
        giorno={g}
      >
        <span>{d}</span>
        <SegniDelGiorno>{g.esiti.map((e) => SEGNO[e]).join("")}</SegniDelGiorno>
      </GiornoCliccabile>,
    )
  }

  return (
    <MeseDelCalendario
      titolo={titolo || titoloDelMese(anno, mese)}
      sub={sub}
      sopra={
        numero && (
          <span className="al-colonna al-spazio-1">
            <span className="al-riga al-riga--base al-a-capo al-spazio-3">
              <span className="al-testo al-testo--numero">{numero}</span>
              <span className="al-testo al-testo--testo">{numeroL}</span>
            </span>
            <span className="al-testo al-testo--piccolo al-testo--tenue">{conta}</span>
          </span>
        )
      }
      celle={celle}
      legenda={LEGENDA.map(([e, k]) => ({
        k: String(e),
        segno: SEGNO[e],
        tinta: TINTA_GIORNO[e],
        l: t(k),
      }))}
      {...(onPrima ? { onPrima } : {})}
      {...(onDopo ? { onDopo } : {})}
      primaNo={primaNo}
      dopoNo={dopoNo}
      formato={formato}
    />
  )
}

/** A legend entry of the sheet's calendar: its sign (a text or a drawing) on its tint, the words. */
export interface VoceDelCalendario {
  k: string
  segno: ReactNode
  tinta: string
  l: string
}

/** A month's name as a calendar's title: "Marzo 2026". */
export function titoloDelMese(anno: number, mese: number): string {
  const scritto = meseEAnno(`${anno}-${dueCifre(mese + 1)}`)
  return scritto.charAt(0).toUpperCase() + scritto.slice(1)
}

/** A day that answers a click: pressed when chosen, its name for who listens. */
export function GiornoCliccabile({
  piu,
  tinta,
  giorno,
  children,
}: {
  /** Classes past the day cell's: today, the outcome's colour. */
  piu?: string
  tinta: string
  giorno: { on?: (() => void) | undefined; sel?: boolean | undefined; aria?: string | undefined }
  children: ReactNode
}) {
  return (
    <a
      className={piu ? `${GIORNO}${piu}` : "al-calendario__giorno"}
      data-tinta={tinta}
      href="#"
      role="button"
      onClick={gesto(giorno.on)}
      aria-pressed={giorno.sel ? "true" : "false"}
      aria-label={giorno.aria}
    >
      {children}
    </a>
  )
}

/** The signs under a day's number. */
export function SegniDelGiorno({ children }: { children?: ReactNode }) {
  return (
    <span className="al-calendario__segni al-testo al-testo--nota al-testo--forte al-testo--compatto">
      {children}
    </span>
  )
}

/**
 * The month on the sheet's calendar (board v139 `CalendarioNotti`), the same for nights and Moon:
 * arrows and title, what goes above the grid, the weekdays, the day cells, the legend.
 */
export function MeseDelCalendario({
  titolo,
  sub,
  sopra,
  celle,
  legenda,
  onPrima,
  onDopo,
  primaNo = false,
  dopoNo = false,
  formato = "desktop",
}: {
  titolo: string
  sub?: string | undefined
  sopra?: ReactNode
  celle: ReactNode[]
  legenda: VoceDelCalendario[]
} & NavigaMese) {
  const freccia = (no: boolean, f: (() => void) | undefined, chiave: Chiave, segno: string) => (
    <a
      className="al-calendario__freccia al-testo al-testo--grande"
      href="#"
      onClick={gesto(no ? undefined : f)}
      aria-label={t(chiave)}
      aria-disabled={no ? "true" : undefined}
    >
      {segno}
    </a>
  )
  return (
    <Tema foglio="nuovo">
      <div
        className={`${formato === "telefono" ? "al-calendario al-calendario--telefono" : "al-calendario"} al-colonna al-flessibile al-riducibile al-spazio-4`}
      >
        <div className="al-riga al-tra al-spazio-3">
          {freccia(primaNo, onPrima, "ui.calendar.prev", "\u2039")}
          <span className="al-colonna al-colonna--al-centro al-spazio-1 al-riducibile">
            <b className="al-testo al-testo--grande al-testo--forte">{titolo}</b>
            {sub && <span className="al-testo al-testo--nota al-testo--tenue">{sub}</span>}
          </span>
          {freccia(dopoNo, onDopo, "ui.calendar.next", "\u203a")}
        </div>
        {sopra}
        <div className="al-calendario__griglia">
          {SETTIMANA.map((k) => (
            <span
              key={k}
              className="al-calendario__settimana al-testo al-testo--nota al-testo--tenue"
            >
              {t(k)}
            </span>
          ))}
          {celle}
        </div>
        <div className="al-calendario__legenda al-testo al-testo--nota al-testo--tenue">
          {legenda.map((v) => (
            <span key={v.k} className="al-riga al-spazio-2">
              <i
                className="al-calendario__segno al-testo al-testo--nota al-testo--forte"
                data-tinta={v.tinta}
              >
                {v.segno}
              </i>
              {v.l}
            </span>
          ))}
        </div>
      </div>
    </Tema>
  )
}

/** The blank cells before day one, Monday first. */
export function vuotiPrima(anno: number, mese: number): ReactNode[] {
  return Array.from({ length: colonna(anno, mese, 1) }, (_, i) => (
    <span key={`v${i}`} className={`${GIORNO} al-calendario__giorno--vuoto`} aria-hidden="true" />
  ))
}

/** The month arrows and the form, the same for both calendars. */
export interface NavigaMese {
  onPrima?: () => void
  onDopo?: () => void
  primaNo?: boolean
  dopoNo?: boolean
  formato?: Formato
}
