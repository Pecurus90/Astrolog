// @vitest-environment jsdom
/**
 * NEO e comete nella **Ricerca** (tavola del 24/12, "Asteroidi e comete"; contratto `ricerca.md`):
 * i tipi spuntati, le proposte, il blocco che si sposta, l'elenco del Minor Planet Center.
 */
import { fireEvent, screen, waitFor } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import type { InMoto, Proposto } from "../src/api/ricerca"
import { famiglieDette, inMotoDetto } from "../src/RicercaDati"
import { adesso, cambia, pulisci } from "./banco"
import { apri, cerca, chieste, PAGINA, RICERCA } from "./ricerca-banco"

afterEach(pulisci)

const MOBILI = "/api/v1/research/moving"
const TUTTO = "/ricerca?tipi=binarie,mobili"
const SOLO_MOBILI = "/ricerca?tipi=mobili"

const COMETA: Proposto = {
  kind: "cometa",
  target_id: 9,
  name: "29P",
  title: "29P/Schwassmann-Wachmann",
  source: "mpc",
  magnitude: 14.93,
  rate_arcsec_min: 1.86,
  sigma_arcsec: null,
  wanted: null,
  exposure_most_s: 90,
  length_min: 60,
  done: null,
  planned: false,
  room: true,
}
const NEO: Proposto = {
  ...COMETA,
  kind: "neo",
  target_id: 4,
  name: "X00001",
  title: "X00001",
  source: "neocp",
  rate_arcsec_min: 12.4,
}
const BLOCCO: InMoto = {
  ...COMETA,
  id: "cometa.9",
  start: "2026-12-22T01:00:00+01:00",
  end: "2026-12-22T02:00:00+01:00",
  altitude: [
    { at: "2026-12-22T01:00:00+01:00", deg: 41.2 },
    { at: "2026-12-22T02:00:00+01:00", deg: 50.7 },
  ],
  filter: "L",
  exposure_s: 60,
  exposure_from: "start",
  frames: 55,
  binning: 1,
  filters: [{ name: "V", code: "V", exposure_s: 60 }],
}
const STATO = {
  site_id: 1,
  status: "ok",
  attempted_at: "2026-12-21T10:00:00Z",
  succeeded_at: "2026-12-21T10:00:00Z",
  next_at: null,
  neos: 1,
  comets: 1,
  source: "x",
}

const conMobili = (campi: Partial<typeof RICERCA> = {}, dove = SOLO_MOBILI, stato = STATO) =>
  apri(
    { moving: [NEO, COMETA], moving_blocks: [BLOCCO], ...campi },
    { [MOBILI]: { stato: 200, corpo: stato } },
    dove,
  )

describe("i tipi della Ricerca", () => {
  it("accesi tutti di partenza; una spunta tolta va nell'indirizzo e nasconde le sue proposte", async () => {
    await conMobili({}, TUTTO)
    expect(await screen.findByText("Cosa si fa stanotte · 5")).toBeDefined()
    expect(screen.getByRole("heading", { name: "Binarie a eclisse" })).toBeDefined()
    fireEvent.click(screen.getByRole("checkbox", { name: "Binarie a eclisse" }))
    expect(await screen.findByText("Cosa si fa stanotte · 2")).toBeDefined()
    expect(window.location.search).toBe("?tipi=mobili")
    expect(screen.queryByRole("heading", { name: "Asteroidi e comete" })).toBeNull()
    fireEvent.click(screen.getByRole("checkbox", { name: "Asteroidi e comete" }))
    expect(await screen.findByText("Nessun tipo scelto.")).toBeDefined()
    fireEvent.click(screen.getByRole("checkbox", { name: "Binarie a eclisse" }))
    fireEvent.click(screen.getByRole("checkbox", { name: "Asteroidi e comete" }))
    expect(await screen.findByText("Cosa si fa stanotte · 5")).toBeDefined()
    expect(window.location.search).toBe("?tipi=binarie%2Cmobili")
    fireEvent.click(screen.getByRole("checkbox", { name: "Esopianeti" }))
    fireEvent.click(await screen.findByRole("checkbox", { name: "Variabili pulsanti" }))
    fireEvent.click(await screen.findByRole("checkbox", { name: "Campagne AAVSO" }))
    fireEvent.click(await screen.findByRole("checkbox", { name: "Supernove" }))
    await waitFor(() => expect(window.location.search).toBe(""))
  })

  it("Rifai e Completa mettono solo i tipi spuntati", async () => {
    await conMobili()
    fireEvent.click(await screen.findByRole("link", { name: /Completa/ }))
    await waitFor(() =>
      expect(chieste().at(-1)).toMatchObject({ action: "complete", kinds: ["neo", "cometa"] }),
    )
  })

  it("dall'indirizzo si leggono solo i tipi che esistono", () => {
    expect(famiglieDette(null)).toEqual([
      "binarie",
      "pianeti",
      "variabili",
      "campagne",
      "supernove",
      "mobili",
    ])
    expect(famiglieDette("mobili,altro")).toEqual(["mobili"])
    expect(famiglieDette("nessuno")).toEqual([])
  })
})

describe("le proposte di NEO e comete", () => {
  it("dicono tipo, magnitudine, moto e cio' che dice l'MPC; si aggiungono col loro tipo", async () => {
    await conMobili({
      moving: [
        NEO,
        { ...COMETA, wanted: true },
        { ...COMETA, target_id: 10, room: false, done: "2026-12-20" },
      ],
    })
    expect(await screen.findByText("asteroide · mag 14,9 · 12,4″/min")).toBeDefined()
    expect(screen.getAllByText("cometa · mag 14,9 · 1,9″/min")).toHaveLength(2)
    expect(screen.getByText(/Da confermare: dati solo per uso personale/)).toBeDefined()
    expect(screen.getByText("Altre misure sono utili per la sua orbita.")).toBeDefined()
    expect(screen.getByText(/^Già ripreso il 20 dicembre/)).toBeDefined()
    expect(screen.getByText("Nelle ore libere del piano non si riprende.")).toBeDefined()
    expect(await screen.findByText(/^NEO e comete letti .* · Minor Planet Center$/)).toBeDefined()
    fireEvent.click(screen.getByRole("button", { name: "Aggiungi X00001 al piano" }))
    await waitFor(() =>
      expect(chieste().at(-1)).toMatchObject({ action: "add", kind: "neo", target_id: 4 }),
    )
  })

  it("uno da confermare gia' ripreso tiene l'avviso sull'uso personale", async () => {
    await conMobili({ moving: [{ ...NEO, wanted: true, done: "2026-12-20" }] })
    const nota = await screen.findByText(/^Già ripreso il 20 dicembre/)
    expect(nota.textContent).toContain("solo per uso personale")
    expect(nota.textContent).not.toContain("Altre misure")
  })

  it("una cercata per nome entra nel piano senza chiedere alle binarie", async () => {
    await conMobili()
    await screen.findByText("Cosa si fa stanotte · 2")
    const messa = { ...RICERCA, moving: [{ ...COMETA, planned: true }], moving_blocks: [BLOCCO] }
    cambia({ ...adesso(), [`POST ${PAGINA}`]: { stato: 200, corpo: messa } })
    cerca("29p")
    await waitFor(() =>
      expect(chieste().at(-1)).toMatchObject({ action: "add", kind: "cometa", target_id: 9 }),
    )
    expect(await screen.findByText("29P/Schwassmann-Wachmann è nel piano.")).toBeDefined()
  })

  it("si trova con la sigla sola o col nome solo; il nome intero vince", () => {
    const uno = (target_id: number, name: string, title: string) => ({
      ...COMETA,
      target_id,
      name,
      title,
    })
    const elenco = [
      uno(1, "2P/Encke", "2P/Encke"),
      uno(2, "C/2099 A1", "C/2099 A1 (Encke)"),
      uno(3, "433", "(433) Eros"),
      uno(4, "Eros", "Eros"),
    ]
    const chi = (scritto: string) => inMotoDetto(scritto, elenco)?.target_id
    expect(["2p", "Encke", "2P/Encke"].map(chi)).toEqual([1, 1, 1])
    expect(["C/2099 A1", "2099 a1", "C/2099 A1 (Encke)"].map(chi)).toEqual([2, 2, 2])
    expect(["433", "eros"].map(chi)).toEqual([3, 4])
    expect(["C", "P", "", "Enc", "Algol"].map(chi)).toEqual(Array(5).fill(undefined))
  })

  it("senza posto lo dice, e senza l'elenco delle binarie un nome ignoto non si chiede", async () => {
    await conMobili({
      gap: "no_list",
      transit_gap: "no_list",
      visit_gap: "no_list",
      supernova_gap: "no_list",
      moving: [{ ...COMETA, room: false }],
    })
    await screen.findByText("Cosa si fa stanotte · 1")
    cerca("29P/Schwassmann-Wachmann")
    expect(
      await screen.findByText(
        "Nelle ore libere del piano 29P/Schwassmann-Wachmann non si riprende.",
      ),
    ).toBeDefined()
    cerca("Algol")
    expect(await screen.findByText(/^«Algol» non è fra le binarie/)).toBeDefined()
    expect(chieste()).toHaveLength(1)
  })
})

describe("il blocco di un NEO o di una cometa", () => {
  it("si sposta con le frecce e si toglie con Canc", async () => {
    await conMobili()
    const blocco = await screen.findByRole("button", {
      name: "29P/Schwassmann-Wachmann, 01:00–02:00",
    })
    fireEvent.keyDown(blocco, { key: "ArrowRight" })
    await waitFor(() => expect(chieste().at(-1)).toMatchObject({ action: "put" }))
    const mossa = chieste().at(-1) as { block_id: string; start: string }
    expect(mossa.block_id).toBe("cometa.9")
    expect(Date.parse(mossa.start)).toBe(Date.parse("2026-12-22T01:05:00+01:00"))
    fireEvent.keyDown(blocco, { key: "Delete" })
    await waitFor(() =>
      expect(chieste().at(-1)).toMatchObject({ action: "remove", block_id: "cometa.9" }),
    )
  })

  it("scelto, dice blocco, altezza, moto, frame e la posa oltre cui lascia la scia", async () => {
    await conMobili()
    fireEvent.keyDown(await screen.findByRole("button", { name: /^29P.*01:00/ }), { key: "Enter" })
    expect(screen.getByText("blocco 01:00–02:00 · altezza 41°–51° · 1,9″/min")).toBeDefined()
    expect(
      screen.getByText(
        "Al massimo 90 s: oltre, l’oggetto lascia la scia o non ci stanno tre frame.",
      ),
    ).toBeDefined()
    expect(screen.getByText("55 frame in L, senza dither")).toBeDefined()
    expect(
      screen.getByText("Minimi e transiti stanno alla loro ora. Gli altri blocchi si trascinano."),
    ).toBeDefined()
  })

  it("dove non c'e' posto o non si riprende, il rifiuto lo dice", async () => {
    await conMobili()
    for (const [code, dice] of [
      ["no_room", /^Lì non c’è posto/],
      ["not_up", /^A quell’ora l’oggetto non si riprende/],
    ] as const) {
      const blocco = await screen.findByRole("button", { name: /^29P.*01:00/ })
      cambia({ ...adesso(), [`POST ${PAGINA}`]: { stato: 409, corpo: { detail: { code } } } })
      fireEvent.keyDown(blocco, { key: "ArrowLeft" })
      expect(await screen.findByText(dice)).toBeDefined()
    }
  })

  it("una posa oltre il massimo dice il massimo di quell'oggetto", async () => {
    await conMobili({ blocks: [] })
    const posa = await screen.findByRole("textbox", { name: /^Posa di 29P/ })
    cambia({
      ...adesso(),
      [`POST ${PAGINA}`]: { stato: 422, corpo: { detail: { code: "bad_exposure" } } },
    })
    fireEvent.change(posa, { target: { value: "300" } })
    fireEvent.blur(posa)
    expect(
      await screen.findByText("La posa di 29P/Schwassmann-Wachmann va da 1 a 90 secondi."),
    ).toBeDefined()
    expect(screen.queryByText("minimo previsto")).toBeNull()
  })

  it("chi e' uscito dal piano da solo si conta", async () => {
    await conMobili({ moving_blocks: [], moving_dropped: 2 })
    expect(await screen.findByText(/^Tolti dal piano 2 fra NEO e comete/)).toBeDefined()
    pulisci()
    await conMobili({ moving_blocks: [], moving_dropped: 1 })
    expect(await screen.findByText(/^Tolto dal piano 1 fra NEO e comete/)).toBeDefined()
  })
})

describe("senza l'elenco del Minor Planet Center", () => {
  it("lo scarico dice cosa manda; le binarie tengono il loro piano", async () => {
    await conMobili({ moving_gap: "no_list", moving: [], moving_blocks: [] }, TUTTO)
    expect(await screen.findByText("Cosa si fa stanotte · 3")).toBeDefined()
    expect(screen.getByText(/arrotondate a circa 1 km/)).toBeDefined()
    cambia({
      ...adesso(),
      [`POST ${MOBILI}/refresh`]: { stato: 200, corpo: STATO },
      [`POST ${PAGINA}`]: { stato: 200, corpo: { ...RICERCA, moving: [COMETA] } },
    })
    fireEvent.click(screen.getByRole("button", { name: "Scarica NEO e comete" }))
    expect(await screen.findByText("Cosa si fa stanotte · 4")).toBeDefined()
  })

  it("uno scarico fallito dice perche', col pulsante ancora li'", async () => {
    await conMobili({ moving_gap: "no_list", moving: [], moving_blocks: [] })
    const scarica = await screen.findByRole("button", { name: "Scarica NEO e comete" })
    cambia({
      ...adesso(),
      [`POST ${MOBILI}/refresh`]: { stato: 200, corpo: { ...STATO, status: "unreachable" } },
    })
    fireEvent.click(scarica)
    expect(await screen.findByText(/^NEO e comete non scaricati: il servizio non/)).toBeDefined()
    expect(screen.getByRole("button", { name: "Scarica NEO e comete" })).toBeDefined()
  })

  it("senza filtro o senza focale manda in Attrezzatura; l'ultimo tentativo fallito si dice", async () => {
    await conMobili({ moving_gap: "no_filter", moving: [], moving_blocks: [] })
    expect(await screen.findByText(/serve un filtro L, V, G o R/)).toBeDefined()
    pulisci()
    await conMobili({ moving_gap: "no_field", moving: [], moving_blocks: [] })
    expect(await screen.findByText(/mancano focale o camera/)).toBeDefined()
    expect(screen.getByRole("link", { name: "Apri Attrezzatura" })).toBeDefined()
    pulisci()
    await conMobili({}, SOLO_MOBILI, { ...STATO, status: "limited" })
    expect(await screen.findByText(/l’ultimo tentativo non è riuscito/)).toBeDefined()
  })
})
