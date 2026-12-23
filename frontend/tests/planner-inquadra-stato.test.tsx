// @vitest-environment jsdom
/**
 * Lo stato di Planner › Inquadratura (`useInquadra`) letto direttamente, con l'API finta: il setup
 * di partenza, cosa chiede a `frame` e a `create`, la nota, i due setup coi frame, l'inquadratura
 * dai frame, le righe del popover Setup, il confronto, la prova, il salvataggio, i tasti e Esc.
 */
import { QueryClientProvider } from "@tanstack/react-query"
import { act, renderHook, waitFor } from "@testing-library/react"
import type { ReactNode } from "react"
import { afterEach, describe, expect, it, vi } from "vitest"

import type { PlannerObject } from "../src/api/planner"
import { nuoviDati } from "../src/dati"
import type { Foglio } from "../src/PlannerInquadraSchema"
import { type Voce, chiamate, pulisci, rispondi, scritture } from "./banco"
import { CAMPO, PROGETTO, RIG, crea, oggetto, riga } from "./banco-planner"

afterEach(pulisci)

// i progetti del banco portano solo i campi che l'Inquadratura legge
const ogg = (o: Record<string, unknown>) => oggetto(o as Partial<PlannerObject>)

const setup = (id: number, title: string, w: number | null, h: number | null) => ({
  id,
  title,
  focal_mm: 800,
  numbers: { field: { width: w, height: h } },
})
const NEWTON = setup(5, "Newton", 1, 0.7)
// Setup senza il campo scritto dal backend: niente numeri, solo la larghezza, solo l'altezza
const SENZA = { id: 9, title: "? · ?", focal_mm: null, numbers: null }
const LARGO = setup(11, "Largo", 3, null)
const ALTO = setup(12, "Alto", null, 2)
const SENSORI = {
  groups: [
    {
      use: "deep_sky",
      sensors: [
        { id: "imx571", name: "IMX571", pixel_um: 3.76, width_px: 6248, height_px: 4176 },
        { id: "imx294", name: "IMX294", pixel_um: 4.63, width_px: 4144, height_px: 2822 },
      ],
    },
  ],
}
const TROVATO = {
  rig_id: 5,
  rig_key: "newton",
  rig_title: null,
  frames: 120,
  nights: 4,
  done_s: 7200,
  last_night: "2026-10-01",
  filters: [],
  framing: { ra_deg: 10.7, dec_deg: 41.3, rotation_deg: 30, cols: 1, rows: 1, overlap_pct: 20 },
}

type Opz = {
  setup?: number | null
  foglio?: Foglio | null
  onTorna?: () => void
  rigs?: unknown[]
  risposte?: Record<string, Voce>
}

async function monta(o: PlannerObject, opz: Opz = {}) {
  rispondi({
    "/api/v1/gear": { stato: 200, corpo: { rigs: opz.rigs ?? [RIG, NEWTON] } },
    "POST /api/v1/planner/object/m-31/frame": { stato: 200, corpo: CAMPO },
    "POST /api/v1/planner/object/m-31/create": { stato: 200, corpo: crea() },
    "/api/v1/planner/sensors": { stato: 200, corpo: SENSORI },
    ...opz.risposte,
  })
  vi.resetModules()
  const { useInquadra } = await import("../src/PlannerInquadraStato")
  const i18n = await import("../src/i18n")
  const dati = await import("../src/PlannerDati")
  const schema = await import("../src/PlannerInquadraSchema")
  const { SCHEMI } = await import("../src/PlannerInquadraPose")
  const { frameDelSetup } = await import("../src/PlannerInquadraSetup")
  const client = nuoviDati({ retry: false })
  const wrapper = ({ children }: { children: ReactNode }) => (
    <QueryClientProvider client={client}>{children}</QueryClientProvider>
  )
  const h = renderHook(
    () =>
      useInquadra({
        oggetto: o,
        setupIniziale: opz.setup ?? null,
        sito: "Casa",
        onTorna: opz.onTorna ?? (() => {}),
        foglio: opz.foglio ?? null,
      }),
    { wrapper },
  )
  return { h, ...i18n, ...dati, disponi: schema.disponi, SCHEMI, frameDelSetup }
}

const corpi = (fine: string) =>
  scritture()
    .filter((x) => x.url.endsWith(fine))
    .map((x) => x.corpo as Record<string, unknown>)

const tasto = (key: string) => ({ key, preventDefault: vi.fn() }) as never

describe("il setup di partenza", () => {
  it("senza progetti ne' frame: il primo setup col campo scritto, gli altri senza campo", async () => {
    const { h } = await monta(oggetto(), { rigs: [SENZA, LARGO, ALTO, RIG] })
    await waitFor(() => expect(h.result.current.tornaA).toBe("Rifrattore"))
    expect(h.result.current.righe.map((x) => [x.id, x.nome, x.senzaCampo, x.sel])).toEqual([
      [9, "? · ?", true, false],
      [11, "Largo", true, false],
      [12, "Alto", true, false],
      [3, "Rifrattore", false, true],
    ])
    // solo setup col campo si confrontano: nessun altro qui
    expect(h.result.current.confronti?.map((x) => x.l)).toEqual(["Nessuno"])
    await waitFor(() => expect(corpi("/frame")[0]).toBeDefined())
    expect(corpi("/frame")[0]).toEqual({
      ra_deg: null,
      dec_deg: null,
      rotation_deg: 0,
      overlap_pct: 20,
      altitude_deg: 30,
      rigs: [3],
      trial: null,
      cols: 1,
      rows: 1,
    })
  })

  it("i frame trovati vincono sul primo setup, il progetto sui frame, la scelta su tutto", async () => {
    const trovato = ogg({ found: [TROVATO] })
    const a = await monta(trovato)
    await waitFor(() => expect(a.h.result.current.tornaA).toBe("Newton"))
    pulisci()
    const b = await monta(ogg({ projects: [PROGETTO], found: [TROVATO] }))
    await waitFor(() => expect(b.h.result.current.tornaA).toBe("Rifrattore"))
    pulisci()
    const c = await monta(trovato, { setup: 3 })
    await waitFor(() => expect(c.h.result.current.tornaA).toBe("Rifrattore"))
    expect(c.h.result.current.righe.find((x) => x.sel)?.id).toBe(3)
  })

  it("nessun setup: la nota chiede il campo e frame non si chiede", async () => {
    const { h, t } = await monta(oggetto(), { rigs: [] })
    await waitFor(() => expect(h.result.current.nota).not.toBeNull())
    expect(h.result.current.nota).toEqual({ segno: "?", l: t("planner.frame.noField") })
    expect(h.result.current.tornaA).toBeNull()
    expect(chiamate().some((u) => u.endsWith("/frame"))).toBe(false)
  })
})

describe("cosa chiede a frame", () => {
  it("l'inquadratura dei frame: centro, rotazione, mosaico e sovrapposizione", async () => {
    const framing = { ...TROVATO.framing, cols: 2, rows: 3, overlap_pct: 15 }
    const { h } = await monta(ogg({ found: [{ ...TROVATO, framing }] }))
    await waitFor(() => expect(corpi("/frame")[0]).toBeDefined())
    expect(corpi("/frame")[0]).toMatchObject({
      ra_deg: 10.7,
      dec_deg: 41.3,
      rotation_deg: 30,
      overlap_pct: 15,
      rigs: [5],
      cols: 2,
      rows: 3,
    })
    expect([h.result.current.rot, h.result.current.cols, h.result.current.rows]).toEqual([30, 2, 3])
    expect(h.result.current.ov).toBe(15)
  })

  it("il progetto del setup da' la sua inquadratura", async () => {
    const { h } = await monta(ogg({ projects: [PROGETTO] }))
    await waitFor(() => expect(corpi("/frame")[0]).toBeDefined())
    expect(corpi("/frame")[0]).toMatchObject({ ra_deg: 10.68, rotation_deg: 20, rigs: [3] })
    expect(h.result.current.rot).toBe(20)
  })

  it("ruota gira nel mezzo giro, il mosaico si cambia", async () => {
    const { h } = await monta(oggetto())
    await waitFor(() => expect(h.result.current.tornaA).toBe("Rifrattore"))
    act(() => h.result.current.ruota(-10.4))
    expect(h.result.current.rot).toBe(170)
    act(() => h.result.current.ruota(365))
    expect(h.result.current.rot).toBe(5)
    act(() => h.result.current.cambiaMosaico({ cols: 3, rows: 2, ov: 30 }))
    expect([h.result.current.rot, h.result.current.cols, h.result.current.rows]).toEqual([5, 3, 2])
    expect(h.result.current.ov).toBe(30)
    await waitFor(() =>
      expect(corpi("/frame").at(-1)).toMatchObject({
        rotation_deg: 5,
        cols: 3,
        rows: 2,
        overlap_pct: 30,
      }),
    )
  })
})

describe("la nota", () => {
  it("l'Attrezzatura che non risponde: riprova la richiede", async () => {
    const { h, t } = await monta(oggetto(), {
      risposte: { "/api/v1/gear": { stato: 500, corpo: {} } },
    })
    await waitFor(() => expect(h.result.current.nota?.segno).toBe("!"))
    expect(h.result.current.nota?.l).toBe(t("state.unreachable"))
    const prima = chiamate().filter((u) => u.endsWith("/gear")).length
    act(() => h.result.current.nota?.riprova?.())
    await waitFor(() =>
      expect(chiamate().filter((u) => u.endsWith("/gear")).length).toBeGreaterThan(prima),
    )
  })

  it.each([
    [404, "?", "object.gone", false],
    [409, "?", "planner.frame.noField", false],
    [500, "!", "state.unreachable", true],
  ])("frame risponde %i", async (stato, segno, chiave, riprova) => {
    const { h, t } = await monta(oggetto(), {
      risposte: { "POST /api/v1/planner/object/m-31/frame": { stato, corpo: {} } },
    })
    await waitFor(() => expect(h.result.current.nota).not.toBeNull())
    expect(h.result.current.nota?.segno).toBe(segno)
    expect(h.result.current.nota?.l).toBe(t(chiave as never))
    expect(h.result.current.nota?.riprova !== undefined).toBe(riprova)
    if (riprova) {
      const prima = chiamate().filter((u) => u.endsWith("/frame")).length
      act(() => h.result.current.nota?.riprova?.())
      await waitFor(() =>
        expect(chiamate().filter((u) => u.endsWith("/frame")).length).toBeGreaterThan(prima),
      )
    }
  })

  it("tutto risponde: nessuna nota", async () => {
    const { h } = await monta(oggetto())
    await waitFor(() => expect(h.result.current.s0).not.toBeNull())
    expect(h.result.current.nota).toBeNull()
  })
})

describe("due setup coi frame", () => {
  const conDue = () =>
    ogg({
      projects: [
        PROGETTO,
        { ...PROGETTO, id: 8, rig_id: 9, done_s: 0 },
        { ...PROGETTO, id: 9, rig_id: null, done_s: 500 },
      ],
      found: [TROVATO],
    })

  it("li elenca e passa all'altro", async () => {
    const { h, t, numero, oreEMinuti } = await monta(conDue())
    await waitFor(() => expect(h.result.current.tornaA).toBe("Rifrattore"))
    const elenco = [
      t("planner.plan.two.item", { setup: "Rifrattore", ore: oreEMinuti(3600) }),
      t("planner.plan.two.item", { setup: "newton", ore: oreEMinuti(7200) }),
    ].join(t("unit.and"))
    expect(h.result.current.due?.l).toBe(
      t("planner.plan.two", { id: "M 31", n: numero(2), elenco, setup: "Rifrattore" }),
    )
    expect(h.result.current.due?.alt.map((x) => x.l)).toEqual([
      t("planner.plan.switch", { setup: "newton" }),
    ])
    act(() => h.result.current.due?.alt[0]?.on())
    await waitFor(() => expect(h.result.current.tornaA).toBe("Newton"))
    expect(h.result.current.due?.alt.map((x) => x.l)).toEqual([
      t("planner.plan.switch", { setup: "Rifrattore" }),
    ])
  })

  it("un setup solo coi frame: niente", async () => {
    const { h } = await monta(ogg({ projects: [PROGETTO] }))
    await waitFor(() => expect(h.result.current.tornaA).toBe("Rifrattore"))
    expect(h.result.current.due).toBeNull()
  })

  it("vaiSetup rimette tutto come nuovo", async () => {
    const { h } = await monta(conDue())
    await waitFor(() => expect(h.result.current.pc).toBeDefined())
    act(() => {
      h.result.current.setPop("setup")
      h.result.current.ruota(50)
      h.result.current.setPriorita("high")
    })
    act(() => h.result.current.confronti?.[1]?.on())
    expect(h.result.current.confronti?.[1]?.sel).toBe(true)
    expect(h.result.current.prio).toBe("high")
    act(() => h.result.current.vaiSetup(5))
    expect(h.result.current.pop).toBeNull()
    expect(h.result.current.rot).toBe(30)
    expect(h.result.current.prio).toBe("medium")
    expect(h.result.current.tornaA).toBe("Newton")
    expect(h.result.current.confronti?.map((x) => [x.l, x.sel])).toEqual([
      ["Nessuno", true],
      ["Rifrattore", false],
    ])
  })

  it("vaiSetup su un altro tiene il confronto", async () => {
    const { h } = await monta(oggetto(), {
      rigs: [RIG, NEWTON, { ...NEWTON, id: 6, title: "Mak" }],
    })
    await waitFor(() => expect(h.result.current.tornaA).toBe("Rifrattore"))
    act(() => h.result.current.confronti?.[2]?.on())
    act(() => h.result.current.vaiSetup(5))
    expect(h.result.current.confronti?.map((x) => [x.l, x.sel])).toEqual([
      ["Nessuno", false],
      ["Rifrattore", false],
      ["Mak", true],
    ])
  })
})

describe("l'inquadratura dai frame", () => {
  it("confermata, poi spostata e rimessa", async () => {
    const { h, t, numero, gradi } = await monta(ogg({ found: [TROVATO] }))
    await waitFor(() => expect(h.result.current.inq).not.toBeNull())
    const sub = t("planner.framing.sub", { n: numero(120), notti: numero(4), rot: gradi(30) })
    expect(h.result.current.inq).toMatchObject({
      segno: "?",
      l: t("planner.framing.title"),
      sub,
      az: t("planner.framing.ok"),
    })
    act(() => h.result.current.inq?.on())
    expect(h.result.current.inq).toMatchObject({ segno: "\u{2713}", sub, az: null })
    act(() => h.result.current.ruota(40))
    const ruotata = t("planner.framing.moved.rotation", { a: gradi(30), b: gradi(40) })
    expect(h.result.current.inq).toMatchObject({
      segno: "!",
      l: t("planner.framing.moved"),
      sub: ruotata,
      az: t("planner.framing.back"),
    })
    act(() => h.result.current.cambiaMosaico({ cols: 2, rows: 1, ov: 20 }))
    const mos = t("planner.framing.moved.mosaic", {
      a: h.result.current.mos(1, 1),
      b: h.result.current.mos(2, 1),
    })
    expect(h.result.current.inq?.sub).toBe(`${ruotata} \u{00b7} ${mos}`)
    act(() => h.result.current.inq?.on())
    expect(h.result.current.rot).toBe(30)
    expect(h.result.current.inq).toMatchObject({ segno: "?", az: t("planner.framing.ok") })
  })

  it("le righe e la sovrapposizione spostano il mosaico", async () => {
    const { h, t } = await monta(ogg({ found: [TROVATO] }))
    await waitFor(() => expect(h.result.current.inq).not.toBeNull())
    const uno = h.result.current.mos(1, 1)
    act(() => h.result.current.cambiaMosaico({ cols: 1, rows: 2, ov: 20 }))
    expect(h.result.current.inq?.sub).toBe(
      t("planner.framing.moved.mosaic", { a: uno, b: h.result.current.mos(1, 2) }),
    )
    act(() => h.result.current.cambiaMosaico({ cols: 1, rows: 1, ov: 25 }))
    expect(h.result.current.inq?.sub).toBe(t("planner.framing.moved.mosaic", { a: uno, b: uno }))
  })

  it("senza notti e con un mosaico", async () => {
    const framing = { ...TROVATO.framing, cols: 2, rows: 2 }
    const { h, t, numero, gradi } = await monta(
      ogg({ found: [{ ...TROVATO, nights: null, framing }] }),
    )
    await waitFor(() => expect(h.result.current.inq).not.toBeNull())
    expect(h.result.current.inq?.sub).toBe(
      t("planner.framing.sub.noNights", { n: numero(120), rot: gradi(30) }) +
        t("planner.framing.mosaic", { m: h.result.current.mos(2, 2) }),
    )
  })

  it("un mosaico di una riga sola resta un mosaico", async () => {
    const framing = { ...TROVATO.framing, cols: 2, rows: 1 }
    const { h, t } = await monta(ogg({ found: [{ ...TROVATO, framing }] }))
    await waitFor(() => expect(h.result.current.inq).not.toBeNull())
    expect(h.result.current.inq?.sub).toContain(
      t("planner.framing.mosaic", { m: h.result.current.mos(2, 1) }),
    )
  })

  it("col progetto, o senza frame inquadrati, niente", async () => {
    const a = await monta(ogg({ projects: [{ ...PROGETTO, rig_id: 5 }], found: [TROVATO] }))
    await waitFor(() => expect(a.h.result.current.tornaA).toBe("Newton"))
    expect(a.h.result.current.inq).toBeNull()
    pulisci()
    const b = await monta(ogg({ found: [{ ...TROVATO, framing: null }] }))
    await waitFor(() => expect(b.h.result.current.tornaA).toBe("Newton"))
    expect(b.h.result.current.inq).toBeNull()
  })
})

describe("il popover Setup", () => {
  it("righe con progetto, frame e campo; il campo si chiede solo aperto", async () => {
    const o = ogg({
      projects: [PROGETTO, { ...PROGETTO, id: 8, rig_id: 5, goal_s: null, done_s: 1800 }],
      found: [{ ...TROVATO, rig_id: 9, frames: 10, done_s: 600 }],
    })
    const { h, t, oreEMinuti, frameDelSetup } = await monta(o, { rigs: [RIG, NEWTON, SENZA] })
    await waitFor(() => expect(h.result.current.tornaA).toBe("Rifrattore"))
    expect(h.result.current.righe.map((x) => [x.progetto, x.frame])).toEqual([
      [t("planner.setup.project", { fatte: oreEMinuti(3600), ob: oreEMinuti(14400) }), null],
      [t("planner.setup.project.noGoal", { fatte: oreEMinuti(1800) }), null],
      [null, frameDelSetup(600, 10)],
    ])
    expect(h.result.current.righe.every((x) => x.campo === null)).toBe(true)
    await waitFor(() => expect(corpi("/frame").length).toBe(1))
    act(() => h.result.current.setPop("setup"))
    await waitFor(() => expect(h.result.current.righe[1]?.campo).not.toBeNull())
    expect(h.result.current.righe[0]?.campo?.name).toBe("Rifrattore")
    expect(h.result.current.righe[2]?.campo).toBeNull()
    expect(corpi("/frame").map((c) => [c.rigs, c.cols, c.rows])).toEqual(
      expect.arrayContaining([
        [[3], 1, 1],
        [[5], 1, 1],
      ]),
    )
  })

  it("il confronto chiede il secondo campo e lo dice tratteggiato", async () => {
    const { h, t, campoScritto } = await monta(oggetto())
    await waitFor(() => expect(h.result.current.s0).not.toBeNull())
    const campo = t("planner.frame.label", {
      setup: "Rifrattore",
      campo: campoScritto(2.5, 1.7),
    })
    expect(h.result.current.campoL).toBe(campo)
    expect(h.result.current.s2).toBeNull()
    expect(h.result.current.confronti?.map((x) => [x.l, x.sel])).toEqual([
      ["Nessuno", true],
      ["Newton", false],
    ])
    act(() => h.result.current.confronti?.[1]?.on())
    await waitFor(() => expect(h.result.current.s2).not.toBeNull())
    expect(h.result.current.campoL).toBe(
      campo + t("planner.frame.schema.dashed", { setup: "Newton" }),
    )
    expect(corpi("/frame").at(-1)).toMatchObject({ rigs: [5], cols: 1, rows: 1 })
    act(() => h.result.current.confronti?.[0]?.on())
    expect(h.result.current.confronti?.[0]?.sel).toBe(true)
  })
})

describe("le scritte della colonna", () => {
  it("oggetto con due assi, uno, nessuno", async () => {
    const a = await monta(oggetto())
    const { t, misuraAngolare } = a
    expect(a.h.result.current.oggettoL).toBe(
      t("planner.frame.schema.object", {
        id: "M 31",
        d: t("planner.frame.size", { l: misuraAngolare(190), a: misuraAngolare(60) }),
      }),
    )
    pulisci()
    const b = await monta(ogg({ size_minor_arcmin: null }))
    expect(b.h.result.current.oggettoL).toBe(
      t("planner.frame.schema.object", { id: "M 31", d: misuraAngolare(190) }),
    )
    pulisci()
    const base = oggetto()
    const c = await monta({ ...base, row: { ...base.row, size_arcmin: null } })
    expect(c.h.result.current.oggettoL).toBe(
      t("planner.frame.schema.object.noSize", { id: "M 31" }),
    )
  })

  it("centro e copia dal catalogo, poi dall'inquadratura", async () => {
    const a = await monta(oggetto())
    const { t, cieloSecondi, gradi } = a
    expect(a.h.result.current.centroL).toBe(
      t("planner.frame.centre", { ...cieloSecondi(10.68, 41.27), rot: gradi(0) }),
    )
    expect(a.h.result.current.copiaL).toBe(
      t("planner.frame.copy.text", { ...cieloSecondi(10.68, 41.27), rot: gradi(0) }),
    )
    expect(a.h.result.current.campoL).toBe("")
    pulisci()
    const b = await monta(ogg({ found: [TROVATO] }))
    expect(b.h.result.current.centroL).toBe(
      t("planner.frame.centre", { ...cieloSecondi(10.7, 41.3), rot: gradi(30) }),
    )
  })

  it("l'altezza di adesso, senza sito, fuori dalla notte", async () => {
    const ora = Date.now()
    const track = [
      {
        at: new Date(ora - 600_000).toISOString(),
        altitude_deg: 40,
        azimuth_deg: 90,
        horizon_deg: null,
      },
      {
        at: new Date(ora + 7200_000).toISOString(),
        altitude_deg: 50,
        azimuth_deg: 100,
        horizon_deg: null,
      },
    ]
    const a = await monta(ogg({ track }))
    expect(a.h.result.current.oraL).toBe(a.gradi(40))
    expect(a.h.result.current.adesso?.altitude_deg).toBe(40)
    pulisci()
    const b = await monta(ogg({ state: "no_site", track }))
    expect(b.h.result.current.oraL).toBe(b.t("state.noSite.word"))
    pulisci()
    const c = await monta(oggetto())
    expect(c.h.result.current.oraL).toBe("\u{2014}")
  })
})

describe("il setup virtuale", () => {
  it("apre con la focale del setup, chiede i sensori, prova e lascia", async () => {
    const { h, t } = await monta(oggetto())
    await waitFor(() => expect(h.result.current.pc).toBeDefined())
    expect(chiamate().some((u) => u.includes("/planner/sensors"))).toBe(false)
    expect(h.result.current.usaProva).toBeNull()
    act(() => h.result.current.apriProva())
    expect(h.result.current.pop).toBe("trial")
    expect(h.result.current.dati.focale).toBe("530")
    await waitFor(() => expect(h.result.current.idSensore).toBe("imx571"))
    act(() => h.result.current.cambiaProva({ ...h.result.current.dati, sensore: "imx294" }))
    expect(h.result.current.idSensore).toBe("imx294")
    const trial = {
      focal_mm: 530,
      factor: 1,
      pixel_um: 4.63,
      width_px: 4144,
      height_px: 2822,
      aperture_mm: null,
    }
    await waitFor(() =>
      expect(corpi("/frame").at(-1)).toMatchObject({ rigs: [], trial, cols: 1, rows: 1 }),
    )
    act(() => h.result.current.usaProva?.())
    expect(h.result.current.prova).toBe(true)
    expect(h.result.current.pop).toBeNull()
    expect(h.result.current.nomeSetup).toBe(t("planner.trial.title"))
    expect(h.result.current.confronti).toBeNull()
    expect(h.result.current.righe.some((x) => x.sel)).toBe(false)
    await waitFor(() => expect(corpi("/create").at(-1)).toMatchObject({ trial, camera: "mono" }))
    expect(corpi("/create").at(-1)).not.toHaveProperty("rig_id")
    expect(corpi("/frame").at(-1)).toMatchObject({ rigs: [], trial })
    expect(h.result.current.salvataggio).toBeNull()
    expect(h.result.current.avvisoSalva).toBeNull()
    act(() => h.result.current.lasciaProva())
    expect(h.result.current.prova).toBe(false)
    expect(h.result.current.nomeSetup).toBe("Rifrattore")
  })

  it("la focale scritta resta, zero non prova, la camera cambiata rifa' il piano", async () => {
    const { h } = await monta(oggetto())
    await waitFor(() => expect(h.result.current.pc).toBeDefined())
    act(() => h.result.current.cambiaProva({ ...h.result.current.dati, focale: "250" }))
    act(() => h.result.current.apriProva())
    expect(h.result.current.dati.focale).toBe("250")
    await waitFor(() => expect(h.result.current.idSensore).toBe("imx571"))
    act(() => h.result.current.cambiaProva({ ...h.result.current.dati, focale: "0" }))
    expect(h.result.current.usaProva).toBeNull()
    act(() => h.result.current.setPriorita("high"))
    act(() => h.result.current.cambiaProva({ ...h.result.current.dati, camera: "mono" }))
    expect(h.result.current.prio).toBe("high")
    act(() => h.result.current.cambiaProva({ ...h.result.current.dati, camera: "color" }))
    expect(h.result.current.prio).toBe("medium")
  })

  it("un setup senza focale apre la prova vuota", async () => {
    const { h } = await monta(oggetto(), { rigs: [{ ...RIG, focal_mm: null }] })
    await waitFor(() => expect(h.result.current.tornaA).toBe("Rifrattore"))
    act(() => h.result.current.apriProva())
    expect(h.result.current.dati.focale).toBe("")
  })
})

describe("cosa chiede a create", () => {
  it("setup, schema, righe e stelle", async () => {
    const { h } = await monta(oggetto())
    await waitFor(() => expect(corpi("/create")[0]).toBeDefined())
    expect(corpi("/create")[0]).toEqual({
      rig_id: 3,
      camera: "mono",
      scheme: null,
      filters: null,
      stars: null,
      star_filters: null,
      cols: 1,
      rows: 1,
    })
    const righe = [{ filter: "Ha", goal_s: 3600, exposure_s: 300 }]
    act(() => h.result.current.setRigheCrea(righe as never))
    await waitFor(() => expect(corpi("/create").at(-1)?.filters).toEqual(righe))
    act(() => h.result.current.cambiaSchema("lrgb"))
    await waitFor(() =>
      expect(corpi("/create").at(-1)).toMatchObject({ scheme: "lrgb", filters: null }),
    )
    act(() => h.result.current.cambiaStelle(true, righe as never))
    await waitFor(() =>
      expect(corpi("/create").at(-1)).toMatchObject({ stars: true, star_filters: righe }),
    )
  })
})

describe("Salva", () => {
  const goal = (filter: string, panel: number) => ({
    filter,
    panel,
    goal_s: 7200,
    exposure_s: 300,
    binning: null,
  })

  it("un progetto nuovo, col nome scritto", async () => {
    const { h } = await monta(oggetto())
    await waitFor(() => expect(h.result.current.salvataggio).not.toBeNull())
    expect(h.result.current.salvataggio).toEqual({
      nuovo: {
        catalog_slug: "m-31",
        name: null,
        rig_id: 3,
        framing: {
          ra_deg: 10.68,
          dec_deg: 41.27,
          rotation_deg: 0,
          cols: 1,
          rows: 1,
          overlap_pct: 20,
        },
        goals: [goal("Ha", 0), goal("OIII", 0)],
        stars: [],
        priority: "medium",
      },
    })
    expect(h.result.current.nomeScritto).toBe("M 31")
    act(() => h.result.current.setNome("  Andromeda  "))
    expect(h.result.current.nomeScritto).toBe("  Andromeda  ")
    expect(h.result.current.salvataggio).toMatchObject({ nuovo: { name: "Andromeda" } })
    act(() => h.result.current.setNome(" M 31 "))
    expect(h.result.current.salvataggio).toMatchObject({ nuovo: { name: null } })
    act(() => h.result.current.setNome("   "))
    expect(h.result.current.salvataggio).toMatchObject({ nuovo: { name: null } })
    act(() => h.result.current.setPriorita("low"))
    expect(h.result.current.salvataggio).toMatchObject({ nuovo: { priority: "low" } })
  })

  it("il nome proposto da Crea, poi quello del progetto", async () => {
    const a = await monta(oggetto(), {
      risposte: {
        "POST /api/v1/planner/object/m-31/create": {
          stato: 200,
          corpo: crea({ name_default: "Andromeda" }),
        },
      },
    })
    await waitFor(() => expect(a.h.result.current.nomeScritto).toBe("Andromeda"))
    pulisci()
    const b = await monta(ogg({ projects: [{ ...PROGETTO, name: "La mia M31" }] }))
    expect(b.h.result.current.nomeScritto).toBe("La mia M31")
  })

  it("un mosaico da' l'obiettivo a ogni pannello, le stelle all'intero campo", async () => {
    const stelle = [riga({ filter_name: "R", goal_s: 600, exposure_s: 60 })]
    const { h } = await monta(oggetto(), {
      risposte: {
        "POST /api/v1/planner/object/m-31/create": {
          stato: 200,
          corpo: crea({ panels: 2, filters: [riga()], stars: true, star_filters: stelle }),
        },
      },
    })
    await waitFor(() => expect(h.result.current.salvataggio).not.toBeNull())
    expect(h.result.current.salvataggio).toMatchObject({
      nuovo: {
        goals: [goal("Ha", 1), goal("Ha", 2)],
        stars: [{ ...goal("R", 0), goal_s: 600, exposure_s: 60 }],
      },
    })
  })

  it("le stelle spente non vanno nel progetto", async () => {
    const stelle = [riga({ filter_name: "R" })]
    const { h } = await monta(oggetto(), {
      risposte: {
        "POST /api/v1/planner/object/m-31/create": {
          stato: 200,
          corpo: crea({ stars: false, star_filters: stelle }),
        },
      },
    })
    await waitFor(() => expect(h.result.current.salvataggio).not.toBeNull())
    expect(h.result.current.salvataggio).toMatchObject({ nuovo: { stars: [] } })
  })

  it("il progetto dello stesso setup si aggiorna, con l'inquadratura e cosa cambia", async () => {
    const { h, t, gradi } = await monta(ogg({ projects: [PROGETTO] }), {
      risposte: {
        "POST /api/v1/planner/object/m-31/create": { stato: 200, corpo: crea({ project_id: 7 }) },
      },
    })
    await waitFor(() => expect(h.result.current.salvataggio).not.toBeNull())
    expect(h.result.current.salvataggio).toEqual({
      id: 7,
      conferma: false,
      cambi: {
        name: null,
        framing: {
          ra_deg: 10.68,
          dec_deg: 41.27,
          rotation_deg: 20,
          cols: 1,
          rows: 1,
          overlap_pct: 20,
        },
        goals: [goal("Ha", 0), goal("OIII", 0)],
        stars: [],
        priority: "medium",
      },
    })
    expect(h.result.current.avvisoSalva).toBe(t("planner.save.same", { id: "M 31" }))
    expect(h.result.current.cambiSalva).toEqual([])
    act(() => h.result.current.ruota(25))
    expect(h.result.current.cambiSalva).toEqual([
      t("planner.save.ask.rotation", { a: gradi(20), b: gradi(25) }),
    ])
    act(() => h.result.current.cambiaMosaico({ cols: 1, rows: 2, ov: 20 }))
    expect(h.result.current.cambiSalva[1]).toBe(
      t("planner.save.ask.mosaic", {
        a: h.result.current.mos(1, 1),
        b: h.result.current.mos(1, 2),
      }),
    )
    act(() => h.result.current.cambiaMosaico({ cols: 2, rows: 1, ov: 20 }))
    expect(h.result.current.cambiSalva).toHaveLength(2)
  })

  it("un progetto contato per nome non prende l'inquadratura finche' non si tocca", async () => {
    const { h } = await monta(ogg({ projects: [{ ...PROGETTO, framing: null }] }), {
      risposte: {
        "POST /api/v1/planner/object/m-31/create": { stato: 200, corpo: crea({ project_id: 7 }) },
      },
    })
    await waitFor(() => expect(h.result.current.salvataggio).not.toBeNull())
    expect(h.result.current.salvataggio).not.toHaveProperty("cambi.framing")
    expect(h.result.current.cambiSalva).toEqual([])
    act(() => h.result.current.ruota(10))
    expect(h.result.current.salvataggio).toHaveProperty("cambi.framing.rotation_deg", 10)
  })

  it("non si salva: Crea dice di no, o non ha risposto", async () => {
    const a = await monta(oggetto(), {
      risposte: {
        "POST /api/v1/planner/object/m-31/create": {
          stato: 200,
          corpo: crea({ can_save: false, reason: "no_goal" }),
        },
      },
    })
    await waitFor(() => expect(a.h.result.current.pc).toBeDefined())
    expect(a.h.result.current.salvataggio).toBeNull()
    pulisci()
    const b = await monta(oggetto(), {
      risposte: { "POST /api/v1/planner/object/m-31/create": { stato: 500, corpo: {} } },
    })
    await waitFor(() => expect(b.h.result.current.crea.isError).toBe(true))
    expect(b.h.result.current.salvataggio).toBeNull()
    expect(b.h.result.current.avvisoSalva).toBeNull()
    expect(b.h.result.current.riassunto).toBe("")
    expect(b.h.result.current.riassuntoBreve).toBe("")
  })

  it("l'avviso degli altri setup", async () => {
    const { h, t } = await monta(oggetto(), {
      risposte: {
        "POST /api/v1/planner/object/m-31/create": {
          stato: 200,
          corpo: crea({ other_setups: ["Newton", "Mak"] }),
        },
      },
    })
    await waitFor(() => expect(h.result.current.avvisoSalva).not.toBeNull())
    expect(h.result.current.avvisoSalva).toBe(
      t("planner.save.other", { id: "M 31", altro: "Newton e Mak", setup: "Rifrattore" }),
    )
  })

  it("nessun avviso senza altri setup", async () => {
    const { h } = await monta(oggetto())
    await waitFor(() => expect(h.result.current.pc).toBeDefined())
    expect(h.result.current.avvisoSalva).toBeNull()
  })
})

describe("In corso e il riassunto", () => {
  it("il progetto in corso, con e senza obiettivo", async () => {
    const a = await monta(ogg({ projects: [PROGETTO] }))
    const { t, oreEMinuti } = a
    await waitFor(() => expect(a.h.result.current.tornaA).toBe("Rifrattore"))
    expect(a.h.result.current.inCorso).toEqual({
      id: 7,
      pct: 25,
      l: t("planner.save.running", {
        fatte: oreEMinuti(3600),
        ob: oreEMinuti(14400),
        setup: "Rifrattore",
      }),
    })
    pulisci()
    const b = await monta(ogg({ projects: [{ ...PROGETTO, goal_s: null, done_pct: null }] }))
    await waitFor(() => expect(b.h.result.current.tornaA).toBe("Rifrattore"))
    expect(b.h.result.current.inCorso).toEqual({
      id: 7,
      pct: 0,
      l: t("planner.save.running.noGoal", { fatte: oreEMinuti(3600), setup: "Rifrattore" }),
    })
    pulisci()
    const c = await monta(oggetto())
    expect(c.h.result.current.inCorso).toBeNull()
  })

  it("il riassunto lungo e breve, mese buono", async () => {
    const { h, t, gradi, oreEMinuti, SCHEMI } = await monta(oggetto())
    await waitFor(() => expect(h.result.current.pc).toBeDefined())
    const schema = `${t(SCHEMI.hoo)} ${oreEMinuti(14400)}`
    const uno = h.result.current.mos(1, 1)
    expect(h.result.current.stagione).toBe("good")
    expect(h.result.current.riassunto).toBe(
      ["M 31", "Rifrattore", gradi(0), uno, schema, t("planner.season.good")].join(" \u{00b7} "),
    )
    expect(h.result.current.riassuntoBreve).toBe(["Rifrattore", uno, schema].join(" \u{00b7} "))
  })

  it("il riassunto col progetto in corso, senza ore totali", async () => {
    const { h, t, oreEMinuti, SCHEMI } = await monta(ogg({ projects: [PROGETTO] }), {
      risposte: {
        "POST /api/v1/planner/object/m-31/create": {
          stato: 200,
          corpo: crea({ total_s: null, reason: "no_hours" } as never),
        },
      },
    })
    await waitFor(() => expect(h.result.current.pc).toBeDefined())
    const breve = t("planner.save.running.short", {
      fatte: oreEMinuti(3600),
      ob: oreEMinuti(14400),
    })
    expect(h.result.current.riassuntoBreve).toBe(
      `${breve} \u{00b7} ` +
        ["Rifrattore", h.result.current.mos(1, 1), `${t(SCHEMI.hoo)} ${oreEMinuti(0)}`].join(
          " \u{00b7} ",
        ),
    )
    expect(h.result.current.riassunto.startsWith(t("planner.save.summary.noHours"))).toBe(true)
  })

  it("senza obiettivo: le due righe lo dicono", async () => {
    const { h, t, oreEMinuti } = await monta(ogg({ projects: [{ ...PROGETTO, goal_s: null }] }), {
      risposte: {
        "POST /api/v1/planner/object/m-31/create": {
          stato: 200,
          corpo: crea({ reason: "no_goal" }),
        },
      },
    })
    await waitFor(() => expect(h.result.current.pc).toBeDefined())
    expect(h.result.current.riassunto.startsWith(`${t("planner.save.summary.noGoal")}M 31`)).toBe(
      true,
    )
    expect(
      h.result.current.riassuntoBreve.startsWith(
        t("planner.save.running.noGoal.short", { fatte: oreEMinuti(3600) }),
      ),
    ).toBe(true)
  })

  it("il riassunto della prova", async () => {
    const { h, t, numero, SCHEMI, oreEMinuti } = await monta(oggetto())
    await waitFor(() => expect(h.result.current.pc).toBeDefined())
    act(() => h.result.current.apriProva())
    await waitFor(() => expect(h.result.current.usaProva).not.toBeNull())
    act(() => h.result.current.usaProva?.())
    await waitFor(() => expect(h.result.current.s0).not.toBeNull())
    const virtuale = t("planner.frame.trial.short", { f: numero(530) })
    const coda = [virtuale, h.result.current.mos(1, 1), `${t(SCHEMI.hoo)} ${oreEMinuti(14400)}`]
    expect(h.result.current.riassuntoBreve).toBe(
      t("planner.save.summary.trial") + coda.join(" \u{00b7} "),
    )
    expect(h.result.current.riassunto.startsWith(`${t("planner.save.summary.trial")}M 31`)).toBe(
      true,
    )
    expect(h.result.current.riassunto).not.toContain(t("planner.season.good"))
    expect(h.result.current.inCorso).toBeNull()
  })

  it.each([
    ["never", { season: "never", months: oggetto().months.map((m) => ({ ...m, good: false })) }],
    ["waiting", { season: "waiting", back_month: 3, window_until: null }],
    ["no_site", { season: "no_site", state: "no_site" as const }],
    ["pending", { season: "pending", state: "pending" as const, months: [] }],
  ])("la stagione %s nel riassunto", async (stagione, o) => {
    const { h, t, nomeDelMese } = await monta(oggetto(o as Partial<PlannerObject>))
    await waitFor(() => expect(h.result.current.pc).toBeDefined())
    expect(h.result.current.stagione).toBe(stagione)
    const atteso = {
      never: t("planner.save.state.never", { sito: "Casa" }),
      waiting: t("planner.season.waiting", { mese: nomeDelMese(3) }),
      no_site: t("planner.save.state.noSite"),
      pending: "mesi buoni in preparazione",
    }[stagione]
    expect(h.result.current.riassunto.endsWith(` \u{00b7} ${atteso}`)).toBe(true)
    expect(h.result.current.meseDiRitorno).toBe(stagione === "waiting" ? nomeDelMese(3) : "")
  })
})

describe("tasti ed Esc", () => {
  it("parentesi ruotano, piu' e meno ingrandiscono nei limiti, A adatta", async () => {
    const { h } = await monta(oggetto())
    await waitFor(() => expect(h.result.current.s0).not.toBeNull())
    const k0 = h.result.current.d.k
    const premi = (key: string) => {
      const e = tasto(key)
      act(() => h.result.current.tasto(e))
      return (e as unknown as { preventDefault: ReturnType<typeof vi.fn> }).preventDefault
    }
    expect(premi("]")).toHaveBeenCalled()
    expect(h.result.current.rot).toBe(1)
    premi("[")
    premi("[")
    expect(h.result.current.rot).toBe(179)
    premi("+")
    expect(h.result.current.d.k / k0).toBeCloseTo(1.25)
    premi("=")
    expect(h.result.current.d.k / k0).toBeCloseTo(1.5625)
    for (let i = 0; i < 20; i++) premi("+")
    expect(h.result.current.d.k / k0).toBeCloseTo(8)
    premi("a")
    expect(h.result.current.d.k).toBeCloseTo(k0)
    premi("-")
    expect(h.result.current.d.k / k0).toBeCloseTo(0.8)
    for (let i = 0; i < 20; i++) premi("-")
    expect(h.result.current.d.k / k0).toBeCloseTo(0.25)
    premi("A")
    expect(h.result.current.d.k).toBeCloseTo(k0)
    act(() => h.result.current.ruota(0))
    premi("+")
    act(() => h.result.current.adatta())
    expect(h.result.current.d.k).toBeCloseTo(k0)
    expect(premi("x")).not.toHaveBeenCalled()
    expect(h.result.current.rot).toBe(0)
  })

  it("il campo sul telefono segue il foglio, Mosaico lo alza", async () => {
    const { h, disponi } = await monta(oggetto(), { foglio: "meta" })
    await waitFor(() => expect(h.result.current.s0).not.toBeNull())
    const punti = [...(CAMPO.setups[0]?.panels.flat() ?? []), ...CAMPO.outline] as [
      number,
      number,
    ][]
    expect(h.result.current.d).toEqual(disponi(0, 0, punti, 1, "meta"))
    act(() => h.result.current.setPop("mos"))
    expect(h.result.current.d).toEqual(disponi(0, 0, punti, 1, "mos"))
    act(() => h.result.current.setPop("setup"))
    expect(h.result.current.d).toEqual(disponi(0, 0, punti, 1, "meta"))
  })

  it("sul desktop Mosaico non sposta il campo", async () => {
    const { h, disponi } = await monta(oggetto())
    await waitFor(() => expect(h.result.current.s0).not.toBeNull())
    act(() => h.result.current.setPop("mos"))
    const punti = [...(CAMPO.setups[0]?.panels.flat() ?? []), ...CAMPO.outline] as [
      number,
      number,
    ][]
    expect(h.result.current.d).toEqual(disponi(0, 0, punti, 1, null))
  })

  it("Esc chiude il popover, poi torna al cielo", async () => {
    const onTorna = vi.fn()
    const { h } = await monta(oggetto(), { onTorna })
    act(() => h.result.current.setPop("setup"))
    act(() => {
      document.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter" }))
    })
    expect(h.result.current.pop).toBe("setup")
    act(() => {
      document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape" }))
    })
    expect(h.result.current.pop).toBeNull()
    expect(onTorna).not.toHaveBeenCalled()
    act(() => {
      document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape" }))
    })
    expect(onTorna).toHaveBeenCalledTimes(1)
    h.unmount()
    document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape" }))
    expect(onTorna).toHaveBeenCalledTimes(1)
  })
})
