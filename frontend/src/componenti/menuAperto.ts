import { useEffect, useRef, useState } from "react"

/** A small menu's open state: a press outside its element or Esc closes it. */
export function useMenuAperto<E extends HTMLElement>() {
  const [aperto, setAperto] = useState(false)
  const qui = useRef<E>(null)
  useEffect(() => {
    if (!aperto) return
    const fuori = (ev: MouseEvent) => {
      if (!qui.current?.contains(ev.target as Node)) setAperto(false)
    }
    const esc = (ev: KeyboardEvent) => {
      if (ev.key === "Escape") setAperto(false)
    }
    document.addEventListener("mousedown", fuori)
    document.addEventListener("keydown", esc)
    return () => {
      document.removeEventListener("mousedown", fuori)
      document.removeEventListener("keydown", esc)
    }
  }, [aperto])
  return { aperto, setAperto, qui }
}
