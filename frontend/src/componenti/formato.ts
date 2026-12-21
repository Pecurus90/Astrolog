import { useEffect, useState } from "react"
import { useNavigate, useSearchParams } from "react-router"

import { pc } from "./disegno"
import type { Formato } from "./Tema"

/** A CSS length or nothing: a bare number, decimals too, becomes pixels; empty or missing
 * gives undefined. */
export const misura = (v: number | string | undefined): string | undefined =>
  v === undefined || v === ""
    ? undefined
    : typeof v === "number" || /^\d+(\.\d+)?$/.test(v)
      ? `${v}px`
      : v

/** Grid columns or nothing: a bare whole number spans that many, anything else stays as
 * written; empty or missing gives undefined. */
export const campata = (v: number | string | undefined): string | undefined =>
  v === undefined || v === ""
    ? undefined
    : typeof v === "number" || /^\d+$/.test(v)
      ? `span ${v}`
      : v

// [T] the delivery's switch (tema.js `telefono`): under 700 px the phone form
const SOTTO_PX = 700

/** Desktop or phone, as the delivery picks it: `?formato=` first, else the window's width. */
export function useFormato(): Formato {
  const [indirizzo] = useSearchParams()
  const scelto = indirizzo.get("formato")
  const [largo, setLargo] = useState(() => window.innerWidth)
  useEffect(() => {
    const segui = () => setLargo(window.innerWidth)
    window.addEventListener("resize", segui)
    return () => window.removeEventListener("resize", segui)
  }, [])
  if (scelto === "telefono" || scelto === "desktop") return scelto
  return largo < SOTTO_PX ? "telefono" : "desktop"
}

/** A page that keeps its state in the address: its format, the way to move, the address. */
export function usePaginaNellIndirizzo() {
  const formato = useFormato()
  const [indirizzo, setIndirizzo] = useSearchParams()
  return { formato, tel: formato === "telefono", vai: useNavigate(), indirizzo, setIndirizzo }
}

// [T] Scheletro v139: the scale steps the sheet draws, by their pixels
const PASSI: [string, number][] = [
  ["s-3", 8],
  ["s-4", 12],
  ["s-5", 16],
  ["s-6", 24],
  ["s-7", 32],
  ["s-8", 48],
  ["s-9", 64],
  ["z-80", 80],
  ["z-128", 128],
  ["z-160", 160],
  ["z-200", 200],
  ["z-240", 240],
  ["z-280", 280],
  ["z-320", 320],
  ["z-400", 400],
  ["z-480", 480],
  ["z-560", 560],
]
// [T] Scheletro v139: the widths in percent the sheet draws
const CENTO = [25, 40, 50, 60, 80, 100]
// [T] Scheletro v139: grid templates the sheet names, written without spaces
const GRIGLIE: Record<string, string> = {
  "minmax(0,1fr)": "colonne-1",
  "1fr1fr": "colonne-2",
  "1.4fr1fr": "larga",
}

// The nearest of a list to a number, the first one on a tie (the board's `vicino`).
function vicino<T>(lista: T[], n: number, v: (x: T) => number): T {
  return lista.reduce((a, b) => (Math.abs(v(b) - n) < Math.abs(v(a) - n) ? b : a))
}

/** A measure as the sheet reads it: a scale step kept, pixels and percents to the nearest step
 * (Scheletro v139). */
export function passo(m?: string): string | undefined {
  const s = String(m ?? "").trim()
  if (s === "0") return "0" // the sheet's data-pad="0": no padding, not the default
  const scala = /^var\(--(s-\d)\)/.exec(s)
  if (scala) return scala[1]
  const z = /^var\(--z-(\d+)\)$/.exec(s)
  if (z) return vicino(PASSI, Number(z[1]), (x) => x[1])[0]
  const n = parseFloat(s)
  if (s.endsWith("%")) return `p${vicino(CENTO, n, (x) => x)}`
  return s.endsWith("px") ? vicino(PASSI, n, (x) => x[1])[0] : undefined
}

/** Only a growing or a fixed block has a flex of its own on the sheet. */
export const flessa = (f?: string): string | undefined =>
  f === "1" || f === "none" ? f : undefined
/** A grid column as the sheet names it: "span 5" is "span5"; auto is none. */
export const colonna = (c?: string): string | undefined =>
  c && c !== "auto" ? c.replace(/\s+/g, "") : undefined

/** A grid template as the sheet names it: N equal columns, a named one, or a side column. */
export function griglia(g?: string): string | undefined {
  const s = String(g ?? "").replace(/\s+/g, "")
  const uguali = /^repeat\((\d+),minmax\(0,1fr\)\)$/.exec(s)
  if (uguali) return `colonne-${uguali[1]}`
  if (GRIGLIE[s]) return GRIGLIE[s]
  return /^(\d+px|var\(--z-\d+\))minmax\(0,1fr\)$/.test(s) ? "lato" : undefined
}

/** Each weight's share of the whole, as the width a bar of pieces takes (`--barra-parte`). */
export function quote(pesi: number[]): string[] {
  const tutto = pesi.reduce((s, p) => s + p, 0) || 1
  return pesi.map((p) => pc(p, tutto))
}
