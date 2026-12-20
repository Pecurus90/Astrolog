// @vitest-environment jsdom
/**
 * La carta **Progetti in corso** della Dashboard (tavola v82, :85-98 e :218-226): i progetti in
 * corso con anello, filtri e stanotte (ore di posa, transito, Luna) come li scrive l'API; senza
 * previsione solo «Per ore»; senza progetti in corso la carta non c'e'.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import { pulisci, scritture } from "./banco"
import { montaDashboard } from "./dashboard-banco"

afterEach(pulisci)

const STANOTTE = {
  night_date: "2026-09-30",
  state: "known" as "known" | "no_forecast" | "no_place",
  transit: "2026-09-30T22:10+02:00" as string | null,
  moon_deg: 74 as number | null,
  visible_s: 18000 as number | null,
  exposure_s: 14760 as number | null,
}
const IC = {
  id: 1,
  catalog_slug: "ic-1396",
  name: null,
  object_name: "IC 1396",
  common_name: null,
  rig_id: 7,
  rig_title: "Rifrattore 80",
  group: "running",
  done_s: 51600,
  goal_s: 72000,
  missing_s: 20400,
  over_s: 0,
  done_pct: 72,
  goal_reached: false,
  bar: [
    {
      filter_key: "ha",
      filter_name: "Hα",
      passband: "HA",
      done_s: 22200,
      goal_s: 36000,
      done_pct: 62,
    },
    {
      filter_key: "oiii",
      filter_name: "OIII",
      passband: "OIII",
      done_s: 18000,
      goal_s: 36000,
      done_pct: 50,
    },
  ],
  last_night: "2026-09-28",
  next_night: { night_date: "2026-09-30", visible_s: 18000 },
  back_month: null,
  stalled: null,
  finished_at: null,
  framing: null,
  kind: "narrowband",
  panel_count: 1,
  panels: [],
  window_until_month: 11,
  tonight: STANOTTE,
}
const NGC = {
  ...IC,
  id: 2,
  catalog_slug: "ngc-7000",
  object_name: "NGC 7000",
  done_s: 42300,
  goal_s: 54000,
  missing_s: 11700,
  done_pct: 78,
  kind: "mosaic",
  panel_count: 2,
  panels: [
    { panel: 1, done_s: 21600, frames: 72, goal_s: 27000, done_pct: 80 },
    { panel: 2, done_s: 20700, frames: 69, goal_s: 27000, done_pct: 77 },
  ],
  window_until_month: null,
  tonight: { ...STANOTTE, transit: "2026-09-30T21:30+02:00", moon_deg: 80, exposure_s: 21600 },
}
const ATTESA = { ...IC, id: 3, object_name: "M 101", group: "waiting", tonight: null }

const progetti = (righe: unknown[]) => ({
  "/api/v1/projects": {
    stato: 200,
    corpo: { projects: righe, home_site: "Cima Ekar", offers: { asked: 0, later: false } },
  },
})
const carta = async () => within(await screen.findByRole("region", { name: "Progetti in corso" }))

describe("la carta Progetti in corso", () => {
  it("dice per ogni progetto tipo, ore, finestra, filtri e stanotte come li scrive l'API", async () => {
    await montaDashboard({ altre: progetti([IC, NGC, ATTESA]) })
    const c = await carta()
    // board v139 RigaProgetto: the kind beside the name, the hours in a pill, the window apart
    expect(c.getByText("banda stretta")).toBeDefined()
    expect(c.getByText("14 h 20 di 20 h")).toBeDefined()
    expect(c.getByText("finestra fino a novembre")).toBeDefined()
    expect(c.getByText("mosaico, 2 pannelli")).toBeDefined()
    expect(c.getByText("11 h 45 di 15 h")).toBeDefined()
    expect(c.getAllByText("Hα 6 h 10")).toHaveLength(2)
    expect(c.getByText("pannello 1: 6 h · pannello 2: 5 h 45")).toBeDefined()
    expect(c.getByText("4 h 06")).toBeDefined()
    expect(c.getByText("22:10")).toBeDefined()
    expect(c.getByText("74°")).toBeDefined()
    expect(c.queryByText("M 101")).toBeNull() // in attesa: non e' in corso
    const riga = c.getByText("IC 1396").closest("a")!
    expect(riga.getAttribute("href")).toBe("/progetti?p=1")
  })

  it("un pannello coi soli frame senza tempo dice «senza durata», non zero ore (#141)", async () => {
    const pannelli = [
      { panel: 1, done_s: 21600, frames: 72, untimed: 0, goal_s: 27000, done_pct: 80 },
      { panel: 2, done_s: 0, frames: 4, untimed: 4, goal_s: 27000, done_pct: 0 },
    ]
    await montaDashboard({ altre: progetti([{ ...NGC, panels: pannelli }]) })
    const c = await carta()
    expect(c.getByText("pannello 1: 6 h · pannello 2: senza durata")).toBeDefined()
  })

  it("per ore mette prima chi ne ha fatte di piu', meglio stanotte chi ne posa di piu'", async () => {
    await montaDashboard({ altre: progetti([NGC, IC]) })
    const c = await carta()
    const nomi = () =>
      c
        .getAllByRole("link")
        .map((a) => a.textContent)
        .filter((x) => /IC|NGC/.test(x ?? ""))
    expect(nomi()[0]).toContain("IC 1396")
    fireEvent.click(c.getByRole("tab", { name: "Meglio stanotte" }))
    expect(nomi()[0]).toContain("NGC 7000")
  })

  it("senza previsione le ore di posa sono un trattino e l'ordine e' solo per ore", async () => {
    const senza = { ...STANOTTE, state: "no_forecast" as const, exposure_s: null }
    await montaDashboard({ altre: progetti([{ ...IC, tonight: senza }]) })
    const c = await carta()
    expect(c.getByText("\u2014")).toBeDefined()
    expect(c.getByText("serve la previsione")).toBeDefined()
    expect(c.queryByRole("tab", { name: "Meglio stanotte" })).toBeNull()
  })

  it("un corpo mobile non ha cielo da dire: trattini, non zeri", async () => {
    const senza = {
      ...STANOTTE,
      state: "no_place" as const,
      transit: null,
      moon_deg: null,
      visible_s: null,
      exposure_s: null,
    }
    await montaDashboard({ altre: progetti([{ ...IC, tonight: senza }]) })
    const c = await carta()
    expect(c.getAllByText("—")).toHaveLength(3)
  })

  it("senza progetti in corso la carta non c'e'", async () => {
    await montaDashboard({ altre: progetti([ATTESA]) })
    await screen.findByText("Ore di posa stanotte")
    expect(screen.queryByText("Progetti in corso")).toBeNull()
  })

  it("finita la prima scansione chiede una volta quali progetti sono finiti", async () => {
    // [T] Dashboard.dc.html 21-24: Tutti finiti, Scelgo io verso Da confermare, Decido dopo
    await montaDashboard({
      altre: {
        "/api/v1/projects": {
          stato: 200,
          corpo: { projects: [], home_site: "Cima Ekar", offers: { asked: 5, later: false } },
        },
        "/api/v1/projects/offers/finished": { stato: 200, corpo: { asked: 0, later: false } },
      },
    })
    const c = within(await screen.findByRole("region", { name: "Prima scansione finita" }))
    expect(
      c.getByText(
        "5 oggetti ripresi. Finito resta in Archivio; In corso diventa un progetto, con le ore fatte. Si chiede una volta.",
      ),
    ).toBeDefined()
    expect(c.getByRole("link", { name: "Scelgo io ↗" }).getAttribute("href")).toBe(
      "/da-confermare#finiti",
    )
    fireEvent.click(c.getByRole("button", { name: "Tutti finiti" }))
    await waitFor(() =>
      expect(scritture().some((s) => s.url.includes("/projects/offers/finished"))).toBe(true),
    )
  })

  it("dopo Decido dopo la carta non c'e'", async () => {
    await montaDashboard({
      altre: {
        "/api/v1/projects": {
          stato: 200,
          corpo: { projects: [], home_site: "Cima Ekar", offers: { asked: 5, later: true } },
        },
      },
    })
    await screen.findByText("Ore di posa stanotte")
    expect(screen.queryByText("Prima scansione finita")).toBeNull()
  })

  it("sul telefono la riga dice ore, transito e Luna in una frase", async () => {
    await montaDashboard({ altre: progetti([IC]), larga: 390 })
    expect(
      await screen.findByText(
        "14 h 20 di 20 h · transito 22:10 · 74° dalla Luna · ore di posa stanotte",
      ),
    ).toBeDefined()
  })
})
