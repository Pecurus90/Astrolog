/**
 * Il banco della **Selezione dei frame**: una notte di M 97 in L, cinque frame (tre tenuti, uno da
 * scartare per la FWHM, uno in "scartate"), il gruppo con le sue righe, e le rotte dei gesti.
 */
import { screen } from "@testing-library/react"

import { SALUTE, SPINA, STANOTTE, type Voce, disegna, impostazioni, rispondi } from "./banco"

export const NOTTE = "2025-04-28"
export const GRUPPO = '["Askar|ATR|560", "l", "catalog:m-97|180000|100|400|1"]'
export const LINGUETTA = '["l", 180000, 100, 400, 1]'

const MISURE = [
  "fwhm",
  "eccentricity",
  "stars",
  "snr",
  "background",
  "altitude",
  "signal_weight",
  "trails",
  "sky_rate",
  "moon_altitude",
  "moon_separation",
  "moon_illumination",
]

export function regola(measure: string, campi: Record<string, unknown> = {}) {
  const accesa = ["fwhm", "stars", "snr"].includes(measure)
  return {
    measure,
    enabled: accesa,
    kind: "relative",
    comparison: ["stars", "snr", "signal_weight", "altitude", "moon_separation"].includes(measure)
      ? "<"
      : ">",
    amount: 2.5,
    origin: "start",
    bound:
      measure === "fwhm" ? 2.9 : measure === "snr" ? 0.136 : measure === "altitude" ? null : 10,
    silent: null,
    discards: measure === "fwhm" ? 1 : 0,
    setup: { enabled: accesa, kind: "relative", comparison: ">", amount: 2.5 },
    changed: false,
    below_floor: false,
    ...campi,
  }
}

export const REGOLE = MISURE.map((m) => regola(m))

export const TESTA = {
  key: GRUPPO,
  object_key: "m-97",
  object_name: "M 97",
  setup_name: "Askar 103 \u00b7 ATR2600M",
  filter_name: "L",
  exposure_s: 180,
  gain: 100,
  offset: 400,
  binning: 1,
  frames: 5,
  measured: 5,
  discard: 1,
  discard_by_rules: 1,
  draft_discard: null,
  has_draft: false,
  arcsec: true,
  floor_arcsec: 1.2,
}

export function frame(id: number, campi: Record<string, unknown> = {}) {
  return {
    id,
    name: `M97_L_${id}.fits`,
    night: NOTTE,
    start: `2025-04-28T23:0${id}:00+02:00`,
    state: "kept",
    in_scartate: false,
    verdicts: [],
    draft_state: null,
    draft_verdicts: [],
    values: { fwhm: 2 + id / 10, snr: 0.15, stars: 1600, airmass: 1.2, trails: 0 },
    group: GRUPPO,
    preview: { state: "later", reason: null, same: "later" },
    ...campi,
  }
}

export const FRAMES = [
  frame(1),
  frame(2),
  frame(3, { state: "kept_by_hand", values: { fwhm: 2.3, snr: 0.15, trails: 1 } }),
  frame(4, {
    state: "discard",
    values: { fwhm: 3.4, snr: 0.15 },
    verdicts: [{ rule: "fwhm", comparison: ">", at_limit: false, value: 3.4, bound: 2.9 }],
  }),
  frame(5, { state: "discard", in_scartate: true, values: { fwhm: 3.5, snr: 0.15 } }),
]

export const TAB = {
  key: LINGUETTA,
  filter_name: "L",
  passband: "L",
  exposure_s: 180,
  gain: 100,
  offset: 400,
  binning: 1,
  frames: 5,
  shows_exposure: false,
  shows_gain: false,
  shows_offset: false,
  shows_binning: false,
  groups: [GRUPPO],
}

export const MB = 52_000_000

export function vista(campi: Record<string, unknown> = {}) {
  return {
    nights: [
      { date: "2025-03-30", frames: 2 },
      { date: NOTTE, frames: 5 },
    ],
    chosen: [NOTTE],
    projects: [],
    project: null,
    blocks: [
      {
        object_name: "M 97",
        object_key: "m-97",
        setup_name: "Askar 103 \u00b7 ATR2600M",
        rows: [{ ...TAB, kept: 3, kept_s: 540, total_s: 900 }],
      },
    ],
    discard: {
      frames: 1,
      seconds: 180,
      size_bytes: MB,
      by_hand: 0,
      by_filter: [{ filter_name: "L", frames: 1 }],
      frame_ids: [4],
      folders: [
        {
          path: "D:/Astro/M97/L",
          to: "D:/Astro/scartate/M97/L",
          frames: 1,
          size_bytes: MB,
          frame_ids: [4],
        },
      ],
    },
    remain: { frames: 3, seconds: 540, total_s: 900, total_frames: 5, not_measured: 0 },
    aside: {
      frames: 1,
      size_bytes: MB,
      frame_ids: [5],
      folders: [
        {
          path: "D:/Astro/scartate/M97/L",
          came_from: "D:/Astro/M97/L",
          frames: 1,
          size_bytes: MB,
          frame_ids: [5],
        },
      ],
    },
    tabs: [TAB],
    ...campi,
  }
}

export const DETTAGLIO = {
  group: TESTA,
  rules: REGOLE,
  expression: null,
  expression_discards: 0,
  stats: [{ measure: "fwhm", median: 2.3, dispersion: 0.2, minimum: 2.1, maximum: 3.5, n: 5 }],
  frames: [],
}

export const ESITO = { done: [4], failed: [], size_bytes: MB, folders: 1, to_trash: 0, forever: 0 }

export const PIANO = {
  frames: [5],
  size_bytes: MB,
  folders: [
    { root_id: 1, path: "D:/Astro/scartate/M97/L", frames: 1, size_bytes: MB, trash: true },
  ],
  trash: [{ root_id: 1, trash: true }],
  forever: 0,
}

/** Le rotte della pagina; `altre` le cambia o le aggiunge (quelle col metodo vincono sempre). */
export function selezione(altre: Record<string, Voce> = {}) {
  rispondi({
    ...STANOTTE,
    "PUT /api/v1/selection/frames/": { stato: 200, corpo: { frame_id: 4, state: "kept_by_hand" } },
    "POST /api/v1/selection/frames/move": { stato: 200, corpo: ESITO },
    "POST /api/v1/selection/frames/return": { stato: 200, corpo: { ...ESITO, done: [5] } },
    "POST /api/v1/selection/frames/deletion-plan": { stato: 200, corpo: PIANO },
    "POST /api/v1/selection/frames/delete": {
      stato: 200,
      corpo: { ...ESITO, done: [5], to_trash: 1 },
    },
    "PUT /api/v1/selection/group/draft": { stato: 200, corpo: TESTA },
    "POST /api/v1/selection/group/apply": { stato: 200, corpo: TESTA },
    "/api/v1/selection/expression": { stato: 200, corpo: { problem: null, word: "" } },
    "/api/v1/selection/view": { stato: 200, corpo: vista() },
    "/api/v1/selection/frames": {
      stato: 200,
      corpo: { groups: [{ ...TESTA, rules: REGOLE }], frames: FRAMES },
    },
    "/api/v1/selection/group": { stato: 200, corpo: DETTAGLIO },
    "/api/v1/settings": { stato: 200, corpo: impostazioni(true) },
    "/api/v1/review": { stato: 200, corpo: { to_confirm: 0 } },
    "/api/health": { stato: 200, corpo: SALUTE },
    ...SPINA,
    ...altre,
  })
}

/** La pagina dall'indirizzo, piena: il riquadro del frame c'e'. */
export async function apriSelezione(indirizzo = `/selezione-dei-frame?notte=${NOTTE}`) {
  window.history.pushState({}, "", indirizzo)
  const reso = await disegna()
  await screen.findByText("Notte del 28 aprile")
  return reso
}
