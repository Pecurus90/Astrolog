// @vitest-environment jsdom
/**
 * Le campagne dell'AAVSO nella **Ricerca** (contratto `ricerca.md`): cosa chiedono, il blocco coi
 * suoi filtri, la risposta a un nome, la chiave che manca.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import type { Campagna, CampagnaDaFare, StellaTrovata } from "../src/api/ricerca"
import { noteDellaCampagna, rigaDellaCampagna } from "../src/RicercaDati"
import { cambia, pulisci } from "./banco"
import { apri, CERCA, cerca, chieste, LETTO, NESSUNA, PAGINA, RICERCA } from "./ricerca-banco"

afterEach(pulisci)

const DOVE = "/ricerca?tipi=campagne"
const ELENCO = "/api/v1/research/lists/campaigns"
const AVVISO = "https://www.aavso.org/aavso-alert-notice-639"

const STELLA = {
  kind: "campagna",
  star_id: 7,
  name: "CH Cyg",
  type: "ZAND+SR",
  mag_max: 5.6,
  mag_min: 10.1,
  bands: ["V", "B"],
  cadence_days: 3,
  series_h: null,
  priority: true,
  lately: "2026-12-14T21:00:00Z",
  last: "2026-12-05",
  note: "B and V especially needed",
  notice: { title: "Alert Notice 639", url: AVVISO },
} satisfies Partial<CampagnaDaFare>
const SOLA: CampagnaDaFare = { ...STELLA, planned: false, room: true }
const BLOCCO: Campagna = {
  ...STELLA,
  id: "campagna.7",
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
const TROVATA: StellaTrovata = { ...NESSUNA, kind: "campagna", name: "CH Cyg" }

const conCampagne = (campi: Partial<typeof RICERCA> = {}, trovata = TROVATA) =>
  apri(
    { blocks: [], campaigns: [SOLA], ...campi },
    {
      [ELENCO]: { stato: 200, corpo: { ...LETTO, key: "campaigns" } },
      [CERCA]: { stato: 200, corpo: trovata },
    },
    DOVE,
  )

describe("le campagne proposte", () => {
  it("dicono escursione, filtri, cadenza, ultima osservazione e l'avviso che le chiede", async () => {
    await conCampagne()
    expect(await screen.findByText("ZAND+SR · mag 5,6–10,1 · in V, B")).toBeDefined()
    expect(
      screen.getByText(/^Un’osservazione ogni 3 giorni · l’ultima di chiunque il 14 dic/), // glifo-ok: testo
    ).toBeDefined()
    expect(screen.getByText("Chiesta con priorità.")).toBeDefined() // glifo-ok: testo
    expect(screen.getByText("L’AAVSO scrive: «B and V especially needed»")).toBeDefined() // glifo-ok: testo
    expect(screen.getByText("Ultima ripresa il 5 dicembre.")).toBeDefined()
    const avviso = screen.getByRole("link", { name: /^Alert Notice 639/ })
    expect([avviso.getAttribute("href"), avviso.getAttribute("rel")]).toEqual([
      AVVISO,
      "noopener noreferrer",
    ])
    fireEvent.click(screen.getByRole("button", { name: /Aggiungi.*CH Cyg/ }))
    await waitFor(() =>
      expect(chieste().at(-1)).toMatchObject({ action: "add", kind: "campagna", star_id: 7 }),
    )
  })

  it("cio' che l'AAVSO non dice non si scrive", () => {
    const nuda = {
      ...SOLA, type: null, mag_min: null, priority: false, lately: null, last: null, note: "",
      cadence_days: 1,
    } // prettier-ignore
    expect(rigaDellaCampagna(nuda)).toBe("mag 5,6 · in V, B")
    expect(noteDellaCampagna(nuda)).toEqual(["Un’osservazione ogni notte"]) // glifo-ok: testo
    expect(noteDellaCampagna({ ...nuda, cadence_days: 8.28 })[0]).toBe(
      "Un’osservazione ogni 8,3 giorni", // glifo-ok: testo
    )
  })

  it("senza chiave porta ai Servizi; senza elenco si scarica", async () => {
    await conCampagne({ campaigns: [], campaign_gap: "no_key" })
    expect(await screen.findByText("Serve la chiave del Target Tool.")).toBeDefined()
    expect(screen.getByRole("link", { name: /Apri Servizi/ }).getAttribute("href")).toContain(
      "/impostazioni/servizi",
    )
    pulisci()
    await conCampagne({ campaigns: [], campaign_gap: "no_list" })
    expect(await screen.findByText("Mancano le campagne AAVSO.")).toBeDefined()
    pulisci()
    await conCampagne({ campaigns: [], campaign_gap: "no_filter" })
    expect(await screen.findByText(/^Le campagne si riprendono in V, B, R, I o U/)).toBeDefined()
  })
})

describe("una campagna da seguire per ore", () => {
  it("lo dice nella proposta e nel blocco, in un filtro solo", async () => {
    const seguita = { series_h: 2.4, cadence_days: 0.1, bands: ["V" as const] }
    await conCampagne({
      campaigns: [{ ...SOLA, ...seguita }],
      campaign_blocks: [{ ...BLOCCO, ...seguita, filter: "V" }],
    })
    await screen.findByRole("button", { name: /^CH Cyg, .*01:00/ })
    expect(screen.getByText(/^Una serie di 2,4 ore: l’AAVSO chiede di seguirla/)).toBeDefined() // glifo-ok: testo
    expect(screen.getByText("blocco 01:00–01:10 · altezza 41°–43° · una serie in V")).toBeDefined() // glifo-ok: testo
    expect(
      screen.getByText("Al massimo 90 s: oltre, la curva ha troppo pochi punti."),
    ).toBeDefined()
  })
})

describe("il blocco di una campagna", () => {
  it("dice filtri a turno, frame e massimo della posa; si sposta", async () => {
    await conCampagne({ campaign_blocks: [BLOCCO] })
    const blocco = await screen.findByRole("button", { name: /^CH Cyg, .*01:00/ })
    expect(screen.getByText("blocco 01:00–01:10 · altezza 41°–43° · V, B a turno")).toBeDefined()
    expect(screen.getByText("8 frame in V, B, senza dither")).toBeDefined()
    expect(
      screen.getByText("Al massimo 90 s: oltre, nel blocco non ci stanno tre giri di filtri."),
    ).toBeDefined()
    expect(screen.getByText("campagna AAVSO")).toBeDefined()
    cambia({ [`POST ${PAGINA}`]: { stato: 422, corpo: { detail: { code: "not_up" } } } })
    fireEvent.keyDown(blocco, { key: "ArrowRight" })
    expect(await screen.findByText(/^A quell’ora la stella non si riprende/)).toBeDefined() // glifo-ok: testo
  })

  it.each([
    [1, /^Tolta dal piano 1 campagna/],
    [2, /^Tolte dal piano 2 campagne/],
  ])("chi e' uscito dal piano si dice: %i", async (n, frase) => {
    await conCampagne({ campaigns_dropped: n })
    expect(await screen.findByText(frase)).toBeDefined()
  })
})

describe("una campagna cercata per nome", () => {
  it("entra subito quando aspetta", async () => {
    await conCampagne({}, { ...TROVATA, due: 7 })
    await screen.findByText("CH Cyg")
    cerca("ch cyg")
    await waitFor(() =>
      expect(chieste().at(-1)).toMatchObject({ action: "add", kind: "campagna", star_id: 7 }),
    )
  })

  it("di una binaria dice anche perche' il minimo non c'e' e il prossimo", async () => {
    const binaria = {
      ...TROVATA, kind: "minimo" as const, miss: "no_minimum" as const, due: 7,
      next: "2026-12-27T20:31:00+01:00",
    } // prettier-ignore
    await conCampagne({}, binaria)
    await screen.findByText("CH Cyg")
    cerca("CH Cyg")
    await waitFor(() =>
      expect(chieste().at(-1)).toMatchObject({ action: "add", kind: "campagna", star_id: 7 }),
    )
    const minimo = /^CH Cyg non ha un minimo questa notte\. Il prossimo .* 27 dicembre/
    expect(await screen.findByText(minimo)).toBeDefined()
    pulisci()
    await conCampagne({ campaigns: [{ ...SOLA, planned: true }] }, binaria)
    await screen.findByText("CH Cyg")
    cerca("CH Cyg")
    expect(await screen.findByText("CH Cyg (campagna AAVSO) è nel piano.")).toBeDefined() // glifo-ok: testo
    expect(screen.getByText(minimo)).toBeDefined()
  })

  it("gia' ripresa dice quando torna; senza chiave la risposta la da' il tipo", async () => {
    const ripresa = { ...TROVATA, done: "2026-12-20", back: "2026-12-23" }
    await conCampagne({ campaigns: [] }, ripresa)
    await screen.findByText("Stanotte nessuna campagna è alla portata di questo setup.") // glifo-ok: testo
    cerca("CH Cyg")
    const detto = "CH Cyg è già ripresa il 20 dicembre: torna utile dal 23 dicembre." // glifo-ok: testo
    expect(await screen.findByText(detto)).toBeDefined()
    pulisci()
    await conCampagne({ campaigns: [], campaign_gap: "no_filter" }, ripresa)
    await screen.findByText(/^Le campagne si riprendono in V/)
    cerca("CH Cyg")
    const carta = await screen.findByRole("region", { name: "Cosa si fa stanotte" })
    await waitFor(() => expect(within(carta).queryByText(detto)).toBeNull())
  })
})
