import { type CSSProperties, useState } from "react"

import { type SchedaTorre, useFotoTorre } from "./api/torre"
import { Finestra } from "./componenti/Finestra"
import { didascalia } from "./TorreDati"

/** The last frame as N.I.N.A. stretched it (board `mini`); a press opens it large. */
export function UltimoFrame({ c }: { c: SchedaTorre }) {
  const [grande, setGrande] = useState(false)
  const src = useFotoTorre(c)
  if (!c.picture || !src) return null
  const testo = didascalia(c.picture)
  return (
    <>
      <button
        type="button"
        className="al-tocco al-torre__blocco-2 al-sfondo"
        style={{ "--sfondo": `url(${src}) center / cover no-repeat` } as CSSProperties}
        onClick={() => setGrande(true)}
      >
        <span className="al-testo al-testo--nota al-testo--su-cielo al-torre__testo-17">
          {testo}
        </span>
      </button>
      {grande && (
        <Finestra
          titolo={c.name}
          sottotitolo={testo}
          larghezza="larga"
          onChiudi={() => setGrande(false)}
        >
          <div
            className="al-torre__blocco-15 al-sfondo"
            role="img"
            aria-label={testo}
            style={{ "--sfondo": `url(${src}) center / contain no-repeat` } as CSSProperties}
          />
        </Finestra>
      )}
    </>
  )
}
