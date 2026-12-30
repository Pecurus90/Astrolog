import { useEffect, useState } from "react"

import { MINUTO_MS } from "./tempo"

// now, to the minute
const alMinuto = () => Math.floor(Date.now() / MINUTO_MS) * MINUTO_MS

/** The clock, a minute at a time: a page left open follows it. */
export function useAdesso(): number {
  const [adesso, setAdesso] = useState(alMinuto)
  useEffect(() => {
    const id = setInterval(() => setAdesso(alMinuto()), MINUTO_MS)
    return () => clearInterval(id)
  }, [])
  return adesso
}
