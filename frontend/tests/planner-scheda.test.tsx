// @vitest-environment jsdom
/**
 * La **scheda** dell'oggetto scelto nel Planner (tavola v84 Planner 62-98) e sotto la carta la sua
 * notte e il suo anno (CieloNotte 1016-1037): curve, righe, mesi buoni, come arrivano dal backend.
 * Poi Pianifica, che apre l'Inquadratura, e l'ingresso dai Progetti (`?p=`).
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"

import type { PlannerObject } from "../src/api/planner"
import { pulisci } from "./banco"
import { CAMPO, RIG, crea } from "./banco-planner"
import { OGGETTO, apriPlanner, rigaDellaLista } from "./planner-pagina-banco"
import { riga as rigaDelProgetto } from "./progetti-banco"

beforeEach(() => {
  vi.stubGlobal(
    "ResizeObserver",
    class {
      constructor(private cb: ResizeObserverCallback) {}
      observe() {
        this.cb(
          [{ contentRect: { width: 800, height: 600 } } as ResizeObserverEntry],
          this as unknown as ResizeObserver,
        )
      }
      disconnect() {}
    },
  )
})
afterEach(pulisci)

const parametro = (k: string) => new URLSearchParams(window.location.search).get(k)
const scheda = () => screen.findByRole("complementary", { name: "Scheda di M 31" })
const notte = () => screen.findByRole("region", { name: "Stanotte · M 31" })
const anno = () => screen.findByRole("region", { name: "Periodo migliore" })
/** A card's label/value rows: the label span and the value after it. */
const valore = (dentro: HTMLElement, etichetta: string) =>
  within(dentro).getByText(etichetta).nextElementSibling?.textContent

/** The Planner on M 31 with the object the test gives. */
async function suM31(o: Partial<PlannerObject> = {}, formato = "desktop") {
  await apriPlanner(`/planner?formato=${formato}&sel=m-31`, {
    "/api/v1/planner/object/m-31": { stato: 200, corpo: { ...OGGETTO, ...o } },
  })
}

describe("la scheda dell'oggetto", () => {
  it("tipo, nome, catalogo, le mie riprese, il piu' alto e la curva della notte", async () => {
    await suM31()
    const s = await scheda()
    expect(within(s).getByText("galassia · Andromeda")).toBeDefined()
    expect(within(s).getByText("M 31")).toBeDefined()
    expect(within(s).getByText("Galassia di Andromeda")).toBeDefined()
    expect(within(s).getByText("magnitudine 3,4 · grande 3,2°")).toBeDefined()
    expect(within(s).getByText("Le mie riprese")).toBeDefined()
    expect(within(s).getByText("2 h")).toBeDefined()
    expect(within(s).getByText("120 frame · 3 produzioni")).toBeDefined()
    expect(within(s).getByText("72°")).toBeDefined()
    expect(within(s).getByText("alto alle 01:10, verso sud")).toBeDefined()
    expect(valore(s, "Più alto stanotte")).toBe("72° alle 01:10")
    expect(valore(s, "Sopra i 30° col buio")).toBe("21:00–04:00")
    const curva = within(s).getByRole("img", { name: /^Altezza lungo la notte: .* i 30°$/ })
    // the dark from 20:48 to 05:48 over the track's 19:00-05:00, 300 wide
    const buio = curva.querySelector("rect")
    expect(Number(buio?.getAttribute("x"))).toBeCloseTo(54, 0)
    expect(Number(buio?.getAttribute("width"))).toBeCloseTo(246 + 24, 0)
    const [orizzonte, soglia] = [...curva.querySelectorAll("line")]
    expect(orizzonte?.getAttribute("y1")).toBe("81")
    expect(soglia?.getAttribute("y1")).toBe("54")
    expect(curva.querySelector("path")?.getAttribute("d")).toMatch(
      /^M0\.0 70\.2L30\.0 63\.0L60\.0 54\.0/,
    )
    // every third whole hour under the curve
    expect([...(curva.nextElementSibling?.children ?? [])].map((o) => o.textContent)).toEqual([
      "19",
      "22",
      "01",
      "04",
    ])
    const archivio = within(s).getByRole("link", { name: "Archivio ↗" })
    expect(archivio.getAttribute("href")).toBe("/archivio?q=M%2031")
    expect(archivio.className).toBe("al-bottone al-bottone--tenue al-bottone--piccolo")
    expect(within(s).getByRole("button", { name: "Pianifica" }).className).toBe(
      "al-bottone al-bottone--pieno al-bottone--piccolo",
    )
  })

  it("un oggetto che non sale: niente piu' alto, mai sopra la soglia, niente archivio", async () => {
    await suM31({
      row: rigaDellaLista({ shot: null, magnitude: null, size_arcmin: 30, common_name: null }),
      highest: { at: "2026-10-01T01:10:00+02:00", altitude_deg: -4, azimuth_deg: 0, toward: "n" },
      window: null,
      transit: null,
      track: [],
    })
    const s = await scheda()
    expect(within(s).getByText("grande 30′")).toBeDefined()
    expect(within(s).getAllByText("resta sotto l'orizzonte")).toHaveLength(2)
    expect(within(s).getByText("—")).toBeDefined()
    expect(valore(s, "Più alto stanotte")).toBe("resta sotto l'orizzonte")
    expect(valore(s, "Sopra i 30° col buio")).toBe("mai")
    expect(within(s).queryByRole("img")).toBeNull()
    expect(within(s).queryByText("Le mie riprese")).toBeNull()
    expect(within(s).queryByRole("link")).toBeNull()
    // no track: no night card, the year stays
    expect(screen.queryByRole("region", { name: "Stanotte · M 31" })).toBeNull()
    expect(await anno()).toBeDefined()
  })

  it("il cielo in preparazione: trattini, non 'sotto l'orizzonte'", async () => {
    await suM31({ state: "pending", highest: null, window: null, transit: null })
    const s = await scheda()
    expect(valore(s, "Più alto stanotte")).toBe("—")
    expect(valore(s, "Sopra i 30° col buio")).toBe("—")
    const n = await notte()
    for (const r of ["Finestra utile", "Più alto col buio", "Passa al meridiano"])
      expect(valore(n, r)).toBe("—")
  })

  it("riprese senza durata, una produzione, piccolo sotto i dieci primi", async () => {
    await suM31({
      row: rigaDellaLista({
        size_arcmin: 5.5,
        magnitude: 11.24,
        shot: { frames: 4, integration_s: 0, untimed: 4, productions: 1 },
      }),
    })
    const s = await scheda()
    expect(within(s).getByText("magnitudine 11,2 · grande 5,5′")).toBeDefined()
    expect(within(s).getByText("senza durata")).toBeDefined()
    expect(within(s).getByText("4 frame · 1 produzione")).toBeDefined()
  })

  it("la x chiude la scheda e toglie l'oggetto dall'indirizzo", async () => {
    await suM31()
    fireEvent.click(within(await scheda()).getByRole("button", { name: "Chiudi la scheda" }))
    await waitFor(() => expect(parametro("sel")).toBeNull())
    expect(screen.queryByRole("complementary", { name: "Scheda di M 31" })).toBeNull()
    expect(screen.queryByRole("region", { name: "Stanotte · M 31" })).toBeNull()
  })

  it("al telefono la scheda sta sulla carta, coi bottoni grandi", async () => {
    await suM31({}, "telefono")
    const s = await scheda()
    expect(within(s).getByRole("button", { name: "Pianifica" }).className).toBe(
      "al-bottone al-bottone--pieno ",
    )
    expect((await notte()).getAttribute("data-col")).toBeNull()
  })
})

describe("la notte e l'anno sotto la carta", () => {
  it("la notte: ore, curva con orizzonte, finestra e meridiano, legenda, righe", async () => {
    await suM31()
    const n = await notte()
    expect(n.getAttribute("data-col")).toBe("8")
    expect(within(n).getByText("altezza da Cima Ekar dalle 19:00 alle 05:00")).toBeDefined()
    expect(within(n).getByRole("link", { name: "Meteo di stanotte ↗" }).getAttribute("href")).toBe(
      "/meteo",
    )
    expect(within(n).getByText("6 h 20")).toBeDefined()
    expect(within(n).getByText("visibili sopra i 30° col buio")).toBeDefined()
    for (const g of ["90°", "60°", "0°"]) expect(within(n).getByText(g)).toBeDefined()
    const curva = within(n).getByRole("img", { name: "Altezza di M 31 lungo la notte" })
    const percorsi = [...curva.querySelectorAll("path")]
    expect(percorsi.map((p) => p.getAttribute("stroke") ?? p.getAttribute("fill"))).toEqual([
      "var(--traccia)",
      "var(--tenue)",
      "var(--accento)",
    ])
    expect(percorsi[0]?.getAttribute("d")).toMatch(/^M0 200L0\.0 172\.6L60\.0 172\.6/)
    expect(percorsi[0]?.getAttribute("d")).toMatch(/L600 200Z$/)
    // the useful stretch starts at 21:00, x 120
    expect(percorsi[2]?.getAttribute("d")).toMatch(/^M120\.0 126\.3/)
    const linee = [...curva.querySelectorAll("line")]
    expect(linee).toHaveLength(3)
    expect(linee[2]?.getAttribute("x1")).toBe(String(((6 * 60 + 10) / 600) * 600))
    expect(within(n).getByText("sopra i 30° col buio, con l'orizzonte di Cima Ekar")).toBeDefined()
    expect(within(n).getByText("il resto della notte")).toBeDefined()
    expect(within(n).getByText("orizzonte del sito")).toBeDefined()
    expect(within(n).getByText("meridiano, 01:10: la montatura gira")).toBeDefined()
    expect(within(n).getByText("buio astronomico")).toBeDefined()
    expect(valore(n, "Finestra utile")).toBe("21:00–04:00")
    expect(valore(n, "Più alto col buio")).toBe("72° alle 01:10, verso sud")
    expect(valore(n, "Luna, per il filtro")).toBe("62% · a 95° · ✓ larga · ✓ OIII · ✕ stretta")
    expect(valore(n, "Buio astronomico")).toBe("20:48–05:48")
    expect(valore(n, "Passa al meridiano")).toBe("01:10 · 72° verso sud")
  })

  it("senza orizzonte, finestra, meridiano e Luna: le righe lo dicono", async () => {
    const piatta = OGGETTO.track.map((p) => ({ ...p, horizon_deg: null }))
    await suM31({
      track: piatta,
      window: null,
      transit: null,
      highest: { at: "2026-10-01T01:10:00+02:00", altitude_deg: 0, azimuth_deg: 0, toward: "n" },
      row: rigaDellaLista({ moon_deg: null, visible_min: 0 }),
    })
    const n = await notte()
    expect(within(n).queryByText("orizzonte del sito")).toBeNull()
    // no horizon of the site: the legend does not name one (#137)
    expect(within(n).getByText("sopra i 30° col buio")).toBeDefined()
    expect(within(n).queryByText(/^meridiano/)).toBeNull()
    expect(
      within(n)
        .getByRole("img", { name: "Altezza di M 31 lungo la notte" })
        .querySelectorAll("path"),
    ).toHaveLength(1)
    expect(valore(n, "Finestra utile")).toBe("nessuna stanotte")
    expect(valore(n, "Più alto col buio")).toBe("resta sotto l'orizzonte")
    expect(valore(n, "Luna, per il filtro")).toBe("—")
    expect(valore(n, "Passa al meridiano")).toBe("non stanotte")
    expect(within(n).getAllByText("—").length).toBeGreaterThan(0)
  })

  it("l'anno: il periodo, le ore sopra ogni mese, il mese di stanotte contornato", async () => {
    await suM31()
    const a = await anno()
    expect(a.getAttribute("data-col")).toBe("4")
    expect(
      within(a).getByText(
        /^ore sopra i 30° col buio, il 15 di ogni mese · ✓ mese buono: almeno 3 h e il 67%/,
      ),
    ).toBeDefined()
    expect(within(a).getByText("Ad ottobre")).toBeDefined()
    const barre = within(a).getByRole("img", {
      name: /^Ore per mese: gen 1 h, feb 1 h,.* ott 6 h,/,
    })
    const colonne = [...barre.children] as HTMLElement[]
    expect(colonne.map((c) => c.firstElementChild?.textContent)).toEqual([
      ...Array(9).fill("1 h"),
      "6 h",
      "1 h",
      "1 h",
    ])
    const barra = (i: number) => colonne[i]?.lastElementChild as HTMLElement
    expect(barra(9).style.background).toBe("var(--accento)")
    expect(barra(0).style.background).toBe("var(--traccia)")
    expect(barra(9).style.height).toBe("max(3%, min(100%, 40%))")
    expect(barra(8).style.boxShadow).toBe("0 0 0 2px var(--testo)")
    expect(barra(9).style.boxShadow).toBe("none")
    const nomi = [...(barre.nextElementSibling?.children ?? [])] as HTMLElement[]
    expect(nomi[9]?.textContent).toBe("ott✓")
    expect(nomi[8]?.style.fontWeight).toBe("600")
    expect(nomi[7]?.style.fontWeight).toBe("400")
    expect(within(a).getByText("Il mese contornato è settembre, quello di stanotte.")).toBeDefined()
  })

  it("il periodo: da un mese a un altro, tutto l'anno, nessun mese; un mese senza ore", async () => {
    await suM31({ best_from: 9, best_to: 11 })
    expect(within(await anno()).getByText("Da settembre a novembre")).toBeDefined()
    pulisci()
    await suM31({ best_from: null, best_to: null })
    expect(within(await anno()).getByText("Tutto l'anno")).toBeDefined()
    pulisci()
    const mesi = OGGETTO.months.map((m, i) => ({
      ...m,
      good: false,
      visible_s: i === 0 ? 0 : m.visible_s,
    }))
    await suM31({ best_from: null, best_to: null, months: mesi, night: null })
    const a = await anno()
    expect(within(a).getByText("Nessun mese con 3 ore")).toBeDefined()
    expect(within(a).queryByText(/^Il mese contornato/)).toBeNull()
    const barre = within(a).getByRole("img", { name: /^Ore per mese/ })
    expect(barre.firstElementChild?.firstElementChild?.textContent).toBe("—")
  })

  it("con l'oggetto in Inquadratura le due carte prendono la riga intera", async () => {
    await apriPlanner("/planner?formato=desktop&sel=m-31&piano=m-31", {
      "/api/v1/planner/object/m-31": { stato: 200, corpo: OGGETTO },
      "/api/v1/gear": { stato: 200, corpo: { rigs: [RIG] } },
      "POST /api/v1/planner/object/m-31/frame": { stato: 200, corpo: CAMPO },
      "POST /api/v1/planner/object/m-31/create": { stato: 200, corpo: crea() },
      "/api/v1/planner/sensors": { stato: 200, corpo: { groups: [] } },
    })
    expect(await screen.findByRole("region", { name: "Il piano di M 31" })).toBeDefined()
    expect((await notte()).getAttribute("data-col")).toBe("12")
    expect((await anno()).getAttribute("data-col")).toBe("12")
    expect(screen.queryByRole("radiogroup", { name: "Cosa pianifichi" })).toBeNull()
  })
})

describe("Pianifica e l'ingresso dai Progetti", () => {
  const INQUADRA = {
    "/api/v1/gear": { stato: 200, corpo: { rigs: [RIG] } },
    "POST /api/v1/planner/object/m-31/frame": { stato: 200, corpo: CAMPO },
    "POST /api/v1/planner/object/m-31/create": { stato: 200, corpo: crea() },
    "/api/v1/planner/sensors": { stato: 200, corpo: { groups: [] } },
  }

  it("Pianifica apre l'Inquadratura dell'oggetto nell'indirizzo", async () => {
    await apriPlanner("/planner?formato=desktop&sel=m-31&setup=3", INQUADRA)
    fireEvent.click(within(await scheda()).getByRole("button", { name: "Pianifica" }))
    expect(await screen.findByRole("region", { name: "Il piano di M 31" })).toBeDefined()
    expect(parametro("piano")).toBe("m-31")
    expect(parametro("sel")).toBe("m-31")
    expect(parametro("setup")).toBeNull()
    expect(parametro("formato")).toBe("desktop")
  })

  it("?p= apre il piano del progetto sul suo setup, e se ne va dall'indirizzo", async () => {
    await apriPlanner("/planner?formato=desktop&p=7", {
      ...INQUADRA,
      "/api/v1/projects": {
        stato: 200,
        corpo: {
          projects: [
            rigaDelProgetto({ id: 7, catalog_slug: "m-31", rig_id: 3 }),
            rigaDelProgetto({ id: 8, catalog_slug: "m-42" }),
          ],
          home_site: "Casa",
          offers: { asked: 0, later: false },
        },
      },
    })
    await waitFor(() => expect(parametro("piano")).toBe("m-31"))
    expect(parametro("sel")).toBe("m-31")
    expect(parametro("setup")).toBe("3")
    expect(parametro("p")).toBeNull()
  })

  it("?p= di un progetto senza setup, o che non c'e' piu': solo la p se ne va", async () => {
    await apriPlanner("/planner?formato=desktop&p=7", {
      ...INQUADRA,
      "/api/v1/projects": {
        stato: 200,
        corpo: {
          projects: [rigaDelProgetto({ id: 7, catalog_slug: "m-31", rig_id: null })],
          home_site: "Casa",
          offers: { asked: 0, later: false },
        },
      },
    })
    await waitFor(() => expect(parametro("piano")).toBe("m-31"))
    expect(parametro("setup")).toBeNull()
    pulisci()
    await apriPlanner("/planner?formato=desktop&p=9", {
      "/api/v1/projects": {
        stato: 200,
        corpo: { projects: [], home_site: "Casa", offers: { asked: 0, later: false } },
      },
    })
    await waitFor(() => expect(parametro("p")).toBeNull())
    expect(parametro("sel")).toBeNull()
    expect(parametro("piano")).toBeNull()
  })
})
