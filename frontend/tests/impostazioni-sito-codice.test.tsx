// @vitest-environment jsdom
/** Il codice MPC nella carta *Il sito* (contratto `ricerca-registro.md`, "Dagli enti"): si scrive, si toglie,
 *  e uno sbagliato non parte. */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import type { SiteOut as Sito } from "../src/api/tipi"
import {
  chiamate,
  disegna,
  impostazioni,
  pulisci,
  rispondi,
  SALUTE,
  scritture,
  SITO_DI_CASA,
  SPINA,
  STANOTTE,
  vai,
} from "./banco"

afterEach(pulisci)

const ROTTA = "PUT /api/v1/sites/{site_id}/mpc-code".replace("{site_id}", "1")

async function apri(mpc_code: string | null) {
  const sito: Sito = { ...SITO_DI_CASA, mpc_code }
  const elenco = { items: [sito], total: 1, limit: 100, offset: 0, sqm_range: { min: 7, max: 23 } }
  rispondi({
    ...STANOTTE,
    "/api/v1/settings": { stato: 200, corpo: impostazioni(true) },
    "/api/v1/review": { stato: 200, corpo: { to_confirm: 0 } },
    "/api/health": { stato: 200, corpo: SALUTE },
    "/api/v1/sites": { stato: 200, corpo: elenco },
    [ROTTA]: { stato: 200, corpo: sito },
    ...SPINA,
  })
  await disegna()
  vai("/impostazioni/siti")
  return screen.findByRole("region", { name: "Il sito" })
}

const campo = (carta: HTMLElement) => within(carta).getByRole("textbox", { name: "Codice MPC" })

describe("il codice MPC del sito", () => {
  it("si scrive anche in minuscolo; uno sbagliato lo dice e non parte", async () => {
    const carta = await apri(null)
    fireEvent.click(within(carta).getByText("Scrivi il codice"))
    fireEvent.change(campo(carta), { target: { value: "x9" } })
    expect(within(carta).getByText(/^Tre caratteri/)).toBeDefined()
    expect(campo(carta).getAttribute("aria-invalid")).toBe("true")
    fireEvent.click(within(carta).getByText("Salva"))
    expect(scritture()).toEqual([])
    fireEvent.change(campo(carta), { target: { value: " x99 " } })
    expect(within(carta).getByText(/^Solo se mandi misure/)).toBeDefined()
    const prima = chiamate().length
    fireEvent.click(within(carta).getByText("Salva"))
    await waitFor(() =>
      expect(scritture().at(-1)).toMatchObject({ metodo: "PUT", corpo: { code: "X99" } }),
    )
    await waitFor(() =>
      expect(within(carta).queryByRole("textbox", { name: "Codice MPC" })).toBeNull(),
    )
    expect(chiamate().length).toBeGreaterThan(prima + 1) // i siti si rileggono
  })

  it("si cambia, si annulla, e vuoto lo toglie", async () => {
    const carta = await apri("X99")
    expect(within(carta).getByText("X99")).toBeDefined()
    fireEvent.click(within(carta).getByText("Cambia"))
    expect(campo(carta)).toHaveProperty("value", "X99")
    fireEvent.click(within(carta).getByText("Annulla"))
    expect(within(carta).queryByRole("textbox", { name: "Codice MPC" })).toBeNull()
    expect(scritture()).toEqual([])
    fireEvent.click(within(carta).getByText("Cambia"))
    fireEvent.change(campo(carta), { target: { value: "" } })
    fireEvent.click(within(carta).getByText("Salva"))
    await waitFor(() => expect(scritture().at(-1)).toMatchObject({ corpo: { code: null } }))
  })
})
