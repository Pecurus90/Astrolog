// @vitest-environment jsdom
/**
 * La **Torre di controllo** (tavola `Torre di controllo`; contratto `notte-col-plugin.md` par. 8): una
 * scheda per setup, i grafici dentro la scheda, il diario, e il tondo nella testa. Solo lettura.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import type { EventoTorre, GraficiTorre, SchedaTorre, Torre } from "../src/api/torre"
import {
  adesso,
  didascalia,
  evento,
  frameFinora,
  righeDiario,
  type Serie,
  serieDi,
  statoDellaScheda,
  tessere,
  ultimi,
  voceDellaSerie,
} from "../src/TorreDati"
import { righeAttrezzatura, titoloAttrezzatura } from "../src/TorreAttrezzatura"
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
  hfr_px: null,
  position: null,
  clock_error_s: null,
  clock_precision_s: null,
  clock_vote: null,
  clock_unreliable: [],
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
    background_adu: 1240,
  },
  live: false,
  closed_at: null,
  waits_until: null,
  star_lost_at: null,
  exposure: null,
  guide: null,
  focus: null,
  gear: null,
  gear_at: null,
  picture: null,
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
  offline_min: null,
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
  background: null,
  focus: null,
  focus_x: [],
  now_x: 0.6,
  flip_x: 0.7,
  hours: [{ at: "2026-12-12T21:00:00+01:00", x: 0.4 }],
}

const TESTA = { connected: true, working: 1 }

async function apri(
  torre: Torre | null = NOTTE,
  testa: { connected: boolean; working: number } = TESTA,
  indirizzo = "/torre-di-controllo",
  grafici: GraficiTorre = GRAFICI,
) {
  rispondi({
    "/api/v1/tower/1/picture": { stato: 200, corpo: {} },
    "/api/v1/tower/head": { stato: 200, corpo: testa },
    "/api/v1/tower/1/charts": { stato: 200, corpo: grafici },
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

const VIVA: SchedaTorre = {
  ...SCHEDA,
  live: true,
  exposure: { exposure_s: 300, elapsed_s: 186.4, filter: "Ha", binning: 1 },
  guide: { phase: "guida", rms_arcsec: 0.52, ra_arcsec: 0.38, dec_arcsec: 0.36 },
  focus: {
    at: "2026-12-12T23:05:00+01:00",
    position: 14820,
    hfr_px: 1.86,
    r2: 0.98,
    filter: "L",
    temp_c: 4,
  },
  gear: {
    camera_temp_c: -10,
    cooler_pct: 48,
    mount: "insegue",
    side: "est",
    dew_margin_c: 4.1,
    dew_risk: false,
    disk_free_gb: 412.3,
    disk_short: false,
    roof: "aperto",
    safe: true,
  },
  gear_at: "2026-12-12T23:46:50+01:00",
}
const CURVA: GraficiTorre["focus"] = {
  at: "2026-12-12T23:05:00+01:00",
  points: [
    { x: 0, y: 0.1, position: 14700, hfr: 2.4 },
    { x: 0.5, y: 0.9, position: 14800, hfr: 1.9 },
    { x: 1, y: 0.4, position: 14900, hfr: 2 },
  ],
  top: 2.48,
  bottom: 1.83,
  chosen: 14820,
  chosen_x: 0.6,
  r2: 0.98,
}

describe("la Torre dal vivo", () => {
  const riga = (c: Partial<SchedaTorre>) =>
    righeAttrezzatura({ ...VIVA, ...c }).map((r) => [r.nome, r.esito])
  const gear = (campi: Partial<NonNullable<SchedaTorre["gear"]>>) =>
    riga({ gear: { ...(VIVA.gear as NonNullable<SchedaTorre["gear"]>), ...campi } })

  it("posa in corso, guida, fuoco, fondo e attrezzatura stanno nella scheda", async () => {
    const { container } = await apri({ ...NOTTE, cards: [VIVA] })
    const scheda = await setup("FRA400")
    for (const testo of [
      "posa in corso · Ha · 186 s di 300 · fine del blocco alle 01:20",
      "RA 0,38 · Dec 0,36",
      "alle 23:05 · R² 0,98",
      "1240 ADU",
      "Attrezzatura",
      "camera \u{2212}10,0 °C · raffreddamento 48%",
      "montatura in inseguimento · lato est",
      "rugiada: 4,1 °C di margine",
      "disco: 412 GB liberi",
      "tetto aperto",
      "sicurezza: tutto a posto",
      "12 frame · ultimo alle 23:37 · L",
    ])
      expect(within(scheda).getByText(testo)).toBeDefined()
    expect(await violazioni(container)).toEqual([])
    expect(scritture()).toEqual([])
  })

  it("il fuoco apre la sua curva, con la posizione scelta", async () => {
    const con = { ...GRAFICI, focus: CURVA, focus_x: [0.42] }
    await apri({ ...NOTTE, cards: [VIVA] }, TESTA, "/torre-di-controllo", con)
    const scheda = await setup("FRA400")
    fireEvent.click(within(scheda).getByRole("button", { name: /^Fuoco/ }))
    const curva = await within(scheda).findByRole("img", { name: "Ultimo autofocus" })
    expect(curva.querySelectorAll("circle").length).toBe(3)
    expect(within(scheda).getByText("3 punti · R² 0,98")).toBeDefined()
    expect(within(scheda).getByText(/^posizione scelta 14/)).toBeDefined()
    fireEvent.click(within(scheda).getByRole("button", { name: /^HFR/ }))
    const hfr = await within(scheda).findByRole("img", { name: "HFR, frame per frame" })
    expect(within(hfr).getByText("fuoco")).toBeDefined()
  })

  it("fuori linea, stella persa e tutti muti si dicono in parole", async () => {
    const muta = { ...VIVA, state: "offline" as const, live: false, silent_min: 14 }
    const persa = { ...VIVA, setup_id: 2, star_lost_at: "2026-12-12T23:45:00+01:00" }
    await apri({ ...NOTTE, offline_min: 9, cards: [muta, persa] })
    expect(await screen.findByText(/Nessuno stato da 14 min\./)).toBeDefined()
    expect(screen.getByText(/Stella di guida persa alle 23:45/)).toBeDefined()
    expect(screen.getByText("Nessun setup risponde da 9 min.")).toBeDefined()
    expect(screen.getByText("Attrezzatura alle 23:46")).toBeDefined()
  })

  it("N.I.N.A. chiuso si dice con la sua ora, al posto dell'ultima notizia", async () => {
    await apri({ ...NOTTE, cards: [{ ...FERMA, closed_at: "2026-12-13T05:41:00+01:00" }] })
    expect(await screen.findByText("N.I.N.A. chiuso alle 05:41")).toBeDefined()
    expect(screen.queryByText(/ultima notizia/)).toBeNull()
  })

  it("la riga di adesso: posa, fuoco, attesa, niente", () => {
    const posa = VIVA.exposure
    if (!posa) throw new Error("la scheda ha la sua posa")
    const con = (e: Partial<typeof posa>) => adesso({ ...VIVA, exposure: { ...posa, ...e } })
    expect(con({ elapsed_s: null, binning: 2 })).toBe("posa in corso · Ha · 300 s · bin 2")
    expect(con({ exposure_s: null })).toBe("fuoco o centratura in corso")
    expect(adesso({ ...VIVA, waits_until: "2026-12-12T23:50:00+01:00" })).toBe(
      "aspetta fino alle 23:50",
    )
    expect(adesso({ ...VIVA, exposure: null })).toBe("")
    expect(frameFinora({ ...VIVA, last_frame: null })).toBe("")
  })

  it("la guida di adesso vince sull'ultimo frame", () => {
    const guida = (c: Partial<SchedaTorre>) => tessere({ ...VIVA, ...c })[3]
    const g = { rms_arcsec: null, ra_arcsec: null, dec_arcsec: null }
    const persa = { guide: { ...g, phase: "stella_persa" } }
    expect(guida({ ...persa, star_lost_at: "2026-12-12T23:45:00+01:00" })).toMatchObject({
      valore: "stella persa",
      sotto: "dalle 23:45",
      esito: "no",
    })
    expect(guida(persa)?.sotto).toBe("")
    expect(guida({ guide: { ...g, phase: "calibra" } })?.valore).toBe("calibra")
    expect(guida({ guide: { ...g, phase: "di_domani" } })?.valore).toBe("di_domani")
    expect(guida({ guide: { ...g, phase: null, rms_arcsec: 0.5 } })).toMatchObject({
      valore: "0,50″",
      sotto: "RMS degli ultimi passi",
    })
  })

  it("il fuoco senza rapporto o mai fatto non inventa numeri", () => {
    const fuoco = (c: Partial<SchedaTorre>) => tessere({ ...VIVA, ...c })[4]
    expect(fuoco({ focus: null })).toEqual({
      nome: "Fuoco",
      valore: "—",
      sotto: "nessuno stanotte",
    })
    const f = VIVA.focus as NonNullable<SchedaTorre["focus"]>
    expect(fuoco({ focus: { ...f, r2: null } })?.sotto).toBe("alle 23:05")
  })

  it("l'attrezzatura si segna solo quando conta", () => {
    expect(gear({}).map((r) => r[1])).toEqual(["ok", "ok", "ok", "ok", "ok", "ok"])
    const male = {
      mount: "parcheggiata",
      side: null,
      dew_risk: true,
      disk_short: true,
      roof: "chiuso",
      safe: false,
    }
    expect(gear(male)).toEqual([
      ["camera \u{2212}10,0 °C · raffreddamento 48%", "ok"],
      ["montatura parcheggiata", "inc"],
      ["rugiada possibile: 4,1 °C di margine", "inc"],
      ["disco: 412 GB liberi, non bastano per stanotte", "no"],
      ["tetto chiuso", "inc"],
      ["sicurezza: non sicuro", "inc"],
    ])
    expect(gear({ roof: "errore" })[4]).toEqual(["tetto in errore", "no"])
    expect(gear({ roof: "di_domani" })[4]?.[0]).toBe("tetto di_domani")
    // finita la notte, parcheggiata e chiuso sono come devono
    const g = { ...(VIVA.gear as NonNullable<SchedaTorre["gear"]>), ...male }
    const finita = riga({ state: "finished", gear: g })
    expect([finita[1]?.[1], finita[4]?.[1]]).toEqual([undefined, undefined])
  })

  it("senza stato dal vivo resta il sensore dell'ultimo frame; senza niente, nessun blocco", () => {
    expect(riga({ live: false, gear: null })).toEqual([["camera \u{2212}10,0 °C", "ok"]])
    expect(titoloAttrezzatura({ ...SCHEDA })).toBe("Attrezzatura alle 23:37")
    expect(riga({ live: false, gear: null, last_frame: null })).toEqual([])
    const nulla = {
      camera_temp_c: null,
      cooler_pct: null,
      mount: null,
      side: null,
      dew_margin_c: null,
      disk_free_gb: null,
      roof: null,
      safe: null,
    }
    expect(gear(nulla)).toEqual([])
  })

  it("la didascalia dice cio' che si sa della posa", () => {
    const p = { frame_id: "a", at: "2026-12-12T23:44:00+01:00", filter: "Ha", exposure_s: 300 }
    expect(didascalia(p)).toBe("ultimo frame alle 23:44 · Ha · 300 s")
    expect(didascalia({ ...p, filter: null, exposure_s: null })).toBe("ultimo frame alle 23:44")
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
    [{ kind: "star_lost", level: "errore" }, "Stella di guida persa"],
    [{ kind: "guide_back" }, "Guida ripartita"],
    [{ kind: "flip" }, "Flip fatto"],
    [{ kind: "messa_a_fuoco" }, "Messa a fuoco"],
    [{ kind: "nina_chiuso" }, "N.I.N.A. chiuso"],
    [{ kind: "copia_fallita", level: "errore" }, "Copia dei frame fallita"],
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

  it("una messa a fuoco dice il suo HFR e dove si e' fermata", () => {
    const f = { ...nudo, kind: "messa_a_fuoco", hfr_px: 1.86, position: 940 }
    expect(evento(f).sotto).toBe("HFR 1,86 px · posizione 940")
  })

  it("l'orologio dice di quanto sbaglia e per chi l'ora non e' affidabile", () => {
    const o = { ...nudo, kind: "orologio", level: "info" }
    expect(evento(o)).toEqual({ nome: "Orologio del PC non misurato", sotto: "" })
    const buono = { ...o, clock_error_s: -0.2, clock_vote: "buono" }
    expect(evento(buono)).toEqual({
      nome: "Orologio del PC indietro di 0,20 s",
      sotto: "voto buono",
    })
    const male = {
      ...o,
      clock_error_s: 12.4,
      clock_vote: "x",
      clock_unreliable: ["X-1b", "RZ Cas"],
    }
    expect(evento(male)).toEqual({
      nome: "Orologio del PC avanti di 12,40 s",
      sotto: "ora non affidabile per X-1b, RZ Cas",
    })
    const righe = righeDiario(
      [male, buono].map((e) => ({ ...e, setup_id: 1 })),
      new Map(),
    )
    expect(righe.map((r) => r.segno)).toEqual(["!", "●"])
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
      "idle",
      "ready",
      "offline",
      "closed",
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
