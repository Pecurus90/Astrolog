// @vitest-environment jsdom
/**
 * **Lune di Giove** (`sistema-solare.md`, passo 46.4): le quattro dove sono all'ora guardata, e cosa
 * fanno nella notte; una voce scelta porta li' l'ora. Il globo si guarda nel browser.
 */
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react"
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"

import type { DatiDelCorpo, LunaDiGiove, PassaggioDiLuna } from "../src/api/solare"
import { LuneDiGiove } from "../src/PlannerSolareLune"
import { type Voce, chiamate, pulisci } from "./banco"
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

const luna = (moon: LunaDiGiove["moon"], altro: Partial<LunaDiGiove> = {}): LunaDiGiove => ({
  moon,
  place: [30, -9],
  diameter_arcsec: 1,
  doing: null,
  shadow: null,
  ...altro,
})
const passa = (
  moon: PassaggioDiLuna["moon"],
  kind: PassaggioDiLuna["kind"],
  starts_at: string,
  ends_at: string,
  go_at = starts_at,
): PassaggioDiLuna => ({ moon, kind, starts_at, ends_at, go_at })

const ORA = "2027-01-02T22:00+01:00"
const momento = { at: ORA, altitude_deg: 50, seeing: null }
const giove = (lune: LunaDiGiove[], passaggi: PassaggioDiLuna[]): DatiDelCorpo => ({
  state: "ready",
  body: "jupiter",
  at: ORA,
  site: "Casa",
  timezone: "Europe/Rome",
  min_altitude_deg: 30,
  tonight: { night: "2026-12-29", ends_at: "2026-12-30T06:50:00+00:00" },
  bodies: [{ key: "jupiter", altitude_deg: 50, usable: true }],
  face: {
    distance_au: 4.6,
    distance_km: 688000000,
    diameter_arcsec: 43,
    flattening: 0.065,
    lit_pct: 99.5,
    elongation_deg: -131,
    meridian_deg: 0,
    latitude_deg: 0,
    axis_deg: 0,
    sun_meridian_deg: 0,
    sun_latitude_deg: 0,
    bright_limb_deg: 109,
    colongitude_deg: null,
    second_system_deg: 0,
    red_spot_deg: 0,
    map_east_deg: 0,
    moons: lune,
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
    moons: passaggi,
  },
})
const si = (corpo: unknown): Voce => ({ stato: 200, corpo })
const apri = (lune: LunaDiGiove[], passaggi: PassaggioDiLuna[]) =>
  apriPlanner("/planner?formato=desktop&corpo=body:jupiter", {
    "/planner/bodies/jupiter/seasons": si({ min_altitude_deg: 30, seasons: [] }),
    "/planner/bodies/jupiter": si(giove(lune, passaggi)),
    "/planner/globes": si({ maps: [], rings_from: 1, rings_to: 2 }),
    "/api/v1/gear": si({ rigs: [] }),
  })
const carta = () => screen.findByRole("region", { name: "Lune di Giove" })

describe("cosa fanno nella notte", () => {
  it("dice quale, che cosa e da che ora a che ora; accesa quella in corso", async () => {
    await apri(
      [luna("io")],
      [
        passa("io", "eclipsed", "2027-01-02T20:18+01:00", "2027-01-02T21:59+01:00"),
        passa("io", "behind", "2027-01-02T22:00+01:00", "2027-01-02T23:28+01:00"),
        passa("europa", "front", "2027-01-02T20:00+01:00", "2027-01-02T22:00+01:00"),
        passa("europa", "shadow", "2027-01-02T22:01+01:00", "2027-01-02T23:50+01:00"),
      ],
    )
    const righe = within(await carta()).getAllByRole("link")
    expect(righe.map((r) => r.textContent)).toEqual([
      "Ionell'ombra di Giove \u00b7 dalle 20:18 alle 21:59",
      "Iodietro Giove \u00b7 dalle 22:00 alle 23:28",
      "Europadavanti a Giove \u00b7 dalle 20:00 alle 22:00",
      "Europala sua ombra su Giove \u00b7 dalle 22:01 alle 23:50",
    ])
    expect(righe.map((r) => r.getAttribute("aria-current"))).toEqual([null, "true", "true", null])
    within(await carta()).getByText(/^Con Giove sopra 30\u00b0\./u)
  })

  it("un clic porta l'ora dove Giove si riprende gia'", async () => {
    const vai = "2027-01-02T21:07+01:00"
    await apri([], [passa("io", "front", "2027-01-02T20:18+01:00", "2027-01-02T22:30+01:00", vai)])
    fireEvent.click(within(await carta()).getByRole("link"))
    await waitFor(() =>
      expect(chiamate().some((u) => u.includes(`at=${encodeURIComponent(vai)}`))).toBe(true),
    )
  })

  it("nessuna: lo dice", async () => {
    await apri([luna("io")], [])
    within(await carta()).getByText(
      "In questa notte, con Giove sopra 30\u00b0, nessuna luna gli passa davanti, dietro o nell'ombra.",
    )
  })
})

describe("dove sono nel disegno", () => {
  const disegna = (lune: LunaDiGiove[], k: number, r: number, rosa = { x: 900, y: -900 }) => {
    cleanup()
    render(
      <svg>
        <LuneDiGiove lune={lune} k={k} r={r} rosa={rosa} />
      </svg>,
    )
    const cerchi = (q: string) =>
      [...document.querySelectorAll(q)].map((c) =>
        ["cx", "cy", "r"].map((a) => Number(c.getAttribute(a))),
      )
    return {
      lune: cerchi("[data-luna] circle"),
      ombre: cerchi("[data-ombra]"),
      nomi: [...document.querySelectorAll("text")].map((n) => n.textContent),
      alti: [...document.querySelectorAll("text")].map((n) => Number(n.getAttribute("y"))),
    }
  }

  it("nella pagina ci sono, quella dietro no", async () => {
    await apri([luna("io", { doing: "behind" }), luna("europa")], [])
    await waitFor(() => expect(document.querySelector('[data-luna="europa"]')).not.toBeNull())
    expect(document.querySelector('[data-luna="io"]')).toBeNull()
  })

  it("al loro posto e grandi il vero, con l'ombra; i nomi uno sopra e uno sotto", () => {
    const d = disegna(
      [luna("europa", { place: [-20, 6], doing: "front" }), luna("io", { shadow: [-5, 2] })],
      10,
      200,
    )
    expect(d.lune).toEqual([
      [-200, 60, 5],
      [300, -90, 5],
    ])
    expect(d.ombre).toEqual([[-50, 20, 5]])
    expect(d.nomi).toEqual(["Europa", "Io"])
    expect(d.alti).toEqual([60 - 5 - 8, -90 + 5 + 18])
  })

  it("piccole restano visibili, e quando si coprirebbero i nomi spariscono", () => {
    const lune = [luna("io", { shadow: [1, 1] })]
    expect(disegna(lune, 0.25, 5)).toMatchObject({
      lune: [[7.5, -2.25, 1.8]],
      ombre: [[0.25, 0.25, 1.5]],
      nomi: ["Io"],
    })
    expect(disegna(lune, 0.2, 4.9).nomi).toEqual([])
  })

  it("sopra nord ed est il nome non si scrive, la luna si'", () => {
    const lune = [luna("io", { place: [100, -100] })]
    // the name is at (100, -109.8), the middle of North and East 20 left and 18 over the corner
    expect(disegna(lune, 1, 21, { x: 120, y: -92 })).toMatchObject({
      nomi: [],
      lune: [[100, -100, 1.8]],
    })
    expect(disegna(lune, 1, 21, { x: 193, y: -92 }).nomi).toEqual(["Io"])
    expect(disegna(lune, 1, 21, { x: 47, y: -92 }).nomi).toEqual(["Io"])
    expect(disegna(lune, 1, 21, { x: 120, y: -53 }).nomi).toEqual(["Io"])
  })

  it("nell'ombra di Giove resta il contorno, e il nome lo dice", () => {
    const d = disegna([luna("io", { doing: "eclipsed" })], 1, 21)
    expect(d.lune).toEqual([[30, -9, 4]])
    expect(d.nomi).toEqual(["Io \u00b7 nell'ombra"])
    expect(document.querySelector("circle")?.getAttribute("fill")).toBe("none")
  })
})
