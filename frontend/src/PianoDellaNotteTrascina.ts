import { type KeyboardEvent, type PointerEvent, useState } from "react"

import { type Asse, minutiDellAsse, spostaIso } from "./PianoDellaNotteDati"

/** What the pointer holds: the block, its left edge, its right edge. */
export type Presa = "m" | "l" | "r"

/** The night's grid: drags and keys move by five minutes (piano-della-notte.md, NightSky). */
export const PASSO_MIN = 5
// [T] Piano della notte v100 `key`: Shift moves by fifteen minutes, three steps of the grid
const PASSO_LUNGO_MIN = 3 * PASSO_MIN

// The block's span after a drag of `m` minutes, by the handle held.
function spanDopo(b: Asse, presa: Presa, m: number): Asse {
  return {
    start: presa === "r" ? b.start : spostaIso(b.start, m),
    end: presa === "l" ? b.end : spostaIso(b.end, m),
  }
}

/**
 * A block moved by pointer or by keys, on both timelines: the span while it is dragged, what the
 * pointer starts, what the keys do. Arrows move it, Canc takes it out, Enter or a click opens it.
 */
export function useTrascina({
  b,
  asse,
  larga,
  sposta,
  togli,
  scegli,
}: {
  b: Asse
  asse: Asse
  /** The track's width in pixels, read when the drag starts. */
  larga: () => number
  sposta: (dopo: Asse) => void
  togli: () => void
  scegli: () => void
}) {
  const [drag, setDrag] = useState<{ presa: Presa; m: number } | null>(null)
  const inizia = (e: PointerEvent, presa: Presa) => {
    if (e.button !== 0) return
    e.stopPropagation()
    const x0 = e.clientX
    const perPx = minutiDellAsse(asse) / larga()
    let m = 0
    setDrag({ presa, m })
    const muovi = (ev: globalThis.PointerEvent) => {
      m = Math.round(((ev.clientX - x0) * perPx) / PASSO_MIN) * PASSO_MIN
      setDrag({ presa, m })
    }
    const lascia = () => {
      window.removeEventListener("pointermove", muovi)
      window.removeEventListener("pointerup", lascia)
      setDrag(null)
      if (m !== 0) sposta(spanDopo(b, presa, m))
      else if (presa === "m") scegli()
    }
    window.addEventListener("pointermove", muovi)
    window.addEventListener("pointerup", lascia)
  }
  const tasto = (e: KeyboardEvent) => {
    if (e.key === "ArrowLeft" || e.key === "ArrowRight") {
      e.preventDefault()
      const m = (e.key === "ArrowLeft" ? -1 : 1) * (e.shiftKey ? PASSO_LUNGO_MIN : PASSO_MIN)
      sposta(spanDopo(b, "m", m))
    } else if (e.key === "Delete" || e.key === "Backspace") {
      e.preventDefault()
      togli()
    } else if (e.key === "Enter" || e.key === " ") {
      e.preventDefault()
      scegli()
    }
  }
  const span = drag ? spanDopo(b, drag.presa, drag.m) : { start: b.start, end: b.end }
  return { span, trascinato: drag !== null, inizia, tasto }
}
