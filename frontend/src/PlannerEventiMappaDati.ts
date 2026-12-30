import type { PassaggioDiSatellite } from "./api/eventi"
import type { Punto } from "./PlannerSolareDati"
import type { Misure } from "./PlannerSolareGesti"

/** A place on the ground, degrees: latitude, longitude East. */
export type Luogo = readonly [number, number]
/** What the map shows: its middle as a share of the whole world, and how near. */
export interface Sguardo {
  mezzo: Punto
  zoom: number
}
/** One tile: its address and where it goes, px. */
export interface Tessera {
  z: number
  x: number
  y: number
  a: Punto
}

/** A tile's side. [C openstreetmap.org wiki, Slippy map tilenames: 256 px] */
export const LATO = 256
// metres of a pixel at the equator with the whole world in one tile [C the same page]
const METRI_PX = 156_543.03
// the nearest place at the edge of the strip has this much air around
const ARIA = 1.3
// a strip nobody sees whole is shown at least this many km around the site
const ATTORNO_KM = 4

// degrees as radians
const rad = (g: number) => (g * Math.PI) / 180

/** A place on the web's Mercator, as a share of the world's side from its top left corner. */
export function nelMondo([lat, lon]: Luogo): Punto {
  const s = Math.asinh(Math.tan(rad(lat)))
  return { x: lon / 360 + 0.5, y: 0.5 - s / (2 * Math.PI) }
}

/** A place on the box, px. */
export function sullaMappa(l: Luogo, v: Sguardo, box: Misure): Punto {
  const p = nelMondo(l)
  const lato = LATO * 2 ** v.zoom
  // the shorter way around: a strip may cross the 180th meridian
  const dx = p.x - v.mezzo.x - Math.round(p.x - v.mezzo.x)
  return { x: box.w / 2 + dx * lato, y: box.h / 2 + (p.y - v.mezzo.y) * lato }
}

/** A line of places as an SVG path. */
export const tracciato = (luoghi: readonly Luogo[], v: Sguardo, box: Misure): string =>
  luoghi
    .map((l) => sullaMappa(l, v, box))
    .map((p, i) => `${i ? "L" : "M"}${p.x.toFixed(1)} ${p.y.toFixed(1)}`)
    .join("")

/** The strip as a closed shape: one edge there, the other back. */
export const contorno = (s: PassaggioDiSatellite, v: Sguardo, box: Misure): string =>
  `${tracciato([...s.track.map((p) => p.left), ...s.track.map((p) => p.right).reverse()], v, box)}Z`

/** Where the map opens: the site in the middle, the whole width of the strip in sight. */
export function sguardoDiPartenza(
  sito: Luogo,
  s: PassaggioDiSatellite,
  box: Misure,
  zoom: { min: number; max: number },
): Sguardo {
  const km = Math.max((s.line_km + s.strip_km / 2) * ARIA, ATTORNO_KM)
  const mezzo = Math.min(box.w, box.h) / 2
  const vicino = Math.floor(Math.log2((METRI_PX * Math.cos(rad(sito[0])) * mezzo) / (km * 1000)))
  return { mezzo: nelMondo(sito), zoom: entro(vicino, zoom) }
}

/** A zoom the map has. */
const entro = (z: number, { min, max }: { min: number; max: number }) =>
  Math.min(max, Math.max(min, z))

/** Nearer or farther by some steps, around a point of the box that stays where it is. */
export function avvicinato(
  v: Sguardo,
  passi: number,
  zoom: { min: number; max: number },
  fermo: Punto = { x: 0, y: 0 },
): Sguardo {
  const z = entro(v.zoom + passi, zoom)
  // from the middle of the box to the point, as a share of the world, before and after
  const cambio = 1 / (LATO * 2 ** v.zoom) - 1 / (LATO * 2 ** z)
  return spostato({ ...v, zoom: z }, { x: fermo.x * cambio, y: fermo.y * cambio })
}

/** The middle moved by a share of the world, never past the poles. */
function spostato(v: Sguardo, d: Punto): Sguardo {
  const x = v.mezzo.x + d.x
  return { ...v, mezzo: { x: x - Math.floor(x), y: Math.min(1, Math.max(0, v.mezzo.y + d.y)) } }
}

/** The map dragged by some px. */
export const trascinato = (v: Sguardo, dx: number, dy: number): Sguardo =>
  spostato(v, { x: -dx / (LATO * 2 ** v.zoom), y: -dy / (LATO * 2 ** v.zoom) })

/** The tiles that cover the box, only those in sight: the map's policy forbids asking ahead. */
export function tessereInVista({ mezzo, zoom: z }: Sguardo, box: Misure): Tessera[] {
  const n = 2 ** z
  const angolo = { x: mezzo.x * n * LATO - box.w / 2, y: mezzo.y * n * LATO - box.h / 2 }
  const capi = (da: number, lungo: number) => {
    const primo = Math.floor(da / LATO)
    return Array.from({ length: Math.ceil((da + lungo) / LATO) - primo }, (_, i) => primo + i)
  }
  return capi(angolo.y, box.h)
    .filter((y) => y >= 0 && y < n)
    .flatMap((y) =>
      capi(angolo.x, box.w).map((x) => ({
        z,
        x: ((x % n) + n) % n,
        y,
        a: { x: x * LATO - angolo.x, y: y * LATO - angolo.y },
      })),
    )
}

/** Which way the satellite goes at the place of its line nearest the site: that place and the
 *  turn of an arrow, degrees clockwise from the right. */
export function verso(
  s: PassaggioDiSatellite,
  v: Sguardo,
  box: Misure,
): { a: Punto; giro: number } {
  const i = Math.max(1, Math.floor(s.track.length / 2))
  const [p, q] = [s.track[i - 1], s.track[i]]
  if (!p || !q) return { a: { x: 0, y: 0 }, giro: 0 }
  const [da, a] = [sullaMappa(p.line, v, box), sullaMappa(q.line, v, box)]
  return { a, giro: (Math.atan2(a.y - da.y, a.x - da.x) * 180) / Math.PI }
}
