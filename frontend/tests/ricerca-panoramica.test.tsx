// @vitest-environment jsdom
/**
 * La **Ricerca**, scheda Panoramica (tavola `Ricerca` del 24/12, contratto `ricerca-registro.md`,
 * passo 44.6.1.6): conti, novita' degli enti, oggetti da osservare, ultime notti; i segni sull'oggetto.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import type { Novita, OggettoMisurato, Panoramica, Parole } from "../src/api/registro"
import { type Voce, disegna, pulisci, scritture, violazioni } from "./banco"
import { PIANO, rispondiPiano } from "./piano-banco"

afterEach(pulisci)

const REGISTRO = "/api/v1/research/register"
const TUTTO = `GET ${REGISTRO}/overview`
const NESSUNO = { watched: false, priority: false, archived: false, uncounted: false }

const NEO: OggettoMisurato = {
  id: 7,
  kind: "asteroid",
  name: "2026 XA912",
  names: [],
  note: "",
  own_names: "",
  marks: { ...NESSUNO, watched: true, priority: true },
  measures: 12,
  state: "confirmed",
  states: { provisional: 0, confirmed: 12, rejected: 0 },
  nights: 3,
  first_night: "2026-12-04",
  last_night: "2026-12-08",
  mag_min: 18.2,
  mag_max: 18.6,
  band: "G",
}
const COMETA: OggettoMisurato = {
  ...NEO,
  id: 8,
  kind: "comet",
  name: "C/2026 X99",
  marks: { ...NESSUNO, watched: true },
  last_night: null,
}
const NUOVA: Novita = {
  object_id: 7,
  name: "2026 XA912",
  state: "confirmed",
  published_in: "MPEC 2026-Y914",
  count: 5,
  at: "2026-12-25T11:12:00Z",
  fresh: true,
}
const LETTA: Novita = { ...NUOVA, state: "rejected", published_in: null, count: 1, fresh: false }
const LETTI: Panoramica = {
  counts: {
    measures: 228,
    confirmed: 43,
    provisional: 180,
    rejected: 5,
    objects: 8,
    nights: 29,
    circulars: 2,
  },
  news: [NUOVA, LETTA],
  checked_at: "2026-12-25T11:12:00Z",
  nights: [
    { night: "2026-12-21", station: "X99", objects: ["(1)", "(2)", "(3)", "(4)"], count: 9 },
  ],
  watched: [NEO, COMETA],
}

async function apri(
  porte: Record<string, Voce> = {},
  dove = "?scheda=panoramica",
  oggetti = [NEO],
) {
  window.history.pushState({}, "", `/ricerca${dove}`)
  rispondiPiano(PIANO, {
    [TUTTO]: { stato: 200, corpo: LETTI },
    [`GET ${REGISTRO}/objects/7`]: {
      stato: 200,
      corpo: { object: NEO, measures: [], curves: [] },
    },
    ...porte,
    // the bench takes the first address that fits: the shortest goes last
    [`GET ${REGISTRO}/objects`]: {
      stato: 200,
      corpo: { objects: oggetti, stations: [{ code: "X99", site: "Casa", measures: 3 }] },
    },
  })
  return disegna()
}

describe("la Ricerca, Panoramica", () => {
  it("quanto si e' misurato, cosa ne e' stato, cosa c'e' di nuovo", async () => {
    const { container } = await apri()
    expect(await screen.findByText("misure confermate")).toBeDefined()
    expect(screen.getByText("su 228 fatte · in 2 MPEC")).toBeDefined()
    expect(screen.getByRole("button", { name: /^Provvisorie\s*180/ })).toBeDefined()
    expect(screen.getByText("5 misure confermate, MPEC 2026-Y914")).toBeDefined()
    expect(screen.getByText("1 misura rifiutata")).toBeDefined()
    expect(screen.getAllByText("nuova")).toHaveLength(1)
    expect(screen.getByText(/^ultimo controllo il 25 dic 2026, alle/)).toBeDefined()
    const righe = [...screen.getByRole("table").querySelectorAll("tbody tr")].map((r) =>
      [...(r as HTMLTableRowElement).cells].map((c) => c.textContent),
    )
    expect(righe).toEqual([["21 dic 2026", "X99", "(1), (2), (3) e altri 1", "9"]])
    expect(await violazioni(container)).toEqual([])
  })

  it("chi e' da osservare, il pressante lo dice, e apre la sua finestra", async () => {
    await apri()
    expect(await screen.findByText("asteroide · priorità alta")).toBeDefined()
    expect(screen.getByText("cometa")).toBeDefined()
    const carta = within(screen.getByRole("region", { name: "Da osservare" }))
    expect(carta.getByText("—")).toBeDefined()
    fireEvent.click(carta.getByText("2026 XA912"))
    expect(await screen.findByRole("dialog", { name: "2026 XA912" })).toBeDefined()
  })

  it("una tessera porta alla sua scheda", async () => {
    await apri()
    fireEvent.click(await screen.findByRole("button", { name: /^Oggetti\s*8/ }))
    await waitFor(() => expect(window.location.search).toBe("?scheda=oggetti"))
  })

  it("le novita' si segnano come lette", async () => {
    await apri({ [`PUT ${REGISTRO}/news/read`]: { stato: 500, corpo: {} } })
    fireEvent.click(await screen.findByRole("button", { name: "Segna come lette" }))
    expect(await screen.findByText("Il servizio non ha risposto.")).toBeDefined()
    expect(scritture().map((s) => s.corpo)).toEqual([{ up_to: NUOVA.at, station: null }])
  })

  it("una rifiutata resta rifiutata, anche con una circolare", async () => {
    const strana = { ...LETTA, published_in: "MPEC 2026-Y1" }
    await apri(
      { [TUTTO]: { stato: 200, corpo: { ...LETTI, news: [strana] } } },
      "?scheda=panoramica&stazione=X99",
    )
    expect(await screen.findByText("1 misura rifiutata")).toBeDefined()
  })

  it("senza novita', mai controllato, nessuno segnato", async () => {
    const counts = { ...LETTI.counts, confirmed: 1, circulars: 0 }
    await apri({
      [TUTTO]: {
        stato: 200,
        corpo: { counts, news: [LETTA], checked_at: null, nights: [], watched: [] },
      },
    })
    expect(await screen.findByText("misura confermata")).toBeDefined()
    expect(screen.getByText("su 228 fatte")).toBeDefined()
    expect(screen.getByText("non ancora controllato")).toBeDefined()
    expect(screen.getByText(/^Segna un oggetto dalla sua finestra/)).toBeDefined()
    expect(screen.queryByRole("button", { name: "Segna come lette" })).toBeNull()
    pulisci()
    await apri({ [TUTTO]: { stato: 200, corpo: { ...LETTI, news: [] } } })
    expect(await screen.findByText(/^Nessuna novit. dagli enti\.$/)).toBeDefined()
  })
})

describe("i segni sull'oggetto", () => {
  const PAROLE = `PUT ${REGISTRO}/objects/7/words`
  const SALVATO = { stato: 200, corpo: { object: NEO, measures: [], curves: [] } }

  it("si accendono e si spengono, uno dopo l'altro, senza perdere gli appunti", async () => {
    await apri({ [PAROLE]: SALVATO }, "?scheda=oggetti&oggetto=7")
    const note = await screen.findByRole("textbox", { name: "Note" })
    fireEvent.change(note, { target: { value: "veloce" } })
    const segno = (name: string) => screen.getByRole("switch", { name })
    expect(segno("Da osservare").getAttribute("aria-checked")).toBe("true")
    fireEvent.click(segno("Da osservare"))
    fireEvent.click(segno("Fuori dalle statistiche"))
    expect(segno("Fuori dalle statistiche").getAttribute("aria-checked")).toBe("true")
    const uno = { ...NEO.marks, watched: false }
    await waitFor(() =>
      expect(scritture().map((s) => s.corpo)).toEqual([
        { note: "veloce", own_names: "", marks: uno },
        { note: "veloce", own_names: "", marks: { ...uno, uncounted: true } },
      ]),
    )
  })

  it("un segno acceso e spento in fretta resta spento", async () => {
    let arriva = () => {}
    const attesa = new Promise<void>((ok) => (arriva = ok))
    await apri({ [PAROLE]: { ...SALVATO, attesa } }, "?scheda=oggetti&oggetto=7")
    const fuori = await screen.findByRole("switch", { name: "Fuori dalle statistiche" })
    fireEvent.click(fuori)
    fireEvent.click(fuori)
    fireEvent.keyDown(document, { key: "Escape" })
    arriva()
    await waitFor(() =>
      expect(scritture().map((s) => (s.corpo as Parole).marks.uncounted)).toEqual([true, false]),
    )
  })

  it("un archiviato esce dall'elenco finche' non si chiede", async () => {
    const via = { ...COMETA, marks: { ...NESSUNO, archived: true } }
    await apri({}, "?scheda=oggetti", [NEO, via])
    expect(await screen.findByRole("link", { name: "2026 XA912" })).toBeDefined()
    expect(screen.queryByRole("link", { name: "C/2026 X99" })).toBeNull()
    expect(screen.getByRole("button", { name: /^Tutti/ }).textContent).toContain("1")
    fireEvent.click(screen.getByRole("switch", { name: "Mostra gli archiviati" }))
    expect(screen.getByRole("link", { name: "C/2026 X99" })).toBeDefined()
    expect(screen.getByRole("button", { name: /^Tutti/ }).textContent).toContain("2")
  })

  it("togliere i criteri non fa vedere gli archiviati", async () => {
    const via = { ...COMETA, marks: { ...NESSUNO, archived: true } }
    await apri({}, "?scheda=oggetti", [NEO, via])
    fireEvent.change(await screen.findByRole("searchbox"), { target: { value: "zzz" } })
    fireEvent.click(await screen.findByRole("button", { name: "Togli i criteri" }))
    expect(screen.getByRole("link", { name: "2026 XA912" })).toBeDefined()
    expect(screen.queryByRole("link", { name: "C/2026 X99" })).toBeNull()
  })

  it("nessun archiviato, nessun interruttore; tutti archiviati, si trovano ancora", async () => {
    await apri({}, "?scheda=oggetti")
    await screen.findByRole("link", { name: "2026 XA912" })
    expect(screen.queryByRole("switch", { name: "Mostra gli archiviati" })).toBeNull()
    pulisci()
    await apri({}, "?scheda=oggetti", [{ ...NEO, marks: { ...NESSUNO, archived: true } }])
    fireEvent.click(await screen.findByRole("button", { name: "Togli i criteri" }))
    expect(screen.getByRole("link", { name: "2026 XA912" })).toBeDefined()
  })
})
