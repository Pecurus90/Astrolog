// @vitest-environment jsdom
/**
 * **Statistiche** (tavola `Statistiche` v139, contratto `statistiche.md`, passo 46): la pagina scrive
 * cio' che il backend ha contato, dice perche' una cosa manca, e tiene le scelte nell'indirizzo.
 */
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import type {
  Capacita,
  Casella,
  MisuraDelleStagioni,
  Stagioni,
  Statistiche,
} from "../src/api/statistiche"
import { caricaLingua, usaLingua } from "../src/i18n"
import { CalendarioDellAnno } from "../src/StatisticheCalendario"
import {
  barra,
  mediane,
  mesiDellAsse,
  nomeDellaNotte,
  oreSullaPila,
  periodo,
  postoSu,
  scala,
  scalini,
  settimanaDelMese,
  setupPerId,
  testoDellaCasella,
  voceDopo,
} from "../src/StatisticheDati"
import {
  CASA,
  chiamate,
  disegna,
  impostazioni,
  pulisci,
  rispondi,
  SALUTE,
  SPINA,
  STANOTTE,
  violazioni,
  type Voce,
} from "./banco"

afterEach(pulisci)

const H = 3600
const TOTALI = {
  good: 31,
  used: 18,
  seen: 200,
  waiting: 0,
  nights: 23,
  integration_s: 107 * H,
  frames: 3331,
  dark_yield_pct: 52,
}
const giorno = (
  date: string,
  kind: NonNullable<Statistiche["calendar"]>["days"][number]["kind"],
  altro: object = {},
) => ({ date, kind, integration_s: 0, step: null, transparency: null, ...altro })
const ASSE = { low: 0, high: 10, ticks: [0, 5, 10] }

const LETTE: Statistiche = {
  choices: {
    sites: [
      { id: 1, name: "Cima Ekar", home: true, nights: 23, opens: "2025-01-10" },
      { id: 2, name: "Passo Coe", home: false, nights: 2, opens: "2025-03-01" },
    ],
    years: [2025, 2026],
    rigs: [
      { id: 7, title: "FRA400 · ASI2600MM", slot: 0, scale: 1.94 },
      { id: 8, title: "RedCat 51 · ASI533MC", slot: 1, scale: 3.1 },
    ],
    today: "2026-09-30",
  },
  chosen: { site: 1, year: 2026, compare: 2025, rig: null },
  measured: true,
  glance: {
    now: TOTALI,
    before: { ...TOTALI, good: 21, used: 15, nights: 26, integration_s: 87 * H, frames: 3331 },
    more: { nights: -3, hours: 20, frames: 0, dark_yield_points: null },
    until: "2026-09-30",
    same_day: true,
  },
  calendar: {
    year: 2026,
    nights: 1,
    missed: 1,
    waiting: 0,
    days: [
      giorno("2026-01-01", "out", { integration_s: 4.5 * H, step: 2, transparency: 82 }),
      giorno("2026-01-02", "missed", { transparency: 90 }),
      giorno("2026-01-03", "elsewhere"),
      giorno("2026-01-04", "quiet"),
      giorno("2026-12-31", "future"),
    ],
  },
  volumes: {
    monthly: false,
    bars: [{ at: "2026-01-01", x: 0.1, integration_s: 4.5 * H, rigs: [7, 8] }],
    axis: ASSE,
    new_rigs: [{ date: "2026-03-01", x: 0.2, rig: 8 }],
    running: { points: [{ x: 0.1, value: 4.5 * H }], total_s: 107 * H, until_x: 0.75 },
    running_before: { points: [{ x: 0.3, value: 87 * H }], total_s: 120 * H, until_x: 1 },
    before_same_day_s: 87 * H,
    running_axis: { low: 0, high: 150, ticks: [0, 50, 100, 150] },
  },
  filters: {
    rows: [
      { name: "Ha", passband: "HA", integration_s: 60 * H, frames: 700, nights: 12 },
      { name: null, passband: null, integration_s: 2 * H, frames: 20, nights: 1 },
    ],
    bars: [
      {
        at: 1,
        integration_s: 4.6 * H,
        parts: [
          { row: 0, integration_s: 4 * H, height: 0.9 },
          { row: 1, integration_s: 0.6 * H, height: 0.1 },
        ],
      },
      { at: 2, integration_s: 0, parts: [] },
    ],
  },
  rigs: [
    {
      rig: 7,
      integration_s: 77 * H,
      frames: 2000,
      objects: 12,
      nights: 20,
      fwhm: 2.81,
      fwhm_in_px: 1.45,
    },
    {
      rig: 8,
      integration_s: 30 * H,
      frames: 1331,
      objects: 1,
      nights: 3,
      fwhm: null,
      fwhm_in_px: null,
    },
  ],
  sky: {
    dark: 21.34,
    months: Array.from({ length: 12 }, (_, i) => ({
      month: i + 1,
      dark: i === 1 ? null : 21.3,
      moon: i === 0 ? 19.4 : null,
      nights: i === 1 ? 0 : 3,
    })),
    months_axis: { low: 19, high: 22, ticks: [19, 20, 21, 22] },
    hours: [
      { hour: 23, dark: 21.2, nights: 5 },
      { hour: 0, dark: 21.4, nights: 4 },
    ],
    hours_axis: { low: 21, high: 21.5, ticks: [21, 21.25, 21.5] },
  },
  bortle: { bortle: 4, nights: 62, months: 9, propose: true },
}

const punto = (date: string, second: boolean, altro: object = {}) => ({
  date,
  x: 0.3,
  rig: 7,
  second,
  median: 2.8,
  px: 1.44,
  q1: 2.5,
  q3: 3.1,
  frames: 40,
  ...altro,
})
const CAPACITA: Capacita = {
  points: [
    punto("2026-04-20", false),
    punto("2025-04-20", true, { q1: null, q3: null, px: null, frames: 3 }),
  ],
  lines: [
    {
      rig: 7,
      second: false,
      points: [
        { x: 0.3, value: 2.8 },
        { x: 0.4, value: 2.7 },
      ],
    },
  ],
  legend: [{ rig: 7, median: 2.8, px: 1.44, before: 3.1, before_px: 1.6 }],
  axis: { low: 2, high: 4, ticks: [2, 3, 4] },
  no_airmass: 12,
  rigs: [7, 8],
  pair: [],
}

const casella = (altro: Partial<Casella>): Casella => ({
  value: null,
  good: null,
  px: null,
  nights: 0,
  years: null,
  step: null,
  empty: null,
  ...altro,
})
const FUTURA = casella({ empty: "future" })
const stagioni = (measure: MisuraDelleStagioni, prima: Casella): Stagioni => ({
  measure,
  years: [
    { year: 2025, months: [prima, ...Array<Casella>(11).fill(FUTURA)] },
    { year: 2026, months: Array<Casella>(12).fill(FUTURA) },
  ],
  means: [{ ...prima, years: 1 }, ...Array<Casella>(11).fill(casella({ empty: "no_data" }))],
  seasons: [
    casella({ value: 13.5, good: 22, nights: 27, years: 2 }),
    ...Array<Casella>(3).fill(casella({ empty: "no_data" })),
  ],
  axis: { low: 0, high: 5, ticks: [0, 5] },
  seeing_since: "2025-03-12",
})
const NOTTI = stagioni("nights", casella({ value: 4, good: 7, nights: 4, step: 4 }))

async function apri(dove = "", porte: Record<string, Voce> = {}, lette = LETTE) {
  window.history.pushState({}, "", `/statistiche${dove}`)
  rispondi({
    ...porte,
    "GET /api/v1/statistics/quality": { stato: 200, corpo: CAPACITA },
    "GET /api/v1/statistics/seasons": { stato: 200, corpo: NOTTI },
    "/api/v1/statistics": { stato: 200, corpo: lette },
    ...SPINA,
    ...STANOTTE,
    ...CASA,
    "/api/v1/settings": { stato: 200, corpo: impostazioni(true) },
    "/api/v1/health": { stato: 200, corpo: SALUTE },
  })
  return disegna()
}

const carta = async (nome: string) => within(await screen.findByRole("region", { name: nome }))
const riquadro = () => screen.getAllByRole("tooltip").at(-1)?.textContent
const passaSu = (dentro: ReturnType<typeof within>, gruppo: RegExp, voce: string) => {
  const el = dentro.getByRole("group", { name: gruppo }).querySelector(`[data-voce="${voce}"]`)
  if (!el) throw new Error(`voce ${voce} non disegnata`)
  fireEvent.mouseOver(el)
}

describe("Statistiche, la pagina", () => {
  it("l'anno in un colpo: le notti buone sfruttate e i quattro numeri accanto all'anno prima", async () => {
    const { container } = await apri()
    const c = await carta("L’anno in un colpo")
    expect(c.getByText("notti buone sfruttate nel 2026")).toBeDefined()
    expect(c.getByText("18")).toBeDefined()
    expect(c.getByText("su 31 notti buone")).toBeDefined()
    expect(c.getByText("l’anno scorso 15 su 21")).toBeDefined()
    expect(c.getByText("−3").getAttribute("data-delta")).toBe("giu")
    expect(c.getByText("+20 h").getAttribute("data-delta")).toBe("su")
    expect(c.getByText("uguale").getAttribute("data-delta")).toBe("pari")
    // no yield to compare: no arrow under it
    expect(c.getByText("52%").parentElement?.textContent).toBe("resa del buio52%")
    expect(c.getByText("Fino al 30 settembre.")).toBeDefined()
    expect(await violazioni(container)).toEqual([])
  })

  it("il meteo che manca si dice: tutto, o quante notti", async () => {
    const glance = LETTE.glance!
    const manca = (good: number) => ({
      ...LETTE,
      glance: { ...glance, now: { ...TOTALI, good, seen: good, waiting: 1 } },
    })
    await apri("", {}, manca(0))
    const c = await carta("L’anno in un colpo")
    expect(c.getByText("Meteo storico in arrivo")).toBeDefined()
    expect(c.queryByText(/su 0 notti/)).toBeNull()
    pulisci()
    await apri("", {}, manca(5))
    const d = await carta("L’anno in un colpo")
    expect(d.getByText("Manca 1 notte: il suo meteo storico è in arrivo.")).toBeDefined()
    expect(d.getByText("su 5 notti buone")).toBeDefined()
  })

  it("le scelte vanno nell'indirizzo, e un sito nuovo lascia cadere le altre", async () => {
    await apri("?anno=2026&con=2025&setup=7")
    const testa = await carta("Statistiche")
    expect(chiamate().some((u) => /statistics\?.*rig=7/.test(u) && u.includes("year=2026"))).toBe(
      true,
    )
    fireEvent.change(testa.getByRole("combobox", { name: "Confronta con" }), {
      target: { value: "nessuno" },
    })
    await waitFor(() => expect(window.location.search).toBe("?anno=2026&setup=7&con=nessuno"))
    await waitFor(() => expect(chiamate().at(-1)).toContain("no_compare=true"))
    fireEvent.click(testa.getByRole("tab", { name: "Tutto" }))
    await waitFor(() => expect(window.location.search).toBe("?setup=7&anno=tutti"))
    fireEvent.change(testa.getByRole("combobox", { name: "Setup" }), { target: { value: "" } })
    await waitFor(() => expect(window.location.search).toBe("?anno=tutti"))
    fireEvent.change(testa.getByRole("combobox", { name: "Sito" }), { target: { value: "2" } })
    await waitFor(() => expect(window.location.search).toBe("?sito=2"))
  })

  it("senza notti dice come nasce, e porta alle cartelle", async () => {
    const vuote = {
      choices: { sites: [], years: [], rigs: [], today: "2026-09-30" },
      measured: false,
      rigs: [],
    }
    await apri("", {}, vuote)
    expect(await screen.findByText(/^Nessun frame ancora: le statistiche nascono/)).toBeDefined()
    const testa = await carta("Statistiche")
    expect(testa.getByText("Statistiche")).toBeDefined()
    expect(testa.queryByRole("combobox")).toBeNull()
    expect(screen.getByRole("button", { name: "Aggiungi cartelle" })).toBeDefined()
    expect(screen.queryByRole("region", { name: "Capacità" })).toBeNull()
  })

  it("se non risponde lo dice, e si riprova", async () => {
    await apri("", { "GET /api/v1/statistics": { stato: 500, corpo: {} } })
    expect(await screen.findByText("Statistiche non disponibili")).toBeDefined()
    expect(screen.getByRole("button", { name: "Riprova" })).toBeDefined()
  })

  it("sul telefono la pagina deve ancora venire", async () => {
    await apri("?formato=telefono")
    await waitFor(() => expect(screen.queryByRole("region", { name: "Capacità" })).toBeNull())
    expect(chiamate().some((u) => u.includes("/statistics"))).toBe(false)
  })
})

describe("Statistiche, il calendario e i volumi", () => {
  it("ogni notte dice cos'e' stata, al passaggio e con le frecce", async () => {
    await apri()
    const c = await carta("Calendario delle notti")
    expect(c.getByText("2026 · 1 notte di ripresa · 1 notte buona persa")).toBeDefined()
    const nome = /^Calendario delle notti, 2026/
    passaSu(c, nome, "2026-01-01")
    expect(riquadro()).toBe("gio 1 genore4 h 30trasparenza82")
    passaSu(c, nome, "2026-01-02")
    expect(riquadro()).toContain("notte buona, non hai ripreso")
    passaSu(c, nome, "2026-01-03")
    expect(riquadro()).toContain("ripresa in un altro sito")
    const griglia = c.getByRole("group", { name: nome })
    fireEvent.keyDown(griglia, { key: "ArrowDown" })
    expect(riquadro()).toContain("nessuna ripresa")
    // the last night that speaks: the ones to come do not
    fireEvent.keyDown(griglia, { key: "ArrowRight" })
    expect(riquadro()).toContain("dom 4 gen")
    fireEvent.keyDown(griglia, { key: "Escape" })
    expect(screen.queryByRole("tooltip")).toBeNull()
  })

  it("i volumi: la barra col setup, il setup nuovo, il cumulato allo stesso giorno", async () => {
    await apri()
    const c = await carta("Volumi nell’anno")
    expect(c.getByText("107 h in 23 notti")).toBeDefined()
    expect(c.getByText("al 30 settembre: 107 h · l’anno scorso 87 h")).toBeDefined()
    expect(c.getByText("RedCat 51 · ASI533MC")).toBeDefined()
    passaSu(c, /notte per notte/, "2026-01-01")
    expect(riquadro()).toBe("gio 1 genore4 h 30SetupFRA400 · ASI2600MM, RedCat 51 · ASI533MC")
  })

  it("con tutti gli anni le barre sono mesi e il calendario sceglie il suo", async () => {
    await apri(
      "?anno=tutti",
      {},
      {
        ...LETTE,
        chosen: { site: 1, year: null, compare: null, rig: null },
        volumes: {
          ...LETTE.volumes!,
          monthly: true,
          bars: [{ at: "2025-12", x: 0.4, integration_s: 9 * H, rigs: [7] }],
          running_before: null,
          before_same_day_s: null,
        },
      },
    )
    const c = await carta("Volumi nell’anno")
    expect(c.getByText("cumulato, 2025–2026")).toBeDefined()
    passaSu(c, /mese per mese/, "2025-12")
    expect(riquadro()).toBe("Dicembre 2025ore9 h")
    const calendario = await carta("Calendario delle notti")
    fireEvent.change(calendario.getByRole("combobox", { name: "Anno del calendario" }), {
      target: { value: "2025" },
    })
    await waitFor(() => expect(window.location.search).toBe("?anno=tutti&calendario=2025"))
  })
})

describe("Statistiche, la capacita' e il cielo", () => {
  it("un anno sull'altro: la legenda, il punto coi quartili, le note", async () => {
    await apri()
    const c = await carta("Capacità")
    expect(await c.findByText("mediana 2,8″ · 1,4 px · 2025 3,1″ · 1,6 px")).toBeDefined()
    expect(c.getByText("notte per notte, 2026 sul 2025")).toBeDefined()
    expect(c.getByText("12 frame senza massa d’aria esclusi.")).toBeDefined()
    expect(c.getByText("Punto pieno 2026, punto vuoto e linea tratteggiata 2025.")).toBeDefined()
    passaSu(c, /^FWHM/, "2026-04-20.7")
    expect(riquadro()).toBe(
      "lun 20 apr 2026FWHM2,8″ · 1,4 pxquartili2,5″–3,1″frame40SetupFRA400 · ASI2600MM",
    )
    passaSu(c, /^FWHM/, "2025-04-20.7")
    expect(riquadro()).not.toContain("quartili")
  })

  it("un setup sull'altro: i due scelti si chiedono al backend", async () => {
    await apri("", {
      "GET by_setup=true": { stato: 200, corpo: { ...CAPACITA, pair: [7, 8] } },
    })
    const c = await carta("Capacità")
    fireEvent.change(await c.findByRole("combobox", { name: "Confronta con" }), {
      target: { value: "setup" },
    })
    expect(await c.findByText("due setup a confronto, notte per notte, nel 2026")).toBeDefined()
    expect(c.getByText(/^Punto pieno FRA400 .*tratteggiata RedCat 51/)).toBeDefined()
    fireEvent.change(c.getByRole("combobox", { name: "Primo setup" }), { target: { value: "7" } })
    await waitFor(() => expect(chiamate().at(-1)).toMatch(/first=7&second=8/))
  })

  it("senza misure lo dice nella capacita', e le ore restano", async () => {
    await apri(
      "",
      {},
      {
        ...LETTE,
        measured: false,
        sky: { dark: null, months: [], months_axis: null, hours: [], hours_axis: null },
        bortle: { bortle: null, nights: 3, months: 1, propose: false },
      },
    )
    const c = await carta("Capacità")
    expect(c.getByText("Le misure dei frame non ci sono ancora.")).toBeDefined()
    const cielo = await carta("Cielo del sito")
    expect(cielo.getByText("Le misure dei frame non ci sono ancora.")).toBeDefined()
    expect(cielo.getByText(/finora 3 notti in 1 mese\.$/)).toBeDefined()
    expect(cielo.queryByRole("link")).toBeNull()
  })

  it("il cielo del sito: la mediana, il mese, l'ora, e il Bortle con la sua regola", async () => {
    await apri()
    const c = await carta("Cielo del sito")
    expect(c.getByText("21,34")).toBeDefined()
    passaSu(c, /^SQM mese per mese/, "1")
    expect(riquadro()).toBe("GennaioLuna sotto −5°21,30Luna su19,40notti3")
    passaSu(c, /^a ogni ora/, "1")
    expect(riquadro()).toBe("alle 00SQM21,40notti4")
    expect(c.getByText("Bortle 4 · misurato su 62 notti in 9 mesi")).toBeDefined()
    fireEvent.click(c.getByRole("button", { name: "Come si misura il Bortle" }))
    expect(riquadro()).toContain("Solesotto −18°")
    expect(c.getByRole("link").getAttribute("href")).toBe("/impostazioni/siti")
  })
})

describe("Statistiche, le stagioni", () => {
  it("la griglia: notti buone e di ripresa, la media, le stagioni, e il perche' del vuoto", async () => {
    await apri()
    const c = await carta("Stagioni")
    expect(await c.findByText("7 · 4")).toBeDefined()
    expect(c.getByText("7,0 · 4,0")).toBeDefined()
    passaSu(c, /^Mesi per anno/, "0.0")
    expect(riquadro()).toBe("Gennaio 2025notti buone7notti di ripresa4")
    passaSu(c, /^Mesi per anno/, "2.0")
    expect(riquadro()).toBe("Gennaio, medianotti buone7,0notti di ripresa4,0anni1")
    passaSu(c, /^Mesi per anno/, "1.5")
    expect(riquadro()).toBe("Giugno 2026deve ancora venire")
    passaSu(c, /^Stagioni$/, "0")
    expect(riquadro()).toContain("Inverno, media per anno")
  })

  it("un'altra misura si chiede; le linee accendono un anno", async () => {
    const fwhm = stagioni("fwhm", casella({ value: 2.84, px: 1.46, nights: 6, step: 2 }))
    await apri("", { "GET seasons?measure=fwhm": { stato: 200, corpo: fwhm } })
    const c = await carta("Stagioni")
    fireEvent.change(c.getByRole("combobox", { name: "Misura delle stagioni" }), {
      target: { value: "fwhm" },
    })
    await waitFor(() => expect(chiamate().at(-1)).toContain("seasons?measure=fwhm"))
    expect(await c.findByText("FWHM mediana allo zenit, ″")).toBeDefined()
    expect(c.getByText("Tutti i setup: in px non confrontabili.")).toBeDefined()
    fireEvent.click(c.getByRole("radio", { name: "Linee" }))
    fireEvent.change(await c.findByRole("combobox", { name: "Anno" }), {
      target: { value: "2025" },
    })
    expect(c.getByRole("group", { name: /mese per mese, 2025$/ })).toBeDefined()
    passaSu(c, /mese per mese, 2025$/, "0")
    expect(riquadro()).toMatch(/^Gennaio2026—2025/)
  })
})

describe("Statistiche, filtri e setup", () => {
  it("la pila dice i filtri e il totale; senza filtro ha la sua parola", async () => {
    await apri()
    const c = await carta("Per filtro")
    expect(c.getByText("4,6")).toBeDefined()
    expect(c.getByText("nessun filtro")).toBeDefined()
    passaSu(c, /^Ore per filtro/, "1")
    expect(riquadro()).toBe("GennaioHa4 hnessun filtro36 mintotale4 h 36")
  })

  it("un setup senza notti nell'anno: ogni carta lo dice, e il cumulato resta", async () => {
    const vuoto = {
      ...LETTE,
      volumes: {
        ...LETTE.volumes!,
        bars: [],
        axis: null,
        new_rigs: [],
        running: { points: [], total_s: 0, until_x: 0.75 },
      },
      filters: { rows: [], bars: [{ at: 1, integration_s: 0, parts: [] }] },
      rigs: [],
    }
    await apri("?setup=8", {}, vuoto)
    const volumi = await carta("Volumi nell’anno")
    expect(volumi.getByText("Nessuna ripresa")).toBeDefined()
    expect(volumi.getByText("al 30 settembre: 0 h · l’anno scorso 87 h")).toBeDefined()
    const filtri = await carta("Per filtro")
    expect(filtri.getByText("Nessuna ripresa")).toBeDefined()
    expect(filtri.queryByText("filtro")).toBeNull()
    const setup = await carta("Per setup")
    expect(setup.getByText("Nessuna ripresa")).toBeDefined()
    expect(setup.queryByText("FWHM mediana allo zenit.")).toBeNull()
  })

  it("il setup senza misure lo dice; con uno solo la carta non c'e'", async () => {
    await apri()
    const c = await carta("Per setup")
    expect(c.getByText("2000 frame · 12 oggetti · 20 notti")).toBeDefined()
    expect(c.getByText("1,5 px · 1,94″/px")).toBeDefined()
    expect(c.getByText("non ancora calcolata")).toBeDefined()
    pulisci()
    const uno = { ...LETTE.choices, rigs: LETTE.choices.rigs.slice(0, 1) }
    await apri("", {}, { ...LETTE, choices: uno })
    const testa = await carta("Statistiche")
    expect(testa.getByText("Cima Ekar · FRA400 · ASI2600MM")).toBeDefined()
    expect(testa.queryByRole("combobox", { name: "Setup" })).toBeNull()
    expect(screen.queryByRole("region", { name: "Per setup" })).toBeNull()
  })
})

describe("i conti della pagina", () => {
  const s = scala(450, 134, { low: 0, high: 10, ticks: [0, 10] })

  it("la scala lascia posto alle scritte", () => {
    expect([s.x(0), s.x(1), s.y(0), s.y(10)]).toEqual([40, 440, 112, 12])
  })

  it("il cumulato sale a scalini, fermo fra una notte e l'altra", () => {
    const d = scalini([{ x: 0.5, value: 5 * H }], 1, s)
    expect(d).toBe("M40.0 112.0H240.0V62.0H440.0")
  })

  it("una barra non sparisce, e si trova col dito", () => {
    const b = barra(s, 0.5, 5 * H, 366, 10)
    expect(b.disegno).toEqual({ x: 239, y: 62, width: 2, height: 50 })
    expect(b.sotto).toEqual({ x: 235, y: 12, width: 10, height: 100 })
    expect(b.cima).toBe(50)
  })

  it("il riquadro resta nella carta: sopra, o sotto se in cima non c'e' posto", () => {
    const r = (left: number, top: number, width: number, height: number) =>
      new DOMRect(left, top, width, height)
    expect(postoSu("a", r(10, 150, 20, 20), r(0, 0, 400, 300), 0)).toEqual({
      voce: "a",
      x: 90,
      y: 150,
      sotto: false,
    })
    expect(postoSu("a", r(390, 20, 20, 20), r(0, 0, 400, 300), 0)).toMatchObject({
      x: 310,
      y: 40,
      sotto: true,
    })
    // a low card has no room below either
    expect(postoSu("a", r(100, 20, 20, 20), r(0, 0, 400, 100), 5)).toMatchObject({
      y: 25,
      sotto: false,
    })
  })

  it("le frecce si muovono di una riga o di una colonna, e si fermano ai bordi", () => {
    const passi = { riga: 12, colonna: 1 }
    expect(voceDopo("ArrowRight", -1, 24, passi)).toBe(0)
    expect(voceDopo("End", -1, 24, passi)).toBe(23)
    expect(voceDopo("ArrowDown", 3, 24, passi)).toBe(15)
    expect(voceDopo("ArrowUp", 3, 24, passi)).toBe(0)
    expect(voceDopo("ArrowLeft", 0, 24, passi)).toBe(0)
    expect(voceDopo("Tab", 3, 24, passi)).toBeNull()
  })

  it("con un anno vuoto in mezzo i mesi non si coprono, ne' i loro posti sotto il dito", () => {
    // January 2021 to September 2026, every month in between
    const mesi = mesiDellAsse([2021, 2026], "2026-09-30")
    expect(mesi).toBe(69)
    const passo = 400 / mesi
    const b = barra(s, 0.5, 5 * H, mesi, 0)
    expect(b.disegno.width).toBeCloseTo(passo * 0.8)
    expect(b.sotto.width).toBeCloseTo(passo)
  })

  it("le settimane cominciano di lunedi'", () => {
    // 2026 starts on a Thursday
    expect([settimanaDelMese(2026, 1), settimanaDelMese(2026, 2)]).toEqual([1, 5])
  })

  it("dal quinto setup i colori tornano con un altro segno", () => {
    const rigs = Array.from({ length: 5 }, (_, i) => ({
      id: i + 1,
      title: `S${i + 1}`,
      slot: i,
      scale: null,
    }))
    const setup = setupPerId(rigs)
    expect(setup(5).colore).toBe(setup(1).colore)
    expect(setup(5).forma(0, 0, 1)).not.toBe(setup(1).forma(0, 0, 1))
    expect(setup(null).nome).toBe("Setup non disponibile")
  })

  it("il periodo a parole: un anno lontano si nomina", () => {
    const con = (year: number | null, compare: number | null) =>
      periodo({ ...LETTE, chosen: { site: 1, year, compare, rig: null } })
    expect(con(2026, 2023)).toEqual({ scritto: "2026", quando: "nel 2026", accanto: "nel 2023" })
    expect(con(2026, null).accanto).toBe("")
    expect(con(null, null).quando).toBe("2025–2026")
  })

  it("una notte, una mediana, una pila", () => {
    expect(nomeDellaNotte("2026-01-03")).toBe("sab 3 gen")
    const vuota = { rig: 7, median: null, px: null, before: 0.41, before_px: null }
    expect(mediane("eccentricity", vuota, "2026", "2025")).toBe(
      "nessuna notte nel 2026 · 2025 0,41",
    )
    expect([0, 0.5 * H, 9.96 * H, 26.4 * H].map(oreSullaPila)).toEqual(["", "0,5", "10", "26"])
  })

  it("in inglese una notte ha il suo giorno e il suo mese", async () => {
    await caricaLingua("en")
    usaLingua("en")
    try {
      expect(nomeDellaNotte("2026-01-03")).toBe("Sat 3 Jan")
      expect(nomeDellaNotte("2026-01-03", true)).toBe("Sat 3 Jan 2026")
      const { container } = render(<CalendarioDellAnno dati={LETTE} su={() => undefined} />)
      expect(container.textContent).toContain("MonWedFriSun")
    } finally {
      usaLingua("it")
    }
  })

  it("ogni misura si scrive a modo suo", () => {
    const c = casella({ value: 2.345, good: null })
    const scritta = (m: MisuraDelleStagioni) => testoDellaCasella(m, c)
    expect(scritta("fwhm")).toBe("2,3″")
    expect(scritta("sqm")).toBe("2,35")
    expect(scritta("transparency")).toBe("2")
    expect(testoDellaCasella("nights", casella({ value: 3 }))).toBe("— · 3")
    expect(testoDellaCasella("hours", casella({ value: 7.6 * H }))).toBe("8 h")
    expect(testoDellaCasella("hours", casella({ empty: "not_out" }))).toBe("—")
  })
})
