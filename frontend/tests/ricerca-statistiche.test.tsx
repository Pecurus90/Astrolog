// @vitest-environment jsdom
/**
 * La **Ricerca**, scheda Statistiche (tavola `Ricerca` del 24/12, contratto `ricerca-registro.md`,
 * passo 44.6.1.6): misure per mese e per tipo, da cosa dipende la qualita'; la qualita' di un oggetto.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import type { Dipendenza, OggettoMisurato, QualitaDeiPosti, Statistiche } from "../src/api/registro"
import { type Voce, disegna, pulisci, violazioni } from "./banco"
import { PIANO, rispondiPiano } from "./piano-banco"

afterEach(pulisci)

const REGISTRO = "/api/v1/research/register"
const NUMERI = `GET ${REGISTRO}/statistics`

const fascia = (low: number, high: number, rms: number, share: number) => ({
  low,
  high,
  night: null,
  count: 8,
  rms,
  share,
})
const notte = (night: string, rms: number, share: number) => ({
  low: null,
  high: null,
  night,
  count: 5,
  rms,
  share,
})
const PER_MAGNITUDINE: Dipendenza = {
  factor: "magnitude",
  bands: [fascia(16.2, 17.4, 0.21, 0.25), fascia(17.5, 19, 0.84, 1)],
  best: 0,
  worst: 1,
}
const PER_ALTEZZA: Dipendenza = {
  factor: "altitude",
  bands: [fascia(25.4, 44.6, 0.42, 1), fascia(45, 45, 0.4, 0.95)],
  best: null,
  worst: null,
}
const PER_NOTTE: Dipendenza = {
  factor: "night",
  bands: [notte("2026-12-09", 0.2, 0.25), notte("2026-12-10", 0.8, 1)],
  best: 0,
  worst: 1,
}
const LETTI: Statistiche = {
  years: [2026, 2025],
  year: 2026,
  months: Array.from({ length: 12 }, (_, i) => ({
    count: i === 11 ? 40 : 0,
    before: i === 10 ? 20 : 0,
    share: i === 11 ? 1 : 0,
    share_before: i === 10 ? 0.5 : 0,
    when: i === 11 ? ("current" as const) : ("past" as const),
  })),
  measures: 40,
  measures_before: 52,
  measures_same_period: 45,
  change: -5,
  kinds: [
    { kind: "asteroid", objects: 3, measures: 32, share: 1 },
    { kind: "star", objects: 1, measures: 8, share: 0.25 },
  ],
  quality: [PER_MAGNITUDINE, PER_ALTEZZA, PER_NOTTE],
}
const BUONA: QualitaDeiPosti = {
  count: 12,
  rms: 0.31,
  ra: 0,
  dec: 0,
  clock_s: 0.8,
  clock_unsure_s: 0.1,
  clock_off: true,
  grade: "good",
}
const NEO: OggettoMisurato = {
  id: 7,
  kind: "asteroid",
  name: "2026 XA912",
  names: [],
  note: "",
  own_names: "",
  marks: { watched: false, priority: false, archived: false, uncounted: false },
  measures: 12,
  quality: BUONA,
  state: "confirmed",
  states: { provisional: 0, confirmed: 12, rejected: 0 },
  nights: 3,
  first_night: "2026-12-04",
  last_night: "2026-12-08",
  mag_min: 18.2,
  mag_max: 18.6,
  band: "G",
}
const LENTO: OggettoMisurato = {
  ...NEO,
  id: 8,
  name: "2026 XB913",
  quality: { ...BUONA, rms: 1.4, grade: "poor", clock_s: null, clock_off: false },
}
const SENZA: OggettoMisurato = { ...NEO, id: 9, name: "2026 XC914", quality: null }

async function apri(
  porte: Record<string, Voce> = {},
  dove = "?scheda=statistiche",
  oggetti = [NEO],
) {
  window.history.pushState({}, "", `/ricerca${dove}`)
  rispondiPiano(PIANO, {
    [NUMERI]: { stato: 200, corpo: LETTI },
    ...Object.fromEntries(
      oggetti.map((o) => [
        `GET ${REGISTRO}/objects/${o.id}`,
        { stato: 200, corpo: { object: o, measures: [], curves: [] } },
      ]),
    ),
    ...porte,
    // the bench takes the first address that fits: the shortest goes last
    [`GET ${REGISTRO}/objects`]: {
      stato: 200,
      corpo: { objects: oggetti, stations: [{ code: "X99", site: "Casa", measures: 3 }] },
    },
  })
  return disegna()
}

const carta = (nome: string) => within(screen.getByRole("region", { name: nome }))

describe("la Ricerca, Statistiche", () => {
  it("le misure per mese accanto all'anno prima, e per tipo", async () => {
    const { container } = await apri()
    expect(
      await screen.findByRole("img", { name: "Misure per mese nel 2026: 40 in tutto" }),
    ).toBeDefined()
    const mesi = carta("Misure per mese")
    expect(mesi.getByText(/periodo del 2025/).textContent).toBe(
      "40 contro 45 nello stesso periodo del 2025 · −5",
    )
    expect(mesi.getAllByText("40")).toHaveLength(1)
    const tipi = carta("Per tipo")
    expect(tipi.getByText("Asteroidi · 3 oggetti")).toBeDefined()
    expect(tipi.getByText("Stelle · 1 oggetto")).toBeDefined()
    expect(await violazioni(container)).toEqual([])
  })

  it("senza l'anno prima non si confronta", async () => {
    await apri({ [NUMERI]: { stato: 200, corpo: { ...LETTI, measures_before: 0 } } })
    await screen.findByRole("region", { name: "Misure per mese" })
    expect(screen.queryByText(/periodo del 2025/)).toBeNull()
  })

  it("l'anno scelto va nell'indirizzo", async () => {
    await apri()
    fireEvent.click(await screen.findByRole("tab", { name: "2025" }))
    await waitFor(() => expect(window.location.search).toBe("?scheda=statistiche&anno=2025"))
  })

  it("da cosa dipende la qualita': una differenza sicura si dice, una no", async () => {
    await apri()
    await screen.findByRole("region", { name: "Da cosa dipende la qualità" })
    const q = carta("Da cosa dipende la qualità")
    expect(q.getByText("mag 16,2–17,4 · 8 misure")).toBeDefined()
    expect(
      q.getByText("Le misure migliori: mag 16,2–17,4, 0,21″. Le peggiori: mag 17,5–19,0, 0,84″."),
    ).toBeDefined()
    fireEvent.click(q.getByRole("tab", { name: "Altezza" }))
    expect(q.getByText("25–45° · 8 misure")).toBeDefined()
    expect(q.getByText("45° · 8 misure")).toBeDefined()
    expect(q.getByText("Qui non si vede una differenza sicura.")).toBeDefined()
    fireEvent.click(q.getByRole("tab", { name: "Notte" }))
    expect(q.getByText("9 dic 2026 · 5 misure")).toBeDefined()
  })

  it("coi residui di meno di due fasce lo dice, senza scelta", async () => {
    await apri({ [NUMERI]: { stato: 200, corpo: { ...LETTI, quality: [] } } })
    expect(await screen.findByText(/^Servono più residui/)).toBeDefined()
    expect(carta("Da cosa dipende la qualità").queryByRole("tab", { name: "Altezza" })).toBeNull()
  })

  it("se il servizio non risponde, lo dice e si riprova", async () => {
    await apri({ [NUMERI]: { stato: 500, corpo: {} } })
    expect(await screen.findByRole("button", { name: /Riprova/ })).toBeDefined()
  })
})

describe("la qualita' di un oggetto", () => {
  it("una colonna nell'elenco, vuota se i residui non bastano", async () => {
    await apri({}, "?scheda=oggetti", [NEO, LENTO, SENZA])
    const riga = async (nome: string) =>
      (await screen.findByRole("link", { name: nome })).closest("tr")?.textContent
    expect(await riga("2026 XA912")).toContain("0,31″")
    expect(await riga("2026 XB913")).toContain("1,40″")
    expect(await riga("2026 XC914")).not.toContain("″")
  })

  it("nella finestra: i residui e l'orologio", async () => {
    await apri({}, "?scheda=oggetti&oggetto=7")
    const finestra = within(await screen.findByRole("dialog", { name: "2026 XA912" }))
    expect(await finestra.findByText("Qualità delle tue misure")).toBeDefined()
    expect(finestra.getByText("scarto quadratico medio 0,31″, su 12 misure")).toBeDefined()
    expect(finestra.getByText(/controlla l’ora del computer$/)).toBeDefined()
  })

  it("nella finestra: un oggetto lento non giudica l'orologio", async () => {
    await apri({}, "?scheda=oggetti&oggetto=8", [LENTO])
    const finestra = within(await screen.findByRole("dialog", { name: "2026 XB913" }))
    expect(await finestra.findByText("Qualità delle tue misure")).toBeDefined()
    expect(finestra.queryByText(/a posto$|controlla l’ora/)).toBeNull()
  })
})
