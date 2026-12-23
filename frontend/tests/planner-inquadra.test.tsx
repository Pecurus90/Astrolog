// @vitest-environment jsdom
/**
 * Planner › Inquadratura montata con l'API finta (tavola v84 143-249): la colonna col nome, i mesi,
 * la carta Pose e il piede Salva da `frame` e `create`; cosa rimandano a Crea i gesti; un progetto
 * dello stesso setup (avviso, barra «In corso», «Aggiorna il progetto» con PATCH); Crea che non
 * risponde; il setup virtuale che non si salva.
 */
import { QueryClientProvider } from "@tanstack/react-query"
import { act, fireEvent, render, screen, waitFor } from "@testing-library/react"
import { MemoryRouter, useLocation } from "react-router"
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"

import type { PlannerObject } from "../src/api/planner"
import { nuoviDati } from "../src/dati"
import { type Voce, pulisci, rispondi, scritture } from "./banco"
import { CAMPO, PROGETTO, RIG, crea, oggetto } from "./banco-planner"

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

/** Where the page sent the user: the memory router keeps no address bar. */
function Dove() {
  const l = useLocation()
  return <output aria-label="dove">{l.pathname + l.search}</output>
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
        <Dove />
      </MemoryRouter>
    </QueryClientProvider>,
  )
  return screen.findByRole("region", { name: "Pose" })
}

const corpiDiCrea = () =>
  scritture()
    .filter((x) => x.url.endsWith("/create"))
    .map((x) => x.corpo as Record<string, unknown>)

describe("Inquadratura sul foglio nuovo", () => {
  it("l'aside della tavola v139: Progetto, Stanotte, Pose, Mesi buoni, Salva; niente «Stanotte ▾»", async () => {
    await inquadra(oggetto(), {
      "POST /api/v1/planner/object/m-31/create": { stato: 200, corpo: crea() },
    })
    const aside = screen.getByRole("complementary")
    expect(aside.className).toBe("al-plan__strato-46")
    const sezioni = [...aside.querySelectorAll("section")].map((s) => s.getAttribute("aria-label"))
    expect(sezioni).toEqual(["Nome del progetto", "Stanotte", "Pose", "Mesi buoni"])
    // the phone's sheet alone carries the Moon per filter and the meridian (`righeT`)
    expect(screen.queryByText("Passa al meridiano")).toBeNull()
    expect(screen.queryByRole("button", { name: /Stanotte/ })).toBeNull()
    expect(screen.getByRole("application").className).toBe("al-plan__strato-20")
    // [T] Planner v139 942: the keys are said in the area's name, not written on screen
    expect(screen.getByRole("application").getAttribute("aria-label")).toContain("[ e ] ruotano")
    expect(screen.getByRole("group", { name: /Rotazione/ }).className).toContain(
      "al-plan__strato-36",
    )
  })

  it("Pose e i riquadri della tavola v139: righe a griglia, contatore, Setup al suo posto", async () => {
    await inquadra(oggetto(), {
      "POST /api/v1/planner/object/m-31/create": { stato: 200, corpo: crea() },
    })
    const pose = screen.getByRole("region", { name: "Pose" })
    expect(pose.querySelectorAll(".al-plan__griglia-7").length).toBeGreaterThan(0)
    expect(screen.getByRole("group", { name: "Ha" }).className).toBe("al-contatore")
    expect(screen.getByRole("switch", { name: "Stelle" }).className).toContain("al-interruttore")
    fireEvent.click(screen.getByRole("button", { name: /^Setup/ }))
    expect(screen.getByRole("dialog", { name: /setup/i }).className).toContain("al-plan__strato-43")
  })
})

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
    // [T] Progetti stati «appena creato»: the new project opens in Progetti with the accent ring
    fireEvent.click(await screen.findByRole("button", { name: "Salvato: apri Progetti" }))
    await waitFor(() =>
      expect(screen.getByLabelText("dove").textContent).toBe("/progetti?p=9&nuovo=1"),
    )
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

  it("sito appena aggiunto: mesi buoni in preparazione, mai «nessun sito» (Issue #176)", async () => {
    await inquadra(oggetto({ state: "pending", season: "pending", months: [] }), {
      "POST /api/v1/planner/object/m-31/create": {
        stato: 200,
        corpo: crea({ sky: "pending", nights: null, best_month: null }),
      },
    })
    const mesi = screen.getByRole("region", { name: "Mesi buoni" })
    expect(mesi.textContent).toContain("I mesi buoni sono in preparazione: arrivano fra poco.")
    expect(mesi.textContent).toContain("In preparazione")
    expect(mesi.textContent).not.toContain("Impostazioni")
    expect(screen.getByRole("img", { name: "Mesi buoni in preparazione" })).toBeDefined()
    expect(document.body.textContent).not.toMatch(/nessun sito|si contano col sito/i)
  })

  it("senza sito e fuori stagione: il riassunto dice lo stato della stagione", async () => {
    await inquadra(oggetto({ state: "no_site", season: "no_site", months: [] }), {
      "POST /api/v1/planner/object/m-31/create": {
        stato: 200,
        corpo: crea({ sky: "unknown", can_save: false, reason: "no_goal", total_s: null }),
      },
    })
    expect(
      screen.getByText(
        /^Scrivi l'obiettivo di almeno un filtro · M 31 .*mesi buoni da calcolare: nessun sito$/,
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
