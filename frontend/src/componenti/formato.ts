import { useEffect, useState } from "react"
import { useSearchParams } from "react-router"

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
