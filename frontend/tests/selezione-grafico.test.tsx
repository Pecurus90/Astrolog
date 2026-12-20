// @vitest-environment jsdom
/**
 * Il grafico **Frame per frame** della Selezione da solo (tavola v82, righe 134-157): le misure
 * della tavola (1000 x 260, sul telefono 360 x 190), una barra per frame alta quanto il valore nel
 * campo col 15 % di margine, i segni dello stato, la soglia, la finestra, i tasti e i gesti.
 */
import { cleanup, fireEvent, render, screen } from "@testing-library/react"
import type { ComponentProps } from "react"
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"

import { decimali, giornoDelMese, t } from "../src/i18n"
import type { FrameG } from "../src/SelezioneDati"
import { Grafico } from "../src/SelezioneGrafico"

const SEC = "″"

function fr(id: number, campi: Partial<FrameG> = {}): FrameG {
  return {
    id,
    name: `F${id}.fits`,
    night: "2025-04-28",
    start: "2025-04-28T23:00:00+02:00",
    state: "kept",
    in_scartate: false,
    verdicts: [],
    draft_state: null,
    draft_verdicts: [],
    values: { fwhm: 2 },
    group: "g",
    ...campi,
  } as FrameG
}

type Props = ComponentProps<typeof Grafico>

function props(campi: Partial<Props> = {}): Props {
  return {
    frames: [fr(1, { values: { fwhm: 2 } }), fr(2, { values: { fwhm: 5 } })],
    arcsec: () => true,
    misura: "fwhm",
    misuraB: null,
    linee: false,
    perValore: false,
    tel: false,
    soglia: null,
    cur: null,
    sel: new Set<number>(),
    setCur: vi.fn(),
    setSel: vi.fn(),
    scarta: vi.fn(),
    tieni: vi.fn(),
    usa: () => null,
    giudizio: () => null,
    aiuto: "aiuto",
    scelto: false,
    ...campi,
  }
}

function disegna(campi: Partial<Props> = {}) {
  const p = props(campi)
  const reso = render(<Grafico {...p} />)
  return {
    p,
    c: reso.container,
    rerender: (q: Partial<Props>) => reso.rerender(<Grafico {...p} {...q} />),
  }
}

const barre = (c: HTMLElement) =>
  [...c.querySelectorAll("svg.al-grafico-misura__svg rect[data-serie=barra]")].map((r) => ({
    x: r.getAttribute("x"),
    y: r.getAttribute("y"),
    w: r.getAttribute("width"),
    h: r.getAttribute("height"),
    rx: r.getAttribute("rx"),
    cls: [r.getAttribute("data-stato"), r.getAttribute("class")].filter(Boolean).join(" | "),
  }))
const percorsi = (c: HTMLElement, serie: string) =>
  [...c.querySelectorAll(`svg.al-grafico-misura__svg path[data-serie=${serie}]`)].map((p) => ({
    d: p.getAttribute("d"),
    cls: [p.getAttribute("data-stato"), p.getAttribute("class")].filter(Boolean).join(" | "),
  }))
const gruppo = () => screen.getByRole("group")
// a legend swatch: its series, state and stroke class
const veste = (p: Element | null) =>
  `${p?.getAttribute("data-serie")}:${p?.getAttribute("data-stato")}:${p?.getAttribute("class")}`

beforeEach(() => {
  // the plot box measures 1000 px: a client x is a viewBox x
  vi.spyOn(HTMLElement.prototype, "getBoundingClientRect").mockReturnValue({
    left: 0,
    top: 0,
    width: 1000,
    height: 260,
    right: 1000,
    bottom: 260,
    x: 0,
    y: 0,
    toJSON: () => ({}),
  })
})

afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
})

describe("la geometria della tavola", () => {
  it("sul desktop 1000 x 260, una barra per frame centrata nella sua fetta, alta dal fondo", () => {
    // campo [1,55; 5,45]: 2 e 5 col 15 % di margine; fondo a 246, cima a 12
    const { c } = disegna()
    expect(c.querySelector("svg.al-grafico-misura__svg")?.getAttribute("viewBox")).toBe(
      "0 0 1000 260",
    )
    expect(barre(c)).toEqual([
      { x: "278.5", y: "219.0", w: "14.0", h: "27.0", rx: "4.0", cls: "" },
      { x: "749.5", y: "39.0", w: "14.0", h: "207.0", rx: "4.0", cls: "" },
    ])
  })

  it("le righe a 10, 50 e 90 % del campo e il fondo, con il valore scritto accanto", () => {
    const { c } = disegna()
    const righe = [
      ...c.querySelectorAll("svg.al-grafico-misura__svg line.al-grafico-misura__griglia"),
    ].map((l) => [
      l.getAttribute("x1"),
      l.getAttribute("x2"),
      l.getAttribute("y1"),
      l.getAttribute("y2"),
    ])
    expect(righe).toEqual([
      ["50", "992", "222.6", "222.6"],
      ["50", "992", "129.0", "129.0"],
      ["50", "992", "35.4", "35.4"],
      ["50", "992", "246", "246"],
    ])
    const scritte = [...c.querySelectorAll(".al-grafico-misura__etichetta")]
    expect(scritte.map((s) => s.textContent)).toEqual(
      [1.94, 3.5, 5.06].map((v) => `${decimali(v, 2)}${SEC}`),
    )
    expect(scritte.map((s) => (s as HTMLElement).style.getPropertyValue("--etichetta-y"))).toEqual([
      "85.62%",
      "49.62%",
      "13.62%",
    ])
  })

  it("sul telefono 360 x 190, le fette da 36 a 352", () => {
    const { c } = disegna({ tel: true })
    expect(c.querySelector("svg.al-grafico-misura__svg")?.getAttribute("viewBox")).toBe(
      "0 0 360 190",
    )
    // fetta 158, centro 115 e 273; campo alto da 176 a 12
    expect(barre(c).map((b) => [b.x, b.y, b.h])).toEqual([
      ["108.0", "157.1", "18.9"],
      ["266.0", "30.9", "145.1"],
    ])
  })

  it("il riquadro del gesto e' quello della tavola", () => {
    disegna()
    expect(gruppo().className).toBe("al-sel__blocco-11 al-angolo-2")
  })

  it("con la seconda misura il margine destro fa posto alla sua scala, e un tratto per frame", () => {
    const frames = [
      fr(1, { values: { fwhm: 2, snr: 10 } }),
      fr(2, { values: { fwhm: 5, snr: 40 } }),
    ]
    const { c } = disegna({ frames, misuraB: "snr" })
    // fette da 50 a 950: centri 275 e 725
    expect(barre(c).map((b) => b.x)).toEqual(["268.0", "718.0"])
    const tratti = [...c.querySelectorAll("path.al-grafico-misura__segno-alone")].map((p) =>
      p.getAttribute("d"),
    )
    // snr in [5,5; 44,5]: 10 a 219, 40 a 39
    expect(tratti).toEqual(["M266.5 219.0H283.5", "M716.5 39.0H733.5"])
    expect(
      [...c.querySelectorAll("path.al-grafico-misura__segno")].map((p) => p.getAttribute("d")),
    ).toEqual(tratti)
    expect([...c.querySelectorAll(".al-sel__strato-6")].map((s) => s.textContent)).toEqual(
      [9.4, 25, 40.6].map((v) => decimali(v, v >= 10 ? 1 : 3)),
    )
  })

  it("una barra piu' bassa della sua larghezza resta larga quanto e' alta", () => {
    const frames = [fr(1, { values: { fwhm: 2 } }), fr(2, { values: { fwhm: 2 } })]
    const { c } = disegna({ frames })
    // campo [1,5; 2,5]: 2 sta a meta', 117 sopra il fondo
    expect(barre(c).map((b) => [b.y, b.h])).toEqual([
      ["129.0", "117.0"],
      ["129.0", "117.0"],
    ])
  })

  it("fra cento frame la barra si stringe alla fetta, mai sotto 1,5", () => {
    const molti = Array.from({ length: 150 }, (_, i) =>
      fr(i + 1, { values: { fwhm: 2 + i / 100 } }),
    )
    const { c } = disegna({ frames: molti })
    // fetta 942/150 = 6,28: barra 62 % = 3,89
    expect(new Set(barre(c).map((b) => b.w))).toEqual(new Set(["3.9"]))
    expect(barre(c)[0]?.rx).toBe("1.9")
  })
})

describe("la soglia", () => {
  it("sta nel campo, tratteggiata, con la sua scritta a destra", () => {
    const { c } = disegna({ soglia: 6 })
    // campo [1,4; 6,6]: 6 a 39, 2 a 219
    const linea = c.querySelector("svg.al-grafico-misura__svg line.al-grafico-misura__soglia")
    expect([linea?.getAttribute("y1"), linea?.getAttribute("y2")]).toEqual([
      "38.99999999999997",
      "38.99999999999997",
    ])
    expect(linea?.getAttribute("strokeDasharray") ?? linea?.getAttribute("stroke-dasharray")).toBe(
      "6 5",
    )
    expect(barre(c)[0]?.y).toBe("219.0")
    const scritta = c.querySelector(".al-sel__strato-7") as HTMLElement
    expect(scritta.textContent).toBe(t("selection.chart.bound", { v: `${decimali(6, 2)}${SEC}` }))
    expect(scritta.style.getPropertyValue("--sel-right")).toBe("0.80%")
    expect(scritta.style.getPropertyValue("--sel-top")).toBe("15.00%")
  })

  it("sotto i valori allarga il campo verso il basso", () => {
    const { c } = disegna({ soglia: 1 })
    // campo [0,4; 5,6]: 1 a 219
    const linea = c.querySelector("svg.al-grafico-misura__svg line.al-grafico-misura__soglia")
    expect(linea?.getAttribute("y1")).toBe("219")
  })

  it("senza soglia nessuna linea e nessuna scritta", () => {
    const { c } = disegna()
    expect(c.querySelector("svg.al-grafico-misura__svg line.al-grafico-misura__soglia")).toBeNull()
    expect(c.querySelector(".al-sel__strato-7")).toBeNull()
  })
})

describe("gli stati", () => {
  const frames = [
    fr(1, { values: { fwhm: 2 } }),
    fr(2, { values: { fwhm: 3 }, state: "kept_by_hand" }),
    fr(3, { values: { fwhm: 4 }, state: "discard" }),
    fr(4, { values: { fwhm: 5 }, state: "discard_by_hand" }),
    fr(5, { values: { fwhm: 5 }, state: "discard", in_scartate: true }),
    fr(6, { values: {}, state: "not_measured" }),
  ]

  it("ogni barra porta la classe del suo stato, il segno sotto, e il non misurato un quadratino", () => {
    const { c } = disegna({ frames })
    expect(barre(c).map((b) => b.cls)).toEqual(["", "", "da-scartare", "da-scartare", "scartata"])
    // fetta 157, centri 128,5 285,5 442,5 599,5 756,5 913,5; fondo 246
    expect(percorsi(c, "segno")).toEqual([
      { d: "M283.3 253.0a2.2 2.2 0 1 0 4.4 0a2.2 2.2 0 1 0 -4.4 0", cls: "tenuto" },
      { d: "M439.9 250.4l5.2 5.2m0 -5.2l-5.2 5.2", cls: "" },
      { d: "M596.9 250.4l5.2 5.2m0 -5.2l-5.2 5.2", cls: "" },
      { d: "M753.5 253h6", cls: "scartata | al-tratto--tenue" },
      { d: "M911.0 240h5v5h-5z", cls: "non-misurato | al-tratto--tenue" },
    ])
  })

  it("la legenda dice gli stati, e il non misurato solo quando c'e'", () => {
    const voci = (c: HTMLElement) =>
      [...c.querySelectorAll(".al-comune__riga-65")].map((s) => [
        s.textContent,
        s.querySelector("path")?.getAttribute("d"),
        veste(s.querySelector("path")),
      ])
    const base = [
      [t("selection.state.kept"), "M4 3h6v10h-6z", "legenda:tenuto:"],
      [
        t("selection.state.keptByHand"),
        "M4.4 7.0a2.6 2.6 0 1 0 5.2 0a2.6 2.6 0 1 0 -5.2 0",
        "segno:tenuto:",
      ],
      [t("selection.state.discard"), "M3.5 3.5l7 7m0 -7l-7 7", "legenda:da-scartare:"],
      [t("selection.state.aside"), "M3 7h8", "legenda:scartata:al-tratto--tenue"],
      [t("selection.legend.current"), "M4 3h6v10h-6z", "barra:accesa:al-tratto--accento"],
      [t("selection.legend.selected"), "M4 3h6v10h-6z", "legenda:scelta:al-tratto--accento"],
    ]
    expect(voci(disegna().c)).toEqual(base)
    cleanup()
    expect(voci(disegna({ frames }).c)).toEqual([
      ...base,
      [t("selection.state.notMeasured"), "M4.5 4.5h5v5h-5z", "segno:non-misurato:al-tratto--tenue"],
    ])
  })

  it("la legenda aggiunge la seconda misura e la soglia, in barre o in linee", () => {
    const frames2 = [fr(1, { values: { fwhm: 2, snr: 1 } }), fr(2, { values: { fwhm: 5, snr: 2 } })]
    const coda = (c: HTMLElement) =>
      [...c.querySelectorAll(".al-comune__riga-65")]
        .slice(6)
        .map((s) => [
          s.textContent,
          s.querySelector("path")?.getAttribute("d"),
          veste(s.querySelector("path")),
        ])
    const seconda = t("selection.legend.second", { misura: t("measure.name.snr") })
    expect(coda(disegna({ frames: frames2, misuraB: "snr", soglia: 3 }).c)).toEqual([
      [seconda, "M2 7h10", "legenda:seconda:al-tratto--testo"],
      [t("selection.legend.bound"), "M0 7h14", "legenda:soglia:al-tratto--testo"],
    ])
    cleanup()
    expect(coda(disegna({ frames: frames2, misuraB: "snr", linee: true }).c)).toEqual([
      [seconda, "M0 7h14", "legenda:seconda seconda-linee:al-tratto--testo"],
    ])
  })
})

describe("in linee", () => {
  it("un punto per frame, la linea spezzata fra le notti, il corrente e i selezionati piu' grandi", () => {
    const frames = [
      fr(1, { values: { fwhm: 2, snr: 10 } }),
      fr(2, { values: { fwhm: 5, snr: 40 } }),
      fr(3, { values: { fwhm: 2, snr: 10 }, night: "2025-04-29", state: "discard" }),
      fr(4, { values: { fwhm: 5, snr: 40 }, night: "2025-04-29", in_scartate: true }),
    ]
    const { c } = disegna({ frames, linee: true, misuraB: "snr", cur: 2, sel: new Set([3]) })
    // fette da 50 a 950 di 225: centri 162,5 387,5 612,5 837,5
    const linee = [...c.querySelectorAll("path[data-serie=linea]")].map((p) => [
      `${p.getAttribute("data-stato")} ${p.getAttribute("class")}`,
      p.getAttribute("d"),
    ])
    expect(linee).toEqual([
      [" al-riempi--nessuno al-tratto--testo", "M162.5 219.0L387.5 39.0M612.5 219.0L837.5 39.0"],
      [
        "seconda al-riempi--nessuno al-tratto--testo",
        "M162.5 219.0L387.5 39.0M612.5 219.0L837.5 39.0",
      ],
    ])
    expect(barre(c)).toEqual([])
    expect(percorsi(c, "punto")).toEqual([
      { d: "M159.9 219.0a2.6 2.6 0 1 0 5.2 0a2.6 2.6 0 1 0 -5.2 0", cls: "" },
      { d: "M382.5 39.0a5 5 0 1 0 10 0a5 5 0 1 0 -10 0", cls: "accesa" },
      { d: "M608.5 219.0a4 4 0 1 0 8 0a4 4 0 1 0 -8 0", cls: "accesa" },
      { d: "M834.9 39.0a2.6 2.6 0 1 0 5.2 0a2.6 2.6 0 1 0 -5.2 0", cls: "scartata" },
    ])
    // la notte nuova: un separatore e la sua data
    const sep = [...c.querySelectorAll("line[stroke-dasharray='3 4'], line[strokeDasharray='3 4']")]
    expect(
      sep.map((l) => [l.getAttribute("x1"), l.getAttribute("y1"), l.getAttribute("y2")]),
    ).toEqual([["500", "12", "246"]])
  })

  it("un punto da scartare non acceso ha la sua classe", () => {
    const frames = [
      fr(1, { values: { fwhm: 2 }, state: "discard" }),
      fr(2, { values: { fwhm: 5 } }),
    ]
    const { c } = disegna({ frames, linee: true })
    expect(percorsi(c, "punto").map((p) => p.cls)).toEqual(["da-scartare", ""])
  })
})

describe("acceso e selezionato", () => {
  it("il corrente acceso, i selezionati in evidenza, la scartata accesa perde il grigio", () => {
    const frames = [
      fr(1, { values: { fwhm: 2 } }),
      fr(2, { values: { fwhm: 3 }, state: "discard" }),
      fr(3, { values: { fwhm: 4 }, in_scartate: true }),
      fr(4, { values: { fwhm: 5 }, in_scartate: true }),
    ]
    const { c } = disegna({ frames, cur: 3, sel: new Set([1, 2, 4]) })
    expect(barre(c).map((b) => b.cls)).toEqual([
      "scelta | al-tratto--accento",
      "scelta | al-tratto--accento",
      "accesa | al-tratto--accento",
      "scelta scartata | al-tratto--accento",
    ])
  })
})

describe("le notti sotto il grafico", () => {
  it("una data per notte, all'inizio della sua fetta, e niente se si accavalla", () => {
    const frames = [
      fr(1, { night: "2025-04-27" }),
      fr(2, { night: "2025-04-28" }),
      fr(3, { night: "2025-04-28" }),
      fr(4, { night: "2025-04-29" }),
    ]
    const { c } = disegna({ frames })
    const notti = [...c.querySelectorAll(".al-grafico-misura__gruppo")] as HTMLElement[]
    expect(notti.map((n) => n.textContent)).toEqual(
      ["2025-04-27", "2025-04-28", "2025-04-29"].map((d) => giornoDelMese(d)),
    )
    expect(notti.map((n) => n.style.getPropertyValue("--gruppo-x"))).toEqual([
      "calc(5.00% - 5.00%)",
      "calc(28.55% - 5.00%)",
      "calc(75.65% - 5.00%)",
    ])
    const fondo = c.firstElementChild as HTMLElement
    expect(["--grafico-ml", "--grafico-mr"].map((k) => fondo.style.getPropertyValue(k))).toEqual([
      "5.00%",
      "0.80%",
    ])
  })

  it("per valore niente notti ne' separatori, e le due scritte dell'ordine", () => {
    const frames = [fr(1, { night: "2025-04-27" }), fr(2, { night: "2025-04-28" })]
    const { c } = disegna({ frames, perValore: true })
    expect(c.querySelectorAll(".al-grafico-misura__gruppo")).toHaveLength(0)
    const ordine = c.querySelector(".al-grafico-misura__sotto.al-riga--estesa")
    expect(ordine?.textContent).toBe(t("chart.low") + t("selection.order.to", { misura: "FWHM" }))
  })

  it("una notte vicina all'ultima scritta non si scrive", () => {
    const frames = Array.from({ length: 100 }, (_, i) =>
      fr(i + 1, { night: `2025-04-${String(10 + (i % 3)).padStart(2, "0")}` }),
    )
    const { c } = disegna({ frames })
    // una notte nuova ogni fetta da 9,42: la data, lunga, non lascia posto alla seguente
    const n = c.querySelectorAll(".al-grafico-misura__gruppo").length
    expect(n).toBeGreaterThan(1)
    expect(n).toBeLessThan(100)
  })
})

describe("l'aria", () => {
  it("dice misura e quanti frame, e la seconda misura quando c'e'", () => {
    disegna()
    expect(gruppo().getAttribute("aria-label")).toBe(
      t("selection.chart.aria", { misura: "FWHM", n: "2", filtro: "" }),
    )
    cleanup()
    disegna({ misuraB: "snr" })
    expect(gruppo().getAttribute("aria-label")).toBe(
      t("selection.chart.aria.two", { misura: "FWHM", altra: "SNR", n: "2", filtro: "" }),
    )
    expect(screen.getByText("aiuto").className).toBe("al-testo al-testo--nota al-testo--tenue")
  })
})

describe("i tasti", () => {
  const tre = [fr(1), fr(2), fr(3)]

  it("le frecce passano al frame dopo e prima, fermandosi agli estremi", () => {
    const { p } = disegna({ frames: tre, cur: 2 })
    fireEvent.keyDown(gruppo(), { key: "ArrowRight" })
    fireEvent.keyDown(gruppo(), { key: "ArrowLeft" })
    expect(p.setCur).toHaveBeenNthCalledWith(1, 3)
    expect(p.setCur).toHaveBeenNthCalledWith(2, 1)
    cleanup()
    const q = disegna({ frames: tre, cur: 3 }).p
    fireEvent.keyDown(gruppo(), { key: "ArrowRight" })
    expect(q.setCur).toHaveBeenLastCalledWith(3)
    cleanup()
    const r = disegna({ frames: tre, cur: 1 }).p
    fireEvent.keyDown(gruppo(), { key: "ArrowLeft" })
    expect(r.setCur).toHaveBeenLastCalledWith(1)
  })

  it("S scarta e T tiene il frame corrente, in maiuscolo o minuscolo; Esc svuota la selezione", () => {
    const { p } = disegna({ frames: tre, cur: 2, sel: new Set([1]) })
    fireEvent.keyDown(gruppo(), { key: "S" })
    fireEvent.keyDown(gruppo(), { key: "t" })
    fireEvent.keyDown(gruppo(), { key: "Escape" })
    expect(p.scarta).toHaveBeenCalledWith([2])
    expect(p.tieni).toHaveBeenCalledWith([2])
    expect(p.setSel).toHaveBeenCalledWith(new Set())
  })

  it("un tasto gestito non scorre la pagina, un altro si', e senza frame S e T tacciono", () => {
    disegna({ frames: tre, cur: 2 })
    for (const key of ["ArrowRight", "ArrowLeft", "s", "t"])
      expect(fireEvent.keyDown(gruppo(), { key })).toBe(false)
    expect(fireEvent.keyDown(gruppo(), { key: "x" })).toBe(true)
    cleanup()
    const { p } = disegna({ frames: [] })
    fireEvent.keyDown(gruppo(), { key: "s" })
    fireEvent.keyDown(gruppo(), { key: "t" })
    fireEvent.keyDown(gruppo(), { key: "ArrowRight" })
    expect(p.scarta).not.toHaveBeenCalled()
    expect(p.tieni).not.toHaveBeenCalled()
    expect(p.setCur).not.toHaveBeenCalled()
  })
})

describe("i gesti", () => {
  const quattro = [
    fr(1, { values: { fwhm: 2 } }),
    fr(2, { values: { fwhm: 3 } }),
    fr(3, { values: { fwhm: 4 } }),
    fr(4, { values: { fwhm: 5 } }),
  ]
  // fette di 235,5 da 50: il frame i sta fra 50 + 235,5 i e la fetta dopo
  const X = [100, 300, 600, 900]

  it("un clic porta il frame nel riquadro", () => {
    const { p } = disegna({ frames: quattro })
    fireEvent.pointerDown(gruppo(), { clientX: X[2], button: 0 })
    fireEvent.pointerUp(gruppo(), { clientX: X[2] })
    expect(p.setCur).toHaveBeenCalledWith(3)
    expect(p.setSel).not.toHaveBeenCalled()
  })

  it("un clic fuori dalle fette prende il frame piu' vicino", () => {
    const { p } = disegna({ frames: quattro })
    fireEvent.pointerDown(gruppo(), { clientX: 0, button: 0 })
    fireEvent.pointerUp(gruppo(), { clientX: 0 })
    fireEvent.pointerDown(gruppo(), { clientX: 999, button: 0 })
    fireEvent.pointerUp(gruppo(), { clientX: 999 })
    expect(p.setCur).toHaveBeenNthCalledWith(1, 1)
    expect(p.setCur).toHaveBeenNthCalledWith(2, 4)
  })

  it("il tasto destro non fa niente", () => {
    const { p } = disegna({ frames: quattro })
    fireEvent.pointerDown(gruppo(), { clientX: X[2], button: 2 })
    fireEvent.pointerUp(gruppo(), { clientX: X[2] })
    expect(p.setCur).not.toHaveBeenCalled()
    expect(p.setSel).not.toHaveBeenCalled()
  })

  it.each(["shiftKey", "metaKey", "ctrlKey"])(
    "con %s il clic aggiunge o toglie dalla selezione",
    (k) => {
      const { p } = disegna({ frames: quattro, sel: new Set([1, 3]) })
      fireEvent.pointerDown(gruppo(), { clientX: X[1], button: 0, [k]: true })
      fireEvent.pointerUp(gruppo(), { clientX: X[1] })
      fireEvent.pointerDown(gruppo(), { clientX: X[2], button: 0, [k]: true })
      fireEvent.pointerUp(gruppo(), { clientX: X[2] })
      expect(p.setSel).toHaveBeenNthCalledWith(1, new Set([1, 3, 2]))
      expect(p.setSel).toHaveBeenNthCalledWith(2, new Set([1]))
      expect(p.setCur).not.toHaveBeenCalled()
    },
  )

  it("trascinare seleziona il tratto, col riquadro tratteggiato mentre si trascina", () => {
    const { p, c } = disegna({ frames: quattro, sel: new Set([4]) })
    fireEvent.pointerDown(gruppo(), { clientX: X[2], button: 0 })
    fireEvent.pointerMove(gruppo(), { clientX: X[0] })
    const r = c.querySelector("rect.al-c-misure-frame__barra--accesa")
    expect([
      r?.getAttribute("x"),
      r?.getAttribute("width"),
      r?.getAttribute("y"),
      r?.getAttribute("height"),
    ]).toEqual(["50", "706.5", "12", "234"])
    fireEvent.pointerUp(gruppo(), { clientX: X[0] })
    expect(c.querySelector("rect.al-c-misure-frame__barra--accesa")).toBeNull()
    expect(p.setSel).toHaveBeenCalledWith(new Set([1, 2, 3]))
    expect(p.setCur).not.toHaveBeenCalled()
  })

  it("trascinare con Maiuscolo aggiunge il tratto alla selezione", () => {
    const { p } = disegna({ frames: quattro, sel: new Set([4]) })
    fireEvent.pointerDown(gruppo(), { clientX: X[0], button: 0, shiftKey: true })
    fireEvent.pointerUp(gruppo(), { clientX: X[1] })
    expect(p.setSel).toHaveBeenCalledWith(new Set([4, 1, 2]))
  })

  it("passare sopra accende il frame e ne dice nome, notte, stato, valore e giudizio", () => {
    const giudizio = vi.fn(() => ({ es: "no" as const, s: "✕", t: "fuori" }))
    const frames = quattro.map((f, i) => (i === 3 ? { ...f, state: "discard" as const } : f))
    const { c } = disegna({ frames, cur: 1, giudizio })
    fireEvent.pointerMove(gruppo(), { clientX: X[3] })
    const tip = screen.getByRole("tooltip")
    expect(tip.querySelector(".al-riquadro__titolo")?.textContent).toBe("F4.fits")
    expect(tip.querySelector(".al-riquadro__sotto")?.textContent).toMatch(
      new RegExp(`· ${t("selection.state.discard")}$`),
    )
    expect(tip.querySelector(".al-riquadro__valore")?.textContent).toBe(`${decimali(5, 2)}${SEC}`)
    expect(tip.textContent).toContain("fuori")
    expect(giudizio).toHaveBeenCalledWith(frames[3], "fwhm")
    // a destra del 60 % il riquadro si apre a sinistra
    expect(tip.style.getPropertyValue("--suggerimento-tr")).toBe(
      "translateX(calc(-100% - var(--z-14)))",
    )
    expect(tip.style.getPropertyValue("--suggerimento-x")).toBe("87.42%")
    const guida = c.querySelector("line.al-grafico-misura__cursore")
    expect([
      guida?.getAttribute("x1"),
      guida?.getAttribute("y1"),
      guida?.getAttribute("y2"),
    ]).toEqual(["874.25", "12", "246"])
    expect(barre(c)[3]?.cls).toBe("accesa | al-tratto--accento")
    fireEvent.pointerMove(gruppo(), { clientX: X[1] })
    expect(screen.getByRole("tooltip").style.getPropertyValue("--suggerimento-tr")).toBe(
      "translateX(var(--z-14))",
    )
    fireEvent.pointerLeave(gruppo())
    expect(screen.queryByRole("tooltip")).toBeNull()
  })

  it("sopra il frame corrente, sul telefono o senza frame non si apre niente", () => {
    disegna({ frames: quattro, cur: 4 })
    fireEvent.pointerMove(gruppo(), { clientX: X[3] })
    expect(screen.queryByRole("tooltip")).toBeNull()
    cleanup()
    disegna({ frames: quattro, tel: true })
    fireEvent.pointerMove(gruppo(), { clientX: X[3] })
    expect(screen.queryByRole("tooltip")).toBeNull()
    cleanup()
    const { p } = disegna({ frames: [] })
    fireEvent.pointerDown(gruppo(), { clientX: X[0], button: 0 })
    fireEvent.pointerMove(gruppo(), { clientX: X[1] })
    fireEvent.pointerUp(gruppo(), { clientX: X[1] })
    expect(p.setSel).not.toHaveBeenCalled()
    expect(p.setCur).not.toHaveBeenCalled()
  })

  it("un frame senza la misura dice la lineetta, senza notte ne' ora solo lo stato", () => {
    const frames = [
      fr(1, { values: { fwhm: 2 } }),
      fr(2, { values: {}, state: "not_measured", night: null, start: null, name: null } as never),
    ]
    disegna({ frames })
    fireEvent.pointerMove(gruppo(), { clientX: 700 })
    const tip = screen.getByRole("tooltip")
    expect(tip.querySelector(".al-riquadro__valore")?.textContent).toBe("—")
    expect(tip.querySelector(".al-riquadro__titolo")?.textContent).toBe("")
    expect(tip.querySelector(".al-riquadro__sotto")?.textContent).toBe(
      t("selection.state.notMeasured"),
    )
  })

  it("trascinare tenendo premuto non spegne il frame acceso uscendo", () => {
    disegna({ frames: quattro })
    fireEvent.pointerMove(gruppo(), { clientX: X[1] })
    fireEvent.pointerDown(gruppo(), { clientX: X[1], button: 0 })
    fireEvent.pointerLeave(gruppo())
    expect(screen.getByRole("tooltip")).toBeTruthy()
  })
})

describe("Usa", () => {
  const usa = vi.fn(() => ({
    l: "4,29″",
    aria: "usa aria",
    dove: "dove",
    inUso: false,
    on: vi.fn(),
  }))

  it("solo sul frame scelto dall'utente, misurato, col valore del frame", () => {
    disegna({ cur: 2, usa })
    expect(screen.queryByRole("button", { name: "usa aria" })).toBeNull()
    cleanup()
    disegna({ cur: 2, usa, scelto: true })
    const b = screen.getByRole("button", { name: "usa aria" })
    expect(b.textContent).toBe(t("selection.use", { soglia: "4,29″" }))
    expect(b.getAttribute("title")).toBe("dove")
    expect(usa).toHaveBeenLastCalledWith(expect.objectContaining({ id: 2 }), 5)
    const posto = b.parentElement as HTMLElement
    // centro 756,5 di 1000: a destra del 70 % si apre a sinistra; 5 sta a 39 di 260
    expect(posto.className).toBe("al-sel__sugg al-sel__blocco-14")
    expect(posto.style.getPropertyValue("--sel-left")).toBe("75.65%")
    expect(posto.style.getPropertyValue("--sel-top")).toBe("calc(15.00% - var(--s-3))")
    expect(posto.style.getPropertyValue("--sel-transform")).toBe("translate(-100%,-100%)")
  })

  it("al centro sta sopra il frame, a sinistra si apre a destra", () => {
    const tre = [
      fr(1, { values: { fwhm: 2 } }),
      fr(2, { values: { fwhm: 5 } }),
      fr(3, { values: { fwhm: 3 } }),
    ]
    disegna({ frames: tre, cur: 2, usa, scelto: true })
    const centro = screen.getByRole("button", { name: "usa aria" }).parentElement as HTMLElement
    expect(centro.style.getPropertyValue("--sel-transform")).toBe("translate(-50%,-100%)")
    cleanup()
    disegna({ frames: tre, cur: 1, usa, scelto: true })
    const posto = screen.getByRole("button", { name: "usa aria" }).parentElement as HTMLElement
    expect(posto.style.getPropertyValue("--sel-transform")).toBe("translate(0,-100%)")
    expect(posto.style.getPropertyValue("--sel-top")).toBe("calc(84.23% - var(--s-3))")
  })

  it("gia' in uso dice la soglia in uso, senza bottone", () => {
    const inUso = () => ({ l: "4,29″", aria: "a", dove: "d", inUso: true, on: vi.fn() })
    disegna({ cur: 2, usa: inUso, scelto: true })
    expect(screen.getByText(t("selection.use.done", { soglia: "4,29″" }))).toBeTruthy()
    expect(screen.queryByRole("button", { name: "a" })).toBeNull()
  })

  it("un frame non misurato non ha Usa", () => {
    const u = vi.fn(usa)
    disegna({ frames: [fr(1), fr(2, { values: {} })], cur: 2, usa: u, scelto: true })
    expect(u).not.toHaveBeenCalled()
  })

  it("toccare Usa non e' un clic sul grafico", () => {
    const on = vi.fn()
    const { p } = disegna({
      cur: 2,
      scelto: true,
      usa: () => ({ l: "x", aria: "usa", dove: "", inUso: false, on }),
    })
    const b = screen.getByRole("button", { name: "usa" })
    fireEvent.pointerDown(b, { clientX: 100, button: 0 })
    fireEvent.click(b)
    expect(on).toHaveBeenCalled()
    fireEvent.pointerUp(gruppo(), { clientX: 100 })
    expect(p.setCur).not.toHaveBeenCalled()
  })
})

describe("la finestra", () => {
  // 1000 di larghezza, fette da 5: ne stanno 188
  const molti = Array.from({ length: 400 }, (_, i) => fr(i + 1, { values: { fwhm: 2 + (i % 7) } }))
  const testo = (da: number, a: number) =>
    t("selection.chart.window.text", { da: String(da), a: String(a), n: "400" })

  it("fino a 188 frame si vedono tutti, senza finestra", () => {
    const { c } = disegna({ frames: molti.slice(0, 188) })
    expect(barre(c)).toHaveLength(188)
    expect(c.querySelector(".al-sel__riquadro-1")).toBeNull()
  })

  it("oltre, la finestra segue il frame corrente, al centro", () => {
    const { c } = disegna({ frames: molti, cur: 201 })
    expect(barre(c)).toHaveLength(188)
    expect(c.querySelector(".al-sel__riquadro-1 ~ .al-testo")?.textContent).toBe(testo(107, 294))
    const s = screen.getByRole("slider")
    expect(s.getAttribute("aria-valuenow")).toBe("107")
    expect(s.getAttribute("aria-valuetext")).toBe(testo(107, 294))
    const tratto = c.querySelector(".al-sel__strato-9") as HTMLElement
    expect(["--sel-left", "--sel-width"].map((k) => tratto.style.getPropertyValue(k))).toEqual([
      "26.50%",
      "47.00%",
    ])
  })

  it("all'inizio e in fondo la finestra si ferma agli estremi", () => {
    const { c } = disegna({ frames: molti, cur: 3 })
    expect(c.querySelector(".al-sel__riquadro-1 ~ .al-testo")?.textContent).toBe(testo(1, 188))
    cleanup()
    const d = disegna({ frames: molti, cur: 399 })
    expect(d.c.querySelector(".al-sel__riquadro-1 ~ .al-testo")?.textContent).toBe(testo(213, 400))
    cleanup()
    const e = disegna({ frames: molti, cur: null })
    expect(e.c.querySelector(".al-sel__riquadro-1 ~ .al-testo")?.textContent).toBe(testo(1, 188))
  })

  it("le frecce spostano di quattro quinti e portano il frame nel riquadro", () => {
    const { p, c, rerender } = disegna({ frames: molti, cur: 201 })
    fireEvent.click(screen.getByRole("button", { name: t("shot.next") }))
    // da 106 + 150 oltre 212, l'ultima finestra: frame 213
    expect(p.setCur).toHaveBeenLastCalledWith(213)
    rerender({ cur: 213 })
    expect(c.querySelector(".al-sel__riquadro-1 ~ .al-testo")?.textContent).toBe(testo(213, 400))
    fireEvent.click(screen.getByRole("button", { name: t("shot.prev") }))
    expect(p.setCur).toHaveBeenLastCalledWith(63)
  })

  it("prima dell'inizio si ferma al primo", () => {
    const { p, c } = disegna({ frames: molti, cur: 50 })
    fireEvent.click(screen.getByRole("button", { name: t("shot.prev") }))
    expect(p.setCur).toHaveBeenLastCalledWith(1)
    expect(c.querySelector(".al-sel__riquadro-1 ~ .al-testo")?.textContent).toBe(testo(1, 188))
  })

  it("una finestra spostata a mano resta finche' il frame corrente ci sta", () => {
    const { c, rerender } = disegna({ frames: molti, cur: 201 })
    fireEvent.click(screen.getByRole("button", { name: t("shot.next") }))
    rerender({ cur: 300 })
    expect(c.querySelector(".al-sel__riquadro-1 ~ .al-testo")?.textContent).toBe(testo(213, 400))
    rerender({ cur: 100 })
    expect(c.querySelector(".al-sel__riquadro-1 ~ .al-testo")?.textContent).toBe(testo(6, 193))
  })

  it("una freccia della tastiera riporta la finestra sul frame", () => {
    const { p, c, rerender } = disegna({ frames: molti, cur: 201 })
    fireEvent.click(screen.getByRole("button", { name: t("shot.next") }))
    fireEvent.keyDown(gruppo(), { key: "ArrowRight" })
    expect(p.setCur).toHaveBeenLastCalledWith(202)
    rerender({ cur: 202 })
    expect(c.querySelector(".al-sel__riquadro-1 ~ .al-testo")?.textContent).toBe(testo(108, 295))
  })

  it("sul telefono ne stanno 79, con due misure 72", () => {
    const { c } = disegna({ frames: molti, tel: true })
    expect(barre(c)).toHaveLength(79)
    cleanup()
    const d = disegna({
      frames: molti.map((f) => ({ ...f, values: { ...f.values, snr: 1 } })),
      tel: true,
      misuraB: "snr",
    })
    expect(barre(d.c)).toHaveLength(72)
    cleanup()
    const e = disegna({
      frames: molti.map((f) => ({ ...f, values: { ...f.values, snr: 1 } })),
      misuraB: "snr",
    })
    expect(barre(e.c)).toHaveLength(180)
  })
})
