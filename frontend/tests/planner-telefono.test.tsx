// @vitest-environment jsdom
/**
 * Planner › Inquadratura sul telefono (tavola v84 348-463): la barra d'accesso con la stagione in
 * breve e il riassunto, il foglio che si apre e si chiude, le linguette, i due Salva che sono uno
 * solo, il righello che si piega e si riapre, il Mosaico.
 */
import { QueryClientProvider } from "@tanstack/react-query"
import { act, fireEvent, render, screen, waitFor } from "@testing-library/react"
import { MemoryRouter } from "react-router"
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"

import type { PlannerObject } from "../src/api/planner"
import { nuoviDati } from "../src/dati"
import { type Voce, pulisci, rispondi, scritture } from "./banco"
import { CAMPO, RIG, crea, oggetto } from "./banco-planner"

beforeEach(() => {
  // jsdom has no scrolling: the tabs scroll the sheet
  Element.prototype.scrollTo = vi.fn()
  // the help of the first time is seen: its own tests clear it
  localStorage.setItem("astrolog.planner.gesti", "1")
  vi.stubGlobal(
    "ResizeObserver",
    class {
      constructor(private cb: ResizeObserverCallback) {}
      observe() {
        const voce = { contentRect: { width: 390, height: 844 } } as ResizeObserverEntry
        this.cb([voce], this as unknown as ResizeObserver)
      }
      disconnect() {}
    },
  )
})
afterEach(() => {
  vi.useRealTimers()
  pulisci()
})

const RISPOSTE: Record<string, Voce> = {
  "/api/v1/gear": { stato: 200, corpo: { rigs: [RIG] } },
  "POST /api/v1/planner/object/m-31/frame": { stato: 200, corpo: CAMPO },
  "POST /api/v1/planner/object/m-31/create": { stato: 200, corpo: crea() },
  "/api/v1/planner/sensors": { stato: 200, corpo: { groups: [] } },
}

async function telefono(
  o: PlannerObject,
  risposte: Record<string, Voce> = {},
  onTorna: () => void = () => {},
) {
  rispondi({ ...RISPOSTE, ...risposte })
  vi.resetModules()
  const { PlannerInquadraTelefono } = await import("../src/PlannerInquadraTelefono")
  render(
    <QueryClientProvider client={nuoviDati({ retry: false })}>
      <MemoryRouter>
        <PlannerInquadraTelefono
          oggetto={o}
          setupIniziale={null}
          notte={undefined}
          sito="Casa"
          oreMese={3}
          onTorna={onTorna}
        />
      </MemoryRouter>
    </QueryClientProvider>,
  )
  await screen.findByText(/^Rifrattore · 1 × 1 · HOO 4 h$/)
}

const foglio = () => screen.getByLabelText("Il piano di M 31")
const apri = () => screen.getByRole("button", { name: "Apri il piano: tocca o tira su" })

describe("Inquadratura sul telefono", () => {
  it("chiuso: barra d'accesso con la stagione in breve e il riassunto; il foglio e' inerte", async () => {
    await telefono(oggetto())
    expect(apri().textContent).toContain("Ott \u{00b7} mese buono")
    expect(foglio().hasAttribute("inert")).toBe(true)
    expect(screen.getByRole("button", { name: "Torna al cielo" })).toBeDefined()
    expect(screen.getByRole("button", { name: "Adatta: il campo intero al centro" })).toBeDefined()
  })

  it("il foglio: si apre a meta', la maniglia lo alza e lo abbassa, un tocco sul cielo lo chiude", async () => {
    await telefono(oggetto())
    fireEvent.click(apri())
    expect(foglio().hasAttribute("inert")).toBe(false)
    expect(foglio().style.height).toBe("58%")
    fireEvent.click(screen.getByRole("button", { name: "Apri tutto il piano" }))
    expect(foglio().style.height).toBe("91%")
    fireEvent.click(screen.getByRole("button", { name: "Abbassa il piano" }))
    expect(foglio().style.height).toBe("58%")
    fireEvent.click(screen.getByRole("application", { name: "Inquadratura di M 31" }))
    expect(foglio().hasAttribute("inert")).toBe(true)
  })

  it("la maniglia si tira: al rilascio giu' chiude da meta', su alza tutto, un tocco alterna", async () => {
    await telefono(oggetto())
    fireEvent.click(apri())
    const man = () => screen.getByRole("button", { name: /^(Apri tutto|Abbassa) il piano$/ })
    fireEvent.pointerDown(man(), { clientY: 500 })
    fireEvent.pointerUp(man(), { clientY: 300 })
    expect(foglio().style.height).toBe("91%")
    fireEvent.pointerDown(man(), { clientY: 300 })
    fireEvent.pointerUp(man(), { clientY: 500 })
    expect(foglio().style.height).toBe("58%")
    fireEvent.pointerDown(man(), { clientY: 500 })
    fireEvent.pointerUp(man(), { clientY: 700 })
    expect(foglio().hasAttribute("inert")).toBe(true)
    fireEvent.click(apri())
    fireEvent.pointerDown(man(), { clientY: 500 })
    fireEvent.pointerUp(man(), { clientY: 502 })
    fireEvent.click(man(), { detail: 1 })
    expect(foglio().style.height).toBe("91%")
  })

  it("tirare su la barra apre il foglio; oltre 140 px tutto", async () => {
    await telefono(oggetto())
    const barra = apri().parentElement as HTMLElement
    fireEvent.pointerDown(barra, { clientY: 800 })
    fireEvent.pointerUp(barra, { clientY: 600 })
    expect(foglio().style.height).toBe("91%")
    expect(foglio().hasAttribute("inert")).toBe(false)
  })

  it("le linguette e le sezioni del foglio: Stanotte, Mesi buoni, Pose", async () => {
    await telefono(oggetto())
    fireEvent.click(apri())
    const tab = screen.getAllByRole("tab")
    expect(tab.map((x) => x.textContent)).toEqual(["Stanotte", "Mesi buoni", "Pose"])
    expect(tab[0]?.getAttribute("aria-selected")).toBe("true")
    fireEvent.click(screen.getByRole("tab", { name: "Pose" }))
    expect(screen.getByRole("tab", { name: "Pose" }).getAttribute("aria-selected")).toBe("true")
    expect(screen.getByRole("region", { name: "Mesi buoni" }).textContent).toContain("da Casa")
    expect(await screen.findByRole("region", { name: "Pose" })).toBeDefined()
  })

  it("i due Salva sono uno: il tondo salva, la testa del foglio dice Salvato", async () => {
    await telefono(oggetto(), { "POST /api/v1/projects": { stato: 201, corpo: { id: 9 } } })
    const salva = screen.getAllByRole("button", { name: "Salva il progetto" })
    expect(salva).toHaveLength(2)
    expect(salva[1]?.textContent).toBe("Salva")
    fireEvent.click(salva[0] as HTMLElement)
    await waitFor(() =>
      expect(scritture().filter((x) => x.url.endsWith("/projects"))).toHaveLength(1),
    )
    await waitFor(() =>
      expect(screen.getAllByRole("button", { name: "Salvato: apri Progetti" })).toHaveLength(2),
    )
    expect(screen.getByText(/Salvato in Progetti/)).toBeDefined()
  })

  it("senza sito la barra lo dice", async () => {
    await telefono(oggetto({ state: "no_site", season: "no_site", months: [] }))
    expect(apri().textContent).toContain("Mesi buoni: nessun sito")
  })

  it("col sito e l'anno non ancora scritto la barra dice in preparazione (Issue #176)", async () => {
    await telefono(oggetto({ state: "pending", season: "pending", months: [] }))
    expect(apri().textContent).toContain("Mesi buoni in preparazione")
    expect(apri().textContent).not.toContain("nessun sito")
  })

  it("il righello si piega dopo 4,5 s e si riapre dalla pillola; il Mosaico apre la sua carta", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    await telefono(oggetto())
    expect(screen.getByRole("slider", { name: "Rotazione: trascina il righello" })).toBeDefined()
    act(() => vi.advanceTimersByTime(4600))
    expect(screen.queryByRole("slider")).toBeNull()
    fireEvent.click(screen.getByRole("button", { name: "Rotazione 0° dal nord: apri il righello" }))
    expect(screen.getByRole("slider")).toBeDefined()
    fireEvent.click(screen.getByRole("button", { name: "Mosaico 1 × 1: seleziona i pannelli" }))
    expect(screen.getByRole("dialog", { name: "Mosaico" })).toBeDefined()
  })

  it("dal righello piegato il Mosaico lo riapre; chiuso, si ripiega dopo 3,5 s", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    await telefono(oggetto())
    act(() => vi.advanceTimersByTime(4600))
    fireEvent.click(screen.getByRole("button", { name: "Mosaico 1 × 1: seleziona i pannelli" }))
    act(() => vi.advanceTimersByTime(6000))
    fireEvent.click(screen.getByRole("button", { name: "Fatto" }))
    expect(screen.queryByRole("dialog", { name: "Mosaico" })).toBeNull()
    expect(screen.getByRole("slider")).toBeDefined()
    act(() => vi.advanceTimersByTime(3600))
    expect(screen.queryByRole("slider")).toBeNull()
  })

  it("Esc chiude prima il foglio, poi torna al cielo", async () => {
    const torna = vi.fn()
    await telefono(oggetto(), {}, torna)
    fireEvent.click(apri())
    fireEvent.keyDown(document, { key: "Escape" })
    expect(foglio().hasAttribute("inert")).toBe(true)
    expect(torna).not.toHaveBeenCalled()
    fireEvent.keyDown(document, { key: "Escape" })
    expect(torna).toHaveBeenCalledOnce()
  })

  it("la prima volta l'aiuto dice solo i gesti che ci sono; Ho capito lo ricorda", async () => {
    localStorage.removeItem("astrolog.planner.gesti")
    await telefono(oggetto())
    const aiuto = screen.getByRole("dialog", { name: "Come si inquadra" })
    expect(aiuto.textContent).toContain("\u{00ab}Adatta\u{00bb} rimette il campo intero al centro.")
    expect(aiuto.textContent).toContain("maniglia tonda")
    expect(aiuto.textContent).not.toContain("Trascina il cielo")
    await waitFor(() => expect(document.activeElement?.textContent).toBe("Ho capito"))
    fireEvent.click(screen.getByRole("button", { name: "Ho capito" }))
    expect(screen.queryByRole("dialog", { name: "Come si inquadra" })).toBeNull()
    expect(localStorage.getItem("astrolog.planner.gesti")).toBe("1")
  })

  it("l'aiuto non copre il foglio aperto", async () => {
    localStorage.removeItem("astrolog.planner.gesti")
    await telefono(oggetto())
    fireEvent.click(apri())
    expect(screen.queryByRole("dialog", { name: "Come si inquadra" })).toBeNull()
  })

  it("la bolla e' il Planner: toccata apre le pagine e sposta la barra d'accesso", async () => {
    await telefono(oggetto())
    const nav = screen.getByRole("navigation", { name: "Pagine dell'app" })
    const planner = screen.getByRole("button", { name: "Planner: mostra le pagine dell'app" })
    expect(planner.getAttribute("aria-current")).toBe("page")
    expect(screen.queryByRole("link", { name: "Notti" })).toBeNull()
    fireEvent.click(planner)
    expect(nav.style.width).toBe("calc(100% - 24px)")
    const voci = ["Dashboard", "Notti", "Archivio", "Meteo"]
    for (const v of voci) expect(screen.getByRole("link", { name: v })).toBeDefined()
    expect(apri().parentElement?.hasAttribute("inert")).toBe(true)
    fireEvent.click(screen.getByRole("button", { name: "Planner: nascondi le pagine" }))
    expect(screen.queryByRole("link", { name: "Notti" })).toBeNull()
    expect(apri().parentElement?.hasAttribute("inert")).toBe(false)
  })

  it("Altro apre il suo menu sopra il cielo; Esc lo chiude senza lasciare il Planner", async () => {
    const torna = vi.fn()
    await telefono(oggetto(), {}, torna)
    fireEvent.click(screen.getByRole("button", { name: "Planner: mostra le pagine dell'app" }))
    // a tap focuses the tab before its click, as the browser does
    const tab = screen.getByRole("button", { name: "Altro" })
    tab.focus()
    fireEvent.click(tab)
    const menu = screen.getByRole("menu", { name: "Altre pagine" })
    expect(document.activeElement).toBe(screen.getByRole("menuitem", { name: "Progetti" }))
    fireEvent.keyDown(menu, { key: "Escape" })
    expect(screen.queryByRole("menu")).toBeNull()
    expect(torna).not.toHaveBeenCalled()
    expect(document.activeElement).toBe(tab)
  })

  it("il cielo copre il telaio: e' modale e Tab non esce dietro (Issue #131)", async () => {
    await telefono(oggetto())
    const cielo = screen.getByRole("dialog", { name: "Inquadratura di M 31" })
    expect(cielo.getAttribute("aria-modal")).toBe("true")
    // the button that opened it is gone: the focus starts inside, not on the frame behind
    expect(document.activeElement).toBe(cielo)
    const voci = [
      ...cielo.querySelectorAll<HTMLElement>("a[href],button:not([disabled]),[tabindex]"),
    ].filter((x) => x.tabIndex >= 0 && !x.closest("[inert]"))
    voci.at(-1)?.focus()
    fireEvent.keyDown(document.activeElement as HTMLElement, { key: "Tab" })
    expect(document.activeElement).toBe(voci[0])
  })

  it("il Mosaico richiude le pagine nella bolla", async () => {
    await telefono(oggetto())
    fireEvent.click(screen.getByRole("button", { name: "Planner: mostra le pagine dell'app" }))
    fireEvent.click(screen.getByRole("button", { name: "Mosaico 1 × 1: seleziona i pannelli" }))
    expect(screen.getByRole("button", { name: "Planner: mostra le pagine dell'app" })).toBeDefined()
  })

  it("aprire il foglio richiude le pagine nella bolla", async () => {
    await telefono(oggetto())
    fireEvent.click(screen.getByRole("button", { name: "Planner: mostra le pagine dell'app" }))
    fireEvent.click(apri())
    fireEvent.click(screen.getByRole("application", { name: "Inquadratura di M 31" }))
    expect(screen.getByRole("button", { name: "Planner: mostra le pagine dell'app" })).toBeDefined()
  })
})
