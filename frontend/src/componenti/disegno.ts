import type { CSSProperties } from "react"

/** One step of an SVG line: on from the last point, or a new start where the line breaks. */
export const puntoDellaLinea = (segue: boolean, x: number, y: number): string =>
  `${segue ? "L" : "M"}${x.toFixed(1)} ${y.toFixed(1)}`

/** An SVG path through the points, broken where a value is missing or `buco` says so. */
export function lineaSpezzata(
  punti: readonly { x: number; v: number | null }[],
  y: (v: number) => number,
  buco: (v: number) => boolean = () => false,
): string {
  let d = ""
  let su = false
  for (const p of punti) {
    if (p.v === null || buco(p.v)) {
      su = false
      continue
    }
    d += `${puntoDellaLinea(su, p.x, y(p.v))} `
    su = true
  }
  return d
}

/** Dove sta x sul disegno, in % della larghezza. */
export const pc = (v: number, d: number): string => `${((v / d) * 100).toFixed(2)}%`

/** The board's hatch (`hatch()`) in one tint: what is missing or still to come. */
export const tratteggio = (tinta: string): string =>
  `repeating-linear-gradient(135deg, ${tinta} 0 3px, transparent 3px 8px)`

/** The hatch of a bar that is off (board `hatch(t.sparkOff)`). */
export const TRATTEGGIO = tratteggio("var(--barretta-spenta)")

/** Starts the grow-in the sheet keeps paused, once the card is on screen. */
export const VIA: CSSProperties = { animationPlayState: "running" }
