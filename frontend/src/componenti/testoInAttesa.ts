import { useEffect, useRef, useState } from "react"

/** A typed text read after a pause: the saved one comes back, unless newer keys still wait. */
export function useTestoInAttesa(
  salvato: string,
  leggi: (testo: string) => void,
  pausaMs = 400,
): { testo: string; cambia: (s: string) => void } {
  const [testo, setTesto] = useState(salvato)
  const tempo = useRef<number | null>(null)
  useEffect(() => {
    if (tempo.current === null) setTesto(salvato)
  }, [salvato])
  const cambia = (s: string) => {
    setTesto(s)
    if (tempo.current !== null) window.clearTimeout(tempo.current)
    tempo.current = window.setTimeout(() => {
      tempo.current = null
      leggi(s)
    }, pausaMs)
  }
  return { testo, cambia }
}
