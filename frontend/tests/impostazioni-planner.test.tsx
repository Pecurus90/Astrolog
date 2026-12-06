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
