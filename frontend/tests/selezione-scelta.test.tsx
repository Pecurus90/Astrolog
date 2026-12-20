// @vitest-environment jsdom
/**
 * **La scelta** della Selezione da sola (tavola v139, carta "La scelta"): il calendario del mese
 * con le notti che hanno frame, le frecce fra i mesi che ne hanno, e il resoconto per oggetto e
 * setup, filtro per filtro.
 */
import { cleanup, fireEvent, render, screen, within } from "@testing-library/react"
import { afterEach, describe, expect, it, vi } from "vitest"

import { giornoDelMese, numero, oreEMinuti, t } from "../src/i18n"
import { tintaDi } from "../src/MisureDati"
import { type Vista, nomeLinguetta } from "../src/SelezioneDati"
import { LaScelta, type Mese, type Partenza, meseDi } from "../src/SelezioneScelta"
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

function disegna(
  campi: Record<string, unknown> | null = {},
  mese: Mese = APRILE,
  altro: Partial<Partenza> = {},
) {
  const setMese = vi.fn()
  const tocca = vi.fn()
  const setParti = vi.fn()
  const scegli = vi.fn()
  const v = campi === null ? null : (vista({ nights: NOTTI, ...campi }) as unknown as Vista)
  const partenza: Partenza = {
    parti: "notte",
    setParti,
    progetti: [],
    scelto: null,
    scegli,
    ...altro,
  }
  const reso = render(
    <LaScelta
      vista={v}
      partenza={partenza}
      calendario={{ mese, setMese, tocca }}
      formato="desktop"
    />,
  )
  return { ...reso, setMese, tocca, setParti, scegli }
}

const giorni = (c: HTMLElement) =>
  [...c.querySelectorAll(".al-calendario__giorno")].filter(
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
    const scelta = notte("2025-04-28", 5, true)
    expect(scelta.getAttribute("aria-pressed")).toBe("true")
    expect(scelta.dataset.tinta).toBe("scelto-luna")
    const libera = notte("2025-04-10", 3)
    expect(libera.getAttribute("aria-pressed")).toBe("false")
    expect(libera.dataset.tinta).toBe("su")
    expect(within(libera).getByText("✓").className).toContain("al-calendario__segni")
    const stella = within(libera).getByText("★")
    expect(stella.className).toContain("al-calendario__stella")
    expect(stella.getAttribute("aria-hidden")).toBe("true")
    const vuoto = giorni(container)[0] as HTMLElement
    expect(vuoto.tagName).toBe("SPAN")
    expect(vuoto.dataset.tinta).toBeUndefined()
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
    expect(segno.dataset.tinta).toBe("su")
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
    expect(riga.firstElementChild?.textContent).toBe(nomeLinguetta(TAB as never))
    expect(
      within(riga).getByText(t("selection.summary.kept", { tenuti: "3", tot: "5" })),
    ).toBeDefined()
    expect(within(riga).getByText(oreEMinuti(540)).tagName).toBe("B")
    expect(within(riga).getByText(t("projects.row.of", { ore: oreEMinuti(900) }))).toBeDefined()
    expect(screen.queryByText(t("selection.summary.none"))).toBeNull()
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
    expect(screen.getByText(t("unit.nights", { n: "2" }))).toBeDefined()
    expect((container.querySelector(".al-sel__blocco-6") as HTMLElement).textContent).toBe("M 97")
    expect(screen.getByText(t("selection.summary.integration"))).toBeDefined()
    const pallino = container.querySelector(".al-legenda__pallino") as HTMLElement
    expect(pallino.style.getPropertyValue("--legenda-colore")).toBe(tintaDi("HA").fondo)
    expect(tintaDi("HA").fondo).not.toBe(tintaDi(undefined).fondo)
    expect(screen.getByText(t("selection.summary.none")).className).toBe(
      "al-testo al-testo--testo al-testo--tenue",
    )
  })
})

const M31 = {
  id: 7,
  name: null,
  object_name: "M 31",
  common_name: "Andromeda Galaxy",
  rig_title: "Askar 103 \u00b7 ATR2600M",
  frames: 172,
  goals: [
    { filter_name: "L", passband: "L", goal_s: 50400 },
    { filter_name: "Ha", passband: "HA", goal_s: 28800 },
  ],
}
const M33 = { ...M31, id: 9, object_name: "M 33", common_name: null, frames: 60, goals: [] }
const ANELLO = {
  id: 7,
  name: null,
  object_name: "M 31",
  common_name: "Andromeda Galaxy",
  goal_s: 79200,
  kept_s: 55200,
  total_s: 58800,
  not_kept: 11,
  done_pct: 70,
  goal_reached: false,
  filters: [
    { filter_name: "L", passband: "L", goal_s: 50400, kept_s: 36600, done_pct: 73 },
    { filter_name: "Ha", passband: "HA", goal_s: 28800, kept_s: 18600, done_pct: 65 },
  ],
}
const DAL_PROGETTO = { parti: "progetto" as const, progetti: [M31, M33], scelto: 7 }
const campo = () => screen.getByRole("combobox", { name: t("projects.search") })

describe("da dove si parte", () => {
  it("dalle notti: le due strade, il calendario, e un tocco porta al progetto", () => {
    const { setParti, container } = disegna()
    const da = screen.getByRole("radiogroup", { name: t("selection.from") })
    const notti = within(da).getByRole("radio", { name: t("selection.from.nights") })
    expect(notti.getAttribute("aria-checked")).toBe("true")
    expect(da.className).toContain("al-scelta--sottili")
    const piccolo = "al-testo al-testo--piccolo al-testo--tenue"
    expect(screen.getAllByText(t("selection.from"))[0]?.className).toBe(piccolo)
    expect(screen.getByText(t("selection.from.nights.sub")).className).toBe(piccolo)
    expect(container.querySelector(".al-calendario__giorno")).not.toBeNull()
    fireEvent.click(within(da).getByRole("radio", { name: t("selection.from.project") }))
    expect(setParti).toHaveBeenCalledWith("progetto")
  })

  it("da un progetto: la tendina, l'anello sulle ore tenute, per filtro e posa, niente calendario", () => {
    const { container } = disegna({ project: ANELLO }, APRILE, DAL_PROGETTO)
    expect(screen.getByText(t("selection.from.project.sub"))).toBeDefined()
    const tendina = screen.getByRole("link", { expanded: false })
    expect(tendina.getAttribute("aria-haspopup")).toBe("listbox")
    expect(tendina.textContent).toContain("M 31 · Andromeda Galaxy")
    expect(container.querySelector(".al-calendario__giorno")).toBeNull()
    const tit = container.querySelector(".al-testo--numero") as HTMLElement
    expect(tit.textContent).toBe("M 31 · Andromeda Galaxy")
    expect(screen.getByText(t("selection.summary.project"))).toBeDefined()
    expect(screen.getByText("70%")).toBeDefined()
    expect(screen.getByText(t("projects.row.of", { ore: oreEMinuti(79200) }))).toBeDefined()
    expect(container.querySelectorAll(".al-c-avanzamento__filtro")).toHaveLength(2)
    const nota = t("selection.project.without.many", { n: "11", ore: oreEMinuti(58800) })
    expect(screen.getByText(nota)).toBeDefined()
    expect((container.querySelector(".al-sel__blocco-6") as HTMLElement).textContent).toBe(
      t("selection.summary.perExposure"),
    )
  })

  it("la tendina si cerca, si sceglie col tocco o con Invio, Esc la chiude", () => {
    const { scegli } = disegna({ project: ANELLO }, APRILE, DAL_PROGETTO)
    fireEvent.click(screen.getByRole("link", { expanded: false }))
    const lista = screen.getByRole("listbox", { name: t("planner.list.projects") })
    expect(within(lista).getAllByRole("option")).toHaveLength(2)
    // two projects of one object on two setups: the setup tells them apart
    expect(within(lista).getAllByText("Askar 103 \u00b7 ATR2600M")).toHaveLength(2)
    expect(within(lista).getByText(/di obiettivo/).textContent).toBe(
      t("selection.project.goals", {
        ob: `L ${oreEMinuti(50400)} · Ha ${oreEMinuti(28800)}`,
        fr: t("unit.frames", { n: "172" }),
      }),
    )
    fireEvent.change(campo(), { target: { value: "m 33" } })
    expect(within(lista).getAllByRole("option")).toHaveLength(1)
    fireEvent.keyDown(campo(), { key: "Enter" })
    expect(scegli).toHaveBeenCalledWith(9)
    expect(screen.queryByRole("listbox")).toBeNull()
    fireEvent.click(screen.getByRole("link", { expanded: false }))
    fireEvent.change(campo(), { target: { value: "orione" } })
    expect(screen.getByText(t("selection.project.none", { q: "orione" }))).toBeDefined()
    fireEvent.keyDown(campo(), { key: "Escape" })
    expect(screen.queryByRole("listbox")).toBeNull()
    fireEvent.click(screen.getByRole("link", { expanded: false }))
    fireEvent.click(screen.getByRole("option", { name: /M 31/ }))
    expect(scegli).toHaveBeenLastCalledWith(7)
  })

  it("un progetto in attesa aperto da link: la tendina dice il suo nome", () => {
    disegna({ project: { ...ANELLO, id: 4, object_name: "NGC 7000", common_name: null } }, APRILE, {
      ...DAL_PROGETTO,
      scelto: 4,
    })
    expect(screen.getByRole("link", { expanded: false }).textContent).toContain("NGC 7000")
  })

  it("nessun progetto in corso: lo dice e si parte dalle notti", () => {
    const { setParti } = disegna(null, APRILE, { parti: "progetto" })
    expect(screen.getByText(t("selection.noProject"))).toBeDefined()
    expect(screen.getByText(t("selection.noProject.sub"))).toBeDefined()
    expect(screen.queryByRole("link", { expanded: false })).toBeNull()
    fireEvent.click(screen.getByRole("button", { name: t("selection.noProject.action") }))
    expect(setParti).toHaveBeenCalledWith("notte")
  })
})
