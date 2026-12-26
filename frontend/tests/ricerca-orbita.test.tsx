// @vitest-environment jsdom
/**
 * La **Ricerca**, l'orbita nella finestra di un asteroide o di una cometa (tavola `Ricerca` del 24/12,
 * contratto `ricerca-registro.md`, passo 44.6.1.7): il Sistema solare dall'alto, un mese alla volta.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import type { OggettoMisurato, OrbitaDellOggetto, OrbitaVista } from "../src/api/registro"
import { datiDellOrbita } from "../src/RicercaOrbitaDati"
import { type Voce, chiamate, disegna, pulisci, violazioni } from "./banco"
import { PIANO, rispondiPiano } from "./piano-banco"

afterEach(pulisci)

const REGISTRO = "/api/v1/research/register"
const ORBITA = `${REGISTRO}/objects/7/orbit`

const NEO: OggettoMisurato = {
  id: 7,
  kind: "asteroid",
  name: "2026 XA912",
  names: [],
  note: "",
  own_names: "",
  marks: { watched: false, priority: false, archived: false, uncounted: false },
  measures: 12,
  quality: null,
  state: "confirmed",
  states: { provisional: 0, confirmed: 12, rejected: 0 },
  nights: 3,
  first_night: "2026-12-04",
  last_night: "2026-12-08",
  mag_min: 18.2,
  mag_max: 18.6,
  band: "G",
}
const corpo = (key: string, x: number, y: number, named = true, closed = true) => ({
  key,
  x,
  y,
  named,
  closed,
  path: [
    [x, y],
    [-x, -y],
  ],
})
const VISTA: OrbitaVista = {
  read_at: "2026-12-25T12:00:00Z",
  at: "2026-12-26T12:00:00Z",
  view: {
    half_au: 2,
    body: corpo("body", 0.5, 0.5, true, false),
    planets: [corpo("earth", 0.5, 0), corpo("mercury", 0.1, 0, false)],
    sun_au: 1.134,
    earth_au: 0.152,
    sky_arcsec_min: 3.21,
  },
  orbit_class: "APO",
  hazardous: true,
  perihelion_au: 0.86,
  perihelion_at: "2027-03-25T12:00:00Z",
  period_y: 2.071,
  incl_deg: 11.2,
  e: 0.471,
  moid_au: 0.0121,
  h: 22.1,
  diameter_km: null,
  likely_from_km: 0.101,
  likely_to_km: 1.126,
}
const LETTA: OrbitaDellOggetto = { state: "read", orbit: VISTA }

async function apri(orbita: unknown = LETTA, porte: Record<string, Voce> = {}, oggetto = NEO) {
  window.history.pushState({}, "", "/ricerca?scheda=oggetti&oggetto=7")
  rispondiPiano(PIANO, {
    ...porte,
    [`GET ${ORBITA}`]: { stato: orbita === null ? 500 : 200, corpo: orbita ?? {} },
    [`GET ${REGISTRO}/objects/7`]: {
      stato: 200,
      corpo: { object: oggetto, measures: [], curves: [] },
    },
    // the bench takes the first address that fits: the shortest goes last
    [`GET ${REGISTRO}/objects`]: { stato: 200, corpo: { objects: [oggetto], stations: [] } },
  })
  const { container } = await disegna()
  const finestra = within(await screen.findByRole("dialog", { name: oggetto.name }))
  return { container, finestra }
}

describe("l'orbita di un oggetto", () => {
  it("il Sistema solare dall'alto, coi nomi dove c'e' posto", async () => {
    const { container, finestra } = await apri()
    const disegno = await finestra.findByRole("img", {
      name: "Orbita di 2026 XA912 e dove si trova, vista dall’alto",
    })
    expect([...disegno.querySelectorAll("text")].map((x) => x.textContent)).toEqual([
      "Terra",
      "2026 XA912",
    ])
    // mezzo riquadro e' 235: la Terra a meta' strada verso destra, l'oggetto anche in su
    const [sole, terra, mercurio, lui] = [...disegno.querySelectorAll("circle")]
    const dove = (c?: Element) => [c?.getAttribute("cx"), c?.getAttribute("cy")].map(Number)
    expect(dove(sole)).toEqual([310, 235])
    expect(dove(terra)).toEqual([427.5, 235])
    expect(dove(mercurio)).toEqual([333.5, 235])
    expect(dove(lui)).toEqual([427.5, 117.5])
    const tratti = [...disegno.querySelectorAll("path")].map((p) => p.getAttribute("d"))
    expect(tratti[0]).toBe("M427.5 235.0L192.5 235.0Z")
    expect(tratti[2]).toBe("M427.5 117.5L192.5 352.5") // aperta: non si chiude
    expect(finestra.getByText("Il Sistema solare · 26 dic 2026")).toBeDefined()
    expect(finestra.getByText("Orbita dal JPL, letta il 25 dic 2026.")).toBeDefined()
    expect(await violazioni(container)).toEqual([])
  })

  it("un mese prima, un mese dopo, oggi", async () => {
    const { finestra } = await apri()
    const mesi = () =>
      chiamate()
        .filter((c) => c.includes("/orbit"))
        .map((c) => new URL(c.replace(/^GET /, ""), "http://x").searchParams.get("months"))
    fireEvent.click(await finestra.findByRole("button", { name: "Un mese dopo ›" }))
    await waitFor(() => expect(mesi()).toEqual(["0", "1"]))
    fireEvent.click(finestra.getByRole("button", { name: "Un mese dopo ›" }))
    await waitFor(() => expect(mesi()).toEqual(["0", "1", "2"]))
    fireEvent.click(finestra.getByRole("button", { name: "Oggi" }))
    fireEvent.click(finestra.getByRole("button", { name: "‹ Un mese prima" }))
    await waitFor(() => expect(mesi().at(-1)).toBe("-1"))
  })

  it("i suoi dati, accanto a quelli delle misure", async () => {
    const { finestra } = await apri()
    await finestra.findByText("NEO, Apollo · potenzialmente pericoloso")
    expect(finestra.getByText("0,15 ua dalla Terra, 1,13 ua dal Sole")).toBeDefined()
    expect(finestra.getByText("fra 101 m e 1,1 km, stimata dalla luminosità")).toBeDefined()
    expect(finestra.getByText("25 mar 2027 · 0,86 ua")).toBeDefined()
    expect(
      finestra.getByText("periodo 2,07 anni · inclinazione 11° · eccentricità 0,47"),
    ).toBeDefined()
  })

  it("la curva di luce resta, a un tocco; una stella ha solo quella", async () => {
    const { finestra } = await apri()
    fireEvent.click(await finestra.findByRole("tab", { name: "Curva di luce" }))
    expect(finestra.queryByRole("img", { name: /^Orbita di/ })).toBeNull()
    pulisci()
    const { finestra: stella } = await apri(LETTA, {}, { ...NEO, kind: "star", name: "SS CYG" })
    expect(stella.queryByRole("tab", { name: "Orbita" })).toBeNull()
    expect(chiamate().some((c) => c.includes("/orbit"))).toBe(false)
  })

  it("se non e' ancora letta, si chiede subito", async () => {
    const { finestra } = await apri(
      { state: "unread", orbit: null },
      { [`POST ${ORBITA}`]: { stato: 503, corpo: {} } },
    )
    fireEvent.click(await finestra.findByRole("button", { name: "Chiedi ora" }))
    expect(await finestra.findByText(/^Adesso l’orbita non arriva/)).toBeDefined()
  })

  it("perche' manca: il JPL non la conosce, o non c'e' una sigla", async () => {
    const { finestra } = await apri({ state: "unknown", orbit: null })
    expect(await finestra.findByText(/^Il JPL non conosce ancora/)).toBeDefined()
    pulisci()
    const { finestra: senza } = await apri({ state: "unnamed", orbit: null })
    expect(await senza.findByText(/^Questo oggetto ha solo il nome/)).toBeDefined()
    expect(senza.queryByRole("button", { name: "Chiedi ora" })).toBeNull()
  })

  it("una data senza pianeti lo dice, e si torna indietro", async () => {
    const { finestra } = await apri({ state: "read", orbit: { ...VISTA, at: null, view: null } })
    expect(await finestra.findByText("Per questa data i pianeti non si calcolano.")).toBeDefined()
    expect(finestra.getByRole("button", { name: "Oggi" })).toBeDefined()
  })

  it("se il servizio non risponde, lo dice e si riprova", async () => {
    const { finestra } = await apri(null)
    expect(await finestra.findByRole("button", { name: /Riprova/ })).toBeDefined()
  })
})

describe("i dati di un'orbita", () => {
  const detti = (o: Partial<OrbitaVista>) =>
    Object.fromEntries(datiDellOrbita({ ...VISTA, ...o }).map(({ k, v }) => [k, v]))

  it("una cometa che non torna, senza grandezza ne' pericolo", () => {
    const d = detti({
      orbit_class: "HYP",
      hazardous: false,
      period_y: null,
      perihelion_at: null,
      likely_from_km: null,
      moid_au: null,
    })
    expect(d["research.orbit.kind"]).toBe("cometa iperbolica")
    expect(d["research.orbit.perihelion"]).toBe("0,86 ua")
    expect(d["research.orbit"]).toMatch(/^aperta: non torna/)
    expect(d).not.toHaveProperty("research.orbit.sizes")
    expect(d).not.toHaveProperty("research.orbit.moid")
  })

  it("una misurata, un periodo lungo, un codice nuovo", () => {
    const d = detti({ diameter_km: 16.84, period_y: 71240.4, orbit_class: "XYZ", hazardous: false })
    expect(d["research.orbit.sizes"]).toBe("16,8 km")
    expect(d["research.orbit"]).toMatch(/^periodo 71.240 anni/)
    expect(d["research.orbit.kind"]).toBe("XYZ")
    expect(datiDellOrbita(null)).toEqual([])
  })
})
