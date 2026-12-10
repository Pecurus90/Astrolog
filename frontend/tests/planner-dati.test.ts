// @vitest-environment jsdom
/**
 * Le parole del **Planner** (`src/PlannerDati.ts` e gli aiuti dell'Inquadratura): ogni ramo di
 * cio' che `/planner/object/{key}` e il suo `frame` scrivono diventa la frase della tavola v84.
 * Il componente formatta e basta: qui si prova che formatta ogni stato, non che calcola.
 */
import { cleanup, render, screen } from "@testing-library/react"
import { createElement } from "react"
import { describe, expect, it } from "vitest"

import type { PlannerFrame, PlannerObject, SetupFrame } from "../src/api/planner"
import {
  CRITERI_DI_PARTENZA,
  type Criteri,
  altezzaDelMese,
  altriScritti,
  asseDellaNotte,
  campoScritto,
  datiDelCatalogo,
  domanda,
  misuraAngolare,
  nomeDelCatalogo,
  oreDellAsse,
  percorso,
  periodo,
  puntoDiAdesso,
  riassunto,
  tipoECostellazione,
  verso,
} from "../src/PlannerDati"
import { disponi, passoDellaGriglia } from "../src/PlannerInquadraSchema"
import {
  campionamento,
  frameDelSetup,
  notaDelSeeing,
  SceltaDelMosaico,
  SetupVirtuale,
  rigaDelCampo,
} from "../src/PlannerInquadraSetup"

type Punto = PlannerObject["track"][number]
const punto = (at: string, alt: number) => ({ at, altitude_deg: alt }) as unknown as Punto
const TRACCIA = [
  punto("2026-12-08T20:00:00Z", 20),
  punto("2026-12-08T20:30:00Z", 30),
  punto("2026-12-08T21:00:00Z", 40),
  punto("2026-12-08T22:00:00Z", 35),
]

const oggetto = (campi: Partial<PlannerObject>) =>
  ({ best_from: null, best_to: null, months: [], ...campi }) as unknown as PlannerObject

const setup = (campi: Record<string, unknown> = {}, sampling: Record<string, unknown> = {}) =>
  ({
    width_deg: 1.5,
    height_deg: 1,
    scale_arcsec_px: 1.234,
    focal_ratio: 5.6,
    ...campi,
    sampling: { seeing_class: null, bin2_scale: 2.47, pixel_max_um: null, ...sampling },
  }) as unknown as SetupFrame

const criteri = (campi: Partial<Criteri> = {}): Criteri => ({ ...CRITERI_DI_PARTENZA, ...campi })

describe("Planner, le parole del catalogo", () => {
  it("una misura angolare in gradi da 60 arcmin, intera da 10, decimale sotto", () => {
    expect(misuraAngolare(90)).toBe("1,5°")
    expect(misuraAngolare(12.4)).toBe("12′")
    expect(misuraAngolare(3.25)).toContain("3,")
    expect(campoScritto(1.5, 0.5)).toBe("1,5° × 30′")
  })

  it("magnitudine e grandezza quando il catalogo le ha, niente quando no", () => {
    expect(datiDelCatalogo(3.4, 120)).toBe("magnitudine 3,4 · grande 2°")
    expect(datiDelCatalogo(null, null)).toBe("")
  })

  it("tipo e costellazione, ciascuno solo se c'e'", () => {
    expect(tipoECostellazione({ type_code: null, constellation: null })).toBe("")
    expect(tipoECostellazione({ type_code: "zzz", constellation: "Cyg" })).not.toContain("·")
    expect(verso("se")).toBe("sud-est")
  })

  it("i cataloghi coi loro nomi, gli altri insieme", () => {
    expect(nomeDelCatalogo("ngc")).toBe("NGC")
    expect(nomeDelCatalogo("vdb")).toBe("Altri")
  })
})

describe("Planner, la notte dell'oggetto", () => {
  it("il punto del track piu' vicino all'orologio, niente fuori dalla notte", () => {
    expect(puntoDiAdesso([], 0)).toBeNull()
    expect(puntoDiAdesso(TRACCIA, Date.parse("2026-12-08T19:00:00Z"))).toBeNull()
    expect(puntoDiAdesso(TRACCIA, Date.parse("2026-12-08T23:00:00Z"))).toBeNull()
    expect(puntoDiAdesso(TRACCIA, Date.parse("2026-12-08T20:50:00Z"))?.altitude_deg).toBe(40)
  })

  it("l'asse della notte e le sue ore intere", () => {
    const { x } = asseDellaNotte(TRACCIA, 120)
    expect(x("2026-12-08T21:00:00Z")).toBe(60)
    expect(asseDellaNotte([], 100).x("2026-12-08T21:00:00Z")).toBe(0)
    expect(oreDellAsse(TRACCIA, 2).map((o) => o.x)).toEqual(["0.00%", "100.00%"])
  })

  it("il percorso, tutto o solo il tratto utile", () => {
    const tutto = percorso(
      TRACCIA,
      () => 1,
      (a) => a,
    )
    expect(tutto.startsWith("M1.0 20.0L")).toBe(true)
    const utile = percorso(
      TRACCIA,
      () => 1,
      (a) => a,
      ["2026-12-08T20:30:00Z", "2026-12-08T21:00:00Z"],
    )
    expect(utile).toBe("M1.0 30.0L1.0 40.0")
  })

  it("la barra del mese, mai sotto il minimo", () => {
    expect(altezzaDelMese(6 * 3600, 4)).toBe("max(4%, min(100%, 40%))")
  })

  it("il periodo migliore: un mese, un tratto, tutto l'anno o nessuno", () => {
    expect(periodo(oggetto({ best_from: 3, best_to: 3 }), 3)).toBe("A marzo")
    expect(periodo(oggetto({ best_from: 3, best_to: 5 }), 3)).toBe("Da marzo a maggio")
    const buono = [{ good: true }] as unknown as PlannerObject["months"]
    expect(periodo(oggetto({ months: buono }), 3)).toBe("Tutto l'anno")
    expect(periodo(oggetto({}), 3)).toBe("Nessun mese con 3 ore")
  })
})

describe("Planner, i Criteri", () => {
  it("la domanda porta cio' che si e' scritto, e niente di vuoto o illeggibile", () => {
    const c = criteri({
      altri: { ...CRITERI_DI_PARTENZA.altri, magnitude_max: "9,5", dec_min: "−10", ra_min: "x" },
      cost: "Cyg",
    })
    const q = domanda(c, "best", 20)
    expect(q.magnitude_max).toBe(9.5)
    expect(q.dec_min).toBe(-10)
    expect(q.ra_min).toBeNull()
    expect(q.constellation).toBe("Cyg")
    expect(domanda(criteri(), "best", 20).constellation).toBeNull()
    expect(altriScritti(c)).toBe(3)
  })

  it("il riassunto: partenza, poi ogni scelta in parole", () => {
    expect(riassunto(criteri(), 30, "1 h")).toBe(
      "Sopra 30° per almeno 1 h col buio · Luna per la banda larga",
    )
    const tutto = riassunto(
      criteri({
        luna: "none",
        dir: ["s"],
        tipi: ["galaxies"],
        cats: ["messier", "other"],
        arch: "never",
        cost: "Cyg",
      }),
      30,
      "1 h",
    )
    expect(tutto).toContain("Luna: non conta")
    expect(tutto).toContain("galassie")
    expect(tutto).toContain("Messier, Altri")
    expect(tutto).toContain("mai ripresi")
    expect(tutto).toContain("altri criteri: 1")
    expect(riassunto(criteri({ arch: "shot" }), 30, "1 h")).toContain("già ripresi")
  })
})

describe("Inquadratura, le righe del setup", () => {
  it("campo, scala e rapporto focale; senza rapporto niente punto in coda", () => {
    expect(rigaDelCampo(setup())).toBe("1,5° × 1° · 1,23″/px · f/5,6")
    expect(rigaDelCampo(setup({ focal_ratio: null }))).toBe("1,5° × 1° · 1,23″/px")
  })

  it("il mosaico cresce fino al limite dell'API, senza frame il + resta spento", () => {
    const monta = (cols: number, massimo: number | null) =>
      render(
        createElement(SceltaDelMosaico, {
          cols,
          rows: 1,
          sovrapposizione: 20,
          campo: null,
          massimo,
          onMosaico: () => undefined,
          onChiudi: () => undefined,
        }),
      )
    const piu = () => screen.getByRole("button", { name: "Una colonna in più" })
    monta(5, 6)
    expect(piu().getAttribute("aria-disabled")).toBeNull()
    cleanup()
    monta(6, 6)
    expect(piu().getAttribute("aria-disabled")).toBe("true")
    cleanup()
    monta(2, null)
    expect(piu().getAttribute("aria-disabled")).toBe("true")
    cleanup()
  })

  it("il setup virtuale scrive campo e scala come il setup, o chiede la focale", () => {
    const prova = { focale: "", fattore: 1, sensore: null, camera: "mono" as const }
    const monta = (campo: SetupFrame | null) =>
      render(
        createElement(SetupVirtuale, {
          prova,
          onProva: () => undefined,
          gruppi: [],
          sensoriCarico: false,
          campo,
          onUsa: null,
          tornaA: null,
          onTorna: () => undefined,
          onChiudi: () => undefined,
        }),
      )
    monta(setup())
    expect(screen.getByText("Campo 1,5° × 1° · 1,23″/px")).toBeTruthy()
    cleanup()
    monta(null)
    expect(screen.getByText("Scrivi la focale per vedere il campo.")).toBeTruthy()
    cleanup()
  })

  it("il campionamento in ogni classe, col consiglio di planner.md", () => {
    expect(campionamento(setup())).toBe("")
    expect(campionamento(setup({}, { seeing_class: "ideal" }))).toBe("ottimo")
    expect(campionamento(setup({}, { seeing_class: "over" }))).toContain("sovracampionato · ")
    expect(campionamento(setup({}, { seeing_class: "under" }))).toBe(
      "sottocampionato · Dithering e drizzle, con molti frame.",
    )
    const grave = campionamento(setup({}, { seeing_class: "severe_under", pixel_max_um: 3.8 }))
    expect(grave.startsWith("sottocampionato · ")).toBe(true)
    expect(grave).toContain("3,8")
  })

  it("la nota del seeing, una per stato della rotta", () => {
    const campo = (stato: string, s: number | null = null) =>
      ({ seeing_state: stato, seeing_arcsec: s }) as unknown as PlannerFrame
    expect(notaDelSeeing(undefined, "Casa")).toBe("")
    expect(notaDelSeeing(campo("known", 2.5), "Casa")).toContain("2,5")
    expect(notaDelSeeing(campo("no_key"), "Casa")).toBe(
      "Giudizio col seeing previsto: serve la chiave Meteoblue.",
    )
    expect(notaDelSeeing(campo("not_visible"), "Casa")).toContain("Nessuna ora visibile")
    expect(notaDelSeeing(campo("no_forecast"), "Casa")).toContain("Nessun seeing previsto")
  })

  it("i frame del setup e il passo della griglia", () => {
    expect(frameDelSetup(3600, 412)).toContain("412 frame")
    const d = disponi(800, 700, [[30, 20]], 1)
    expect(d.cx).toBe(400)
    expect(passoDellaGriglia(d)).toBe("griglia di 30′")
    expect(passoDellaGriglia({ cx: 0, cy: 0, k: 0.001 })).toBe("griglia di 10°")
  })
})
