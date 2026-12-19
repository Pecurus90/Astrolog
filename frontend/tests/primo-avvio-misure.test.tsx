// @vitest-environment jsdom
/**
 * Il primo avvio sul foglio della tavola v139 (`Primo avvio.dc.html`): la cornice porta le classi
 * del foglio e il formato in `data-formato`, le misure le da' il foglio; i segni delle tappe sono
 * i pezzi Segno (`SEG`), la pastiglia di ASTAP e' la Pillola. Le parole stanno in `wizard.test.tsx`.
 */
import { fireEvent, screen } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import {
  SALUTE,
  SPINA,
  SENZA_SITI,
  STANOTTE,
  type Voce,
  disegna,
  impostazioni,
  pulisci,
  rispondi,
} from "./banco"

afterEach(pulisci)

function primoAvvio(manca: string[] = [], extra: Record<string, Voce> = {}) {
  rispondi({
    ...STANOTTE,
    ...SENZA_SITI,
    "GET /api/v1/folders/path-info": { stato: 200, corpo: { family: "windows", data_root: null } },
    "GET /api/v1/folders": { stato: 200, corpo: { items: [], total: 0 } },
    "/api/v1/settings/wizard-done": { stato: 200, corpo: impostazioni(true) },
    "/api/v1/settings": { stato: 200, corpo: { ...impostazioni(false), missing: manca } },
    "/api/health": { stato: 200, corpo: SALUTE },
    "/api/v1/review": { stato: 200, corpo: { to_confirm: 0 } },
    ...SPINA,
    // per ultime: una voce gia' dichiarata sopra la sostituisce restando al suo posto
    ...extra,
  })
}

const avanti = () => fireEvent.click(screen.getByRole("button", { name: /avanti/i }))
// no measure is written in line: the sheet gives them all
const senzaStile = () => [...document.querySelectorAll("[style]")].map((e) => e.className)

describe("la cornice del primo avvio sul foglio della tavola", () => {
  it.each([
    ["desktop", "/", "al-testo--titolo-grande", "al-avvio__riga-16 al-separato"],
    [
      "telefono",
      "/?formato=telefono",
      "al-testo--titolo",
      "al-avvio__riga-18 al-fondo--carta al-separato al-separato--riga",
    ],
  ])("%s", async (formato, indirizzo, titolo, gesti) => {
    window.history.pushState({}, "", indirizzo)
    primoAvvio()
    await disegna()
    await screen.findAllByRole("button", { name: /salta/i })
    const radice = document.querySelector(".al-avvio__colonna-1")!
    expect(radice.className).toBe(
      "al-avvio__colonna-1 al-carattere al-tinta--testo al-fondo--telaio",
    )
    expect(radice.getAttribute("data-formato")).toBe(formato)
    expect(radice.getAttribute("data-screen-label")).toBe("Primo avvio")
    expect(radice.closest(".foglio-nuovo")).not.toBeNull()
    expect(document.querySelector("h1")?.className).toBe("al-titolo-pagina")
    expect(document.querySelector("section")?.className).toBe("al-avvio__colonna-8 al-fondo--carta")
    expect(document.querySelector("h2")?.className).toBe(
      `al-avvio__riga-4 al-testo al-testo--forte ${titolo}`,
    )
    expect(screen.getAllByRole("button", { name: /salta/i })[0]!.parentElement?.className).toBe(
      gesti,
    )
    expect(senzaStile()).toEqual([])
  })

  it("mentre legge le impostazioni l'attesa ha la forma della tavola (`appSk`)", async () => {
    primoAvvio([], {
      "/api/v1/settings": { stato: 200, corpo: impostazioni(false), attesa: new Promise(() => {}) },
    })
    await disegna()
    expect(document.querySelector(".al-avvio__colonna-1 > .al-avvio__contenitore")).not.toBeNull()
    // each measure at the nearest step of the sheet scale (Scheletro v139)
    const carte = [...document.querySelectorAll<HTMLElement>(".al-c-scheletro__carta")]
    expect(carte.map((c) => c.dataset.h)).toEqual(["z-128", "z-280"])
    const primi = carte.map(
      (c) => c.querySelector<HTMLElement>(".al-c-scheletro__blocco-3")!.dataset,
    )
    expect(primi.map((s) => [s.h, s.w])).toEqual([
      ["s-7", "p50"],
      ["s-6", "p40"],
    ])
    expect(carte[0]?.textContent).toBe("Caricamento…")
    expect(carte[1]?.querySelectorAll(".al-c-scheletro__blocco-3")).toHaveLength(2)
  })

  it("se le impostazioni non rispondono l'avviso sta nella stessa cornice", async () => {
    primoAvvio([], { "/api/v1/settings": { stato: 500, corpo: {} } })
    await disegna()
    const avviso = await screen.findByText("AstroLog non risponde, riprova.")
    expect(avviso.closest(".al-avvio__colonna-1 > .al-avvio__contenitore")).not.toBeNull()
  })
})

describe("i segni delle tappe (`sg`)", () => {
  const segni = () =>
    [...document.querySelectorAll(".al-avvio__riga-1 .al-segno")].map((s) => [
      s.textContent,
      s.className,
    ])

  it("ora, dopo, fatto e saltato sono i Segni della tavola, col numero o col segno", async () => {
    primoAvvio([], { "PATCH /api/v1/settings": { stato: 200, corpo: impostazioni(false) } })
    await disegna()
    await screen.findByRole("button", { name: /salta/i })
    expect(segni().slice(0, 2)).toEqual([
      ["1", "al-segno al-segno--neutra al-segno--anello"],
      ["2", "al-segno al-segno--neutra"],
    ])
    fireEvent.change(screen.getByLabelText(/^nome$/i), { target: { value: "Ada" } })
    avanti()
    await screen.findByRole("region", { name: "Sito di osservazione" })
    avanti()
    await screen.findByRole("region", { name: "Tema" })
    expect(segni().slice(0, 3)).toEqual([
      ["\u2713", "al-segno al-segno--buona"],
      ["\u2013", "al-segno al-segno--neutra"],
      ["3", "al-segno al-segno--neutra al-segno--anello"],
    ])
  })

  it("il nome di ogni passo porta il suo stato: il foglio fa forte quello di adesso, tenui i dopo", async () => {
    primoAvvio()
    await disegna()
    await screen.findByRole("button", { name: /salta/i })
    const nomi = () =>
      [...document.querySelectorAll(".al-passi__passo .al-avvio__nome")].map((n) =>
        n.getAttribute("data-stato"),
      )
    expect(nomi()).toEqual(["ora", "dopo", "dopo", "dopo", "dopo"])
    avanti()
    expect(nomi().slice(0, 2)).toEqual(["saltato", "ora"])
    expect(document.querySelector("ol.al-passi")?.getAttribute("aria-label")).toBe(
      "I passi del primo avvio",
    )
  })

  it("sul telefono i segni dicono il passo di adesso, e solo il primo non allunga il filo", async () => {
    window.history.pushState({}, "", "/?formato=telefono")
    primoAvvio()
    await disegna()
    await screen.findAllByRole("button", { name: /salta/i })
    const lista = document.querySelector("ol.al-avvio__riga-2")!
    expect(lista.getAttribute("aria-label")).toBe("I passi del primo avvio")
    const passi = [...lista.querySelectorAll<HTMLElement>(":scope > li")]
    expect(passi.map((c) => c.getAttribute("aria-current"))).toEqual([
      "step",
      null,
      null,
      null,
      null,
    ])
    expect(passi.map((c) => c.getAttribute("data-linea"))).toEqual([
      "false",
      "true",
      "true",
      "true",
      "true",
    ])
    expect(passi.map((c) => c.querySelector(".al-segno")?.textContent)).toEqual([
      "1",
      "2",
      "3",
      "4",
      "5",
    ])
  })
})

describe("la pastiglia di ASTAP e i comandi", () => {
  async function alSolver(extra: Record<string, Voce> = {}) {
    primoAvvio(["no_solver"], extra)
    await disegna()
    await screen.findByRole("button", { name: /salta/i })
    for (let i = 0; i < 5; i++) avanti()
  }
  const pastiglia = () => document.querySelector("h2.al-avvio__riga-4 .al-pillola")

  it("non trovato: la pastiglia e' la Pillola incerta, col suo segno", async () => {
    await alSolver()
    expect(pastiglia()?.className).toContain("al-pillola--incerta")
    expect(pastiglia()?.textContent).toBe("! Non trovato")
  })

  it("trovato: la pastiglia e' la Pillola buona, e mentre verifica il comando gira e non riparte", async () => {
    let lascia: (v?: unknown) => void = () => {}
    await alSolver({
      "PATCH /api/v1/settings": {
        stato: 200,
        corpo: { ...impostazioni(false), missing: [] },
        attesa: new Promise((r) => (lascia = r)),
      },
    })
    fireEvent.change(screen.getByLabelText(/percorso di astap/i), {
      target: { value: "C:/astap/astap_cli.exe" },
    })
    fireEvent.click(screen.getByRole("button", { name: /^verifica percorso$/i }))
    const occupato = await screen.findByRole("button", { name: "Verifica\u2026" })
    expect(occupato.getAttribute("aria-busy")).toBe("true")
    expect(occupato.querySelector(".al-in-corso[aria-hidden=true]")).not.toBeNull()
    lascia()
    await screen.findByText("ASTAP trovato")
    expect(pastiglia()?.className).toContain("al-pillola--buona")
    expect(
      screen.getByRole("button", { name: /^verifica percorso$/i }).getAttribute("aria-busy"),
    ).toBeNull()
  })

  it("un comando spento non fa niente: Verifica e salva vuoto al passo Seeing", async () => {
    primoAvvio()
    await disegna()
    await screen.findByRole("button", { name: /salta/i })
    for (let i = 0; i < 4; i++) avanti()
    const salva = screen.getByRole("button", { name: /^verifica e salva$/i })
    expect(salva.getAttribute("aria-busy")).toBeNull()
    expect(salva.getAttribute("aria-disabled")).toBe("true")
    expect(salva.className).toBe("al-bottone al-bottone--pieno al-fisso")
    expect(salva.querySelector(".al-in-corso")).toBeNull()
  })
})
