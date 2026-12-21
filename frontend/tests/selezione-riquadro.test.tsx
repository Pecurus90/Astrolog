// @vitest-environment jsdom
/**
 * **Il frame** della Selezione da solo (tavola v82, righe 102-131): per ogni stato la parola, il
 * perche', Scarta e Tieni che valgono, il bottone in piu', le misure col giudizio, la formula, il
 * blink; e sul telefono le soglie applicate.
 */
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react"
import type { ComponentProps } from "react"
import { afterEach, describe, expect, it, vi } from "vitest"

import { decimali, giornoDelMese, maiuscola, oraDelSito, t } from "../src/i18n"
import type { FrameG, Gruppo, Regola } from "../src/SelezioneDati"
import { IlFrame, SoglieApplicate } from "../src/SelezioneRiquadro"

const SEC = "\u2033"
const PIU_TARDI = { state: "later", reason: null, same: "later" }

function fr(campi: Partial<FrameG> = {}): FrameG {
  return {
    id: 7,
    name: "M97_L_7.fits",
    night: "2025-04-28",
    start: "2025-04-28T23:07:00+02:00",
    state: "kept",
    in_scartate: false,
    verdicts: [],
    draft_state: null,
    draft_verdicts: [],
    values: { fwhm: 2.5, stars: 800 },
    group: "g",
    preview: PIU_TARDI,
    ...campi,
  } as FrameG
}

const GRUPPO = {
  object_name: "M 97",
  setup_name: "Askar 103",
  filter_name: "L",
  exposure_s: 180,
  gain: 100,
  arcsec: true,
} as Gruppo

function riga(measure: string, campi: Partial<Regola> = {}): Regola {
  return {
    measure,
    enabled: true,
    comparison: ">",
    bound: 3,
    silent: null,
    discards: 2,
    ...campi,
  } as Regola
}

const REGOLE = [riga("fwhm"), riga("stars", { comparison: "<", bound: 100 })]
const FUORI = { rule: "fwhm", comparison: ">", at_limit: false, value: 3.4, bound: 2.9 }

type Props = ComponentProps<typeof IlFrame>

function disegna(campi: Partial<Props> = {}) {
  const p: Props = {
    f: fr(),
    dopo: undefined,
    giro: 0,
    i: 2,
    n: 5,
    gruppo: GRUPPO,
    regole: REGOLE,
    formula: false,
    cartella: null,
    tel: false,
    vai: vi.fn(() => true),
    scarta: vi.fn(),
    tieni: vi.fn(),
    alleSoglie: vi.fn(),
    riporta: vi.fn(),
    ...campi,
  }
  return { p, c: render(<IlFrame {...p} />).container }
}

const stato = (c: HTMLElement) =>
  c.querySelector(".al-sel__colonna-14")?.firstElementChild?.textContent
const perche = (c: HTMLElement) =>
  c.querySelector(".al-sel__colonna-14 .al-testo--nota")?.textContent ?? null
const segno = (c: HTMLElement) => c.querySelector(".al-sel__colonna-14")?.previousElementSibling

afterEach(() => {
  cleanup()
  vi.useRealTimers()
})

describe("lo stato e il suo perche'", () => {
  it("tenuto: niente perche', la scia solo se la soglia Scie e' spenta", () => {
    let c = disegna().c
    expect(stato(c)).toBe(t("selection.state.kept"))
    expect(perche(c)).toBeNull()
    cleanup()
    c = disegna({ f: fr({ values: { trails: 2 } }) }).c
    expect(perche(c)).toBe(t("selection.state.trailOff"))
    cleanup()
    c = disegna({ f: fr({ values: { trails: 2 } }), regole: [riga("trails")] }).c
    expect(perche(c)).toBeNull()
    cleanup()
    c = disegna({
      f: fr({ values: { trails: 2 } }),
      regole: [riga("trails", { enabled: false })],
    }).c
    expect(perche(c)).toBe(t("selection.state.trailOff"))
    cleanup()
    c = disegna({ f: fr({ values: { trails: 0 } }) }).c
    expect(perche(c)).toBeNull()
  })

  it("da scartare: i motivi che scartano, senza quelli al limite", () => {
    const f = fr({
      state: "discard",
      verdicts: [
        FUORI,
        { ...FUORI, rule: "stars", comparison: "<", bound: 100, at_limit: true },
      ] as never,
    })
    const { c } = disegna({ f })
    expect(stato(c)).toBe(t("selection.state.discard"))
    expect(perche(c)).toBe(`FWHM > ${decimali(2.9, 2)}${SEC}`)
    expect(segno(c)?.className).toBe("al-segno al-segno--non-adatta")
    expect(segno(c)?.textContent).toBe("\u2715")
  })

  it("da scartare con due motivi li separa col punto", () => {
    const f = fr({
      state: "discard",
      verdicts: [FUORI, { ...FUORI, rule: "stars", comparison: "<", bound: 100 }] as never,
    })
    expect(perche(disegna({ f }).c)).toBe(
      `FWHM > ${decimali(2.9, 2)}${SEC} \u00b7 ${t("measure.name.stars")} < ${decimali(100, 0)}`,
    )
  })

  it("scartato a mano: la scia se c'e', se no niente", () => {
    let c = disegna({ f: fr({ state: "discard_by_hand", values: { trails: 1 } }) }).c
    expect(stato(c)).toBe(t("selection.state.discardByHand"))
    expect(perche(c)).toBe(t("selection.state.trail"))
    cleanup()
    c = disegna({ f: fr({ state: "discard_by_hand" }) }).c
    expect(perche(c)).toBeNull()
  })

  it("tenuto a mano: cosa farebbero le soglie, se scarterebbero", () => {
    let c = disegna({ f: fr({ state: "kept_by_hand", verdicts: [FUORI] as never }) }).c
    expect(stato(c)).toBe(t("selection.state.keptByHand"))
    expect(perche(c)).toBe(
      t("selection.state.wouldDiscard", { motivi: `FWHM > ${decimali(2.9, 2)}${SEC}` }),
    )
    cleanup()
    c = disegna({
      f: fr({
        state: "kept_by_hand",
        verdicts: [FUORI, { ...FUORI, rule: "stars", comparison: "<", bound: 100 }] as never,
      }),
    }).c
    expect(perche(c)).toBe(
      t("selection.state.wouldDiscard", {
        motivi: `FWHM > ${decimali(2.9, 2)}${SEC} \u00b7 ${t("measure.name.stars")} < ${decimali(100, 0)}`,
      }),
    )
    cleanup()
    c = disegna({ f: fr({ state: "kept_by_hand" }) }).c
    expect(perche(c)).toBeNull()
  })

  it("non misurato: la misura e' in corso", () => {
    const { c } = disegna({ f: fr({ state: "not_measured", values: {} }) })
    expect(stato(c)).toBe(t("selection.state.notMeasured"))
    expect(perche(c)).toBe(t("selection.state.measuring"))
  })

  it("in scartate: la cartella dove sta", () => {
    let c = disegna({ f: fr({ in_scartate: true, state: "discard" }), cartella: "D:/scartate" }).c
    expect(stato(c)).toBe(t("selection.state.aside"))
    expect(perche(c)).toBe("D:/scartate")
    cleanup()
    c = disegna({ f: fr({ in_scartate: true }), cartella: null }).c
    expect(perche(c)).toBeNull()
  })
})

describe("il nome e la riga sotto", () => {
  it("nome, notte, ora, oggetto e filtro, posa, guadagno e setup", () => {
    const { c } = disegna()
    expect(c.querySelector("[role=region] > .al-colonna > b")?.textContent).toBe("M97_L_7.fits")
    expect(c.querySelector("[role=region] > .al-colonna > .al-testo--nota")?.textContent).toBe(
      [
        giornoDelMese("2025-04-28"),
        oraDelSito("2025-04-28T23:07:00+02:00"),
        "M 97 L",
        "180 s",
        t("selection.combo.gain", { g: "100" }),
        "Askar 103",
      ].join(" \u00b7 "),
    )
    expect(c.querySelector("[role=region] > .al-riga > .al-testo--piccolo")?.textContent).toBe(
      t("selection.frame.position", { i: "3", n: "5", filtro: "L" }),
    )
  })

  it("cio' che manca non si scrive, e il filtro che manca si dice", () => {
    const g = { ...GRUPPO, filter_name: null, exposure_s: null, gain: null, setup_name: null }
    const f = fr({ night: null, start: null, name: null } as never)
    const { c } = disegna({ f, gruppo: g as Gruppo })
    expect(c.querySelector("[role=region] > .al-colonna > b")?.textContent).toBe("")
    expect(c.querySelector("[role=region] > .al-colonna > .al-testo--nota")?.textContent).toBe(
      `M 97 ${t("filters.none")}`,
    )
  })
})

describe("Scarta e Tieni", () => {
  const casi = [
    // stato, Scarta premuto, parola di Scarta, Scarta vale, Tieni premuto, parola di Tieni, Tieni vale
    [{}, "false", "selection.frame.discard", true, "true", "selection.state.kept", false],
    [
      { state: "kept_by_hand" },
      "false",
      "selection.frame.discard",
      true,
      "true",
      "selection.state.kept",
      true,
    ],
    [
      { state: "discard" },
      "true",
      "selection.state.discard",
      true,
      "false",
      "selection.frame.keepAnyway",
      true,
    ],
    [
      { state: "discard_by_hand" },
      "true",
      "selection.state.discard",
      false,
      "false",
      "selection.frame.keep",
      true,
    ],
    [
      { state: "not_measured" },
      "false",
      "selection.frame.discard",
      true,
      "false",
      "selection.frame.keep",
      true,
    ],
    [
      { in_scartate: true },
      "false",
      "selection.frame.discard",
      false,
      "false",
      "selection.frame.keep",
      false,
    ],
  ] as const

  it.each(casi)("%o", (campi, koP, ko, koVale, okP, ok, okVale) => {
    const { p } = disegna({ f: fr(campi as Partial<FrameG>) })
    const s = screen.getByRole("radio", { name: maiuscola(t(ko)) })
    const k = screen.getByRole("radio", { name: maiuscola(t(ok)) })
    expect(s.getAttribute("aria-checked")).toBe(koP)
    expect(k.getAttribute("aria-checked")).toBe(okP)
    expect(s.getAttribute("title")).toBe(`${maiuscola(t(ko))} (S)`)
    expect(k.getAttribute("title")).toBe(`${maiuscola(t(ok))} (T)`)
    fireEvent.click(s)
    fireEvent.click(k)
    expect(p.scarta).toHaveBeenCalledTimes(koVale ? 1 : 0)
    expect(p.tieni).toHaveBeenCalledTimes(okVale ? 1 : 0)
  })

  it("sul telefono non ci sono", () => {
    disegna({ tel: true })
    expect(screen.queryByRole("radio", { name: t("selection.frame.discard") })).toBeNull()
    expect(screen.queryByRole("radio", { name: maiuscola(t("selection.state.kept")) })).toBeNull()
  })

  it("le frecce chiedono il frame prima e dopo", () => {
    const { p } = disegna()
    fireEvent.click(screen.getByRole("button", { name: t("shot.prev") }))
    fireEvent.click(screen.getByRole("button", { name: t("shot.next") }))
    expect(p.vai).toHaveBeenNthCalledWith(1, -1)
    expect(p.vai).toHaveBeenNthCalledWith(2, 1)
  })
})

describe("il bottone in piu'", () => {
  it("in scartate riporta indietro, tenuto a mano torna alle soglie", () => {
    let { p } = disegna({ f: fr({ in_scartate: true }) })
    fireEvent.click(screen.getByRole("button", { name: t("selection.frame.returnOne") }))
    expect(p.riporta).toHaveBeenCalled()
    cleanup()
    ;({ p } = disegna({ f: fr({ state: "kept_by_hand" }) }))
    fireEvent.click(screen.getByRole("button", { name: t("selection.frame.toRules") }))
    expect(p.alleSoglie).toHaveBeenCalled()
  })

  it("negli altri stati e sul telefono non c'e'", () => {
    const { c } = disegna({ f: fr({ state: "discard" }) })
    expect(c.querySelector(".al-sel__blocco-10")).toBeNull()
    cleanup()
    const d = disegna({ f: fr({ in_scartate: true }), tel: true })
    expect(d.c.querySelector(".al-sel__blocco-10")).toBeNull()
  })
})

describe("le misure", () => {
  /** Il tono di ogni pillola delle righe, dalla sua classe (`al-pillola--<tono>`). */
  const esiti = () =>
    [...document.querySelectorAll(".al-sel__griglia-2 .al-sel__pillola-1")].map(
      (p) => p.className.match(/al-pillola--([a-z-]+)/)?.[1],
    )
  const righe = (c: HTMLElement) => {
    const celle = [...(c.querySelector(".al-sel__griglia-2")?.children ?? [])]
    const out: string[][] = []
    for (let i = 0; i < celle.length; i += 3)
      out.push([
        celle[i]?.textContent ?? "",
        celle[i + 1]?.textContent ?? "",
        celle[i + 2]?.textContent ?? "",
        celle[i + 2]?.className ?? "",
      ])
    return out
  }

  it("una riga per soglia: valore e giudizio; la misura che manca e' una lineetta", () => {
    const f = fr({ verdicts: [FUORI] as never, values: { fwhm: 3.4 } })
    const regole = [riga("fwhm"), riga("stars"), riga("snr", { enabled: false })]
    const r = righe(disegna({ f, regole }).c)
    expect(r.map((x) => x.slice(0, 2))).toEqual([
      ["FWHM", `${decimali(3.4, 2)}${SEC}`],
      [t("measure.name.stars"), "\u2014"],
      ["SNR", "\u2014"],
    ])
    expect(r[0]?.[2]).toContain(t("selection.verdict.out"))
    expect(esiti()).toEqual(["non-adatta", "spenta", "spenta"])
    expect(r[1]?.[2]).toBe("")
    expect(r[2]?.[2]).toContain(t("selection.verdict.off"))
  })

  it("la formula: vera scarta, falsa tiene, non misurato una lineetta", () => {
    const vera = fr({
      verdicts: [
        { rule: "formula", comparison: null, at_limit: false, value: null, bound: null },
      ] as never,
    })
    let r = righe(disegna({ f: vera, regole: [], formula: true }).c)
    expect(r[0]?.slice(0, 2)).toEqual([t("selection.formula"), t("selection.formula.true")])
    expect(r[0]?.[2]).toContain(t("selection.verdict.out"))
    expect(r[0]?.[2]).toContain("\u2715")
    expect(esiti()).toEqual(["non-adatta"])
    cleanup()
    r = righe(disegna({ regole: [], formula: true }).c)
    expect(r[0]?.slice(0, 2)).toEqual([t("selection.formula"), t("selection.formula.false")])
    expect(r[0]?.[2]).toContain(t("selection.verdict.in"))
    expect(r[0]?.[2]).toContain("\u2713")
    expect(esiti()).toEqual(["buona"])
    cleanup()
    r = righe(disegna({ f: fr({ state: "not_measured" }), regole: [], formula: true }).c)
    expect(r[0]?.slice(0, 3)).toEqual([t("selection.formula"), "\u2014", ""])
    expect(esiti()).toEqual(["spenta"])
    cleanup()
    expect(righe(disegna({ regole: [], formula: false }).c)).toEqual([])
  })

  it("la pillola porta la classe del suo esito", () => {
    const f = fr({ verdicts: [{ ...FUORI, at_limit: true }] as never })
    const { c } = disegna({ f, regole: [riga("fwhm")] })
    const pillola = c.querySelector(".al-sel__griglia-2 .al-sel__pillola-1")
    expect(pillola?.outerHTML).toMatch(/avviso/)
    expect(pillola?.textContent).toContain("!")
  })
})

describe("il blink", () => {
  it("parte, avanza al ritmo scelto e si ferma quando i frame finiscono", () => {
    vi.useFakeTimers()
    let resta = 3
    const vai = vi.fn(() => --resta > 0)
    disegna({ vai })
    const gioca = screen.getByRole("button", { name: t("selection.frame.play") })
    expect(gioca.getAttribute("aria-pressed")).toBe("false")
    expect(gioca.textContent).toBe("\u25b6")
    fireEvent.click(gioca)
    const ferma = screen.getByRole("button", { name: t("selection.frame.stop") })
    expect(ferma.getAttribute("aria-pressed")).toBe("true")
    expect(ferma.getAttribute("title")).toBe(t("selection.frame.stop"))
    expect(ferma.textContent).toBe("\u275a\u275a")
    act(() => vi.advanceTimersByTime(499))
    expect(vai).not.toHaveBeenCalled()
    act(() => vi.advanceTimersByTime(1))
    expect(vai).toHaveBeenCalledWith(1)
    act(() => vi.advanceTimersByTime(1000))
    expect(vai).toHaveBeenCalledTimes(3)
    expect(screen.getByRole("button", { name: t("selection.frame.play") })).toBeTruthy()
    act(() => vi.advanceTimersByTime(2000))
    expect(vai).toHaveBeenCalledTimes(3)
  })

  it("si ferma col suo bottone", () => {
    vi.useFakeTimers()
    const vai = vi.fn(() => true)
    disegna({ vai })
    fireEvent.click(screen.getByRole("button", { name: t("selection.frame.play") }))
    fireEvent.click(screen.getByRole("button", { name: t("selection.frame.stop") }))
    act(() => vi.advanceTimersByTime(5000))
    expect(vai).not.toHaveBeenCalled()
  })

  it("la velocita' gira 0,5 1 2 0,1 0,3 secondi, e il ritmo la segue", () => {
    vi.useFakeTimers()
    const vai = vi.fn(() => true)
    disegna({ vai })
    const giri = ["0,5 s", "1 s", "2 s", "0,1 s", "0,3 s", "0,5 s"].map((v) =>
      v.replace(",", decimali(0.5, 1).charAt(1)),
    )
    for (const [i, v] of giri.entries()) {
      const a = screen.getByRole("link", { name: t("selection.frame.speed", { v }) })
      expect(a.textContent).toBe(`${v}\u21bb`)
      expect(a.getAttribute("title")).toBe(t("selection.frame.speed", { v }))
      if (i < giri.length - 1) fireEvent.click(a)
    }
    fireEvent.click(
      screen.getByRole("link", { name: t("selection.frame.speed", { v: giri[5] ?? "" }) }),
    )
    fireEvent.click(screen.getByRole("button", { name: t("selection.frame.play") }))
    act(() => vi.advanceTimersByTime(999))
    expect(vai).not.toHaveBeenCalled()
    act(() => vi.advanceTimersByTime(1))
    expect(vai).toHaveBeenCalledTimes(1)
  })
})

describe("la foto che non c'e'", () => {
  it.each([
    [PIU_TARDI, () => t("selection.frame.noImage")],
    [
      { state: "none", reason: "fz", same: "none" },
      () => t("selection.frame.none", { motivo: t("selection.frame.none.fz") }),
    ],
    [
      { state: "none", reason: null, same: "none" },
      () => t("selection.frame.none", { motivo: t("selection.frame.none.unreadable") }),
    ],
  ])("%o lo dice", (preview, testo) => {
    disegna({ f: fr({ preview } as never) })
    expect(screen.getByText(testo())).toBeTruthy()
    expect(screen.queryByRole("radiogroup", { name: t("selection.frame.zoom") })).toBeNull()
    expect(screen.queryByRole("radiogroup", { name: t("selection.stretch") })).toBeNull()
  })
})

describe("le soglie applicate, sul telefono", () => {
  it("solo le righe accese, col segno, la soglia e quanti scartano o perche' tace", () => {
    const regole = [
      riga("fwhm", { comparison: ">=", bound: 2.9, discards: 3 }),
      riga("stars", { comparison: "<=", bound: 100, silent: "few" } as never),
      riga("snr", { comparison: "<", bound: null }),
      riga("eccentricity", { enabled: false }),
    ]
    const { container } = render(<SoglieApplicate regole={regole} arcsec={false} />)
    expect(container.querySelector("b")?.textContent).toBe(t("selection.applied"))
    const righe = [...container.querySelectorAll(".al-tra")].map((r) => [
      r.firstElementChild?.textContent,
      r.querySelector("b")?.textContent,
    ])
    expect(righe).toEqual([
      [`FWHM \u2265 ${decimali(2.9, 2)} px`, t("selection.rules.count", { n: "3" })],
      [`${t("measure.name.stars")} \u2264 ${decimali(100, 0)}`, t("selection.rules.count.silent")],
      ["SNR < ", t("selection.rules.count", { n: "2" })],
    ])
    expect(container.querySelector(".al-testo--nota")?.textContent).toBe(
      t("selection.applied.fromComputer"),
    )
  })
})
