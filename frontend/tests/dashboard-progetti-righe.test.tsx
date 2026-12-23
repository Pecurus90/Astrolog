// @vitest-environment jsdom
/**
 * La carta **Progetti in corso** della Dashboard riga per riga (tavola v139, 85-91; telefono v76):
 * il sottotitolo coi soli pezzi che l'API conosce, la barra dei filtri, le tre celle di stanotte,
 * l'ordine che si offre solo con la previsione, e la forma del telefono.
 */
import { fireEvent, screen, within } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import { pulisci } from "./banco"
import { montaDashboard } from "./dashboard-banco"

afterEach(pulisci)

const STANOTTE = {
  night_date: "2026-09-30",
  state: "known",
  transit: "2026-09-30T22:10+02:00",
  moon_deg: 74,
  visible_s: 18000,
  exposure_s: 14760,
}
const riga = (campi: Record<string, unknown> = {}) => ({
  id: 1,
  catalog_slug: "ic-1396",
  name: null,
  object_name: "IC 1396",
  common_name: null,
  rig_id: 7,
  rig_title: "Rifrattore 80",
  group: "running",
  done_s: 18600,
  goal_s: 28800,
  missing_s: 10200,
  over_s: 0,
  done_pct: 65,
  goal_reached: false,
  bar: [
    {
      filter_key: "ha",
      filter_name: "Hα",
      passband: "HA",
      done_s: 12600,
      goal_s: 18000,
      done_pct: 70,
    },
  ],
  last_night: "2026-09-28",
  next_night: null,
  back_month: null,
  stalled: null,
  finished_at: null,
  origin: "planner",
  framing: null,
  kind: null,
  panel_count: 1,
  panels: [],
  window_until_month: null,
  tonight: STANOTTE,
  ...campi,
})

const progetti = (righe: unknown[]) => ({
  "/api/v1/projects": {
    stato: 200,
    corpo: { projects: righe, home_site: "Cima Ekar", offers: { asked: 0, later: false } },
  },
})
const carta = () => screen.findByRole("region", { name: "Progetti in corso" })
const righe = (c: HTMLElement) => [...c.querySelectorAll<HTMLElement>(".al-riga-progetto")]
const nomi = (c: HTMLElement) =>
  righe(c).map((r) => r.querySelector(".al-riga-progetto__testa > b")?.textContent)
const testa = (r: HTMLElement) =>
  [...(r.querySelector(".al-riga-progetto__testa")?.children ?? [])].map((x) => x.textContent)
const legenda = (r: HTMLElement) =>
  [...r.querySelectorAll(".al-riga-progetto__legenda > *")].map((x) => x.textContent)
const pezzi = (r: HTMLElement) =>
  [...r.querySelectorAll<HTMLElement>(".al-barra--a-pezzi > .al-barra__pieno")].map((p) => [
    p.style.getPropertyValue("--barra-parte"),
    p.style.getPropertyValue("--barra-colore"),
  ])
const celle = (r: HTMLElement) =>
  [...r.querySelectorAll(".al-riga-progetto__cifra")].map((x) =>
    [...x.children].map((y) => y.textContent),
  )

// board v139 Dashboard 85-91 and its RigaProgetto
describe("una riga della Dashboard", () => {
  it("anello, nome, ore, barra, filtri e le tre celle di stanotte", async () => {
    await montaDashboard({ altre: progetti([riga()]) })
    const c = await carta()
    expect(c.dataset.pad).toBe("s-6 s-7")
    expect(c.querySelector(".al-dash__riga-18 .al-testo--titolo")?.textContent).toBe(
      "Progetti in corso",
    )
    const apri = within(c).getByRole("link", { name: "Apri Progetti" })
    expect(apri.getAttribute("title")).toBe("Apri Progetti")
    expect(apri.getAttribute("href")).toBe("/progetti")
    expect(apri.textContent).toBe("↗")
    const r = righe(c)[0] as HTMLElement
    expect(r.getAttribute("href")).toBe("/progetti?p=1")
    const anello = r.querySelector(".al-anello") as HTMLElement
    expect(anello.style.getPropertyValue("--anello-parte")).toBe("65")
    expect(anello.textContent).toBe("65%")
    // no kind, no window: only the hours
    expect(testa(r)).toEqual(["IC 1396", "5 h 10 di 8 h"])
    expect(pezzi(r)).toEqual([["43.75%", "var(--filtro-0)"]])
    expect(legenda(r)).toEqual(["Hα 3 h 30"])
    expect(
      (r.querySelector(".al-legenda__pallino") as HTMLElement).style.getPropertyValue(
        "--legenda-colore",
      ),
    ).toBe("var(--filtro-0)")
    expect(celle(r)).toEqual([
      ["4 h 06", "di posa stanotte"],
      ["22:10", "transito"],
      ["74°", "dalla Luna"],
    ])
  })

  it("le ore annunciate stanno in due pillole accanto alle fatte, mai sommate", async () => {
    await montaDashboard({
      altre: progetti([riga({ provisional_s: 5400, not_found_s: 4800 })]),
    })
    const r = righe(await carta())[0] as HTMLElement
    expect(testa(r)).toEqual([
      "IC 1396",
      "5 h 10 di 8 h",
      "1 h 30 provvisorie",
      "1 h 20 non trovate",
    ])
    expect(r.querySelector(".al-pillola--contorno")?.textContent).toBe("1 h 30 provvisorie")
    expect(r.querySelector(".al-pillola--incerta")?.textContent).toBe("1 h 20 non trovate")
  })

  it("la barra e' quota dell'obiettivo; oltre l'obiettivo la base sono le fatte", async () => {
    const ha = { filter_key: "ha", filter_name: "Hα", passband: "HA", goal_s: 36000 }
    const oiii = { filter_key: "oiii", filter_name: "OIII", passband: "OIII", goal_s: 36000 }
    await montaDashboard({
      altre: progetti([
        riga({
          id: 1,
          done_s: 54000,
          goal_s: 72000,
          missing_s: 36000,
          bar: [
            { ...ha, done_s: 54000, done_pct: 100 },
            { ...oiii, done_s: 0, done_pct: 0 },
          ],
        }),
        riga({
          id: 2,
          done_s: 54000,
          goal_s: 36000,
          missing_s: 0,
          over_s: 18000,
          bar: [{ ...ha, done_s: 54000, done_pct: 100 }],
        }),
      ]),
    })
    const [a, b] = righe(await carta()) as HTMLElement[]
    expect(pezzi(a as HTMLElement)[0]).toEqual(["75.00%", "var(--filtro-0)"])
    expect(pezzi(b as HTMLElement)[0]).toEqual(["100.00%", "var(--filtro-0)"])
  })

  it("un filtro coi frame tutti senza tempo dice «senza durata», non «0 h» (#141)", async () => {
    const lum = { filter_key: "l", filter_name: "Lum", passband: "L", done_s: 0, untimed: 1 }
    await montaDashboard({
      altre: progetti([
        riga({ done_s: 0, untimed: 1, bar: [{ ...lum, goal_s: null, done_pct: 0 }] }),
      ]),
    })
    const r = righe(await carta())[0] as HTMLElement
    expect(legenda(r)).toEqual(["Lum senza durata"])
  })

  it("il tipo, la finestra e i filtri senza nome si dicono; la barra e' solo cio' che c'e'", async () => {
    await montaDashboard({
      altre: progetti([
        riga({
          kind: "broadband",
          window_until_month: 3,
          missing_s: 0,
          bar: [
            {
              filter_key: "",
              filter_name: null,
              passband: null,
              done_s: 3600,
              goal_s: null,
              done_pct: null,
            },
          ],
        }),
      ]),
    })
    const r = righe(await carta())[0] as HTMLElement
    expect(testa(r)).toEqual(["IC 1396", "banda larga", "5 h 10 di 8 h", "finestra fino a marzo"])
    expect(pezzi(r)).toHaveLength(1)
    expect(legenda(r)).toEqual(["nessun filtro 1 h"])
  })

  it("senza filtri la barra resta vuota", async () => {
    await montaDashboard({ altre: progetti([riga({ bar: [] })]) })
    const r = righe(await carta())[0] as HTMLElement
    expect(pezzi(r)).toHaveLength(0)
  })

  it("stanotte senza posa nota: un trattino e serve la previsione, il resto c'e'", async () => {
    await montaDashboard({
      altre: progetti([riga({ tonight: { ...STANOTTE, exposure_s: null } })]),
    })
    const r = righe(await carta())[0] as HTMLElement
    expect(celle(r)).toEqual([
      ["—", "serve la previsione"],
      ["22:10", "transito"],
      ["74°", "dalla Luna"],
    ])
  })

  it("senza cielo per stanotte: trattini, e la posa di stanotte resta il sottotitolo", async () => {
    await montaDashboard({
      altre: progetti([
        riga({ tonight: null }),
        riga({
          id: 2,
          object_name: "M 1",
          tonight: { ...STANOTTE, transit: null, moon_deg: null },
        }),
      ]),
    })
    const c = await carta()
    // same hours: the order stays the one the API wrote
    const [senzaCielo, conPosa] = righe(c)
    expect(celle(conPosa as HTMLElement)).toEqual([
      ["4 h 06", "di posa stanotte"],
      ["—", "transito"],
      ["—", "dalla Luna"],
    ])
    expect(celle(senzaCielo as HTMLElement)).toEqual([
      ["—", "di posa stanotte"],
      ["—", "transito"],
      ["—", "dalla Luna"],
    ])
  })

  it("con uno o due progetti si offre il Planner sotto le righe", async () => {
    await montaDashboard({ altre: progetti([riga()]) })
    const c = await carta()
    const pochi = c.querySelector(".al-dash__pochi") as HTMLElement
    expect(pochi.textContent).toContain("Un solo progetto in corso.")
    // board: with one or two the rows keep their height, flex none
    expect((c.querySelector(".al-riga-progetto") as HTMLElement).dataset.flex).toBe("none")
    expect(
      within(pochi)
        .getByRole("link", { name: /Apri il Planner/ })
        .getAttribute("href"),
    ).toBe("/planner")
  })

  it("con tre progetti le righe riempiono la carta, senza invito", async () => {
    await montaDashboard({ altre: progetti([riga({ id: 1 }), riga({ id: 2 }), riga({ id: 3 })]) })
    const c = await carta()
    const righe = [...c.querySelectorAll<HTMLElement>(".al-riga-progetto")]
    expect(righe).toHaveLength(3)
    expect(righe.map((r) => r.dataset.flex)).toEqual([undefined, undefined, undefined])
    expect(c.querySelector(".al-dash__pochi")).toBeNull()
  })
})

describe("l'ordine", () => {
  it("con la previsione di uno solo si offre Meglio stanotte; la scelta si vede", async () => {
    await montaDashboard({
      altre: progetti([
        riga({ id: 1, object_name: "A", done_s: 9000, tonight: null }),
        riga({ id: 2, object_name: "B", done_s: 3600, tonight: { ...STANOTTE, exposure_s: 7200 } }),
      ]),
    })
    const c = await carta()
    const gruppo = within(c).getByRole("tablist", { name: "Ordine dei progetti" })
    const voci = within(gruppo).getAllByRole("tab")
    expect(voci.map((v) => [v.textContent, v.getAttribute("aria-selected")])).toEqual([
      ["Per ore", "true"],
      ["Meglio stanotte", "false"],
    ])
    expect(nomi(c)).toEqual(["A", "B"])
    fireEvent.click(voci[1] as HTMLElement)
    expect(
      within(gruppo)
        .getAllByRole("tab")
        .map((v) => v.getAttribute("aria-selected")),
    ).toEqual(["false", "true"])
    expect(nomi(c)).toEqual(["B", "A"])
  })

  it("senza previsione solo Per ore, e l'ordine resta per ore", async () => {
    const senza = { ...STANOTTE, state: "no_forecast", transit: null, exposure_s: null }
    await montaDashboard({
      altre: progetti([
        riga({ id: 1, object_name: "A", done_s: 3600, tonight: senza }),
        riga({ id: 2, object_name: "B", done_s: 9000, tonight: senza }),
      ]),
    })
    const c = await carta()
    expect(
      within(c)
        .getAllByRole("tab")
        .map((v) => v.textContent),
    ).toEqual(["Per ore"])
    expect(nomi(c)).toEqual(["B", "A"])
  })
})

describe("sul telefono", () => {
  it("la carta del telefono: titolo, riga col collegamento e la barra stretta", async () => {
    await montaDashboard({ altre: progetti([riga({ id: 4 })]), larga: 390 })
    const c = await carta()
    expect(c.style.getPropertyValue("--carta-pad")).toBe("20px")
    expect(c.querySelector(".al-dash__colonna-26 > .al-dash__testo-29")?.textContent).toBe(
      "Progetti in corso",
    )
    const r = c.querySelector(".al-dash__griglia-18") as HTMLElement
    expect(r.getAttribute("href")).toBe("/progetti?p=4")
    expect(r.querySelector(".al-dash__testo-36")?.textContent).toBe("IC 1396")
    expect(r.querySelector(".al-dash__testo-37")?.textContent).toBe("4 h 06")
    const barra = r.querySelector(".al-dash__colonna-27 > [aria-hidden]") as HTMLElement
    expect(barra.className).toBe("al-dash__riga-40")
    expect(barra.children).toHaveLength(2)
    pulisci()
    await montaDashboard({ altre: progetti([riga({ bar: [] })]), larga: 390 })
    const vuota = (await carta()).querySelector(
      ".al-dash__colonna-27 > [aria-hidden]",
    ) as HTMLElement
    expect(vuota.className).toBe("al-dash__riga-40")
    expect(vuota.children).toHaveLength(0)
  })
})
