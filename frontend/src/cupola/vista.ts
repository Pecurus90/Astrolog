/**
 * Where the dome is seen from (tavola v139 `cupola.js`, camera): from outside, from inside, or the
 * whole sphere, and the moves between them. Numbers in, numbers out: three.js only draws them.
 */
import type { Vista } from "../api/cupola"
import {
  altAzDi,
  angolo,
  daAltAz,
  direzione,
  dopo,
  contrario,
  fra,
  gira,
  type Giro,
  giroFra,
  misto,
  type Notte,
  postoDi,
  svolta,
  type V3,
} from "./conti"

/** The view's numbers: each one moves alone, so a change of view is a walk between two of these. */
export interface Camera {
  /** From outside: the azimuth and the altitude it looks from, and how far, in radii. */
  daAz: number
  daAlt: number
  lontano: number
  /** From inside: where it looks, and the height of the field in degrees. */
  az: number
  alt: number
  campo: number
  /** 0 outside, 1 inside. */
  dentro: number
  /** 0 the dome over the site, 1 the whole sphere, its pole up. */
  sfera: number
}

// [T] cupola.js `camera.fov` from outside
const CAMPO_FUORI = 40
// the dome fills the sky between the controls and the time bar (Marco 28/12): how far, how high
const CUPOLA = { lontano: 2.7, daAlt: 12, centro: 0.3 }
// px beside the dome for E and W
const ORLO = 44
// the sphere whole between the same two
const SFERA = { lontano: 4.4, daAlt: 16, centro: -0.18 }
// [T] cupola.js `entra`, `zoom`: the field from inside, and past what one goes in or out
const DENTRO = { campo: 80, alt: 22, massimo: 100, minimo: 0.25 }
// [T] cupola.js `zoom`: radii past which one goes in
const VICINO = 1.7
// and the farthest from outside
const LONTANISSIMO = 6
// degrees the object chosen stays off the middle, so its night's path opens beside it
const DI_LATO = 12

/** The start: outside, looking where the planets culminate, south or, from the south, north. */
export function partenza(vista: Vista, sud: boolean): Camera {
  const base: Camera = {
    daAz: sud ? 194 : 14,
    daAlt: CUPOLA.daAlt,
    lontano: CUPOLA.lontano,
    az: sud ? 14 : 194,
    alt: DENTRO.alt,
    campo: DENTRO.campo,
    dentro: 0,
    sfera: 0,
  }
  return { ...base, ...versoLaVista(base, vista) }
}

/** Which of the three views it is, halfway moves going to the nearer. */
export const vistaDi = (c: Camera): Vista =>
  c.dentro > 0.5 ? "inside" : c.sfera > 0.5 ? "sphere" : "dome"

/** Where a view brings the camera. */
export function versoLaVista(c: Camera, vista: Vista): Partial<Camera> {
  if (vista === "inside")
    return c.dentro > 0.5
      ? { sfera: 0, dentro: 1 }
      : { dentro: 1, sfera: 0, az: angolo(c.daAz + 180), alt: DENTRO.alt, campo: DENTRO.campo }
  const { lontano, daAlt } = vista === "sphere" ? SFERA : CUPOLA
  return {
    dentro: 0,
    sfera: vista === "sphere" ? 1 : 0,
    lontano,
    daAlt,
    ...(c.dentro > 0.5 && { daAz: angolo(c.az + 180) }),
  }
}

/** The camera after a drag of `dx`, `dy` px over a sky `altezza` px high ([T] cupola.js `muovi`). */
export function trascinata(c: Camera, dx: number, dy: number, altezza: number): Camera {
  if (c.dentro < 0.5)
    return {
      ...c,
      daAz: angolo(c.daAz - dx * 0.28),
      daAlt: fra(c.daAlt + dy * 0.22, 3, c.sfera > 0.5 ? 88 : 48),
    }
  const g = c.campo / altezza
  return {
    ...c,
    az: angolo(c.az - dx * g * 1.1),
    alt: fra(c.alt + dy * g, c.sfera > 0.5 ? -89 : -8, 89),
  }
}

/** A step of zoom: over 1 away, under 1 closer. Closer than the dome one goes in, wider than the
 *  eye one goes out: then the view to walk to. */
export function ingrandita(c: Camera, passo: number): Camera | Vista {
  if (c.dentro < 0.5) {
    const lontano = c.lontano * passo
    if (lontano < VICINO && passo < 1) return "inside"
    return { ...c, lontano: fra(lontano, VICINO, LONTANISSIMO) }
  }
  const campo = c.campo * passo
  if (campo > DENTRO.massimo && passo > 1) return c.sfera > 0.5 ? "sphere" : "dome"
  return { ...c, campo: fra(campo, DENTRO.minimo, DENTRO.massimo) }
}

/** A walk of the camera: where to, and for how long. `frena`: fast at the start, as a flight. */
export interface Tratto {
  a: Partial<Camera>
  ms: number
  frena?: boolean
}

/** Turns so that a direction of the world is in front. */
export function voltata(c: Camera, w: V3): Tratto {
  const { alt, az } = altAzDi(w)
  if (c.dentro > 0.5) return { a: { az, alt: fra(alt, c.sfera > 0.5 ? -89 : -2, 89) }, ms: 900 }
  // the sphere shows its near side, the dome the far one
  if (c.sfera > 0.5) return { a: { daAz: az, daAlt: fra(alt, 10, 40) }, ms: 900 }
  return { a: { daAz: angolo(az + 180 + DI_LATO) }, ms: 900 }
}

/** The flight to a direction of the world, until `campo` degrees of sky fill the view: the dome
 *  turns until it is in front, then one goes in ([T] cupola.js `vola`). */
export function volo(c: Camera, w: V3, campo: number): Tratto[] {
  const { alt: vera, az } = altAzDi(w)
  const alt = fra(vera, c.sfera > 0.5 ? -89 : -2, 89)
  if (c.dentro > 0.5) {
    const largo = Math.max(c.campo, Math.min(70, Math.abs(svolta(c.az, az)) + 30))
    return [
      { a: { az, alt, campo: largo }, ms: 900 },
      { a: { campo }, ms: 1700, frena: true },
    ]
  }
  return [
    { a: { daAz: angolo(az + 180), daAlt: fra(alt * 0.55 + 16, 10, 62), lontano: 2.4 }, ms: 1100 },
    // already looking there: from outside these two are not seen
    { a: { az, alt, campo: 70 }, ms: 0 },
    { a: { dentro: 1, campo }, ms: 2300, frena: true },
  ]
}

// the numbers that are angles: they turn the short way
const GIRI = new Set<keyof Camera>(["daAz", "az"])
// the ones that are sizes: twice is as far as half
const SCALE = new Set<keyof Camera>(["campo", "lontano"])

/** The camera `k` of the way along a walk that left from `da`, 0 to 1. */
export function lungoIlTratto(da: Camera, { a, frena }: Tratto, k: number): Camera {
  // [T] cupola.js `ease`, and the flight's own
  const e = frena ? 1 - (1 - k) ** 3 : k < 0.5 ? 4 * k ** 3 : 1 - (2 - 2 * k) ** 3 / 2
  const c = { ...da }
  for (const chiave of Object.keys(a) as (keyof Camera)[]) {
    const [x, y] = [da[chiave], a[chiave] ?? da[chiave]]
    if (GIRI.has(chiave)) c[chiave] = angolo(x + svolta(x, y) * e)
    // a field ten times smaller is as far as one ten times larger
    else if (SCALE.has(chiave)) c[chiave] = Math.exp(misto(Math.log(x), Math.log(y), e))
    else c[chiave] = misto(x, y, e)
  }
  return c
}

/** The two turns of a moment: the sky's, and the site's ground with its horizon. */
export interface Giri {
  cielo: Giro
  terra: Giro
}

/** The sky and the ground at `t`: over the dome the sky turns, on the sphere the ground does. */
export function giriDi(c: Camera, notte: Notte, t: number): Giri {
  const vero = notte.giro(t)
  const cielo = giroFra(vero, notte.fermo, c.sfera)
  return { cielo, terra: dopo(cielo, contrario(vero)) }
}

/** What the camera sees with, in the world's axes. */
export interface Occhio {
  posto: V3
  guarda: V3
  /** Height of the field, degrees. */
  campo: number
  /** Toward the camera along the ground: that half of the dome is left open. */
  davanti: V3
  /** How open it is, 0 closed. */
  aperta: number
}

/** The eye of a camera over a sky. */
export function occhioDi(c: Camera, { largo, alto, sposta }: Quadro): Occhio {
  const centro = misto(CUPOLA.centro, SFERA.centro, c.sfera) * (1 - c.dentro)
  // where the list leaves little room, a step back until the dome's width fits, and its directions
  const px = alto / 2 / Math.tan((CAMPO_FUORI * Math.PI) / 360)
  const stretta = px / Math.max(120, largo / 2 - sposta - ORLO) / CUPOLA.lontano
  const d = c.lontano * Math.max(1, stretta) * (1 - c.dentro)
  const fuori = daAltAz({ alt: c.daAlt, az: c.daAz }, d)
  const dentro = daAltAz({ alt: c.alt, az: c.az })
  return {
    posto: [fuori[0], fuori[1] + centro, fuori[2]],
    guarda: [dentro[0] * c.dentro, misto(centro, dentro[1], c.dentro), dentro[2] * c.dentro],
    campo: Math.exp(misto(Math.log(CAMPO_FUORI), Math.log(c.campo), c.dentro)),
    davanti: daAltAz({ alt: 0, az: c.daAz }),
    aperta: (1 - c.dentro) * (1 - c.sfera),
  }
}

/** The dot product: how much two directions go the same way. */
export const per = (a: V3, b: V3): number => a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
// the direction square to two others
const croce = (a: V3, b: V3): V3 => [
  a[1] * b[2] - a[2] * b[1],
  a[2] * b[0] - a[0] * b[2],
  a[0] * b[1] - a[1] * b[0],
]
// a direction one long
const uno = (a: V3): V3 => {
  const l = Math.hypot(...a)
  return [a[0] / l, a[1] / l, a[2] / l]
}

/** A sky as large as the page gives it; `sposta`: px the drawing moves left of the list. */
export interface Quadro {
  largo: number
  alto: number
  sposta: number
}

/** One moment of the view: the camera, the turns, its eye, the sky it fills. */
export interface Sguardo {
  camera: Camera
  giri: Giri
  occhio: Occhio
  quadro: Quadro
}

/** The view of a camera at `t`. */
export const sguardoDi = (camera: Camera, notte: Notte, t: number, quadro: Quadro): Sguardo => ({
  camera,
  giri: giriDi(camera, notte, t),
  occhio: occhioDi(camera, quadro),
  quadro,
})

/** From the world to the screen: px, and the px a radian takes there. Null: behind the eye. */
export type Proietta = (w: V3) => { x: number; y: number; k: number } | null

/** The projection three.js draws with, for the labels over the drawing. */
export function proiezione(o: Occhio, { largo, alto, sposta }: Quadro): Proietta {
  const f = uno([o.guarda[0] - o.posto[0], o.guarda[1] - o.posto[1], o.guarda[2] - o.posto[2]])
  const destra = uno(croce(f, [0, 1, 0]))
  const su = croce(destra, f)
  const px = alto / 2 / Math.tan((o.campo * Math.PI) / 360)
  return (w) => {
    const v: V3 = [w[0] - o.posto[0], w[1] - o.posto[1], w[2] - o.posto[2]]
    const z = per(v, f)
    if (z < 0.001) return null
    return {
      x: largo / 2 - sposta + (per(v, destra) / z) * px,
      y: alto / 2 - (per(v, su) / z) * px,
      k: px / Math.max(0.05, Math.hypot(...v)),
    }
  }
}

/** The stretch of sky in view: its middle, how wide it is, and the degrees of a px. */
export interface Inquadrato {
  ra: number
  dec: number
  gradiPerPx: number
  /** Degrees from the middle to the corner; 180: the whole sky, or nearly. */
  raggio: number
}

/** Degrees around a point that hold the whole sky. */
export const CIELO_INTERO = 180

/** What of the sky the camera sees, for asking its objects. */
export function inquadrato(c: Camera, giri: Giri, q: Quadro): Inquadrato {
  if (c.dentro < 0.5) {
    const px = q.alto / 2 / Math.tan((CAMPO_FUORI * Math.PI) / 360)
    return {
      ra: 0,
      dec: 0,
      raggio: CIELO_INTERO,
      gradiPerPx: ((c.lontano + 0.5) / px) * (180 / Math.PI),
    }
  }
  const gradiPerPx = c.campo / q.alto
  const { ra, dec } = postoDi(gira(contrario(giri.cielo), daAltAz({ alt: c.alt, az: c.az })))
  const raggio = (gradiPerPx * Math.hypot(q.largo, q.alto)) / 2
  return { ra, dec, gradiPerPx, raggio: raggio > 30 ? CIELO_INTERO : raggio }
}

/** A fixed place of the sky in the world's axes. */
export const nelMondo = (giri: Giri, ra: number, dec: number): V3 =>
  gira(giri.cielo, direzione(ra, dec))
