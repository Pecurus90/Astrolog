// @vitest-environment jsdom
/**
 * Le supernove nella **Ricerca** (contratto `ricerca.md`): cosa se ne sa, il blocco, la risposta a
 * un nome, l'elenco che manca.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import type { StellaTrovata, Supernova, SupernovaDaFare } from "../src/api/ricerca"
import { filtriNelRapporto, noteDellaSupernova, rigaDellaSupernova } from "../src/RicercaDati"
import { pulisci } from "./banco"
import { apri, CERCA, cerca, chieste, LETTO, NESSUNA, RICERCA } from "./ricerca-banco"

afterEach(pulisci)

const ELENCO = "/api/v1/research/lists/supernovae"
const TNS = "https://www.wis-tns.org/object/2026ahvu"
const STELLA = {
  kind: "supernova",
  star_id: 7,
  name: "SN 2026ahvu",
  type: "Ia",
  host: "NGC 1433",
  mag: 13.4,
  seen: "2026-12-16",
  peak_mag: 11.9,
  peak_day: "2026-11-26",
  bands: ["V", "B"],
  cadence_days: 4,
  last: "2026-12-05",
  url: TNS,
  alone: false,
  galaxy_night: null,
} satisfies Partial<SupernovaDaFare>
const SOLA: SupernovaDaFare = { ...STELLA, planned: false, room: true }
const BLOCCO: Supernova = {
  ...STELLA,
  id: "supernova.7",
  start: "2026-12-22T01:00:00+01:00",
  end: "2026-12-22T01:10:00+01:00",
  altitude: [
    { at: "2026-12-22T01:00:00+01:00", deg: 41.2 },
    { at: "2026-12-22T01:10:00+01:00", deg: 43.1 },
  ],
  filter: "V, B",
  exposure_s: 60,
  exposure_from: "start",
  exposure_most_s: 90,
  frames: 8,
  binning: 1,
  filters: [{ name: "V", code: "V", exposure_s: 60 }],
}
const TROVATA: StellaTrovata = { ...NESSUNA, kind: "supernova", name: "SN 2026ahvu" }

const conSupernove = (campi: Partial<typeof RICERCA> = {}, trovata = TROVATA) =>
  apri(
    { blocks: [], supernovae: [SOLA], ...campi },
    {
      [ELENCO]: { stato: 200, corpo: { ...LETTO, key: "supernovae" } },
      [CERCA]: { stato: 200, corpo: trovata },
    },
    "/ricerca?tipi=supernove",
  )

describe("le supernove proposte", () => {
  it("dicono tipo, galassia, ultima misura, massimo e la scheda nel registro", async () => {
    await conSupernove()
    expect(
      await screen.findByText("Ia · NGC 1433 · mag 13,4 il 16 dicembre · in V, B"),
    ).toBeDefined()
    expect(
      screen.getByText("Massimo finora mag 11,9, il 26 novembre. Una visita ogni 4 giorni."),
    ).toBeDefined()
    expect(screen.getByText("Ultima ripresa il 5 dicembre.")).toBeDefined()
    const scheda = screen.getByRole("link", { name: /^Transient Name Server/ })
    expect([scheda.getAttribute("href"), scheda.getAttribute("rel")]).toEqual([
      TNS,
      "noopener noreferrer",
    ])
    expect(await screen.findByText(/Bright Supernova, D\. Bishop$/)).toBeDefined()
    fireEvent.click(screen.getByRole("button", { name: /SN 2026ahvu/ }))
    await waitFor(() =>
      expect(chieste().at(-1)).toMatchObject({ action: "add", kind: "supernova", star_id: 7 }),
    )
  })

  it("chi non ha tipo ne' galassia lo dice, senza righe vuote", () => {
    const nuova = { ...SOLA, type: null, host: null, last: null }
    expect(rigaDellaSupernova(nuova)).toBe(
      "non ancora classificata · mag 13,4 il 16 dicembre · in V, B",
    )
    expect(noteDellaSupernova(nuova)).toHaveLength(1)
  })

  it("la sua galassia: sparita da un anno, gia' in archivio, o da riprendere", () => {
    const note = (campi: Partial<SupernovaDaFare>) =>
      noteDellaSupernova({ ...SOLA, last: "2026-12-05", ...campi })
    expect(note({}).at(-1)).toBe(
      "La sua galassia da sola te la propone l’app un anno dopo l’ultima visita.",
    )
    expect(note({ galaxy_night: "2025-03-02" }).at(-1)).toMatch(
      /^La sua galassia senza di lei è già nel tuo archivio: 2 mar/, // glifo-ok: testo
    )
    expect(note({ alone: true })).toHaveLength(2)
    expect(note({ alone: true })[0]).toMatch(/^È sparita da un anno/) // glifo-ok: testo
  })

  it("ogni filtro col suo codice per il rapporto e la sua posa", () => {
    const filters: Supernova["filters"] = [
      { name: "V", code: "V", exposure_s: 60 },
      { name: "Blu", code: "TB", exposure_s: 120 },
      { name: null, code: "CV", exposure_s: 30 },
    ]
    expect(filtriNelRapporto({ ...BLOCCO, filters })).toBe(
      "Filtri nel rapporto AAVSO: V (V) 60 s · Blu (TB) 120 s · nessun filtro (CV) 30 s.",
    )
  })

  it("nessuna stanotte, e l'elenco che manca col suo pulsante", async () => {
    await conSupernove({ supernovae: [] })
    expect(
      await screen.findByText("Stanotte nessuna supernova è alla portata di questo setup."), // glifo-ok: testo
    ).toBeDefined()
    pulisci()
    await conSupernove({ supernovae: [], supernova_gap: "no_list" })
    expect(await screen.findByText("Manca l’elenco delle supernove.")).toBeDefined() // glifo-ok: testo
    pulisci()
    await conSupernove({ supernovae: [], supernova_gap: "no_filter" })
    expect(await screen.findByText(/^Le supernove si riprendono in V, B, R o I/)).toBeDefined()
  })
})

describe("una supernova nel piano", () => {
  it("si legge coi suoi filtri, sta in legenda, e dice quante sono uscite", async () => {
    await conSupernove({
      supernova_blocks: [BLOCCO],
      supernovae: [{ ...SOLA, planned: true }],
      supernovae_dropped: 1,
    })
    expect(
      await screen.findByText("blocco 01:00–01:10 · altezza 41°–43° · V, B a turno"),
    ).toBeDefined()
    expect(
      screen.getByText("Tolta dal piano 1 supernova: quella notte non è più da riprendere."), // glifo-ok: testo
    ).toBeDefined()
    const legenda = document.querySelector<HTMLElement>(".al-legenda") as HTMLElement
    expect(within(legenda).getByText("supernova")).toBeDefined()
    expect(within(legenda).queryByText("minimo previsto")).toBeNull()
    pulisci()
    await conSupernove({ supernovae_dropped: 3, supernova_gap: "no_list" })
    expect(await screen.findByText("Manca l’elenco delle supernove.")).toBeDefined() // glifo-ok: testo
    expect(screen.queryByText(/^Tolte dal piano/)).toBeNull() // il perche' e' l'elenco
    pulisci()
    await conSupernove({ supernova_blocks: [{ ...BLOCCO, exposure_most_s: 300 }] })
    expect(await screen.findByText("Al massimo 300 s per frame.")).toBeDefined()
    pulisci()
    await conSupernove({ supernovae_dropped: 3 })
    expect(await screen.findByText(/^Tolte dal piano 3 supernove/)).toBeDefined()
  })
})

describe("una supernova cercata per nome", () => {
  it("entra subito quando aspetta; se no dice quando torna o perche' resta fuori", async () => {
    await conSupernove({}, { ...TROVATA, due: 7 })
    await screen.findByText("SN 2026ahvu")
    cerca("2026ahvu")
    await waitFor(() =>
      expect(chieste().at(-1)).toMatchObject({ action: "add", kind: "supernova", star_id: 7 }),
    )
    pulisci()
    await conSupernove({}, { ...TROVATA, done: "2026-12-20", back: "2026-12-24" })
    await screen.findByText("SN 2026ahvu")
    cerca("2026ahvu")
    expect(await screen.findByText(/^SN 2026ahvu .*20 dicembre.*24 dicembre/)).toBeDefined()
    pulisci()
    await conSupernove()
    await screen.findByText("SN 2026ahvu")
    cerca("2026ahvu")
    expect(await screen.findByText(/^SN 2026ahvu stanotte resta fuori/)).toBeDefined()
  })
})
