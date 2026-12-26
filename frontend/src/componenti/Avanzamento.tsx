import type { CSSProperties } from "react"

import { Anello } from "./Anello"
import type { Formato } from "./Tema"

/** One filter's bar, already written by the page. */
export interface BarraAvanzamento {
  l: string
  /** The bar's colour: the filter's. */
  c: string
  /** Width, done over goal, as a CSS length. */
  w: string
  fatte: string
  ob: string
  /** "74 di 96 frame"; empty: no line. */
  fr?: string
  /** "posa 300 s"; empty: no line. */
  imp?: string
}

/**
 * A project's progress (board v139 `Avanzamento`): the big ring of hours done over the goal with
 * done and goal under it, then a bar per filter. Every word arrives written by the caller.
 */
export function Avanzamento({
  percento,
  colore,
  testo,
  sotto,
  fatte,
  obiettivo,
  aria,
  titolo,
  filtri,
  intera = false,
  riga = false,
  nota = "",
  formato = "desktop",
}: {
  /** The ring's filled part, 0-100. */
  percento: number
  colore?: string
  testo: string
  /** The word under the number: "delle ore". */
  sotto: string
  fatte: string
  /** "di 20 h". */
  obiettivo: string
  aria: string
  titolo: string
  filtri: BarraAvanzamento[]
  /** The line under the bars (board `nota`); empty: none. */
  nota?: string
  /** The bars take the whole row of the page's grid. */
  intera?: boolean
  /** One line per filter, name, bar, frames and exposure: the hours stay in the ring. */
  riga?: boolean
  formato?: Formato
}) {
  return (
    <div className="al-c-avanzamento" data-formato={formato}>
      <div className="al-colonna al-colonna--al-centro al-spazio-3">
        <Anello
          valore={percento}
          colore={colore}
          testo={testo}
          sotto={sotto}
          misura="grande"
          aria={aria}
        />
        <span className="al-colonna al-colonna--al-centro">
          <b className="al-testo al-testo--titolo">{fatte}</b>
          <span className="al-testo al-testo--piccolo al-testo--tenue">{obiettivo}</span>
        </span>
      </div>
      <div
        className={`al-colonna al-spazio-3 al-c-avanzamento__filtri ${riga ? "al-c-avanzamento--riga" : ""}`.trim()}
        data-intera={intera ? "true" : undefined}
      >
        <span className="al-testo al-testo--piccolo al-testo--tenue">{titolo}</span>
        {filtri.map((f) => (
          <div
            key={f.l}
            className="al-c-avanzamento__filtro"
            data-frame={f.fr && !riga ? "true" : undefined}
          >
            <b className="al-testo al-testo--testo al-testo--forte">{f.l}</b>
            <span className="al-barra al-barra--spessa" aria-hidden="true">
              <span
                className="al-barra__pieno"
                style={{ "--barra-parte": f.w, "--barra-colore": f.c } as CSSProperties}
              />
            </span>
            {!riga && (
              <b className="al-c-avanzamento__ore al-testo al-testo--piccolo al-testo--forte">
                {f.fatte}
                {f.ob}
              </b>
            )}
            {f.fr && (
              <span className="al-c-avanzamento__frame al-testo al-testo--piccolo al-testo--tenue">
                {f.fr}
              </span>
            )}
            {f.imp && (
              <span className="al-c-avanzamento__impostazioni al-testo al-testo--nota al-testo--tenue">
                {f.imp}
              </span>
            )}
          </div>
        ))}
        {nota && <span className="al-testo al-testo--piccolo al-testo--tenue">{nota}</span>}
      </div>
    </div>
  )
}
