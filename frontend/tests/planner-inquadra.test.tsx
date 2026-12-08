// @vitest-environment jsdom
/**
 * Planner › Inquadratura montata con l'API finta (tavola v84 143-249): la colonna col nome, i mesi,
 * la carta Pose e il piede Salva da `frame` e `create`; cosa rimandano a Crea i gesti; un progetto
 * dello stesso setup (avviso, barra «In corso», «Aggiorna il progetto» con PATCH); Crea che non
 * risponde; il setup virtuale che non si salva.
 */
import { QueryClientProvider } from "@tanstack/react-query"
import { act, fireEvent, render, screen, waitFor } from "@testing-library/react"
import { MemoryRouter } from "react-router"
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"

import type { PlannerCreate, PlannerObject } from "../src/api/planner"
import { nuoviDati } from "../src/dati"
import { type Voce, pulisci, rispondi, scritture } from "./banco"

beforeEach(() => {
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

const RIG = {
  id: 3,
  title: "Rifrattore",
  focal_mm: 530,
  numbers: { field: { width: 2.5, height: 1.7 } },
}
const CAMPO = {
  outline: [
    [-0.5, 0],
    [0, 0.3],
    [0.5, 0],
    [0, -0.3],
  ],
  seeing_arcsec: null,
  seeing_state: "no_key",
  setups: [
    {
      rig_id: 3,
      name: "Rifrattore",
      width_deg: 2.5,
      height_deg: 1.7,
      total_width_deg: 2.5,
      total_height_deg: 1.7,
      scale_arcsec_px: 1.46,
      focal_ratio: 5,
      focal_mm: 530,
      fit: "fits",
      panels: [
        [
          [-1.25, 0.85],
          [1.25, 0.85],
          [1.25, -0.85],
          [-1.25, -0.85],
        ],
      ],
      sampling: { seeing_class: null, pixel_max_um: null },
    },
  ],
}

function riga(r: Partial<PlannerCreate["filters"][number]> = {}) {
  return {
    filter_name: "Ha",
    filter_key: "ha",
    passband: "HA",
    band: "narrow" as const,
    goal_s: 7200,
    exposure_s: 300,
    gain: null,
    offset: null,
    binning: null,
    done_s: 0,
    frames_left: 24,
    done_pct: 0,
    reached: false,
    left_s: 7200,
    added_by_hand: false,
    ...r,
  }
}

function crea(p: Partial<PlannerCreate> = {}): PlannerCreate {
  return {
    schemes: [{ scheme: "hoo", offered: true }],
    scheme: "hoo",
    filters: [riga(), riga({ filter_name: "OIII", filter_key: "oiii", passband: "OIII" })],
    stars: false,
    star_filters: [],
    addable: [],
    others: [],
    panels: 1,
    total_s: 14400,
    done_s: 0,
    left_s: 14400,
    nights: 2,
    best_month: 10,
    sky: "known",
    start: { hours_min: 600, broad_s: 120, narrow_s: 300 },
    name_default: "M 31",
    priority: "medium",
    project_id: null,
    other_setups: [],
    can_save: true,
    reason: null,
    ...p,
  }
}

const PROGETTO = {
  id: 7,
  catalog_slug: "m-31",
  name: null,
  rig_id: 3,
  rig_title: "Rifrattore",
  done_s: 3600,
  goal_s: 14400,
  done_pct: 25,
  framing: { ra_deg: 10.68, dec_deg: 41.27, rotation_deg: 20, cols: 1, rows: 1, overlap_pct: 20 },
}

function oggetto(o: Partial<PlannerObject> = {}): PlannerObject {
  return {
    state: "ready",
    night: "2026-10-15",
    row: {
      key: "m-31",
      name: "M 31",
      common_name: "Galassia di Andromeda",
      type_code: "GALAXY",
      constellation: "And",
      ra_deg: 10.68,
      dec_deg: 41.27,
      size_arcmin: 190,
      magnitude: 3.4,
      surface_brightness: null,
      visible_min: 360,
      highest_alt: 80,
      highest_at: null,
      moon_deg: null,
      shot: null,
      project: null,
    },
    size_minor_arcmin: 60,
    angle_deg: 35,
    altitude_deg: 30,
    window: null,
    highest: null,
    transit: null,
    moon_near: [],
    track: [],
    months: Array.from({ length: 12 }, (_, i) => ({
      month: i + 1,
      visible_s: i === 9 ? 21600 : 3600,
      good: i === 9,
    })),
    window_until: 11,
    back_month: null,
    best_from: 10,
    best_to: 10,
    projects: [],
    found: [],
    ...o,
  } as PlannerObject
}

async function inquadra(o: PlannerObject, risposte: Record<string, Voce>) {
  rispondi({
    "/api/v1/gear": { stato: 200, corpo: { rigs: [RIG] } },
    "POST /api/v1/planner/object/m-31/frame": { stato: 200, corpo: CAMPO },
    "/api/v1/planner/sensors": { stato: 200, corpo: { groups: [] } },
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
  return screen.findByRole("region", { name: "Pose" })
}

const corpiDiCrea = () =>
  scritture()
    .filter((x) => x.url.endsWith("/create"))
    .map((x) => x.corpo as Record<string, unknown>)

describe("Inquadratura, Pose e Salva", () => {
  it("un oggetto nuovo: righe di Crea, riassunto, i gesti rimandano le righe a Crea", async () => {
    const carta = await inquadra(oggetto(), {
      "POST /api/v1/planner/object/m-31/create": { stato: 200, corpo: crea() },
    })
    expect(carta.textContent).toContain("Ha")
    expect(screen.getByText(/^M 31 · Rifrattore · 0° · 1 × 1 · HOO/)).toBeDefined()
    expect(corpiDiCrea()[0]).toMatchObject({ rig_id: 3, scheme: null, filters: null, cols: 1 })
    fireEvent.click(screen.getByRole("button", { name: "Mezz'ora in pi\u{00f9} di Ha" }))
    await waitFor(() =>
      expect(corpiDiCrea().at(-1)?.filters).toEqual([
        expect.objectContaining({ filter: "Ha", goal_s: 9000 }),
        expect.objectContaining({ filter: "OIII", goal_s: 7200 }),
      ]),
    )
    fireEvent.click(screen.getByRole("radio", { name: "Alta" }))
    rispondi({
      ...{
        "/api/v1/gear": { stato: 200, corpo: { rigs: [RIG] } },
        "POST /api/v1/planner/object/m-31/frame": { stato: 200, corpo: CAMPO },
        "POST /api/v1/planner/object/m-31/create": { stato: 200, corpo: crea() },
      },
      "POST /api/v1/projects": { stato: 201, corpo: { id: 9 } },
    })
    fireEvent.click(screen.getByRole("button", { name: "Salva il progetto" }))
    await waitFor(() => expect(scritture().some((x) => x.url.endsWith("/projects"))).toBe(true))
    const scritto = scritture().find((x) => x.url.endsWith("/projects"))?.corpo
    expect(scritto).toMatchObject({
      catalog_slug: "m-31",
      rig_id: 3,
      priority: "high",
      framing: { ra_deg: 10.68, dec_deg: 41.27, rotation_deg: 0, cols: 1, rows: 1 },
    })
  })

  it("un mosaico salva ogni riga su ogni pannello", async () => {
    await inquadra(oggetto(), {
      "POST /api/v1/planner/object/m-31/create": { stato: 200, corpo: crea({ panels: 2 }) },
      "POST /api/v1/projects": { stato: 201, corpo: { id: 9 } },
    })
    fireEvent.click(screen.getByRole("button", { name: "Salva il progetto" }))
    await waitFor(() => expect(scritture().some((x) => x.url.endsWith("/projects"))).toBe(true))
    const goals = (
      scritture().find((x) => x.url.endsWith("/projects"))?.corpo as {
        goals: { filter: string; panel: number }[]
      }
    ).goals
    expect(goals.map((g) => `${g.filter}:${g.panel}`)).toEqual(["Ha:1", "Ha:2", "OIII:1", "OIII:2"])
  })

  it("un progetto dello stesso setup: avviso, barra «In corso», Aggiorna con PATCH", async () => {
    const o = oggetto({ projects: [PROGETTO] as PlannerObject["projects"] })
    await inquadra(o, {
      "POST /api/v1/planner/object/m-31/create": {
        stato: 200,
        corpo: crea({ project_id: 7, done_s: 3600, left_s: 10800 }),
      },
      "GET /api/v1/projects/7": {
        stato: 200,
        corpo: { ...PROGETTO, plan: [], priority: "medium", finished_at: null },
      },
      "PATCH /api/v1/projects/7": { stato: 200, corpo: { id: 7 } },
    })
    expect(
      screen.getByText(
        /M 31 ha gi\u{00e0} un progetto con questo setup: salvando aggiorni quello/u,
      ),
    ).toBeDefined()
    expect(screen.getByRole("link", { name: /In corso · 1 h di 4 h · Rifrattore/ })).toBeDefined()
    fireEvent.click(screen.getByRole("button", { name: "Aggiorna il progetto" }))
    await waitFor(() => expect(scritture().some((x) => x.metodo === "PATCH")).toBe(true))
    // the framing is the project's, untouched: sent as it is, rotation 20
    expect(scritture().find((x) => x.metodo === "PATCH")?.corpo).toMatchObject({
      framing: { rotation_deg: 20 },
      confirm: false,
    })
  })

  it("un altro setup ha gia' un progetto: «salvando ne fai un secondo»", async () => {
    await inquadra(oggetto(), {
      "POST /api/v1/planner/object/m-31/create": {
        stato: 200,
        corpo: crea({ other_setups: ["Newton"] }),
      },
    })
    expect(
      screen.getByText(/ha gi\u{00e0} un progetto con Newton: salvando ne fai un secondo/u),
    ).toBeDefined()
  })

  it("Crea non risponde: l'avviso con Riprova al posto della carta", async () => {
    rispondi({
      "/api/v1/gear": { stato: 200, corpo: { rigs: [RIG] } },
      "POST /api/v1/planner/object/m-31/frame": { stato: 200, corpo: CAMPO },
      "POST /api/v1/planner/object/m-31/create": { stato: 500, corpo: {} },
    })
    vi.resetModules()
    const { PlannerInquadra } = await import("../src/PlannerInquadra")
    render(
      <QueryClientProvider client={nuoviDati({ retry: false })}>
        <MemoryRouter>
          <PlannerInquadra
            oggetto={oggetto()}
            setupIniziale={3}
            notte={undefined}
            sito="Casa"
            oreMese={3}
            onTorna={() => {}}
          />
        </MemoryRouter>
      </QueryClientProvider>,
    )
    expect(await screen.findByRole("button", { name: "Riprova" })).toBeDefined()
    expect(screen.queryByRole("region", { name: "Pose" })).toBeNull()
  })

  it("senza sito e fuori stagione: il riassunto dice lo stato della stagione", async () => {
    await inquadra(oggetto({ state: "no_site", months: [] }), {
      "POST /api/v1/planner/object/m-31/create": {
        stato: 200,
        corpo: crea({ sky: "unknown", can_save: false, reason: "no_goal", total_s: null }),
      },
    })
    expect(
      screen.getByText(
        /^Scrivi l'obiettivo di almeno un filtro · M 31 .*mesi buoni da calcolare: manca il sito$/,
      ),
    ).toBeDefined()
  })
})

describe("Inquadratura, Copia", () => {
  it("copia centro e rotazione col verso, poi «✓ Copiato»", async () => {
    const writeText = vi.fn(() => Promise.resolve())
    vi.stubGlobal("navigator", { ...navigator, clipboard: { writeText } })
    await inquadra(oggetto({ projects: [PROGETTO] as PlannerObject["projects"] }), {
      "POST /api/v1/planner/object/m-31/create": { stato: 200, corpo: crea({ project_id: 7 }) },
    })
    // the pill as the tavola writes it (1126): RA, Dec to the second, the angle
    expect(await screen.findByText("00h 42m 43s · +41° 16′ 12″ · 20°")).toBeDefined()
    // fake timers before the click: «✓ Copiato» goes back to «Copia» after the tavola's 2 s
    vi.useFakeTimers()
    try {
      fireEvent.click(
        screen.getByRole("button", { name: "Copia centro e rotazione per N.I.N.A. o ASIAIR" }),
      )
      expect(writeText).toHaveBeenCalledWith(
        "RA 00h 42m 43s · Dec +41° 16′ 12″ · rotazione 20° da nord verso est",
      )
      await act(async () => {}) // the clipboard's promise
      expect(screen.getByText("✓ Copiato")).toBeDefined()
      act(() => vi.advanceTimersByTime(1900))
      expect(screen.getByText("✓ Copiato")).toBeDefined()
      act(() => vi.advanceTimersByTime(200))
      expect(screen.getByText("Copia")).toBeDefined()
    } finally {
      vi.useRealTimers()
    }
  })

  it("senza appunti (pagina in http) niente «Copia»; con Mosaico aperto niente pillola", async () => {
    vi.stubGlobal("navigator", { ...navigator, clipboard: undefined })
    await inquadra(oggetto({ projects: [PROGETTO] as PlannerObject["projects"] }), {
      "POST /api/v1/planner/object/m-31/create": { stato: 200, corpo: crea({ project_id: 7 }) },
    })
    expect(await screen.findByText("00h 42m 43s · +41° 16′ 12″ · 20°")).toBeDefined()
    expect(screen.queryByRole("button", { name: /^Copia centro/ })).toBeNull()
    fireEvent.click(screen.getByRole("button", { name: /^Mosaico/ }))
    expect(screen.queryByText("00h 42m 43s · +41° 16′ 12″ · 20°")).toBeNull()
  })
})
