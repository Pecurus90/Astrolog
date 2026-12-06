import type { ReactNode } from "react"

import { CorniceCalendario, type NavigaMese, cellaDi, giorniNelMese } from "./CalendarioNotti"
import { gesto } from "./gesto"

/** A shot night of the project, as the page writes it. */
export interface GiornoRipreso {
  d: number
  sel: boolean
  on: () => void
  aria: string
}

/**
 * A project's nights in a month (v82 `CalendarioNotti`, `tipo="luna"` with `buone`): the days a
 * night was shot are lit and can be chosen, the others plain; one legend line.
 */
export function CalendarioDelProgetto({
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
