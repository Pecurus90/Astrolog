// @vitest-environment jsdom
/**
 * The **Sun in the Dashboard** (sole.md): on the other side of the Moon's card, NOAA's activity,
 * the disc of today with its regions numbered, the Kp of three days and the aurora, and what the
 * card says when a piece is missing.
 */
import { fireEvent, screen, within } from "@testing-library/react"
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"

import { pulisci, violazioni } from "./banco"
import { montaDashboard } from "./dashboard-banco"

beforeEach(() => {
  vi.stubGlobal(
    "URL",
    Object.assign(URL, { createObjectURL: () => "blob:sole", revokeObjectURL: () => undefined }),
  )
})
afterEach(pulisci)

const regione = (number: number, spots: number, altro = {}) => ({
  number,
  spots,
  is_complex: false,
  is_new: false,
  latitude: 7,
  longitude: 156,
  ...altro,
})
const casella = (
  starts_at: string,
  kp: number | null,
  kp_level: string | null,
  night: boolean,
) => ({
  starts_at,
  kp,
  kp_level,
  night,
})
const CARTA = {
  stale_since: null,
  sky: {
    rises_at: "2026-09-30T07:11:20+02:00",
    sets_at: "2026-09-30T18:58:03+02:00",
    always: null,
  },
  day: { day: "2026-09-29", spots: 16, groups: 7, wolf: 86, flux: 111 },
  flare_activity: "moderate",
  flare: { flare_class: "M1.2", at: "2026-09-30T14:05:00+02:00" },
  regions: [
    regione(4600, 1),
    regione(4601, 6, { is_complex: true, is_new: true }),
    regione(4597, 3, { is_complex: null }),
  ],
  kp_now: { kp: 2, kp_level: "quiet" },
  days: ["2026-09-30", "2026-10-01", "2026-10-02"],
  slots: [
    casella("2026-09-29T23:00:00+02:00", 2, "quiet", true),
    casella("2026-09-30T02:00:00+02:00", 4, "active", true),
    casella("2026-09-30T05:00:00+02:00", 5, "storm", false),
    casella("2026-09-30T08:00:00+02:00", null, null, false),
  ],
  aurora: { chance: "unlikely", needs_kp: 8, kp: 3, night: null },
}
const FOTO = {
  at: "2026-09-30T08:51:22Z",
  url: "/api/v1/planner/sun/white/picture?at=1",
  disc_fraction: 0.5,
  credit: "SDO",
  axis_deg: 3,
  regions: [
    { number: 4601, west: -0.5, south: 0.25 },
    { number: 4600, west: 0.1, south: -0.2 },
  ],
}

/** The Dashboard with this answer about the Sun, on the Sun's side of the card. */
async function apri(corpo: unknown, { stato = 200, foto = 200, file = 200, stanotte = {} } = {}) {
  await montaDashboard({
    stanotte,
    altre: {
      "/api/v1/sun/activity": { stato, corpo },
      "/api/v1/planner/sun/white/picture": { stato: file, corpo: "png" },
      "/api/v1/planner/sun/ha/picture": { stato: 200, corpo: "png" },
      "/api/v1/planner/sun/white": { stato: foto, corpo: FOTO },
      "/api/v1/planner/sun/ha": {
        stato: foto,
        corpo: { ...FOTO, credit: "GONG", url: "/api/v1/planner/sun/ha/picture?at=1" },
      },
    },
  })
  const scelta = await screen.findByRole("tablist", { name: "Luna o Sole" })
  fireEvent.click(within(scelta).getByRole("tab", { name: "Sole" }))
}
const carta = (campi = {}) => ({ status: "ok", card: { ...CARTA, ...campi } })
const pillole = () => {
  const lato = screen.getByText("Il Sole oggi").closest(".al-dash__colonna-4")
  return [...(lato?.querySelectorAll(".al-a-capo .al-pillola") ?? [])].map((p) => p.textContent)
}

describe("il Sole nella Dashboard", () => {
  it("l'attivita', le macchie contate, le pillole, l'alba e il tramonto di oggi", async () => {
    await apri(carta())
    expect(await screen.findByText("Attività moderata")).toBeDefined()
    expect(screen.getByText("macchie").previousElementSibling?.textContent).toBe("16")
    expect(screen.getByText("sorge 07:11 · tramonta 18:58")).toBeDefined()
    expect(pillole()).toEqual([
      "in 7 regioni, il 29 settembre",
      "numero di Wolf 86",
      "flusso solare 111",
      "brillamento M1.2 alle 14:05",
    ])
    expect(screen.getByRole("link", { name: "Il Sole nel Planner" }).getAttribute("href")).toBe(
      "/planner?corpo=body%3Asun",
    )
    // the Moon stays under it, unseen
    const luna = screen.getByText("La Luna stanotte").closest(".al-dash__colonna-4")
    expect(luna?.getAttribute("data-mostra")).toBe("false")
  })

  it("una sola macchia, un brillamento di ieri, il Sole che non tramonta", async () => {
    await apri(
      carta({
        day: { day: "2026-09-29", spots: 1, groups: 1, wolf: 11, flux: null },
        flare: { flare_class: "C2.0", at: "2026-09-29T22:05:00+02:00" },
        sky: { rises_at: null, sets_at: null, always: "up" },
      }),
    )
    expect((await screen.findByText("macchia")).previousElementSibling?.textContent).toBe("1")
    expect(screen.getByText("oggi non tramonta")).toBeDefined()
    expect(pillole()).toEqual([
      "in 1 regione, il 29 settembre",
      "numero di Wolf 11",
      "brillamento C2.0 ieri alle 22:05",
    ])
  })

  it("senza macchie contate il numero grande e' quello di Wolf, detto una volta", async () => {
    await apri(
      carta({
        day: { day: "2026-09-29", spots: null, groups: null, wolf: 86, flux: 111 },
        regions: [],
        flare: null,
        flare_activity: null,
      }),
    )
    expect((await screen.findByText("numero di Wolf")).previousElementSibling?.textContent).toBe(
      "86",
    )
    expect(pillole()).toEqual(["il 29 settembre", "flusso solare 111"])
    expect(screen.getByText("Regioni non disponibili.")).toBeDefined()
    expect(screen.getByText("Attività non disponibile")).toBeDefined()
  })

  it("un Sole senza macchie, e la notte polare", async () => {
    await apri(
      carta({
        day: { day: "2026-09-29", spots: 0, groups: 0, wolf: 0, flux: 70 },
        regions: [],
        sky: { rises_at: null, sets_at: null, always: "down" },
      }),
    )
    expect(await screen.findByText("Nessuna macchia sul disco.")).toBeDefined()
    expect(screen.getByText("oggi non sorge")).toBeDefined()
  })

  it("le regioni in elenco coi numeri del disco, nel loro posto; dietro il bordo nessun segno", async () => {
    await apri(carta())
    const disco = await screen.findByRole("img", { name: "Il disco del Sole oggi" })
    await vi.waitFor(() => expect(disco.querySelectorAll("text")).toHaveLength(2))
    expect(
      [...disco.querySelectorAll("text")].map((s) => [
        s.textContent,
        s.parentElement?.getAttribute("transform"),
      ]),
    ).toEqual([
      ["1", "translate(10 -20)"],
      ["2", "translate(-50 25)"],
    ])
    expect(screen.getByText("1 · regione 4600").nextElementSibling?.textContent).toBe(
      "1 macchia · semplice",
    )
    expect(screen.getByText("2 · regione 4601").nextElementSibling?.textContent).toBe(
      "6 macchie · complessa · appena comparsa",
    )
    expect(screen.getByText("3 · regione 4597").nextElementSibling?.textContent).toBe("3 macchie")
    // the disc fills its circle and is turned by the axis
    const foto = disco.querySelector("image")
    expect(foto?.getAttribute("width")).toBe("400")
    expect(foto?.parentElement?.getAttribute("transform")).toBe("rotate(-3)")
    expect(screen.getByText("SDO · 30 set 2026, 08:51 UTC")).toBeDefined()
  })

  it("la foto in luce bianca o in H-alfa, qui con le protuberanze oltre il bordo", async () => {
    await apri(carta())
    const disco = await screen.findByRole("img", { name: "Il disco del Sole oggi" })
    const ritaglio = () => disco.querySelector("clipPath circle")?.getAttribute("r")
    await vi.waitFor(() => expect(ritaglio()).toBe("100"))
    fireEvent.click(screen.getByRole("tab", { name: "Hα" }))
    expect(await screen.findByText(/^GONG/)).toBeDefined()
    // as far as the picture goes: half its side
    await vi.waitFor(() => expect(ritaglio()).toBe("200"))
  })

  it("la foto che manca si dice", async () => {
    await apri(carta(), { foto: 504 })
    expect(await screen.findByText("Foto del Sole non disponibile.")).toBeDefined()
    expect(screen.getByText("1 · regione 4600")).toBeDefined()
  })

  it("il file della foto che non arriva si dice, senza ringraziare chi l'ha fatta", async () => {
    await apri(carta(), { file: 502 })
    expect(await screen.findByText("Foto del Sole non disponibile.")).toBeDefined()
    expect(screen.queryByText(/^SDO/)).toBeNull()
  })

  it("senza i numeri del giorno nessun numero grande, e l'elenco dice perche'", async () => {
    await apri(carta({ day: null, regions: [] }))
    expect(await screen.findByText("Regioni non disponibili.")).toBeDefined()
    expect(screen.queryByText("macchie")).toBeNull()
  })

  it("il Kp di adesso e le sue barre: piene di notte, col segno da attivo in su, vuote se non si sa", async () => {
    await apri(carta())
    const titolo = (await screen.findByText("Effetti sulla notte")).parentElement
    expect(titolo?.querySelector(".al-pillola")?.textContent).toContain("Kp 2 · quieto")
    const barre = screen.getByRole("img", { name: "Il Kp ogni tre ore, per tre giorni" })
    expect(
      [...barre.children].map((b) => [
        b.getAttribute("data-livello"),
        b.getAttribute("data-notte"),
        b.textContent,
      ]),
    ).toEqual([
      ["calmo", "si", ""],
      ["attivo", "si", "!"],
      ["tempesta", "no", "✕"],
      [null, null, ""],
    ])
    expect(barre.children[1]?.getAttribute("title")).toBe("02:00 · Kp 4 · attivo")
    expect((barre.children[2] as HTMLElement).style.getPropertyValue("--kp-h")).toMatch(/^63\.5/)
    for (const giorno of ["mer 30", "gio 1", "ven 2"])
      expect(screen.getByText(giorno)).toBeDefined()
  })

  it.each([
    [
      { chance: "unlikely", needs_kp: 8, kp: 3, night: null },
      "Aurora improbabile: da qui serve Kp 8.",
    ],
    [
      { chance: "possible", needs_kp: 0, kp: 4, night: "2026-10-02" },
      "Aurora possibile nella notte del 2 ottobre: Kp previsto 4, da qui basta 0.",
    ],
    [
      { chance: "never", needs_kp: null, kp: 3, night: null },
      "Aurora: da questa latitudine non si vede.",
    ],
    [
      { chance: "no_night", needs_kp: 0, kp: null, night: null },
      "Aurora: nei prossimi giorni il cielo non diventa buio.",
    ],
  ])("l'aurora da qui: %o", async (aurora, detto) => {
    await apri(carta({ aurora }))
    expect(await screen.findByText(detto)).toBeDefined()
  })

  it("senza Kp lo dice, e i dati fermi dicono da quando", async () => {
    await apri(
      carta({ slots: [], kp_now: null, aurora: null, stale_since: "2026-09-30T06:05:00+02:00" }),
    )
    expect(await screen.findByText("Kp non disponibile.")).toBeDefined()
    expect(screen.getByText("Dati di NOAA fermi alle 06:05 del 30 settembre.")).toBeDefined()
  })

  it.each([
    [{ status: null, card: null }, {}, "Dati del Sole in arrivo da NOAA."],
    [{ status: "ok", card: null }, {}, "Dati del Sole in arrivo da NOAA."],
    [
      { status: "unreachable", card: null },
      {},
      "Dati del Sole non disponibili: NOAA non risponde.",
    ],
    [
      { status: "ok", card: null },
      { stanotte: { night: null, moon: null } },
      "Il Sole si calcola col fuso orario del sito.",
    ],
    [
      { detail: { code: "x" } },
      { stato: 500 },
      "Dati del Sole non disponibili: AstroLog non risponde, riprova.",
    ],
  ])("la carta che non c'e' dice perche': %o %o", async (corpo, come, detto) => {
    await apri(corpo, come)
    expect(await screen.findByText(detto, {}, { timeout: 8000 })).toBeDefined()
  })

  it("si legge con un lettore di schermo", async () => {
    await apri(carta())
    const lato = (await screen.findByText("Il Sole oggi")).closest(".al-dash__colonna-4")
    if (!lato) throw new Error("manca il lato del Sole")
    expect(await violazioni(lato)).toEqual([])
  })
})
