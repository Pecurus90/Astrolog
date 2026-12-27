import type { SetupFrame } from "./api/planner"
import type { Scarto } from "./cielo/messaggi"
import type { Disposizione } from "./PlannerInquadraSchema"

// [T] Planner v84 1087: the handle 34 px past the field's edge
const OLTRE = 34
// [T] Planner v139 `ly`: the label 14 px under the field
const SOTTO = 14
// [T] Planner v139 `geoA`: the label never lower than 172 px from the sky's bottom
const FINO = 172

/** Where the rotation handle and the field's label sit, px from the field's centre. A field zoomed
 *  past the box keeps its label above the ruler. */
export function postiDelCampo(
  pannelli: SetupFrame["panels"],
  d: Disposizione,
  altezza: number,
  rotazione: number,
): { maniglia: Scarto; etichetta: number } {
  const angoli = pannelli.flat()
  const fondo = Math.max(0, ...angoli.map(([, y]) => y))
  const raggio = Math.max(0, ...angoli.map(([x, y]) => Math.hypot(x, y)))
  const r = raggio * d.k + OLTRE
  // East left: an angle from North through East turns the field's top toward the left
  const giro = (rotazione * Math.PI) / 180
  return {
    maniglia: { x: -r * Math.sin(giro), y: -r * Math.cos(giro) },
    etichetta: Math.min(fondo * d.k + SOTTO, altezza - FINO - d.cy),
  }
}
