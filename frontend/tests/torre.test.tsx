// @vitest-environment jsdom
/**
 * La **Torre di controllo** (tavola `Torre di controllo`; contratto `notte-col-plugin.md` par. 8): una
 * scheda per setup, i grafici dentro la scheda, il diario, e il tondo nella testa. Solo lettura.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import type { EventoTorre, GraficiTorre, SchedaTorre, Torre } from "../src/api/torre"
import {
  evento,
  righeDiario,
  type Serie,
  serieDi,
  statoDellaScheda,
  tessere,
  ultimi,
  voceDellaSerie,
} from "../src/TorreDati"
import {
  chiamate,
  disegna,
  impostazioni,
  pulisci,
  rispondi,
  SALUTE,
  scritture,
  SPINA,
  STANOTTE,
  violazioni,
} from "./banco"

afterEach(pulisci)

const EVENTO: EventoTorre = {
  at: "2026-12-12T22:41:00+01:00",
  kind: "istruzione_fallita",
  level: "errore",
  object: "NGC 7000",
  instruction: "Centra",
  reason: "Plate solve non riuscito",
  device: null,
  outcome: null,
}

const SCHEDA: SchedaTorre = {
  setup_id: 1,
  name: "FRA400",
  site: "Casa",
  night: "2026-12-12",
  tonight: true,
  state: "shooting",
  since: null,
  heard_at: "2026-12-12T23:42:30+01:00",
  silent_min: null,
  kind: "oggetto",
  object: "M 31",
  plan: {
    ends_at: "2026-12-13T01:20:00+01:00",
    rows: [
      { filter: "L", passband: "L", exposure_s: 300, done: 7, frames: 14, percent: 50 },
      { filter: "Boh", passband: null, exposure_s: 60, done: 0, frames: 4, percent: 0 },
    ],
    done_s: 2100,
    planned_s: 4440,
    percent: 47,
  },
  altitude_deg: 44.68,
  flip_at: "2026-12-13T00:59:00+01:00",
  frames: 12,
  last_frame: {
    at: "2026-12-12T23:37:30+01:00",
    filter: "L",
    passband: "L",
    exposure_s: 300,
    hfr_px: 1.87,
    star_count: 2100,
    guide_rms_arcsec: null,
    guide_ra_arcsec: null,
    guide_dec_arcsec: null,
    sensor_temp_c: -10,
  },
  next: [
    { at: "2026-12-13T00:59:00+01:00", kind: "flip", object: null },
    { at: "2026-12-13T01:24:00+01:00", kind: "block", object: "M 42" },
    { at: "2026-12-13T07:11:00+01:00", kind: "end", object: null },
  ],
  objects: [
    { name: "NGC 7000", frames: 5, exposure_s: 1500 },
    { name: "M 31", frames: 7, exposure_s: 2100 },
  ],
  exposure_s: 3600,
  last_error: EVENTO,
  last_warning: null,
}

const FERMA: SchedaTorre = {
  ...SCHEDA,
  setup_id: 2,
  name: "RedCat 51",
  state: "finished",
  since: "2026-12-12T23:10:00+01:00",
  kind: null,
  object: null,
  plan: null,
  altitude_deg: null,
  flip_at: null,
  next: [],
  last_error: null,
}

const NOTTE: Torre = {
  now: "2026-12-12T23:47:00+01:00",
  night: "2026-12-12",
  tonight: true,
  shooting: 1,
  cards: [SCHEDA, FERMA],
  diary: [
    { ...EVENTO, setup_id: 1 },
    {
      ...EVENTO,
      setup_id: 2,
      at: "2026-12-12T18:20:00+01:00",
      kind: "object",
      level: null,
      object: "M 31",
      instruction: null,
      reason: null,
    },
  ],
}

const GRAFICI: GraficiTorre = {
  altitude: {
    points: [
      { at: "2026-12-12T21:00:00+01:00", x: 0.4, y: 0.2, value: 72 },
      { at: "2026-12-12T23:47:00+01:00", x: 0.6, y: 0.5, value: 45 },
      { at: "2026-12-13T02:00:00+01:00", x: 0.8, y: 0.9, value: 9 },
    ],
    top: 90,
    bottom: 0,
    last: null,
    mean: null,
  },
  limit_y: 2 / 3,
  limit_deg: 30,
  shot_from: 0.4,
  shot_to: 0.6,
  guide: null,
  guide_ra: null,
  guide_dec: null,
  hfr: {
    points: [
      { at: "2026-12-12T21:00:00+01:00", x: 0.4, y: 0.8, value: 1.8 },
      { at: "2026-12-12T21:06:00+01:00", x: 0.45, y: null, value: null },
      { at: "2026-12-12T21:12:00+01:00", x: 0.5, y: 0.2, value: 1.9 },
    ],
    top: 1.92,
    bottom: 1.78,
    last: 1.9,
    mean: 1.85,
  },
  stars: null,
  now_x: 0.6,
  flip_x: 0.7,
  hours: [{ at: "2026-12-12T21:00:00+01:00", x: 0.4 }],
}

const TESTA = { connected: true, working: 1 }

async function apri(
  torre: Torre | null = NOTTE,
  testa: { connected: boolean; working: number } = TESTA,
  indirizzo = "/torre-di-controllo",
) {
  rispondi({
    "/api/v1/tower/head": { stato: 200, corpo: testa },
    "/api/v1/tower/1/charts": { stato: 200, corpo: GRAFICI },
    "/api/v1/tower": torre ? { stato: 200, corpo: torre } : { stato: 500, corpo: {} },
    "/api/v1/settings": { stato: 200, corpo: impostazioni(true) },
    "/api/v1/review": { stato: 200, corpo: { to_confirm: 0 } },
    "/api/health": { stato: 200, corpo: SALUTE },
    ...SPINA,
    ...STANOTTE,
  })
  window.history.pushState({}, "", indirizzo)
  return disegna()
}

const setup = (nome: string) => screen.findByRole("region", { name: `Setup ${nome}` })

describe("la Torre di controllo", () => {
  it("una scheda per setup, con cio' che fa adesso e cio' che viene dopo", async () => {
    const { container } = await apri()
    const scheda = await setup("FRA400")
    for (const testo of ["\u25cf in corso", "7/14", "47%", "fine del blocco alle 01:20", "M 42"])
      expect(within(scheda).getByText(testo, { exact: false, selector: "b, span" })).toBeDefined()
    expect(within(scheda).getByText("flip al meridiano")).toBeDefined()
    expect(within(scheda).getByText("Istruzione fallita: Centra")).toBeDefined()
    expect(within(scheda).getByText("nessun avviso")).toBeDefined()
    expect(await violazioni(container)).toEqual([])
    expect(scritture()).toEqual([])
  })

  it("finita la notte la scheda la somma, senza un grafico vuoto da aprire", async () => {
    await apri()
    const scheda = await setup("RedCat 51")
    expect(within(scheda).getByText("2 oggetti · 1 h")).toBeDefined()
    expect(within(scheda).getByText("NGC 7000 · 5 frame · 25 min")).toBeDefined()
    expect(within(scheda).queryByRole("button", { name: /altezza/i })).toBeNull()
    expect(within(scheda).getByRole("button", { name: /hfr/i })).toBeDefined()
  })

  it("il grafico si chiede quando si apre, uno alla volta, e si chiude", async () => {
    await apri()
    const scheda = await setup("FRA400")
    expect(chiamate().some((u) => u.includes("charts"))).toBe(false)
    const altezza = within(scheda).getByRole("button", { name: /altezza/i })
    expect(altezza.getAttribute("aria-expanded")).toBe("false")
    fireEvent.click(altezza)
    await within(scheda).findByRole("img", { name: "Altezza di M 31 stanotte" })
    expect(altezza.getAttribute("aria-expanded")).toBe("true")
    expect(within(scheda).getByText(/limite 30/)).toBeDefined()
    fireEvent.click(within(scheda).getByRole("button", { name: /hfr/i }))
    const hfr = await within(scheda).findByRole("img", { name: "HFR, frame per frame" })
    expect(within(scheda).queryByRole("img", { name: /Altezza di/ })).toBeNull()
    expect(hfr.querySelectorAll("circle").length).toBe(2)
    expect(within(scheda).getByText("ultimo 1,90 px · media 1,85 px")).toBeDefined()
    fireEvent.click(within(scheda).getByRole("button", { name: "Chiudi il grafico" }))
    expect(within(scheda).queryByRole("img", { name: "HFR, frame per frame" })).toBeNull()
  })

  it("una misura mai detta non disegna niente, e lo dice", async () => {
    await apri()
    const scheda = await setup("FRA400")
    fireEvent.click(within(scheda).getByRole("button", { name: /guida/i }))
    expect(await within(scheda).findByText("Niente da disegnare, ancora.")).toBeDefined()
  })

  it("il diario si restringe a un setup", async () => {
    await apri()
    const diario = await screen.findByRole("region", { name: "Diario della notte" })
    expect(within(diario).getAllByRole("listitem").length).toBe(2)
    fireEvent.click(within(diario).getByRole("radio", { name: "RedCat 51" }))
    expect(within(diario).getAllByRole("listitem").length).toBe(1)
    expect(within(diario).getByText("Comincia M 31")).toBeDefined()
  })

  it("pausa e silenzio si dicono in parole", async () => {
    const pausa = { ...SCHEDA, state: "paused" as const, since: "2026-12-12T23:41:00+01:00" }
    const zitto = { ...FERMA, state: "silent" as const, silent_min: 137 }
    await apri({ ...NOTTE, cards: [pausa, zitto] })
    expect(await screen.findByText(/In pausa per la sicurezza dalle 23:41/)).toBeDefined()
    expect(screen.getByText(/Nessuna notizia da 2 h 17\./)).toBeDefined()
  })

  it("di giorno dice che nessuna notte e' in corso", async () => {
    await apri({ ...NOTTE, tonight: false, shooting: 0, cards: [{ ...FERMA, tonight: false }] })
    expect(await screen.findByText("Nessuna notte in corso.")).toBeDefined()
  })

  it("senza notizie dice come collegare il plugin", async () => {
    await apri({ ...NOTTE, night: null, tonight: false, cards: [], diary: [] })
    const via = await screen.findByRole("link", { name: /Apri Impostazioni/ })
    expect(via.getAttribute("href")).toBe("/impostazioni/nina")
    expect(screen.queryByRole("region", { name: "Diario della notte" })).toBeNull()
  })

  it("se non si legge lo dice, con Riprova", async () => {
    await apri(null)
    expect(await screen.findByText("Torre di controllo non disponibile")).toBeDefined()
    expect(screen.getByText("Riprova")).toBeDefined()
  })
})

describe("il tondo nella testa", () => {
  const tondo = () => screen.findByRole("link", { name: /^Torre di controllo/ })

  it("porta alla pagina, con l'anello mentre un setup riprende", async () => {
    await apri(NOTTE, TESTA)
    const t = await tondo()
    expect(t.getAttribute("href")).toBe("/torre-di-controllo")
    expect(t.getAttribute("aria-label")).toBe("Torre di controllo · 1 setup al lavoro")
    expect(t.getAttribute("aria-current")).toBe("page")
    expect(t.querySelector(".al-c-telaio__segno-giro")).not.toBeNull()
    expect(screen.queryByText("Cerca")).toBeNull()
  })

  it("fermo non gira", async () => {
    await apri(NOTTE, { connected: true, working: 0 })
    const t = await tondo()
    expect(t.getAttribute("aria-label")).toBe("Torre di controllo · nessun setup al lavoro")
    expect(t.querySelector(".al-c-telaio__segno-giro")).toBeNull()
  })

  it("senza un computer col plugin non c'e', e Cerca ha la sua parola", async () => {
    await apri(NOTTE, { connected: false, working: 0 })
    await setup("FRA400")
    await waitFor(() => expect(chiamate().some((u) => u.includes("tower/head"))).toBe(true))
    expect(screen.queryByRole("link", { name: /^Torre di controllo/ })).toBeNull()
    expect(screen.getByText("Cerca")).toBeDefined()
  })
})

describe("le parole della Torre", () => {
  const nudo = { ...EVENTO, object: null, instruction: null, reason: null }

  it.each([
    [{ kind: "sequenza_finita", outcome: "completata" }, "Sequenza finita"],
    [{ kind: "sequenza_finita", outcome: "fermata" }, "Sequenza fermata"],
    [{ kind: "istruzione_fallita" }, "Istruzione fallita"],
    [{ kind: "dispositivo_scollegato", device: "montatura" }, "Scollegato: montatura"],
    [{ kind: "dispositivo_scollegato", device: "laser" }, "Scollegato: laser"],
    [{ kind: "di_domani", level: "avviso" }, "Altro avviso"],
    [{ kind: "di_domani", level: "info" }, "Altro evento"],
    [{ kind: "other", level: "errore" }, "Altro errore"],
  ])("%o", (campi, nome) => {
    expect(evento({ ...nudo, ...campi }).nome).toBe(nome)
  })

  it("un codice che l'app non conosce si legge com'e'", () => {
    expect(evento({ ...nudo, kind: "di_domani", reason: "boh" }).sotto).toBe(
      "codice del plugin: di_domani · boh",
    )
  })

  it("cio' che N.I.N.A. non ha detto non e' uno zero", () => {
    const guida = tessere(SCHEDA).find((x) => x.nome === "Guida")
    expect(guida).toMatchObject({ valore: "—", sotto: "non detto da N.I.N.A." })
    const senza = tessere({ ...SCHEDA, last_frame: null, frames: 0 })
    expect(senza.find((x) => x.nome === "HFR")).toMatchObject({ valore: "—", sotto: "" })
  })

  it("la guida ha RA e Dec, se il plugin le dice; se no il totale (Marco 26/12)", () => {
    const f = SCHEDA.last_frame
    if (!f) throw new Error("la scheda ha il suo frame")
    const guida = (campi: Partial<typeof f>) =>
      tessere({ ...SCHEDA, last_frame: { ...f, guide_rms_arcsec: 0.52, ...campi } })[3]
    expect(guida({})).toMatchObject({ valore: "0,52″", sotto: "RMS dell’ultimo frame" })
    expect(guida({ guide_ra_arcsec: 0.38, guide_dec_arcsec: 0.36 })?.sotto).toBe(
      "RA 0,38 · Dec 0,36",
    )
    const g = { points: [], top: 1, bottom: 0, last: 0.38, mean: 0.4 }
    const due = serieDi({ ...GRAFICI, guide_ra: g, guide_dec: { ...g, last: 0.36 } }, "guide")
    expect(due.map((s) => [s.nome, s.tinta])).toEqual([
      ["Dec", "var(--guida-de)"],
      ["RA", "var(--guida-ra)"],
    ])
    expect(voceDellaSerie(due[1] as Serie, (v) => String(v))).toBe("RA: ultimo 0.38 · media 0.4")
    expect(serieDi({ ...GRAFICI, guide: g }, "guide").map((s) => s.nome)).toEqual([undefined])
  })

  it("un avviso non ferma la notte, una pausa si'", () => {
    const avviso = { ...nudo, level: "avviso", kind: "di_domani" }
    const riga = (kind: string) =>
      ultimi({ ...SCHEDA, last_warning: { ...avviso, kind } })[1]?.sotto
    expect(riga("istruzione_fallita")).toBe("la notte va avanti")
    expect(riga("non_sicuro")).toBe("")
  })

  it("il diario dice di chi e' solo con piu' setup, e segna una sequenza fermata", () => {
    const righe = [{ ...nudo, setup_id: 1, kind: "sequenza_finita", outcome: "fermata" }]
    expect(righeDiario(righe, new Map([[1, "FRA400"]]))[0]).toMatchObject({
      sotto: "",
      esito: "inc",
    })
    const due = new Map([
      [1, "FRA400"],
      [2, "RedCat 51"],
    ])
    expect(righeDiario(righe, due)[0]?.sotto).toBe("FRA400")
  })

  it("ogni stato ha la sua parola", () => {
    const stati = [
      "ready",
      "waiting",
      "shooting",
      "paused",
      "silent",
      "closing",
      "finished",
      "stopped",
      "unclosed",
    ] as const
    const parole = stati.map((state) => statoDellaScheda({ ...SCHEDA, state }).testo)
    expect(new Set(parole).size).toBe(stati.length)
  })
})
