// @vitest-environment jsdom
/**
 * La **Ricerca**, il report di un periodo (tavola `Ricerca` del 24/12, contratto `ricerca-registro.md`,
 * passo 44.6.1.8): i periodi, l'anteprima coi colori dell'utente, il modello, la copia per la carta.
 */
import { QueryClient, QueryClientProvider } from "@tanstack/react-query"
import { act, fireEvent, renderHook, screen, waitFor, within } from "@testing-library/react"
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"

import type {
  Modello,
  Pagine,
  Protagonista,
  QualitaDeiPosti,
  Report,
  Statistiche,
} from "../src/api/registro"
import {
  daSapere,
  modelloLetto,
  nomeDellaBarra,
  precisioneDetta,
  righeDelleStazioni,
  storiaDi,
} from "../src/RicercaReportDati"
import { colNuovo, useModelloVivo } from "../src/RicercaReportModello"
import { type Voce, chiamate, disegna, pulisci, scritture, violazioni } from "./banco"
import { PIANO, rispondiPiano } from "./piano-banco"

const REPORT = "/api/v1/research/report"
const REGISTRO = "/api/v1/research/register"
const APERTO = "?scheda=statistiche&dal=2026-12-01&al=2026-12-31"

const VUOTE: Statistiche = {
  years: [2026],
  year: 2026,
  months: [],
  measures: 0,
  measures_before: 0,
  measures_same_period: 0,
  change: 0,
  kinds: [],
  quality: [],
}
const QUALITA: QualitaDeiPosti = {
  count: 12,
  rms: 0.27,
  ra: 0,
  dec: 0,
  clock_s: -1.4,
  clock_unsure_s: 0.4,
  clock_off: true,
  others: 0,
  grade: "good",
}
const conti = (measures: number, provisional = 0) => ({
  nights: 1,
  objects: 1,
  measures,
  confirmed: measures - provisional,
  provisional,
  rejected: 0,
})
const punto = (id: number, x: number, mag: number) => ({
  id,
  at_utc: `2026-12-09T2${id}:00:00.000Z`,
  night: "2026-12-09",
  mag,
  fainter: false,
  x,
  y: x,
})
const STELLA: Protagonista = {
  id: 2,
  name: "SS CYG",
  kind: "star",
  why: "measures",
  nights: 1,
  measures: 4,
  first: "2026-12-09",
  last: "2026-12-09",
  confirmed: 0,
  provisional: 4,
  rejected: 0,
  circulars: [],
  quality: null,
  orbit: null,
  curves: [
    {
      band: "V",
      brightest: 8.1,
      faintest: 8.4,
      top: 8,
      bottom: 8.5,
      points: [punto(1, 0, 8.1), punto(2, 1, 8.4)],
    },
  ],
}
const NEO: Protagonista = {
  ...STELLA,
  id: 1,
  name: "2026 XA912",
  kind: "asteroid",
  why: "circular",
  nights: 3,
  measures: 12,
  last: "2026-12-11",
  confirmed: 12,
  provisional: 0,
  circulars: ["MPEC 2026-X908"],
  quality: QUALITA,
  curves: [],
  orbit: {
    read_at: "2026-12-25T12:00:00Z",
    at: "2026-12-11T12:00:00Z",
    view: {
      half_au: 2,
      body: { key: "body", x: 0.5, y: 0.5, named: true, closed: true, path: [[0.5, 0.5]] },
      planets: [],
      sun_au: 1.1,
      earth_au: 0.152,
      sky_arcsec_min: 3,
    },
    orbit_class: "APO",
    hazardous: false,
    perihelion_au: 0.9,
    perihelion_at: null,
    period_y: 2,
    incl_deg: 3,
    e: 0.4,
    moid_au: null,
    h: 24,
    diameter_km: null,
    likely_from_km: 0.042,
    likely_to_km: 0.094,
  },
}
const PAGINE: Pagine = {
  activity: {
    bars: [
      {
        year: 2026,
        month: 12,
        day: null,
        count: 16,
        before: 8,
        share: 1,
        share_before: 0.5,
        top: 1,
        x: 0,
        width: 1,
      },
    ],
    calendars: [
      {
        year: 2026,
        nights: [
          { night: "2026-12-01", column: 48, row: 1, count: 0, level: 0 },
          { night: "2026-12-02", column: 48, row: 2, count: 16, level: 4 },
        ],
      },
    ],
    kinds: [{ kind: "asteroid", objects: 1, measures: 12, share: 1 }],
  },
  stars: [NEO, STELLA],
  precision: {
    dots: [{ id: 1, x: 0.2, y: 0.1, far: false }],
    shown_arcsec: 1.6,
    summary: QUALITA,
    bands: [
      {
        factor: "altitude",
        bands: [
          { low: 25, high: 40, night: null, count: 8, rms: 0.4, share: 1 },
          { low: 41, high: 70, night: null, count: 8, rms: 0.2, share: 0.5 },
        ],
        best: null,
        worst: null,
      },
    ],
  },
  standing: {
    year: 2026,
    updated_at: "2026-12-25T05:23:23Z",
    country: [{ place: 1, code: "X99", name: "La nostra", mpecs: 3, mine: true, after_gap: false }],
    world: [{ place: 9, code: "X99", name: "La nostra", mpecs: 3, mine: true, after_gap: false }],
  },
}
const LETTO: Report = {
  pages: PAGINE,
  first: "2026-12-01",
  last: "2026-12-31",
  total: conti(16, 3),
  stations: [
    { code: "X99", site: "Casa", counts: conti(12), quality: QUALITA },
    { code: "Y88", site: null, counts: conti(4, 3), quality: null },
  ],
  objects: [
    { name: "2026 XA912", kind: "asteroid", nights: 3, measures: 12, state: "confirmed" },
    { name: "SS CYG", kind: "star", nights: 1, measures: 4, state: "provisional" },
  ],
  circulars: ["MPEC 2026-X908", "MPEC 2026-Y914"],
}
const MODELLO: Modello = {
  title: "",
  heading: "#1e3a6e",
  accent: "#f2a93b",
  letters: "outfit",
  logo: null,
  hidden: [],
}

beforeEach(() => {
  URL.createObjectURL = vi.fn(() => "blob:logo")
  URL.revokeObjectURL = vi.fn()
})
afterEach(() => {
  vi.restoreAllMocks()
  pulisci()
})

async function apri(dove = APERTO, porte: Record<string, Voce> = {}) {
  window.history.pushState({}, "", `/ricerca${dove}`)
  rispondiPiano(PIANO, {
    ...porte,
    [`GET ${REPORT}/periods`]: {
      stato: 200,
      corpo: [
        { name: "last_month", first: "2026-11-01", last: "2026-11-30" },
        { name: "this_year", first: "2026-01-01", last: "2026-12-26" },
      ],
    },
    [`GET ${REPORT}/issue`]: porte.numero ?? { stato: 200, corpo: { words: "", stars: [] } },
    [`GET ${REPORT}/months`]: {
      stato: 200,
      corpo: [
        { month: "2026-12", first: "2026-12-01", last: "2026-12-31", measures: 9 },
        { month: "2026-02", first: "2026-02-01", last: "2026-02-28", measures: 1 },
      ],
    },
    [`GET ${REPORT}/template`]: porte.modello ?? { stato: 200, corpo: MODELLO },
    // the bench takes the first address that fits: the shortest goes last
    [`GET ${REPORT}`]: porte.report ?? { stato: 200, corpo: LETTO },
    [`GET ${REGISTRO}/statistics`]: { stato: 200, corpo: VUOTE },
    [`GET ${REGISTRO}/standing`]: {
      stato: 200,
      corpo: { year: 2026, updated_at: null, country: [], world: [] },
    },
    [`GET ${REGISTRO}/objects`]: {
      stato: 200,
      corpo: {
        objects: [{ id: 1, name: "x" }],
        stations: [{ code: "X99", site: "Casa", measures: 3 }],
      },
    },
  })
  return disegna()
}

const finestra = async () =>
  within(await screen.findByRole("dialog", { name: "Report di ricerca" }))

describe("il report, dalla scheda Statistiche", () => {
  it("parte dal mese scorso; un periodo o due date, e si apre", async () => {
    await apri("?scheda=statistiche")
    const carta = within(await screen.findByRole("region", { name: "Report del periodo" }))
    await waitFor(() =>
      expect((carta.getByLabelText("Dal") as HTMLInputElement).value).toBe("2026-11-01"),
    )
    fireEvent.click(carta.getByRole("button", { name: "Quest’anno" }))
    expect((carta.getByLabelText("al") as HTMLInputElement).value).toBe("2026-12-26")
    fireEvent.change(carta.getByLabelText("al"), { target: { value: "2025-12-31" } })
    const tasto = carta.getByRole("button", { name: "Apri il report" })
    expect(tasto.getAttribute("aria-disabled")).toBe("true") // finisce prima di cominciare
    fireEvent.click(tasto)
    expect(screen.queryByRole("dialog")).toBeNull()
    fireEvent.change(carta.getByLabelText("al"), { target: { value: "2026-06-30" } })
    fireEvent.click(tasto)
    await waitFor(() => expect(window.location.search).toContain("dal=2026-01-01&al=2026-06-30"))
    fireEvent.click((await finestra()).getByRole("link", { name: "Chiudi" }))
    await waitFor(() => expect(window.location.search).toBe("?scheda=statistiche"))
  })
})

describe("il report di un mese", () => {
  it("si sceglie fra quelli in cui si e' misurato, l'ultimo in cima", async () => {
    await apri("?scheda=statistiche")
    const carta = within(await screen.findByRole("region", { name: "Report del periodo" }))
    const scelta = await carta.findByLabelText<HTMLSelectElement>("Un mese")
    expect([...scelta.options].map((o) => o.textContent)).toEqual([
      "Un mese",
      "dicembre 2026 · 9 misure",
      "febbraio 2026 · 1 misura",
    ])
    fireEvent.change(scelta, { target: { value: "2026-02" } })
    expect(scelta.value).toBe("2026-02")
    fireEvent.click(carta.getByRole("button", { name: "Apri il report" }))
    await waitFor(() => expect(window.location.search).toContain("dal=2026-02-01&al=2026-02-28"))
  })
})

describe("la finestra del report", () => {
  it("cosa si e' misurato, stazione per stazione, e cosa sapere", async () => {
    const { container } = await apri()
    const f = await finestra()
    const pagina = within(await f.findByRole("region", { name: "Anteprima del report" }))
    const titoli = pagina.getAllByRole("heading", { level: 3 }).map((h) => h.textContent)
    expect(titoli).toEqual([
      "L’attività",
      "I protagonisti",
      "Quanto siamo precisi",
      "Il nostro posto",
      "Le stazioni",
      "Da sapere",
      "Gli oggetti, uno per uno",
    ])
    expect(pagina.getByText("MPEC con le nostre misure").previousSibling?.textContent).toBe("2")
    expect(
      pagina.getByRole("img", { name: "Calendario del 2026: una notte di misure" }),
    ).toBeDefined()
    expect(pagina.getByRole("img", { name: /^Orbita di 2026 XA912/ })).toBeDefined()
    expect(pagina.getByRole("img", { name: /^Magnitudine V, 2 misure/ })).toBeDefined()
    const tabelle = pagina.getAllByRole("table")
    const righe = (x?: HTMLElement) =>
      [...(x?.querySelectorAll("tbody tr") ?? [])].map((r) => r.textContent)
    expect(righe(tabelle[2])).toEqual(["Casa, X99111212000,27″", "Y88114130", "Totale11161330"])
    expect(righe(tabelle[3])).toEqual([
      "2026 XA912asteroide312confermata",
      "SS CYGstella14provvisoria",
    ])
    expect(await violazioni(container)).toEqual([])
  })

  it("una copia sola va sulla carta, e se ne va con la finestra", async () => {
    await apri()
    await (await finestra()).findByRole("region", { name: "Anteprima del report" })
    const carta = document.body.querySelectorAll(":scope > .al-stampa")
    expect(carta).toHaveLength(1)
    expect(carta[0]?.textContent).toContain("2026 XA912")
    fireEvent.keyDown(document, { key: "Escape" })
    await waitFor(() => expect(document.body.querySelector(".al-stampa")).toBeNull())
  })

  it("Salva in PDF apre la stampa, col nome del file nel titolo", async () => {
    await apri()
    const prima = document.title
    const nomi: string[] = []
    window.print = () => nomi.push(document.title)
    fireEvent.click(await (await finestra()).findByRole("button", { name: "Salva in PDF" }))
    expect(nomi[0]).toBe("Report di ricerca 2026-12-01 2026-12-31")
    fireEvent.click((await finestra()).getByRole("button", { name: "Salva in PDF" }))
    window.dispatchEvent(new Event("afterprint"))
    expect(document.title).toBe(prima)
  })

  it("colori, nome e carattere si vedono subito, e si salvano uscendo dal campo", async () => {
    const salvato = { ...MODELLO, title: "Gruppo", heading: "#7a1f3d" }
    const tenuto = { ...MODELLO, title: "Gruppo" }
    await apri(APERTO, { [`PUT ${REPORT}/template`]: { stato: 200, corpo: tenuto } })
    const f = await finestra()
    const nome = await f.findByLabelText("Nome in testa")
    fireEvent.change(nome, { target: { value: "Gruppo" } })
    const titolo = f.getByText("Gruppo")
    expect(scritture()).toEqual([])
    fireEvent.blur(nome)
    fireEvent.change(f.getByLabelText("Titoli"), { target: { value: "#7a1f3d" } })
    expect(titolo.style.getPropertyValue("--colore")).toBe("#7a1f3d")
    fireEvent.blur(f.getByLabelText("Titoli"))
    await waitFor(() => expect(scritture().at(-1)?.corpo).toEqual(salvato))
    fireEvent.change(f.getByLabelText("Carattere"), { target: { value: "serif" } })
    await waitFor(() =>
      expect((scritture().at(-1)?.corpo as Modello | undefined)?.letters).toBe("serif"),
    )
  })

  it("un modello si importa; un file che non lo e' si dice", async () => {
    const altro = { ...MODELLO, title: "Altro gruppo" }
    await apri(APERTO, { [`PUT ${REPORT}/template`]: { stato: 200, corpo: altro } })
    const f = await finestra()
    await f.findByRole("button", { name: "Importa modello" })
    const campo = f.getByLabelText("Importa modello", { selector: "input" })
    const file = (testo: string) => new File([testo], "m.json", { type: "application/json" })
    fireEvent.change(campo, { target: { files: [file("[1,2")] } })
    expect(await f.findByText("Questo file non è un modello di report.")).toBeDefined()
    fireEvent.change(campo, { target: { files: [file(JSON.stringify(altro))] } })
    expect(await f.findByText("Altro gruppo")).toBeDefined()
    expect(f.queryByText("Questo file non è un modello di report.")).toBeNull()
  })

  it("il logo si sceglie, si vede, si toglie; uno rifiutato lo dice", async () => {
    const col = { ...MODELLO, logo: "aVZCT1I=" }
    await apri(APERTO, {
      modello: { stato: 200, corpo: col },
      [`PUT ${REPORT}/template`]: { stato: 422, corpo: {} },
    })
    const f = await finestra()
    await waitFor(() =>
      expect(document.querySelector("img.al-ric__logo")?.getAttribute("src")).toBe("blob:logo"),
    )
    const campo = f.getByLabelText("Cambia logo", { selector: "input" })
    fireEvent.change(campo, { target: { files: [new File(["ciao"], "l.png")] } })
    expect(await f.findByText(/^Il modello non si è salvato/)).toBeDefined()
    expect((scritture().at(-1)?.corpo as Modello | undefined)?.logo).toBe("Y2lhbw==")
    fireEvent.click(f.getByRole("button", { name: "Togli il logo" }))
    await waitFor(() => expect((scritture().at(-1)?.corpo as Modello | undefined)?.logo).toBeNull())
  })

  it("un periodo vuoto lo dice; un servizio che non risponde si riprova", async () => {
    const vuoto = { ...LETTO, total: conti(0), stations: [], objects: [], circulars: [] }
    await apri(APERTO, { report: { stato: 200, corpo: vuoto } })
    const f = await finestra()
    const pagina = within(await f.findByRole("region", { name: "Anteprima del report" }))
    expect(pagina.getByText("Niente in questo periodo.")).toBeDefined()
    expect(pagina.queryByText("L’attività")).toBeNull()
    expect(pagina.queryByText("Da sapere")).toBeNull()
    pulisci()
    await apri(APERTO, { report: { stato: 500, corpo: {} } })
    expect(await (await finestra()).findByRole("button", { name: /Riprova/ })).toBeDefined()
  })
})

describe("cosa mettere nel report", () => {
  it("una parte si toglie, e la scelta va nel modello", async () => {
    const senza = { ...MODELLO, hidden: ["standing"] }
    await apri(APERTO, { [`PUT ${REPORT}/template`]: { stato: 200, corpo: senza } })
    const f = await finestra()
    fireEvent.click(await f.findByRole("button", { name: "Il nostro posto" }))
    expect(f.queryByRole("heading", { name: "Il nostro posto" })).toBeNull()
    await waitFor(() => expect(scritture().at(-1)?.corpo).toMatchObject({ hidden: ["standing"] }))
    fireEvent.click(f.getByRole("button", { name: "Il nostro posto" }))
    expect(f.getByRole("heading", { name: "Il nostro posto" })).toBeDefined()
  })

  it("le parole ai soci si vedono subito, e si salvano per quel periodo", async () => {
    const mie = { words: "Grazie a tutti", stars: [] }
    await apri(APERTO, { [`PUT ${REPORT}/issue`]: { stato: 200, corpo: mie } })
    const f = await finestra()
    const campo = await f.findByRole("textbox", { name: /^Due righe a chi legge/ })
    fireEvent.change(campo, { target: { value: "Grazie a tutti" } })
    expect(f.getAllByText("Grazie a tutti")).toHaveLength(2) // il campo e la copertina
    fireEvent.keyDown(document, { key: "Escape" })
    await waitFor(() => expect(scritture().at(-1)?.corpo).toEqual(mie))
    expect(scritture().at(-1)?.url).toContain("first=2026-12-01&last=2026-12-31")
  })

  it("i protagonisti si tolgono e si aggiungono, ma uno resta", async () => {
    const solo = { ...LETTO, pages: { ...PAGINE, stars: [NEO] } }
    await apri(APERTO, {
      report: { stato: 200, corpo: solo },
      [`PUT ${REPORT}/issue`]: { stato: 200, corpo: { words: "", stars: [] } },
    })
    const f = await finestra()
    fireEvent.click(await f.findByRole("button", { name: "Togli 2026 XA912 dai protagonisti" }))
    expect(scritture()).toEqual([])
    fireEvent.change(f.getByLabelText("Aggiungi un oggetto…"), { target: { value: "SS CYG" } })
    await waitFor(() =>
      expect(scritture().at(-1)?.corpo).toEqual({ words: "", stars: ["2026 XA912", "SS CYG"] }),
    )
  })

  // Each write waits to be answered, with what came.
  function lento() {
    const attese: (() => void)[] = []
    const voce: Voce = {
      stato: 200,
      get corpo() {
        return scritture().at(-1)?.corpo
      },
      get attesa() {
        return new Promise<void>((fatto) => attese.push(fatto))
      },
    }
    return { voce, rispondi: () => attese.shift()?.() }
  }

  it("cio' che si scrive mentre si salva non si perde", async () => {
    const { voce, rispondi } = lento()
    await apri(APERTO, { [`PUT ${REPORT}/issue`]: voce })
    const campo = await (
      await finestra()
    ).findByRole<HTMLTextAreaElement>("textbox", { name: /^Due righe a chi legge/ })
    fireEvent.change(campo, { target: { value: "Prima" } })
    fireEvent.blur(campo)
    await waitFor(() => expect(scritture()).toHaveLength(1))
    fireEvent.change(campo, { target: { value: "Prima e dopo" } })
    rispondi()
    await new Promise((fatto) => setTimeout(fatto, 50))
    expect(campo.value).toBe("Prima e dopo")
    fireEvent.blur(campo)
    await waitFor(() => expect(scritture().at(-1)?.corpo).toMatchObject({ words: "Prima e dopo" }))
  })

  it("due protagonisti tolti vicini restano tolti", async () => {
    const terzo = { ...STELLA, id: 3, name: "TERZO" }
    const oggetti = [...LETTO.objects, { ...LETTO.objects[1]!, name: "TERZO" }]
    const tre = { ...LETTO, objects: oggetti, pages: { ...PAGINE, stars: [NEO, STELLA, terzo] } }
    const { voce, rispondi } = lento()
    await apri(APERTO, { report: { stato: 200, corpo: tre }, [`PUT ${REPORT}/issue`]: voce })
    const f = await finestra()
    fireEvent.click(await f.findByRole("button", { name: "Togli 2026 XA912 dai protagonisti" }))
    await waitFor(() =>
      expect(f.queryByRole("button", { name: "Togli 2026 XA912 dai protagonisti" })).toBeNull(),
    )
    fireEvent.click(f.getByRole("button", { name: "Togli SS CYG dai protagonisti" }))
    rispondi()
    await waitFor(() => expect(scritture().at(-1)?.corpo).toMatchObject({ stars: ["TERZO"] }))
    rispondi()
  })

  it("senza posizioni la precisione non ha neanche il titolo", async () => {
    const stelle = { ...PAGINE, precision: { ...PAGINE.precision, dots: [], summary: null } }
    await apri(APERTO, { report: { stato: 200, corpo: { ...LETTO, pages: stelle } } })
    const f = await finestra()
    await f.findByRole("heading", { name: "Le stazioni" })
    expect(f.queryByRole("heading", { name: "Quanto siamo precisi" })).toBeNull()
  })

  it("chi si sceglie cambia il report chiesto", async () => {
    await apri(APERTO, { numero: { stato: 200, corpo: { words: "", stars: ["SS CYG"] } } })
    await (await finestra()).findByRole("region", { name: "Anteprima del report" })
    expect(chiamate().some((c) => c.includes("/report?") && c.includes("stars=SS"))).toBe(true)
  })
})

describe("il modello mentre si cambia", () => {
  // Each write waits to be answered, with the template as it came.
  let attese: (() => void)[] = []
  const mandati = () => scritture().map((s) => s.corpo as Modello)
  const lenta: Voce = {
    stato: 200,
    get corpo() {
      return mandati().at(-1)
    },
    get attesa() {
      return new Promise<void>((fatto) => attese.push(fatto))
    },
  }
  const LENTA = { [`PUT ${REPORT}/template`]: lenta }
  const rispondi = () => attese.shift()?.()
  beforeEach(() => {
    attese = []
  })

  it("chiudere con Esc salva cio' che si stava scrivendo", async () => {
    await apri(APERTO, { [`PUT ${REPORT}/template`]: { stato: 200, corpo: MODELLO } })
    fireEvent.change(await (await finestra()).findByLabelText("Nome in testa"), {
      target: { value: "Gruppo" },
    })
    fireEvent.keyDown(document, { key: "Escape" })
    await waitFor(() =>
      expect((scritture().at(-1)?.corpo as Modello | undefined)?.title).toBe("Gruppo"),
    )
  })

  it("una risposta in ritardo non cancella cio' che si e' scelto intanto", async () => {
    await apri(APERTO, LENTA)
    const f = await finestra()
    const nome = await f.findByLabelText("Nome in testa")
    fireEvent.change(nome, { target: { value: "Gruppo" } })
    fireEvent.blur(nome)
    await waitFor(() => expect(mandati()).toHaveLength(1))
    const colore = f.getByLabelText<HTMLInputElement>("Titoli")
    fireEvent.change(colore, { target: { value: "#7a1f3d" } })
    fireEvent.blur(colore)
    expect(mandati()).toHaveLength(1) // una scrittura alla volta
    rispondi()
    await waitFor(() => expect(mandati()).toHaveLength(2))
    expect(mandati()[1]).toMatchObject({ title: "Gruppo", heading: "#7a1f3d" })
    expect(colore.value).toBe("#7a1f3d")
    rispondi()
    await waitFor(() => expect(colore.value).toBe("#7a1f3d"))
  })

  it("il logo e il nome scelti vicini restano tutti e due", async () => {
    await apri(APERTO, LENTA)
    const f = await finestra()
    await f.findByRole("button", { name: "Scegli il logo" })
    const campo = f.getByLabelText("Scegli il logo", { selector: "input" })
    fireEvent.change(campo, { target: { files: [new File(["ciao"], "l.png")] } })
    await waitFor(() => expect(mandati()).toHaveLength(1))
    const nome = f.getByLabelText("Nome in testa")
    fireEvent.change(nome, { target: { value: "Gruppo" } })
    fireEvent.blur(nome)
    rispondi()
    await waitFor(() => expect(mandati()).toHaveLength(2))
    expect(mandati()[1]).toMatchObject({ title: "Gruppo", logo: "Y2lhbw==" })
    rispondi()
  })

  it("rifiutato il mandato, torna com'era; il resto resta", () => {
    const mandato = { ...MODELLO, logo: "male" }
    const ora = { ...mandato, title: "Gruppo" }
    expect(colNuovo(ora, mandato, MODELLO)).toEqual({ ...MODELLO, title: "Gruppo" })
  })

  it("di un modello importato entrano solo i suoi campi, e si scrive una volta", async () => {
    await apri(APERTO, LENTA)
    const f = await finestra()
    await f.findByRole("button", { name: "Importa modello" })
    const campo = f.getByLabelText("Importa modello", { selector: "input" })
    const altro = { ...MODELLO, title: "Altri", version: 2 }
    fireEvent.change(campo, { target: { files: [new File([JSON.stringify(altro)], "m.json")] } })
    await waitFor(() => expect(mandati()).toEqual([{ ...MODELLO, title: "Altri" }]))
    rispondi()
    await new Promise((fatto) => setTimeout(fatto, 50))
    expect(mandati()).toHaveLength(1)
  })

  it("se il servizio non risponde le scelte restano, e vanno con la prossima", async () => {
    await apri(APERTO, { [`PUT ${REPORT}/template`]: { stato: 500, corpo: {} } })
    const f = await finestra()
    const nome = await f.findByLabelText<HTMLInputElement>("Nome in testa")
    fireEvent.change(nome, { target: { value: "Gruppo" } })
    fireEvent.blur(nome)
    expect(await f.findByText(/^Le tue scelte non sono ancora salvate/)).toBeDefined()
    expect(nome.value).toBe("Gruppo")
    expect(scritture()).toHaveLength(1)
    fireEvent.change(f.getByLabelText("Carattere"), { target: { value: "serif" } })
    await waitFor(() =>
      expect(scritture().at(-1)?.corpo).toMatchObject({ title: "Gruppo", letters: "serif" }),
    )
  })

  it("cio' che non e' arrivato non passa per salvato, riaprendo", async () => {
    await apri(APERTO, { [`PUT ${REPORT}/template`]: { stato: 500, corpo: {} } })
    const nome = await (await finestra()).findByLabelText("Nome in testa")
    fireEvent.change(nome, { target: { value: "Gruppo" } })
    fireEvent.blur(nome)
    await (await finestra()).findByText(/^Le tue scelte non sono ancora salvate/)
    fireEvent.keyDown(document, { key: "Escape" })
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull())
    fireEvent.click(screen.getByRole("button", { name: "Apri il report" }))
    const riaperto = await (await finestra()).findByLabelText<HTMLInputElement>("Nome in testa")
    expect(riaperto.value).toBe("")
  })

  it("segue un modello arrivato da fuori, senza perdere cio' che si sta scrivendo", () => {
    const fuori = { ...MODELLO, title: "Importato", heading: "#112233" }
    const { result, rerender } = renderHook(({ s }) => useModelloVivo(s), {
      initialProps: { s: MODELLO },
      wrapper: ({ children }) => (
        <QueryClientProvider client={new QueryClient()}>{children}</QueryClientProvider>
      ),
    })
    act(() => result.current.cambia({ accent: "#445566" }))
    rerender({ s: fuori })
    expect(result.current.m).toEqual({ ...fuori, accent: "#445566" })
  })

  it("un logo che non si legge non fa cadere la pagina", async () => {
    const guasto = { ...MODELLO, logo: "iVBORw0KGgo=A" }
    await apri(APERTO, { modello: { stato: 200, corpo: guasto } })
    const f = await finestra()
    expect(await f.findByRole("button", { name: "Togli il logo" })).toBeDefined()
    expect(document.querySelector("img.al-ric__logo")).toBeNull()
  })

  it("due date senza senso nell'indirizzo non aprono niente", async () => {
    await apri("?scheda=statistiche&dal=x&al=2026-13-45")
    await screen.findByRole("region", { name: "Report del periodo" })
    expect(screen.queryByRole("dialog")).toBeNull()
  })
})

describe("le parole del report", () => {
  it("una stazione sola non ha totale", () => {
    const sola = { ...LETTO, stations: LETTO.stations.slice(0, 1) }
    expect(righeDelleStazioni(sola)).toHaveLength(1)
  })

  it("la storia di un oggetto, dai suoi dati", () => {
    expect(storiaDi(NEO)).toEqual([
      "Asteroide · NEO, Apollo.",
      "Grandezza: fra 42 m e 94 m, stimata dalla luminosità.",
      "12 misure in 3 notti, dal 9 dic 2026 all'11 dic 2026.",
      "All’ultima misura era a 0,15 ua dalla Terra.",
      "Pubblicato con le nostre misure in MPEC 2026-X908.",
      "Posizioni con uno scarto quadratico medio di 0,27″.",
    ])
    expect(storiaDi(STELLA)).toEqual([
      "Stella.",
      "4 misure in 1 notte, il 9 dic 2026.",
      "Le misure aspettano ancora la risposta dell’ente.",
    ])
  })

  it("la precisione dice con chi e' confrontata", () => {
    const m = PAGINE.precision.summary!
    expect(precisioneDetta(m)).toMatch(/Al centro del bersaglio c.è l.orbita\.$/)
    expect(precisioneDetta({ ...m, count: 30, others: 12 })).toMatch(
      /12 sono confrontate con gli altri/,
    )
    expect(precisioneDetta({ ...m, count: 12, others: 12 })).toMatch(
      /da quelle degli altri osservatori/,
    )
  })

  it("cosa ne e' stato, coi conti quando non e' lo stesso di tutte", () => {
    const detto = (parte: Partial<Protagonista>) => storiaDi({ ...STELLA, ...parte }).at(-1)
    expect(detto({ confirmed: 9, provisional: 1 })).toBe(
      "Le misure: 9 confermate, 1 in attesa dell’ente.",
    )
    expect(detto({ confirmed: 1, provisional: 0, rejected: 9 })).toBe(
      "Le misure: 1 confermata, 9 rifiutate.",
    )
    expect(detto({ confirmed: 4, provisional: 0 })).toBe("Misure confermate dagli enti.")
    expect(detto({ provisional: 0, rejected: 4 })).toBe("Le misure non sono state accettate.")
  })

  it("sotto una barra il mese, a gennaio anche l'anno; o l'anno", () => {
    const barra = {
      year: 2026,
      day: null,
      count: 1,
      before: 0,
      share: 1,
      share_before: 0,
      top: 1,
      x: 0,
      width: 1,
    }
    const nomi = [1, 12, null].map((month) => nomeDellaBarra({ ...barra, month }))
    expect(nomi).toEqual(["G 2026", "D", "2026"])
    const notti = [1, 2, 5, 25, 30].map((day) => nomeDellaBarra({ ...barra, month: 11, day }))
    expect(notti).toEqual(["1 nov", "", "5", "25", ""])
  })

  it("si sa solo cio' che c'e' da sapere", () => {
    expect(daSapere(LETTO).at(-1)).toBe(
      "L’orologio di Casa, X99 non è a posto: ritardo −1,4 ± 0,4 s.",
    )
    expect(daSapere({ ...LETTO, total: conti(4), stations: [], circulars: [] })).toEqual([])
    expect(daSapere({ ...LETTO, total: conti(4, 1), stations: [], circulars: ["MPEC 1"] })).toEqual(
      ["Una MPEC con le nostre misure: MPEC 1.", "Una misura aspetta ancora l’ente."],
    )
  })

  it("un modello ha i suoi campi e basta, ognuno com'e' ammesso", () => {
    const letto = (parte: object) => modelloLetto(JSON.stringify({ ...MODELLO, ...parte }))
    expect(letto({ version: 2 })).toEqual(MODELLO)
    expect(letto({ logo: undefined, title: undefined, hidden: undefined })).toEqual(MODELLO)
    expect(letto({ hidden: ["notes"] })).toEqual({ ...MODELLO, hidden: ["notes"] })
    for (const male of ["", "null", "3", "{}", "[]"]) expect(modelloLetto(male)).toBeNull()
    for (const male of [
      { title: { a: 1 } },
      { title: "x".repeat(121) },
      { heading: "red" },
      { accent: 3 },
      { letters: "comic" },
      { logo: "iVBORw0KGgo=A" },
      { logo: 3 },
      { hidden: ["altro"] },
      { hidden: "notes" },
    ])
      expect(letto(male)).toBeNull()
  })
})
