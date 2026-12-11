// @vitest-environment jsdom
/**
 * **Le soglie** della Selezione da sole (tavola v82, righe 158-188): il valore nel campo, il
 * confronto, l'errore e il silenzio di una riga, cosa va in bozza, la formula col suo stato e le
 * voci da aggiungere, Applica e la tendina dei setup.
 */
import { act, cleanup, fireEvent, render, screen, within } from "@testing-library/react"
import type { ComponentProps } from "react"
import { MemoryRouter } from "react-router"
import { afterEach, describe, expect, it, vi } from "vitest"

import { type Chiave, alPiu, decimali, numero, t } from "../src/i18n"
import {
  type Dettaglio,
  type Regola,
  cifre,
  nomeGruppo,
  nomeMisura,
  valore,
} from "../src/SelezioneDati"
import { Soglie } from "../src/SelezioneSoglie"
import { DETTAGLIO, TESTA, regola } from "./selezione-banco"

afterEach(cleanup)
afterEach(() => vi.useRealTimers())

type Props = ComponentProps<typeof Soglie>

function dettaglio(campi: Record<string, unknown> = {}): Dettaglio {
  return { ...DETTAGLIO, ...campi } as unknown as Dettaglio
}

function disegna(campi: Partial<Props> = {}) {
  const p: Props = {
    dettaglio: dettaglio(),
    totale: "L · 1 da scartare",
    setup: null,
    errore: null,
    manda: vi.fn(),
    applica: vi.fn(),
    formato: "desktop",
    ...campi,
  }
  const reso = render(
    <MemoryRouter>
      <Soglie {...p} />
    </MemoryRouter>,
  )
  return { ...reso, p }
}

const conRegole = (...rules: Regola[] | ReturnType<typeof regola>[]) =>
  disegna({ dettaglio: dettaglio({ rules }) })
const campo = (m: string) =>
  screen.getByLabelText(t("selection.rules.value", { misura: nomeMisura(m) })) as HTMLInputElement
const riga = (m: string) => campo(m).closest(".al-sel__centro-5") as HTMLElement
const mandate = (p: Props) => (p.manda as ReturnType<typeof vi.fn>).mock.calls.map((c) => c[0])

describe("il valore nel campo", () => {
  it("a valore il valore scritto senza zeri in coda; dalla mediana la soglia; senza soglia vuoto", () => {
    conRegole(
      regola("fwhm", { kind: "value", amount: 3, bound: 7 }),
      regola("snr", { bound: 0.136 }),
      regola("altitude", { bound: null }),
    )
    expect(campo("fwhm").value).toBe(alPiu(3, 2))
    expect(campo("fwhm").value).toBe("3")
    expect(campo("snr").value).toBe(decimali(0.136, cifre("snr", 0.136)))
    expect(campo("altitude").value).toBe("")
  })

  it("porta l'unita' della misura", () => {
    conRegole(regola("fwhm"))
    expect(within(riga("fwhm")).getByText("″").className).toBe("al-sel__testo-30")
  })
})

describe("il confronto", () => {
  const tendina = () =>
    screen.getAllByLabelText(t("selection.rules.comparison", { misura: "FWHM" }))[0] as HTMLElement

  it("si apre e si chiude, col segno scelto segnato e la freccia", () => {
    conRegole(regola("fwhm"))
    expect(tendina().getAttribute("aria-expanded")).toBe("false")
    expect(tendina().textContent).toBe(">▾")
    expect(screen.queryByRole("listbox")).toBeNull()
    fireEvent.click(tendina())
    expect(tendina().getAttribute("aria-expanded")).toBe("true")
    const scelte = within(screen.getByRole("listbox")).getAllByRole("option")
    expect(scelte.map((o) => o.getAttribute("aria-selected"))).toEqual(
      scelte.map((o) =>
        o.textContent?.startsWith(">") && !o.textContent.startsWith(">=") ? "true" : "false",
      ),
    )
    expect(scelte.filter((o) => o.getAttribute("aria-selected") === "true")).toHaveLength(1)
    fireEvent.click(tendina())
    expect(screen.queryByRole("listbox")).toBeNull()
  })

  it("il velo dietro l'elenco lo chiude senza scegliere", () => {
    const { container, p } = conRegole(regola("fwhm"))
    fireEvent.click(tendina())
    fireEvent.click(container.querySelector(".al-sel__strato-1") as HTMLElement)
    expect(screen.queryByRole("listbox")).toBeNull()
    expect(p.manda).not.toHaveBeenCalled()
  })

  it("scegliere chiude l'elenco e manda il confronto", () => {
    const { p } = conRegole(regola("fwhm"))
    fireEvent.click(tendina())
    const scelte = within(screen.getByRole("listbox")).getAllByRole("option")
    fireEvent.click(scelte.find((o) => o.textContent?.startsWith("≤")) as HTMLElement)
    expect(screen.queryByRole("listbox")).toBeNull()
    expect(mandate(p)[0].rules[0].comparison).toBe("<=")
  })
})

describe("una riga", () => {
  it("accesa conta quanti scarta, spenta lo dice e si grigia", () => {
    conRegole(regola("fwhm", { discards: 3 }), regola("eccentricity"))
    expect(
      within(riga("fwhm")).getByText(t("selection.rules.count", { n: numero(3) })).tagName,
    ).toBe("B")
    expect(within(riga("eccentricity")).getByText(t("selection.rules.count.off"))).toBeDefined()
    expect(campo("fwhm").parentElement?.className).toBe("al-sel__riga-26")
    expect(campo("eccentricity").parentElement?.className).toBe(
      "al-sel__riga-26 al-sel__riga-26--spenta",
    )
    expect(campo("fwhm").className).toBe(
      "al-campo al-campo--piccolo al-campo--numero al-sel__blocco-17",
    )
  })

  it("una riga pulita non ha errore ne' silenzio", () => {
    const { container } = conRegole(regola("fwhm"))
    expect(campo("fwhm").getAttribute("aria-invalid")).toBe("false")
    expect(container.querySelector(".al-sel__testo-31")).toBeNull()
    expect(container.querySelector(".al-sel__testo-8")).toBeNull()
  })

  it("sotto il limite del setup lo dice, solo se il limite c'e'", () => {
    const sotto = regola("fwhm", { below_floor: true })
    const { unmount } = conRegole(sotto)
    const errore = screen.getByText(
      `✕ ${t("selection.rules.belowFloor", { f: valore("fwhm", 1.2, true) })}`,
    )
    expect(errore.className).toBe("al-sel__testo-31")
    expect(errore.getAttribute("aria-live")).toBe("assertive")
    unmount()
    const senza = disegna({
      dettaglio: dettaglio({ group: { ...TESTA, floor_arcsec: null }, rules: [sotto] }),
    })
    expect(senza.container.querySelector(".al-sel__testo-31")).toBeNull()
    senza.unmount()
    const sopra = conRegole(regola("fwhm", { below_floor: false }))
    expect(sopra.container.querySelector(".al-sel__testo-31")).toBeNull()
  })

  it("accesa e muta dice perche' tace; spenta no", () => {
    const { unmount } = conRegole(
      regola("fwhm", { silent: "few_frames" }),
      regola("snr", { silent: "no_dispersion" }),
    )
    expect(
      within(riga("fwhm")).getByText(`? ${t("selection.rules.silent.few", { n: numero(5) })}`)
        .className,
    ).toBe("al-sel__testo-8")
    expect(within(riga("snr")).getByText(`? ${t("selection.rules.silent.equal")}`)).toBeDefined()
    expect(within(riga("snr")).getByText(t("selection.rules.count.silent")).tagName).toBe("B")
    unmount()
    const { container } = conRegole(
      regola("eccentricity", { silent: "few_frames" }),
      regola("background", { silent: "no_dispersion" }),
    )
    expect(container.querySelector(".al-sel__testo-8")).toBeNull()
  })

  it("i frame del silenzio vengono dalle statistiche della misura, zero se non ci sono", () => {
    conRegole(regola("snr", { silent: "few_frames" }))
    expect(
      within(riga("snr")).getByText(`? ${t("selection.rules.silent.few", { n: "0" })}`),
    ).toBeDefined()
  })
})

describe("il valore scritto", () => {
  it("con la virgola e' un numero; diventa una soglia a valore e il campo torna alla regola", () => {
    const { p } = conRegole(regola("fwhm"))
    fireEvent.change(campo("fwhm"), { target: { value: "3,1" } })
    expect(campo("fwhm").getAttribute("aria-invalid")).toBe("false")
    expect(campo("fwhm").value).toBe("3,1")
    fireEvent.blur(campo("fwhm"))
    expect(mandate(p)).toEqual([
      {
        rules: [{ measure: "fwhm", enabled: true, kind: "value", comparison: ">", amount: 3.1 }],
        expression: null,
      },
    ])
    expect(campo("fwhm").value).toBe(decimali(2.9, cifre("fwhm", 2.9)))
  })

  it("uno che non e' un numero lo dice e non parte; uno vuoto non parte", () => {
    const { p } = conRegole(regola("fwhm"))
    fireEvent.change(campo("fwhm"), { target: { value: "abc" } })
    expect(campo("fwhm").getAttribute("aria-invalid")).toBe("true")
    expect(screen.getByText(`✕ ${t("selection.rules.notNumber")}`)).toBeDefined()
    fireEvent.blur(campo("fwhm"))
    fireEvent.change(campo("fwhm"), { target: { value: "   " } })
    fireEvent.blur(campo("fwhm"))
    expect(p.manda).not.toHaveBeenCalled()
    expect(campo("fwhm").value).toBe("   ")
  })

  it("lasciare il campo senza aver scritto non manda niente", () => {
    const { p } = conRegole(regola("fwhm"))
    fireEvent.blur(campo("fwhm"))
    expect(p.manda).not.toHaveBeenCalled()
  })
})

describe("cosa va in bozza", () => {
  it("le righe gia' in bozza e quella toccata, una volta sola", () => {
    const { p } = conRegole(
      regola("fwhm"),
      regola("snr", { origin: "draft", kind: "value", amount: 0.2 }),
    )
    fireEvent.click(screen.getByRole("switch", { name: /FWHM/ }))
    fireEvent.click(screen.getByRole("switch", { name: /SNR/ }))
    const snr = { measure: "snr", enabled: true, kind: "value", comparison: "<", amount: 0.2 }
    expect(mandate(p)).toEqual([
      {
        rules: [
          snr,
          { measure: "fwhm", enabled: false, kind: "relative", comparison: ">", amount: 2.5 },
        ],
        expression: null,
      },
      { rules: [{ ...snr, enabled: false }], expression: null },
    ])
  })

  it("una riga cambiata lo dice e si ripristina com'e' nelle Impostazioni", () => {
    const { p } = conRegole(
      regola("fwhm", {
        changed: true,
        kind: "value",
        amount: 3,
        setup: { enabled: true, kind: "relative", comparison: ">=", amount: 2 },
      }),
    )
    const cambiata = screen.getByText(t("selection.rules.changed"))
    expect(cambiata.getAttribute("style")).toBe(
      "display: flex; align-items: center; gap: 6px; font-size: 12px; color: var(--tenue); white-space: nowrap;",
    )
    expect(within(cambiata).getByText("✎").getAttribute("aria-hidden")).toBe("true")
    const ripristina = screen.getByRole("button", {
      name: t("selection.rules.restore.aria", { misura: "FWHM" }),
    })
    expect(ripristina.textContent).toBe(t("selection.rules.restore"))
    expect(ripristina.style.minHeight).toBe("44px")
    fireEvent.click(ripristina)
    expect(mandate(p)[0].rules).toEqual([
      { measure: "fwhm", enabled: true, kind: "relative", comparison: ">=", amount: 2 },
    ])
  })
})

describe("la formula", () => {
  const formula = () => screen.getByLabelText(t("selection.formula")) as HTMLInputElement
  const segno = (c: HTMLElement) => c.querySelector(".al-sel__blocco-21") as HTMLElement
  const conta = (c: HTMLElement) =>
    [...c.querySelectorAll(".al-sel__testo-32")].at(-1) as HTMLElement
  const formulaCon = (expression: unknown, campi: Partial<Props> = {}) =>
    disegna({
      dettaglio: dettaglio({ rules: [], expression, expression_discards: 4 }),
      ...campi,
    })

  it("senza formula: vuota, spenta, pronta", () => {
    const { container } = formulaCon(null)
    expect(formula().value).toBe("")
    expect(formula().getAttribute("aria-invalid")).toBe("false")
    expect(formula().getAttribute("placeholder")).toBe(t("selection.formula.placeholder"))
    expect(formula().getAttribute("spellcheck")).toBe("false")
    expect(formula().className).toBe("al-campo al-campo--piccolo al-sel__blocco-19")
    const sw = screen.getByRole("switch", {
      name: t("selection.rules.switchOn", { misura: t("selection.formula.switch") }),
    })
    expect(sw.getAttribute("aria-checked")).toBe("false")
    expect(conta(container).textContent).toBe(t("selection.rules.count.off"))
    expect(segno(container).textContent).toBe("✓")
    expect(segno(container).className).toBe("al-segno al-sel__blocco-21 al-segno--buona")
    expect(screen.getByText(t("selection.formula.ready")).parentElement?.className).toBe(
      "al-sel__riga-30",
    )
  })

  it("accesa e applicata: in uso, conta quanti scarta; il bottone la spegne", () => {
    const { container, p } = formulaCon({ text: "FWHM > 3", enabled: true, origin: "setup" })
    expect(formula().value).toBe("FWHM > 3")
    expect(screen.getByText(t("selection.formula.inUse"))).toBeDefined()
    expect(conta(container).textContent).toBe(t("selection.rules.count", { n: numero(4) }))
    fireEvent.click(screen.getByRole("switch", { name: /formula/ }))
    expect(mandate(p)).toEqual([{ rules: [], expression: { text: "FWHM > 3", enabled: false } }])
  })

  it("il testo salvato che torna non cancella i tasti ancora da leggere, come in Impostazioni (#141)", () => {
    vi.useFakeTimers()
    const vecchia = { text: "FWHM > 3", enabled: true, origin: "setup" }
    const { rerender, p } = formulaCon(vecchia)
    fireEvent.change(formula(), { target: { value: "FWHM > 35" } })
    rerender(
      <MemoryRouter>
        <Soglie
          {...p}
          dettaglio={dettaglio({
            rules: [],
            expression: { ...vecchia, text: "FWHM > 3,", origin: "draft" },
            expression_discards: 4,
          })}
        />
      </MemoryRouter>,
    )
    expect(formula().value).toBe("FWHM > 35")
    act(() => vi.advanceTimersByTime(400))
    expect(mandate(p).at(-1)?.expression?.text).toBe("FWHM > 35")
  })

  it("un altro gruppo coi tasti ancora in attesa mostra la sua formula, non quella battuta", () => {
    vi.useFakeTimers()
    const { rerender, p } = formulaCon({ text: "FWHM > 3", enabled: true, origin: "setup" })
    fireEvent.change(formula(), { target: { value: "FWHM > 35" } })
    rerender(
      <MemoryRouter>
        <Soglie
          {...p}
          dettaglio={dettaglio({
            group: { ...DETTAGLIO.group, key: "altro-gruppo" },
            rules: [],
            expression: { text: "SNR < 1", enabled: true, origin: "setup" },
            expression_discards: 4,
          })}
        />
      </MemoryRouter>,
    )
    expect(formula().value).toBe("SNR < 1")
  })

  it("spenta: il bottone la accende col testo che c'e'", () => {
    const { p } = formulaCon({ text: "SNR < 1", enabled: false, origin: "setup" })
    fireEvent.click(screen.getByRole("switch", { name: /formula/ }))
    expect(mandate(p)[0].expression).toEqual({ text: "SNR < 1", enabled: true })
  })

  it("in bozza: si legge, col punto esclamativo", () => {
    const { container } = formulaCon({ text: "FWHM > 3", enabled: true, origin: "draft" })
    expect(screen.getByText(t("selection.formula.reads"))).toBeDefined()
    expect(segno(container).textContent).toBe("!")
    expect(segno(container).className).toBe("al-segno al-sel__blocco-21 al-segno--avviso")
  })

  it("con un errore: il perche', la croce, nessun conto", () => {
    const { container } = formulaCon(
      { text: "FWHM / > 3", enabled: true, origin: "draft" },
      { errore: { problem: "missing_operand", word: ">" } },
    )
    const perche = screen.getByText(
      t("selection.formula.err.missing_operand" as Chiave, { parola: ">" }),
    )
    expect(perche.parentElement?.className).toBe("al-sel__riga-30 al-sel__riga-30--errore")
    expect(formula().getAttribute("aria-invalid")).toBe("true")
    expect(segno(container).textContent).toBe("✕")
    expect(segno(container).className).toBe("al-segno al-sel__blocco-21 al-segno--non-adatta")
    expect(conta(container).textContent).toBe("—")
  })

  it("segue il testo nuovo che arriva dall'API", () => {
    const { rerender, p } = formulaCon({ text: "A > 1", enabled: false, origin: "setup" })
    rerender(
      <MemoryRouter>
        <Soglie
          {...p}
          dettaglio={dettaglio({
            rules: [],
            expression: { text: "B > 2", enabled: false, origin: "setup" },
          })}
        />
      </MemoryRouter>,
    )
    expect(formula().value).toBe("B > 2")
  })

  it("scrivere aspetta 400 ms dall'ultimo tasto, poi manda una volta sola", () => {
    vi.useFakeTimers()
    const inBozza = regola("snr", { origin: "draft" })
    const { p } = disegna({
      dettaglio: dettaglio({
        rules: [regola("fwhm"), inBozza],
        expression: { text: "", enabled: true, origin: "setup" },
      }),
    })
    fireEvent.change(formula(), { target: { value: "FWHM" } })
    expect(formula().value).toBe("FWHM")
    act(() => vi.advanceTimersByTime(300))
    fireEvent.change(formula(), { target: { value: "FWHM > 3" } })
    act(() => vi.advanceTimersByTime(399))
    expect(p.manda).not.toHaveBeenCalled()
    act(() => vi.advanceTimersByTime(1))
    expect(mandate(p)).toEqual([
      {
        rules: [{ measure: "snr", enabled: true, kind: "relative", comparison: "<", amount: 2.5 }],
        expression: { text: "FWHM > 3", enabled: true },
      },
    ])
  })

  it.each([
    ["FWHM / SNR  ", "SNR", "FWHM / SNR SNR"],
    ["FWHM > SNR  ", "_mediana", "FWHM > SNR_mediana"],
    ["", "FWHM", "FWHM"],
  ])("aggiungere a %o la voce %o scrive %o", (prima, voce, dopo) => {
    vi.useFakeTimers()
    formulaCon({ text: prima, enabled: false, origin: "setup" })
    fireEvent.change(screen.getByLabelText(t("selection.formula.add.aria")), {
      target: { value: voce },
    })
    expect(formula().value).toBe(dopo)
  })

  it("la voce vuota della tendina non scrive niente", () => {
    vi.useFakeTimers()
    const { p } = formulaCon({ text: "FWHM", enabled: false, origin: "setup" })
    fireEvent.change(screen.getByLabelText(t("selection.formula.add.aria")), {
      target: { value: "" },
    })
    act(() => vi.advanceTimersByTime(1000))
    expect(formula().value).toBe("FWHM")
    expect(p.manda).not.toHaveBeenCalled()
  })

  it("le voci da aggiungere, per gruppo, coi nomi della formula", () => {
    formulaCon(null)
    const tendina = screen.getByLabelText(t("selection.formula.add.aria")) as HTMLSelectElement
    const prima = tendina.options[0] as HTMLOptionElement
    expect([prima.value, prima.textContent]).toEqual(["", t("selection.formula.add")])
    const gruppi = [...tendina.querySelectorAll("optgroup")].map((g) => [
      g.label,
      [...g.querySelectorAll("option")].map((o) => o.value),
    ])
    expect(gruppi).toEqual([
      [
        t("selection.add.g.rules"),
        [
          "FWHM",
          "HFD",
          "Eccentricità",
          "Stelle",
          "SNR",
          "Fondo",
          "Gradiente",
          "Altezza",
          "Peso",
          "Scie",
          "SkyRate",
          "LunaAltezza",
          "LunaDistanza",
          "LunaIlluminata",
        ],
      ],
      [
        t("selection.add.g.stars"),
        ["PSFResidual", "FWHMSigma", "EccentricitySigma", "StelleSature"],
      ],
      [t("selection.add.g.signal"), ["PSFFlux", "PSFMeanFlux", "PSFCount"]],
      [
        t("selection.add.g.pixels"),
        [
          "Median",
          "Sigma",
          "Entropia",
          "NoiseRatio",
          "MStar",
          "NStar",
          "BandeRighe",
          "BandeColonne",
          "LatoChiaro",
        ],
      ],
      [
        t("selection.add.g.sky"),
        ["Azimut", "AngoloOrario", "LatoPilastro", "PuntoZero", "SoleAltezza"],
      ],
      [t("selection.add.g.group"), ["_mediana", "_dispersione", "_min", "_max"]],
      [t("selection.add.g.signs"), ["+", "−", "×", "÷", "(", ")", "<", ">", "≤", "≥", "e", "o"]],
    ])
    expect(screen.getByRole("option", { name: t("selection.add.e") })).toBeDefined()
  })
})

describe("la testa e Applica", () => {
  const applica = () => screen.getByRole("button", { name: /^Applica/ })

  it("il titolo, il totale gia' scritto, il gruppo e il collegamento alle Impostazioni", () => {
    const { container } = disegna()
    expect(screen.getByText(t("selection.rules.title")).tagName).toBe("B")
    expect(screen.getByText("L · 1 da scartare")).toBeDefined()
    const piede = container.querySelector(".al-sel__testo-25") as HTMLElement
    expect(piede.textContent).toBe(
      `${t("selection.rules.group", { gruppo: nomeGruppo(TESTA as never) })} ${t("selection.rules.settingsLink")}.`,
    )
    expect(within(piede).getByRole("link").getAttribute("href")).toBe("/impostazioni/selezione")
  })

  it("senza bozza Applica non vale e non c'e' l'avviso", () => {
    const { p } = disegna()
    expect(applica().textContent).toBe(t("selection.rules.apply"))
    expect(applica().getAttribute("aria-disabled")).toBe("true")
    expect(screen.queryByText(new RegExp(t("selection.rules.pending")))).toBeNull()
    fireEvent.click(applica())
    expect(p.applica).not.toHaveBeenCalled()
  })

  it("con la bozza vale e conta le soglie cambiate", () => {
    const { p } = disegna({
      dettaglio: dettaglio({
        group: { ...TESTA, has_draft: true },
        rules: [regola("fwhm", { changed: true }), regola("snr", { changed: true })],
      }),
    })
    expect(applica().textContent).toBe(t("selection.rules.apply.many", { n: numero(2) }))
    expect(applica().getAttribute("aria-disabled")).toBe("false")
    expect(screen.getByText(new RegExp(t("selection.rules.pending")))).toBeDefined()
    fireEvent.click(applica())
    expect(p.applica).toHaveBeenCalledOnce()
  })

  it("una soglia cambiata si dice al singolare", () => {
    disegna({
      dettaglio: dettaglio({
        group: { ...TESTA, has_draft: true },
        rules: [regola("fwhm", { changed: true }), regola("snr")],
      }),
    })
    expect(applica().textContent).toBe(t("selection.rules.apply.one", { n: numero(1) }))
  })

  it("con la bozza ma una formula che non si legge non vale", () => {
    const { p } = disegna({
      dettaglio: dettaglio({ group: { ...TESTA, has_draft: true } }),
      errore: { problem: "trailing", word: "" },
    })
    expect(applica().getAttribute("aria-disabled")).toBe("true")
    fireEvent.click(applica())
    expect(p.applica).not.toHaveBeenCalled()
  })

  it("la tendina dei setup c'e' solo quando ce n'e' piu' d'uno, e sceglie", () => {
    const { unmount } = disegna()
    expect(screen.queryByLabelText(t("selection.rules.setup"))).toBeNull()
    unmount()
    const scegli = vi.fn()
    disegna({
      setup: {
        voci: [
          { k: "a", l: "Askar 103" },
          { k: "b", l: "RedCat 51" },
        ],
        scelto: "a",
        scegli,
      },
    })
    const tendina = screen.getByLabelText(t("selection.rules.setup")) as HTMLSelectElement
    expect(tendina.value).toBe("a")
    expect([...tendina.options].map((o) => [o.value, o.textContent])).toEqual([
      ["a", "Askar 103"],
      ["b", "RedCat 51"],
    ])
    expect(tendina.getAttribute("style")).toBe(
      "flex: 0 0 auto; align-self: flex-start; max-width: 100%; min-height: 44px; box-sizing: border-box; font-family: var(--carattere);",
    )
    fireEvent.change(tendina, { target: { value: "b" } })
    expect(scegli).toHaveBeenCalledWith("b")
  })
})
