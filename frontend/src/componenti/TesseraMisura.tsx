import type { PillolaMeteo } from "./CardMeteo"
import { gesto } from "./gesto"
import { Icona } from "./Icona"
import { Pillola } from "./Pillola"
import { Tema } from "./Tema"

// The tile's class: fixed without a press, else ringed as first or dashed as second choice.
const FORMA = {
  fissa: "al-tessera al-tessera--fissa",
  prima: "al-tessera al-tessera--prima",
  seconda: "al-tessera al-tessera--seconda",
  libera: "al-tessera",
} as const

// What the tile is for who listens: a group, a button chosen or not, or one that opens a chart.
function ruolo(siPreme: boolean, scelta: boolean, aperta: boolean | undefined) {
  if (!siPreme) return { role: "group" }
  if (aperta !== undefined) return { href: "#", role: "button", "aria-expanded": aperta }
  return { href: "#", role: "button", "aria-pressed": scelta }
}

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
  esito,
  piccola = false,
  aperta,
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
  /** The value's ink: good, worth a look, wrong. */
  esito?: "ok" | "inc" | "no" | undefined
  /** The control tower's: name, value and line in less room. */
  piccola?: boolean
  /** A press opens the measure's chart, now open or not: the chart's icon beside the name. */
  aperta?: boolean | undefined
  /** Without it the tile only shows: fixed, not reached by Tab. */
  onPremi?: (() => void) | undefined
}) {
  return (
    <Tema foglio="nuovo">
      <a
        className={`${FORMA[onPremi ? (scelta ?? "libera") : "fissa"]} ${piccola ? "al-tessera--piccola" : ""}`.trim()}
        {...ruolo(onPremi !== undefined, scelta !== undefined, aperta)}
        onClick={gesto(() => onPremi?.())}
      >
        <span className="al-tessera__nome">
          {nome}
          {aperta !== undefined && <Icona nome="tendenza" piccola classe="al-tessera__icona" />}
        </span>
        <span className="al-tessera__valore" data-esito={esito}>
          {valore}
        </span>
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
