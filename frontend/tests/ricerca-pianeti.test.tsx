// @vitest-environment jsdom
/**
 * Gli esopianeti nella **Ricerca** (tavola del 24/12, "Esopianeti"; contratto `ricerca.md`): i
 * transiti proposti con cio' che ne dice ExoClock, il blocco alla sua ora, l'elenco da scaricare.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import type { Minimo, Serie } from "../src/api/ricerca"
import { noteDelPianeta, rigaDellaStella, rispostaDellaStella } from "../src/RicercaDati"
import { adesso, cambia, pulisci } from "./banco"
import {
  apri,
  CERCA,
  cerca,
  chieste,
  LETTO,
  LIBERO,
  NESSUNA,
  PAGINA,
  RICERCA,
  SERIE,
} from "./ricerca-banco"

afterEach(pulisci)

const ELENCO = "/api/v1/research/lists/exoplanets"
const DOVE = "/ricerca?tipi=pianeti"

const CHI: NonNullable<Minimo["planet"]> = {
  priority: "high",
  recent: 2,
  oc_min: 0.4,
  depth_mmag: 17.81,
  aperture_mm: 127,
  aperture_known: true,
}
const TRANSITO: Minimo = {
  ...LIBERO,
  kind: "transito",
  star_id: 41,
  cycle: 7,
  name: "WASP-12b",
  minimum: "2026-12-21T23:02:00+01:00",
  mag_max: 11.29,
  last_year: null,
  planet: CHI,
}
const BLOCCO: Serie = {
  ...SERIE,
  id: "transito.41.7",
  kind: "transito",
  star_id: 41,
  cycle: 7,
  name: "WASP-12b",
  minimum: TRANSITO.minimum,
  planet: CHI,
}

it("un pianeta della NASA dice che ExoClock non lo segue", () => {
  const m = { ...TRANSITO, planet: { ...CHI, priority: "unfollowed" as const, depth_mmag: 5.4 } }
  expect(rigaDellaStella(m)).toBe("ExoClock non lo segue · cala di 5,4 mmag · mag 11,3")
})

const conPianeti = (campi: Partial<typeof RICERCA> = {}, dove = DOVE) =>
  apri(
    { proposals: [...RICERCA.proposals, TRANSITO], ...campi },
    { [ELENCO]: { stato: 200, corpo: { ...LETTO, key: "exoplanets" } } },
    dove,
  )

describe("i transiti proposti", () => {
  it("stanno per conto loro, con ora, priorita' e profondita', e si aggiungono col loro tipo", async () => {
    await conPianeti()
    expect(await screen.findByText("Cosa si fa stanotte · 1")).toBeDefined()
    expect(screen.queryByText("minimo 22:51 · binaria a eclisse")).toBeNull()
    expect(screen.getByText("transito 23:02 · dalle 21:20 alle 00:22")).toBeDefined()
    expect(screen.getByText("priorità alta · cala di 17,8 mmag · mag 11,3")).toBeDefined()
    expect(
      await screen.findByText(/^Elenco del.* · ExoClock, NASA Exoplanet Archive$/),
    ).toBeDefined()
    fireEvent.click(screen.getByRole("button", { name: "Aggiungi WASP-12b al piano" }))
    await waitFor(() =>
      expect(chieste().at(-1)).toMatchObject({ action: "add", kind: "transito", star_id: 41 }),
    )
  })

  it("senza il diametro la riga dell'ordine dice l'ordine vero e cosa scrivere", async () => {
    await conPianeti({
      proposals: [{ ...TRANSITO, planet: { ...CHI, aperture_known: false } }],
    })
    expect(await screen.findByText(/^Prima chi chiede un telescopio più piccolo/)).toBeDefined()
    expect(screen.queryByText(/^Prima quelli che ExoClock/)).toBeNull()
  })

  it("con le binarie accanto ognuno ha il suo elenco", async () => {
    await conPianeti({}, "/ricerca?tipi=binarie,pianeti")
    expect(await screen.findByText("Cosa si fa stanotte · 4")).toBeDefined()
    expect(screen.getByRole("heading", { name: "Esopianeti" })).toBeDefined()
    expect(screen.getAllByText("minimo 22:51 · binaria a eclisse")).toHaveLength(3)
  })

  it.each([
    [{ oc_min: 12.4 }, null, ["in ritardo di 12 min"]],
    [{ oc_min: -30 }, null, ["in anticipo di 30 min"]],
    [{ oc_min: 4.4 }, null, []],
    [{ oc_min: 5 }, null, ["in ritardo di 5 min"]],
    [{ aperture_known: false, aperture_mm: 178.1 }, null, ["almeno 179 mm"]],
    [{}, "2026-12-20", ["Già ripreso il 20 dicembre"]],
  ])("la riga dice solo cio' che cambia qualcosa: %j", (campi, done, dice) => {
    const note = noteDelPianeta({ ...TRANSITO, done, planet: { ...CHI, ...campi } })
    expect(note).toHaveLength(dice.length)
    for (const [i, d] of dice.entries()) expect(note[i]).toContain(d)
    expect(noteDelPianeta(LIBERO)).toEqual([])
  })

  it("ogni priorita' ha la sua parola", () => {
    const parola = (priority: typeof CHI.priority) =>
      rigaDellaStella({ ...TRANSITO, planet: { ...CHI, priority } }).split(" · ")[0]
    expect((["alert", "high", "medium", "low"] as const).map(parola)).toEqual([
      "da misurare subito",
      "priorità alta",
      "priorità media",
      "priorità bassa",
    ])
  })
})

describe("il transito sulla linea", () => {
  it("e' un blocco fermo alla sua ora, con la sua legenda", async () => {
    await conPianeti({ blocks: [BLOCCO] })
    const blocco = await screen.findByRole("button", {
      name: "WASP-12b, transito 23:02, dalle 21:05 alle 00:35",
    })
    expect(within(blocco).getByText("transito 23:02")).toBeDefined()
    expect(blocco.getAttribute("data-presa")).toBe("fermo")
    expect(screen.getByText("transito previsto")).toBeDefined()
    // la curva piena del blocco ha il suo nome, nella tinta dei transiti
    const altezza = screen.getByText("altezza sull’orizzonte").querySelector("i")
    expect(altezza?.style.getPropertyValue("--legenda-colore")).toBe("var(--tipo-exo)")
    expect(screen.queryByText("minimo previsto")).toBeNull()
    expect(screen.getByText(/^transito 23:02 ± 4 min · blocco/)).toBeDefined()
  })
})

describe("senza l'elenco degli esopianeti", () => {
  it("si scarica da ExoClock, e la notte si rilegge", async () => {
    await conPianeti({ transit_gap: "no_list", proposals: [] })
    const scarica = await screen.findByRole("button", { name: "Scarica l’elenco" })
    expect(screen.getByText(/^Si scarica da ExoClock/)).toBeDefined()
    cambia({
      ...adesso(),
      [`POST ${ELENCO}/refresh`]: { stato: 200, corpo: { ...LETTO, key: "exoplanets" } },
      [`POST ${PAGINA}`]: { stato: 200, corpo: { ...RICERCA, proposals: [TRANSITO] } },
    })
    fireEvent.click(scarica)
    expect(await screen.findByText("Cosa si fa stanotte · 1")).toBeDefined()
  })

  it("senza un filtro rosso o trasparente manda in Attrezzatura; senza transiti lo dice", async () => {
    await conPianeti({ transit_gap: "no_filter", proposals: [] })
    expect(await screen.findByText(/^I transiti si riprendono in R/)).toBeDefined()
    expect(screen.getByRole("link", { name: "Apri Attrezzatura" })).toBeDefined()
    pulisci()
    await conPianeti({ proposals: [] })
    expect(
      await screen.findByText("Stanotte nessun transito si riprende per intero."),
    ).toBeDefined()
  })
})

describe("un pianeta cercato per nome", () => {
  it("entra nel piano col suo tipo", async () => {
    await apri(
      { proposals: [TRANSITO] },
      {
        [ELENCO]: { stato: 200, corpo: LETTO },
        [CERCA]: {
          stato: 200,
          corpo: { ...NESSUNA, kind: "transito", name: "WASP-12b", tonight: TRANSITO },
        },
      },
      DOVE,
    )
    await screen.findByText("Cosa si fa stanotte · 1")
    cerca("wasp-12 b")
    await waitFor(() =>
      expect(chieste().at(-1)).toMatchObject({ action: "add", kind: "transito", star_id: 41 }),
    )
  })

  it("le frasi parlano di transito; a chi manca il telescopio non si promette un'altra data", () => {
    const uno = { ...NESSUNA, kind: "transito" as const, name: "WASP-12b" }
    expect(rispostaDellaStella("x", { ...uno, miss: "no_minimum" })).toBe(
      "WASP-12b non ha un transito questa notte. Nei prossimi dodici mesi nessun suo transito si riprende intero da qui.",
    )
    expect(rispostaDellaStella("x", { ...uno, miss: "aperture" })).toBe(
      "WASP-12b chiede un telescopio più grande di questo.",
    )
    expect(rispostaDellaStella("x", { ...uno, tonight: TRANSITO })).toBe(
      "WASP-12b è nel piano, transito alle 23:02.",
    )
  })
})
