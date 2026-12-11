// @vitest-environment jsdom
/**
 * La carta **Progetti in corso** della Dashboard riga per riga (tavola v82, :85-98 e :218-226):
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
const righe = (c: HTMLElement) => [...c.querySelectorAll<HTMLElement>(".al-dash__griglia-7")]
const nomi = (c: HTMLElement) =>
  righe(c).map((r) => r.querySelector(".al-dash__testo-20")?.textContent)

describe("una riga della Dashboard", () => {
  it("anello, nome, sottotitolo, barra, filtri e le tre celle di stanotte", async () => {
    await montaDashboard({ altre: progetti([riga()]) })
    const c = await carta()
    expect(c.style.padding).toBe("24px 28px")
    expect(c.querySelector(".al-dash__riga-18 > .al-dash__testo-1")?.textContent).toBe(
      "Progetti in corso",
    )
    const apri = within(c).getByRole("link", { name: "Apri Progetti" })
    expect(apri.getAttribute("title")).toBe("Apri Progetti")
    expect(apri.getAttribute("href")).toBe("/progetti")
    expect(apri.textContent).toBe("↗")
    const r = righe(c)[0] as HTMLElement
    expect(r.getAttribute("href")).toBe("/progetti?p=1")
    const anello = r.querySelector(".al-dash__tondo-6") as HTMLElement
    expect(anello.style.animationPlayState).toBe("running")
    expect(anello.style.background).toBe(
      "conic-gradient(var(--anello) 0 65%, var(--traccia) 65% 100%)",
    )
    expect(anello.textContent).toBe("65%")
    // no kind, no window: only the hours
    expect(r.querySelector(".al-dash__testo-19")?.textContent).toBe(" · 5 h 10 di 8 h")
    const barra = r.querySelector(".al-dash__colonna-11 > [aria-hidden]") as HTMLElement
    expect(barra.className).toBe("al-dash__riga-20")
    expect([...barra.children].map((p) => p.getAttribute("style"))).toEqual([
      "flex: 12600 1 0%; background: var(--filtro-ha);",
      "flex: 10200 1 0%; background: none;",
    ])
    const filtri = r.querySelector(".al-dash__riga-21") as HTMLElement
    expect([...filtri.children].map((x) => x.textContent)).toEqual(["Hα 3 h 30"])
    expect((filtri.querySelector(".al-dash__tondo-8") as HTMLElement).style.background).toBe(
      "var(--filtro-ha)",
    )
    expect(
      [...r.querySelectorAll(".al-dash__colonna-12")].map((x) =>
        [...x.children].map((y) => y.textContent),
      ),
    ).toEqual([
      ["4 h 06", "di posa stanotte"],
      ["22:10", "transito"],
      ["74°", "dalla Luna"],
    ])
  })

  it("un filtro coi frame tutti senza tempo dice «senza durata», non «0 h» (#141)", async () => {
    const lum = { filter_key: "l", filter_name: "Lum", passband: "L", done_s: 0, untimed: 1 }
    await montaDashboard({
      altre: progetti([
        riga({ done_s: 0, untimed: 1, bar: [{ ...lum, goal_s: null, done_pct: 0 }] }),
      ]),
    })
    const r = righe(await carta())[0] as HTMLElement
    const filtri = r.querySelector(".al-dash__riga-21") as HTMLElement
    expect([...filtri.children].map((x) => x.textContent)).toEqual(["Lum senza durata"])
  })

  it("il tipo, la finestra e i filtri senza nome si dicono; senza ore mancanti niente pezzo vuoto", async () => {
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
    expect(r.querySelector(".al-dash__testo-19")?.textContent).toBe(
      " · banda larga · 5 h 10 di 8 h · finestra fino a marzo",
    )
    const barra = r.querySelector(".al-dash__riga-20") as HTMLElement
    expect([...barra.children].map((p) => p.getAttribute("style"))).toEqual([
      "flex: 3600 1 0%; background: none;",
    ])
    expect(r.querySelector(".al-dash__riga-21")?.textContent).toBe("nessun filtro 1 h")
  })

  it("senza filtri o senza ore la barra resta vuota", async () => {
    await montaDashboard({
      altre: progetti([
        riga({ bar: [] }),
        riga({
          id: 2,
          object_name: "M 1",
          done_s: 0,
          done_pct: 0,
          tonight: { ...STANOTTE, exposure_s: 3600 },
        }),
      ]),
    })
    const c = await carta()
    for (const r of righe(c)) {
      const barra = r.querySelector(".al-dash__colonna-11 > [aria-hidden]") as HTMLElement
      expect(barra.className).toBe("al-dash__riga-20")
      expect(barra.children).toHaveLength(0)
    }
  })

  it("stanotte senza posa nota: un punto di domanda e serve la previsione, il resto c'e'", async () => {
    await montaDashboard({
      altre: progetti([riga({ tonight: { ...STANOTTE, exposure_s: null } })]),
    })
    const r = righe(await carta())[0] as HTMLElement
    expect(
      [...r.querySelectorAll(".al-dash__colonna-12")].map((x) => x.firstChild?.textContent),
    ).toEqual(["?", "22:10", "74°"])
    expect(r.querySelector(".al-dash__colonna-12 .al-dash__testo-17")?.textContent).toBe(
      "serve la previsione",
    )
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
    const celle = (r: HTMLElement) =>
      [...r.querySelectorAll(".al-dash__colonna-12")].map((x) =>
        [...x.children].map((y) => y.textContent),
      )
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
    expect(c.style.padding).toBe("20px")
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
