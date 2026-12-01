// @vitest-environment jsdom
/**
 * Impostazioni, la sezione *Selezione dei frame* (tavola v82, 151-172): le partenze delle soglie per
 * setup e filtro, la formula per setup, Rimetti i valori di partenza; il vuoto e l'errore.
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

const partenza = (enabled: boolean, kind: string, comparison: string, amount: number | null) => ({
  enabled,
  kind,
  comparison,
  amount,
})
const riga = (measure: string, r: ReturnType<typeof partenza>, changed = false, start = r) => ({
  measure,
  ...r,
  start,
  changed,
})
const RIGHE = {
  rules: [
    riga("fwhm", partenza(true, "relative", ">", 3), true, partenza(true, "relative", ">", 2.5)),
    riga("eccentricity", partenza(false, "relative", ">", 2.5)),
    riga("altitude", partenza(false, "value", "<", null)),
    riga("moon_illumination", partenza(false, "value", ">", 65)),
  ],
  expression: { text: "FWHM / SNR > 0,012", enabled: true },
  object_low: { extended_deg: 30, star_deg: 45 },
}
const SETUP = {
  key: "fra|2600|400",
  name: "Askar FRA400 + ZWO ASI2600MM Pro",
  changed: true,
  filters: [
    { key: "l", name: "L", passband: "luminance", arcsec: true },
    { key: "ha", name: "Ha", passband: "h_alpha", arcsec: true },
  ],
}

async function vaiAllaSelezione(
  setups: unknown = { setups: [SETUP] },
  stato = 200,
  lettura: unknown = { problem: null, word: "" },
) {
  rispondi({
    ...STANOTTE,
    "/api/v1/settings": { stato: 200, corpo: impostazioni(true) },
    "/api/v1/review": { stato: 200, corpo: { to_confirm: 0 } },
    "/api/health": { stato: 200, corpo: SALUTE },
    "/api/v1/selection/starts/rows": { stato: 200, corpo: RIGHE },
    "PUT /api/v1/selection/starts/rule": { stato: 200, corpo: RIGHE },
    "PUT /api/v1/selection/starts/expression": { stato: 200, corpo: RIGHE },
    "/api/v1/selection/expression": { stato: 200, corpo: lettura },
    "DELETE /api/v1/selection/starts": {
      stato: 200,
      corpo: { setups: [{ ...SETUP, changed: false }] },
    },
    "/api/v1/selection/starts": { stato, corpo: setups },
    ...SPINA,
  })
  await disegna()
  await apriImpostazioni()
  fireEvent.click(await screen.findByRole("tab", { name: "Selezione dei frame" }))
}

const regione = () => screen.findByRole("region", { name: "Selezione dei frame" })
const scritte = (metodo: string) => scritture().filter((s) => s.metodo === metodo)

describe("Impostazioni, la Selezione dei frame", () => {
  it("le righe del setup e del filtro con la partenza e la sua fonte", async () => {
    await vaiAllaSelezione()
    const sezione = await regione()

    expect(await within(sezione).findByLabelText("Valore per FWHM")).toBeTruthy()
    expect((within(sezione).getByLabelText("Valore per FWHM") as HTMLInputElement).value).toBe("3")
    expect(sezione.textContent).toContain(
      "partenza > 2,5 rispetto al gruppo · Rousseeuw & Croux 1993",
    )
    expect(sezione.textContent).toContain("· cambiato")
    expect(sezione.textContent).toContain("rispetto al setup")
    expect(sezione.textContent).toContain(
      "partenza < la soglia dell'oggetto, spenta · esteso sotto 30°, stella sotto 45°",
    )
    const altezza = within(sezione).getByLabelText("Valore per Altezza") as HTMLInputElement
    expect([altezza.value, altezza.placeholder]).toEqual(["", "—"])
    expect(sezione.textContent).toContain(
      "partenza > 65%, spenta · regola di ING: grigio fino a 0,65",
    )
    expect(sezione.textContent).toContain("(oggetto, tempo di posa, guadagno, offset e binning)")
    const ecc = within(sezione).getByLabelText("Confronto per Eccentricità") as HTMLSelectElement
    const accesi = (s: HTMLSelectElement) =>
      [...s.options].filter((o) => !o.disabled).map((o) => o.value)
    expect(ecc.options).toHaveLength(4)
    expect(accesi(ecc)).toEqual([">", ">="])
    const alt = within(sezione).getByLabelText("Confronto per Altezza") as HTMLSelectElement
    expect(accesi(alt)).toEqual(["<", "<="])
    expect(within(sezione).getByRole("radio", { name: "L" }).getAttribute("aria-checked")).toBe(
      "true",
    )
  })

  it("una riga cambiata si salva subito per il setup e il filtro", async () => {
    await vaiAllaSelezione()
    const sezione = await regione()

    fireEvent.click(within(sezione).getByRole("radio", { name: "Ha" }))
    const campo = await within(sezione).findByLabelText("Valore per FWHM")
    fireEvent.change(campo, { target: { value: "2,8" } })
    fireEvent.blur(campo)
    await waitFor(() =>
      expect(scritte("PUT")).toContainEqual(
        expect.objectContaining({
          url: expect.stringContaining("filter=ha"),
          corpo: { measure: "fwhm", enabled: true, kind: "relative", comparison: ">", amount: 2.8 },
        }),
      ),
    )
    fireEvent.click(within(sezione).getByRole("switch", { name: "Accendi Eccentricità" }))
    await waitFor(() =>
      expect(scritte("PUT")).toContainEqual(
        expect.objectContaining({
          corpo: expect.objectContaining({ measure: "eccentricity", enabled: true }),
        }),
      ),
    )
  })

  it("un valore che non e' un numero non parte e dice perche'", async () => {
    await vaiAllaSelezione()
    const sezione = await regione()

    const campo = await within(sezione).findByLabelText("Valore per FWHM")
    fireEvent.change(campo, { target: { value: "tre" } })
    fireEvent.blur(campo)
    expect(await within(sezione).findByText("✕ Serve un numero, per esempio 2 o 1,5.")).toBeTruthy()
    expect(scritte("PUT")).toEqual([])
  })

  it("la formula del setup si legge prima e si salva se si legge", async () => {
    await vaiAllaSelezione()
    const sezione = await regione()

    const formula = await within(sezione).findByLabelText("Formula")
    expect((formula as HTMLInputElement).value).toBe("FWHM / SNR > 0,012")
    fireEvent.change(formula, { target: { value: "SNR < 1" } })
    await waitFor(
      () =>
        expect(scritte("PUT")).toContainEqual(
          expect.objectContaining({ corpo: { text: "SNR < 1", enabled: true } }),
        ),
      { timeout: 2000 },
    )
  })

  it("Rimetti i valori di partenza c'e' solo con una partenza cambiata", async () => {
    await vaiAllaSelezione()
    const sezione = await regione()

    fireEvent.click(
      await within(sezione).findByRole("button", { name: "Rimetti i valori di partenza" }),
    )
    await waitFor(() => expect(scritte("DELETE")).toHaveLength(1))
    expect(scritte("DELETE")[0]?.url).toContain("rig=fra%7C2600%7C400")
  })

  it("Rimetti toglie anche la formula sbagliata mai salvata", async () => {
    await vaiAllaSelezione({ setups: [SETUP] }, 200, { problem: "ends_early", word: "" })
    const sezione = await regione()

    const formula = await within(sezione).findByLabelText("Formula")
    fireEvent.change(formula, { target: { value: "FWHM >" } })
    expect(
      await within(sezione).findByText("✕ La formula finisce a metà.", {}, { timeout: 2000 }),
    ).toBeTruthy()
    fireEvent.click(within(sezione).getByRole("button", { name: "Rimetti i valori di partenza" }))
    await waitFor(() =>
      expect(within(sezione).queryByText("✕ La formula finisce a metà.")).toBeNull(),
    )
    expect((within(sezione).getByLabelText("Formula") as HTMLInputElement).value).toBe(
      "FWHM / SNR > 0,012",
    )
    expect(scritte("PUT")).toEqual([])
  })

  it("senza partenze cambiate Rimetti non c'e'", async () => {
    await vaiAllaSelezione({ setups: [{ ...SETUP, changed: false }] })
    const sezione = await regione()

    expect(await within(sezione).findByLabelText("Valore per FWHM")).toBeTruthy()
    expect(
      within(sezione).queryByRole("button", { name: "Rimetti i valori di partenza" }),
    ).toBeNull()
  })

  it("senza setup misurati dice cosa fare", async () => {
    await vaiAllaSelezione({ setups: [] })

    expect(await screen.findByText(/Nessun setup con frame misurati/)).toBeTruthy()
  })

  it("se AstroLog non risponde lo dice, con Riprova", async () => {
    await vaiAllaSelezione({ detail: "no" }, 500)

    expect(await screen.findByText("Partenze non disponibili.")).toBeTruthy()
  })
})
