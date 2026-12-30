import { type PointerEvent, type RefObject, useEffect, useRef, useState } from "react"

import { type Corpo, type Faccia, useMappeDeiCorpi } from "./api/solare"
import { type Punto, scalaDiPartenza, zonaFra, zoomEntro } from "./PlannerSolareDati"
import type { PianoSolare } from "./PlannerSolareStato"

// px the commands take over the sky and the ruler with the credit under it: the body between them
const COMANDI = { sopra: 72, sotto: 128 }
// how far from the middle of the box the sky's own middle is, px
const SOTTO = (COMANDI.sopra - COMANDI.sotto) / 2
// a press that moves less than this is a click
const FERMO_PX = 4
// how much a notch of the wheel zooms
const RUOTA = 1.0015

/** Width and height of the sky, px. */
export interface Misure {
  w: number
  h: number
}
/** The disc on the screen: its middle and its radius, px. */
export interface Posto {
  cx: number
  cy: number
  r: number
}

/** The sky's box, its size followed as the window changes. */
export function useMisure() {
  const ref = useRef<HTMLDivElement>(null)
  const [box, setBox] = useState<Misure>({ w: 0, h: 0 })
  useEffect(() => {
    const el = ref.current
    if (!el) return undefined
    const o = new ResizeObserver(([e]) => {
      if (e) setBox({ w: e.contentRect.width, h: e.contentRect.height })
    })
    o.observe(el)
    return () => o.disconnect()
  }, [])
  return { ref, box }
}

/** The sky between the commands over it and under it: its size and its middle. */
export const cieloLibero = (box: Misure) => ({
  libero: { w: box.w, h: box.h - COMANDI.sopra - COMANDI.sotto },
  mezzo: { x: box.w / 2, y: box.h / 2 + SOTTO },
})

/** Where the body and the sensor are drawn, and at how many px per arcsec. */
export function useVista(corpo: Corpo, faccia: Faccia, piano: PianoSolare, box: Misure) {
  const { campo, sguardo } = piano
  const anelli = useMappeDeiCorpi().data?.rings_to ?? 1
  const { libero, mezzo } = cieloLibero(box)
  const parte = scalaDiPartenza(corpo, faccia, campo, libero, anelli)
  const k = parte.k * sguardo.zoom
  const posto: Posto = {
    cx: mezzo.x + sguardo.pan.x,
    cy: mezzo.y + sguardo.pan.y,
    r: (faccia.diameter_arcsec / 2) * k,
  }
  // how many times the field is the body, while its edges are out of sight
  const volte = campo && k * campo.width_arcsec > box.w ? parte.volte : null
  return { k, mezzo, posto, volte }
}
/** What `useVista` gives. */
export type Vista = ReturnType<typeof useVista>

/** The wheel zooms and the page stays still: React's own wheel is passive. */
export function useRotella(
  ref: RefObject<HTMLDivElement | null>,
  corpo: Corpo,
  { sguardo, setSguardo }: PianoSolare,
) {
  const ruota = useRef<(e: WheelEvent) => void>(() => undefined)
  ruota.current = (e) => {
    e.preventDefault()
    setSguardo({ ...sguardo, zoom: zoomEntro(corpo, sguardo.zoom * RUOTA ** -e.deltaY) })
  }
  useEffect(() => {
    const el = ref.current
    const gira = (e: WheelEvent) => ruota.current(e)
    el?.addEventListener("wheel", gira, { passive: false })
    return () => el?.removeEventListener("wheel", gira)
  }, [ref])
}

/** The pointer over the sky: a drag moves it, or draws the zone of the mosaic; a still press is a
 *  click, `onTocco` with its place in arcsec from the middle of the disc. */
export function useTrascina(piano: PianoSolare, { k, posto }: Vista, onTocco: (p: Punto) => void) {
  const presa = useRef<{ x: number; y: number; pan: Punto; mosso: boolean } | null>(null)
  const [trascina, setTrascina] = useState(false)
  const { mosaico, setMosaico, sguardo, setSguardo } = piano
  const disegna = piano.conMosaico && mosaico.aZona
  const dove = (e: PointerEvent<HTMLDivElement>): Punto => {
    const q = e.currentTarget.getBoundingClientRect()
    return { x: (e.clientX - q.left - posto.cx) / k, y: (e.clientY - q.top - posto.cy) / k }
  }
  const lascia = () => {
    presa.current = null
    setTrascina(false)
  }
  return {
    gesto: disegna ? "mira" : trascina ? "trascina" : "presa",
    gesti: {
      onPointerDown: (e: PointerEvent<HTMLDivElement>) => {
        e.currentTarget.setPointerCapture(e.pointerId)
        presa.current = { x: e.clientX, y: e.clientY, pan: sguardo.pan, mosso: false }
      },
      onPointerMove: (e: PointerEvent<HTMLDivElement>) => {
        const q = presa.current
        if (!q) return
        const [dx, dy] = [e.clientX - q.x, e.clientY - q.y]
        if (!q.mosso && Math.hypot(dx, dy) <= FERMO_PX) return
        q.mosso = true
        setTrascina(true)
        const p = dove(e)
        if (disegna)
          setMosaico({
            ...mosaico,
            zona: zonaFra({ x: p.x - dx / k, y: p.y - dy / k }, p, (2 * posto.r) / k),
          })
        else setSguardo({ ...sguardo, pan: { x: q.pan.x + dx, y: q.pan.y + dy } })
      },
      onPointerUp: (e: PointerEvent<HTMLDivElement>) => {
        const fermo = presa.current?.mosso === false
        lascia()
        if (fermo) onTocco(dove(e))
      },
      onPointerCancel: lascia,
    },
  }
}
