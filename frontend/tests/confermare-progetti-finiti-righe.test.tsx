// @vitest-environment jsdom
/**
 * Da confermare › Progetti finiti, **riga per riga** (tavola v72, `fin` 67-72 e 231-245): il conto
 * con le risposte date, i tre ordini, le righe senza setup o senza notte, le dodici righe e poi
 * cinquanta alla volta, la scelta che si vede, e la riga stretta del telefono.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import type { ProjectOffer as Offerta } from "../src/api/tipi"
import {
  SALUTE,
  STANOTTE,
  daConfermare,
  disegna,
  impostazioni,
  pulisci,
  rispondi,
  scritture,
  vai,
  vaiASezione,
} from "./banco"

afterEach(pulisci)

const offerta = (nome: string, campi: Partial<Offerta> = {}): Offerta => ({
  catalog_slug: nome.toLowerCase().replace(" ", "-"),
  rig_key: "Askar|ASI2600MM|560.0",
  object_name: nome,
  common_name: null,
  rig_title: "Notte in quota",
  done_s: 3600,
  frames: 10,
  last_night: "2026-09-01",
  filters: [
    { filter_key: "l", filter_name: "L", passband: null, done_s: 3600, frames: 5, untimed: 0 },
  ],
  ...campi,
})

function aperta(offerte: Offerta[], porte: Record<string, { stato: number; corpo: unknown }> = {}) {
  rispondi({
    ...STANOTTE,
    "/api/v1/projects/offers/later": { stato: 200, corpo: { asked: 2, later: true } },
    ...porte,
    "/api/v1/review": {
      stato: 200,
      corpo: daConfermare({
        to_confirm: 1,
        projects: offerte,
        projects_later: false,
        sections: [{ key: "projects", count: 1 }],
      }),
    },
    "/api/v1/settings": { stato: 200, corpo: impostazioni(true) },
    "/api/health": { stato: 200, corpo: SALUTE },
  })
  return vaiASezione(/progetti finiti/i)
}

const righe = (s: HTMLElement) => [...s.querySelectorAll<HTMLElement>("li.al-conf__fin-riga")]
const nomi = (s: HTMLElement) =>
  righe(s).map((r) => r.querySelector(".al-colonna > .al-testo--forte")?.textContent)
const conto = (s: HTMLElement) =>
  s.querySelector(".al-conf__fin-barra > .al-testo--forte")?.textContent
const scegli = (r: HTMLElement, nome: "Finito" | "In corso") =>
  fireEvent.click(within(r).getByRole("radio", { name: nome }))

describe("il conto e le risposte", () => {
  it("un oggetto solo si dice al singolare; il conto segue le risposte", async () => {
    const s = await aperta([offerta("M 27")])
    expect(conto(s)).toBe("1 oggetto ripreso")
    expect(within(s).getByText("Quali oggetti ripresi sono progetti finiti?")).toBeDefined()
    const r = righe(s)[0] as HTMLElement
    const scelte = within(r).getAllByRole("radio")
    expect(scelte.map((x) => [x.textContent, x.getAttribute("aria-checked")])).toEqual([
      ["Finito", "false"],
      ["In corso", "false"],
    ])
    scegli(r, "Finito")
    expect(scelte.map((x) => x.getAttribute("aria-checked"))).toEqual(["true", "false"])
    expect(conto(s)).toBe("1 oggetto ripreso · 1 finito")
    expect(r.querySelector(".al-foglio__carta--larga")).toBeNull()
    scegli(r, "In corso")
    expect(scelte.map((x) => x.getAttribute("aria-checked"))).toEqual(["false", "true"])
    expect(conto(s)).toBe("1 oggetto ripreso · 1 in corso")
    expect(r.querySelector(".al-foglio__carta--larga")?.textContent).toBe(
      "Diventa un progetto in Progetti: 1 h fatte, l'obiettivo lo scrivi tu.",
    )
  })

  it("finiti al plurale, e chi resta senza risposta", async () => {
    const s = await aperta([offerta("M 1"), offerta("M 2"), offerta("M 3"), offerta("M 4")])
    expect(conto(s)).toBe("4 oggetti ripresi")
    const [a, b, c] = righe(s) as [HTMLElement, HTMLElement, HTMLElement]
    scegli(a, "Finito")
    expect(conto(s)).toBe("4 oggetti ripresi · 1 finito · 3 senza risposta")
    scegli(b, "Finito")
    scegli(c, "In corso")
    expect(conto(s)).toBe("4 oggetti ripresi · 1 in corso · 2 finiti · 1 senza risposta")
    const tutti = within(s).getByRole("button", { name: "Gli altri finiti" })
    expect(tutti.className).toBe("al-bottone al-bottone--contorno")
    fireEvent.click(tutti)
    expect(conto(s)).toBe("4 oggetti ripresi · 1 in corso · 3 finiti")
  })

  it("Tutti finiti senza nessuno In corso", async () => {
    const s = await aperta([offerta("M 1"), offerta("M 2")])
    fireEvent.click(within(s).getByRole("button", { name: "Tutti finiti" }))
    expect(conto(s)).toBe("2 oggetti ripresi · 2 finiti")
  })
})

describe("le righe", () => {
  it("il nome, il setup, le ore per filtro e l'ultima notte; i pezzi che mancano non si dicono", async () => {
    const s = await aperta([
      offerta("M 1", {
        last_night: "2026-09-27",
        filters: [
          {
            filter_key: "ha",
            filter_name: "Ha",
            passband: null,
            done_s: 23280,
            frames: 5,
            untimed: 2,
          },
          {
            filter_key: "",
            filter_name: null,
            passband: null,
            done_s: 1800,
            frames: 2,
            untimed: 0,
          },
        ],
      }),
      offerta("M 2", { rig_title: null, last_night: null }),
    ])
    const [uno, due] = righe(s) as [HTMLElement, HTMLElement]
    expect(uno.querySelector(".al-testo--pieno")?.textContent).toBe("Notte in quota")
    expect(uno.querySelector(".al-testo--piccolo")?.textContent).toBe(
      "Ha 6 h 28 (2 senza durata) · nessun filtro 30 min · ultima notte 27 set 2026",
    )
    expect(within(uno).getByRole("radiogroup").getAttribute("aria-label")).toBe(
      "M 1, Notte in quota",
    )
    // due colonne sul desktop: la regola del foglio (`.al-conf__blocco-4`)
    expect(uno.classList.contains("al-conf__blocco-4")).toBe(true)
    expect(due.querySelector(".al-testo--pieno")).toBeNull()
    expect(due.querySelector(".al-testo--piccolo")?.textContent).toBe("L 1 h")
    expect(within(due).getByRole("radiogroup").getAttribute("aria-label")).toBe("M 2")
  })

  it("tre ordini: ultima notte, nome coi numeri in ordine, ore fatte", async () => {
    const s = await aperta([
      offerta("M 9", { last_night: "2026-09-01", done_s: 100 }),
      offerta("M 42", { last_night: null, done_s: 9000, rig_title: "B" }),
      offerta("M 42", {
        catalog_slug: "m-42",
        rig_key: "altro",
        last_night: "2026-10-01",
        done_s: 500,
        rig_title: "A",
      }),
      offerta("M 13", { last_night: "2026-08-01", done_s: 50 }),
    ])
    const tendina = within(s).getByRole("combobox", { name: "Ordine" })
    expect(tendina.className).toBe("al-tendina al-tendina--vuoto al-tendina--freccia")
    expect(
      [...tendina.querySelectorAll("option")].map((o) => [o.getAttribute("value"), o.textContent]),
    ).toEqual([
      ["notte", "Per ultima notte"],
      ["nome", "Per nome"],
      ["ore", "Per ore"],
    ])
    const setup = () => righe(s).map((r) => r.querySelector(".al-testo--pieno")?.textContent)
    expect(nomi(s)).toEqual(["M 42", "M 9", "M 13", "M 42"])
    expect(setup()).toEqual(["A", "Notte in quota", "Notte in quota", "B"])
    fireEvent.change(tendina, { target: { value: "nome" } })
    expect(nomi(s)).toEqual(["M 9", "M 13", "M 42", "M 42"])
    expect(setup()).toEqual(["Notte in quota", "Notte in quota", "A", "B"])
    fireEvent.change(tendina, { target: { value: "ore" } })
    expect(nomi(s)).toEqual(["M 42", "M 42", "M 9", "M 13"])
    expect(setup()).toEqual(["B", "A", "Notte in quota", "Notte in quota"])
  })

  it("dodici righe, poi cinquanta alla volta", async () => {
    const tante = Array.from({ length: 70 }, (_, i) =>
      offerta(`NGC ${String(i + 1)}`, { last_night: `2026-01-01`, done_s: 1000 + i }),
    )
    const s = await aperta(tante)
    expect(righe(s)).toHaveLength(12)
    const piu = within(s).getByRole("button", { name: "Mostra altri 50 di 58" })
    expect(piu.className).toBe(
      "al-bottone al-bottone--tenue al-bottone--rovescio al-bottone--blocco",
    )
    fireEvent.click(piu)
    expect(righe(s)).toHaveLength(62)
    fireEvent.click(within(s).getByRole("button", { name: "Mostra altri 8 di 8" }))
    expect(righe(s)).toHaveLength(70)
    expect(within(s).queryByRole("button", { name: /^Mostra altri/ })).toBeNull()
  })

  it("dodici righe esatte non offrono di mostrarne altre", async () => {
    const s = await aperta(Array.from({ length: 12 }, (_, i) => offerta(`NGC ${String(i + 1)}`)))
    expect(righe(s)).toHaveLength(12)
    expect(within(s).queryByRole("button", { name: /^Mostra altri/ })).toBeNull()
  })
})

describe("Decido dopo", () => {
  it("toglie le risposte date, e un errore lo dice al posto della spiegazione", async () => {
    const s = await aperta([offerta("M 1"), offerta("M 2")], {
      "/api/v1/projects/offers/later": { stato: 500, corpo: {} },
    })
    scegli(righe(s)[0] as HTMLElement, "Finito")
    expect(conto(s)).toBe("2 oggetti ripresi · 1 finito · 1 senza risposta")
    const piede = s.querySelector(".al-conf__fin-piede") as HTMLElement
    expect(piede.querySelector(".al-conf__fin-piede > .al-testo")?.textContent).toBe(
      "Restano tutti in Archivio; la domanda resta qui.",
    )
    const dopo = within(piede).getByRole("button", { name: "Decido dopo" })
    expect(dopo.getAttribute("aria-disabled")).toBeNull()
    fireEvent.click(dopo)
    expect(conto(s)).toBe("2 oggetti ripresi")
    await waitFor(() =>
      expect(piede.querySelector(".al-conf__fin-piede > .al-testo")?.textContent).toBe(
        "Non salvato: AstroLog non risponde, riprova.",
      ),
    )
    expect(scritture().filter((x) => x.url.includes("/offers/later"))).toHaveLength(1)
  })
})

describe("sul telefono", () => {
  it("la riga e' una colonna sola", async () => {
    rispondi({
      ...STANOTTE,
      "/api/v1/review": {
        stato: 200,
        corpo: daConfermare({
          to_confirm: 1,
          projects: [offerta("M 1")],
          projects_later: false,
          sections: [{ key: "projects", count: 1 }],
        }),
      },
      "/api/v1/settings": { stato: 200, corpo: impostazioni(true) },
      "/api/health": { stato: 200, corpo: SALUTE },
    })
    await disegna()
    vai("/da-confermare?formato=telefono")
    // the phone lists the kinds first
    const tipi = await screen.findByRole("region", { name: "Tipi di domanda" })
    fireEvent.click(within(tipi).getByRole("link", { name: /^Progetti finiti/ }))
    const s = await screen.findByRole("region", { name: /progetti finiti/i })
    const r = (await waitFor(() => {
      const prima = righe(s)[0]
      if (!prima) throw new Error("nessuna riga")
      return prima
    })) as HTMLElement
    // una colonna: la regola del foglio sotto `[data-formato^=telefono]`
    expect(r.classList.contains("al-conf__blocco-4")).toBe(true)
    expect(r.closest("[data-formato=telefono]")).not.toBeNull()
  })
})
