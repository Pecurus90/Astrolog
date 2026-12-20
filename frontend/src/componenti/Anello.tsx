import type { CSSProperties } from "react"

import { Tema } from "./Tema"

/** A slice of the ring: its share in percent and its colour. */
export interface Spicchio {
  v: number
  c: string
}

/** The slices one after the other as a conic gradient; what they leave is the track. */
function spicchiDellAnello(segmenti: Spicchio[]): string {
  let fin = 0
  const pezzi = segmenti.map((s) => {
    const da = fin
    fin += s.v
    return `${s.c} ${+da.toFixed(2)}% ${+fin.toFixed(2)}%`
  })
  return `conic-gradient(${pezzi.join(", ")}${fin < 100 ? `, var(--traccia) ${fin}% 100%` : ""})`
}

/** The ring's words: the text sized by the ring, the line under it. */
function Dentro({
  grande,
  testo,
  sotto,
}: {
  grande: boolean
  testo?: string | undefined
  sotto?: string | undefined
}) {
  return (
    <>
      {testo && (
        <span
          className={
            grande
              ? "al-testo al-testo--numero"
              : "al-testo al-testo--nota al-testo--forte al-testo--compatto"
          }
        >
          {testo}
        </span>
      )}
      {sotto && <span className="al-testo al-testo--nota al-testo--tenue">{sotto}</span>}
    </>
  )
}

/**
 * The ring (board v139 `Anello`): progress from `valore` (0-100), or slices in order. `piccola`
 * is the project row's 42 px ring, `grande` the 150 px one with its text and the line under it.
 */
export function Anello({
  valore,
  segmenti,
  testo,
  sotto,
  misura = "piccola",
  colore,
  aria,
}: {
  valore?: number
  segmenti?: Spicchio[]
  testo?: string
  sotto?: string
  misura?: "piccola" | "grande"
  /** The filled part's colour; the sheet's by default. */
  colore?: string | undefined
  aria?: string
}) {
  const sfondo = segmenti && segmenti.length > 0 ? spicchiDellAnello(segmenti) : undefined
  const parte = sfondo === undefined ? (valore ?? 0) : undefined
  const grande = misura === "grande"
  return (
    <Tema foglio="nuovo">
      <span
        className={grande ? "al-anello al-anello--grande" : "al-anello al-anello--piccolo"}
        role="img"
        aria-label={aria ?? testo}
        style={
          {
            "--anello-parte": parte,
            "--anello-colore": colore,
            "--anello-background": sfondo,
          } as CSSProperties
        }
      >
        <span className="al-anello__dentro">
          <Dentro grande={grande} testo={testo} sotto={sotto} />
        </span>
      </span>
    </Tema>
  )
}
