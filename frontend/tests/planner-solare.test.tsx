// @vitest-environment jsdom
/**
 * **Planner > Sistema solare** (tavola v139 PlannerSolare2, `sistema-solare.md`): il corpo
 * nell'indirizzo, le domande al backend, i numeri scritti, il Sole di giorno e coi suoi filtri.
 * Il globo WebGL si guarda nel browser: jsdom non lo disegna.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"

import type { CampoDelCorpo, DatiDelCorpo } from "../src/api/solare"
import { giornoDetto, partenza, zonaFra } from "../src/PlannerSolareDati"
import { type Voce, adesso, cambia, chiamate, pulisci, scritture } from "./banco"
import { RIG } from "./banco-planner"
import { apriPlanner } from "./planner-pagina-banco"

beforeEach(() => {
  // only the date: the day words are told from the clock
  vi.useFakeTimers({ toFake: ["Date"], now: new Date("2026-12-29T12:10:00+01:00") })
  vi.stubGlobal(
    "ResizeObserver",
    class {
      readonly #dice: ResizeObserverCallback
      constructor(dice: ResizeObserverCallback) {
        this.#dice = dice
      }
      observe() {
        const contentRect = { width: 900, height: 660 }
        this.#dice([{ contentRect } as ResizeObserverEntry], this as unknown as ResizeObserver)
      }
      disconnect() {}
      unobserve() {}
    },
  )
})
afterEach(() => {
  vi.useRealTimers()
  pulisci()
})

const ORA = "2026-12-29T12:10+01:00"
const momento = (at: string, altitude_deg: number, arcsec: number | null = null) => ({
  at,
  altitude_deg,
  seeing: arcsec === null ? null : { arcsec, level: "go" as const },
})

type Qui = NonNullable<DatiDelCorpo["here"]>
type Volto = NonNullable<DatiDelCorpo["face"]>

const FACCIA: Volto = {
  distance_au: 4.636,
  distance_km: 693570150,
  diameter_arcsec: 42.5,
  flattening: 0.065,
  lit_pct: 99.5,
  elongation_deg: -131,
  meridian_deg: 118.9,
  latitude_deg: -0.47,
  axis_deg: 22.1,
  sun_meridian_deg: 126.9,
  sun_latitude_deg: -0.05,
  bright_limb_deg: 109,
  colongitude_deg: null,
  second_system_deg: 134.8,
  red_spot_deg: 103.2,
  map_east_deg: -31.6,
  moons: [],
}
const QUI: Qui = {
  altitude_deg: -14.6,
  azimuth_deg: 307,
  corrector: false,
  daylight: true,
  best: {
    moment: momento("2026-12-30T03:30+01:00", 58, 1.32),
    starts_at: "2026-12-29T23:33+01:00",
    ends_at: "2026-12-30T07:38+01:00",
    minutes: 485,
    low: false,
  },
  highest: momento("2026-12-30T03:35+01:00", 58),
  seeing_state: "known",
  days: [
    {
      date: "2026-12-29",
      best: momento("2026-12-30T03:30+01:00", 58, 1.32),
      highest: momento("2026-12-30T03:35+01:00", 58),
    },
    { date: "2026-12-30", best: null, highest: momento("2026-12-31T03:30+01:00", 24) },
  ],
  curve: [
    {
      at: "2026-12-29T12:00+01:00",
      altitude_deg: -13,
      floor_deg: 30,
      usable: false,
      seeing_arcsec: null,
    },
    {
      at: "2026-12-30T03:30+01:00",
      altitude_deg: 58,
      floor_deg: 30,
      usable: true,
      seeing_arcsec: 1.32,
    },
    {
      at: "2026-12-30T12:00+01:00",
      altitude_deg: -13,
      floor_deg: 30,
      usable: false,
      seeing_arcsec: null,
    },
  ],
  bands: [],
  red_spot: [{ at: "2026-12-30T07:09+01:00", altitude_deg: 34.8, usable: true }],
  moons: [],
}
const STANOTTE = { night: "2026-12-29", ends_at: "2026-12-30T06:50:00+00:00" }
const GIOVE: DatiDelCorpo = {
  state: "ready",
  body: "jupiter",
  at: ORA,
  site: "Casa",
  timezone: "Europe/Rome",
  min_altitude_deg: 30,
  tonight: { night: "2026-12-29", ends_at: "2026-12-30T06:50:00+00:00" },
  bodies: [
    { key: "sun", altitude_deg: 21.3, usable: false },
    { key: "jupiter", altitude_deg: -14.6, usable: false },
  ],
  face: FACCIA,
  here: QUI,
}
/** Il Sole d'inverno: di giorno, mai sopra la soglia. */
const SOLE: DatiDelCorpo = {
  ...GIOVE,
  body: "sun",
  face: {
    ...FACCIA,
    diameter_arcsec: 1951,
    axis_deg: 3.4,
    latitude_deg: -2.7,
    meridian_deg: 194.9,
  },
  here: {
    ...QUI,
    altitude_deg: 21.3,
    best: {
      moment: momento("2026-12-30T12:05+01:00", 21.4),
      starts_at: "2026-12-30T07:55+01:00",
      ends_at: "2026-12-30T16:35+01:00",
      minutes: 520,
      low: true,
    },
    highest: momento("2026-12-30T12:05+01:00", 21.4),
    seeing_state: "not_visible",
    days: [{ date: "2026-12-29", best: null, highest: momento("2026-12-29T12:10+01:00", 21.4) }],
    curve: [{ at: ORA, altitude_deg: 21.3, floor_deg: 30, usable: false, seeing_arcsec: null }],
    red_spot: [],
  },
}
const CAMPO: CampoDelCorpo = {
  rig_id: 1,
  name: null,
  focal_mm: 2350,
  pixel_um: 2.9,
  focal_ratio: 10,
  scale_arcsec_px: 0.2545,
  width_arcsec: 492.8,
  height_arcsec: 279,
  field: [
    [-246, -139],
    [246, -139],
    [246, 139],
    [-246, 139],
  ],
  diameter_px: 167.06,
  fits: true,
  critical: { ratio: 14.5, reached: false, factor_needed: 1.45 },
  longest_clip_s: 68,
  km_per_px: null,
  mosaic: null,
  filters: [
    { key: "none", wavelength_nm: 400 },
    { key: "ha", wavelength_nm: 656 },
  ],
}

const si = (corpo: unknown): Voce => ({ stato: 200, corpo })

function porte(altre: Record<string, Voce> = {}): Record<string, Voce> {
  return {
    "/planner/bodies/jupiter/frame": si(CAMPO),
    "/planner/bodies/sun/frame": si({ ...CAMPO, fits: false, longest_clip_s: null }),
    "/planner/bodies/jupiter/seasons": si({ min_altitude_deg: 30, seasons: [] }),
    "/planner/bodies/jupiter": si(GIOVE),
    "/planner/bodies/sun": si(SOLE),
    "/planner/globes": si({
      maps: [{ key: "jupiter", url: "/x/jupiter.webp", credit: "Hubble OPAL" }],
      rings_from: 1.1,
      rings_to: 2.3,
    }),
    "/planner/sun/": { stato: 504, corpo: { detail: { code: "sun_unreachable" } } },
    "/api/v1/gear": si({ rigs: [RIG] }),
    ...altre,
  }
}

const apri = (corpo: string, altre: Record<string, Voce> = {}) =>
  apriPlanner(`/planner?formato=desktop&corpo=body:${corpo}`, porte(altre))
const testo = () => document.body.textContent ?? ""
const parametro = (k: string) => new URLSearchParams(window.location.search).get(k)
const ultimoCampo = () =>
  scritture()
    .filter((s) => s.url.includes("/frame"))
    .at(-1)?.corpo as Record<string, unknown>

describe("il corpo e i suoi numeri", () => {
  it("il modo e' acceso, con momento migliore, finestra e ripresa", async () => {
    await apri("jupiter")
    const carta = await screen.findByRole("region", { name: "Ripresa" })
    await within(carta).findByText("f/10 · critico f/14,5")
    expect(carta.textContent).toContain("42,5″ · 167 px")
    expect(carta.textContent).toContain("Per il critico: barlow 1,5×")
    expect(carta.textContent).toContain("Video al massimo1 min")
    expect(carta.textContent).toContain("Macchia Rossa al meridiano: 07:09.")
    const quando = screen.getByRole("region", { name: "Quando" })
    expect(quando.textContent).toContain("Stanotte, a 58° sull'orizzonte")
    expect(quando.textContent).toContain("seeing Meteoblue")
    expect(within(quando).getByRole("group", { name: "Le prossime notti" }).textContent).toContain(
      "al massimo 24°",
    )
    expect(screen.getByRole("radio", { name: "Sistema solare" }).getAttribute("aria-checked")).toBe(
      "true",
    )
    await screen.findByText("Hubble OPAL")
  })

  it("«Porta l'ora lì» chiede il corpo a quell'ora, «Adesso» torna all'orologio", async () => {
    await apri("jupiter")
    fireEvent.click(await screen.findByRole("button", { name: "Porta l'ora lì" }))
    await waitFor(() =>
      expect(chiamate().some((u) => u.includes("jupiter?at=2026-12-30T03%3A30%2B01%3A00"))).toBe(
        true,
      ),
    )
    const prima = chiamate().length
    fireEvent.click(screen.getByRole("button", { name: "Adesso" }))
    await waitFor(() => expect(screen.getByText(/· adesso$/)).toBeDefined())
    expect(
      chiamate()
        .slice(prima)
        .every((u) => !u.includes("at=")),
    ).toBe(true)
  })

  it("Barlow e rotazione vanno nella domanda", async () => {
    await apri("jupiter")
    fireEvent.click(await screen.findByRole("button", { name: "Fattore più alto" }))
    await waitFor(() => expect(ultimoCampo()).toMatchObject({ factor: 1.1, rig_id: RIG.id }))
    fireEvent.change(screen.getByRole("textbox", { name: /^Fattore della Barlow/ }), {
      target: { value: "9" },
    })
    fireEvent.change(screen.getByRole("textbox", { name: /^Fattore della Barlow/ }), {
      target: { value: "2,5" },
    })
    await waitFor(() => expect(ultimoCampo()).toMatchObject({ factor: 2.5 }))
    expect(scritture().every((s) => (s.corpo as { factor?: number }).factor !== 9)).toBe(true)
  })

  it("senza setup lo dice, e il cielo resta", async () => {
    await apri("jupiter", { "/api/v1/gear": si({ rigs: [] }) })
    await screen.findByText(/^Nessun setup con campo e scala/)
    expect(scritture().some((s) => s.url.includes("/frame"))).toBe(false)
  })

  it("senza sito chiede il sito", async () => {
    await apri("jupiter", {
      "/planner/bodies/jupiter": si({ ...GIOVE, state: "no_site", face: null, here: null }),
    })
    await screen.findByText(/si calcolano dal sito/)
  })
})

describe("l'ora di partenza", () => {
  const chieste = (corpo: string) => chiamate().filter((u) => u.includes(`/bodies/${corpo}?at=`))

  it("di giorno un pianeta parte da stanotte, «Adesso» torna all'orologio, e il sito e' scritto", async () => {
    await apri("jupiter")
    await waitFor(() => expect(chieste("jupiter").length).toBeGreaterThan(0))
    expect(chieste("jupiter")[0]).toContain("at=2026-12-29T23%3A33%2B01%3A00")
    const quando = await screen.findByRole("region", { name: "Quando" })
    expect(quando.textContent).toContain("Casa")
    expect(within(quando).queryByText(/· adesso$/)).toBeNull()
    fireEvent.click(within(quando).getByRole("button", { name: "Adesso" }))
    await within(quando).findByText(/· adesso$/)
  })

  it.each([
    ["di notte", { ...QUI, daylight: false }],
    ["se stanotte non e' mai utile", { ...QUI, best: null }],
  ])("%s parte da adesso", async (_, here) => {
    await apri("jupiter", { "/planner/bodies/jupiter": si({ ...GIOVE, here }) })
    await screen.findByText(/· adesso$/)
    expect(chieste("jupiter")).toEqual([])
  })

  it("al tramonto la pagina aperta resta sull'ora da cui e' partita", async () => {
    await apri("jupiter")
    const quando = await screen.findByRole("region", { name: "Quando" })
    expect(within(quando).queryByText(/· adesso$/)).toBeNull()
    cambia({
      ...adesso(),
      "/planner/bodies/jupiter": si({ ...GIOVE, here: { ...QUI, daylight: false } }),
    })
    const prima = chieste("jupiter").length
    vi.setSystemTime(new Date("2026-12-29T17:00:00+01:00"))
    window.dispatchEvent(new Event("visibilitychange"))
    await waitFor(() => expect(chieste("jupiter").length).toBeGreaterThan(prima))
    await new Promise((fatto) => setTimeout(fatto, 100))
    expect(testo()).not.toMatch(/· adesso/)
  })

  it.each([
    ["2026-12-29T12:15:00+01:00", "Adesso"],
    ["2026-12-29T16:00:00+01:00", "Oggi"],
    ["2026-12-29T21:00:00+01:00", "Stasera"],
    ["2026-12-30T04:30:00+01:00", "Stanotte"],
    ["2026-12-30T12:05:00+01:00", "Domani"],
    ["2026-12-31T04:30:00+01:00", "gio 31"],
    ["2027-01-05T21:00:00+01:00", "mar 5"],
  ])("%s si dice %s, visto dalle 12:10 del 29", (at, parola) => {
    expect(giornoDetto(at, Date.now(), STANOTTE)).toBe(parola)
  })

  it("alle due di notte le quattro e mezza sono ancora stanotte", () => {
    const due = Date.parse("2026-12-30T02:00:00+01:00")
    expect(giornoDetto("2026-12-30T04:30:00+01:00", due, STANOTTE)).toBe("Stanotte")
    expect(giornoDetto("2026-12-30T12:05:00+01:00", due, STANOTTE)).toBe("Oggi")
  })

  it("stanotte e' quella del backend, non un'ora fissa: finisce all'alba", () => {
    const giugno = { night: "2027-06-13", ends_at: "2027-06-14T03:24:00+00:00" }
    const presto = Date.parse("2027-06-13T06:30:00+02:00")
    expect(giornoDetto("2027-06-14T02:00:00+02:00", presto, giugno)).toBe("Stanotte")
    expect(giornoDetto("2027-06-14T05:30:00+02:00", presto, giugno)).toBe("lun 14")
    expect(giornoDetto("2027-06-14T02:00:00+02:00", presto, null)).toBe("lun 14")
  })

  it("il Sole di giorno parte da adesso", () => {
    expect(partenza("sun", { ...SOLE, here: QUI })).toBeNull()
    expect(partenza("venus", GIOVE)).toBeNull()
    expect(partenza("moon", GIOVE)).toBe(QUI.best?.starts_at)
  })
})

describe("il Sole", () => {
  it("ha giorni e non notti, dice quanto sale, avvisa del filtro", async () => {
    await apri("sun")
    const giorni = await screen.findByRole("group", { name: "I prossimi giorni" })
    expect(giorni.textContent).toContain("al massimo 21°")
    expect(testo()).not.toContain("Le prossime notti")
    expect(testo()).toContain("Il momento migliore")
    expect(testo()).toContain("basso, sotto 30°")
    expect(testo()).toContain("Domani, a 21° sull'orizzonte · visibile dalle 07:55 alle 16:35")
    expect(testo()).toContain("Solo filtro solare a tutta apertura")
    await screen.findByText("Immagine del Sole non arrivata")
  })

  it("Hα cambia insieme immagine e filtro dei numeri; un altro corpo riparte senza filtro", async () => {
    await apri("sun")
    const luci = await screen.findByRole("radiogroup", { name: "Immagine del Sole" })
    await waitFor(() => expect(ultimoCampo()).toMatchObject({ filter: "none" }))
    expect(chiamate().some((u) => u.endsWith("/planner/sun/white"))).toBe(true)
    fireEvent.click(within(luci).getByRole("radio", { name: "Hα" }))
    await waitFor(() => expect(ultimoCampo()).toMatchObject({ filter: "ha" }))
    expect(chiamate().some((u) => u.endsWith("/planner/sun/ha"))).toBe(true)
    // la stessa scelta dalla tendina, al contrario
    fireEvent.change(await screen.findByRole("combobox", { name: /^Filtro/ }), {
      target: { value: "none" },
    })
    await waitFor(() =>
      expect(
        within(luci).getByRole("radio", { name: "Luce bianca" }).getAttribute("aria-checked"),
      ).toBe("true"),
    )
    fireEvent.click(within(luci).getByRole("radio", { name: "Hα" }))
    fireEvent.click(screen.getByRole("button", { name: "Corpo: Sole, cambia" }))
    fireEvent.click(await screen.findByRole("radio", { name: /^Giove/ }))
    await waitFor(() => expect(parametro("corpo")).toBe("body:jupiter"))
    await waitFor(() => {
      const ultima = scritture()
        .filter((s) => s.url.includes("/frame"))
        .at(-1)
      expect(ultima?.url).toContain("jupiter")
      expect(ultima?.corpo).toMatchObject({ filter: "none" })
    })
  })

  it("il mosaico si accende e manda la sovrapposizione", async () => {
    await apri("sun")
    fireEvent.click(await screen.findByRole("button", { name: /^Mosaico/ }))
    fireEvent.click(await screen.findByRole("switch"))
    fireEvent.click(screen.getByRole("button", { name: "Più sovrapposizione" }))
    await waitFor(() =>
      expect(ultimoCampo()).toMatchObject({ mosaic: { zone: null, overlap_pct: 25 } }),
    )
  })
})

it("una zona disegnata lontano dal disco si ferma li' attorno, dove il backend la prende", () => {
  expect(zonaFra({ x: -4000, y: -300 }, { x: 300, y: 5000 }, 1950)).toEqual({
    x0: -1950,
    y0: -300,
    x1: 300,
    y1: 1950,
  })
})

describe("salva come progetto", () => {
  const URL = "/api/v1/solar-projects"
  const LUNA: DatiDelCorpo = { ...GIOVE, body: "moon" }
  const ZONA = { x0: -100, y0: -50, x1: 100, y1: 50 }
  const salvata = (campi: Record<string, unknown> = {}) => ({
    id: 12,
    body: "moon",
    rig_id: RIG.id,
    rig_title: RIG.title,
    factor: 2,
    filter: "r",
    rotation_deg: 30,
    mosaic: { overlap_pct: 25, whole: false, place: "Copernicus" },
    created_at: "2026-12-29T11:00:00Z",
    zone: ZONA,
    ...campi,
  })
  const luna = (altre: Record<string, Voce> = {}) => ({
    "/planner/bodies/moon/frame": si({
      ...CAMPO,
      mosaic: { cols: 2, rows: 3, count: 6, panels: [] },
    }),
    "/planner/bodies/moon": si(LUNA),
    ...altre,
  })
  const spedite = () => scritture().filter((s) => s.url.includes(URL))

  it("manda il corpo com'e' a schermo; salvato, il pulsante lo apre in Progetti", async () => {
    await apri("jupiter", { [`POST ${URL}`]: { stato: 201, corpo: { id: 7 } } })
    fireEvent.click(await screen.findByRole("button", { name: "Fattore più alto" }))
    fireEvent.change(await screen.findByRole("combobox", { name: /^Filtro/ }), {
      target: { value: "ha" },
    })
    expect(screen.getByText("Rifrattore · Hα")).toBeDefined()
    fireEvent.click(screen.getByRole("button", { name: "Salva come progetto" }))
    const apre = await screen.findByRole("link", { name: "Apri in Progetti ↗" })
    expect(apre.getAttribute("href")).toBe("/progetti?s=7&nuovo=1")
    expect(spedite().map((s) => s.corpo)).toEqual([
      {
        body: "jupiter",
        rig_id: RIG.id,
        at: "2026-12-29T23:33+01:00",
        factor: 1.1,
        filter: "ha",
        rotation_deg: 0,
        mosaic: null,
      },
    ])
    // un'altra ora e' lo stesso progetto, un'altra Barlow no
    fireEvent.click(screen.getByRole("button", { name: "Adesso" }))
    await screen.findByText(/· adesso$/)
    expect(screen.getByRole("link", { name: "Apri in Progetti ↗" })).toBeDefined()
    fireEvent.click(screen.getByRole("button", { name: "Fattore più alto" }))
    await screen.findByRole("button", { name: "Salva come progetto" })
  })

  it("le stesse scelte gia' salvate: apre quello che c'e'", async () => {
    await apri("jupiter", {
      [`POST ${URL}`]: {
        stato: 409,
        corpo: { detail: { code: "project_exists", project_id: 4 } },
      },
    })
    fireEvent.click(await screen.findByRole("button", { name: "Salva come progetto" }))
    const apre = await screen.findByRole("link", { name: "Apri in Progetti ↗" })
    expect(apre.getAttribute("href")).toBe("/progetti?s=4")
  })

  it("non salvato lo dice, e si riprova", async () => {
    await apri("jupiter", { [`POST ${URL}`]: { stato: 500, corpo: {} } })
    fireEvent.click(await screen.findByRole("button", { name: "Salva come progetto" }))
    await screen.findByText("Non salvato: AstroLog non risponde, riprova.")
    cambia({ ...adesso(), [`POST ${URL}`]: { stato: 201, corpo: { id: 7 } } })
    fireEvent.click(screen.getByRole("button", { name: "Salva come progetto" }))
    await screen.findByRole("link", { name: "Apri in Progetti ↗" })
    expect(screen.queryByText(/^Non salvato/)).toBeNull()
  })

  it("il Sole dice la sua luce, e il mosaico intero va con la sovrapposizione", async () => {
    await apri("sun", { [`POST ${URL}`]: { stato: 201, corpo: { id: 7 } } })
    await screen.findByText("Sole · Luce bianca")
    fireEvent.click(await screen.findByRole("button", { name: /^Mosaico/ }))
    fireEvent.click(await screen.findByRole("switch"))
    expect(screen.getByText("Rifrattore · mosaico")).toBeDefined()
    fireEvent.click(screen.getByRole("button", { name: "Salva come progetto" }))
    await screen.findByRole("link", { name: "Apri in Progetti ↗" })
    expect(spedite()[0]?.corpo).toMatchObject({
      filter: "none",
      mosaic: { zone: null, overlap_pct: 20 },
    })
  })

  it("un setup virtuale, una zona non disegnata: non si salva", async () => {
    await apri("sun")
    fireEvent.click(await screen.findByRole("button", { name: /^Mosaico/ }))
    fireEvent.click(await screen.findByRole("switch"))
    fireEvent.click(screen.getByRole("radio", { name: "Una zona" }))
    const senzaZona = screen.getByRole("button", { name: "Disegna la zona sul disco" })
    expect(senzaZona.getAttribute("aria-disabled")).toBe("true")
    fireEvent.click(senzaZona)
    fireEvent.click(screen.getByRole("button", { name: /^Setup/ }))
    fireEvent.click(await screen.findByRole("button", { name: /^\+? ?Setup virtuale/ }))
    const virtuale = await screen.findByRole("button", { name: "Setup virtuale: non si salva" })
    expect(virtuale.textContent).toBe("Non si salva")
    fireEvent.click(virtuale)
    expect(spedite()).toEqual([])
  })

  it("senza setup non si salva, e dice cosa manca", async () => {
    await apri("jupiter", { "/api/v1/gear": si({ rigs: [] }) })
    const nessuno = await screen.findByRole("button", { name: /^Nessun setup con campo/ })
    fireEvent.click(nessuno)
    expect(spedite()).toEqual([])
  })

  it("da Progetti si riapre com'era; cambiato, aggiorna quel progetto", async () => {
    await apri(
      "moon&progetto=12",
      luna({
        [`PUT ${URL}/12`]: si(salvata({ factor: 2.1 })),
        [`${URL}/12`]: si(salvata()),
      }),
    )
    const apre = await screen.findByRole("link", { name: "Apri in Progetti ↗" })
    expect(apre.getAttribute("href")).toBe("/progetti?s=12")
    await waitFor(() =>
      expect(ultimoCampo()).toMatchObject({
        rig_id: RIG.id,
        factor: 2,
        filter: "r",
        rotation_deg: 30,
        mosaic: { zone: ZONA, overlap_pct: 25 },
      }),
    )
    await screen.findByText("Rifrattore · mosaico di 6 pannelli · R")
    // la zona segue la Luna: si chiede all'ora da cui la pagina parte
    expect(chiamate().filter((u) => u.includes(`${URL}/12`))).toEqual([
      expect.stringContaining(`${URL}/12?at=2026-12-29T23%3A33%2B01%3A00`),
    ])
    fireEvent.click(screen.getByRole("button", { name: "Fattore più alto" }))
    fireEvent.click(await screen.findByRole("button", { name: "Aggiorna il progetto" }))
    await screen.findByRole("link", { name: "Apri in Progetti ↗" })
    expect(spedite().at(-1)?.url).toContain(`${URL}/12`)
    expect(spedite().at(-1)?.corpo).toMatchObject({ factor: 2.1, mosaic: { zone: ZONA } })
    // un altro corpo non e' piu' quel progetto
    fireEvent.click(screen.getByRole("button", { name: "Corpo: Luna, cambia" }))
    fireEvent.click(await screen.findByRole("radio", { name: /^Giove/ }))
    await waitFor(() => expect(parametro("progetto")).toBeNull())
    await screen.findByRole("button", { name: "Salva come progetto" })
  })

  it("cambiato giorno la zona segue il cratere, e aggiornare non sposta il progetto", async () => {
    const DOMANI = { x0: -80, y0: -30, x1: 120, y1: 70 }
    await apri(
      "moon&progetto=12",
      luna({
        [`${URL}/12?at=2026-12-30`]: si(salvata({ zone: DOMANI })),
        [`${URL}/12`]: si(salvata()),
      }),
    )
    const zonaChiesta = (zone: unknown) =>
      waitFor(() => expect(ultimoCampo()).toMatchObject({ mosaic: { zone } }))
    await zonaChiesta(ZONA)
    fireEvent.click(screen.getByRole("button", { name: "Un giorno dopo" }))
    await zonaChiesta(DOMANI)
    // il giorno guardato non e' una scelta: resta lo stesso progetto
    expect(screen.getByRole("link", { name: "Apri in Progetti ↗" })).toBeDefined()
    // la zona del nuovo giorno non e' arrivata: quella di prima non parte col nuovo istante
    cambia({ ...adesso(), [`${URL}/12?at=2026-12-28`]: { stato: 500, corpo: {} } })
    fireEvent.click(screen.getByRole("button", { name: "Un giorno prima" }))
    fireEvent.click(screen.getByRole("button", { name: "Fattore più alto" }))
    const aggiorna = await screen.findByRole("button", { name: "Aggiorna il progetto" })
    expect(aggiorna.getAttribute("aria-disabled")).toBe("true")
    fireEvent.click(aggiorna)
    expect(spedite()).toEqual([])
    cambia({ ...adesso(), [`PUT ${URL}/12`]: si(salvata({ factor: 2.1, zone: DOMANI })) })
    fireEvent.click(screen.getByRole("button", { name: "Un giorno dopo" }))
    await zonaChiesta(DOMANI)
    await waitFor(() => expect(aggiorna.getAttribute("aria-disabled")).toBeNull())
    fireEvent.click(aggiorna)
    await screen.findByRole("link", { name: "Apri in Progetti ↗" })
    expect(spedite().map((s) => s.corpo)).toEqual([
      expect.objectContaining({
        at: expect.stringContaining("2026-12-30"),
        mosaic: { zone: DOMANI, overlap_pct: 25 },
        // non ridisegnata: il progetto tiene il suo luogo, anche se oggi e' dietro il bordo
        same_zone: true,
      }),
    ])
  })

  it("un progetto a campo singolo si riapre senza mosaico, il suo setup sparito si vede", async () => {
    const p = salvata({ mosaic: null, zone: null, rig_id: null, rig_title: null })
    await apri("moon&progetto=12", luna({ [`${URL}/12`]: si(p) }))
    await screen.findByRole("button", { name: "Aggiorna il progetto" })
    expect(screen.getByRole("button", { name: /^Mosaico/ }).textContent).toContain("spento")
  })

  it("un progetto eliminato lascia il corpo e basta", async () => {
    await apri("moon&progetto=12", luna({ [`${URL}/12`]: { stato: 404, corpo: {} } }))
    await screen.findByRole("button", { name: "Salva come progetto" })
  })

  it("il progetto non risponde: si riprova", async () => {
    await apri("moon&progetto=12", luna({ [`${URL}/12`]: { stato: 500, corpo: {} } }))
    const riprova = await screen.findByRole("button", { name: "Riprova" })
    cambia({ ...adesso(), [`${URL}/12`]: si(salvata()) })
    fireEvent.click(riprova)
    await screen.findByRole("link", { name: "Apri in Progetti ↗" })
  })

  it("una rilettura fallita del progetto lascia le scelte a schermo", async () => {
    await apri("moon&progetto=12", luna({ [`${URL}/12`]: si(salvata()) }))
    fireEvent.click(await screen.findByRole("button", { name: "Fattore più alto" }))
    await waitFor(() => expect(ultimoCampo()).toMatchObject({ factor: 2.1 }))
    const letture = () => chiamate().filter((u) => u.includes(`${URL}/12`)).length
    const prima = letture()
    cambia({ ...adesso(), [`${URL}/12`]: { stato: 500, corpo: {} } })
    // back on the window once the data is old: it is read again
    vi.setSystemTime(new Date("2026-12-29T12:12:00+01:00"))
    fireEvent(window, new Event("visibilitychange"))
    await waitFor(() => expect(letture()).toBeGreaterThan(prima))
    await new Promise((fatto) => setTimeout(fatto, 50))
    expect(screen.queryByRole("button", { name: "Riprova" })).toBeNull()
    expect(screen.getByRole("button", { name: "Aggiorna il progetto" })).toBeDefined()
    expect(ultimoCampo()).toMatchObject({ factor: 2.1 })
  })
})

describe("come ci si arriva", () => {
  it("la ricerca trova un pianeta per nome e apre il suo modo", async () => {
    await apriPlanner("/planner?formato=desktop", {
      ...porte(),
      "/planner/names": si({ rows: [] }),
      "/planner/search": si({ rows: [] }),
    })
    const campo = await screen.findByRole("textbox", { name: "Trova un oggetto" })
    fireEvent.focus(campo)
    fireEvent.change(campo, { target: { value: "giov" } })
    fireEvent.click(await screen.findByRole("option", { name: /^Giove/ }))
    await waitFor(() => expect(parametro("corpo")).toBe("body:jupiter"))
    await screen.findByRole("region", { name: "Ripresa" })
  })

  it("dal modo si torna al Cielo profondo", async () => {
    await apri("jupiter")
    fireEvent.click(await screen.findByRole("radio", { name: "Cielo profondo" }))
    await waitFor(() => expect(parametro("corpo")).toBeNull())
    await screen.findByRole("textbox", { name: "Trova un oggetto" })
  })
})
