// @vitest-environment jsdom
/**
 * Impostazioni, la sezione *Selezione dei frame* (tavola v82, 151-172): le partenze delle soglie per
 * setup e filtro, la formula per setup, Rimetti i valori di partenza; il vuoto e l'errore.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import {
  SALUTE,
  type Voce,
  adesso,
  cambia,
  chiamate,
  SPINA,
  STANOTTE,
  apriImpostazioni,
  disegna,
  impostazioni,
  pulisci,
  rispondi,
  scritture,
} from "./banco"
import { type Chiave, numero, t } from "../src/i18n"
import { nomeMisura } from "../src/SelezioneDati"

afterEach(pulisci)

const partenza = (enabled: boolean, kind: string, comparison: string, amount: number) => ({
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
    riga("altitude", partenza(false, "value", "<", 30)),
    riga("moon_illumination", partenza(false, "value", ">", 65)),
  ],
  expression: { text: "FWHM / SNR > 0,012", enabled: true },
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
      "partenza < 30°, spenta · come il Planner (di fabbrica 30°, massa d'aria 2, AAVSO)",
    )
    const altezza = within(sezione).getByLabelText("Valore per Altezza") as HTMLInputElement
    expect(altezza.value).toBe("30")
    expect(sezione.textContent).toContain(
      "partenza > 65%, spenta · il limite della Luna delle Impostazioni (regola di ING)",
    )
    expect(sezione.textContent).toContain("(oggetto, posa, guadagno, offset e binning)")
    const ecc = within(sezione).getByLabelText("Confronto per Eccentricità") as HTMLSelectElement
    const accesi = (s: HTMLSelectElement) =>
      [...s.options].filter((o) => !o.disabled).map((o) => o.value)
    expect(ecc.options).toHaveLength(4)
    expect(accesi(ecc)).toEqual([">", ">="])
    const alt = within(sezione).getByLabelText("Confronto per Altezza") as HTMLSelectElement
    expect(accesi(alt)).toEqual([">", ">=", "<", "<="])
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

    expect(await screen.findByText("Partenze non disponibili")).toBeTruthy()
    expect(screen.getByText("AstroLog non risponde, riprova.")).toBeTruthy()
  })
})

describe("Impostazioni, la Selezione dei frame riga per riga", () => {
  /** Le righe che la rotta risponde, al posto di quelle del banco. */
  async function conRighe(righe: unknown, altre: Record<string, Voce> = {}) {
    rispondi({
      ...STANOTTE,
      "/api/v1/settings": { stato: 200, corpo: impostazioni(true) },
      "/api/v1/review": { stato: 200, corpo: { to_confirm: 0 } },
      "/api/health": { stato: 200, corpo: SALUTE },
      "/api/v1/selection/starts/rows": { stato: 200, corpo: righe },
      "PUT /api/v1/selection/starts/rule": { stato: 200, corpo: righe },
      "PUT /api/v1/selection/starts/expression": { stato: 200, corpo: righe },
      "/api/v1/selection/expression": { stato: 200, corpo: { problem: null, word: "" } },
      "/api/v1/selection/starts": { stato: 200, corpo: { setups: [SETUP] } },
      ...SPINA,
      ...altre,
    })
    await disegna()
    await apriImpostazioni()
    fireEvent.click(await screen.findByRole("tab", { name: t("nav.selection") }))
    const sezione = await regione()
    await within(sezione).findByLabelText(t("selection.formula"))
    return sezione
  }
  const fonteDi = (sezione: HTMLElement, misura: string) =>
    within(sezione)
      .getByLabelText(t("settings.selection.value", { misura: nomeMisura(misura) }))
      .closest(".al-imp__sel-riga")
      ?.querySelector(":scope > .al-colonna.al-testo--piccolo")?.textContent ?? ""

  it("ogni misura cita la sua fonte, le altre Rousseeuw & Croux", async () => {
    const misure = [
      "stars",
      "background",
      "signal_weight",
      "trails",
      "sky_rate",
      "moon_altitude",
      "moon_separation",
    ]
    const sezione = await conRighe({
      ...RIGHE,
      rules: [RIGHE.rules[0], ...misure.map((m) => riga(m, partenza(true, "relative", ">", 3)))],
    })
    expect(fonteDi(sezione, "stars")).toContain(t("settings.selection.src.qn"))
    for (const m of misure.slice(1))
      expect(fonteDi(sezione, m)).toContain(
        t(m === "moon_separation" ? "ui.noConvention" : (`settings.selection.src.${m}` as Chiave)),
      )
    expect(fonteDi(sezione, "stars")).toBe(
      t("settings.selection.start", {
        soglia: `> 3 ${t("settings.selection.kind.group")}`,
        spenta: "",
        fonte: t("settings.selection.src.qn"),
      }),
    )
  })

  it("come funzionano: otto righe col loro segno, la k della FWHM dentro", async () => {
    const sezione = await conRighe(RIGHE)
    const come = [...sezione.ownerDocument.querySelectorAll(".al-imp__sel-come")]
    const chiavi = [
      ["✕", "mark"],
      ["✓", "hand"],
      ["–", "group"],
      ["↔", "relative"],
      ["!", "limit"],
      ["=", "here"],
      ["ƒ", "formula"],
      ["?", "unmeasured"],
    ]
    expect(come.map((c) => c.textContent)).toEqual(
      chiavi.map(
        ([s, k]) => `${s}${t(`settings.selection.how.${k}` as Chiave, { k: numero(2.5) })}`,
      ),
    )
  })

  it("il tipo: a valore con la sua unita', e l'altezza rispetto al gruppo prende la k", async () => {
    const sezione = await conRighe(RIGHE)
    const tipo = (m: string) =>
      within(sezione).getByLabelText(
        t("settings.selection.kind", { misura: nomeMisura(m) }),
      ) as HTMLSelectElement
    expect([...tipo("fwhm").options].map((o) => o.textContent)).toEqual([
      t("settings.selection.kind.group"),
      t("settings.selection.kind.valueIn", { u: "″" }),
    ])
    expect(tipo("eccentricity").options[1]?.textContent).toBe(t("ui.word.value"))
    fireEvent.change(tipo("altitude"), { target: { value: "relative" } })
    await waitFor(() => expect(scritte("PUT")).toHaveLength(1))
    expect(scritte("PUT")[0]?.corpo).toEqual({
      measure: "altitude",
      enabled: false,
      kind: "relative",
      comparison: "<",
      amount: 2.5,
    })
    fireEvent.change(tipo("fwhm"), { target: { value: "value" } })
    await waitFor(() => expect(scritte("PUT")).toHaveLength(2))
    expect(scritte("PUT")[1]?.corpo).toEqual({
      measure: "fwhm",
      enabled: true,
      kind: "value",
      comparison: ">",
      amount: 3,
    })
  })

  it("il confronto cambiato si salva", async () => {
    const sezione = await conRighe(RIGHE)
    fireEvent.change(
      within(sezione).getByLabelText(t("settings.selection.cmp", { misura: nomeMisura("fwhm") })),
      { target: { value: "<=" } },
    )
    await waitFor(() => expect(scritte("PUT")).toHaveLength(1))
    expect(scritte("PUT")[0]?.corpo).toEqual(
      expect.objectContaining({ measure: "fwhm", comparison: "<=" }),
    )
  })

  it("un valore che l'API rifiuta resta scritto e si segna; uno vuoto non parte", async () => {
    const sezione = await conRighe(RIGHE, {
      "PUT /api/v1/selection/starts/rule": { stato: 422, corpo: { detail: "no" } },
    })
    const campo = within(sezione).getByLabelText(
      t("settings.selection.value", { misura: nomeMisura("fwhm") }),
    ) as HTMLInputElement
    fireEvent.change(campo, { target: { value: "  " } })
    fireEvent.blur(campo)
    expect(scritte("PUT")).toEqual([])
    expect(campo.getAttribute("aria-invalid")).toBe("false")
    fireEvent.change(campo, { target: { value: "-4" } })
    fireEvent.blur(campo)
    await waitFor(() => expect(campo.getAttribute("aria-invalid")).toBe("true"))
    expect(campo.value).toBe("-4")
    expect(screen.queryByText(t("settings.saveFailed"))).toBeNull()
    fireEvent.change(campo, { target: { value: "-5" } })
    expect(campo.getAttribute("aria-invalid")).toBe("false")
  })

  it("una scrittura che non va lo dice con Riprova, e Riprova la rimanda", async () => {
    const sezione = await conRighe(RIGHE, {
      "PUT /api/v1/selection/starts/rule": { stato: 500, corpo: { detail: "no" } },
    })
    fireEvent.click(
      within(sezione).getByRole("switch", {
        name: new RegExp(nomeMisura("eccentricity")),
      }),
    )
    expect(await screen.findByText(t("settings.saveFailed"))).toBeTruthy()
    fireEvent.click(screen.getByRole("button", { name: t("action.retry") }))
    await waitFor(() => expect(scritte("PUT")).toHaveLength(2))
    expect(scritte("PUT")[1]?.corpo).toEqual(scritte("PUT")[0]?.corpo)
  })

  it("una scrittura andata toglie l'avviso di quella fallita", async () => {
    const sezione = await conRighe(RIGHE, {
      "PUT /api/v1/selection/starts/rule": { stato: 500, corpo: { detail: "no" } },
    })
    const campo = within(sezione).getByLabelText(
      t("settings.selection.value", { misura: nomeMisura("fwhm") }),
    )
    fireEvent.change(campo, { target: { value: "2" } })
    fireEvent.blur(campo)
    expect(await screen.findByText(t("settings.saveFailed"))).toBeTruthy()
    cambia({
      ...adesso(),
      "PUT /api/v1/selection/starts/rule": { stato: 200, corpo: RIGHE },
    })
    fireEvent.change(campo, { target: { value: "2,2" } })
    fireEvent.blur(campo)
    await waitFor(() => expect(screen.queryByText(t("settings.saveFailed"))).toBeNull())
    await waitFor(() => expect((campo as HTMLInputElement).value).toBe("3"))
  })

  it("Rimetti che non va lo dice, e Riprova lo rimanda", async () => {
    const sezione = await conRighe(RIGHE, {
      "DELETE /api/v1/selection/starts": { stato: 500, corpo: { detail: "no" } },
    })
    fireEvent.click(within(sezione).getByRole("button", { name: t("settings.planner.reset") }))
    expect(await screen.findByText(t("settings.saveFailed"))).toBeTruthy()
    fireEvent.click(screen.getByRole("button", { name: t("action.retry") }))
    await waitFor(() => expect(scritte("DELETE")).toHaveLength(2))
  })

  it("la formula vuota che si spegne si salva senza leggerla", async () => {
    const sezione = await conRighe({ ...RIGHE, expression: { text: "", enabled: true } })
    fireEvent.click(
      within(sezione).getByRole("switch", {
        name: t("selection.rules.switchOff", { misura: t("selection.formula.switch") }),
      }),
    )
    await waitFor(() => expect(scritte("PUT")).toHaveLength(1))
    expect(scritte("PUT")[0]?.corpo).toEqual({ text: "", enabled: false })
    expect(chiamate().some((c) => c.includes("/selection/expression"))).toBe(false)
  })

  it("due setup: il secondo apre il suo primo filtro, e il filtro senza nome lo dice", async () => {
    const altro = {
      key: "rc|294|300",
      name: null,
      changed: false,
      filters: [{ key: "none", name: null, passband: null, arcsec: false }],
    }
    const sezione = await conRighe(RIGHE, {
      "/api/v1/selection/starts": { stato: 200, corpo: { setups: [SETUP, altro] } },
    })
    fireEvent.click(within(sezione).getByRole("radio", { name: "Ha" }))
    const tendina = within(sezione).getByLabelText(t("ui.word.rig")) as HTMLSelectElement
    expect([...tendina.options].map((o) => o.textContent)).toEqual([SETUP.name, "rc|294|300"])
    fireEvent.change(tendina, { target: { value: "rc|294|300" } })
    const nessuno = await within(sezione).findByRole("radio", { name: t("filters.none") })
    expect(nessuno.getAttribute("aria-checked")).toBe("true")
    expect(sezione.textContent).toContain(
      t("settings.selection.under", { setup: "rc|294|300", filtro: t("filters.none") }),
    )
    await waitFor(() =>
      expect(chiamate().some((c) => c.includes("rig=rc%7C294%7C300&filter=none"))).toBe(true),
    )
    expect(within(sezione).queryByRole("button", { name: t("settings.planner.reset") })).toBeNull()
  })

  it("se AstroLog non risponde, Riprova rilegge", async () => {
    await vaiAllaSelezione({ detail: "no" }, 500)
    const prima = chiamate().filter((c) => c.endsWith("/api/v1/selection/starts")).length
    fireEvent.click(await screen.findByRole("button", { name: t("action.retry") }))
    await waitFor(() =>
      expect(chiamate().filter((c) => c.endsWith("/api/v1/selection/starts")).length).toBe(
        prima + 1,
      ),
    )
  })
})
