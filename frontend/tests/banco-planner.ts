/** Fixtures of Planner > Inquadratura: a setup, its field, Crea's answer, a project, the object. */
import type { PlannerCreate, PlannerObject } from "../src/api/planner"

export const RIG = {
  id: 3,
  title: "Rifrattore",
  focal_mm: 530,
  numbers: { field: { width: 2.5, height: 1.7 } },
}
export const CAMPO = {
  outline: [
    [-0.5, 0],
    [0, 0.3],
    [0.5, 0],
    [0, -0.3],
  ],
  seeing_arcsec: null,
  seeing_state: "no_key",
  mosaic_max: 6,
  setups: [
    {
      rig_id: 3,
      name: "Rifrattore",
      width_deg: 2.5,
      height_deg: 1.7,
      total_width_deg: 2.5,
      total_height_deg: 1.7,
      scale_arcsec_px: 1.46,
      focal_ratio: 5,
      focal_mm: 530,
      fit: "fits",
      panels: [
        [
          [-1.25, 0.85],
          [1.25, 0.85],
          [1.25, -0.85],
          [-1.25, -0.85],
        ],
      ],
      sampling: { seeing_class: null, pixel_max_um: null },
    },
  ],
}

export function riga(r: Partial<PlannerCreate["filters"][number]> = {}) {
  return {
    filter_name: "Ha",
    filter_key: "ha",
    passband: "HA",
    band: "narrow" as const,
    goal_s: 7200,
    exposure_s: 300,
    binning: null,
    done_s: 0,
    provisional_s: 0,
    not_found_s: 0,
    to_shoot_s: 9000,
    frames_left: 30,
    done_pct: 0,
    reached: false,
    left_s: 7200,
    added_by_hand: false,
    start_binning: null,
    ...r,
  }
}

export function crea(p: Partial<PlannerCreate> = {}): PlannerCreate {
  return {
    schemes: [{ scheme: "hoo", offered: true }],
    scheme: "hoo",
    filters: [riga(), riga({ filter_name: "OIII", filter_key: "oiii", passband: "OIII" })],
    stars: false,
    star_filters: [],
    star_frames: null,
    stars_s: 0,
    goal_step_s: 1800,
    star_title: null,
    stars_missing: [],
    addable: [],
    others: [],
    panels: 1,
    total_s: 14400,
    done_s: 0,
    provisional_s: 0,
    not_found_s: 0,
    left_s: 14400,
    to_shoot_s: 18000,
    margin_pct: 25,
    not_found: [],
    nights: 2,
    best_month: 10,
    sky: "known",
    start: { hours_min: 600, broad_s: 120, narrow_s: 300 },
    name_default: "M 31",
    priority: "medium",
    project_id: null,
    other_setups: [],
    can_save: true,
    reason: null,
    ...p,
  }
}

export const PROGETTO = {
  id: 7,
  catalog_slug: "m-31",
  name: null,
  rig_id: 3,
  rig_title: "Rifrattore",
  done_s: 3600,
  goal_s: 14400,
  done_pct: 25,
  framing: { ra_deg: 10.68, dec_deg: 41.27, rotation_deg: 20, cols: 1, rows: 1, overlap_pct: 20 },
}

export function oggetto(o: Partial<PlannerObject> = {}): PlannerObject {
  return {
    state: "ready",
    night: "2026-10-15",
    row: {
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
      visible_min: 360,
      highest_alt: 80,
      highest_at: null,
      moon_deg: null,
      shot: null,
      project: null,
    },
    size_minor_arcmin: 60,
    angle_deg: 35,
    altitude_deg: 30,
    windows: [],
    highest: null,
    transit: null,
    moon_near: [],
    track: [],
    months: Array.from({ length: 12 }, (_, i) => ({
      month: i + 1,
      visible_s: i === 9 ? 21600 : 3600,
      good: i === 9,
    })),
    window_until: 11,
    back_month: null,
    season: "good",
    overlap_start_pct: 20,
    best_from: 10,
    best_to: 10,
    projects: [],
    found: [],
    ...o,
  } as PlannerObject
}
