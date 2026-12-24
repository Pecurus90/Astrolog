/**
 * Il banco del **Piano della notte**: un piano della pagina finto e minimo, come lo scrive
 * `POST /stanotte/piano/pagina`, e le risposte che la pagina chiede.
 */
import type { components } from "../src/api/schema"
import { SALUTE, SPINA, STANOTTE, type Voce, impostazioni, rispondi } from "./banco"

type Piano = components["schemas"]["PagePlan"]
type Blocco = components["schemas"]["Block"]

/** A block of M 42 from 22:00 to 00:00, site time +01:00, two filters. */
export const BLOCCO: Blocco = {
  id: "b1",
  kind: "oggetto",
  project_id: 1,
  panel: 0,
  panels: 1,
  name: "M 42",
  start: "2026-12-21T22:00:00+01:00",
  end: "2026-12-22T00:00:00+01:00",
  by_hand: false,
  colour: 0,
  rounds_changed: false,
  transit: "2026-12-21T23:30:00+01:00",
  bands: [
    {
      start: "2026-12-21T22:00:00+01:00",
      end: "2026-12-22T00:00:00+01:00",
      rows: [
        {
          filter_key: "ha",
          filter: "Hα 7nm",
          passband: "HA",
          exposure_s: 300,
          binning: 1,
          per_round: 2,
        },
        {
          filter_key: "oiii",
          filter: "OIII 7nm",
          passband: "OIII",
          exposure_s: 300,
          binning: 1,
          per_round: 1,
        },
      ],
    },
  ],
  count: {
    rows: [
      { filter: "Hα 7nm", passband: "HA", frames: 14, exposure_s: 300, length_s: 4200 },
      { filter: "OIII 7nm", passband: "OIII", frames: 7, exposure_s: 300, length_s: 2100 },
    ],
    dither: { n: 4, s: 34 },
    download: null,
    filter_change: null,
    autofocus: { n: 1, s: 180 },
    flip_min: null,
    length_s: 7200,
    used_s: 6616,
    idle_s: 584,
  },
  why: [
    { kind: "transit", at: "2026-12-21T23:30:00+01:00", first: [], then: [], altitude_deg: null },
  ],
  conflicts: [],
  flip: null,
  altitude: [
    { at: "2026-12-21T22:00:00+01:00", deg: 40 },
    { at: "2026-12-22T00:00:00+01:00", deg: 50 },
  ],
}

/** The line under the dropdown of the plan's setup. */
export const SOTTO = "mono · ruota 7 filtri"

/** The plan of tonight: one block, two proposals, the night's parts, the plugin's stamps. */
export const PIANO: Piano = {
  setup_id: 7,
  setups: [{ setup_id: 7, blocks: 1, name: "Rifrattore 80", sub_line: SOTTO }],
  other_site_id: null,
  has_projects: true,
  site_id: 1,
  site: "Casa",
  night: "2026-12-21",
  nights: [
    "2026-12-21",
    "2026-12-22",
    "2026-12-23",
    "2026-12-24",
    "2026-12-25",
    "2026-12-26",
    "2026-12-27",
  ],
  verdict: { verdict: "go", exposure_s: 22200, dark_s: 32400 },
  start: null,
  end: null,
  dark_returns: null,
  axis: { start: "2026-12-21T16:30:00+01:00", end: "2026-12-22T08:30:00+01:00" },
  sky_bands: [
    {
      kind: "day",
      starts_at: "2026-12-21T16:30:00+01:00",
      ends_at: "2026-12-21T17:00:00+01:00",
      judged: false,
    },
    {
      kind: "dark",
      starts_at: "2026-12-21T18:40:00+01:00",
      ends_at: "2026-12-22T06:00:00+01:00",
      judged: false,
    },
  ],
  moon: {
    phase_key: "waxing_gibbous",
    illumination_pct: 82,
    lit_side: "right",
    track: [
      { at: "2026-12-21T20:00:00+01:00", alt_deg: 10, counts: true },
      { at: "2026-12-21T21:00:00+01:00", alt_deg: 20, counts: true },
    ],
  },
  shooting: [
    { start: "2026-12-21T18:40:00+01:00", end: "2026-12-21T19:30:00+01:00", kind: "broad" },
    { start: "2026-12-21T19:30:00+01:00", end: "2026-12-22T06:00:00+01:00", kind: "narrow" },
  ],
  parts: [
    {
      kind: "start",
      start: "2026-12-21T21:30:00+01:00",
      end: "2026-12-21T21:55:00+01:00",
      written: true,
      steps: [{ step: "cool", min: 10, n: null }],
    },
    {
      kind: "close",
      start: "2026-12-22T00:00:00+01:00",
      end: "2026-12-22T00:20:00+01:00",
      written: true,
      steps: [{ step: "park", min: 1, n: null }],
    },
  ],
  blocks: [BLOCCO],
  can_compose: true,
  rounds_min: 1,
  rounds_max: 20,
  has_dark: true,
  proposals: [
    {
      project_id: 1,
      name: "M 42",
      closes_weeks: null,
      colour: 0,
      exposure_s: 14400,
      to_shoot: [{ filter_key: "ha", filter: "Hα 7nm", passband: "HA", s: 7800 }],
      drop_s: 7200,
      moon_bands: [
        {
          band: "narrow",
          exposure_s: 14400,
          start: null,
          end: null,
          moon_deg: 74,
          need_deg: 30,
          moon_ok: true,
          filter: "Hα 7nm",
        },
      ],
      planned: true,
      panels: 1,
      panels_planned: 1,
      moon_ok: true,
      moon_deg: 74,
      narrow_from: null,
      narrow_all_night: false,
    },
    {
      project_id: 2,
      name: "NGC 2244",
      closes_weeks: 3,
      colour: 1,
      exposure_s: null,
      to_shoot: [{ filter_key: "ha", filter: "Hα 7nm", passband: "HA", s: 3600 }],
      drop_s: 3600,
      moon_bands: [
        {
          band: "broad",
          exposure_s: null,
          start: null,
          end: null,
          moon_deg: 40,
          need_deg: 60,
          moon_ok: false,
          filter: null,
        },
        {
          band: "narrow",
          exposure_s: null,
          start: null,
          end: null,
          moon_deg: 40,
          need_deg: 30,
          moon_ok: true,
          filter: "Hα 7nm",
        },
      ],
      planned: false,
      panels: 1,
      panels_planned: 0,
      moon_ok: false,
      moon_deg: 40,
      narrow_from: "2026-12-21T23:45:00+01:00",
      narrow_all_night: false,
    },
  ],
  forecast: "known",
  weather: [
    { start: "2026-12-21T16:30:00+01:00", end: "2026-12-22T08:30:00+01:00", verdict: "go" },
  ],
  totals: { dark_s: 32400, planned_s: 7200, overhead_s: 2700, free_s: 22500, flat: false },
  missing_times: [],
  left_out: [],
  idle: null,
  dropped: 0,
  revertible: false,
  changed_at: null,
  requested_at: null,
  changed_after_request: false,
}

/** The plan with some fields changed. */
export const piano = (campi: Partial<Piano> = {}): Piano => ({ ...PIANO, ...campi })

/** The page's answers: the plan, which brings the dropdown's setups; `porte` adds or overrides. */
export function rispondiPiano(corpo: unknown, porte: Record<string, Voce> = {}) {
  rispondi({
    ...STANOTTE,
    "POST /api/v1/stanotte/piano/pagina": { stato: 200, corpo },
    "/api/v1/settings": { stato: 200, corpo: impostazioni(true) },
    "/api/v1/review": { stato: 200, corpo: { to_confirm: 0 } },
    "/api/health": { stato: 200, corpo: SALUTE },
    ...SPINA,
    ...porte,
  })
}
