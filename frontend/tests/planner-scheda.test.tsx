// @vitest-environment jsdom
/**
 * La **scheda** dell'oggetto scelto nel Planner (tavola v84 Planner 62-98), come arriva dal
 * backend. Poi Pianifica, che apre l'Inquadratura, e l'ingresso dai Progetti (`?p=`).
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
    // --piano-l is the variable the sheet's last rule on this class reads: another one piles them up
    const posti = [...(curva.nextElementSibling?.children ?? [])] as HTMLElement[]
    expect(new Set(posti.map((o) => o.style.getPropertyValue("--piano-l"))).size).toBe(4)
    const archivio = within(s).getByRole("link", { name: "Archivio ↗" })
    expect(archivio.getAttribute("href")).toBe("/archivio?q=M%2031")
    expect(archivio.className).toBe("al-bottone al-bottone--tenue")
    expect(within(s).getByRole("button", { name: "Pianifica" }).className).toBe(
      "al-bottone al-bottone--pieno",
    )
    // the board's panel over the sky, on the new sheet
    expect(s.className).toBe(
      "al-pannello al-pannello--sopra al-plan__strato-7 al-entra al-plan__blocco-11",
    )
  })

  it("un oggetto che non sale: niente piu' alto, mai sopra la soglia, niente archivio", async () => {
    await suM31({
      row: rigaDellaLista({ shot: null, magnitude: null, size_arcmin: 30, common_name: null }),
      highest: { at: "2026-10-01T01:10:00+02:00", altitude_deg: -4, azimuth_deg: 0, toward: "n" },
      windows: [],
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
  })

  it("dietro un tetto a meta' notte: i due tratti, uno dopo l'altro", async () => {
    await suM31({
      windows: [
        ["2026-09-30T21:00:00+02:00", "2026-09-30T23:12:00+02:00"],
        ["2026-10-01T02:30:00+02:00", "2026-10-01T04:00:00+02:00"],
      ],
    })
    expect(valore(await scheda(), "Sopra i 30° col buio")).toBe("21:00–23:12, 02:30–04:00")
  })

  it("il cielo in preparazione: trattini, non 'sotto l'orizzonte'", async () => {
    await suM31({ state: "pending", highest: null, windows: [], transit: null })
    const s = await scheda()
    expect(valore(s, "Più alto stanotte")).toBe("—")
    expect(valore(s, "Sopra i 30° col buio")).toBe("—")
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
  })

  it("al telefono la scheda sta sulla carta, a 18 dal bordo", async () => {
    await suM31({}, "telefono")
    const s = await scheda()
    expect(s.style.getPropertyValue("--plan-right")).toBe("var(--z-18)")
    expect(within(s).getByRole("button", { name: "Pianifica" })).toBeDefined()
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
    // [T] Planner 969 `pienoD`: the frame fills the window, no margins
    const telaio = document.querySelector<HTMLElement>(".al-c-telaio__blocco-2")
    expect([telaio?.dataset.pieno, telaio?.dataset.cornice]).toEqual(["si", undefined])
    fireEvent.click(screen.getByRole("button", { name: "← Cielo" }))
    await waitFor(() => expect(telaio?.dataset.cornice).toBe("si"))
    expect(telaio?.dataset.pieno).toBeUndefined()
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
