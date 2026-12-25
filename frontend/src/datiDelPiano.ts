import type { RigOnPage as Setup } from "./api/tipi"
import { type Chiave, minuscola, t } from "./i18n"

/** What the night plan reads of a setup, in words: the times' fields and the rest it may lack. */
const DATO_DEL_PIANO: Record<string, Chiave> = {
  cool_s: "plan.time.cool",
  unpark_s: "plan.step.unpark",
  open_s: "plan.time.open",
  park_s: "plan.step.park",
  close_s: "plan.time.close",
  warm_s: "plan.time.warm",
  slew_s: "plan.step.slew",
  focus_s: "plan.step.focus",
  filter_s: "plan.time.filter",
  dither_s: "plan.time.dither",
  download_s: "plan.time.download",
  focus_every_h: "plan.time.focusEvery",
  flip_s: "plan.time.flip",
  flat_s: "plan.time.flat",
  flip_pause_min: "plan.legend.pause",
  flip_after_min: "settings.night.flipAfter",
  flip_max_min: "settings.night.flipMax",
  flat_on: "settings.night.flat",
  flat_panel: "settings.night.flatPanel",
  temperature: "settings.night.group.temp",
  camera_type: "plan.need.cameraType",
  cooled: "plan.need.cooled",
  pixel_size_um: "plan.need.pixel",
  resolution: "plan.need.resolution",
  slots: "gear.f.slots",
  camera: "kind.camera",
  filter_wheel: "kind.filter_wheel",
  filters: "ui.word.filters",
  place: "plan.need.place",
}

/** One missing datum as the API sends it. */
export type Manca = Setup["plan_missing"][number]

/** The words of some missing data, one after the other; a place to confirm with its number. */
export const elencoDeiDati = (cosa: Pick<Manca, "what" | "position">[]): string =>
  cosa
    .map((m) => minuscola(t(DATO_DEL_PIANO[m.what] ?? "plan.time.other", { n: m.position ?? "" })))
    .join(", ")
