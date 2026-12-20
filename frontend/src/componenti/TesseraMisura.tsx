import type { PillolaMeteo } from "./CardMeteo"
import { gesto } from "./gesto"
import { Pillola } from "./Pillola"
import { Tema } from "./Tema"

// The tile's class: fixed without a press, else ringed as first or dashed as second choice.
const FORMA = {
  fissa: "al-tessera al-tessera--fissa",
  prima: "al-tessera al-tessera--prima",
  seconda: "al-tessera al-tessera--seconda",
  libera: "al-tessera",
} as const

/**
 * The tile of one measure (board v139 `TesseraMisura`): name, value, line under, pill, tag and
 * the night's small curve. Pressed it is chosen: `prima` ringed, `seconda` dashed.
 */
export function TesseraMisura({
  nome,
  valore,
  sotto,
  pillola,
  etichetta,
  curva,
  scelta,
  onPremi,
}: {
  nome: string
  valore: string
  sotto?: string | undefined
  pillola?: PillolaMeteo | undefined
  etichetta?: string | undefined
  /** The curve's path, on a 100x30 box. */
  curva?: string | undefined
  scelta?: "prima" | "seconda" | undefined
  /** Without it the tile only shows: fixed, not reached by Tab. */
  onPremi?: (() => void) | undefined
}) {
  return (
    <Tema foglio="nuovo">
      <a
        className={FORMA[onPremi ? (scelta ?? "libera") : "fissa"]}
        href="#"
        {...(onPremi
          ? { role: "button", "aria-pressed": scelta ? "true" : "false" }
          : { role: "group", tabIndex: -1 })}
        onClick={gesto(() => onPremi?.())}
      >
        <span className="al-tessera__nome">{nome}</span>
        <span className="al-tessera__valore">{valore}</span>
        {sotto && <span className="al-tessera__sotto">{sotto}</span>}
        {pillola && (
          <span className="al-tessera__pillola">
            <Pillola
              esito={pillola.esito}
              testo={pillola.testo}
              dimensione="micro"
              fondo="carta"
              acapo
            />
          </span>
        )}
        {etichetta && <span className="al-tessera__etichetta">{etichetta}</span>}
        {curva && (
          <svg
            className="al-tessera__curva"
            aria-hidden="true"
            width="100%"
            height="20"
            viewBox="0 0 100 30"
            preserveAspectRatio="none"
          >
            <path className="al-curva" d={curva} />
          </svg>
        )}
      </a>
    </Tema>
  )
}
