// @vitest-environment jsdom
/**
 * Planner › Inquadratura sul cielo fotografato (carta.md, tavola v139): la cornice di Aladin e' finta,
 * si legge cosa le chiede la pagina e si risponde al suo posto. Lo schema finche' l'immagine non c'e',
 * i gesti che spostano il centro, le mappe e la loro copertura, il centro che finisce nel progetto.
 */
import { QueryClientProvider } from "@tanstack/react-query"
import { act, fireEvent, render, screen, waitFor } from "@testing-library/react"
import { MemoryRouter } from "react-router"
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"

import type { PlannerObject } from "../src/api/planner"
import type { Domanda, Risposta } from "../src/cielo/messaggi"
import { nuoviDati } from "../src/dati"
import { type Voce, pulisci, rispondi, scritture } from "./banco"
import { CAMPO, RIG, crea, oggetto } from "./banco-planner"

const mappa = (key: string, covered = true) => ({
  key,
  url: `/api/v1/sky/hips/${key}`,
  format: "jpeg",
  covered,
  credit: `Autore di ${key}`,
})
const MAPPE = [mappa("dss2"), mappa("ha"), mappa("ha_south", false), mappa("panstarrs", false)]
const TROVATO = {
  rig_id: 3,
  rig_key: "rifrattore",
  rig_title: "Rifrattore",
  frames: 120,
  nights: 4,
  done_s: 7200,
  last_night: "2026-10-01",
  filters: [],
  framing: { ra_deg: 10.7, dec_deg: 41.3, rotation_deg: 0, cols: 1, rows: 1, overlap_pct: 20 },
}

let chieste: Domanda[] = []
let risposti = 0

beforeEach(() => {
  localStorage.clear()
  chieste = []
  risposti = 0
  vi.stubGlobal(
    "ResizeObserver",
    class {
      constructor(private cb: ResizeObserverCallback) {}
      observe() {
        const voce = { contentRect: { width: 800, height: 600 } } as ResizeObserverEntry
        this.cb([voce], this as unknown as ResizeObserver)
      }
      disconnect() {}
    },
  )
})
afterEach(pulisci)

async function apri(o: PlannerObject = oggetto(), risposte: Record<string, Voce> = {}) {
  rispondi({
    "/api/v1/gear": { stato: 200, corpo: { rigs: [RIG] } },
    "POST /api/v1/planner/object/m-31/frame": { stato: 200, corpo: CAMPO },
    "POST /api/v1/planner/object/m-31/create": { stato: 200, corpo: crea() },
    "/api/v1/planner/sensors": { stato: 200, corpo: { groups: [] } },
    "/api/v1/sky/maps": { stato: 200, corpo: { maps: MAPPE } },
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
function risponde(r: Risposta, da: { source?: Window | null; origin?: string } = {}) {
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

const centro = (ra: number, dec: number): Risposta => ({
  tipo: "centro",
  centro: { ra, dec },
  oggetto: { x: 40, y: -20 },
})
/** Aladin answers every view and push still waiting, all with this centre. */
function arriva(ra: number, dec: number) {
  const attese = () => chieste.filter((d) => d.tipo !== "mappa").length - risposti
  while (attese() > 0) risponde(centro(ra, dec))
}
const ultima = (tipo: Domanda["tipo"]) => chieste.filter((d) => d.tipo === tipo).at(-1)
const cielo = () => screen.getByRole("application")
const opaca = () =>
  screen.getByTitle("Il cielo fotografato").style.getPropertyValue("--opacita") === "1"
const DSS2 = "/api/v1/sky/hips/dss2"

describe("l'immagine arriva", () => {
  it("niente si chiede finche' Aladin non e' pronto; poi la mappa e la vista del campo", async () => {
    await apri()
    expect(chieste).toEqual([])
    risponde({ tipo: "pronta" })
    expect(ultima("mappa")).toEqual({ tipo: "mappa", url: DSS2, formato: "jpeg" })
    const v = ultima("vista")
    expect(v).toMatchObject({ ra: 10.68, dec: 41.27, oggetto: { ra: 10.68, dec: 41.27 } })
    expect((v as { fov: number }).fov).toBeGreaterThan(0)
  })

  it("lo schema resta finche' non c'e' la prima tessera, poi immagine, anello e credito", async () => {
    await apri()
    risponde({ tipo: "pronta" })
    expect(screen.getByText("Carico l'immagine di Aladin\u{2026}")).toBeDefined()
    expect(opaca()).toBe(false)
    risponde(centro(10.68, 41.27))
    risponde({ tipo: "arrivata", url: DSS2 })
    expect(opaca()).toBe(true)
    expect(screen.queryByRole("note", { name: "Schema" })).toBeNull()
    expect(screen.getByRole("link", { name: /Aladin Sky Atlas/ }).getAttribute("href")).toBe(
      "https://aladin.cds.unistra.fr/",
    )
    expect(screen.getByText(/Autore di dss2/)).toBeDefined()
    const anello = cielo().querySelector<HTMLElement>(".al-plan__tondo-10")
    expect(anello?.style.getPropertyValue("--plan-left")).toBe("40px")
  })

  it("Aladin tace: lo schema lo dice, «Riprova l'immagine» richiede la mappa", async () => {
    await apri()
    risponde({ tipo: "pronta" })
    risponde({ tipo: "muta", url: DSS2 })
    expect(screen.getByText("Aladin non risponde: resta lo schema")).toBeDefined()
    const prima = chieste.filter((d) => d.tipo === "mappa").length
    fireEvent.click(screen.getByRole("button", { name: "Riprova l'immagine" }))
    expect(chieste.filter((d) => d.tipo === "mappa")).toHaveLength(prima + 1)
    expect(screen.getByText("Carico l'immagine di Aladin\u{2026}")).toBeDefined()
  })

  it("senza immagine l'anello sta in mezzo all'ellisse, poi dove il cielo si e' spostato", async () => {
    await apri()
    const x = () =>
      cielo()
        .querySelector<HTMLElement>(".al-plan__tondo-10")
        ?.style.getPropertyValue("--plan-left")
    await waitFor(() => expect(x()).toBe("0px"))
    risponde({ tipo: "pronta" })
    risponde({ tipo: "muta", url: DSS2 })
    risponde(centro(10.68, 41.27))
    expect(x()).toBe("40px")
  })

  it("un browser senza WebGL: lo schema, e nessuna mappa da scegliere", async () => {
    localStorage.setItem("astrolog.cielo.mappa", "ha_south")
    await apri()
    risponde({ tipo: "senza" })
    expect(screen.queryByText(/copre solo/)).toBeNull()
    expect(screen.getByText(/Questo browser non disegna la carta/)).toBeDefined()
    expect(screen.queryByRole("combobox", { name: "Immagine di Aladin" })).toBeNull()
    expect(screen.queryByRole("button", { name: "Riprova l'immagine" })).toBeNull()
  })

  it("chi non e' la cornice non viene ascoltato", async () => {
    await apri()
    risponde({ tipo: "pronta" }, { source: window })
    risponde({ tipo: "pronta" }, { origin: "https://altrove.example" })
    expect(chieste).toEqual([])
  })
})

describe("le mappe", () => {
  const scegli = (k: string) =>
    fireEvent.change(screen.getByRole("combobox", { name: "Immagine di Aladin" }), {
      target: { value: k },
    })

  it("la scelta si chiede ad Aladin e il browser la ricorda", async () => {
    await apri()
    risponde({ tipo: "pronta" })
    scegli("ha")
    expect(ultima("mappa")).toMatchObject({ url: "/api/v1/sky/hips/ha" })
    expect(localStorage.getItem("astrolog.cielo.mappa")).toBe("ha")
  })

  it.each([
    ["ha_south", /H\u{03b1} sud copre solo il cielo del sud: resta DSS2/u],
    ["panstarrs", /PanSTARRS colore copre solo il cielo sopra \u{2212}30\u{00b0}: resta DSS2/u],
  ])("%s non copre il posto: resta DSS2, e lo dice", async (k, frase) => {
    localStorage.setItem("astrolog.cielo.mappa", k)
    await apri()
    risponde({ tipo: "pronta" })
    expect(ultima("mappa")).toMatchObject({ url: DSS2 })
    risponde({ tipo: "muta", url: DSS2 })
    expect(screen.getByText(frase)).toBeDefined()
    expect(screen.queryByRole("link", { name: /Aladin Sky Atlas/ })).toBeNull()
    fireEvent.click(screen.getByRole("button", { name: "Riprova l'immagine" }))
    risponde({ tipo: "arrivata", url: DSS2 })
    expect(screen.getByText(frase)).toBeDefined()
    expect(screen.getByRole("link", { name: /Aladin Sky Atlas/ })).toBeDefined()
  })
})

describe("il centro si sposta", () => {
  const trascina = (fino: [number, number]) => {
    cielo().setPointerCapture = vi.fn()
    fireEvent.pointerDown(cielo(), { button: 0, pointerId: 1, clientX: 100, clientY: 100 })
    fireEvent.pointerMove(cielo(), { pointerId: 1, clientX: fino[0], clientY: fino[1] })
  }
  const lascia = () => fireEvent.pointerUp(cielo(), { pointerId: 1 })
  const chiesteAlCampo = () =>
    scritture()
      .filter((x) => x.url.endsWith("/frame"))
      .map((x) => x.corpo as { ra_deg: number | null })

  it("trascinando il cielo segue, la pillola dice il centro vivo, al rilascio lo prende il campo", async () => {
    await apri()
    risponde({ tipo: "pronta" })
    trascina([130, 90])
    expect(ultima("sposta")).toEqual({ tipo: "sposta", dx: 30, dy: -10 })
    arriva(15, 40)
    expect(screen.getByText(/^01h 00m 00s/)).toBeDefined()
    expect(chiesteAlCampo().at(-1)?.ra_deg).toBeNull()
    lascia()
    arriva(15, 40)
    await waitFor(() => expect(chiesteAlCampo().at(-1)).toMatchObject({ ra_deg: 15, dec_deg: 40 }))
    fireEvent.click(screen.getByRole("button", { name: "Rimetti al centro" }))
    await waitFor(() => expect(chiesteAlCampo().at(-1)).toMatchObject({ ra_deg: 10.68 }))
    expect(screen.queryByRole("button", { name: "Rimetti al centro" })).toBeNull()
  })

  it("il rilascio aspetta l'ultima risposta: quelle ancora in viaggio non si perdono", async () => {
    await apri()
    risponde({ tipo: "pronta" })
    arriva(10.68, 41.27)
    trascina([130, 100])
    fireEvent.pointerMove(cielo(), { pointerId: 1, clientX: 160, clientY: 100 })
    lascia()
    risponde(centro(14, 40))
    expect(screen.getByText(/^00h 56m 00s/)).toBeDefined()
    risponde(centro(15, 40))
    expect(screen.queryByRole("button", { name: "Rimetti al centro" })).toBeNull()
    risponde(centro(15, 40))
    expect(screen.getByRole("button", { name: "Rimetti al centro" })).toBeDefined()
    expect(screen.getByText(/^01h 00m 00s/)).toBeDefined()
    expect(ultima("vista")).toMatchObject({ ra: 15, dec: 40 })
    await waitFor(() => expect(chiesteAlCampo().at(-1)).toMatchObject({ ra_deg: 15, dec_deg: 40 }))
    expect(chiesteAlCampo().some((x) => x.ra_deg === 14)).toBe(false)
  })

  it("due frecce di fila: vale il centro della seconda", async () => {
    await apri()
    risponde({ tipo: "pronta" })
    arriva(10.68, 41.27)
    fireEvent.keyDown(cielo(), { key: "ArrowLeft" })
    fireEvent.keyDown(cielo(), { key: "ArrowLeft" })
    risponde(centro(12, 41))
    risponde(centro(13, 41))
    await waitFor(() => expect(chiesteAlCampo().at(-1)).toMatchObject({ ra_deg: 13 }))
  })

  it("un pulsante sul cielo tiene il suo clic: il cielo non prende il puntatore", async () => {
    await apri()
    risponde({ tipo: "pronta" })
    const presa = vi.fn()
    cielo().setPointerCapture = presa
    const maniglia = screen.getByRole("button", { name: "Ruota il campo: trascina in tondo" })
    maniglia.setPointerCapture = vi.fn()
    fireEvent.pointerDown(maniglia, { button: 0, pointerId: 1, clientX: 0, clientY: 0 })
    fireEvent.pointerDown(cielo(), { button: 2, pointerId: 2, clientX: 0, clientY: 0 })
    expect(presa).not.toHaveBeenCalled()
    trascina([150, 100])
    lascia()
    arriva(15, 40)
    fireEvent.keyDown(cielo(), { key: "ArrowLeft" })
    arriva(15, 40)
    const rimetti = await screen.findByRole("button", { name: "Rimetti al centro" })
    presa.mockClear()
    cielo().setPointerCapture = presa
    fireEvent.pointerDown(rimetti, { button: 0, pointerId: 1, clientX: 0, clientY: 0 })
    expect(presa).not.toHaveBeenCalled()
  })

  it("un tocco non e' un trascinamento", async () => {
    await apri()
    risponde({ tipo: "pronta" })
    trascina([101, 101])
    lascia()
    expect(ultima("sposta")).toBeUndefined()
    expect(screen.queryByRole("button", { name: "Rimetti al centro" })).toBeNull()
  })

  it("prima che Aladin sia pronto non si sposta niente", async () => {
    await apri()
    trascina([200, 200])
    fireEvent.keyDown(cielo(), { key: "ArrowLeft" })
    expect(chieste).toEqual([])
  })

  it.each([
    ["ArrowLeft", false, 24, 0],
    ["ArrowRight", false, -24, 0],
    ["ArrowUp", true, 0, 120],
    ["ArrowDown", false, 0, -24],
  ])("%s sposta il cielo, piu' lungo con Maiuscolo", async (key, shiftKey, dx, dy) => {
    await apri()
    risponde({ tipo: "pronta" })
    fireEvent.keyDown(cielo(), { key, shiftKey })
    const s = ultima("sposta") as { dx: number; dy: number }
    expect(s.dx).toBeCloseTo(dx)
    expect(s.dy).toBeCloseTo(dy)
    arriva(12, 41)
    await waitFor(() => expect(chiesteAlCampo().at(-1)).toMatchObject({ ra_deg: 12, dec_deg: 41 }))
  })

  it("spostata dai frame: lo dice, e «Torna ai frame» la rimette", async () => {
    await apri(oggetto({ found: [TROVATO] } as unknown as Partial<PlannerObject>))
    risponde({ tipo: "pronta" })
    expect(screen.getByText("Inquadratura dai tuoi frame")).toBeDefined()
    fireEvent.keyDown(cielo(), { key: "ArrowLeft" })
    arriva(12, 41)
    expect(await screen.findByText("Spostata dai tuoi frame")).toBeDefined()
    expect(screen.getByText("centro")).toBeDefined()
    fireEvent.click(screen.getByRole("button", { name: "Torna ai frame" }))
    expect(await screen.findByText("Inquadratura dai tuoi frame")).toBeDefined()
  })

  it("il centro scelto finisce nel progetto salvato", async () => {
    await apri(oggetto(), { "POST /api/v1/projects": { stato: 201, corpo: { id: 9 } } })
    risponde({ tipo: "pronta" })
    fireEvent.keyDown(cielo(), { key: "ArrowLeft" })
    arriva(12, 41)
    fireEvent.click(await screen.findByRole("button", { name: "Salva il progetto" }))
    await waitFor(() => expect(scritture().some((x) => x.url.endsWith("/projects"))).toBe(true))
    expect(scritture().find((x) => x.url.endsWith("/projects"))?.corpo).toMatchObject({
      framing: { ra_deg: 12, dec_deg: 41 },
    })
  })
})

describe("lo zoom con la rotella", () => {
  it("avanti stringe il campo visto, indietro lo allarga", async () => {
    await apri()
    risponde({ tipo: "pronta" })
    const fov = () => (ultima("vista") as { fov: number }).fov
    const prima = fov()
    fireEvent.wheel(cielo(), { deltaY: -400 })
    const vicino = fov()
    expect(vicino).toBeLessThan(prima)
    fireEvent.wheel(cielo(), { deltaY: 400 })
    expect(fov()).toBeCloseTo(prima, 3)
  })
})
