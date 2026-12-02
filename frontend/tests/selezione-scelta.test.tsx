// @vitest-environment jsdom
/**
 * **La scelta** della Selezione da sola (tavola v82, carta "La scelta"): il calendario del mese
 * con le notti che hanno frame, le frecce fra i mesi che ne hanno, e il resoconto per oggetto e
 * setup, filtro per filtro.
 */
import { cleanup, fireEvent, render, screen, within } from "@testing-library/react"
import { afterEach, describe, expect, it, vi } from "vitest"

import { cellaDi } from "../src/componenti/CalendarioNotti"
import { giornoDelMese, numero, oreEMinuti, t } from "../src/i18n"
import { pallinoDi } from "../src/MisureDati"
import { type Vista, nomeLinguetta } from "../src/SelezioneDati"
import { LaScelta, type Mese, meseDi } from "../src/SelezioneScelta"
import { TAB, vista } from "./selezione-banco"

afterEach(cleanup)

const APRILE: Mese = { anno: 2025, mese: 3 }
const NOTTI = [
  { date: "2024-12-05", frames: 2 },
  { date: "2025-03-30", frames: 2 },
  { date: "2025-04-10", frames: 3 },
  { date: "2025-04-28", frames: 5 },
  { date: "2025-06-02", frames: 1 },
  { date: "2026-01-01", frames: 1 },
]

function disegna(campi: Record<string, unknown> = {}, mese: Mese = APRILE) {
  const setMese = vi.fn()
  const tocca = vi.fn()
  const v = vista({ nights: NOTTI, ...campi }) as unknown as Vista
  const reso = render(
    <LaScelta vista={v} mese={mese} setMese={setMese} tocca={tocca} formato="desktop" />,
  )
  return { ...reso, setMese, tocca }
}

const giorni = (c: HTMLElement) =>
  [...c.querySelectorAll(".al-c-calendario-notti__colonna-4")].filter(
    (e) => !e.hasAttribute("aria-hidden"),
  ) as HTMLElement[]
const notte = (data: string, n: number, scelta = false) =>
  screen.getByRole("button", {
    name: t(scelta ? "selection.calendar.day.chosen" : "selection.calendar.day", {
      giorno: giornoDelMese(data),
      n: numero(n),
    }),
  })

describe("il mese di una data", () => {
  it("anno e mese da zero a undici", () => {
    expect(meseDi("2025-04-28")).toEqual({ anno: 2025, mese: 3 })
    expect(meseDi("2024-12-05")).toEqual({ anno: 2024, mese: 11 })
  })
})

describe("il calendario", () => {
  it("un giorno per data del mese, e solo le notti del mese si toccano", () => {
    const { container } = disegna()
    expect(giorni(container)).toHaveLength(30)
    expect(giorni(container).map((g) => g.firstElementChild?.textContent)).toEqual(
      Array.from({ length: 30 }, (_, i) => String(i + 1)),
    )
    expect(screen.getAllByRole("button", { pressed: true })).toHaveLength(1)
    expect(container.querySelectorAll("a[aria-pressed]")).toHaveLength(2)
  })

  it("la notte scelta, quella da scegliere e il giorno senza frame si vedono diversi", () => {
    const { container } = disegna()
    const cella = cellaDi("desktop")
    const scelta = notte("2025-04-28", 5, true)
    expect(scelta.getAttribute("aria-pressed")).toBe("true")
    expect(scelta.style.background).toBe("var(--testo)")
    expect(scelta.style.color).toBe("var(--carta)")
    expect(scelta.style.cursor).toBe("pointer")
    expect(scelta.style.fontWeight).toBe("500")
    expect(scelta.style.height).toBe(cella.height)
    const libera = notte("2025-04-10", 3)
    expect(libera.getAttribute("aria-pressed")).toBe("false")
    expect(libera.style.background).toBe("var(--giorno-su)")
    expect(libera.style.color).toBe("var(--giorno-su-testo)")
    expect(within(libera).getByText("✓").className).toBe("al-c-calendario-notti__blocco-2")
    const stella = within(libera).getByText("★")
    expect(stella.className).toBe("al-c-calendario-notti__strato-1")
    expect(stella.getAttribute("aria-hidden")).toBe("true")
    const vuoto = giorni(container)[0] as HTMLElement
    expect(vuoto.tagName).toBe("SPAN")
    expect(vuoto.style.background).toBe("var(--carta-2)")
    expect(vuoto.style.color).toBe("var(--testo)")
    expect(vuoto.style.cursor).toBe("default")
    expect(vuoto.style.fontWeight).toBe("500")
    expect(vuoto.style.height).toBe(cella.height)
  })

  it("toccare una notte la manda", () => {
    const { tocca } = disegna()
    fireEvent.click(notte("2025-04-10", 3))
    expect(tocca).toHaveBeenCalledWith("2025-04-10")
  })

  it("le frecce vanno al mese con frame prima e dopo, saltando quelli vuoti", () => {
    const { setMese } = disegna()
    fireEvent.click(screen.getByLabelText(t("ui.calendar.prev")))
    fireEvent.click(screen.getByLabelText(t("ui.calendar.next")))
    expect(setMese.mock.calls).toEqual([[{ anno: 2025, mese: 2 }], [{ anno: 2025, mese: 5 }]])
  })

  it("al primo e all'ultimo mese la freccia non va", () => {
    const { setMese } = disegna({ nights: [{ date: "2025-04-28", frames: 5 }] })
    for (const k of ["ui.calendar.prev", "ui.calendar.next"] as const) {
      const freccia = screen.getByLabelText(t(k))
      expect(freccia.getAttribute("aria-disabled")).toBe("true")
      fireEvent.click(freccia)
    }
    expect(setMese).not.toHaveBeenCalled()
  })

  it("dice quante notti sono scelte, al singolare con una notte sola", () => {
    const { unmount } = disegna()
    expect(screen.getByText(t("selection.calendar.some", { n: "1", tot: "6" }))).toBeDefined()
    unmount()
    disegna({ nights: [{ date: "2025-04-28", frames: 5 }] })
    expect(screen.getByText(t("selection.calendar.one", { n: "1", tot: "1" }))).toBeDefined()
  })

  it("la legenda col segno e i suoi colori", () => {
    disegna()
    const voce = screen.getByText(t("selection.calendar.legend"))
    const segno = voce.querySelector("i") as HTMLElement
    expect(segno.textContent).toBe("✓")
    expect(segno.style.background).toBe("var(--giorno-su)")
    expect(segno.style.color).toBe("var(--giorno-su-testo)")
  })
})

describe("il resoconto", () => {
  it("una notte: il suo nome, i frame, oggetto e setup, tenuti e ore di quante", () => {
    const { container } = disegna()
    expect(
      screen.getByText(t("selection.summary.night", { data: giornoDelMese("2025-04-28") })),
    ).toBeDefined()
    expect(screen.getByText(t("selection.summary.sub", { n: numero(5) }))).toBeDefined()
    expect(screen.getByText("M 97 · Askar 103 · ATR2600M")).toBeDefined()
    const riga = container.querySelector(".al-sel__griglia-1") as HTMLElement
    expect(riga.querySelector(".al-sel__riga-3")?.textContent).toBe(nomeLinguetta(TAB as never))
    expect(
      within(riga).getByText(t("selection.summary.kept", { tenuti: "3", tot: "5" })),
    ).toBeDefined()
    expect(within(riga).getByText(oreEMinuti(540)).tagName).toBe("B")
    expect(
      within(riga).getByText(t("selection.summary.of", { ore: oreEMinuti(900) })),
    ).toBeDefined()
    expect(container.querySelector(".al-sel__testo-12")).toBeNull()
  })

  it("piu' notti, il setup che manca, tutti tenuti, il pallino del filtro, nessun frame", () => {
    const { container } = disegna({
      chosen: ["2025-04-10", "2025-04-28"],
      remain: { frames: 0, seconds: 0, total_s: 0, total_frames: 0, not_measured: 0 },
      blocks: [
        {
          object_name: "M 97",
          object_key: "m-97",
          setup_name: null,
          rows: [{ ...TAB, passband: "HA", kept: 5, kept_s: 900, total_s: 900 }],
        },
      ],
    })
    expect(screen.getByText(t("selection.summary.nights", { n: "2" }))).toBeDefined()
    expect((container.querySelector(".al-sel__blocco-6") as HTMLElement).textContent).toBe("M 97")
    expect(screen.getByText(t("selection.summary.integration"))).toBeDefined()
    const pallino = container.querySelector(".al-sel__tondo-1") as HTMLElement
    expect(pallino.style.background).toBe(pallinoDi("HA").background)
    expect(pallinoDi("HA").background).not.toBe(pallinoDi(undefined).background)
    expect(screen.getByText(t("selection.summary.none")).className).toBe("al-sel__testo-12")
  })
})

describe("da dove si parte", () => {
  it("dalle notti, sole per ora: i progetti non ancora", () => {
    disegna()
    const da = screen.getByRole("radiogroup", { name: t("selection.from") })
    const notti = within(da).getByRole("radio", { name: t("selection.from.nights") })
    expect(notti.getAttribute("aria-checked")).toBe("true")
    expect(da.className).toContain("al-scelta--sottili")
    expect(screen.getAllByText(t("selection.from"))[0]?.className).toBe("al-sel__testo-4")
    expect(screen.getByText(t("selection.from.noProjects")).className).toBe("al-sel__testo-5")
  })
})
