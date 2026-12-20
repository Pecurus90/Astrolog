import type { CSSProperties } from "react"

import { Pillola } from "./Pillola"
import { Tema } from "./Tema"

/** A month's bar: its names, heights, state and the tag over the current one. */
export interface MeseDelGrafico {
  /** The month's short name and its initial for narrow widths. */
  l: string
  c: string
  /** The bar's height, and last year's outline when known. */
  h: string
  prima?: string | undefined
  stato: "passato" | "corrente" | "futuro"
  tag?: string | undefined
}

/** The legend under the bars: this year and last year, and the comparison in words. */
export interface LegendaDeiMesi {
  anno: string
  annoPrima: string
  confronto: string
  diff: string
}

/**
 * The months' chart (board v139 `Mesi`): a bar per month, the current one lit, the future ones
 * hatched, last year's as a dashed outline; heights arrive written by the caller.
 */
export function Mesi({
  mesi,
  legenda,
  aria,
}: {
  mesi: MeseDelGrafico[]
  legenda?: LegendaDeiMesi | undefined
  aria: string
}) {
  return (
    <Tema foglio="nuovo">
      <div className="al-mesi">
        <div className="al-mesi__barre" role="img" aria-label={aria}>
          {mesi.map((m) => (
            <div key={m.l} className="al-mesi__colonna">
              {m.tag && <Pillola esito="scelta" classe="al-mesi__cartellino" testo={m.tag} />}
              <span
                className="al-mesi__barra"
                data-st={m.stato}
                style={{ "--mesi-height": m.h } as CSSProperties}
              />
              {m.prima !== undefined && (
                <span
                  className="al-mesi__prima"
                  style={{ "--mesi-height": m.prima } as CSSProperties}
                />
              )}
            </div>
          ))}
        </div>
        <div className="al-mesi__nomi al-testo al-testo--nota al-testo--tenue">
          {mesi.map((m) => (
            <span key={m.l}>
              <span className="al-mesi__lungo">{m.l}</span>
              <span className="al-mesi__corto" aria-hidden="true">
                {m.c}
              </span>
            </span>
          ))}
        </div>
        {legenda && (
          <div className="al-legenda al-mesi__legenda">
            <span className="al-legenda__voce">
              <i className="al-mesi__campione" />
              {legenda.anno}
            </span>
            <span className="al-legenda__voce">
              <i className="al-mesi__campione al-mesi__campione--prima" />
              {legenda.annoPrima}
            </span>
            <span className="al-a-destra">
              {legenda.confronto}
              {" \u00b7 "}
              <b className="al-testo al-testo--forte al-testo--pieno al-testo--di-fila">
                {legenda.diff}
              </b>
            </span>
          </div>
        )}
      </div>
    </Tema>
  )
}
