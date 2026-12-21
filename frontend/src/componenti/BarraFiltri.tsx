import type { CSSProperties } from "react"

import { tintaDi } from "../MisureDati"
import { numero, oreEMinuti, t } from "../i18n"
import { quote } from "./formato"
import { Tema } from "./Tema"

/** One filter of the night, as the app sends it. */
export interface PezzoFiltro {
  /** The canonical passband (`FilterUsed.passband`): it gives the colour, never the name. */
  banda: string
  /** The filter's name, as the user wrote it. */
  nome: string
  frame: number
  /** Integration in seconds; null when the frames say no duration. */
  secondi: number | null
  /** Width of the piece: the app's weight (seconds, or frames in a night without time). */
  peso: number
}

/** A piece's colour on the sheet: an unknown filter is empty and dashed, no filter is muted. */
export function coloreDelFiltro(banda: string | undefined): { c: string; vuoto: boolean } {
  const tinta = tintaDi(banda)
  if (tinta.vuoto) return { c: "transparent", vuoto: true }
  return { c: tinta.anello ? "var(--tenue)" : tinta.fondo, vuoto: false }
}

/**
 * Hours per filter (board v139 `BarraFiltri`): the sheet's thick bar in pieces, an unknown filter
 * dashed, and with `righe` the legend, a line per filter with name, frames and hours.
 */
export function BarraFiltri({
  filtri,
  righe = false,
  anima = false,
  testo,
}: {
  filtri: PezzoFiltro[]
  righe?: boolean
  /** The bar grows in from the left (`data-an="barra"`). */
  anima?: boolean
  /** A line under the bar. */
  testo?: string
}) {
  const parti = quote(filtri.map((f) => f.peso))
  const pezzi = filtri.map((f, i) => ({
    ...f,
    ...coloreDelFiltro(f.banda),
    w: parti[i] ?? "0%",
    fr: t("unit.frames", { n: numero(f.frame) }),
    h: f.secondi === null ? t("state.untimed") : oreEMinuti(f.secondi),
  }))
  const detto = t("ui.filterBar.label", {
    filtri: pezzi.map((f) => `${f.nome} ${f.h}`).join(", "),
  })
  return (
    <Tema foglio="nuovo">
      <div className="al-colonna al-spazio-4">
        <span
          className="al-barra al-barra--spessa al-barra--a-pezzi"
          data-an={anima ? "barra" : undefined}
          {...(pezzi.length > 0 ? { role: "img", "aria-label": detto } : { "aria-hidden": true })}
        >
          {pezzi.map((f, i) => (
            <span
              key={i}
              className="al-barra__pieno"
              data-vuoto={f.vuoto}
              style={{ "--barra-parte": f.w, "--barra-colore": f.c } as CSSProperties}
            />
          ))}
        </span>
        {righe && (
          <span className="al-legenda al-c-barra-filtri__righe">
            {pezzi.map((f, i) => (
              <span key={i} className="al-legenda__voce al-c-barra-filtri__riga">
                <i
                  className="al-legenda__pallino"
                  data-vuoto={f.vuoto}
                  style={{ "--legenda-colore": f.c } as CSSProperties}
                />
                <b className="al-testo al-testo--forte al-testo--pieno">{f.nome}</b>
                <span className="al-testo al-testo--tenue">{f.fr}</span>
                <b className="al-legenda__valore">{f.h}</b>
              </span>
            ))}
          </span>
        )}
      </div>
      {testo && (
        <span className="al-comune__blocco-3 al-testo al-testo--nota al-testo--tenue">{testo}</span>
      )}
    </Tema>
  )
}
