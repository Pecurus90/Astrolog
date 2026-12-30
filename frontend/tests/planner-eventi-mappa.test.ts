// @vitest-environment jsdom
/**
 * La striscia sulla mappa e il file del calendario (`eventi.md`, passo 45.3): i conti senza schermo.
 * La pagina che li usa e' in `planner-eventi.test.tsx`.
 */
import { describe, expect, it } from "vitest"

import type { Evento, PassaggioDiSatellite } from "../src/api/eventi"
import { calendarioDellEvento } from "../src/PlannerEventiCalendario"
import {
  avvicinato,
  contorno,
  nelMondo,
  sguardoDiPartenza,
  sullaMappa,
  tessereInVista,
  trascinato,
  verso,
} from "../src/PlannerEventiMappaDati"
import { giudizioDellOrologio } from "../src/PlannerEventiOrologio"

const BOX = { w: 900, h: 600 }
const ZOOM = { min: 5, max: 17 }
const SITO = [45.5, 11.5] as const
const S = {
  line_km: 0.8,
  strip_km: 5,
  track: [45, 45.5, 46].map((lat) => ({
    line: [lat, 11.51],
    left: [lat, 11.478],
    right: [lat, 11.542],
  })),
} as unknown as PassaggioDiSatellite

describe("la mappa", () => {
  it("un luogo cade nella tessera che OpenStreetMap gli da'", () => {
    // wiki.openstreetmap.org: by its formula Shibuya at zoom 18 is 232798/103246
    const p = nelMondo([35.6590699, 139.7006793])
    expect([Math.floor(p.x * 2 ** 18), Math.floor(p.y * 2 ** 18)]).toEqual([232798, 103246])
    expect(nelMondo([0, 0])).toEqual({ x: 0.5, y: 0.5 })
  })

  it("si apre sul sito, con la striscia intera", () => {
    const v = sguardoDiPartenza(SITO, S, BOX, ZOOM)
    const qui = sullaMappa(SITO, v, BOX)
    expect(qui.x).toBeCloseTo(450)
    expect(qui.y).toBeCloseTo(300)
    for (const bordo of [11.478, 11.542]) {
      const x = sullaMappa([45.5, bordo], v, BOX).x
      expect(x).toBeGreaterThan(0)
      expect(x).toBeLessThan(BOX.w)
    }
    // a line far away: farther, never past what the map has
    expect(sguardoDiPartenza(SITO, { ...S, line_km: 70 }, BOX, ZOOM).zoom).toBeLessThan(v.zoom)
    expect(sguardoDiPartenza(SITO, { ...S, line_km: 9e4 }, BOX, ZOOM).zoom).toBe(5)
  })

  it("le tessere coprono il riquadro e nessuna sta fuori", () => {
    const tessere = tessereInVista(sguardoDiPartenza(SITO, S, BOX, ZOOM), BOX)
    for (const { a } of tessere) {
      expect(a.x + 256 > 0 && a.x < BOX.w && a.y + 256 > 0 && a.y < BOX.h).toBe(true)
    }
    expect(Math.min(...tessere.map((q) => q.a.x))).toBeLessThanOrEqual(0)
    expect(Math.max(...tessere.map((q) => q.a.x + 256))).toBeGreaterThanOrEqual(BOX.w)
    expect(Math.max(...tessere.map((q) => q.a.y + 256))).toBeGreaterThanOrEqual(BOX.h)
  })

  it("dall'altra parte del 180esimo meridiano le tessere ricominciano", () => {
    const v = { mezzo: nelMondo([0, 179.9]), zoom: 5 }
    const x = new Set(tessereInVista(v, BOX).map((q) => q.x))
    expect(x.has(31)).toBe(true)
    expect(x.has(0)).toBe(true)
    expect(Math.abs(sullaMappa([0, -179.9], v, BOX).x - 450)).toBeLessThan(10)
  })

  it("avvicinare tiene fermo il punto sotto il puntatore", () => {
    const v = sguardoDiPartenza(SITO, S, BOX, ZOOM)
    const luogo = [45.52, 11.54] as const
    const p = sullaMappa(luogo, v, BOX)
    const dopo = avvicinato(v, 1, ZOOM, { x: p.x - 450, y: p.y - 300 })
    expect(dopo.zoom).toBe(v.zoom + 1)
    expect(sullaMappa(luogo, dopo, BOX).x).toBeCloseTo(p.x)
    expect(sullaMappa(luogo, dopo, BOX).y).toBeCloseTo(p.y)
    expect(avvicinato(v, 99, ZOOM).zoom).toBe(17)
    expect(avvicinato(v, -99, ZOOM).zoom).toBe(5)
  })

  it("trascinare porta la mappa col puntatore", () => {
    const v = sguardoDiPartenza(SITO, S, BOX, ZOOM)
    const p = sullaMappa(SITO, trascinato(v, 40, -25), BOX)
    expect(p.x).toBeCloseTo(490)
    expect(p.y).toBeCloseTo(275)
  })

  it("la striscia e' una forma chiusa e la freccia va dove va il satellite", () => {
    const v = sguardoDiPartenza(SITO, S, BOX, ZOOM)
    const d = contorno(S, v, BOX)
    expect(d.match(/[ML]/gu)).toHaveLength(6)
    expect(d.endsWith("Z")).toBe(true)
    // northward: up on the map
    expect(verso(S, v, BOX).giro).toBeCloseTo(-90)
  })
})

describe("il calendario", () => {
  const evento = {
    id: "satellite-iss-moon-20270101T0407",
    type: "satellite",
    at: "2027-01-01T05:07:58.300+01:00",
    starts_at: "2027-01-01T05:07:57.612+01:00",
    ends_at: "2027-01-01T05:07:59.012+01:00",
    body: "moon",
    moments: [],
    shadows: [],
    satellite: { name: "iss", inside: true, duration_s: 1.4 },
  } as unknown as Evento
  const righe = (sito: string) =>
    calendarioDellEvento(evento, sito, Date.parse("2026-12-30T00:00:00Z")).split("\r\n")

  it("un transito dura almeno un minuto, in ora UTC", () => {
    const r = righe("Colle")
    expect(r).toContain("DTSTART:20270101T040757Z")
    expect(r).toContain("DTEND:20270101T040857Z")
    expect(r).toContain("DTSTAMP:20261230T000000Z")
    expect(r).toContain("SUMMARY:ISS sulla Luna")
    expect(r).toContain("DESCRIPTION:alle 05:07:58 \u00b7 durata 1\\,4 s")
    expect(r).toContain("UID:satellite-iss-moon-20270101T0407@astrolog")
    expect(r.at(-1)).toBe("")
  })

  it("la descrizione non ripete l'ora che il tipo dice gia'", () => {
    const ombra = {
      ...evento,
      type: "shadow",
      satellite: null,
      shadows: [{ moon: "io" }],
      moments: [
        { key: "shadow_enters", at: "2027-01-02T04:04:00.000+01:00", altitude_deg: 50 },
        { key: "shadow_leaves", at: "2027-01-02T06:21:00.000+01:00", altitude_deg: 40 },
      ],
    } as unknown as Evento
    expect(calendarioDellEvento(ombra, "Colle", 0)).toContain(
      "DESCRIPTION:dalle 04:04 alle 06:21\r\n",
    )
  })

  it("virgole, punti e virgola e barre di un nome non rompono il file", () => {
    expect(righe("Colle, nord; a\\b")).toContain("LOCATION:Colle\\, nord\\; a\\\\b")
  })

  it("nessuna riga oltre 75 ottetti, e unendole il testo torna", () => {
    const nome = "Osservatorio dell'Altopiano \u00e8 \u00f9 ".repeat(6).trim()
    const file = calendarioDellEvento(evento, nome, 0)
    const lunghe = file.split("\r\n").map((r) => new TextEncoder().encode(r).length)
    expect(Math.max(...lunghe)).toBeLessThanOrEqual(75)
    expect(file.replaceAll("\r\n ", "")).toContain(`LOCATION:${nome}`)
  })
})

describe("l'orologio", () => {
  it.each([
    [0.02, "esatto", "buona"],
    [0.3, "indietro di 0,3 s", "buona"],
    [-0.3, "avanti di 0,3 s", "buona"],
    [1.37, "indietro di 1,4 s: sincronizzalo", "incerta"],
    [-2, "avanti di 2,0 s: sincronizzalo", "incerta"],
  ])("%s s: %s", (scarto, testo, esito) => {
    expect(giudizioDellOrologio(scarto)).toMatchObject({ testo, esito })
  })
})
