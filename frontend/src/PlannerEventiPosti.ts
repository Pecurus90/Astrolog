import type { Evento, PassaggioDiSatellite } from "./api/eventi"
import type { CampoDelCorpo } from "./api/solare"
import { CAMPO_ENORME, type Punto, cimaDelCampo } from "./PlannerSolareDati"
import { type Misure, type Posto, cieloLibero } from "./PlannerSolareGesti"

/** Where the event is drawn: px per arcsec, the middle of the free sky, the main body, the other. */
export interface VistaDellEvento {
  k: number
  mezzo: Punto
  posto: Posto
  /** Of a meeting, where the second body is. */
  altro: Punto | null
  /** The field; null when Jupiter would vanish in it. */
  campo: CampoDelCorpo | null
}

// how many diameters of the body are in sight: Jupiter alone, a disc, a disc with a line beside
const ATTORNO = { giove: 3, disco: 1.45, fuori: 1.9 }
// air around the field
const ARIA = 1.12
// [T] PlannerEventi2: a line beside the disc is drawn at most this far, in radii
const ACCANTO = 1.45

/** How many diameters of the body the event takes. */
function attorno(e: Evento): number {
  if (e.type === "shadow") return ATTORNO.giove
  return e.satellite && !e.satellite.inside ? ATTORNO.fuori : ATTORNO.disco
}

/** How wide and tall the sky must be, arcsec, for the event alone. */
function daVedere(e: Evento): { w: number; h: number } {
  const d = e.face.diameter_arcsec
  if (!e.meeting) return { w: d * attorno(e), h: d * attorno(e) }
  // both whole, with room for their names
  const [x, y] = e.meeting.place
  const altri = (d + e.meeting.other_arcsec) * 1.2
  return { w: Math.abs(x) * 1.4 + altri, h: Math.abs(y) * 1.4 + altri }
}

/** The field to draw: not one that would leave Jupiter a dot. */
function campoVisto(e: Evento, campo: CampoDelCorpo | null): CampoDelCorpo | null {
  if (!campo || e.type !== "shadow") return campo
  const corto = Math.min(campo.width_arcsec, campo.height_arcsec)
  return corto > e.face.diameter_arcsec * CAMPO_ENORME ? null : campo
}

/** The scale and the places of an event, with the setup's field whole in sight. */
export function vistaDellEvento(
  e: Evento,
  chiesto: CampoDelCorpo | null,
  box: Misure,
): VistaDellEvento {
  const { libero, mezzo } = cieloLibero(box)
  const campo = campoVisto(e, chiesto)
  const serve = daVedere(e)
  const largo = Math.max(serve.w, campo ? campo.width_arcsec * ARIA : 0)
  const alto = Math.max(serve.h, campo ? -2 * cimaDelCampo(campo.field) * ARIA : 0)
  const k = Math.min(libero.w / largo, libero.h / alto)
  // a meeting has its middle between the two
  const [x, y] = e.meeting ? e.meeting.place : [0, 0]
  const meta = { x: (x * k) / 2, y: (y * k) / 2 }
  return {
    k,
    mezzo,
    posto: {
      cx: mezzo.x - meta.x,
      cy: mezzo.y - meta.y,
      r: (e.face.diameter_arcsec / 2) * k,
    },
    altro: e.meeting ? { x: mezzo.x + meta.x, y: mezzo.y + meta.y } : null,
    campo,
  }
}

/** A satellite's way over the sky, px from the disc's middle: where it is nearest, the ends of its
 *  line, its slope. A line far from the disc is brought beside it: there it is no longer to scale. */
export function viaDelSatellite(s: PassaggioDiSatellite, k: number, r: number) {
  const [nx, ny] = s.nearest
  const lontano = Math.hypot(nx, ny) * k
  const scala = lontano > ACCANTO * r ? (ACCANTO * r) / lontano : 1
  const p = { x: nx * k * scala, y: ny * k * scala }
  const [ux, uy] = s.heading
  const mezza = Math.max(1.4 * r, 100)
  return {
    p,
    da: { x: p.x - ux * mezza, y: p.y - uy * mezza },
    a: { x: p.x + ux * mezza, y: p.y + uy * mezza },
    giro: (Math.atan2(uy, ux) * 180) / Math.PI,
    lato: Math.max(s.size_arcsec * k, 8),
    // the words go away from the disc's middle
    fuori: p.y >= 0 ? 1 : -1,
  }
}

/** A planet's or a moon's radius on the screen, never under what one can see. */
export const raggioVisibile = (arcsec: number, k: number, minimo = 3): number =>
  Math.max((arcsec / 2) * k, minimo)

/** The two ends of a line of the backend, px, and a point at a share of it. */
export function lineaSulDisco(
  da: readonly [number, number],
  a: readonly [number, number],
  k: number,
  quota = 0,
) {
  const p = { x: da[0] * k, y: da[1] * k }
  const q = { x: a[0] * k, y: a[1] * k }
  return { da: p, a: q, li: { x: p.x + (q.x - p.x) * quota, y: p.y + (q.y - p.y) * quota } }
}

/** Where a shadow is at the event's instant, as a share of its way: it goes at an even pace. */
export function avanzamentoDellOmbra(e: Evento, luna: Evento["shadows"][number]["moon"]): number {
  const quando = (k: "shadow_enters" | "shadow_leaves") =>
    Date.parse(e.moments.find((m) => m.key === k && m.moon === luna)?.at ?? e.at)
  const [da, a] = [quando("shadow_enters"), quando("shadow_leaves")]
  return a > da ? (Date.parse(e.at) - da) / (a - da) : 0
}

/** Where the word under an eclipse goes: below the disc and the Moon that covers it. */
export function sottoLEclisse(e: Evento, k: number, r: number): number {
  const x = e.eclipse
  if (!x || e.body === "moon") return r + 24
  return Math.max(r, (x.cover[1] + x.cover_arcsec) * k) + 24
}

/** The strip on the ground across its line, km to px: half its width, and where the site is, down
 *  when the line passes north of it. */
export function schemaDellaStriscia(s: PassaggioDiSatellite, mezzaAltezza: number) {
  const scala = mezzaAltezza / Math.max(s.line_km * 1.2, s.strip_km * 0.7)
  const aNord = Math.cos((s.line_bearing_deg * Math.PI) / 180) >= 0
  return { mezza: (s.strip_km / 2) * scala, sito: s.line_km * scala * (aNord ? 1 : -1) }
}
