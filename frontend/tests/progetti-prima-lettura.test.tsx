// @vitest-environment jsdom
/**
 * La **domanda della prima scansione** fuori da Da confermare (ADR 0052; Progetti.dc.html 37,
 * Dashboard.dc.html 21-24 e 173): le parole, i tre gesti, cosa mandano e cosa si rilegge dopo,
 * l'errore, e la carta del telefono sulla Dashboard.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import { chiamate, pulisci, scritture } from "./banco"
import { montaDashboard } from "./dashboard-banco"
import { apri, progetti, riga } from "./progetti-banco"

afterEach(pulisci)

const domanda = () => screen.findByRole("region", { name: "Prima scansione finita" })
const quante = (fine: string) => chiamate().filter((u) => u.endsWith(fine)).length
const MAI = new Promise(() => undefined)

describe("la domanda in Progetti", () => {
  it("la domanda, il gia' fatto, il testo e i tre gesti", async () => {
    progetti([riga()], { offers: { asked: 3, later: false } })
    await apri()
    const d = await domanda()
    // board v139 (32): the sheet's region, no "already done" line
    expect(d.className).toBe("al-prog__fine al-interno")
    expect(d.querySelector("b")?.textContent).toBe("? Quali progetti sono finiti?")
    expect(within(d).queryByText("prima scansione finita")).toBeNull()
    const gesti = [...(d.querySelector(".al-riga--estesa")?.children ?? [])]
    expect(gesti.map((g) => [g.textContent, g.className])).toEqual([
      ["Tutti finiti", "al-bottone al-bottone--pieno"],
      ["Scelgo io ↗", "al-bottone al-bottone--contorno"],
      ["Decido dopo", "al-bottone al-bottone--contorno"],
    ])
    expect(within(d).getByRole("link", { name: "Scelgo io ↗" }).getAttribute("href")).toBe(
      "/da-confermare#finiti",
    )
  })

  it("un oggetto solo al singolare", async () => {
    progetti([riga()], { offers: { asked: 1, later: false } })
    await apri()
    expect(
      within(await domanda()).getByText(
        "1 oggetto già ripreso. Finito resta in Archivio; In corso diventa un progetto con le ore fatte, l'obiettivo lo scrivi tu. Si chiede una volta.",
      ),
    ).toBeDefined()
  })

  it("Tutti finiti: mentre parte i gesti sono spenti", async () => {
    progetti([riga()], {
      offers: { asked: 3, later: false },
      porte: { "POST /api/v1/projects/offers/finished": { stato: 200, corpo: {}, attesa: MAI } },
    })
    await apri()
    const d = await domanda()
    const tutti = within(d).getByRole("button", { name: "Tutti finiti" })
    const dopo = within(d).getByRole("button", { name: "Decido dopo" })
    expect(tutti.getAttribute("aria-disabled")).toBeNull()
    fireEvent.click(tutti)
    await waitFor(() => expect(tutti.getAttribute("aria-disabled")).toBe("true"))
    expect(dopo.getAttribute("aria-disabled")).toBe("true")
  })

  it("Tutti finiti manda la risposta e rilegge progetti e domande", async () => {
    progetti([riga()], {
      offers: { asked: 3, later: false },
      porte: {
        "POST /api/v1/projects/offers/finished": { stato: 200, corpo: { asked: 0, later: false } },
      },
    })
    await apri()
    const d = await domanda()
    const elenco = quante("/api/v1/projects")
    const review = quante("/api/v1/review")
    fireEvent.click(within(d).getByRole("button", { name: "Tutti finiti" }))
    await waitFor(() => expect(quante("/api/v1/projects")).toBeGreaterThan(elenco))
    await waitFor(() => expect(quante("/api/v1/review")).toBeGreaterThan(review))
    expect(scritture().map((s) => [s.metodo, s.url])).toEqual([
      ["POST", "http://localhost:3000/api/v1/projects/offers/finished"],
    ])
  })

  it("Decido dopo manda later e rilegge; un errore lo dice nella carta", async () => {
    progetti([riga()], {
      offers: { asked: 3, later: false },
      porte: {
        "PUT /api/v1/projects/offers/later": { stato: 200, corpo: { asked: 3, later: true } },
      },
    })
    await apri()
    let d = await domanda()
    const elenco = quante("/api/v1/projects")
    fireEvent.click(within(d).getByRole("button", { name: "Decido dopo" }))
    await waitFor(() => expect(quante("/api/v1/projects")).toBeGreaterThan(elenco))
    expect(scritture()).toEqual([
      {
        url: "http://localhost:3000/api/v1/projects/offers/later",
        metodo: "PUT",
        corpo: { later: true },
      },
    ])
    pulisci()
    progetti([riga()], {
      offers: { asked: 3, later: false },
      porte: { "PUT /api/v1/projects/offers/later": { stato: 500, corpo: {} } },
    })
    await apri()
    d = await domanda()
    expect(d.querySelector(":scope > .al-testo--tenue")).toBeNull()
    fireEvent.click(within(d).getByRole("button", { name: "Decido dopo" }))
    await waitFor(() =>
      expect(d.querySelector(":scope > .al-testo--tenue")?.textContent).toBe(
        "Non salvato: AstroLog non risponde, riprova.",
      ),
    )
  })

  it("Tutti finiti che non arriva lo dice", async () => {
    progetti([riga()], {
      offers: { asked: 3, later: false },
      porte: { "POST /api/v1/projects/offers/finished": { stato: 500, corpo: {} } },
    })
    await apri()
    const d = await domanda()
    fireEvent.click(within(d).getByRole("button", { name: "Tutti finiti" }))
    await waitFor(() =>
      expect(d.querySelector(":scope > .al-testo--tenue")?.textContent).toBe(
        "Non salvato: AstroLog non risponde, riprova.",
      ),
    )
  })
})

describe("la domanda sulla Dashboard", () => {
  const conDomanda = (asked: number) => ({
    "/api/v1/solar-projects": { stato: 200, corpo: { projects: [] } },
    "/api/v1/projects": {
      stato: 200,
      corpo: { projects: [], home_site: "Cima Ekar", offers: { asked, later: false } },
    },
  })

  it("sul desktop: la carta larga, il titolo e i gesti piccoli", async () => {
    await montaDashboard({ altre: conDomanda(1) })
    const d = await domanda()
    // board v139 (Dashboard 101-110): the card on the new sheet, the sign, the question, plain gestures
    expect(d.dataset.pad).toBe("s-6")
    expect(d.querySelector(".al-testo--titolo")?.textContent).toBe("Prima scansione finita")
    expect(d.querySelector(".al-dash__griglia-2 .al-segno")?.textContent).toBe("?")
    expect(d.querySelector(".al-dash__griglia-2 b")?.textContent).toBe(
      "Quali progetti sono finiti?",
    )
    expect(d.querySelector(".al-dash__griglia-2 b + .al-testo--piccolo")?.textContent).toBe(
      "1 oggetto ripreso. Finito resta in Archivio; In corso diventa un progetto, con le ore fatte. Si chiede una volta.",
    )
    expect(within(d).getByRole("button", { name: "Tutti finiti" }).className).toBe(
      "al-bottone al-bottone--pieno",
    )
  })

  it("sul telefono: la carta del telefono, gesti grandi su tutta la riga", async () => {
    await montaDashboard({ altre: conDomanda(4), larga: 390 })
    const d = await domanda()
    expect(d.style.getPropertyValue("--carta-pad")).toBe("20px")
    expect(d.querySelector(".al-dash__testo-29")?.textContent).toBe("Prima scansione finita")
    const tondo = d.querySelector(".al-dash__tondo-1") as HTMLElement
    expect(tondo.textContent).toBe("?")
    expect(tondo.style.background).toBe("var(--carta)")
    expect(tondo.style.color).toBe("var(--testo)")
    expect(d.querySelector(".al-dash__testo-4")?.textContent).toBe(
      "4 oggetti ripresi. Finito resta in Archivio; In corso diventa un progetto, con le ore fatte. Si chiede una volta.",
    )
    const tutti = within(d).getByRole("button", { name: "Tutti finiti" })
    expect(tutti.className).toBe("al-bottone al-bottone--pieno ")
    expect(within(d).getByRole("link", { name: "Scelgo io ↗" }).className).toBe(
      "al-bottone al-bottone--contorno ",
    )
    expect((tutti.parentElement as HTMLElement).style.gridColumn).toBe("1 / -1")
  })
})
