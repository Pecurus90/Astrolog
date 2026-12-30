// @vitest-environment jsdom
/**
 * **Planner > Eventi** (tavola v139 PlannerEventi2, `eventi.md`): la lista per data coi due menu,
 * l'evento nell'indirizzo, la striscia di un satellite, i contatti, gli stati vuoti, le orbite che
 * non arrivano. Il globo WebGL si guarda nel browser: jsdom non lo disegna.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"

import type { EventiDelCielo, Evento } from "../src/api/eventi"
import { quantoManca } from "../src/i18n"
import { oraAlSecondo, rispettoAllaStriscia, sottoDellEvento } from "../src/PlannerEventiDati"
import {
  avanzamentoDellOmbra,
  schemaDellaStriscia,
  viaDelSatellite,
  vistaDellEvento,
} from "../src/PlannerEventiPosti"
import { contattiDellEvento, fasiDellEvento, giudiziDellEvento } from "../src/PlannerEventiTesti"
import { type Voce, chiamate, pulisci, scritture } from "./banco"
import { RIG } from "./banco-planner"
import { apriPlanner } from "./planner-pagina-banco"

const ADESSO = Date.parse("2026-12-29T12:10:00+01:00")

beforeEach(() => {
  vi.useFakeTimers({ toFake: ["Date"], now: new Date(ADESSO) })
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

type Parziale = Partial<Evento> & Pick<Evento, "id" | "type" | "at">
const evento = (e: Parziale): Evento => ({
  starts_at: e.at,
  ends_at: e.at,
  body: "moon",
  altitude_deg: 44,
  low: false,
  everyday: false,
  face: { diameter_arcsec: 1880, lit_pct: 62, bright_limb_deg: 90, axis_deg: 0 },
  moments: [],
  satellite: null,
  eclipse: null,
  occultation: null,
  meeting: null,
  shadows: [],
  clouds: null,
  ...e,
})
const momento = (
  key: Evento["moments"][number]["key"],
  at: string,
  altitude_deg = 40,
  moon: "io" | "europa" | null = null,
) => ({ key, at, altitude_deg, moon })

type Satellite = NonNullable<Evento["satellite"]>
const SATELLITE: Satellite = {
  name: "iss",
  inside: true,
  duration_s: 0.84,
  longest_s: 0.9,
  size_arcsec: 41,
  range_km: 640.4,
  line_km: 0.8,
  line_bearing_deg: 44,
  strip_km: 5,
  outside_km: 0,
  nearest: [100, -200],
  heading: [1, 0],
  orbit_at: "2026-12-29T10:36:28Z",
  // northward over the site's east, two kilometres and a half on each side
  track: [45, 45.5, 46].map((lat) => ({
    line: [lat, 11.51],
    left: [lat, 11.478],
    right: [lat, 11.542],
  })),
}
const ISS = evento({
  id: "iss",
  type: "satellite",
  at: "2026-12-30T03:41:12.000+01:00",
  satellite: SATELLITE,
  moments: [
    momento("enters_disc", "2026-12-30T03:41:11.612+01:00"),
    momento("leaves_disc", "2026-12-30T03:41:12.450+01:00"),
  ],
  clouds: { cloud_pct: 40, level: "marginal" },
})
const FUORI = evento({
  ...ISS,
  id: "fuori",
  at: "2027-01-02T14:30:52.000+01:00",
  body: "sun",
  low: true,
  altitude_deg: 15,
  satellite: { ...SATELLITE, inside: false, duration_s: null, line_km: 62.3, outside_km: 42.05 },
  moments: [momento("passes_beside", "2027-01-02T14:30:52.700+01:00", 15)],
  clouds: null,
})
const ECLISSI = evento({
  id: "eclissi",
  type: "eclipse",
  at: "2027-08-02T11:11:08.000+02:00",
  body: "sun",
  altitude_deg: 51,
  eclipse: {
    kind: "partial",
    magnitude: 0.681,
    cover: [300, 600],
    cover_arcsec: 1010,
    penumbra_arcsec: null,
    maximum_visible: true,
    credit: "Eclipse Predictions by Fred Espenak, NASA's GSFC",
  },
  moments: [
    momento("partial_begins", "2027-08-02T10:04:00.000+02:00", 41),
    momento("maximum", "2027-08-02T11:11:08.000+02:00", 51),
    momento("partial_ends", "2027-08-02T12:20:00.000+02:00", -1),
  ],
})
const OMBRE = evento({
  id: "ombre",
  type: "shadow",
  at: "2027-01-02T04:20:00.000+01:00",
  starts_at: "2027-01-02T04:00:00.000+01:00",
  ends_at: "2027-01-02T09:01:00.000+01:00",
  body: "jupiter",
  face: { diameter_arcsec: 43, lit_pct: 99.5, bright_limb_deg: 109, axis_deg: 22 },
  shadows: [
    { moon: "io", enters: [-20, 5], leaves: [20, -5] },
    { moon: "europa", enters: [-19, 8], leaves: [19, -2] },
  ],
  moments: [
    momento("shadow_enters", "2027-01-02T04:00:00.000+01:00", 57, "io"),
    momento("shadow_enters", "2027-01-02T04:20:00.000+01:00", 56, "europa"),
    momento("moon_enters", "2027-01-02T04:56:00.000+01:00", 53, "io"),
    momento("shadow_leaves", "2027-01-02T06:20:00.000+01:00", 41, "io"),
    momento("shadow_leaves", "2027-01-02T07:14:00.000+01:00", 32, "europa"),
    momento("moon_leaves", "2027-01-02T09:01:00.000+01:00", 13, "io"),
  ],
})
const SOLA = evento({ ...OMBRE, id: "sola", everyday: true, shadows: OMBRE.shadows.slice(0, 1) })
const INCONTRO = evento({
  id: "incontro",
  type: "meeting",
  at: "2028-06-10T21:04:00.000+02:00",
  meeting: { other: "jupiter", apart_deg: 1.72, other_arcsec: 44, place: [-3000, -5000] },
  moments: [momento("nearest", "2028-06-10T21:04:00.000+02:00")],
})
const OCCULTAZIONE = evento({
  id: "occultazione",
  type: "occultation",
  at: "2027-01-02T21:14:00.000+01:00",
  occultation: {
    planet: "saturn",
    planet_arcsec: 18.6,
    vanishes: [-900, -200],
    returns: [900, -200],
    vanishes_lit: false,
    returns_lit: true,
  },
  moments: [
    momento("vanishes", "2027-01-02T21:14:00.000+01:00", 4),
    momento("returns", "2027-01-02T22:31:00.000+01:00", -8),
  ],
})
const PASSATO = evento({ ...ISS, id: "passato", at: "2026-12-26T01:51:50.000+01:00" })

const DATI: EventiDelCielo = {
  state: "ready",
  site: "Colle",
  timezone: "Europe/Rome",
  place: [45.5, 11.5],
  min_altitude_deg: 30,
  satellites_until: "2027-01-12T00:00:00.000Z",
  until: "2030-01-02T00:00:00.000Z",
  shadows_until: "2027-12-29T00:00:00.000Z",
  orbits: { status: "ok", kept: true, source: "CelesTrak" },
  events: [PASSATO, ISS, OMBRE, SOLA, FUORI, ECLISSI, INCONTRO],
}
const CAMPO = {
  body: "moon",
  width_arcsec: 6900,
  height_arcsec: 4600,
  field: [
    [-3450, -2300],
    [3450, -2300],
    [3450, 2300],
    [-3450, 2300],
  ],
}

const si = (corpo: unknown): Voce => ({ stato: 200, corpo })
const parametro = (k: string) => new URLSearchParams(window.location.search).get(k)

async function apri(dati: Partial<EventiDelCielo> = {}, evento = "", altre = {}) {
  await apriPlanner(`/planner?formato=desktop&evento=${evento}`, {
    "/planner/events": si({ ...DATI, ...dati }),
    "/frame": si(CAMPO),
    "/planner/bodies": si({ state: "ready", body: "moon", face: null }),
    "/planner/ground/": { stato: 404, corpo: {} },
    "/planner/ground": si({
      zoom_min: 5,
      zoom_max: 17,
      credit: "\u00a9 OpenStreetMap contributors",
      credit_url: "https://www.openstreetmap.org/copyright",
    }),
    "/planner/globes": si({ maps: [], rings_from: 1, rings_to: 2 }),
    "/planner/sun": { stato: 503, corpo: {} },
    "/gear": si({ rigs: [RIG] }),
    ...altre,
  })
}
const lista = async () => {
  fireEvent.click(await screen.findByRole("button", { name: /^Evento: / }))
  return screen.findByRole("dialog", { name: "Eventi da Colle" })
}
const titoli = (dove: HTMLElement) =>
  within(dove)
    .getAllByRole("option")
    .filter((o) => o.tagName === "BUTTON")
    .map((o) => o.querySelectorAll("b")[1]?.textContent)

describe("la lista", () => {
  it("dal piu' vicino, senza cio' che capita spesso; i passati in fondo", async () => {
    await apri()
    const d = await lista()
    expect(titoli(within(d).getByRole("listbox", { name: "Prossimi eventi" }))).toEqual([
      "ISS sulla Luna",
      "Ombre di Io e Europa su Giove",
      "ISS sul Sole",
      "Eclissi parziale di Sole",
    ])
    expect(titoli(within(d).getByRole("listbox", { name: "Eventi passati" }))).toEqual([
      "ISS sulla Luna",
    ])
  })

  it("il tipo e il periodo restringono e allargano, e si dice fin dove si e' cercato", async () => {
    await apri()
    const d = await lista()
    const tipo = within(d).getByRole("combobox", { name: "Tipo di evento" })
    const periodo = within(d).getByRole("combobox", { name: "Periodo" })
    fireEvent.change(tipo, { target: { value: "shadow" } })
    expect(titoli(d)).toEqual(["Ombre di Io e Europa su Giove", "Ombra di Io su Giove"])
    fireEvent.change(periodo, { target: { value: "1100" } })
    expect(within(d).getByText("Cercati fino al 29 dicembre 2027.")).toBeDefined()
    fireEvent.change(tipo, { target: { value: "meeting" } })
    expect(titoli(d)).toEqual(["Luna e Giove a 1,7°"])
    fireEvent.change(periodo, { target: { value: "30" } })
    within(d).getByText("Nessun evento di questo tipo visibile da Colle nei prossimi 30 giorni.")
  })

  it("un evento scelto va nell'indirizzo e si apre", async () => {
    await apri()
    const d = await lista()
    fireEvent.click(within(d).getByRole("option", { name: /Eclissi parziale/ }))
    await waitFor(() => expect(parametro("evento")).toBe("eclissi"))
    expect(screen.queryByRole("dialog")).toBeNull()
    await screen.findByRole("button", { name: "Evento: Eclissi parziale di Sole, cambia" })
    // the Sun first asks for its filter
    screen.getByText("Solo filtro solare a tutta apertura, davanti all'ottica")
    screen.getByText("0,68")
    screen.getByText("Eclipse Predictions by Fred Espenak, NASA's GSFC")
  })

  it("Esc chiude anche col fuoco sul pulsante", async () => {
    await apri()
    await lista()
    fireEvent.keyDown(screen.getByRole("button", { name: /^Evento: / }), { key: "Escape" })
    expect(screen.queryByRole("dialog")).toBeNull()
  })

  it("un evento passato resta una settimana", async () => {
    const vecchio = { ...PASSATO, id: "vecchio", at: "2026-12-21T01:00:00.000+01:00" }
    await apri({ events: [vecchio, PASSATO, ISS] })
    const d = await lista()
    expect(titoli(within(d).getByRole("listbox", { name: "Eventi passati" }))).toHaveLength(1)
  })

  it("di un'occultazione si dice solo l'ora che si vede", () => {
    expect(sottoDellEvento(OCCULTAZIONE)).toBe("sparisce alle 21:14")
  })

  it("un evento che non c'e' piu' lascia il posto al prossimo", async () => {
    await apri({}, "sparito")
    await screen.findByRole("button", { name: "Evento: ISS sulla Luna, cambia" })
  })
})

describe("un satellite", () => {
  it("dice l'ora al secondo, la striscia, le nuvole, quanto e' vecchia l'orbita", async () => {
    await apri()
    const quando = await screen.findByRole("region", { name: "Quando" })
    within(quando).getByText("tra 15 h 31")
    within(quando).getByText("Mercoledì 30 dicembre 2026 · alle 03:41:12 · durata 0,8 s")
    within(quando).getByText(/sei nella striscia/)
    within(quando).getByText(/nuvole 40%/)
    const dettagli = screen.getByRole("region", { name: "Dettagli" })
    within(dettagli).getByText("La linea centrale passa a 0,8 km verso nord-est.")
    within(dettagli).getByText(
      "Orbita del 29 dicembre 2026: la previsione si rifà a ogni orbita nuova.",
    )
    const momenti = screen.getByRole("list", { name: "I momenti dell'evento" })
    within(momenti).getByText("03:41:11,6")
    screen.getByText("ISS · 41,0″ · 0,8 s")
    within(screen.getByRole("button", { name: /^Setup/ })).getByText("2,5° × 1,7°")
  })

  it("il campo e' quello del setup scelto, all'istante dell'evento", async () => {
    await apri()
    await waitFor(() =>
      expect(scritture().at(-1)?.corpo).toMatchObject({ rig_id: RIG.id, at: ISS.at }),
    )
    expect(scritture().at(-1)?.url).toContain("/planner/bodies/moon/frame")
  })

  it("al bordo della striscia non si dice mai fuori di 0 km", () => {
    const bordo = { ...SATELLITE, inside: false, duration_s: null }
    expect(rispettoAllaStriscia({ ...bordo, outside_km: 0 })).toBe("sei al bordo della striscia")
    expect(rispettoAllaStriscia({ ...bordo, outside_km: 0.04 })).toBe("sei al bordo della striscia")
    expect(rispettoAllaStriscia({ ...bordo, outside_km: 0.06 })).toBe("fuori di 0,1 km")
    expect(sottoDellEvento(FUORI)).toBe("fuori di 42,1 km")
  })

  it("fuori e basso sono due avvertenze", () => {
    expect(giudiziDellEvento(FUORI, 30).map((g) => g.testo)).toEqual([
      "fuori di 42,1 km",
      "basso, sotto 30°",
    ])
    expect(giudiziDellEvento(ISS, 30).map((g) => g.testo)).toEqual(["sei nella striscia"])
  })
})

describe("gli altri tipi", () => {
  it("sul cielo un'occultazione dice a che ora, se la Luna e' sopra l'orizzonte", async () => {
    await apri({ events: [OCCULTAZIONE] })
    await screen.findByText("sparisce 21:14")
    screen.getByText("ricompare", { selector: "text" })
  })

  it("un contatto sotto l'orizzonte non ha ora, e sul cielo non c'e'", () => {
    expect(contattiDellEvento(ECLISSI).map((k) => [k.v, k.alt])).toEqual([
      ["10:04", "41°"],
      ["11:11", "51°"],
      ["sotto l'orizzonte", ""],
    ])
    expect(fasiDellEvento(ECLISSI).map((f) => f.l)).toEqual(["parziale, inizio", "massimo"])
    expect(contattiDellEvento(ISS)).toEqual([])
  })

  it("due ombre: da quando ci sono tutte e due a quando una esce", () => {
    expect(sottoDellEvento(OMBRE)).toBe("dalle 04:20 alle 06:20")
    expect(fasiDellEvento(OMBRE).map((f) => f.l)).toEqual([
      "l'ombra di Io entra",
      "l'ombra di Europa entra",
      "l'ombra di Io esce",
      "l'ombra di Europa esce",
    ])
  })

  it("alto solo per un pezzo non e' ne' alto ne' basso", () => {
    const basso = { ...ECLISSI, altitude_deg: 27 }
    expect(giudiziDellEvento(basso, 30).map((g) => g.testo)).toEqual(["sopra 30° solo in parte"])
    expect(giudiziDellEvento(ECLISSI, 30).map((g) => g.testo)).toEqual(["sopra 30°"])
  })
})

describe("gli stati", () => {
  it("senza sito lo dice e porta a scriverlo", async () => {
    await apri({ state: "no_site", site: null, events: [] })
    await screen.findByText("Gli eventi dipendono da dove sei.")
    screen.getByRole("button", { name: "Aggiungi sito" })
  })

  it("prima del primo giro aspetta", async () => {
    await apri({ state: "pending", events: [] })
    await screen.findByText("Eventi in calcolo")
  })

  it("senza eventi il cielo e la carta accanto dicono perche'", async () => {
    await apri({ events: [] })
    const perche = "Nessun evento visibile da Colle nei prossimi 365 giorni."
    const accanto = within(await screen.findByRole("complementary", { name: "L'evento" }))
    expect(screen.getByRole("status").textContent).toBe(perche)
    accanto.getByText("Nessun evento")
    accanto.getByText(perche)
  })

  it("orbite non arrivate: si dice, e Riprova le chiede", async () => {
    const orbits = { status: "unreachable", kept: false, source: "CelesTrak" }
    await apri({ orbits, events: [ECLISSI] }, "", {
      "/planner/events/refresh": si({ ...DATI, orbits, events: [ECLISSI] }),
    })
    const d = await lista()
    within(d).getByText("Orbite dei satelliti non scaricate: niente transiti.")
    fireEvent.click(within(d).getByRole("button", { name: "Riprova" }))
    await within(d).findByText("CelesTrak accetta una richiesta ogni 2 ore: riprova più tardi.")
    expect(chiamate().some((u) => u.endsWith("/planner/events/refresh"))).toBe(true)
  })

  it("ne manca una sola: non aggiornate, e i transiti degli altri restano", async () => {
    await apri({ orbits: { status: "bad_answer", kept: true, source: "CelesTrak" } })
    const d = await lista()
    within(d).getByText("Orbite dei satelliti non aggiornate.")
    expect(within(d).queryByText(/niente transiti/)).toBeNull()
  })

  it("se gli eventi non arrivano si riprova", async () => {
    await apri({}, "", { "/planner/events": { stato: 500, corpo: {} } })
    await screen.findByRole("button", { name: "Riprova" })
  })

  it("dagli Eventi si torna al Cielo profondo", async () => {
    await apri()
    fireEvent.click(await screen.findByRole("radio", { name: "Cielo profondo" }))
    await waitFor(() => expect(parametro("evento")).toBeNull())
  })
})

describe("quanto manca", () => {
  it.each([
    ["2026-12-29T12:40:00+01:00", "tra 30 min"],
    ["2026-12-29T10:00:00+01:00", "2 h 10 fa"],
    // a day and seventeen hours: two nights away on the calendar
    ["2026-12-31T05:00:00+01:00", "dopodomani"],
    ["2027-01-10T10:00:00+01:00", "tra 12 giorni"],
    ["2027-08-02T11:11:00+02:00", "tra 7 mesi"],
    ["2029-06-26T05:00:00+02:00", "tra 2,5 anni"],
  ])("%s e' %s", (at, detto) => {
    expect(quantoManca(at, ADESSO)).toBe(detto)
  })

  it("l'ora al decimo tiene lo zero davanti", () => {
    expect(oraAlSecondo("2026-12-30T03:41:09.612+01:00", true)).toBe("03:41:09,6")
    expect(oraAlSecondo("2026-12-30T03:41:09.612+01:00")).toBe("03:41:09")
  })
})

describe("dove si disegna", () => {
  const BOX = { w: 900, h: 660 }
  const campo = CAMPO as unknown as Parameters<typeof vistaDellEvento>[1]

  it("il campo ci sta tutto; Giove non sparisce in un campo enorme", () => {
    const v = vistaDellEvento(ISS, campo, BOX)
    expect(v.k * CAMPO.width_arcsec).toBeLessThan(BOX.w)
    expect(v.campo).not.toBeNull()
    expect(vistaDellEvento(OMBRE, campo, BOX).campo).toBeNull()
  })

  it("di un incontro il centro sta in mezzo ai due", () => {
    const v = vistaDellEvento(INCONTRO, null, BOX)
    expect(((v.altro?.x ?? 0) + v.posto.cx) / 2).toBeCloseTo(v.mezzo.x)
    expect(((v.altro?.y ?? 0) + v.posto.cy) / 2).toBeCloseTo(v.mezzo.y)
    expect(((v.altro?.x ?? 0) - v.posto.cx) / v.k).toBeCloseTo(-3000)
  })

  it("una linea lontana si disegna accanto al disco, una dentro dov'e'", () => {
    const vicina = viaDelSatellite(SATELLITE, 0.1, 94)
    expect(vicina.p).toEqual({ x: 10, y: -20 })
    const lontana = viaDelSatellite({ ...SATELLITE, nearest: [0, 9000] }, 0.1, 94)
    expect(lontana.p.y).toBeCloseTo(1.45 * 94)
    expect(lontana.fuori).toBe(1)
  })

  it("il sito sta sotto la linea che passa a nord, sopra quella che passa a sud", () => {
    expect(schemaDellaStriscia(SATELLITE, 40).sito).toBeGreaterThan(0)
    expect(schemaDellaStriscia({ ...SATELLITE, line_bearing_deg: 180 }, 40).sito).toBeLessThan(0)
  })

  it("un'ombra e' dove e' all'istante contato", () => {
    expect(avanzamentoDellOmbra(OMBRE, "io")).toBeCloseTo(20 / 140)
    expect(avanzamentoDellOmbra(OMBRE, "europa")).toBe(0)
  })
})

describe("la mappa, il calendario, l'orologio", () => {
  it("la mappa si apre a richiesta, col sito e chi l'ha fatta; solo per un satellite", async () => {
    await apri()
    const mappa = await screen.findByRole("radio", { name: "Mappa" })
    expect(chiamate().some((u) => u.includes("/planner/ground"))).toBe(false)
    fireEvent.click(mappa)
    await screen.findByRole("application", { name: /^Mappa della striscia vicino a Colle/ })
    const chi = await screen.findByRole("link", { name: "\u00a9 OpenStreetMap contributors" })
    expect(chi.getAttribute("href")).toBe("https://www.openstreetmap.org/copyright")
    await waitFor(() =>
      expect(chiamate().some((u) => /\/planner\/ground\/\d+\/\d+\/\d+$/u.test(u))).toBe(true),
    )
    fireEvent.click(screen.getByRole("radio", { name: "Disco" }))
    await screen.findByRole("img", { name: /ISS sulla Luna/ })
  })

  it("se OpenStreetMap non risponde lo dice, e Riprova chiede di nuovo le strade", async () => {
    await apri({}, "", { "/planner/ground/": { stato: 504, corpo: {} } })
    fireEvent.click(await screen.findByRole("radio", { name: "Mappa" }))
    await screen.findByText(/OpenStreetMap non risponde/)
    const strade = () => chiamate().filter((u) => /\/planner\/ground\/\d/u.test(u)).length
    const prima = strade()
    fireEvent.click(screen.getByRole("button", { name: "Riprova" }))
    await waitFor(() => expect(strade()).toBe(prima * 2))
    await screen.findByText(/OpenStreetMap non risponde/)
  })

  it("se la mappa non si apre dice perche', con Riprova", async () => {
    await apri({}, "", { "/planner/ground": { stato: 500, corpo: {} } })
    fireEvent.click(await screen.findByRole("radio", { name: "Mappa" }))
    await screen.findByText("Mappa non disponibile")
    screen.getByRole("button", { name: "Riprova" })
  })

  it("un'eclissi non ha la mappa ne' l'orologio, ma il calendario si'", async () => {
    await apri({}, "eclissi")
    await screen.findByRole("button", { name: "Aggiungi al calendario" })
    expect(screen.queryByRole("radio", { name: "Mappa" })).toBeNull()
    expect(screen.queryByText("Orologio di questo computer")).toBeNull()
  })

  it("l'orologio si controlla a richiesta e dice quanto manca", async () => {
    await apri({}, "", {
      "/planner/clock": si({ received_ms: ADESSO + 1400, replied_ms: ADESSO + 1400, server: "x" }),
    })
    const controlla = await screen.findByRole("button", { name: "Controlla" })
    expect(chiamate().some((u) => u.includes("/planner/clock"))).toBe(false)
    fireEvent.click(controlla)
    await screen.findByText(/indietro di 1,4 s: sincronizzalo/)
  })

  it("senza un server dell'ora lo dice", async () => {
    await apri({}, "", { "/planner/clock": { stato: 504, corpo: {} } })
    fireEvent.click(await screen.findByRole("button", { name: "Controlla" }))
    await screen.findByText(/server dell'ora non raggiungibile/)
  })

  it("di un evento passato non c'e' niente da mettere in calendario", async () => {
    await apri({}, "passato")
    await screen.findByText("3 giorni fa")
    expect(screen.queryByRole("button", { name: "Aggiungi al calendario" })).toBeNull()
  })
})
