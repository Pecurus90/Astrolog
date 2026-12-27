// @vitest-environment jsdom
/**
 * Impostazioni, la sezione *Planner* (tavola v82): le soglie dei mesi buoni e delle prossime
 * notti, la Luna per banda del filtro, il crepuscolo della banda stretta. Le ore si scrivono in
 * ore e partono in minuti; partenze, misure e scelte le manda il backend.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import {
  SALUTE,
  SPINA,
  STANOTTE,
  apriImpostazioni,
  disegna,
  impostazioni,
  pulisci,
  rispondi,
  scritture,
} from "./banco"

afterEach(pulisci)

async function vaiAlPlanner(corpo: unknown = impostazioni(true)) {
  rispondi({
    ...STANOTTE,
    "/api/v1/settings": { stato: 200, corpo },
    "PATCH /api/v1/settings": { stato: 200, corpo: impostazioni(true) },
    "/api/v1/review": { stato: 200, corpo: { to_confirm: 0 } },
    "/api/health": { stato: 200, corpo: SALUTE },
    ...SPINA,
  })
  await disegna()
  await apriImpostazioni()
  fireEvent.click(await screen.findByRole("tab", { name: "Planner" }))
  return screen.findByRole("region", { name: "Planner" })
}

const DURATA = "Durata minima sopra l'altezza"
const patch = () => scritture().filter((s) => s.metodo === "PATCH")

describe("Impostazioni, il Planner", () => {
  it("ogni soglia col suo valore, in ore dove la tavola scrive ore, e la partenza con la fonte", async () => {
    const carta = await vaiAlPlanner()

    expect((within(carta).getByLabelText(DURATA) as HTMLInputElement).value).toBe("1")
    const mese = "Mesi buoni: ore visibili almeno, il 15 del mese"
    expect((within(carta).getByLabelText(mese) as HTMLInputElement).value).toBe("3")
    expect(carta.textContent).toContain("partenza 30° · massa d'aria 2")
    expect(carta.textContent).toContain(
      "partenza 67 % · nessuna convenzione: scegli tu (due terzi)",
    )
    expect(within(carta).queryByText("Rimetti i valori di partenza")).toBeNull()
  })

  it("il margine per gli scarti, su ogni filtro, con la partenza di Target Scheduler", async () => {
    const carta = await vaiAlPlanner()

    const margine = within(carta).getByLabelText("Margine per gli scarti, su ogni filtro")
    expect((margine as HTMLInputElement).value).toBe("25")
    expect(carta.textContent).toContain("partenza 25 % · Target Scheduler: Exposure Throttle 125%")
    fireEvent.change(margine, { target: { value: "30" } })
    fireEvent.blur(margine)
    await waitFor(() =>
      expect(patch()).toContainEqual(
        expect.objectContaining({ corpo: { values: { planner_margin_pct: 30 } } }),
      ),
    )
  })

  it("un'ora e mezza parte come 90 minuti, lasciando il campo", async () => {
    const carta = await vaiAlPlanner()

    const durata = within(carta).getByLabelText(DURATA)
    fireEvent.change(durata, { target: { value: "1,5" } })
    fireEvent.blur(durata)
    await waitFor(() =>
      expect(patch()).toContainEqual(
        expect.objectContaining({ corpo: { values: { planner_min_min: 90 } } }),
      ),
    )
  })

  it("un decimale qualsiasi si arrotonda al minuto: 1,33 h sono 80 minuti", async () => {
    const carta = await vaiAlPlanner()

    const durata = within(carta).getByLabelText(DURATA)
    fireEvent.change(durata, { target: { value: "1,33" } })
    expect(within(carta).queryByText(/Un numero da/)).toBeNull()
    fireEvent.blur(durata)
    await waitFor(() =>
      expect(patch()).toContainEqual(
        expect.objectContaining({ corpo: { values: { planner_min_min: 80 } } }),
      ),
    )
  })

  it("fuori misura non parte, e dice la misura in ore", async () => {
    const carta = await vaiAlPlanner()

    const durata = within(carta).getByLabelText(DURATA)
    fireEvent.change(durata, { target: { value: "0,1" } })
    fireEvent.blur(durata)
    expect(await within(carta).findByText(/Un numero da 0,25 a 12\./)).toBeTruthy()
    expect(patch()).toEqual([])
  })

  it("una soglia diversa dalla partenza si rimette con un tocco", async () => {
    const pref = impostazioni(true)
    const carta = await vaiAlPlanner({ ...pref, values: { ...pref.values, planner_alt_deg: 40 } })

    fireEvent.click(within(carta).getByText("Rimetti i valori di partenza"))
    await waitFor(() =>
      expect(patch()).toContainEqual(
        expect.objectContaining({
          corpo: {
            values: {
              planner_alt_deg: 30,
              planner_min_min: 60,
              planner_season_pct: 67,
              planner_month_min: 180,
              planner_new_min: 600,
              planner_broad_s: 120,
              planner_narrow_s: 300,
              planner_margin_pct: 25,
              planner_small_pct: 10,
            },
          },
        }),
      ),
    )
  })

  it("la Luna per banda: due numeri per riga, e sotto quale altezza non conta viene dalla Luna", async () => {
    await vaiAlPlanner()
    const luna = await screen.findByRole("region", { name: "Luna per oggetto" })

    const giorni = within(luna).getByLabelText("Luna, OIII, giorni per la metà")
    expect((giorni as HTMLInputElement).value).toBe("10")
    fireEvent.change(giorni, { target: { value: "12" } })
    fireEvent.blur(giorni)
    await waitFor(() =>
      expect(patch()).toContainEqual(
        expect.objectContaining({ corpo: { values: { moon_oiii_days: 12 } } }),
      ),
    )
    fireEvent.change(giorni, { target: { value: "20" } })
    expect(within(luna).getByText(/Un numero da 1 a 15\./)).toBeTruthy()
    expect(luna.textContent).toContain("Sotto l'orizzonte la Luna non conta.")
  })

  it("il crepuscolo della banda stretta si sceglie, quello della banda larga è fisso", async () => {
    await vaiAlPlanner()
    const notte = await screen.findByRole("region", { name: "La notte del piano" })

    const gruppo = within(notte).getByRole("radiogroup", {
      name: "Crepuscolo ammesso, banda stretta",
    })
    fireEvent.click(
      within(gruppo).getByRole("radio", { name: "crepuscolo nautico · Sole sotto −6°" }),
    )
    await waitFor(() =>
      expect(patch()).toContainEqual(
        expect.objectContaining({ corpo: { values: { planner_twilight: "nautical" } } }),
      ),
    )
  })
})

describe("Impostazioni, il Planner: la partenza di un progetto nuovo", () => {
  const ORE = "Progetto nuovo: ore in tutto, divise fra i filtri"
  const LARGA = "Progetto nuovo: posa in banda larga"
  const STRETTA = "Progetto nuovo: posa in banda stretta"

  it("tre righe dopo i mesi buoni, ore in ore e pose in secondi, con la fonte", async () => {
    const carta = await vaiAlPlanner()

    const campi = within(carta).getAllByRole("textbox") as HTMLInputElement[]
    const nomi = campi.map((c) => c.getAttribute("aria-label"))
    expect(nomi.slice(4, 7)).toEqual([ORE, LARGA, STRETTA])
    expect(campi.slice(4, 7).map((c) => c.value)).toEqual(["10", "120", "300"])
    expect(carta.textContent).toContain("partenza 10 h · nessuna convenzione: scegli tu")
    expect(carta.textContent).toContain(
      "partenza 120 s · nessuna convenzione: dipende da cielo e camera",
    )
    expect(carta.textContent).toContain(
      "partenza 300 s · nessuna convenzione: dipende da cielo e camera",
    )
  })

  it("le ore vanno a mezz'ore, come le divide Crea: 10,3 h partono come 630 minuti", async () => {
    const carta = await vaiAlPlanner()

    const ore = within(carta).getByLabelText(ORE) as HTMLInputElement
    fireEvent.change(ore, { target: { value: "10,3" } })
    fireEvent.blur(ore)
    await waitFor(() =>
      expect(patch()).toContainEqual(
        expect.objectContaining({ corpo: { values: { planner_new_min: 630 } } }),
      ),
    )
    expect(ore.value).toBe("10,5")
  })

  it("una posa fuori misura non parte e dice la misura in secondi", async () => {
    const carta = await vaiAlPlanner()

    const stretta = within(carta).getByLabelText(STRETTA)
    fireEvent.change(stretta, { target: { value: "2000" } })
    expect(within(carta).getByText(/Un numero da 1 a 1800\./)).toBeTruthy()
    fireEvent.blur(stretta)
    expect(patch()).toEqual([])
  })
})
