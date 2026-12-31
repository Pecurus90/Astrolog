// @vitest-environment jsdom
/**
 * Il **Piano della notte** (tavola v100+v101, Marco 21/12): si apre sul piano automatico, lo si
 * ritocca (Aggiungi, Completa, tasti, Canc, frame per giro) e ogni stato dice il suo.
 */
import { createEvent, fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import type { Evento } from "../src/api/eventi"
import { chiamate, disegna, pulisci, scritture } from "./banco"
import { BLOCCO, PIANO, SOTTO, piano, rispondiPiano } from "./piano-banco"

afterEach(pulisci)

const PAGINA = "/api/v1/stanotte/piano/pagina"

async function apri() {
  window.history.pushState({}, "", "/piano-della-notte")
  await disegna()
}

// The bodies the page sent to the plan's route, in order.
const chieste = () =>
  scritture()
    .filter((s) => s.url.includes(PAGINA))
    .map((s) => s.corpo as Record<string, unknown>)

describe("il Piano della notte", () => {
  it("si apre sul piano automatico del primo setup: proposte, blocco, verdetto", async () => {
    rispondiPiano(PIANO)
    await apri()
    expect(await screen.findByRole("button", { name: /^M 42, 22:00–00:00/ })).toBeTruthy()
    expect(screen.getByText("Cosa si fa stanotte · 2")).toBeTruthy()
    expect(screen.getByText("NGC 2244")).toBeTruthy()
    expect(screen.getByText("notte buona", { exact: false })).toBeTruthy()
    expect(screen.getByText("6 h 10 di posa su 9 h di buio")).toBeTruthy()
    await waitFor(() =>
      expect(chieste()[0]).toMatchObject({ action: "open", setup_id: null, night_id: null }),
    )
  })

  it("la Luna di ogni proposta, per banda, e chi si chiude", async () => {
    rispondiPiano(PIANO)
    await apri()
    expect(await screen.findByText("Luna a 74° · servono 30°", { exact: false })).toBeTruthy()
    // the bands in the rows' order, the narrow one by its filter (board v100 `lunaPill`)
    expect(screen.getByText("Luna a 40° · larga no · Hα 7nm sì", { exact: false })).toBeTruthy()
    expect(screen.getByText("◷ ultime 3 settimane nei mesi buoni")).toBeTruthy()
    expect(screen.getByText("ore di posa senza previsione")).toBeTruthy()
    expect(screen.getByText("✓ nel piano · 22:00–00:00")).toBeTruthy()
  })

  it("Aggiungi chiede al backend di mettere la proposta, e dice quando non c'e' posto", async () => {
    rispondiPiano(PIANO, {
      [`POST ${PAGINA}`]: { stato: 200, corpo: PIANO },
    })
    await apri()
    await screen.findByText("NGC 2244")
    rispondiPiano(PIANO, {
      [`POST ${PAGINA}`]: { stato: 422, corpo: { detail: { code: "no_room" } } },
    })
    const aggiungi = screen.getByRole("link", { name: "Aggiungi NGC 2244 al piano" })
    fireEvent.click(aggiungi)
    const avviso = await screen.findByText(/Stanotte non c’è posto per NGC 2244/)
    // sotto la proposta chiesta (piano-della-notte.md), non in cima alla lista
    const riga = aggiungi.closest("[draggable]")
    expect(riga?.nextElementSibling?.contains(avviso)).toBe(true)
    await waitFor(() => expect(chieste().at(-1)).toMatchObject({ action: "add", project_id: 2 }))
  })

  it.each([
    ["in_plan", "NGC 2244 è già nel piano: allunga o sposta il suo blocco."],
    ["not_up", "Stanotte NGC 2244 non ha un’ora adatta nel tempo libero."],
  ])("Aggiungi rifiutato (%s) dice il suo perché, non «togli un blocco»", async (codice, testo) => {
    rispondiPiano(PIANO)
    await apri()
    await screen.findByText("NGC 2244")
    rispondiPiano(PIANO, {
      [`POST ${PAGINA}`]: { stato: 422, corpo: { detail: { code: codice } } },
    })
    fireEvent.click(screen.getByRole("link", { name: "Aggiungi NGC 2244 al piano" }))
    expect(await screen.findByText(testo)).toBeTruthy()
    expect(screen.queryByText(/togli o accorcia/)).toBeNull()
  })

  it("Completa e Rifai chiedono il loro gesto; Annulla solo quando si puo' tornare", async () => {
    rispondiPiano(PIANO)
    await apri()
    await screen.findByText("Completa il piano")
    expect(screen.queryByText("↶ Annulla")).toBeNull()
    rispondiPiano(piano({ revertible: true }))
    fireEvent.click(screen.getByText("Completa il piano"))
    fireEvent.click(await screen.findByText("↶ Annulla"))
    await waitFor(() =>
      expect(chieste().map((c) => c.action)).toEqual(["open", "complete", "revert"]),
    )
  })

  it("coi tasti il blocco si sposta di 5 minuti col fuso del sito, con Canc si toglie", async () => {
    rispondiPiano(PIANO)
    await apri()
    const b = await screen.findByRole("button", { name: /^M 42, 22:00–00:00/ })
    fireEvent.keyDown(b, { key: "ArrowRight" })
    fireEvent.keyDown(b, { key: "ArrowLeft", shiftKey: true })
    fireEvent.keyDown(b, { key: "Delete" })
    await waitFor(() => expect(chieste()).toHaveLength(4))
    expect(chieste()[1]).toMatchObject({
      action: "put",
      block_id: "b1",
      start: "2026-12-21T22:05:00+01:00",
      end: "2026-12-22T00:05:00+01:00",
    })
    expect(chieste()[2]).toMatchObject({ start: "2026-12-21T21:45:00+01:00" })
    expect(chieste()[3]).toMatchObject({ action: "remove", block_id: "b1" })
  })

  it("aperto, il blocco dice il conto e cambia i frame per giro di stanotte", async () => {
    rispondiPiano(PIANO)
    await apri()
    fireEvent.keyDown(await screen.findByRole("button", { name: /^M 42/ }), { key: "Enter" })
    expect(
      await screen.findByText(
        "Hα 7nm 14 × 300 s = 1 h 10 · OIII 7nm 7 × 300 s = 35 min · dither 4 × 34 s · autofocus 1 × 180 s → 1 h 50 · resta vuoto 10 min",
      ),
    ).toBeTruthy()
    const giro = screen.getByRole("group", { name: "Frame per giro" })
    fireEvent.click(within(giro).getByRole("button", { name: "Hα 7nm, un frame in più per giro" }))
    await waitFor(() =>
      expect(chieste().at(-1)).toMatchObject({
        action: "rounds",
        block_id: "b1",
        filter_key: "ha",
        frames: 3,
      }),
    )
    expect(screen.getByText("dalle ore da riprendere · solo per stanotte")).toBeTruthy()
  })

  it("sotto l'ora il conto dice i minuti veri, non «< 6 min»", async () => {
    const corto = {
      ...BLOCCO.count,
      rows: [{ filter: "SII", passband: "SII", frames: 1, exposure_s: 300, length_s: 300 }],
      dither: null,
      autofocus: null,
      used_s: 300,
      idle_s: 0,
    }
    rispondiPiano(piano({ blocks: [{ ...BLOCCO, count: corto }] }))
    await apri()
    fireEvent.keyDown(await screen.findByRole("button", { name: /^M 42/ }), { key: "Enter" })
    expect(await screen.findByText("SII 1 × 300 s = 5 min → 5 min")).toBeTruthy()
  })

  it("il conto dice quanti cambi di filtro, come la tavola (`contoP`)", async () => {
    const cambi = (n: number) => ({
      ...BLOCCO.count,
      rows: [{ filter: "SII", passband: "SII", frames: 1, exposure_s: 300, length_s: 300 }],
      dither: null,
      autofocus: null,
      filter_change: { n, s: 8 },
      used_s: 300 + n * 8,
      idle_s: 0,
    })
    rispondiPiano(piano({ blocks: [{ ...BLOCCO, count: cambi(10) }] }))
    await apri()
    fireEvent.keyDown(await screen.findByRole("button", { name: /^M 42/ }), { key: "Enter" })
    expect(await screen.findByText(/· filtro 10 × 8 s →/)).toBeTruthy()
  })

  it("il + dei frame per giro si ferma al tetto dell'API", async () => {
    rispondiPiano(piano({ rounds_max: 2 }))
    await apri()
    fireEvent.keyDown(await screen.findByRole("button", { name: /^M 42/ }), { key: "Enter" })
    const giro = await screen.findByRole("group", { name: "Frame per giro" })
    const piu = within(giro).getByRole("button", { name: "Hα 7nm, un frame in più per giro" })
    expect(piu.getAttribute("aria-disabled")).toBe("true")
    const prima = chieste().length
    fireEvent.click(piu)
    expect(chieste()).toHaveLength(prima)
  })

  it("frame per giro cambiati per stanotte: lo dice l'editor", async () => {
    rispondiPiano(piano({ blocks: [{ ...BLOCCO, rounds_changed: true }] }))
    await apri()
    fireEvent.keyDown(await screen.findByRole("button", { name: /^M 42/ }), { key: "Enter" })
    expect(await screen.findByText("cambiati per stanotte: il progetto non cambia")).toBeTruthy()
  })

  it("la Luna in conflitto dice che e' la banda larga a chiederla", async () => {
    const conflitto = {
      kind: "moon" as const,
      at: null,
      other: null,
      moon_deg: 40,
      need_deg: 60,
      altitude_deg: null,
    }
    rispondiPiano(piano({ blocks: [{ ...BLOCCO, conflicts: [conflitto] }] }))
    await apri()
    expect(
      (await screen.findAllByText("Luna a 40°: in banda larga servono 60°.")).length,
    ).toBeGreaterThan(0)
  })

  it("sopra il bordo alto del sito: il conflitto e il perche' dell'ora lo dicono", async () => {
    const at = "2026-12-21T21:38:00+01:00"
    const sopra = { kind: "ceiling" as const, at, altitude_deg: 30 }
    const conflitto = { ...sopra, other: null, moon_deg: null, need_deg: null }
    const perche = { ...sopra, first: [], then: [] }
    rispondiPiano(piano({ blocks: [{ ...BLOCCO, conflicts: [conflitto], why: [perche] }] }))
    await apri()
    expect((await screen.findAllByText("Sopra il bordo alto dalle 21:38.")).length).toBeGreaterThan(
      0,
    )
    expect(screen.getByText("sale sopra il bordo alto alle 21:38")).toBeTruthy()
  })

  it("la linea del tempo: striscia della ripresa, legenda, colori dei filtri e del progetto", async () => {
    rispondiPiano(PIANO)
    await apri()
    const blocco = await screen.findByRole("button", { name: /^M 42/ })
    const ripresa = document.querySelectorAll(".al-piano__strato-7")
    expect([...ripresa].map((x) => x.getAttribute("data-k"))).toEqual(["larga", "stretta"])
    expect(screen.getByText("banda larga")).toBeTruthy()
    expect(screen.getByText("consigliata banda stretta")).toBeTruthy()
    const pezzi = blocco.querySelectorAll<HTMLElement>(".al-piano__riga-38 > .al-comune__blocco-7")
    expect([...pezzi].map((x) => x.style.getPropertyValue("--piano-w"))).toEqual([
      "66.67%",
      "33.33%",
    ])
    expect(blocco.style.getPropertyValue("--piano-colore")).toBe("var(--setup-2)")
    expect(screen.getByText("transita 23:30")).toBeTruthy()
  })

  it("nel blocco il nome va a capo, i filtri stanno su una riga coi puntini, come la tavola", async () => {
    rispondiPiano(PIANO)
    await apri()
    const blocco = await screen.findByRole("button", { name: /^M 42/ })
    const nome = blocco.querySelector(".al-piano__blocco-19")!
    expect(nome.classList.contains("al-testo--una-riga")).toBe(false)
    const filtri = within(blocco).getByText("Hα 7nm 1 h 10 · OIII 7nm 35 min")
    expect(filtri.classList.contains("al-testo--una-riga")).toBe(true)
  })

  it("testi brevi come il resto dell'app (Marco 21/12)", async () => {
    const scende = {
      kind: "setting" as const,
      at: "2026-12-21T23:30:00+01:00",
      first: [],
      then: [],
      altitude_deg: 30,
    }
    rispondiPiano(piano({ blocks: [{ ...BLOCCO, why: [scende] }] }))
    await apri()
    expect(await screen.findByText(/^Prima chi si chiude\. \+\d+% per gli scarti\.$/)).toBeTruthy()
    expect(screen.getByText("Ore fisse, poi chi scende prima.")).toBeTruthy()
    expect(screen.getByText("Cambiato il piano? Rigenera la sequenza in N.I.N.A.")).toBeTruthy()
    expect(screen.getByText("scende sotto 30° alle 23:30")).toBeTruthy() // glifo-ok: degree
  })

  it("la durata del blocco non va a capo; un blocco stretto mostra solo icona e nome", async () => {
    rispondiPiano(PIANO)
    await apri()
    const largo = await screen.findByRole("button", { name: /^M 42/ })
    expect(within(largo).getByText("2 h").classList.contains("al-testo--di-fila")).toBe(true)
    pulisci()
    // 22:00-23:30 is 9.4% of the 16-hour axis: room for the icon and the name only
    const stretto = { ...BLOCCO, end: "2026-12-21T23:30:00+01:00" }
    rispondiPiano(piano({ blocks: [stretto] }))
    await apri()
    const blocco = await screen.findByRole("button", { name: /^M 42/ })
    expect(within(blocco).queryByText("2 h")).toBeNull()
    expect(within(blocco).queryByText("Hα 7nm 1 h 10 · OIII 7nm 35 min")).toBeNull()
    expect(blocco.querySelector(".al-piano__blocco-21")).toBeNull()
    expect(blocco.getAttribute("title")).toContain("Hα 7nm 1 h 10")
  })

  it("nelle proposte il nome non si spezza, la riga va a capo prima del setup", async () => {
    rispondiPiano(PIANO)
    await apri()
    const nome = await screen.findByText("NGC 2244")
    expect(nome.textContent).toBe("NGC 2244")
    expect(nome.classList.contains("al-testo--di-fila")).toBe(false)
  })

  it("senza transito nel blocco nessun «transita»; il setup accanto a ogni proposta", async () => {
    rispondiPiano(piano({ blocks: [{ ...BLOCCO, transit: null }] }))
    await apri()
    await screen.findByRole("button", { name: /^M 42/ })
    expect(screen.queryByText(/transita/)).toBeNull()
    const proposte = screen.getByRole("region", { name: "Cosa si fa stanotte" })
    expect(within(proposte).getAllByText("· Rifrattore 80", { exact: false }).length).toBe(2)
  })

  it("la linea «adesso» sta all'ora del browser, solo dentro l'asse", async () => {
    const vero = Date.now
    Date.now = () => Date.parse("2026-12-21T22:40:00+01:00")
    try {
      rispondiPiano(PIANO)
      await apri()
      expect(await screen.findByText("adesso 22:40")).toBeTruthy()
    } finally {
      Date.now = vero
    }
  })

  it("trascinando una proposta sulla linea si vede il suo fantasma", async () => {
    rispondiPiano(PIANO)
    await apri()
    const riga = (await screen.findByText("NGC 2244")).closest("[draggable]")!
    const dati = {
      types: ["application/x-astrolog-proposta"],
      setData: () => {},
      getData: () => "2",
    }
    fireEvent.dragStart(riga, { dataTransfer: dati })
    const traccia = document.querySelector(".al-piano__colonna-15")!
    // jsdom's drag events carry no pointer: the page reads clientX as the browser gives it
    const sopra = createEvent.dragOver(traccia, { dataTransfer: dati })
    Object.defineProperty(sopra, "clientX", { value: 0 })
    fireEvent(traccia, sopra)
    expect(document.querySelector(".al-piano__strato-12")).toBeTruthy()
    fireEvent.dragLeave(traccia)
    expect(document.querySelector(".al-piano__strato-12")).toBeNull()
  })

  it("conflitti, tempi da scrivere, perche' dell'ora e la richiesta del plugin", async () => {
    const conflitto = {
      kind: "below" as const,
      at: "2026-12-21T23:10:00+01:00",
      other: null,
      moon_deg: null,
      need_deg: null,
      altitude_deg: 30,
    }
    rispondiPiano(
      piano({
        blocks: [{ ...BLOCCO, conflicts: [conflitto] }],
        missing_times: ["cool_s", "slew_s"],
        requested_at: "2026-12-21T21:12:00+01:00",
        changed_after_request: true,
      }),
    )
    await apri()
    expect(await screen.findByText("1 conflitto", { exact: false })).toBeTruthy()
    expect(screen.getAllByText("Sotto 30° dalle 23:10.").length).toBeGreaterThan(0)
    expect(
      screen.getByText(
        "Scrivi i tempi di Rifrattore 80 in Impostazioni: raffreddamento della camera, puntamento e centratura.",
      ),
    ).toBeTruthy()
    // Marco 21/12: i tempi stanno in Impostazioni › N.I.N.A., la carta di questo setup
    expect(screen.getByRole("link", { name: "Impostazioni ↗" }).getAttribute("href")).toBe(
      "/impostazioni/nina?setup=7",
    )
    expect(screen.getByText("al transito 23:30")).toBeTruthy()
    expect(screen.getByText("✓ Chiesto dal plugin alle 21:12")).toBeTruthy() // fuso del sito
    expect(screen.getByText(/Cambiato dopo la richiesta: rigenera la sequenza/)).toBeTruthy()
  })

  it("un'altra notte della striscia apre il suo piano", async () => {
    rispondiPiano(PIANO)
    await apri()
    const notti = await screen.findByRole("tablist", { name: "Notte" })
    expect(within(notti).getAllByRole("tab")).toHaveLength(7)
    fireEvent.click(within(notti).getAllByRole("tab")[1] as HTMLElement)
    await waitFor(() =>
      expect(chieste().at(-1)).toMatchObject({ action: "open", night_id: "2026-12-22" }),
    )
  })

  it("senza previsione la riga del Meteo lo dice", async () => {
    rispondiPiano(piano({ forecast: "no_forecast", weather: [], verdict: null }))
    await apri()
    expect(await screen.findByText("Previsione non disponibile")).toBeTruthy()
    expect(screen.getByText("? senza previsione")).toBeTruthy()
  })

  it("piano vuoto e nessun progetto alto", async () => {
    rispondiPiano(piano({ blocks: [], parts: [], proposals: [], idle: "none_high" }))
    await apri()
    expect(await screen.findByText("Trascina qui un progetto.")).toBeTruthy()
    expect(screen.getByText(/^Nessun progetto alto più di \d+ gradi stanotte\.$/)).toBeTruthy()
  })

  it.each([
    ["no_hours", "Nessun progetto ha ore da riprendere."],
    ["too_short", "Stanotte nessun progetto raggiunge la durata minima sopra l'altezza."],
    ["no_dark", "Nessun buio stanotte."],
    ["covered", "Nessun progetto fuori dagli ostacoli del sito stanotte."],
  ] as const)("senza proposte dice il motivo vero: %s (Issue #178)", async (idle, frase) => {
    rispondiPiano(piano({ blocks: [], parts: [], proposals: [], idle }))
    await apri()
    expect(await screen.findByText(frase)).toBeTruthy()
    expect(screen.queryByText(/^Nessun progetto alto/)).toBeNull()
  })

  it("un progetto fuori dal piano dice perche', e non passa per basso (Issue #169)", async () => {
    rispondiPiano(
      piano({
        blocks: [],
        parts: [],
        proposals: [],
        left_out: [
          { project_id: 1, name: "M 42", kind: "no_goal" },
          { project_id: 2, name: "M 31", kind: "no_framing" },
          { project_id: 3, name: "M 81", kind: "no_filter" },
        ],
      }),
    )
    await apri()
    const carta = await screen.findByRole("region", { name: "Cosa si fa stanotte" })
    for (const frase of [
      "M 42 è fuori dal piano: mancano le ore dell’obiettivo.",
      "M 31 è fuori dal piano: manca l’inquadratura.",
      "M 81: una riga senza filtro su un setup con ruota, N.I.N.A. userà il filtro montato.",
    ])
      expect(within(carta).getByText(frase)).toBeTruthy()
    expect(screen.queryByText(/^Nessun progetto alto/)).toBeNull()
  })

  it("senza progetti aperti la pagina intera: la notte, il Planner, la linea vuota", async () => {
    const vuoto = piano({
      setups: [{ setup_id: 7, blocks: null, name: "Rifrattore 80", sub_line: SOTTO }],
      has_projects: false,
      blocks: [],
      parts: [],
      proposals: [],
      can_compose: false,
      missing_times: [],
      totals: { dark_s: 32400, planned_s: 0, overhead_s: 0, free_s: 32400, flat: false },
    })
    rispondiPiano(vuoto)
    await apri()
    expect(await screen.findByText("Nessun progetto ancora.")).toBeTruthy()
    expect(screen.getByRole("link", { name: "Apri il Planner" })).toBeTruthy()
    expect(screen.getByText("Trascina qui un progetto.")).toBeTruthy()
    expect(screen.getByText("Nessun blocco")).toBeTruthy()
    expect(screen.getByText("notte buona", { exact: false })).toBeTruthy()
    // the board keeps the setup's dropdown and its line; no ask for times of a setup
    expect(screen.getByRole("combobox", { name: "Setup" })).toBeTruthy()
    expect(screen.getByText(SOTTO)).toBeTruthy()
    expect(screen.queryByText(/Scrivi i tempi/)).toBeNull()
    expect(screen.getByText("avvio, cambi, flip, chiusura")).toBeTruthy()
    const completa = screen.getByText("Completa il piano")
    expect(completa.getAttribute("aria-disabled")).toBe("true")
    // board `az.bg` card2 and `az.fg` muted: the sheet's tenue button
    expect(completa.classList.contains("al-bottone--tenue")).toBe(true)
  })

  it("senza buio: la linea e le proposte lo dicono, i totali pure", async () => {
    rispondiPiano(
      piano({
        axis: null,
        sky_bands: [],
        moon: null,
        shooting: [],
        blocks: [],
        parts: [],
        proposals: [],
        can_compose: false,
        has_dark: false,
        totals: { dark_s: 0, planned_s: 0, overhead_s: 0, free_s: 0, flat: false },
      }),
    )
    await apri()
    expect((await screen.findAllByText("Nessun buio stanotte.")).length).toBe(2)
    expect(screen.getByText(/^Nessun buio ·/)).toBeTruthy()
    expect(screen.getByText("avvio, cambi, flip, chiusura")).toBeTruthy()
  })

  it("il sottotitolo della notte nomina il setup anche se e' uno solo", async () => {
    rispondiPiano(PIANO)
    await apri()
    expect(await screen.findByText("lunedì 21 dicembre · Rifrattore 80")).toBeTruthy()
  })

  it("il setup nella tendina coi blocchi del suo piano, anche se e' uno solo", async () => {
    rispondiPiano(
      piano({ setups: [{ setup_id: 7, blocks: 4, name: "Rifrattore 80", sub_line: SOTTO }] }),
    )
    await apri()
    const tendina = await screen.findByRole("combobox", { name: "Setup" })
    expect(within(tendina).getByRole("option").textContent).toBe("Rifrattore 80 · 4 blocchi")
  })

  it("filtri larghi con la Luna: da quando e' consigliata la banda stretta", async () => {
    rispondiPiano(PIANO)
    await apri()
    expect(await screen.findByText("dalle 23:45 consigliata banda stretta")).toBeTruthy()
    const tutta = PIANO.proposals.map((p) => (p.narrow_from ? { ...p, narrow_all_night: true } : p))
    pulisci()
    rispondiPiano(piano({ proposals: tutta }))
    await apri()
    expect(await screen.findByText("tutta la notte consigliata banda stretta")).toBeTruthy()
  })

  it("il segno della pillola Luna e i bottoni del piano vengono dall'API", async () => {
    const [prima, seconda] = PIANO.proposals
    rispondiPiano(
      piano({
        can_compose: false,
        proposals: [{ ...(prima as (typeof PIANO.proposals)[number]), moon_ok: false }, seconda!],
      }),
    )
    await apri()
    const pillola = await screen.findByText("Luna a 74° · servono 30°", { exact: false })
    expect(pillola.textContent).not.toMatch(/^✓/) // moon_ok false: not the green sign
    expect(screen.getByText("Rifai il piano").getAttribute("aria-disabled")).toBe("true")
  })

  it("coi tempi non scritti Avvio e Chiusura dicono i passi senza ora", async () => {
    const senza = (kind: "start" | "close", step: "cool" | "park") => ({
      kind,
      start: "2026-12-21T22:00:00+01:00",
      end: "2026-12-21T22:00:00+01:00",
      written: false,
      steps: [{ step, s: null, n: null }],
    })
    rispondiPiano(piano({ parts: [senza("start", "cool"), senza("close", "park")] }))
    await apri()
    expect(await screen.findByText("Avvio · raffreddamento")).toBeTruthy()
    expect(screen.getByText("Chiusura · park")).toBeTruthy()
    expect(document.querySelectorAll(".al-piano__strato-11")).toHaveLength(0)
  })

  it.each([
    ["bad_rounds", "I frame per giro vanno da 1 a 20."],
    ["nothing_to_undo", "Non c\u{2019}è niente da annullare."],
    ["", "Il piano non ha risposto: riprova."],
  ])("un'azione rifiutata (%s) lo dice in una riga", async (codice, testo) => {
    rispondiPiano(PIANO)
    await apri()
    await screen.findByRole("button", { name: /^M 42/ })
    const rifiuto = codice
      ? { stato: 422, corpo: { detail: { code: codice } } }
      : { stato: 500, corpo: { detail: "x" } }
    rispondiPiano(PIANO, { [`POST ${PAGINA}`]: rifiuto })
    fireEvent.click(screen.getByText("Rifai il piano"))
    expect(await screen.findByText(testo)).toBeTruthy()
  })

  it("senza sito lo dice e porta a sceglierlo", async () => {
    rispondiPiano(PIANO, {
      [`POST ${PAGINA}`]: { stato: 422, corpo: { detail: { code: "no_active_site" } } },
    })
    await apri()
    expect(await screen.findByText("Serve un sito: il piano dipende da dove sei.")).toBeTruthy()
    expect(screen.getByRole("link", { name: "Seleziona il sito" })).toBeTruthy()
  })

  it("se AstroLog non risponde, lo dice con Riprova", async () => {
    rispondiPiano(PIANO, { [`POST ${PAGINA}`]: { stato: 500, corpo: { detail: "x" } } })
    await apri()
    expect(await screen.findByText("Il piano non si carica")).toBeTruthy()
    expect(
      screen.getByText(
        "AstroLog non risponde. Il piano di stanotte resta salvato e il plugin legge l’ultimo che ha chiesto: riprova fra poco.",
      ),
    ).toBeTruthy()
    expect(screen.getByRole("button", { name: "Riprova" })).toBeTruthy()
    // one ask only: no retry before the error shows
    expect(chieste()).toHaveLength(1)
  })

  it("un tempo scritto dal rimando rifa' il piano al ritorno, anche entro il minuto", async () => {
    const notte = { auto: {}, from_profile: {}, measured: {}, rig_id: 7, slew_s: null }
    rispondiPiano(piano({ missing_times: ["slew_s"] }), {
      "GET /api/v1/settings/setup/night": {
        stato: 200,
        corpo: {
          setups: [{ id: 7, name: "Rifrattore 80", sub_line: SOTTO }],
          limits: {},
          auto: { start_event: "civil", end_event: "civil", sky_flat_sun_deg: -10 },
        },
      },
      "GET /api/v1/settings/setup/7/night": { stato: 200, corpo: notte },
      "PUT /api/v1/settings/setup/7/night": { stato: 200, corpo: { ...notte, slew_s: 120 } },
      "GET /api/v1/settings/nina/cameras": { stato: 200, corpo: { cameras: [] } },
      "GET /api/v1/settings/nina/computers": {
        stato: 200,
        corpo: { needs_key: true, addresses: [], computers: [] },
      },
    })
    await apri()
    fireEvent.click(await screen.findByRole("link", { name: "Impostazioni ↗" }))
    const carta = await screen.findByRole("region", { name: "Piano della notte" })
    const campo = await within(carta).findByLabelText("Puntamento e centratura, in secondi")
    fireEvent.change(campo, { target: { value: "120" } })
    fireEvent.blur(campo)
    await waitFor(() => expect(scritture().some((s) => s.metodo === "PUT")).toBe(true))
    const prima = chieste().length
    window.history.back()
    await waitFor(() => expect(chieste().length).toBeGreaterThan(prima))
  })
})

describe("gli eventi di stanotte", () => {
  const passaggio = (id: string, at: string, altro: Partial<Evento> = {}) => ({
    id,
    type: "satellite",
    at,
    starts_at: at,
    ends_at: at,
    body: "moon",
    everyday: false,
    moments: [],
    shadows: [],
    satellite: { name: "iss", inside: true, duration_s: 0.8 },
    ...altro,
  })
  const eventi = (righe: unknown[], site = "Casa", status = "ok") => ({
    "/api/v1/planner/events": {
      stato: 200,
      corpo: {
        state: "ready",
        site,
        events: righe,
        orbits: { status, kept: status === "ok", source: "CelesTrak" },
      },
    },
  })
  const carta = () => screen.findByRole("region", { name: "Eventi di stanotte" })

  it("solo quelli fra tramonto e alba del piano, e uno porta agli Eventi del Planner", async () => {
    const mattina = {
      kind: "day" as const,
      starts_at: "2026-12-22T07:50:00+01:00",
      ends_at: "2026-12-22T08:30:00+01:00",
      judged: false,
    }
    rispondiPiano(
      piano({ sky_bands: [...PIANO.sky_bands, mattina] }),
      eventi([
        passaggio("pomeriggio", "2026-12-21T14:00:00.000+01:00"),
        // on the axis, whose margins reach into the day
        passaggio("prima del tramonto", "2026-12-21T16:40:00.000+01:00"),
        passaggio("dopo l'alba", "2026-12-22T08:10:00.000+01:00"),
        passaggio("notte", "2026-12-22T03:41:12.000+01:00"),
        // begun before sunset, still there
        passaggio("lungo", "2026-12-21T15:00:00.000+01:00", {
          ends_at: "2026-12-21T17:00:00.000+01:00",
        }),
        passaggio("spesso", "2026-12-22T04:00:00.000+01:00", { everyday: true }),
        passaggio("domani", "2026-12-22T20:00:00.000+01:00"),
      ]),
    )
    await apri()
    const righe = within(await carta()).getAllByRole("link")
    expect(righe.map((r) => r.getAttribute("href"))).toEqual([
      "/planner?evento=notte",
      "/planner?evento=lungo",
    ])
    expect(righe[0]?.textContent).toContain("ISS sulla Luna")
    expect(righe[0]?.textContent).toContain("03:41:12")
    expect(righe[0]?.textContent).toContain("durata 0,8 s")
  })

  it("nessuno: lo dice", async () => {
    rispondiPiano(PIANO, eventi([]))
    await apri()
    expect(within(await carta()).getByText("Nessun evento stanotte.")).toBeTruthy()
  })

  it("senza orbite dice che i transiti non ci sono, non che non passa niente", async () => {
    rispondiPiano(PIANO, eventi([], "Casa", "unreachable"))
    await apri()
    within(await carta()).getByText("Orbite dei satelliti non scaricate: niente transiti.")
  })

  it("gli eventi di un altro sito non si mostrano", async () => {
    rispondiPiano(PIANO, eventi([passaggio("n", "2026-12-22T03:41:12.000+01:00")], "Montagna"))
    await apri()
    await screen.findByText("NGC 2244")
    await waitFor(() => expect(chiamate().some((u) => u.endsWith("/planner/events"))).toBe(true))
    await new Promise((fatto) => setTimeout(fatto, 50))
    expect(screen.queryByText("Eventi di stanotte")).toBeNull()
  })
})
