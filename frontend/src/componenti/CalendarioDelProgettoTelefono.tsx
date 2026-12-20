import type { ReactNode } from "react"

import { type Chiave, meseEAnno, dueCifre, t } from "../i18n"
import { type NavigaMese, SETTIMANA, colonna, giorniNelMese } from "./CalendarioNotti"
import type { GiornoRipreso } from "./CalendarioDelProgetto"
import { gesto } from "./gesto"
import { type Formato, useTema } from "./Tema"

// Sizes of the v79 month frame on phone and desktop: gaps, buttons, cells, fonts.
const MISURE = {
  telefono: {
    gap: "12px",
    nav: "44px",
    navFs: "18px",
    tfs: "17px",
    gg: "3px",
    dpb: "0",
    ch: "46px",
    cg: "2px",
    cfs: "14px",
    lmt: "0",
    lpad: "0 4px",
  },
  desktop: {
    gap: "14px",
    nav: "36px",
    navFs: "17px",
    tfs: "18px",
    gg: "6px",
    dpb: "2px",
    ch: "42px",
    cg: "1px",
    cfs: "13px",
    lmt: "auto",
    lpad: "0",
  },
} as const

/** A day cell's size on each form. */
function cellaDi(formato: Formato): { height: string; gap: string; fontSize: string } {
  const L = MISURE[formato]
  return { height: L.ch, gap: L.cg, fontSize: L.cfs }
}

/** A legend entry: sign on its ground, then the words. */
interface VoceLegenda {
  s: string
  l: string
  bg: string
  fg: string
}

/**
 * A project's nights in a month (v82 `CalendarioNotti` on the phone until step 48, `tipo="luna"` with `buone`): the days a
 * night was shot are lit and can be chosen, the others plain; one legend line.
 */
export function CalendarioDelProgettoTelefono({
  anno,
  mese,
  giorni,
  legenda,
  onPrima,
  onDopo,
  primaNo = false,
  dopoNo = false,
  formato = "desktop",
}: {
  anno: number
  /** Month, 0-11. */
  mese: number
  giorni: GiornoRipreso[]
  legenda: string
} & NavigaMese) {
  const perGiorno = new Map(giorni.map((g) => [g.d, g]))
  const cella = cellaDi(formato)
  const celle: ReactNode[] = []
  for (let d = 1; d <= giorniNelMese(anno, mese); d++) {
    const g = perGiorno.get(d)
    if (!g) {
      celle.push(
        <span
          key={d}
          className="al-c-calendario-notti__colonna-4"
          style={{ ...cella, background: "var(--carta-2)", color: "var(--testo)", fontWeight: 500 }}
        >
          <span>{d}</span>
          <span className="al-c-calendario-notti__blocco-2" />
        </span>,
      )
      continue
    }
    celle.push(
      <a
        key={d}
        className="al-c-calendario-notti__colonna-4"
        href="#"
        role="button"
        onClick={gesto(g.on)}
        aria-pressed={g.sel ? "true" : "false"}
        aria-label={g.aria}
        style={{
          ...cella,
          background: g.sel ? "var(--testo)" : "var(--giorno-su)",
          color: g.sel ? "var(--carta)" : "var(--giorno-su-testo)",
          fontWeight: 500,
          cursor: "pointer",
        }}
      >
        <span>{d}</span>
        <span className="al-c-calendario-notti__blocco-2">
          {"✓" /* glifo-ok: segno della tavola */}
        </span>
      </a>,
    )
  }
  return (
    <CorniceCalendario
      anno={anno}
      mese={mese}
      celle={celle}
      legenda={[
        {
          s: "✓" /* glifo-ok: segno della tavola */,
          l: legenda,
          bg: "var(--giorno-su)",
          fg: "var(--giorno-su-testo)",
        },
      ]}
      onPrima={onPrima}
      onDopo={onDopo}
      primaNo={primaNo}
      dopoNo={dopoNo}
      formato={formato}
    />
  )
}

/**
 * The v79 month frame on the old copy until step 48: arrows and title, the weekdays with the
 * blanks before day one, the day cells, the legend.
 */
function CorniceCalendario({
  anno,
  mese,
  celle,
  legenda,
  onPrima,
  onDopo,
  primaNo = false,
  dopoNo = false,
  formato = "desktop",
}: {
  anno: number
  mese: number
  /** The day cells, from day one. */
  celle: ReactNode[]
  legenda: VoceLegenda[]
  onPrima?: (() => void) | undefined
  onDopo?: (() => void) | undefined
  primaNo?: boolean
  dopoNo?: boolean
  formato?: Formato
}) {
  const { modo, accento } = useTema()
  const L = MISURE[formato]
  const scritto = meseEAnno(`${anno}-${dueCifre(mese + 1)}`)
  const vuote = Array.from({ length: colonna(anno, mese, 1) }, (_, i) => (
    <span
      key={`v${i}`}
      className="al-c-calendario-notti__colonna-4"
      aria-hidden="true"
      style={{ ...cellaDi(formato), visibility: "hidden" }}
    />
  ))
  const freccia = (no: boolean, f: (() => void) | undefined, chiave: Chiave, segno: string) => (
    <a
      className="al-c-calendario-notti__tondo-1"
      href="#"
      onClick={gesto(no ? undefined : f)}
      aria-label={t(chiave)}
      aria-disabled={no ? "true" : undefined}
      style={{ width: L.nav, height: L.nav, fontSize: L.navFs, opacity: no ? 0.35 : 1 }}
    >
      {segno}
    </a>
  )
  return (
    <div className="al-c-calendario-notti__blocco-1" data-modo={modo} data-accento={accento}>
      <div className="al-c-calendario-notti__colonna-1" style={{ gap: L.gap }}>
        <div className="al-c-calendario-notti__riga-1">
          {freccia(primaNo, onPrima, "ui.calendar.prev", "\u2039")}
          <span className="al-c-calendario-notti__colonna-2">
            <b className="al-c-calendario-notti__testo-1" style={{ fontSize: L.tfs }}>
              {scritto.charAt(0).toUpperCase() + scritto.slice(1)}
            </b>
          </span>
          {freccia(dopoNo, onDopo, "ui.calendar.next", "\u203a")}
        </div>
        <div className="al-c-calendario-notti__griglia-1" style={{ gap: L.gg }}>
          {SETTIMANA.map((k) => (
            <span
              key={k}
              className="al-c-calendario-notti__testo-6"
              style={{ paddingBottom: L.dpb }}
            >
              {t(k)}
            </span>
          ))}
          {vuote}
          {celle}
        </div>
        <div
          className="al-c-calendario-notti__riga-3"
          style={{ marginTop: L.lmt, padding: L.lpad }}
        >
          {legenda.map((v) => (
            <span key={v.s} className="al-c-calendario-notti__riga-4">
              <i
                className="al-c-calendario-notti__centro-1"
                style={{ background: v.bg, color: v.fg }}
              >
                {v.s}
              </i>
              {v.l}
            </span>
          ))}
        </div>
      </div>
    </div>
  )
}
