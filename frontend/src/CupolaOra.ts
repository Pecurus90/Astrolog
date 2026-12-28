import { useEffect, useState } from "react"

import type { TonightOut as Stanotte } from "./api/tipi"
import { fra, type Notte } from "./cupola/conti"
import { PASSO_DEL_PERCORSO, type PassoDelPercorso, type Sulla } from "./cupola/segni"
import { oraNelFuso } from "./i18n"
import { MINUTO_MS as MINUTO } from "./PianoDellaNotteDati"

// [T] Planner v139 `gira`: two minutes of sky every fiftieth of a second
const PASSO = 2 * MINUTO
// ms between two of those steps
const OGNI_MS = 50
// [T] Planner v139 `tasti`: the bar's arrows
const FRECCIA = 5 * MINUTO
// the bar's pages: an hour
const PAGINA = 60 * MINUTO

/** The bar's ends: the night's chart, sunset to sunrise, inside the sky known. */
function capi(stanotte: Stanotte | undefined, notte: Notte | null) {
  const c = stanotte?.chart
  if (!c || !notte) return null
  const da = Math.max(notte.da, Date.parse(c.starts_at))
  const a = Math.min(notte.a, Date.parse(c.ends_at))
  return a > da ? { da, a, buio: c.dark_from ? Date.parse(c.dark_from) : da } : null
}

/** The clock, a minute at a time: a page left open follows it. */
function useAdesso(): number {
  const [adesso, setAdesso] = useState(alMinuto)
  useEffect(() => {
    const id = setInterval(() => setAdesso(alMinuto()), MINUTO)
    return () => clearInterval(id)
  }, [])
  return adesso
}
// now, to the minute
const alMinuto = () => Math.floor(Date.now() / MINUTO) * MINUTO

// ms each key of the bar moves it
const TASTI: Readonly<Record<string, number>> = {
  ArrowLeft: -FRECCIA,
  ArrowDown: -FRECCIA,
  ArrowRight: FRECCIA,
  ArrowUp: FRECCIA,
  PageDown: -PAGINA,
  PageUp: PAGINA,
  Home: -Infinity,
  End: Infinity,
}

/**
 * The instant the sky is shown at: now while it is night, else the start of the dark; then where the
 * bar, the hours and the running night bring it. Null until tonight's sky is here.
 */
export function useOra(stanotte: Stanotte | undefined, notte: Notte | null) {
  const [scelta, setScelta] = useState<number | null>(null)
  const [gira, setGira] = useState(false)
  const adesso = useAdesso()
  const c = capi(stanotte, notte)
  const fine = c?.a ?? 0
  const nellaNotte = (x: number) => (c ? fra(x, c.da, c.a) : x)

  useEffect(() => {
    if (!gira) return undefined
    const id = setInterval(
      () => setScelta((t) => (t === null ? t : Math.min(fine, t + PASSO))),
      OGNI_MS,
    )
    return () => clearInterval(id)
  }, [gira, fine])
  const arrivata = scelta === fine
  useEffect(() => {
    if (arrivata) setGira(false)
  }, [arrivata])

  if (!c) return null
  const eNotte = nellaNotte(adesso) === adesso
  const t = nellaNotte(scelta ?? (eNotte ? adesso : c.buio))
  const metti = (x: number) => {
    setGira(false)
    setScelta(nellaNotte(Math.round(x / MINUTO) * MINUTO))
  }
  return {
    t,
    da: c.da,
    a: c.a,
    gira,
    metti,
    /** Runs the night, from its start when it is over; or stops it. */
    scorri: () => {
      setScelta(t >= c.a ? c.da : t)
      setGira(!gira)
    },
    /** Back to now, and with it from there on; null by day. */
    adesso: eNotte
      ? () => {
          setGira(false)
          setScelta(null)
        }
      : null,
    /** The key's move, or false: not one of the bar's. */
    tasto: (k: string): boolean => {
      const di = TASTI[k]
      if (di !== undefined) metti(nellaNotte(t + di))
      return di !== undefined
    },
  }
}

/** The bar's hour, as the page holds it. */
export type Ora = NonNullable<ReturnType<typeof useOra>>

/** Where the object chosen goes through the bar's night, with its whole hours at the site. */
export function percorsoDi(
  o: Pick<Sulla, "ra" | "dec">,
  notte: Notte,
  { da, a }: Pick<Ora, "da" | "a">,
  zona: string,
): PassoDelPercorso[] {
  const passi: PassoDelPercorso[] = []
  for (
    let t = Math.ceil(da / PASSO_DEL_PERCORSO) * PASSO_DEL_PERCORSO;
    t <= a;
    t += PASSO_DEL_PERCORSO
  ) {
    const p = notte.altAz(o.ra, o.dec, t)
    const ora = oraNelFuso(t, zona)
    passi.push({
      ...p,
      t,
      libero: notte.libero(p),
      ora: ora.endsWith(":00") ? ora.slice(0, 2) : null,
    })
  }
  return passi
}
