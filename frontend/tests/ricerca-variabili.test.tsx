// @vitest-environment jsdom
/**
 * Le variabili pulsanti nella **Ricerca** (contratto `ricerca.md`): chi aspetta una visita, il blocco
 * che si sposta, la risposta a un nome, l'elenco da scaricare.
 */
import { fireEvent, screen, waitFor } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import type { DaVisitare, StellaTrovata, Visita } from "../src/api/ricerca"
import { cambia, pulisci } from "./banco"
import { apri, CERCA, cerca, chieste, LETTO, NESSUNA, PAGINA, RICERCA } from "./ricerca-banco"

afterEach(pulisci)

const DOVE = "/ricerca?tipi=variabili"
const ELENCO = "/api/v1/research/lists/variables"

const STELLA = {
  kind: "variabile",
  star_id: 61,
  name: "R Leo",
  type: "M",
  period_d: 312.2,
  mag_max: 4.4,
  mag_min: 11,
  peak: null,
  tonight: { bright: 7.13, faint: 9.36 },
  cadence_days: 10,
  last: "2026-12-05",
} as const
const MIRA: DaVisitare = { ...STELLA, planned: false, room: true }
const ROSSA: DaVisitare = { ...MIRA, star_id: 62, name: "Z UMa", type: "SRB", last: null }
const BLOCCO: Visita = {
  ...STELLA,
  id: "variabile.61",
  start: "2026-12-22T01:00:00+01:00",
  end: "2026-12-22T01:05:00+01:00",
  altitude: [
    { at: "2026-12-22T01:00:00+01:00", deg: 41.2 },
    { at: "2026-12-22T01:05:00+01:00", deg: 42.1 },
  ],
  filter: "V",
  exposure_s: 45,
  exposure_from: "frames",
  exposure_most_s: 95,
  frames: 5,
  binning: 2,
  filters: [{ name: "V", code: "V", exposure_s: 45 }],
}
const TROVATA: StellaTrovata = { ...NESSUNA, kind: "variabile", name: "R Leo" }

const conVariabili = (campi: Partial<typeof RICERCA> = {}, trovata = TROVATA) =>
  apri(
    { blocks: [], visits: [MIRA, ROSSA], ...campi },
    {
      [ELENCO]: { stato: 200, corpo: { ...LETTO, key: "variables" } },
      [CERCA]: { stato: 200, corpo: trovata },
    },
    DOVE,
  )

describe("le variabili che aspettano una visita", () => {
  it("dicono tipo, escursione, periodo, quanto sono luminose e l'ultima visita", async () => {
    await conVariabili()
    expect(await screen.findByText("Cosa si fa stanotte · 2")).toBeDefined()
    expect(screen.getByText("Mira · mag 4,4–11,0 · periodo 312 giorni")).toBeDefined()
    expect(screen.getByText("semiregolare · mag 4,4–11,0 · periodo 312 giorni")).toBeDefined()
    expect(
      screen.getAllByText("Stanotte fra mag 7,1 e 9,4 · una visita ogni 10 giorni"),
    ).toHaveLength(2)
    expect(screen.getAllByText(/^Ultima ripresa il 5 dicembre/)).toHaveLength(1)
    expect(await screen.findByText(/AAVSO VSX, Gaia, VizieR$/)).toBeDefined()
    fireEvent.click(screen.getByRole("button", { name: /Aggiungi.*Z UMa/ }))
    await waitFor(() =>
      expect(chieste().at(-1)).toMatchObject({ action: "add", kind: "variabile", star_id: 62 }),
    )
  })

  it("nel piano o senza posto non si aggiungono", async () => {
    await conVariabili({
      visits: [
        { ...MIRA, planned: true, room: false },
        { ...ROSSA, room: false },
      ],
    })
    expect(await screen.findByText("✓ nel piano")).toBeDefined()
    expect(screen.getAllByText("Nelle ore libere del piano non si riprende.")).toHaveLength(1)
    expect(screen.queryByRole("button", { name: /Aggiungi .*(R Leo|Z UMa)/ })).toBeNull()
  })

  it("senza nessuna lo dice; senza elenco si scarica; senza filtro si va in Attrezzatura", async () => {
    await conVariabili({ visits: [] })
    expect(
      await screen.findByText("Stanotte nessuna variabile pulsante è da riprendere."),
    ).toBeDefined()
    pulisci()
    await conVariabili({ visits: [], visit_gap: "no_list" })
    expect(await screen.findByText("Manca l’elenco delle variabili pulsanti.")).toBeDefined() // glifo-ok: testo
    expect(screen.getByRole("button", { name: "Scarica l’elenco" })).toBeDefined() // glifo-ok: testo
    pulisci()
    await conVariabili({ visits: [], visit_gap: "no_filter" })
    expect(await screen.findByText(/^Le variabili si riprendono in V/)).toBeDefined()
  })

  it("Rifai mette solo loro", async () => {
    await conVariabili()
    fireEvent.click(await screen.findByRole("link", { name: /Completa/ }))
    await waitFor(() =>
      expect(chieste().at(-1)).toMatchObject({ action: "complete", kinds: ["variabile"] }),
    )
  })
})

it.each([
  [{ type: "DCEP", period_d: 5.366, cadence_days: 1 }, "Cefeide", "5,4", "ogni notte"],
  [
    { type: "CWA", period_d: 17.27, cadence_days: 2 },
    "Cefeide di popolazione II",
    "17,3",
    "ogni 2 giorni",
  ],
  [{ type: "RVB", period_d: 146.4, cadence_days: 5 }, "RV Tauri", "146", "ogni 5 giorni"],
] as const)(
  "una lenta di ogni tipo dice il suo nome e il suo ritmo: %o",
  async (campi, tipo, giorni, ritmo) => {
    await conVariabili({ visits: [{ ...MIRA, ...campi }] })
    expect(
      await screen.findByText(`${tipo} · mag 4,4–11,0 · periodo ${giorni} giorni`),
    ).toBeDefined()
    expect(screen.getByText(`Stanotte fra mag 7,1 e 9,4 · una visita ${ritmo}`)).toBeDefined()
  },
)

describe("il blocco di una visita", () => {
  it("si sposta, si toglie, e aperto dice blocco, altezza, magnitudine e il massimo della posa", async () => {
    await conVariabili({ visit_blocks: [BLOCCO] })
    const blocco = await screen.findByRole("button", { name: /^R Leo, .*01:00/ })
    expect(
      screen.getByText("blocco 01:00–01:05 · altezza 41°–42° · stanotte fra mag 7,1 e 9,4"),
    ).toBeDefined()
    expect(screen.getByText("5 frame in V, senza dither, binning 2")).toBeDefined()
    expect(
      screen.getByText("Al massimo 95 s: oltre, nel blocco non ci stanno tre frame."),
    ).toBeDefined()
    expect(screen.getByText("variabile pulsante")).toBeDefined()
    expect(screen.queryByText("minimo previsto")).toBeNull()
    // cinque minuti: una barra stretta col solo nome, senza curva
    expect(blocco.dataset.corto).toBe("si")
    expect(blocco.querySelector("svg")).toBeNull()
    fireEvent.keyDown(blocco, { key: "ArrowRight" })
    await waitFor(() =>
      expect(chieste().at(-1)).toMatchObject({ action: "put", block_id: "variabile.61" }),
    )
    fireEvent.keyDown(blocco, { key: "Delete" })
    await waitFor(() =>
      expect(chieste().at(-1)).toMatchObject({ action: "remove", block_id: "variabile.61" }),
    )
  })

  it("una veloce dice il suo ciclo in ore, e dura un ciclo intero", async () => {
    const VELOCE = { type: "HADS", period_d: 0.12, tonight: null, last: null } as const
    await conVariabili({
      visits: [{ ...MIRA, ...VELOCE, mag_min: 4.9, cadence_days: 30 }],
      visit_blocks: [{ ...BLOCCO, ...VELOCE, exposure_most_s: 187 }],
    })
    expect(
      await screen.findByText("Delta Scuti di grande ampiezza · mag 4,4–4,9 · un ciclo in 2,9 ore"),
    ).toBeDefined()
    expect(
      screen.getByText(
        "Un ciclo intero, con dentro un massimo: l’AAVSO lo chiede ogni qualche anno.",
      ), // glifo-ok: testo
    ).toBeDefined()
    expect(screen.getByText("blocco 01:00–01:05, un ciclo intero · altezza 41°–42°")).toBeDefined()
    expect(
      screen.getByText("Al massimo 187 s: oltre, la curva ha troppo pochi punti."),
    ).toBeDefined()
  })

  it("una RR Lyrae dice l'ora del massimo, e il blocco resta li'", async () => {
    const RR = {
      type: "RRAB", period_d: 0.57, tonight: null, last: null, peak: "2026-12-22T01:40:00+01:00",
    } as const // prettier-ignore
    await conVariabili({
      visits: [{ ...MIRA, ...RR, cadence_days: 30 }],
      visit_blocks: [{ ...BLOCCO, ...RR }],
    })
    expect(
      await screen.findByText("RR Lyrae · mag 4,4–11,0 · massimo verso le 01:40"),
    ).toBeDefined()
    expect(
      screen.getByText(/^Una serie attorno al massimo, che l’AAVSO chiede ogni qualche anno/),
    ).toBeDefined()
    expect(
      screen.getByText("blocco 01:00–01:05, attorno al massimo delle 01:40 · altezza 41°–42°"),
    ).toBeDefined()
    cambia({ [`POST ${PAGINA}`]: { stato: 422, corpo: { detail: { code: "not_up" } } } })
    fireEvent.keyDown(screen.getByRole("button", { name: /^R Leo, .*01:00/ }), { key: "ArrowLeft" })
    expect(
      await screen.findByText("Il suo massimo è a un’altra ora: il blocco resta lì."), // glifo-ok: testo
    ).toBeDefined()
  })

  it("trascinata dove non sale, dice perche' senza parlare della Luna", async () => {
    await conVariabili({ visit_blocks: [BLOCCO] })
    const blocco = await screen.findByRole("button", { name: /^R Leo, .*01:00/ })
    cambia({ [`POST ${PAGINA}`]: { stato: 422, corpo: { detail: { code: "not_up" } } } })
    fireEvent.keyDown(blocco, { key: "ArrowLeft" })
    expect(
      await screen.findByText("A quell’ora la stella non si riprende: è bassa o non c’è buio."), // glifo-ok: testo
    ).toBeDefined()
  })

  it.each([
    [1, "Tolta dal piano 1 variabile: quella notte non è più da riprendere."], // glifo-ok: testo
    [3, "Tolte dal piano 3 variabili: quella notte non sono più da riprendere."], // glifo-ok: testo
  ])("chi e' uscito dal piano si dice: %i", async (n, frase) => {
    await conVariabili({ visits_dropped: n })
    expect(await screen.findByText(frase)).toBeDefined()
  })
})

describe("i blocchi di cinque minuti vicini", () => {
  const alle = (id: number, ora: string, fine: string): Visita => ({
    ...BLOCCO,
    id: `variabile.${id}`,
    name: `Stella ${id}`,
    start: `2026-12-22T${ora}:00+01:00`,
    end: `2026-12-22T${fine}:00+01:00`,
  })
  const posto = (id: number) =>
    screen.getByRole("button", { name: new RegExp(`^Stella ${id}, `) }).dataset.fila

  it("stanno su righe loro, chi e' solo tiene tutta l'altezza", async () => {
    await conVariabili({
      visit_blocks: [
        alle(3, "01:10", "01:15"),
        alle(1, "01:00", "01:05"),
        alle(2, "01:05", "01:10"),
        alle(4, "01:15", "01:20"),
        alle(5, "03:00", "03:05"),
      ],
    })
    await screen.findByRole("button", { name: /^Stella 1, / })
    expect([1, 2, 3, 4, 5].map(posto)).toEqual(["1-3", "2-3", "3-3", "1-3", "1-1"])
  })
})

describe("una variabile cercata per nome", () => {
  it("che aspetta entra subito", async () => {
    await conVariabili({}, { ...TROVATA, due: 61 })
    await screen.findByText("R Leo")
    cerca("r leo")
    await waitFor(() =>
      expect(chieste().at(-1)).toMatchObject({ action: "add", kind: "variabile", star_id: 61 }),
    )
  })

  it.each([
    [{ due: 61 }, { planned: true, room: false }, "R Leo è nel piano."], // glifo-ok: testo
    [{ due: 61 }, { room: false }, "Nelle ore libere del piano R Leo non si riprende."],
    [
      { done: "2026-12-15", back: "2026-12-25" },
      {},
      "R Leo è già ripresa il 15 dicembre: torna utile dal 25 dicembre.", // glifo-ok: testo
    ],
    [
      { miss: "bright" as const },
      {},
      "R Leo è troppo luminosa per questo setup: satura anche con la posa più corta.", // glifo-ok: testo
    ],
    [
      {},
      {},
      "R Leo stanotte non si riprende: è troppo bassa, troppo luminosa o troppo debole.", // glifo-ok: testo
    ],
  ])("se no dice perche': %o", async (trovata, riga, frase) => {
    await conVariabili({ visits: [{ ...MIRA, ...riga }] }, { ...TROVATA, ...trovata })
    await screen.findByText("Cosa si fa stanotte · 1")
    cerca("R Leo")
    expect(await screen.findByText(frase)).toBeDefined()
    expect(chieste().filter((c) => c.action === "add")).toHaveLength(0)
  })
})
