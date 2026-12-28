// @vitest-environment jsdom
/**
 * Planner › Inquadratura sul cielo fotografato (carta.md, tavola v139): la cornice di Aladin e' finta,
 * si legge cosa le chiede la pagina e si risponde al suo posto. Lo schema finche' l'immagine non c'e',
 * i gesti che spostano il centro, le mappe e la loro copertura, il centro che finisce nel progetto.
 */
import { fireEvent, screen, waitFor } from "@testing-library/react"
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"

import type { PlannerObject } from "../src/api/planner"
import { pulisci, scritture } from "./banco"
import {
  apri,
  arriva,
  ASPETTO,
  centro,
  chieste,
  cielo,
  DSS2,
  pronti,
  risponde,
  ultima,
} from "./banco-cielo"
import { oggetto } from "./banco-planner"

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

beforeEach(pronti)
afterEach(pulisci)

const opaca = () =>
  screen.getByTitle("Il cielo fotografato").style.getPropertyValue("--opacita") === "1"

describe("l'immagine arriva", () => {
  it("niente si chiede finche' Aladin non e' pronto; poi la mappa e la vista del campo", async () => {
    await apri()
    expect(chieste).toEqual([])
    risponde({ tipo: "pronta" })
    expect(ultima("mappa")).toEqual({
      tipo: "mappa",
      url: DSS2,
      formato: "jpeg",
      aspetto: null,
    })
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

describe("la dissolvenza verso DSS2", () => {
  const cursore = () => screen.queryByRole("slider", { name: /^Dissolvenza fra DSS2 e / })
  const HA = "/api/v1/sky/hips/ha"
  const apriSu = async (k: string) => {
    localStorage.setItem("astrolog.cielo.mappa", k)
    await apri()
    risponde({ tipo: "pronta" })
  }

  it("le polveri arrivano come misure, con come disegnarle", async () => {
    await apriSu("dust")
    expect(ultima("mappa")).toMatchObject({ formato: "fits", aspetto: ASPETTO })
    risponde({ tipo: "arrivata", url: "/api/v1/sky/hips/dust" })
    expect(screen.getByRole("slider", { name: "Dissolvenza fra DSS2 e Polveri" })).toBeDefined()
  })

  it("si parte dalla mappa intera e DSS2 non si chiede; muovendo il cursore le sta sopra", async () => {
    await apriSu("ha")
    expect(cursore()).toBeNull()
    risponde({ tipo: "arrivata", url: HA })
    const c = cursore() as HTMLInputElement
    expect(c.value).toBe("100")
    expect(ultima("velo")).toMatchObject({ mappa: null })
    expect(screen.queryByText(/Autore di dss2/)).toBeNull()
    const mappe = chieste.filter((d) => d.tipo === "mappa").length
    fireEvent.change(c, { target: { value: "75" } })
    expect(ultima("velo")).toMatchObject({ mappa: { url: DSS2, formato: "jpeg" }, quanto: 0.25 })
    expect(c.getAttribute("aria-valuetext")).toBe("75%")
    expect(screen.getByText(/Autore di ha \u{00b7} Autore di dss2/u)).toBeDefined()
    expect(chieste.filter((d) => d.tipo === "mappa")).toHaveLength(mappe)
    fireEvent.change(c, { target: { value: "100" } })
    expect(ultima("velo")).toMatchObject({ mappa: null })
  })

  it("con DSS2, o dove la mappa non arriva, non c'e' niente da sfumare", async () => {
    await apriSu("ha_south")
    risponde({ tipo: "arrivata", url: DSS2 })
    expect(cursore()).toBeNull()
    expect(ultima("velo")).toMatchObject({ mappa: null })
  })

  it("tornando a DSS2 il velo si toglie; sulla mappa dopo vale la stessa misura", async () => {
    await apriSu("ha")
    risponde({ tipo: "arrivata", url: HA })
    fireEvent.change(cursore() as HTMLInputElement, { target: { value: "40" } })
    const scelta = screen.getByRole("combobox", { name: "Immagine di Aladin" })
    fireEvent.change(scelta, { target: { value: "dss2" } })
    expect(ultima("velo")).toMatchObject({ mappa: null })
    fireEvent.change(scelta, { target: { value: "dust" } })
    // not before the map under it: Aladin would take it for the map
    expect(ultima("velo")).toMatchObject({ mappa: null })
    risponde({ tipo: "arrivata", url: "/api/v1/sky/hips/dust" })
    expect(ultima("velo")).toMatchObject({ mappa: { url: DSS2 }, quanto: 0.6 })
  })

  it("il cielo spostato non fa ricominciare la mappa", async () => {
    await apriSu("ha")
    const mappe = chieste.filter((d) => d.tipo === "mappa").length
    fireEvent.keyDown(cielo(), { key: "ArrowUp" })
    arriva(10.68, 42)
    await waitFor(() => expect(ultima("vista")).toMatchObject({ dec: 42 }))
    expect(chieste.filter((d) => d.tipo === "mappa")).toHaveLength(mappe)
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
