// @vitest-environment jsdom
/**
 * La pagina **Selezione dei frame** intorno al grafico (tavola v82): perche' il grafico e' vuoto,
 * l'aiuto sotto, l'ordine per valore, Usa gia' in uso e la bozza che porta, la barra della
 * selezione coi suoi gesti, e le tendine delle misure.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"

import { decimali, t, maiuscola } from "../src/i18n"
import { tintaDi } from "../src/MisureDati"
import { pulisci, scritture } from "./banco"
import {
  FRAMES,
  REGOLE,
  TESTA,
  apriSelezione,
  frame,
  regola,
  selezione,
  vista,
} from "./selezione-banco"

const SEC = "″"
const grafico = () => screen.getByRole("group", { name: /di \d+ frame/ })
const scritte = (pezzo: string) => scritture().filter((s) => s.url.includes(pezzo))
const aiuto = () =>
  grafico().parentElement?.querySelector(":scope > span.al-testo--nota:not(.al-riga)")
    ?.textContent ?? ""
// the line after the pill: the pill says "?" to the eye only
const vuoto = () => document.querySelector(".al-sel__riga-12")?.lastChild?.textContent ?? null
const posizione = () =>
  document.querySelector("[role=region] > .al-riga > .al-testo--piccolo")?.textContent ?? ""

/** I frame (e i gruppi) che la rotta del grafico risponde. */
function conFrame(frames: unknown[], gruppi: unknown[] = [{ ...TESTA, rules: REGOLE }]) {
  return { "/api/v1/selection/frames": { stato: 200, corpo: { groups: gruppi, frames } } }
}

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
afterEach(pulisci)

describe("il grafico vuoto dice perche'", () => {
  it("nessun frame misurato perche' la misura e' in corso", async () => {
    selezione(conFrame([1, 2].map((id) => frame(id, { state: "not_measured", values: {} }))))
    await apriSelezione()
    await waitFor(() => expect(vuoto()).toBe(t("selection.chart.unmeasured")))
    expect(screen.queryByRole("group", { name: /di \d+ frame/ })).toBeNull()
  })

  it("il fondo del cielo che nessun frame ha", async () => {
    selezione()
    await apriSelezione()
    fireEvent.click(await screen.findByRole("radio", { name: t("measure.name.sky_brightness") }))
    await waitFor(() => expect(vuoto()).toBe(t("selection.chart.noSky")))
  })

  it("l'altezza di frame che non dicono dove", async () => {
    selezione()
    await apriSelezione()
    fireEvent.click(await screen.findByRole("radio", { name: t("measure.name.altitude") }))
    await waitFor(() => expect(vuoto()).toBe(t("selection.chart.noSite")))
  })

  it("non misurati solo in parte: non e' la misura in corso", async () => {
    selezione(conFrame([frame(1, { state: "not_measured", values: {} }), frame(2, { values: {} })]))
    await apriSelezione()
    await waitFor(() => expect(vuoto()).toBe(t("selection.chart.noneMeasured")))
  })

  it("una misura che nessun frame ha", async () => {
    selezione()
    await apriSelezione()
    fireEvent.click(await screen.findByRole("radio", { name: t("measure.name.gradient") }))
    await waitFor(() => expect(vuoto()).toBe(t("selection.chart.noneMeasured")))
  })

  it("una scelta senza linguette", async () => {
    selezione({ "/api/v1/selection/view": { stato: 200, corpo: vista({ tabs: [] }) } })
    window.history.pushState({}, "", "/selezione-dei-frame?notte=2025-04-28")
    const { disegna } = await import("./banco")
    await disegna()
    await waitFor(() => expect(vuoto()).toBe(t("selection.summary.none")))
  })
})

describe("l'aiuto sotto il grafico", () => {
  it("con la soglia accesa solo l'aiuto", async () => {
    selezione()
    await apriSelezione()
    await waitFor(() => expect(aiuto()).toBe(t("selection.chart.help")))
  })

  it("una misura senza soglia accesa lo dice", async () => {
    selezione(conFrame([frame(1, { values: { eccentricity: 0.4 } })]))
    await apriSelezione()
    fireEvent.click(await screen.findByRole("radio", { name: t("measure.name.eccentricity") }))
    await waitFor(() =>
      expect(aiuto()).toBe(`${t("selection.chart.help")} ${t("selection.chart.noRule")}`),
    )
  })

  it("con piu' oggetti la soglia non si disegna, e lo dice", async () => {
    const altro = { ...TESTA, key: "altro", object_name: "M 1", rules: REGOLE }
    selezione(conFrame(FRAMES, [{ ...TESTA, rules: REGOLE }, altro]))
    await apriSelezione()
    await waitFor(() =>
      expect(aiuto()).toBe(`${t("selection.chart.help")} ${t("selection.chart.manyObjects")}`),
    )
  })

  it("una soglia relativa con pochi frame tace, e lo dice", async () => {
    const regole = REGOLE.map((r) =>
      r.measure === "fwhm" ? { ...r, silent: "few_frames", bound: null } : r,
    )
    selezione(conFrame(FRAMES, [{ ...TESTA, rules: regole }]))
    await apriSelezione()
    await waitFor(() =>
      expect(aiuto()).toBe(
        [
          t("selection.chart.help"),
          t("selection.chart.noRule"),
          t("selection.chart.silent", { n: "5" }),
        ].join(" "),
      ),
    )
  })

  it("una misura che non ha soglie non dice niente in piu'", async () => {
    selezione(conFrame([frame(1, { values: { airmass: 1.2 } })]))
    await apriSelezione()
    fireEvent.click(await screen.findByRole("radio", { name: t("measure.name.airmass") }))
    await waitFor(() => expect(aiuto()).toBe(t("selection.chart.help")))
  })
})

describe("l'ordine", () => {
  it("per valore il frame corrente va al suo posto, i non misurati in fondo", async () => {
    const frames = [
      frame(1, { values: { fwhm: 3.9 } }),
      frame(2, { values: {} }),
      frame(3, { values: { fwhm: 2.1 } }),
      frame(4, { state: "discard", values: { fwhm: 3.4 } }),
    ]
    selezione(conFrame(frames))
    await apriSelezione()
    await waitFor(() =>
      expect(posizione()).toBe(t("selection.frame.position", { i: "4", n: "4", filtro: "L" })),
    )
    fireEvent.change(screen.getByRole("combobox", { name: t("ui.word.order") }), {
      target: { value: "val" },
    })
    await waitFor(() =>
      expect(posizione()).toBe(t("selection.frame.position", { i: "2", n: "4", filtro: "L" })),
    )
    fireEvent.keyDown(grafico(), { key: "ArrowRight" })
    await screen.findByText("M97_L_1.fits")
    fireEvent.keyDown(grafico(), { key: "ArrowRight" })
    await screen.findByText("M97_L_2.fits")
    fireEvent.change(screen.getByRole("combobox", { name: t("ui.word.order") }), {
      target: { value: "ora" },
    })
    await waitFor(() =>
      expect(posizione()).toBe(t("selection.frame.position", { i: "2", n: "4", filtro: "L" })),
    )
  })

  it("senza un frame da scartare il riquadro parte dal primo", async () => {
    selezione(conFrame([frame(1), frame(2)]))
    await apriSelezione()
    await screen.findByText("M97_L_1.fits")
    expect(posizione()).toBe(t("selection.frame.position", { i: "1", n: "2", filtro: "L" }))
  })
})

describe("Usa", () => {
  it("una soglia a valore uguale e' gia' in uso", async () => {
    const regole = REGOLE.map((r) =>
      r.measure === "fwhm" ? { ...r, kind: "value", amount: 2.3, enabled: true } : r,
    )
    selezione(conFrame(FRAMES, [{ ...TESTA, rules: regole }]))
    await apriSelezione()
    await screen.findByRole("region", { name: t("shot.section") })
    fireEvent.keyDown(grafico(), { key: "ArrowLeft" })
    const l = `${t("measure.name.fwhm")} > ${decimali(2.3, 2)}${SEC}`
    expect(await screen.findByText(t("selection.use.done", { soglia: l }))).toBeTruthy()
  })

  it("dice per quale setup e filtro, e porta le altre righe gia' in bozza", async () => {
    const regole = REGOLE.map((r) =>
      r.measure === "snr"
        ? { ...r, origin: "draft", kind: "value", amount: 0.2, enabled: false, comparison: "<" }
        : r,
    )
    selezione(conFrame(FRAMES, [{ ...TESTA, rules: regole }]))
    await apriSelezione()
    await screen.findByRole("region", { name: t("shot.section") })
    fireEvent.keyDown(grafico(), { key: "ArrowLeft" })
    const l = `${t("measure.name.fwhm")} > ${decimali(2.3, 2)}${SEC}`
    const b = await screen.findByRole("button", {
      name: t("selection.use.aria", { soglia: l, setup: TESTA.setup_name, filtro: "L" }),
    })
    expect(b.getAttribute("title")).toBe(`${TESTA.setup_name} · L`)
    fireEvent.click(b)
    await waitFor(() => expect(scritte("/group/draft")).toHaveLength(1))
    expect(scritte("/group/draft")[0]?.corpo).toEqual({
      rules: [
        { measure: "snr", enabled: false, kind: "value", comparison: "<", amount: 0.2 },
        { measure: "fwhm", enabled: true, kind: "value", comparison: ">", amount: 2.3 },
      ],
      expression: null,
    })
  })

  it("una misura che non ha soglie non ha Usa, anche se il gruppo ne porta una riga", async () => {
    const regole = [...REGOLE, regola("airmass", { enabled: true })]
    selezione(conFrame(FRAMES, [{ ...TESTA, rules: regole }]))
    await apriSelezione()
    await screen.findByRole("region", { name: t("shot.section") })
    fireEvent.keyDown(grafico(), { key: "ArrowLeft" })
    fireEvent.keyDown(grafico(), { key: "ArrowLeft" })
    await screen.findByText("M97_L_2.fits")
    const nome = (m: string, v: string) =>
      t("selection.use.aria", {
        soglia: `${t(`measure.name.${m}` as never)} > ${v}`,
        setup: TESTA.setup_name,
        filtro: "L",
      })
    // il frame 2 ha FWHM 2,2: Usa c'e'
    expect(
      await screen.findByRole("button", { name: nome("fwhm", `${decimali(2.2, 2)}${SEC}`) }),
    ).toBeTruthy()
    fireEvent.click(screen.getByRole("radio", { name: t("measure.name.airmass") }))
    await waitFor(() =>
      expect(
        screen.queryByRole("button", { name: nome("fwhm", `${decimali(2.2, 2)}${SEC}`) }),
      ).toBeNull(),
    )
    expect(screen.queryByRole("button", { name: nome("airmass", decimali(1.2, 2)) })).toBeNull()
  })
})

describe("il giudizio nel riquadro al passaggio", () => {
  const VERDETTO = { rule: "fwhm", comparison: ">", at_limit: false, value: 3.4, bound: 2.9 }

  it("fuori, con la soglia della riga", async () => {
    // il corrente e' il primo da scartare: il passaggio va sul secondo (fette da 471, x 700)
    const frames = [1, 2].map((id) =>
      frame(id, { state: "discard", values: { fwhm: 3.4 }, verdicts: [VERDETTO] }),
    )
    selezione(conFrame(frames))
    await apriSelezione()
    await screen.findByRole("region", { name: t("shot.section") })
    fireEvent.pointerMove(grafico(), { clientX: 700 })
    const tip = await screen.findByRole("tooltip")
    expect(tip.querySelector(".al-riquadro__titolo")?.textContent).toBe("M97_L_2.fits")
    expect(tip.textContent).toContain(
      t("selection.verdict.bound", {
        giudizio: t("selection.verdict.out"),
        soglia: `> ${decimali(2.9, 2)}${SEC}`,
      }),
    )
  })

  it("dentro, con la soglia della riga", async () => {
    selezione(conFrame([frame(1), frame(2)]))
    await apriSelezione()
    await screen.findByRole("region", { name: t("shot.section") })
    fireEvent.click(screen.getByRole("radio", { name: t("measure.name.snr") }))
    fireEvent.pointerMove(grafico(), { clientX: 700 })
    const tip = await screen.findByRole("tooltip")
    expect(tip.textContent).toContain(
      t("selection.verdict.bound", {
        giudizio: t("selection.verdict.in"),
        soglia: `< ${decimali(0.136, 3)}`,
      }),
    )
  })

  it.each([
    [false, 0],
    [true, 1],
  ])("la riga accesa %s giudica %d volte", async (accesa, n) => {
    const regole = REGOLE.map((r) => (r.measure === "eccentricity" ? { ...r, enabled: accesa } : r))
    selezione(
      conFrame(
        [frame(1), frame(2, { values: { eccentricity: 0.4 } })],
        [{ ...TESTA, rules: regole }],
      ),
    )
    await apriSelezione()
    await screen.findByRole("region", { name: t("shot.section") })
    fireEvent.click(screen.getByRole("radio", { name: t("measure.name.eccentricity") }))
    fireEvent.pointerMove(grafico(), { clientX: 700 })
    const tip = await screen.findByRole("tooltip")
    expect(tip.querySelector(".al-riquadro__valore")?.textContent).toBe(decimali(0.4, 2))
    expect(tip.querySelectorAll(".al-sel__pillola-2")).toHaveLength(n)
  })
})

describe("la selezione", () => {
  /** Trascina sul grafico da x a y: seleziona i frame in mezzo. */
  function trascina(da: number, a: number, shiftKey = false) {
    fireEvent.pointerDown(grafico(), { clientX: da, button: 0, shiftKey })
    fireEvent.pointerMove(grafico(), { clientX: a })
    fireEvent.pointerUp(grafico(), { clientX: a })
  }
  const barra = () => screen.getByRole("toolbar")

  it("tutti: Scarta, Tieni, Torna alle soglie e Riporta indietro, e quanti", async () => {
    selezione()
    await apriSelezione()
    await screen.findByRole("region", { name: t("shot.section") })
    trascina(100, 950)
    const b = await waitFor(barra)
    expect(
      within(b)
        .getAllByRole("button")
        .map((x) => x.textContent),
    ).toEqual(
      expect.arrayContaining([
        t("selection.frame.discard"),
        t("selection.frame.keep"),
        t("selection.frame.toRules"),
        t("selection.aside.return"),
      ]),
    )
    fireEvent.click(within(b).getByRole("button", { name: t("selection.frame.discard") }))
    await waitFor(() => expect(scritte("/choice")).toHaveLength(4))
    expect(scritte("/choice").map((s) => [s.url.match(/frames\/(\d+)/)?.[1], s.corpo])).toEqual([
      ["1", { choice: "discard" }],
      ["2", { choice: "discard" }],
      ["3", { choice: "discard" }],
      ["4", { choice: "discard" }],
    ])
    await waitFor(() => expect(screen.queryByRole("toolbar")).toBeNull())
  })

  it("Tieni tiene a mano chi le soglie scartano, e rimette alle soglie chi no", async () => {
    selezione()
    await apriSelezione()
    await screen.findByRole("region", { name: t("shot.section") })
    trascina(100, 950)
    fireEvent.click(
      within(await waitFor(barra)).getByRole("button", { name: t("selection.frame.keep") }),
    )
    await waitFor(() => expect(scritte("/choice")).toHaveLength(2))
    expect(scritte("/choice").map((s) => [s.url.match(/frames\/(\d+)/)?.[1], s.corpo])).toEqual([
      ["3", { choice: null }],
      ["4", { choice: "keep" }],
    ])
  })

  it("Torna alle soglie solo per le scelte a mano", async () => {
    selezione()
    await apriSelezione()
    await screen.findByRole("region", { name: t("shot.section") })
    trascina(100, 950)
    fireEvent.click(
      within(await waitFor(barra)).getByRole("button", { name: t("selection.frame.toRules") }),
    )
    await waitFor(() => expect(scritte("/choice")).toHaveLength(1))
    expect(scritte("/choice")[0]?.url).toMatch(/frames\/3\//)
  })

  it("Riporta indietro solo quelli in scartate", async () => {
    selezione()
    await apriSelezione()
    await screen.findByRole("region", { name: t("shot.section") })
    trascina(100, 950)
    fireEvent.click(
      within(await waitFor(barra)).getByRole("button", { name: t("selection.aside.return") }),
    )
    await waitFor(() => expect(scritte("/frames/return")).toHaveLength(1))
    expect(JSON.stringify(scritte("/frames/return")[0]?.corpo)).toContain("[5]")
  })

  it("solo frame tenuti dalle soglie: Scarta e Tieni, niente altro", async () => {
    selezione()
    await apriSelezione()
    await screen.findByRole("region", { name: t("shot.section") })
    trascina(100, 300)
    const b = await waitFor(barra)
    const nomi = within(b)
      .getAllByRole("button")
      .map((x) => x.textContent)
    expect(nomi).toContain(t("selection.frame.discard"))
    expect(nomi).toContain(t("selection.frame.keep"))
    expect(nomi).not.toContain(t("selection.frame.toRules"))
    expect(nomi).not.toContain(t("selection.aside.return"))
  })

  it("solo quello in scartate: solo Riporta indietro", async () => {
    selezione()
    await apriSelezione()
    await screen.findByRole("region", { name: t("shot.section") })
    trascina(900, 990, true)
    const nomi = within(await waitFor(barra))
      .getAllByRole("button")
      .map((x) => x.textContent)
    expect(nomi).toContain(t("selection.aside.return"))
    expect(nomi).not.toContain(t("selection.frame.discard"))
    expect(nomi).not.toContain(t("selection.frame.keep"))
  })

  it("cambiare linguetta toglie la selezione", async () => {
    selezione()
    await apriSelezione()
    await screen.findByRole("region", { name: t("shot.section") })
    trascina(100, 950)
    await waitFor(barra)
    fireEvent.click(
      within(screen.getByRole("radiogroup", { name: maiuscola(t("kind.filter")) })).getByRole(
        "radio",
      ),
    )
    await waitFor(() => expect(screen.queryByRole("toolbar")).toBeNull())
  })
})

describe("le tendine e la vista", () => {
  it("ogni filtro ha il pallino del suo colore, come la tavola", async () => {
    selezione()
    await apriSelezione()
    const filtri = await screen.findByRole("radiogroup", { name: maiuscola(t("kind.filter")) })
    const pallino = filtri.querySelector("[role=radio] .al-scelta__tinta") as HTMLElement
    expect(pallino.style.getPropertyValue("--scelta-background")).toBe(tintaDi("L").fondo)
  })

  it("il confronto non offre la misura gia' scelta, e le altre misure tornano alla FWHM", async () => {
    selezione()
    await apriSelezione()
    const confronto = (await screen.findByLabelText(
      t("selection.measure.compare"),
    )) as HTMLSelectElement
    const voci = [...confronto.options].map((o) => o.value)
    expect(voci[0]).toBe("")
    expect(voci).not.toContain("fwhm")
    expect(voci).toContain("snr")
    expect(voci).toContain("moon_illumination")
    fireEvent.change(confronto, { target: { value: "snr" } })
    await waitFor(() => expect(confronto.value).toBe("snr"))
    expect(
      screen.getByText(t("selection.legend.second", { misura: t("measure.name.snr") })),
    ).toBeTruthy()
    fireEvent.change(confronto, { target: { value: "" } })
    await waitFor(() => expect(confronto.value).toBe(""))
    const altre = screen.getByLabelText(t("ui.word.otherMeasures")) as HTMLSelectElement
    expect(altre.value).toBe("")
    fireEvent.change(altre, { target: { value: "trails" } })
    await waitFor(() => expect(altre.value).toBe("trails"))
    expect(
      screen.getByRole("radio", { name: t("measure.name.fwhm") }).getAttribute("aria-checked"),
    ).toBe("false")
    fireEvent.change(altre, { target: { value: "" } })
    await waitFor(() =>
      expect(
        screen.getByRole("radio", { name: t("measure.name.fwhm") }).getAttribute("aria-checked"),
      ).toBe("true"),
    )
  })

  it("barre o linee, una scelta alla volta", async () => {
    selezione()
    await apriSelezione()
    const gruppo = await screen.findByRole("radiogroup", { name: t("ui.word.view") })
    const barre = within(gruppo).getByRole("radio", { name: t("chart.view.barre") })
    const linee = within(gruppo).getByRole("radio", { name: t("chart.view.linee") })
    expect([barre.getAttribute("aria-checked"), linee.getAttribute("aria-checked")]).toEqual([
      "true",
      "false",
    ])
    fireEvent.click(linee)
    await waitFor(() => expect(linee.getAttribute("aria-checked")).toBe("true"))
    expect(barre.getAttribute("aria-checked")).toBe("false")
    expect(document.querySelector("path[data-serie=linea]")).toBeTruthy()
    fireEvent.click(barre)
    await waitFor(() => expect(document.querySelector("path[data-serie=linea]")).toBeNull())
  })
})
