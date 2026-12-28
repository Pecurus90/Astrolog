/**
 * Il banco dell'Inquadratura sul cielo fotografato: la cornice di Aladin e' finta, si legge cosa le
 * chiede la pagina (`chieste`) e si risponde al suo posto.
 */
import { QueryClientProvider } from "@tanstack/react-query"
import { act, render, screen } from "@testing-library/react"
import { MemoryRouter } from "react-router"
import { vi } from "vitest"

import type { PlannerObject } from "../src/api/planner"
import type { Domanda, Posto, Risposta, Segno } from "../src/cielo/messaggi"
import { nuoviDati } from "../src/dati"
import { type Voce, rispondi } from "./banco"
import { CAMPO, RIG, crea, oggetto } from "./banco-planner"

const mappa = (key: string, covered = true) => ({
  key,
  url: `/api/v1/sky/hips/${key}`,
  format: "jpeg",
  covered,
  credit: `Autore di ${key}`,
  look: null,
})
export const ASPETTO = { low: 0, high: 6000, stretch: "log" }
const MAPPE = [
  mappa("dss2"),
  mappa("ha"),
  mappa("ha_south", false),
  mappa("panstarrs", false),
  { ...mappa("dust"), format: "fits", look: ASPETTO },
]
export const DSS2 = "/api/v1/sky/hips/dss2"

/** What the page asked the frame, in order. */
export const chieste: Domanda[] = []
let risposti = 0
/** Where the frame says the objects are: a test puts here the ones it draws. */
export const segni: Record<string, Segno> = {}

/** The sky's size, px: a test widens it before opening the page. */
export const schermo = { width: 800, height: 600 }

/** An empty browser, a sky of 800 x 600 px, nothing asked. */
export function pronti() {
  Object.assign(schermo, { width: 800, height: 600 })
  localStorage.clear()
  chieste.length = 0
  risposti = 0
  for (const k of Object.keys(segni)) delete segni[k]
  vi.stubGlobal(
    "ResizeObserver",
    class {
      constructor(private cb: ResizeObserverCallback) {}
      observe() {
        const voce = { contentRect: schermo } as ResizeObserverEntry
        this.cb([voce], this as unknown as ResizeObserver)
      }
      disconnect() {}
    },
  )
}

export async function apri(
  o: PlannerObject = oggetto(),
  risposte: Record<string, Voce> = {},
  altro: { onTorna?: () => void; onInquadra?: (key: string, uso: unknown) => void } = {},
) {
  rispondi({
    // first come first served, by a piece of the address: the narrower ones in front
    ...risposte,
    "/api/v1/gear": { stato: 200, corpo: { rigs: [RIG] } },
    "POST /api/v1/planner/object/m-31/frame": { stato: 200, corpo: CAMPO },
    "POST /api/v1/planner/object/m-31/create": { stato: 200, corpo: crea() },
    "/api/v1/planner/sensors": { stato: 200, corpo: { groups: [] } },
    "/api/v1/sky/maps": { stato: 200, corpo: { maps: MAPPE } },
    "/api/v1/sky/objects": {
      stato: 200,
      corpo: { state: "ready", archive_empty: false, objects: [] },
    },
    ...risposte,
  })
  vi.resetModules()
  const { PlannerInquadra } = await import("../src/PlannerInquadra")
  render(
    <QueryClientProvider client={nuoviDati({ retry: false })}>
      <MemoryRouter>
        <PlannerInquadra
          oggetto={o}
          setupIniziale={null}
          notte={undefined}
          sito="Casa"
          oreMese={3}
          onTorna={() => {}}
          {...altro}
        />
      </MemoryRouter>
    </QueryClientProvider>,
  )
  const cornice = await screen.findByTitle<HTMLIFrameElement>("Il cielo fotografato")
  const finestra = cornice.contentWindow as Window
  vi.spyOn(finestra, "postMessage").mockImplementation((d: unknown) => {
    chieste.push(d as Domanda)
  })
  await screen.findByRole("combobox", { name: "Immagine di Aladin" })
  await screen.findByRole("region", { name: "Pose" })
  return cornice
}

/** Aladin's answer, from its own window unless said. */
export function risponde(r: Risposta, da: { source?: Window | null; origin?: string } = {}) {
  const cornice = screen.getByTitle<HTMLIFrameElement>("Il cielo fotografato")
  if (r.tipo === "centro") risposti += 1
  act(() => {
    window.dispatchEvent(
      new MessageEvent("message", {
        data: r,
        source: da.source === undefined ? cornice.contentWindow : da.source,
        origin: da.origin ?? window.location.origin,
      }),
    )
  })
}

export const centro = (ra: number, dec: number): Risposta => ({
  tipo: "centro",
  centro: { ra, dec } satisfies Posto,
  oggetto: { x: 40, y: -20 },
  segni: { ...segni },
})
/** Aladin answers every question still waiting for a centre, all with this one. */
export function arriva(ra: number, dec: number) {
  const senza: Domanda["tipo"][] = ["mappa", "tocco", "velo"]
  const attese = () => chieste.filter((d) => !senza.includes(d.tipo)).length - risposti
  while (attese() > 0) risponde(centro(ra, dec))
}
export const ultima = (tipo: Domanda["tipo"]) => chieste.filter((d) => d.tipo === tipo).at(-1)
export const cielo = () => screen.getByRole("application")
