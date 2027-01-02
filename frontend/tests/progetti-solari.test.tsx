// @vitest-environment jsdom
/**
 * **Progetti, gruppo Sistema solare** (sistema-solare.md, "Salvato in Progetti"; tavola v139
 * Progetti `x.sol`): le righe senza ore, la scheda con cio' che il Planner ha salvato e il momento
 * migliore, Apri nel Planner, Elimina.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"

import type { ProgettoSolare } from "../src/api/progettiSolari"
import { nomeSolare, sottoSolare, vociSolari } from "../src/ProgettiSolariDati"
import { type Voce, adesso, cambia, pulisci, scritture } from "./banco"
import { apri, cartaDi, progetti, riga } from "./progetti-banco"

beforeEach(() => {
  // only the date: the day words are told from the clock
  vi.useFakeTimers({ toFake: ["Date"], now: new Date("2026-12-29T12:10:00+01:00") })
})
afterEach(() => {
  vi.useRealTimers()
  pulisci()
})

const URL = "/api/v1/solar-projects"
const si = (corpo: unknown): Voce => ({ stato: 200, corpo })

const GIOVE: ProgettoSolare = {
  id: 3,
  body: "jupiter",
  rig_id: 7,
  rig_title: "C9.25 · Mono 585",
  factor: 2.25,
  filter: "ir685",
  rotation_deg: 0,
  mosaic: null,
  created_at: "2026-12-28T20:00:00Z",
}
const LUNA: ProgettoSolare = {
  ...GIOVE,
  id: 2,
  body: "moon",
  factor: 1,
  filter: "none",
  rotation_deg: 12,
  mosaic: { overlap_pct: 25, whole: false, place: "Copernicus" },
}
const ZONA = { x0: -100, y0: -50, x1: 100, y1: 50 }

/** A body tonight: best at half past three. */
const corpo = (body: string, best: unknown) => ({
  state: "ready",
  body,
  at: "2026-12-29T12:10+01:00",
  site: "Casa",
  timezone: "Europe/Rome",
  min_altitude_deg: 30,
  tonight: { night: "2026-12-29", ends_at: "2026-12-30T06:50:00+00:00" },
  bodies: [],
  face: null,
  here: {
    altitude_deg: 10,
    azimuth_deg: 90,
    corrector: false,
    daylight: true,
    best,
    highest: { at: "2026-12-30T03:35+01:00", altitude_deg: 24, seeing: null },
    seeing_state: "no_key",
    days: [],
    curve: [],
    bands: [],
    red_spot: [],
    moons: [],
  },
})
const MEGLIO = {
  moment: { at: "2026-12-30T03:30+01:00", altitude_deg: 58, seeing: null },
  starts_at: "2026-12-29T23:33+01:00",
  ends_at: "2026-12-30T07:38+01:00",
  minutes: 485,
  low: false,
}

const porte = (solari: ProgettoSolare[], altre: Record<string, Voce> = {}) => ({
  "/planner/bodies/moon/frame": si({ mosaic: { cols: 2, rows: 3, count: 6, panels: [] } }),
  "/planner/bodies/moon": si(corpo("moon", MEGLIO)),
  "/planner/bodies/jupiter": si(corpo("jupiter", null)),
  [`GET ${URL}/2`]: si({ ...LUNA, zone: ZONA }),
  [URL]: si({ projects: solari }),
  ...altre,
})
const elenco = () => screen.findByRole("region", { name: "Elenco dei progetti" })
const parametro = (k: string) => new URLSearchParams(window.location.search).get(k)

describe("le parole", () => {
  it("il nome lo distingue dagli altri dello stesso corpo", () => {
    const intero = { overlap_pct: 20, whole: true, place: null }
    expect(nomeSolare(GIOVE)).toBe("Giove · IR 685")
    expect(nomeSolare({ ...GIOVE, filter: "none" })).toBe("Giove")
    expect(nomeSolare(LUNA)).toBe("Luna · Copernicus")
    expect(nomeSolare({ ...LUNA, mosaic: { ...intero, whole: false } })).toBe("Luna · una zona")
    expect(nomeSolare({ ...LUNA, mosaic: intero, filter: "r" })).toBe("Luna · mosaico · R")
    expect(nomeSolare({ ...LUNA, body: "sun", mosaic: null })).toBe("Sole · Luce bianca")
    expect(nomeSolare({ ...LUNA, body: "sun", mosaic: intero, filter: "ha" })).toBe(
      "Sole · mosaico · Hα",
    )
  })

  it("sotto il setup, la barlow e la rotazione, se ci sono", () => {
    expect(sottoSolare(GIOVE)).toBe("barlow 2,25×")
    expect(sottoSolare({ ...GIOVE, factor: 0.5, rotation_deg: 90 })).toBe(
      "riduttore 0,5× · rotazione 90°",
    )
    expect(sottoSolare({ ...GIOVE, factor: 1 })).toBe("")
  })

  it("il mosaico intero ha il nome del suo corpo", () => {
    const mosaic = { overlap_pct: 20, whole: true, place: null }
    const mosaico = (p: ProgettoSolare) => vociSolari(p, null).find((v) => v.l === "Mosaico")
    expect(mosaico({ ...LUNA, mosaic })).toEqual({
      l: "Mosaico",
      v: "Luna intera",
      s: "20% di sovrapposizione",
    })
    expect(mosaico({ ...LUNA, body: "sun", mosaic })?.v).toBe("Disco intero")
    expect(mosaico(GIOVE)).toBeUndefined()
  })
})

describe("il gruppo", () => {
  it("sta in fondo, senza ore, e si cerca per nome", async () => {
    progetti([riga()], { porte: porte([GIOVE, LUNA]) })
    await apri()
    const l = await elenco()
    expect(within(l).getByText("SISTEMA SOLARE · 2")).toBeDefined()
    expect(screen.getByText("3 progetti, 1 in corso")).toBeDefined()
    // la scheda aperta e' il primo progetto del cielo profondo
    await cartaDi("M 42")
    const luna = within(l).getByText("Luna · Copernicus").closest("a") as HTMLElement
    expect(luna.textContent).toBe("◐Luna · CopernicusC9.25 · Mono 585rotazione 12°")
    const cerca = within(l).getByRole("searchbox", { name: "Cerca un progetto" })
    fireEvent.change(cerca, { target: { value: " coper" } })
    expect(within(l).getByText("SISTEMA SOLARE · 1")).toBeDefined()
    expect(within(l).queryByText(/^Nessun risultato/)).toBeNull()
    fireEvent.change(cerca, { target: { value: "zzz" } })
    expect(within(l).getByText("Nessun risultato per «zzz».")).toBeDefined()
  })

  it("l'ordine per nome li mette in alfabeto; se no, l'ultimo salvato in cima", async () => {
    progetti([], { porte: porte([LUNA, GIOVE]) })
    await apri()
    const l = await elenco()
    const nomi = () =>
      within(l)
        .getAllByText(/^(Luna|Giove) · /)
        .map((n) => n.textContent)
    expect(nomi()).toEqual(["Luna · Copernicus", "Giove · IR 685"])
    fireEvent.change(within(l).getByRole("combobox"), { target: { value: "nome" } })
    expect(nomi()).toEqual(["Giove · IR 685", "Luna · Copernicus"])
  })
})

describe("la scheda", () => {
  it("dice cosa e' salvato, quanti pannelli e quando e' meglio; si apre nel Planner", async () => {
    progetti([riga()], { porte: porte([GIOVE, LUNA]) })
    await apri("/progetti?s=2&nuovo=1")
    const c = await cartaDi("Luna · Copernicus")
    await within(c).findByText("6 pannelli su 2 × 3 · 25% di sovrapposizione")
    expect(within(c).getByText("Una zona · Copernicus")).toBeDefined()
    expect(within(c).getByText("C9.25 · Mono 585")).toBeDefined()
    expect(within(c).getByText("Nessun filtro")).toBeDefined()
    expect(within(c).getByText("12°")).toBeDefined()
    expect(within(c).getByText("Stanotte, 03:30")).toBeDefined()
    expect(within(c).getByText(/^Stanotte, a 58° sull'orizzonte/)).toBeDefined()
    expect(scritture().at(-1)?.corpo).toMatchObject({
      at: "2026-12-30T03:30+01:00",
      rig_id: 7,
      mosaic: { zone: ZONA, overlap_pct: 25 },
    })
    expect(within(c).getByRole("link", { name: "Apri nel Planner ↗" }).getAttribute("href")).toBe(
      "/planner?corpo=body:moon&progetto=2",
    )
    // una scheda sola: quella del cielo profondo lascia il posto
    expect(screen.queryByRole("region", { name: "M 42" })).toBeNull()
    fireEvent.click(within(await elenco()).getByText("M 42"))
    await cartaDi("M 42")
    expect(parametro("s")).toBeNull()
  })

  it("un corpo che resta basso, un setup sparito", async () => {
    progetti([], { porte: porte([{ ...GIOVE, rig_id: null, rig_title: null }]) })
    await apri()
    const c = await cartaDi("Giove · IR 685")
    await within(c).findByText("Nessun momento buono")
    expect(within(c).getByText("Setup non disponibile")).toBeDefined()
    expect(within(c).getByText("Barlow")).toBeDefined()
    expect(within(c).getByText("2,25×")).toBeDefined()
    expect(scritture()).toEqual([])
  })

  it("senza sito di casa dice cosa serve", async () => {
    const senza = { ...corpo("jupiter", null), state: "no_site", here: null }
    progetti([], { porte: porte([GIOVE], { "/planner/bodies/jupiter": si(senza) }) })
    await apri()
    await within(await cartaDi("Giove · IR 685")).findByText("serve il sito di casa")
  })

  it("Elimina chiede, e poi lo toglie", async () => {
    progetti([riga()], {
      porte: porte([GIOVE, LUNA], { [`DELETE ${URL}/2`]: { stato: 500, corpo: {} } }),
    })
    await apri("/progetti?s=2")
    const c = await cartaDi("Luna · Copernicus")
    fireEvent.click(within(c).getByRole("button", { name: "Elimina" }))
    const chiede = await within(c).findByRole("alertdialog", { name: "Eliminare il progetto?" })
    expect(chiede.textContent).toContain("Il progetto sparisce.")
    fireEvent.click(within(chiede).getByText("Annulla"))
    expect(within(c).queryByRole("alertdialog")).toBeNull()
    fireEvent.click(within(c).getByRole("button", { name: "Elimina" }))
    const ancora = await within(c).findByRole("alertdialog")
    fireEvent.click(within(ancora).getByText("Elimina"))
    await within(ancora).findByText(/^Non eliminato/)
    cambia({
      ...adesso(),
      [`DELETE ${URL}/2`]: si({ project_id: 2 }),
      [URL]: si({ projects: [GIOVE] }),
    })
    fireEvent.click(within(ancora).getByText("Riprova"))
    await waitFor(() => expect(parametro("s")).toBeNull())
    await cartaDi("M 42")
    await waitFor(async () =>
      expect(within(await elenco()).getByText("SISTEMA SOLARE · 1")).toBeDefined(),
    )
  })
})
