/**
 * Il banco della pagina **Progetti**: una riga dell'API e la sua scheda, finte e minime, e la
 * pagina aperta al suo indirizzo. Lo usano le prove della scheda, delle notti e dell'elenco.
 */
import { screen } from "@testing-library/react"

import { SALUTE, SPINA, STANOTTE, type Voce, disegna, impostazioni, rispondi } from "./banco"

export type Campi = Record<string, unknown>

export const RIGA: Campi = {
  id: 1,
  catalog_slug: "m-42",
  name: null,
  object_name: "M 42",
  common_name: "Great Orion Nebula",
  rig_id: 7,
  rig_title: "Rifrattore 80 · Mono 26",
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
      filter_name: "Hα 7nm",
      passband: "HA",
      done_s: 12600,
      goal_s: 18000,
      done_pct: 70,
    },
  ],
  last_night: "2026-11-20",
  next_night: { night_date: "2026-12-05", visible_s: 17100 },
  back_month: null,
  stalled: null,
  finished_at: null,
  origin: "planner",
  framing: null,
  tonight: null,
  goal_step_s: 1800,
}

/** A row: the base with some fields changed. */
export const riga = (campi: Campi = {}): Campi => ({ ...RIGA, ...campi })

/** The card's detail of a row: its filters, nights and measures. */
export const scheda = (r: Campi, campi: Campi = {}): Campi => ({
  ...r,
  kind: null,
  panel_count: 1,
  window_until_month: null,
  filters: [
    {
      filter_key: "ha",
      filter_name: "Hα 7nm",
      passband: "HA",
      panel: 0,
      done_s: 12600,
      frames: 42,
      goal_s: 18000,
      exposure_s: 300,
    },
  ],
  panels: [],
  unplaced_frames: 0,
  nights: [
    {
      night_id: 11,
      night_date: "2026-11-20",
      site: "Casa",
      integration_s: 6000,
      frames: 20,
      shooting: "narrowband",
    },
  ],
  months: [],
  measures: null,
  ...campi,
})

export const RIGS = [
  { id: 7, title: "Rifrattore 80 · Mono 26" },
  { id: 8, title: "Astrografo 51 · Colori 29" },
]

/** The page's answers: the list, each row's detail (or the one given), Gear, settings. */
export function progetti(
  righe: Campi[],
  {
    porte = {},
    casa = "Casa",
    offers = { asked: 0, later: false },
    schede = {},
  }: {
    porte?: Record<string, Voce>
    casa?: string | null
    offers?: { asked: number; later: boolean }
    schede?: Record<number, Campi>
  } = {},
) {
  rispondi({
    ...STANOTTE,
    ...Object.fromEntries(
      righe.map((r) => [
        `/api/v1/projects/${String(r.id)}`,
        { stato: 200, corpo: schede[r.id as number] ?? scheda(r) },
      ]),
    ),
    "/api/v1/projects": {
      stato: 200,
      corpo: { projects: righe, home_site: casa, offers },
    },
    "/api/v1/gear": { stato: 200, corpo: { instruments: [], rigs: RIGS, filters: [] } },
    "/api/v1/settings": { stato: 200, corpo: impostazioni(true) },
    "/api/v1/review": { stato: 200, corpo: { to_confirm: 0 } },
    "/api/health": { stato: 200, corpo: SALUTE },
    ...SPINA,
    // last: a door given here wins over the defaults above
    ...porte,
  })
}

export async function apri(indirizzo = "/progetti") {
  window.history.pushState({}, "", indirizzo)
  await disegna()
}

/** The card of the open project, by its name. */
export const cartaDi = (nome = "M 42"): Promise<HTMLElement> =>
  screen.findByRole("region", { name: nome })

/** The card's state pill: sign and words. */
export const pillola = (carta: HTMLElement): HTMLElement =>
  carta.querySelector(".al-prog__riga-7") as HTMLElement
