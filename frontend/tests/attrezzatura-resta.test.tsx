// @vitest-environment jsdom
/**
 * Cio' che si scrive in Attrezzatura resta, o il modulo dice perche' no (passo 46.14.4): un numero
 * sbagliato tiene Salva spento e nomina il campo, un campo svuotato parte vuoto, un setup senza
 * frame si elimina dal suo modulo.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import { percheNo } from "../src/limitiDellaScheda"
import {
  FILTRO,
  MONTATURA,
  OTTICA,
  SETUP,
  apriAttrezzatura,
  attrezzatura,
  carta,
  vedi,
} from "./attrezzatura-banco"
import { SCHEDE, pulisci, scritture } from "./banco"

afterEach(pulisci)

const LIMITI = {
  aperture_mm: [1, 20000],
  obstruction_pct: [0, 99],
  width_px: [64, 100000],
  height_px: [64, 100000],
  slots: [1, 100],
  bias_adu: [0.01, 65535],
  width_nm: [0.01, 2000],
  thickness_mm: [0.01, 2000],
  focal_mm: [1, 200000],
} satisfies Record<string, [number, number]>

const fatto = (id: number) => ({ stato: 200, corpo: { id, requeued: 0, run_started: false } })

async function apri(genere: RegExp, corpo: Record<string, unknown>, porte = {}) {
  attrezzatura(corpo, {
    "GET /api/v1/gear/ranges": { stato: 200, corpo: LIMITI },
    "PATCH /api/v1/gear/instruments/1": fatto(1),
    "PATCH /api/v1/gear/filters/3": fatto(3),
    ...porte,
  })
  await apriAttrezzatura()
  const elenco = await vedi(genere)
  const [riga] = within(elenco).getAllByRole("listitem")
  fireEvent.click(within(riga as HTMLElement).getByRole("button", { name: /^modifica/i }))
}

const scrivi = (campo: RegExp | string, v: string) =>
  fireEvent.change(screen.getByLabelText(campo), { target: { value: v } })
const salva = () => screen.getByRole("button", { name: /^salva$/i })
const spento = () => salva().getAttribute("aria-disabled") === "true"

describe("un numero che non puo' andare", () => {
  it("tiene Salva spento e dice il campo e fin dove arriva; corretto, parte", async () => {
    await apri(/telescopi/i, {})
    for (const v of ["abc", "0", "5500000"]) {
      scrivi(/apertura/i, v)
      expect(await screen.findByText("Apertura (mm): un numero da 1 a 20 000.")).toBeDefined()
      expect(spento()).toBe(true)
      fireEvent.click(salva())
    }
    expect(scritture()).toHaveLength(0)
    scrivi(/apertura/i, "132,5")
    expect(spento()).toBe(false)
    fireEvent.click(salva())
    await waitFor(() => expect(scritture()[0]?.corpo).toEqual({ aperture_mm: 132.5 }))
  })

  it("la risoluzione vuole i due lati, ognuno nei suoi limiti", async () => {
    const camera = { ...OTTICA, kind: "camera", name: "ASI", width_px: 100, height_px: 100 }
    await apri(/^camere/i, { instruments: [camera], cards: { ...SCHEDE, camera: ["width_px"] } })
    scrivi(/^risoluzione/i, "6248")
    expect(screen.getByText(/due numeri, come 6248 × 4176\.$/)).toBeDefined()
    scrivi(/^risoluzione/i, "6248 x 7")
    expect(await screen.findByText(/un numero da 64 a 100 000\.$/)).toBeDefined()
    expect(spento()).toBe(true)
    scrivi(/^risoluzione/i, "")
    fireEvent.click(salva())
    await waitFor(() => expect(scritture()[0]?.corpo).toEqual({ width_px: null, height_px: null }))
  })

  it("in un filtro vale per la larghezza e per lo spessore", async () => {
    await apri(/filtri/i, {})
    scrivi(/larghezza/i, "tre")
    expect(await screen.findByText("Larghezza (nm): un numero da 0,01 a 2000.")).toBeDefined()
    scrivi(/larghezza/i, "3")
    scrivi(/spessore/i, "-2")
    expect(screen.getByText("Spessore (mm): un numero da 0,01 a 2000.")).toBeDefined()
    expect(spento()).toBe(true)
  })

  it("un numero intero lo dice, e senza limiti letti serve almeno un numero", () => {
    expect(percheNo("slots", "Posizioni", "2,5", LIMITI, true)).toBe(
      "Posizioni: un numero intero da 1 a 100.",
    )
    expect(percheNo("slots", "Posizioni", "7", LIMITI, true)).toBe("")
    expect(percheNo("slots", "Posizioni", "100", LIMITI, true)).toBe("")
    expect(percheNo("slots", "Posizioni", "sette", {})).toBe("Posizioni: serve un numero.")
    expect(percheNo("slots", "Posizioni", "7", {})).toBe("")
    // a zero would be sent as an emptied field, and delete what was there
    expect(percheNo("bias_adu", "Bias", "0", {})).toBe("Bias: serve un numero.")
    expect(percheNo("obstruction_pct", "Ostruzione", "0", {})).toBe("")
    expect(percheNo("slots", "Posizioni", "  ", LIMITI)).toBe("")
  })
})

describe("un campo svuotato", () => {
  it("parte vuoto: numero, marca e testo", async () => {
    await apri(/telescopi/i, {
      instruments: [{ ...OTTICA, brand: "TS", model: "130" }],
      brands: ["TS"],
      cards: { ...SCHEDE, optics: ["brand", "model", "aperture_mm"] },
    })
    scrivi(/apertura/i, "")
    scrivi(/^marca/i, "")
    scrivi(/^modello/i, " ")
    fireEvent.click(salva())
    await waitFor(() =>
      expect(scritture()[0]?.corpo).toEqual({ aperture_mm: null, brand: null, model: null }),
    )
  })

  it("in un filtro lo stesso", async () => {
    await apri(/filtri/i, {
      filters: [{ ...FILTRO, brand: "Antlia", model: "Pro", thickness_mm: 2 }],
      brands: ["Antlia"],
    })
    scrivi(/spessore/i, "")
    scrivi(/^marca/i, "")
    scrivi(/^modello/i, "")
    fireEvent.click(salva())
    await waitFor(() =>
      expect(scritture()[0]?.corpo).toEqual({ thickness_mm: null, brand: null, model: null }),
    )
  })

  it("il bias svuotato torna non dichiarato, uno impossibile si dice", async () => {
    const camera = {
      ...OTTICA,
      kind: "camera",
      name: "ASI",
      biases: [{ offset: 50, bias_adu: 500, frames: 2 }],
    }
    await apri(
      /^camere/i,
      { instruments: [camera], cards: { ...SCHEDE, camera: ["adc_bits"] } },
      {
        "PUT /api/v1/gear/instruments/1/biases": {
          stato: 200,
          corpo: { offset: 50, bias_adu: null, frames: 2 },
        },
      },
    )
    scrivi(/^bias/i, "70000")
    expect(await screen.findByText(/un numero da 0,01 a 65 535\.$/)).toBeDefined()
    scrivi(/^bias/i, "")
    fireEvent.click(salva())
    await waitFor(() => expect(scritture()[0]?.corpo).toEqual({ offset: 50, bias_adu: null }))
  })
})

describe("un setup senza frame", () => {
  const apriIlNome = async (setup: Record<string, unknown>, porte = {}) => {
    attrezzatura({ rigs: [setup], instruments: [OTTICA, MONTATURA] }, porte)
    await apriAttrezzatura()
    fireEvent.click(within(await carta()).getByRole("button", { name: "Rinomina Il grande" }))
  }

  it("si elimina dal suo modulo, dopo la conferma", async () => {
    await apriIlNome(
      { ...SETUP, integration_s: 0, untimed: 0 },
      { "DELETE /api/v1/gear/rigs/10": { stato: 204, corpo: null } },
    )
    fireEvent.click(screen.getByRole("button", { name: /^elimina$/i }))
    const domanda = screen.getByRole("alertdialog", {
      name: "Eliminare Il grande? Non tiene frame.",
    })
    fireEvent.click(within(domanda).getByRole("button", { name: /^elimina$/i }))
    await waitFor(() => expect(scritture()[0]?.metodo).toBe("DELETE"))
    expect(scritture()[0]?.url).toContain("/api/v1/gear/rigs/10")
  })

  it("se un progetto lo usa il rifiuto si legge", async () => {
    await apriIlNome(
      { ...SETUP, integration_s: 0, untimed: 0 },
      {
        "DELETE /api/v1/gear/rigs/10": { stato: 409, corpo: { detail: { code: "in_project" } } },
      },
    )
    fireEvent.click(screen.getByRole("button", { name: /^elimina$/i }))
    fireEvent.click(
      within(screen.getByRole("alertdialog")).getByRole("button", { name: /^elimina$/i }),
    )
    expect(await screen.findByText(/^Un progetto usa questo setup/)).toBeDefined()
  })

  it("con le sue ore, o non ancora contato, Elimina non c'e'", async () => {
    for (const campi of [{ integration_s: 3600 }, { untimed: 2 }, { counted: false }]) {
      await apriIlNome({ ...SETUP, integration_s: 0, untimed: 0, ...campi })
      expect(screen.queryByRole("button", { name: /^elimina$/i })).toBeNull()
      pulisci()
    }
  })
})
