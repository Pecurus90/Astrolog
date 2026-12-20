// @vitest-environment jsdom
/**
 * **Progetti sul telefono** (tavola v82, sotto i 700 px): l'elenco a linguette senza gruppi chiusi,
 * la scheda al posto dell'elenco con la freccia per tornare, le azioni in fondo e le misure del
 * telefono (`L` 302-303).
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"

import { pulisci, scritture } from "./banco"
import { type Campi, apri, cartaDi, progetti, riga, scheda } from "./progetti-banco"

const LARGO = window.innerWidth
beforeEach(() => {
  window.innerWidth = 500
})
afterEach(() => {
  pulisci()
  window.innerWidth = LARGO
})

const ATTESA = (id: number, nome: string): Campi =>
  riga({
    id,
    catalog_slug: nome,
    object_name: nome,
    common_name: null,
    group: "waiting",
    next_night: null,
    back_month: 3,
  })
const nomi = (dentro: HTMLElement) =>
  [...dentro.querySelectorAll(".al-prog__griglia-1 .al-prog__testo-8")].map((n) => n.textContent)

describe("l'elenco sul telefono", () => {
  it("lo scheletro e' una carta sola", async () => {
    progetti([riga()], {
      porte: {
        "/api/v1/projects": { stato: 200, corpo: {}, attesa: new Promise(() => undefined) },
      },
    })
    await apri()
    const stato = await waitFor(() => {
      const s = within(screen.getByRole("main"))
        .getAllByRole("status", { name: "Caricamento…" })
        .find((x) => x.querySelector(".al-c-scheletro__carta"))
      if (!s) throw new Error("scheletro della pagina")
      return s
    })
    // each measure at the nearest step of the sheet scale (Scheletro v139)
    expect([stato.dataset.griglia, stato.dataset.gap]).toEqual(["colonne-1", "s-4"])
    const carte = [...stato.querySelectorAll(".al-c-scheletro__carta")] as HTMLElement[]
    expect(carte.map((c) => `${c.dataset.col}|${c.dataset.h}`)).toEqual(["undefined|z-400"])
    expect(
      ([...stato.querySelectorAll(".al-c-scheletro__blocco-3")] as HTMLElement[]).map(
        (b) =>
          `${b.dataset.h}|${b.dataset.w}|${b.classList.contains("al-c-scheletro__tondo")}|${b.dataset.flex}`,
      ),
    ).toEqual([
      "s-4|z-80|false|undefined",
      "s-9|undefined|false|undefined",
      "s-9|undefined|false|undefined",
      "undefined|undefined|false|1",
    ])
    expect(stato.querySelector(".al-c-scheletro__gruppo .al-testo--tenue")?.textContent).toBe(
      "Caricamento…",
    )
  })

  it("vuoto: la carta ha il margine del telefono", async () => {
    progetti([])
    await apri()
    const vuoto = await screen.findByRole("region", { name: "Nessun progetto" })
    expect(vuoto.style.getPropertyValue("--carta-pad")).toBe("28px 20px")
  })

  it("linguette coi conti al posto delle teste, e niente scheda finche' non si sceglie", async () => {
    progetti([
      riga(),
      ATTESA(2, "M 101"),
      ATTESA(3, "M 102"),
      ATTESA(4, "M 103"),
      ATTESA(5, "M 104"),
    ])
    await apri()
    const l = await screen.findByRole("region", { name: "Elenco dei progetti" })
    expect(l.style.getPropertyValue("--carta-pad")).toBe("16px")
    expect(screen.queryByRole("region", { name: "M 42" })).toBeNull()
    expect(document.querySelector(".al-prog__riga-1")?.textContent).toBe("5 progetti, 1 in corso")
    expect(
      (document.querySelector(".al-prog__centro-1") as HTMLElement).style.gridTemplateColumns,
    ).toBe("minmax(0px, 1fr)")
    expect((document.querySelector(".al-prog__colonna-1") as HTMLElement).style.gap).toBe("12px")
    expect(l.querySelector(".al-prog__riga-4")).toBeNull()
    expect(within(l).getByRole("searchbox").className).toBe(
      "al-campo al-campo--tondo al-prog__blocco-2",
    )
    const linguette = within(within(l).getByRole("tablist", { name: "Gruppi" })).getAllByRole("tab")
    expect(linguette.map((x) => x.textContent)).toEqual([
      "In corso1",
      "In attesa4",
      "Fermi0",
      "Finiti0",
    ])
    expect(linguette.map((x) => x.getAttribute("aria-selected"))).toEqual([
      "true",
      "false",
      "false",
      "false",
    ])
    expect(nomi(l)).toEqual(["M 42"])
    fireEvent.click(linguette[1] as HTMLElement)
    expect(linguette.map((x) => x.getAttribute("aria-selected"))).toEqual([
      "false",
      "true",
      "false",
      "false",
    ])
    // the phone never closes a group
    expect(nomi(l)).toHaveLength(4)
    expect(within(l).queryByRole("link", { name: /Mostra/ })).toBeNull()
    fireEvent.click(linguette[2] as HTMLElement)
    expect(nomi(l)).toEqual([])
    expect(l.querySelector(".al-prog__blocco-9")?.textContent).toBe("Nessun progetto fermo.")
  })

  it("scegliere una riga apre la scheda in cima, e la freccia torna all'elenco", async () => {
    const su = vi.spyOn(window, "scrollTo").mockImplementation(() => undefined)
    progetti([riga()])
    await apri()
    const l = await screen.findByRole("region", { name: "Elenco dei progetti" })
    fireEvent.click(l.querySelector(".al-prog__griglia-1") as HTMLElement)
    const carta = await cartaDi()
    expect(su).toHaveBeenCalledWith({ top: 0 })
    expect(screen.queryByRole("region", { name: "Elenco dei progetti" })).toBeNull()
    expect(document.querySelector(".al-prog__riga-1")).toBeNull()
    const indietro = screen.getByRole("link", { name: "← Progetti" })
    expect(indietro.className).toBe("al-prog__riga-5")
    expect(carta.style.getPropertyValue("--carta-pad")).toBe("20px")
    fireEvent.click(indietro)
    expect(await screen.findByRole("region", { name: "Elenco dei progetti" })).toBeDefined()
    await waitFor(() => expect(window.location.search).toBe(""))
  })
})

describe("la scheda sul telefono", () => {
  async function apriScheda(r: Campi = riga(), campi: Campi = {}) {
    progetti([r], { schede: { 1: scheda(r, campi) } })
    await apri("/progetti?p=1")
    return cartaDi()
  }

  it("il nome piu' piccolo, le azioni in fondo e il menu che si apre in su", async () => {
    const carta = await apriScheda(riga({ goal_reached: true, done_pct: 100 }))
    expect((carta.querySelector(".al-prog__testo-12") as HTMLElement).style.fontSize).toBe("30px")
    expect(carta.querySelector(".al-prog__riga-6 .al-prog__riga-18")).toBeNull()
    // inside the card, the old sheet's region (Carta on a page not yet moved)
    const azioni = (carta.querySelector(".foglio-vecchio") ?? carta).lastElementChild as HTMLElement
    expect(azioni.className).toBe("al-prog__riga-18")
    expect(azioni.style.flexWrap).toBe("")
    expect(within(azioni).getByRole("link", { name: "Reinquadra ↗" }).className).toBe(
      "al-prog__riga-19",
    )
    expect(within(carta).getByRole("link", { name: "Segna come finito" }).style.minHeight).toBe(
      "44px",
    )
    fireEvent.click(within(azioni).getByRole("button", { name: "Altre azioni sul progetto" }))
    const menu = screen.getByRole("menu")
    expect(menu.style.top).toBe("auto")
    expect(menu.style.bottom).toBe("calc(100% + 6px)")
    fireEvent.click(within(menu).getByRole("menuitem", { name: "Elimina" }))
    const dialogo = screen.getByRole("alertdialog")
    expect(within(dialogo).getByText("Elimina").style.minHeight).toBe("44px")
  })

  it("l'anello piccolo", async () => {
    const carta = await apriScheda()
    expect(
      (carta.querySelector(".al-prog__centro-2") as HTMLElement).style.gridTemplateColumns,
    ).toBe("104px minmax(0px, 1fr)")
    expect(carta.querySelector(".al-c-avanzamento__blocco-1 > div")?.className).toBe(
      "al-c-avanzamento__colonna-1 al-c-avanzamento--piccola",
    )
    expect(carta.querySelector(".al-c-avanzamento__colonna-3")?.className).toBe(
      "al-c-avanzamento__colonna-3 al-c-avanzamento--piccola",
    )
    expect(carta.querySelector(".al-c-avanzamento__blocco-1")?.getAttribute("data-formato")).toBe(
      "telefono",
    )
  })

  it("mosaico a due colonne, misure, notti e modifica alla misura del dito", async () => {
    const carta = await apriScheda(
      riga({
        framing: { ra_deg: 1, dec_deg: 1, rotation_deg: 0, cols: 6, rows: 1, overlap_pct: 10 },
      }),
      {
        panels: [1, 2, 3].map((panel) => ({
          panel,
          done_s: 0,
          frames: 0,
          goal_s: 3600,
          done_pct: 0,
        })),
        measures: {
          frames: 3,
          fwhm_arcsec: 2,
          fwhm_px: 3,
          eccentricity: 0.4,
          sqm: 20,
          sampling: null,
        },
      },
    )
    const mosaico = await screen.findByRole("region", { name: "Mosaico" })
    expect(mosaico.style.getPropertyValue("--carta-pad")).toBe("20px")
    expect(
      (mosaico.querySelector(".al-prog__centro-5") as HTMLElement).style.gridTemplateColumns,
    ).toBe("repeat(2, minmax(0px, 1fr))")
    const misure = screen.getByRole("region", { name: "Le misure" })
    expect(misure.style.getPropertyValue("--carta-pad")).toBe("20px")
    expect(within(misure).getByRole("link").style.minHeight).toBe("44px")
    const notti = screen.getByRole("region", { name: "Le notti" })
    expect(notti.style.getPropertyValue("--carta-pad")).toBe("20px")
    fireEvent.click(within(notti).getByRole("button", { name: "venerdì 20 novembre, 1 h 40" }))
    expect(within(notti).getByRole("link", { name: "Apri in Notti ↗" }).style.minHeight).toBe(
      "44px",
    )
    fireEvent.click(within(carta).getByRole("button", { name: "Altre azioni sul progetto" }))
    fireEvent.click(screen.getByRole("menuitem", { name: "Modifica" }))
    const modulo = await screen.findByRole("form", { name: "Modifica il progetto" })
    const meno = within(modulo).getByRole("link", { name: "Hα 7nm, 30 minuti in meno" })
    expect(meno.style.width).toBe("44px")
    expect(meno.style.height).toBe("44px")
    expect(scritture()).toEqual([])
  })
})

describe("sul desktop", () => {
  beforeEach(() => {
    window.innerWidth = 1280
  })

  it("scegliere una riga non scorre la pagina", async () => {
    const su = vi.spyOn(window, "scrollTo").mockImplementation(() => undefined)
    progetti([riga(), ATTESA(2, "M 101")])
    await apri()
    const l = await screen.findByRole("region", { name: "Elenco dei progetti" })
    expect(within(l).queryByRole("tablist")).toBeNull()
    fireEvent.click(within(l).getByText("M 101"))
    expect(await cartaDi("M 101")).toBeDefined()
    expect(su).not.toHaveBeenCalled()
    expect(screen.queryByRole("link", { name: "← Progetti" })).toBeNull()
  })
})
