// @vitest-environment jsdom
/**
 * **Sul terminatore** (`sistema-solare.md`, passo 46.3): i crateri e i rilievi col Sole basso
 * all'ora guardata; uno scelto va sotto il sensore. Il globo si guarda nel browser.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"

import type { CampoDelCorpo } from "../src/api/solare"
import { zoomSulCampo } from "../src/PlannerSolareDati"
import { type Voce, adesso, cambia, chiamate, pulisci } from "./banco"
import { RIG } from "./banco-planner"
import { apriPlanner } from "./planner-pagina-banco"

beforeEach(() => {
  vi.stubGlobal(
    "ResizeObserver",
    class {
      readonly #dice: ResizeObserverCallback
      constructor(dice: ResizeObserverCallback) {
        this.#dice = dice
      }
      observe() {
        const contentRect = { width: 900, height: 660 }
        this.#dice([{ contentRect } as ResizeObserverEntry], this as unknown as ResizeObserver)
      }
      disconnect() {}
      unobserve() {}
    },
  )
})
afterEach(pulisci)

const ORA = "2027-01-15T22:00+01:00"
const momento = { at: ORA, altitude_deg: 50, seeing: null }
const LUNA = {
  state: "ready",
  body: "moon",
  at: ORA,
  site: "Casa",
  timezone: "Europe/Rome",
  min_altitude_deg: 30,
  tonight: { night: "2026-12-29", ends_at: "2026-12-30T06:50:00+00:00" },
  bodies: [{ key: "moon", altitude_deg: 50, usable: true }],
  face: {
    distance_au: 0.0026,
    distance_km: 389000,
    diameter_arcsec: 1840,
    flattening: 0,
    lit_pct: 55,
    elongation_deg: 95,
    meridian_deg: 0,
    latitude_deg: 0,
    axis_deg: 0,
    sun_meridian_deg: 85,
    sun_latitude_deg: 0,
    bright_limb_deg: 270,
    colongitude_deg: 5,
    second_system_deg: null,
    red_spot_deg: null,
    map_east_deg: 0,
    moons: [],
  },
  here: {
    altitude_deg: 50,
    azimuth_deg: 180,
    corrector: false,
    daylight: false,
    best: { moment: momento, starts_at: ORA, ends_at: ORA, minutes: 60, low: false },
    highest: momento,
    seeing_state: "no_key",
    days: [],
    curve: [{ at: ORA, altitude_deg: 50, floor_deg: 30, usable: true, seeing_arcsec: null }],
    bands: [],
    red_spot: [],
    moons: [],
  },
}
const CAMPO = {
  body: "moon",
  focal_mm: 2350,
  pixel_um: 2.9,
  focal_ratio: 10,
  scale_arcsec_px: 0.25,
  width_arcsec: 480,
  height_arcsec: 270,
  field: [
    [-240, -135],
    [240, -135],
    [240, 135],
    [-240, 135],
  ],
  diameter_px: 7360,
  fits: false,
  critical: { ratio: 14.5, reached: false, factor_needed: 1.45 },
  longest_clip_s: null,
  km_per_px: 0.5,
  mosaic: null,
  filters: [{ key: "none", wavelength_nm: 400 }],
}
const rilievo = (name: string, altro: object = {}) => ({
  name,
  kind: "crater",
  diameter_km: 153.7,
  sun_deg: 6.2,
  morning: true,
  place: [80, 90],
  size_arcsec: 81,
  ...altro,
})

const si = (corpo: unknown): Voce => ({ stato: 200, corpo })
const apri = (features: object[]) =>
  apriPlanner("/planner?formato=desktop&corpo=body:moon", {
    "/planner/moon/terminator": si({ features, highest_sun_deg: 10 }),
    "/planner/moon/name": si({ feature: null }),
    "/planner/bodies/moon/frame": si(CAMPO),
    "/planner/bodies/moon": si(LUNA),
    "/planner/globes": si({ maps: [], rings_from: 1, rings_to: 2 }),
    "/api/v1/gear": si({ rigs: [RIG] }),
  })
const carta = () => screen.findByRole("region", { name: "Sul terminatore" })
/** Where the body's middle is drawn, px: the first group of the marks over it. */
const mezzo = () =>
  /translate\(([-\d.]+) ([-\d.]+)\)/u
    .exec(
      document.querySelector("svg.al-c-planner-solare__scena g")?.getAttribute("transform") ?? "",
    )
    ?.slice(1)
    .map(Number)

describe("sul terminatore", () => {
  it("dice che cos'e', quanto e' largo, quanto e' basso il Sole e se sorge", async () => {
    await apri([
      rilievo("Ptolemaeus"),
      rilievo("Mons Pico", { kind: "mountain", diameter_km: 0, sun_deg: 3, morning: false }),
    ])
    const c = await carta()
    within(c).getByText("cratere · 154 km · Sole a 6°, sorge")
    within(c).getByText("rilievo · Sole a 3°, tramonta")
    within(c).getByText("Il Sole è sotto 10°: ombre lunghe. Un clic porta il campo lì.")
    expect(chiamate().some((u) => /moon\/terminator\?at=/u.test(u))).toBe(true)
  })

  it("un clic porta il luogo sotto il sensore, e trascinando si riparte da li'", async () => {
    await apri([rilievo("Ptolemaeus")])
    const c = await carta()
    await waitFor(() => expect(mezzo()).toBeDefined())
    const prima = mezzo()
    fireEvent.click(within(c).getByText("Ptolemaeus"))
    await waitFor(() => expect(mezzo()).not.toEqual(prima))
    expect(
      within(c)
        .getByRole("link", { name: /Ptolemaeus/ })
        .getAttribute("aria-current"),
    ).toBe("true")
    const [x = 0, y = 0] = mezzo() ?? []
    const [x0 = 0, y0 = 0] = prima ?? []
    // the place is west and south of the middle: the disc goes the other way, in proportion
    expect(x).toBeLessThan(x0)
    expect((y - y0) / (x - x0)).toBeCloseTo(90 / 80)

    const cielo = screen.getByRole("application")
    cielo.setPointerCapture = () => undefined
    fireEvent.pointerDown(cielo, { clientX: 100, clientY: 100, pointerId: 1 })
    fireEvent.pointerMove(cielo, { clientX: 130, clientY: 120, pointerId: 1 })
    await waitFor(() => expect(mezzo()?.[0]).toBeCloseTo(x + 30))
    expect(mezzo()?.[1]).toBeCloseTo(y + 20)
    // dragged away: no longer the one chosen
    expect(
      within(c)
        .getByRole("link", { name: /Ptolemaeus/ })
        .getAttribute("aria-current"),
    ).toBeNull()
  })

  it("a un'altra ora il campo segue il cratere; uscito dall'elenco torna la Luna intera", async () => {
    await apri([rilievo("Ptolemaeus")])
    const c = await carta()
    await waitFor(() => expect(mezzo()).toBeDefined())
    const intera = mezzo()
    fireEvent.click(within(c).getByText("Ptolemaeus"))
    await waitFor(() => expect(mezzo()).not.toEqual(intera))
    const [x = 0] = mezzo() ?? []
    const elenco = (features: object[]) =>
      cambia({ ...adesso(), "/planner/moon/terminator": si({ features, highest_sun_deg: 10 }) })
    elenco([rilievo("Ptolemaeus", { place: [40, 90] })])
    fireEvent.click(screen.getByRole("button", { name: "Un'ora dopo" }))
    await waitFor(() => expect(mezzo()?.[0]).toBeGreaterThan(x + 1))
    elenco([rilievo("Copernicus")])
    fireEvent.click(screen.getByRole("button", { name: "Un giorno dopo" }))
    await waitFor(() => expect(mezzo()).toEqual(intera))
  })

  it("nessuno: lo dice", async () => {
    await apri([])
    within(await carta()).getByText("A quest'ora nessun cratere o rilievo ha il Sole sotto 10°.")
  })
})

describe("quanto avvicinare", () => {
  const campo = (largo: number) =>
    ({ width_arcsec: largo, height_arcsec: largo / 2 }) as CampoDelCorpo

  it("un campo stretto riempie quasi meta' del cielo, uno largo resta com'e'", () => {
    expect(zoomSulCampo("moon", 1840, campo(480))).toBeCloseTo((0.45 * 1.08 * 1840) / 480)
    expect(zoomSulCampo("moon", 1840, campo(6000))).toBe(1)
    expect(zoomSulCampo("moon", 1840, campo(20))).toBe(12)
    expect(zoomSulCampo("moon", 1840, null)).toBe(4)
  })
})
