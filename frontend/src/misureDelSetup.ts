import type { RigOnPage as Setup } from "./api/tipi"
import { t } from "./i18n"

/** Optics and camera in full, "ottica non indicata" for the missing one (board `defC`). */
export function coppiaDelSetup(r: Setup): string {
  return t("object.production.title", {
    ottica: r.optics ?? t("gear.rig.noOptics"),
    camera: r.camera ?? t("gear.rig.noCamera"),
  })
}
