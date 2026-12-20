import type { CSSProperties } from "react"

import { tintaDi } from "../MisureDati"

/** The legend's dot of a filter, in its band's colour; dashed when the band is unknown. */
export function PallinoDelFiltro({ passband }: { passband: string | undefined }) {
  const tinta = tintaDi(passband)
  return (
    <i
      className="al-legenda__pallino"
      aria-hidden="true"
      data-vuoto={tinta.vuoto ? "true" : "false"}
      // [T] tema.js `FD.senza` 'tenue': no filter is a full muted dot, not the unknown's thread
      style={{ "--legenda-colore": tinta.anello ? "var(--tenue)" : tinta.fondo } as CSSProperties}
    />
  )
}
