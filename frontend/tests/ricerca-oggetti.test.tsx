// @vitest-environment jsdom
/**
 * La **Ricerca**, scheda Oggetti (tavola `Ricerca` del 24/12, contratto `ricerca-registro.md`, passo
 * 44.6.1.3): l'elenco, la finestra di un oggetto, l'importazione, due oggetti che sono uno.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, describe, expect, it, vi } from "vitest"

import type { Curva, Misura, OggettoMisurato } from "../src/api/registro"
import {
  collegamenti,
  datiDellOggetto,
  filtrati,
  inCsv,
  magnitudini,
  NESSUN_CRITERIO,
  ordinati,
  rigaDellOggetto,
} from "../src/RicercaOggettiDati"
import { type Voce, adesso, cambia, disegna, letto, pulisci, scritture, violazioni } from "./banco"
import { PIANO, rispondiPiano } from "./piano-banco"

afterEach(pulisci)

const REGISTRO = "/api/v1/research/register"

const NEO: OggettoMisurato = {
  id: 1,
  kind: "asteroid",
  name: "2026 XA912",
  names: ["AL0012"],
  note: "veloce",
  own_names: "il mio NEO",
  marks: { watched: false, priority: false, archived: false, uncounted: false },
  measures: 12,
  state: "confirmed",
  states: { provisional: 0, confirmed: 11, rejected: 1 },
  nights: 3,
  first_night: "2026-12-04",
  last_night: "2026-12-08",
  mag_min: 18.2,
  mag_max: 18.6,
  band: "G",
}
const STELLA: OggettoMisurato = {
  ...NEO,
  id: 2,
  kind: "star",
  name: "AR LAC",
  names: [],
  note: "",
  own_names: "",
  measures: 1,
  state: "provisional",
  states: { provisional: 1, confirmed: 0, rejected: 0 },
  nights: 1,
  first_night: "2026-12-21",
  last_night: "2026-12-21",
  mag_min: 6.124,
  mag_max: 6.124,
  band: "V",
}
const MUTO: OggettoMisurato = {
  ...STELLA,
  id: 3,
  kind: "comet",
  name: "C/2026 X99",
  state: "rejected",
  first_night: null,
  last_night: null,
  mag_min: null,
  mag_max: null,
  band: null,
}
const MISURA: Misura = {
  id: 10,
  station: "X99",
  at_utc: "2026-12-05T01:12:00.000Z",
  night: "2026-12-04",
  heliocentric: false,
  state: "confirmed",
  published_in: "MPEC 2026-X908",
  said: null,
  ra_deg: 47,
  dec_deg: 19,
  mag: 18.2,
  mag_err: 0.1,
  fainter: false,
  band: "G",
}
const MISURE: Misura[] = [
  MISURA,
  { ...MISURA, id: 11, at_utc: "2026-12-05T03:30:00.000Z", mag: 18.6, fainter: true },
  {
    ...MISURA,
    id: 12,
    at_utc: "2026-12-08T22:00:00.000Z",
    night: "2026-12-08",
    band: "V",
    mag: 17,
  },
  { ...MISURA, id: 13, state: "rejected", published_in: null, said: "was rejected.", mag: null },
]
const punto = (id: number, x: number, y: number, fainter = false) => {
  const m = MISURE.find((r) => r.id === id) ?? MISURA
  return { id, at_utc: m.at_utc, night: m.night, mag: m.mag ?? 0, fainter, x, y }
}
const CURVE: Curva[] = [
  {
    band: "G",
    brightest: 18.2,
    faintest: 18.6,
    top: 18.2,
    bottom: 18.6,
    points: [punto(10, 0, 0), punto(11, 1, 1, true)],
  },
  {
    band: "V",
    brightest: 17,
    faintest: 17,
    top: 16.9,
    bottom: 17.1,
    points: [punto(12, 0.5, 0.5)],
  },
]
const STAZIONI = [
  { code: "X99", site: "Casa", measures: 12 },
  { code: "XYZ", site: null, measures: 1 },
]

const ELENCO = { objects: [NEO, STELLA, MUTO], stations: STAZIONI }

async function apri(porte: Record<string, Voce> = {}, indirizzo = "/ricerca?scheda=oggetti") {
  const elenco = `GET ${REGISTRO}/objects`
  const { [elenco]: suo, ...altre } = porte
  window.history.pushState({}, "", indirizzo)
  rispondiPiano(PIANO, {
    ...altre,
    [`GET ${REGISTRO}/objects/1`]: {
      stato: 200,
      corpo: { object: NEO, measures: MISURE, curves: CURVE },
    },
    [`GET ${REGISTRO}/objects/2`]: {
      stato: 200,
      corpo: { object: STELLA, measures: [], curves: [] },
    },
    ...(altre[`GET ${REGISTRO}/files`]
      ? {}
      : { [`GET ${REGISTRO}/files`]: { stato: 200, corpo: [] } }),
    // the bench takes the first address that fits: the shortest goes last
    [elenco]: suo ?? { stato: 200, corpo: ELENCO },
  })
  return disegna()
}

const scrivi = (campo: HTMLElement, value: string) => fireEvent.change(campo, { target: { value } })

const senza = (voci: Record<string, Voce>, tolta: string) =>
  Object.fromEntries(Object.entries(voci).filter(([k]) => k !== tolta))

const nomi = () =>
  within(screen.getByRole("table"))
    .getAllByRole("link", { name: /XA912|LAC|X99/ })
    .map((a) => a.textContent)

describe("la Ricerca, Oggetti", () => {
  it("elenca chi si e' misurato, con notti, magnitudine e stato", async () => {
    const { container } = await apri()
    const riga = (await screen.findByRole("link", { name: "2026 XA912" })).closest("tr")
    expect([...(riga?.cells ?? [])].map((c) => c.textContent)).toEqual([
      "2026 XA912",
      "asteroide",
      "12",
      "4 dic 2026",
      "8 dic 2026",
      "18,2–18,6 G",
      "",
      "✓ confermata",
    ])
    expect(nomi()).toEqual(["AR LAC", "2026 XA912", "C/2026 X99"]) // l'ultima notte in cima
    expect(await violazioni(container)).toEqual([])
  })

  it("si cerca, si filtra e si ordina", async () => {
    await apri()
    const cerca = await screen.findByRole("searchbox", { name: "Cerca un oggetto" })
    scrivi(cerca, "mio neo")
    expect(nomi()).toEqual(["2026 XA912"])
    expect(screen.getByText("oggetto")).toBeDefined()
    scrivi(cerca, "nessuno")
    fireEvent.click(await screen.findByRole("button", { name: "Togli i criteri" }))
    fireEvent.click(screen.getByRole("button", { name: /^Stelle/ }))
    expect(nomi()).toEqual(["AR LAC"])
    fireEvent.click(screen.getByRole("button", { name: /^Tutti/ }))
    fireEvent.click(screen.getByRole("button", { name: /^Rifiutate/ }))
    expect(nomi()).toEqual(["C/2026 X99"])
    fireEvent.click(screen.getByRole("button", { name: /^Ogni stato/ }))
    fireEvent.click(screen.getByRole("link", { name: "Oggetto" }))
    expect(nomi()).toEqual(["2026 XA912", "AR LAC", "C/2026 X99"])
    expect(screen.getByRole("columnheader", { name: /Oggetto/ }).getAttribute("aria-sort")).toBe(
      "ascending",
    )
    fireEvent.click(screen.getByRole("link", { name: /Oggetto/ }))
    expect(nomi()).toEqual(["C/2026 X99", "AR LAC", "2026 XA912"])
  })

  it("un'altra stazione, anche gia' letta, torna alla prima pagina", async () => {
    const tanti = Array.from({ length: 45 }, (_, i) => ({ ...NEO, id: i + 1, name: `X99 ${i}` }))
    await apri({
      [`GET ${REGISTRO}/objects`]: { stato: 200, corpo: { objects: tanti, stations: STAZIONI } },
    })
    const scegli = async (value: string) =>
      fireEvent.change(await screen.findByRole("combobox", { name: "Stazione" }), {
        target: { value },
      })
    await scegli("X99")
    await waitFor(() => expect(window.location.search).toContain("X99"))
    await screen.findByText("1–20 di 45")
    fireEvent.click(screen.getByRole("button", { name: "Avanti ›" }))
    expect(screen.getByText("21–40 di 45")).toBeDefined()
    await scegli("")
    expect(await screen.findByText("1–20 di 45")).toBeDefined()
  })

  it("venti righe per pagina; un altro ordine o una ricerca tornano alla prima", async () => {
    const tanti = Array.from({ length: 45 }, (_, i) => ({ ...NEO, id: i + 1, name: `X99 ${i}` }))
    await apri({
      [`GET ${REGISTRO}/objects`]: { stato: 200, corpo: { objects: tanti, stations: STAZIONI } },
    })
    const avanti = () => fireEvent.click(screen.getByRole("button", { name: "Avanti \u203a" }))
    await screen.findByText("1\u201320 di 45")
    expect(nomi()).toHaveLength(20)
    avanti()
    avanti()
    expect(nomi()).toHaveLength(5)
    fireEvent.click(screen.getByRole("link", { name: "Oggetto" }))
    expect(screen.getByText("1\u201320 di 45")).toBeDefined()
    avanti()
    fireEvent.change(screen.getByRole("searchbox"), { target: { value: "X99 4" } })
    expect(nomi()).toHaveLength(6)
    expect(screen.queryByRole("button", { name: "Avanti \u203a" })).toBeNull()
    fireEvent.change(screen.getByRole("searchbox"), { target: { value: "" } })
    expect(screen.getByText("1\u201320 di 45")).toBeDefined()
  })

  it("la stazione sta nell'indirizzo, e le linguette portano a Stanotte", async () => {
    await apri()
    const stazioni = await screen.findByRole("combobox", { name: "Stazione" })
    expect(
      within(stazioni)
        .getAllByRole("option")
        .map((o) => o.textContent),
    ).toEqual(["Tutte le stazioni", "X99 · Casa", "XYZ"])
    scrivi(stazioni, "XYZ")
    await waitFor(() => expect(window.location.search).toContain("stazione=XYZ"))
    fireEvent.click(await screen.findByText("Stanotte", { selector: ".al-scelta__voce" }))
    await waitFor(() => expect(window.location.search).toBe("?stazione=XYZ"))
    fireEvent.click(screen.getByText("Oggetti", { selector: ".al-scelta__voce" }))
    expect(await screen.findByRole("link", { name: "2026 XA912" })).toBeDefined()
  })

  it("vuoto, invita a importare; se non si legge, a riprovare", async () => {
    await apri({
      [`GET ${REGISTRO}/objects`]: { stato: 200, corpo: { objects: [], stations: [] } },
    })
    expect(await screen.findByText("Nessun oggetto di ricerca, ancora.")).toBeDefined()
    fireEvent.click(screen.getByRole("button", { name: "Importa" }))
    expect(await screen.findByRole("dialog", { name: "Importa misure" })).toBeDefined()
    pulisci()
    await apri({ [`GET ${REGISTRO}/objects`]: { stato: 500, corpo: {} } })
    expect(
      await screen.findByText("Il registro non si legge.", {}, { timeout: 9000 }),
    ).toBeDefined()
  }, 15000)

  it("esporta in CSV gli oggetti che si vedono", async () => {
    const creato = vi.fn((_: Blob) => "blob:x")
    vi.stubGlobal("URL", Object.assign(URL, { createObjectURL: creato, revokeObjectURL: vi.fn() }))
    await apri()
    scrivi(await screen.findByRole("searchbox"), "lac")
    fireEvent.click(screen.getByRole("button", { name: "Esporta in CSV" }))
    expect(creato).toHaveBeenCalledTimes(1)
  })
})

describe("la finestra di un oggetto", () => {
  it("dice le misure, la curva un filtro alla volta, i dati e i collegamenti", async () => {
    await apri()
    fireEvent.click(await screen.findByRole("link", { name: "2026 XA912" }))
    const f = within(await screen.findByRole("dialog", { name: "2026 XA912" }))
    expect(await f.findByText("12 misure in 3 notti, dal 4 dic 2026 all'8 dic 2026")).toBeDefined()
    expect(window.location.search).toContain("oggetto=1")
    fireEvent.click(f.getByRole("tab", { name: "Curva di luce" }))
    // il filtro dell'ultima misura, i due punti di una notte con le ore sotto
    expect(f.getByRole("img", { name: "Magnitudine G, 2 misure: da 18,2 a 18,6" })).toBeDefined()
    expect(f.getByText("4 dic 2026, 01:12 UT: 18,2")).toBeDefined()
    expect(f.getByText(/03:30 UT: non vista, più debole di 18,6$/)).toBeDefined()
    expect([
      f.getByText("01:12 UT"),
      f.getByText("03:30 UT"),
      f.getByText("non vista"),
    ]).toHaveLength(3)
    const cerchi = [...f.getByRole("img").querySelectorAll("circle")]
    expect(cerchi.map((c) => [c.getAttribute("cx"), c.getAttribute("cy")])).toEqual([
      ["58.0", "24.0"],
      ["606.0", "300.0"],
    ])
    fireEvent.click(f.getByRole("button", { name: "V" }))
    expect(f.getByRole("img", { name: "Magnitudine V, 1 misura: da 17 a 17" })).toBeDefined()
    expect(f.getByText("8 dic 2026, 22:00 UT")).toBeDefined()
    expect(f.getByText("MPEC 2026-X908")).toBeDefined()
    expect(f.getByRole("link", { name: /^MPC/ }).getAttribute("href")).toContain("2026%20XA912")
    fireEvent.click(f.getByRole("link", { name: "Chiudi" }))
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull())
  })

  it("senza magnitudini lo dice; un oggetto che non c'e' piu' anche", async () => {
    await apri({}, "/ricerca?scheda=oggetti&oggetto=2")
    expect(
      await screen.findByText("Nessuna magnitudine nelle misure di questo oggetto."),
    ).toBeDefined()
    pulisci()
    await apri(
      {
        [`GET ${REGISTRO}/objects/9`]: {
          stato: 404,
          corpo: { detail: { code: "object_not_found" } },
        },
      },
      "/ricerca?scheda=oggetti&oggetto=9",
    )
    expect(await screen.findByText(/^Questo oggetto non c.è più\.$/)).toBeDefined()
  })

  it("gli appunti si salvano uscendo dal campo, solo se cambiano", async () => {
    await apri(
      {
        [`PUT ${REGISTRO}/objects/1/words`]: {
          stato: 200,
          corpo: { object: NEO, measures: [], curves: [] },
        },
      },
      "/ricerca?scheda=oggetti&oggetto=1",
    )
    const note = await screen.findByRole("textbox", { name: "Note" })
    fireEvent.blur(note)
    expect(scritture()).toEqual([])
    scrivi(note, "lento")
    fireEvent.blur(note)
    await waitFor(() =>
      expect(scritture().map((s) => s.corpo)).toEqual([
        { note: "lento", own_names: "il mio NEO", marks: NEO.marks },
      ]),
    )
  })

  it("due oggetti si uniscono dopo aver detto cosa succede, e si apre quello che resta", async () => {
    await apri(
      {
        [`POST ${REGISTRO}/objects/1/join`]: {
          stato: 200,
          corpo: { object: { ...MUTO, id: 3 }, measures: [], curves: [] },
        },
        [`GET ${REGISTRO}/objects/3`]: {
          stato: 200,
          corpo: { object: MUTO, measures: [], curves: [] },
        },
      },
      "/ricerca?scheda=oggetti&oggetto=1",
    )
    const altro = await screen.findByRole("combobox", { name: /^Scegli l.altro oggetto$/ })
    // una stella non e' un asteroide
    expect(within(altro).queryByRole("option", { name: "AR LAC" })).toBeNull()
    scrivi(altro, "3")
    expect(
      screen.getByText(
        "Le misure di 2026 XA912 e C/2026 X99 diventano di un oggetto solo, che tiene tutti e due i nomi. Non si torna indietro.",
      ),
    ).toBeDefined()
    expect(scritture()).toEqual([])
    fireEvent.click(screen.getByRole("button", { name: "Sì, unisci" }))
    expect(await screen.findByRole("dialog", { name: "C/2026 X99" })).toBeDefined()
    expect(scritture().map((s) => s.corpo)).toEqual([{ other_id: 3 }])
  })
})

describe("gli appunti non si perdono", () => {
  const PAROLE = `PUT ${REGISTRO}/objects/1/words`
  const SALVATO = { stato: 200, corpo: { object: NEO, measures: [], curves: [] } }
  const aperto = "/ricerca?scheda=oggetti&oggetto=1"

  it("chiudendo con Esc, cio' che si e' scritto si salva una volta", async () => {
    await apri({ [PAROLE]: SALVATO }, aperto)
    const note = await screen.findByRole("textbox", { name: "Note" })
    scrivi(note, "appena scritta")
    fireEvent.keyDown(note, { key: "Escape" })
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull())
    await waitFor(() =>
      expect(scritture().map((s) => s.corpo)).toEqual([
        { note: "appena scritta", own_names: "il mio NEO", marks: NEO.marks },
      ]),
    )
  })

  it("dopo un'unione i campi dicono anche le parole dell'altro, su due righe", async () => {
    const unito = { ...NEO, note: "veloce\nnota di C", own_names: "il mio NEO, C" }
    await apri(
      {
        [PAROLE]: SALVATO,
        [`POST ${REGISTRO}/objects/1/join`]: {
          stato: 200,
          corpo: { object: unito, measures: [], curves: [] },
        },
      },
      aperto,
    )
    scrivi(await screen.findByRole("combobox", { name: /^Scegli l.altro oggetto$/ }), "3")
    cambia({
      [`GET ${REGISTRO}/objects/1`]: {
        stato: 200,
        corpo: { object: unito, measures: [], curves: [] },
      },
      ...senza(adesso(), `GET ${REGISTRO}/objects/1`),
    })
    fireEvent.click(screen.getByRole("button", { name: "Sì, unisci" }))
    const note = screen.getByRole<HTMLTextAreaElement>("textbox", { name: "Note" })
    await waitFor(() => expect(note.value).toBe("veloce\nnota di C"))
    fireEvent.blur(note)
    expect(scritture().map((s) => s.metodo)).toEqual(["POST"])
  })

  it("salvato, il campo segue di nuovo il registro", async () => {
    await apri({ [PAROLE]: SALVATO }, aperto)
    const note = await screen.findByRole<HTMLTextAreaElement>("textbox", { name: "Note" })
    scrivi(note, "nuova")
    fireEvent.blur(note)
    await waitFor(() => expect(note.value).toBe("veloce")) // the bench answers the old one
  })

  it("non salvati, lo dice e si riprova", async () => {
    await apri({ [PAROLE]: { stato: 500, corpo: {} } }, aperto)
    const note = await screen.findByRole("textbox", { name: "Note" })
    scrivi(note, "nuova")
    fireEvent.blur(note)
    expect(await screen.findByText("Appunti non salvati: riprova.")).toBeDefined()
    fireEvent.blur(note)
    await waitFor(() => expect(scritture()).toHaveLength(2))
  })
})

describe("cio' che non c'e' piu'", () => {
  it("unito a un altro, si apre quello che resta anche se l'elenco tarda", async () => {
    let arriva = () => {}
    const attesa = new Promise<void>((ok) => (arriva = ok))
    await apri(
      {
        [`POST ${REGISTRO}/objects/1/join`]: {
          stato: 200,
          corpo: { object: MUTO, measures: [], curves: [] },
        },
        [`GET ${REGISTRO}/objects/3`]: {
          stato: 200,
          corpo: { object: MUTO, measures: [], curves: [] },
        },
      },
      "/ricerca?scheda=oggetti&oggetto=1",
    )
    scrivi(await screen.findByRole("combobox", { name: /^Scegli l.altro oggetto$/ }), "3")
    const ora = senza(senza(adesso(), `GET ${REGISTRO}/objects/1`), `GET ${REGISTRO}/objects`)
    cambia({
      ...ora,
      [`GET ${REGISTRO}/objects/1`]: {
        stato: 404,
        corpo: { detail: { code: "object_not_found" } },
      },
      [`GET ${REGISTRO}/objects`]: { stato: 200, corpo: ELENCO, attesa },
    })
    fireEvent.click(screen.getByRole("button", { name: "Sì, unisci" }))
    expect(await screen.findByRole("dialog", { name: "C/2026 X99" })).toBeDefined()
    expect(window.location.search).toContain("oggetto=3")
    arriva()
  })

  it("una stazione senza piu' misure lascia l'indirizzo", async () => {
    await apri({}, "/ricerca?scheda=oggetti&stazione=Q55")
    expect(await screen.findByRole("link", { name: "2026 XA912" })).toBeDefined()
    expect(window.location.search).toBe("?scheda=oggetti")
  })

  it("rimessa la stazione, si sceglie al primo colpo", async () => {
    const elenco = `GET ${REGISTRO}/objects`
    const senzaX99 = { objects: [STELLA], stations: STAZIONI.slice(1) }
    await apri(
      {
        [elenco]: { stato: 200, corpo: senzaX99 },
        [`POST ${REGISTRO}/files`]: {
          stato: 200,
          corpo: { file_id: 1, format: "mpc80", new: 1, known: 0, unread: 0, unread_lines: [] },
        },
      },
      "/ricerca?scheda=oggetti&stazione=X99",
    )
    fireEvent.click(await screen.findByRole("button", { name: "Importa" }))
    cambia({ ...senza(adesso(), elenco), [elenco]: { stato: 200, corpo: ELENCO } })
    fireEvent.change(screen.getByLabelText("Scegli i file"), {
      target: { files: [new File(["riga"], "x99.txt")] },
    })
    scrivi(await screen.findByRole("combobox", { name: "Stazione" }), "X99")
    expect(await screen.findByRole("link", { name: "2026 XA912" })).toBeDefined()
    expect(window.location.search).toContain("stazione=X99")
  })
})

describe("l'importazione", () => {
  const FILE = {
    id: 4,
    name: "vecchio.psv",
    format: "ades_psv",
    imported_at: "2026-12-10T10:00:00Z",
    measures: 5,
    unread: 0,
  }

  async function importa(porte: Record<string, Voce>) {
    await apri(porte)
    fireEvent.click(await screen.findByRole("button", { name: "Importa" }))
    return within(await screen.findByRole("dialog", { name: "Importa misure" }))
  }
  const scegli = (f: ReturnType<typeof within>) =>
    fireEvent.change(f.getByLabelText("Scegli i file"), {
      target: { files: [new File(["riga"], "nuovo.psv")] },
    })

  it("dice com'e' andata, con le righe che non si leggono", async () => {
    const f = await importa({
      [`POST ${REGISTRO}/files`]: {
        stato: 200,
        corpo: {
          file_id: 5,
          format: "ades_psv",
          new: 1,
          known: 2,
          unread: 1,
          unread_lines: ["riga | storta"],
        },
      },
    })
    scegli(f)
    expect(await f.findByText("1 misura nuova")).toBeDefined()
    expect(f.getByText("2 già nel registro")).toBeDefined()
    expect(f.getByText("1 riga non letta")).toBeDefined()
    expect(f.getByText("riga | storta")).toBeDefined()
    expect(scritture().map((s) => s.corpo)).toEqual([{ name: "nuovo.psv", text: "riga" }])
  })

  it("un file che non e' di misure lo dice, uno non arrivato anche", async () => {
    const f = await importa({
      [`POST ${REGISTRO}/files`]: { stato: 422, corpo: { detail: { code: "not_measures" } } },
    })
    scegli(f)
    expect(await f.findByText("nessuna misura leggibile")).toBeDefined()
    pulisci()
    const g = await importa({ [`POST ${REGISTRO}/files`]: { stato: 500, corpo: {} } })
    scegli(g)
    expect(await g.findByText("I file non sono arrivati ad AstroLog: riprova.")).toBeDefined()
  })

  it("un file si toglie dopo averlo chiesto", async () => {
    const f = await importa({
      [`GET ${REGISTRO}/files`]: { stato: 200, corpo: [FILE] },
      [`DELETE ${REGISTRO}/files/4`]: { stato: 204, corpo: null },
    })
    fireEvent.click(await f.findByRole("button", { name: "Togli vecchio.psv" }))
    expect(f.getByText("Togli vecchio.psv e le misure che stanno solo lì?")).toBeDefined()
    fireEvent.click(f.getByRole("button", { name: "Annulla" }))
    expect(scritture()).toEqual([])
    fireEvent.click(f.getByRole("button", { name: "Togli vecchio.psv" }))
    fireEvent.click(f.getByRole("button", { name: "Togli" }))
    await waitFor(() => expect(scritture()).toHaveLength(1))
  })
})

describe("le parole", () => {
  it("una notte, piu' notti, nessuna", () => {
    expect(rigaDellOggetto(STELLA)).toBe("1 misura, la notte del 21 dic 2026")
    expect(rigaDellOggetto(MUTO)).toBe("1 misura")
    expect([magnitudini(STELLA), magnitudini(MUTO)]).toEqual(["6,1 V", null])
    expect(magnitudini({ ...STELLA, band: null })).toBe("6,1")
  })

  it("si cerca per ogni nome, spazi e maiuscole a parte", () => {
    const trova = (testo: string) =>
      filtrati([NEO, STELLA], { ...NESSUN_CRITERIO, testo }).map((o) => o.id)
    expect([trova("2026xa"), trova("al00"), trova("ar lac"), trova("")]).toEqual([
      [1],
      [1],
      [2],
      [1, 2],
    ])
  })

  it("chi non ha il dato resta in fondo nei due versi", () => {
    const per = (giu: boolean) =>
      ordinati([MUTO, NEO, STELLA], { colonna: "mag", giu }).map((o) => o.id)
    expect([per(false), per(true)]).toEqual([
      [2, 1, 3],
      [1, 2, 3],
    ])
  })

  it("i dati che ci sono, e perche' una misura e' stata rifiutata", () => {
    expect(
      datiDellOggetto({ object: NEO, measures: MISURE, curves: CURVE }).map((d) => d.v),
    ).toEqual([
      "AL0012",
      "18,2–18,6 G",
      "11 confermate, 1 rifiutata",
      "MPEC 2026-X908",
      "was rejected.",
    ])
  })

  it("il CSV tiene virgole e virgolette", async () => {
    const righe = (await letto(inCsv([{ ...NEO, note: 'detto "vero", 3' }]))).split("\r\n")
    expect(righe[1]).toBe(
      '2026 XA912,"AL0012; il mio NEO",asteroid,12,2026-12-04,2026-12-08,18.2,18.6,G,confirmed,"detto ""vero"", 3"',
    )
    expect(righe[0]?.split(",")).toHaveLength(11)
  })

  it("nel CSV una parola non diventa una formula, un numero resta un numero", async () => {
    const o = {
      ...STELLA,
      name: "=1+1",
      names: ["X;=2+2", "@A", 'Y;"=3'],
      own_names: "-x",
      band: "+V",
      note: "a-b - c\n\n =SUM(A1)",
      mag_min: -1.4,
    }
    expect((await letto(inCsv([o]))).slice(1).split("\r\n")[1]).toBe(
      "'=1+1,\"X;'=2+2; '@A; Y;\"\"'=3; '-x\",star,1,2026-12-21,2026-12-21,-1.4,6.124,'+V,provisional,\"a-b - c\n\n '=SUM(A1)\"",
    )
  })

  it("una stella al VSX, un numerato senza parentesi", () => {
    expect(collegamenti(STELLA).map((c) => c.href)).toEqual([
      "https://vsx.aavso.org/index.php?view=results.get&ident=AR%20LAC",
    ])
    expect(collegamenti({ ...NEO, name: "(3202)" }).every((c) => c.href.endsWith("=3202"))).toBe(
      true,
    )
  })
})
