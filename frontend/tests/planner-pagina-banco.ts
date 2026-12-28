/**
 * Il banco della pagina **Planner > Cielo profondo** (tavola v84): le tre liste di stanotte, la
 * ricerca, la scheda di un oggetto con la sua notte e il suo anno, a Cima Ekar. Lo usano la prova
 * della pagina (`planner-pagina.test.tsx`) e quella della scheda (`planner-scheda.test.tsx`).
 */
import { readFileSync } from "node:fs"
import { resolve } from "node:path"

import type { ListRow, PlannerList } from "../src/api/planner"
import { SALUTE, SPINA, STANOTTE, type Voce, disegna, impostazioni, rispondi } from "./banco"
import { oggetto } from "./banco-planner"
import { NON_ANCORA, ROTTE_DEL_CIELO } from "./cupola-banco"
import { STANOTTE_PIENA } from "./dashboard-banco"
import { riga as rigaDelProgetto } from "./progetti-banco"

const H = (h: string) => `2026-09-30T${h}:00+02:00`
const D = (h: string) => `2026-10-01T${h}:00+02:00`

/** A list row: M 31 shot, up to 72 degrees, Moon at 95 degrees, unless the test says otherwise. */
export function rigaDellaLista(r: Partial<ListRow> = {}): ListRow {
  return {
    key: "m-31",
    name: "M 31",
    common_name: "Galassia di Andromeda",
    type_code: "GALAXY",
    constellation: "And",
    ra_deg: 10.68,
    dec_deg: 41.27,
    size_arcmin: 190,
    magnitude: 3.4,
    surface_brightness: null,
    candidate: false,
    visible_min: 380,
    highest_alt: 72,
    highest_at: D("01:10"),
    moon_deg: 95,
    shot: null,
    project: null,
    ...r,
  }
}

export const M31 = rigaDellaLista({
  shot: { frames: 120, integration_s: 7200, untimed: 0, productions: 3 },
})
const NGC7000 = rigaDellaLista({
  key: "ngc-7000",
  name: "NGC 7000",
  common_name: null,
  type_code: null,
  constellation: "Cyg",
  visible_min: 0,
  highest_alt: null,
  highest_at: null,
  moon_deg: null,
})
const IC1396 = rigaDellaLista({
  key: "ic-1396",
  name: "IC 1396",
  common_name: "Proboscide d'elefante",
  constellation: "Cep",
  visible_min: 90,
  highest_alt: 50,
  highest_at: H("23:40"),
  moon_deg: null,
})

/** A list as `GET /planner/list` sends it; `total` is the rows' count unless given. */
export function lista(righe: ListRow[], p: Partial<PlannerList> = {}): PlannerList {
  return {
    state: "ready",
    night: "2026-09-30",
    altitudes: [20, 25, 30, 35, 40],
    archive_empty: false,
    total: righe.length,
    rows: righe,
    ...p,
  }
}

const PROGETTI = lista([
  rigaDellaLista({
    project: rigaDelProgetto({
      catalog_slug: "m-31",
      done_s: 3600,
      goal_s: 14400,
      done_pct: 25,
      rig_title: "Rifrattore",
    }) as unknown as ListRow["project"],
  }),
  rigaDellaLista({
    key: "m-33",
    name: "M 33",
    common_name: null,
    project: rigaDelProgetto({
      catalog_slug: "m-33",
      done_s: 5400,
      goal_s: null,
      done_pct: null,
      rig_title: null,
    }) as unknown as ListRow["project"],
  }),
])

const RIPRESE = lista([
  M31,
  rigaDellaLista({
    key: "m-45",
    name: "M 45",
    common_name: null,
    shot: { frames: 1, integration_s: 0, untimed: 1, productions: 1 },
  }),
])

const punto = (at: string, altitude_deg: number, horizon_deg: number | null = null) => ({
  at,
  altitude_deg,
  azimuth_deg: 90,
  horizon_deg,
})

/** M 31 tonight at Cima Ekar: risen at dusk, highest after one, the window 21:00-04:00. */
export const OGGETTO = oggetto({
  night: "2026-09-30",
  row: M31,
  altitude_deg: 30,
  windows: [[H("21:00"), D("04:00")]],
  highest: { at: D("01:10"), altitude_deg: 72, azimuth_deg: 180, toward: "s" },
  transit: { at: D("01:10"), altitude_deg: 72, azimuth_deg: 180, toward: "s" },
  moon_near: ["narrow"],
  track: [
    punto(H("19:00"), 12, 8),
    punto(H("20:00"), 20, 8),
    punto(H("21:00"), 30, 8),
    punto(H("22:00"), 40, 8),
    punto(H("23:00"), 52, 8),
    punto(D("00:00"), 63, 8),
    punto(D("01:00"), 72, 8),
    punto(D("02:00"), 64, 8),
    punto(D("03:00"), 50, 8),
    punto(D("04:00"), 31, 8),
    punto(D("05:00"), 22, 8),
  ],
  best_from: 10,
  best_to: 10,
})

/** The routes the page asks for; `porte` win over them. */
export function rotte(porte: Record<string, Voce> = {}): Record<string, Voce> {
  return {
    ...STANOTTE,
    "/api/v1/tonight": { stato: 200, corpo: STANOTTE_PIENA },
    "/api/v1/planner/list?which=best": { stato: 200, corpo: lista([M31, NGC7000, IC1396]) },
    "/api/v1/planner/list?which=projects": { stato: 200, corpo: PROGETTI },
    "/api/v1/planner/list?which=shots": { stato: 200, corpo: RIPRESE },
    "/api/v1/planner/object/m-31": { stato: 200, corpo: OGGETTO },
    "/api/v1/settings": { stato: 200, corpo: impostazioni(true) },
    // the sky not turning yet: the dome has its own tests
    ...ROTTE_DEL_CIELO,
    "/api/v1/sky/night": { stato: 200, corpo: NON_ANCORA },
    "/api/v1/review": { stato: 200, corpo: { to_confirm: 0 } },
    "/api/health": { stato: 200, corpo: SALUTE },
    ...SPINA,
    ...porte,
  }
}

/** The Planner at `indirizzo` with the bench's answers. */
export async function apriPlanner(
  indirizzo = "/planner?formato=desktop",
  porte: Record<string, Voce> = {},
) {
  rispondi(rotte(porte))
  window.history.pushState({}, "", indirizzo)
  conFoglioDelPlanner()
  await disegna()
}

// jsdom loads no sheet: names and roles read `display`, which v94 moved into al-plan__ classes
// the v58 copy until the Planner moves to the delivery (piano 44.3.2.5)
const FOGLIO = readFileSync(resolve(process.cwd(), "src/stili/vecchio/consegna.css"), "utf-8")
const PLANNER_V94 = FOGLIO.slice(FOGLIO.indexOf("/* v94 (coda 9/12)"))

/** The sheet's v94 Planner block in the document, once, as the browser has it. */
function conFoglioDelPlanner(): void {
  if (document.getElementById("foglio-planner-v94")) return
  const s = document.createElement("style")
  s.id = "foglio-planner-v94"
  s.textContent = PLANNER_V94
  document.head.append(s)
}

/** The query of every list the page asked, in order: `which`, `limit` and the Criteri. */
export function domandeDelleListe(chieste: readonly string[]): URLSearchParams[] {
  return chieste
    .filter((u) => u.includes("/api/v1/planner/list"))
    .map((u) => new URL(u, "http://localhost").searchParams)
}
