/**
 * The dome's geometry (carta.md, "La cupola"): places of the sky as directions, and tonight's turn
 * that brings them over the site. The world's axes are three.js's: x east, y up, z south.
 */
import type { NotteDelCielo } from "../api/cupola"

/** A direction or a place in the dome's axes. */
export type V3 = readonly [number, number, number]
/** A unit quaternion x, y, z, w, as three.js and the backend write it. */
export type Giro = readonly [number, number, number, number]
/** Altitude and azimuth in degrees, azimuth from north through east. */
export type AltAz = { alt: number; az: number }
/** An edge of the site: degrees of altitude, one per degree of azimuth; null: free sky there. */
export type Bordo = readonly (number | null)[] | null

/** Radians in a degree. */
export const RAD = Math.PI / 180

/** `x` kept between `a` and `b`. */
export const fra = (x: number, a: number, b: number): number => Math.max(a, Math.min(b, x))
/** From `a` to `b`, `k` from 0 to 1. */
export const misto = (a: number, b: number, k: number): number => a + (b - a) * k
/** An angle in 0-360. */
export const angolo = (a: number): number => ((a % 360) + 360) % 360
/** The short way from an angle to another, -180 to 180. */
export const svolta = (da: number, a: number): number => ((((a - da) % 360) + 540) % 360) - 180

/** A J2000 place as a direction: x to 0 h, y to 6 h, z to the north pole. */
export function direzione(ra: number, dec: number): V3 {
  const c = Math.cos(dec * RAD)
  return [c * Math.cos(ra * RAD), c * Math.sin(ra * RAD), Math.sin(dec * RAD)]
}

/** Right ascension and declination of a J2000 direction. */
export function postoDi([x, y, z]: V3): { ra: number; dec: number } {
  return { ra: angolo(Math.atan2(y, x) / RAD), dec: Math.asin(fra(z, -1, 1)) / RAD }
}

/** A place over the horizon as a direction of the dome, at distance `r`. */
export function daAltAz({ alt, az }: AltAz, r = 1): V3 {
  const c = r * Math.cos(alt * RAD)
  return [c * Math.sin(az * RAD), r * Math.sin(alt * RAD), -c * Math.cos(az * RAD)]
}

/** Altitude and azimuth of a direction of the dome. */
export function altAzDi([x, y, z]: V3): AltAz {
  return { alt: Math.asin(fra(y, -1, 1)) / RAD, az: angolo(Math.atan2(x, -z) / RAD) }
}

/** A vector turned by a quaternion. */
export function gira([x, y, z, w]: Giro, [a, b, c]: V3): V3 {
  const tx = 2 * (y * c - z * b)
  const ty = 2 * (z * a - x * c)
  const tz = 2 * (x * b - y * a)
  return [a + w * tx + y * tz - z * ty, b + w * ty + z * tx - x * tz, c + w * tz + x * ty - y * tx]
}

/** The turn the other way. */
export const contrario = ([x, y, z, w]: Giro): Giro => [-x, -y, -z, w]

/** `a` after `b`. */
export function dopo([ax, ay, az, aw]: Giro, [bx, by, bz, bw]: Giro): Giro {
  return [
    aw * bx + ax * bw + ay * bz - az * by,
    aw * by - ax * bz + ay * bw + az * bx,
    aw * bz + ax * by - ay * bx + az * bw,
    aw * bw - ax * bx - ay * by - az * bz,
  ]
}

/** From a turn to another at an even pace (slerp), the short way. */
export function giroFra(a: Giro, b: Giro, k: number): Giro {
  const vicini = a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3]
  const verso = vicini < 0 ? -1 : 1
  const quanto = Math.acos(fra(Math.abs(vicini), 0, 1))
  // two turns that are one: nothing to go through
  const s = Math.sin(quanto)
  const pa = s < 1e-9 ? 1 - k : Math.sin((1 - k) * quanto) / s
  const pb = (s < 1e-9 ? k : Math.sin(k * quanto) / s) * verso
  return [
    a[0] * pa + b[0] * pb,
    a[1] * pa + b[1] * pb,
    a[2] * pa + b[2] * pb,
    a[3] * pa + b[3] * pb,
  ]
}

/** The sphere's own stand, still through the night: the pole the site sees is up. */
const POLO_NORD: Giro = [-Math.SQRT1_2, 0, 0, Math.SQRT1_2]
// the same with the south pole up, for a southern site
const POLO_SUD: Giro = [Math.SQRT1_2, 0, 0, Math.SQRT1_2]

/** The edge's altitude at an azimuth, between its two degrees; null: free sky, or no edge. */
export function bordoA(bordo: Bordo, az: number): number | null {
  if (!bordo || bordo.length === 0) return null
  const a = angolo(az)
  const i = Math.floor(a)
  const prima = bordo[i % bordo.length] ?? null
  const poi = bordo[(i + 1) % bordo.length] ?? null
  return prima === null || poi === null ? null : misto(prima, poi, a - i)
}

/** How a place stands for who shoots: under the horizon, behind the site's edges, low, high. */
export type Giudizio = "sotto" | "coperto" | "basso" | "alto"

/** Tonight over the site: the sky at any instant of it. */
export interface Notte {
  /** First and last instant known, ms. */
  da: number
  a: number
  /** The turn that brings a J2000 direction over the site at `t`. */
  giro: (t: number) => Giro
  /** The sphere's stand: the pole over the site's horizon on top. */
  fermo: Giro
  /** The site is in the southern hemisphere: the Sun and the planets culminate to the north. */
  sud: boolean
  /** Where a fixed place stands at `t`. */
  altAz: (ra: number, dec: number, t: number) => AltAz
  /** A body's J2000 place at `t`; null: not among the night's bodies. */
  corpo: (key: string, t: number) => { ra: number; dec: number } | null
  /** A place judged against the horizon, the site's edges and the minimum altitude. */
  giudizio: (p: AltAz, minima: number) => Giudizio
  /** Inside the site's two edges and over the horizon. */
  libero: (p: AltAz) => boolean
}

/** The night as the backend wrote it, ready to be asked; null until it is written. */
export function notteDa(n: NotteDelCielo | undefined): Notte | null {
  const primo = n?.times[0]
  const ultimo = n?.times[n.times.length - 1]
  const inizio = n?.turns[0]
  if (!n || !primo || !ultimo || !inizio || n.turns.length < 2) return null
  const da = Date.parse(primo)
  const a = Date.parse(ultimo)
  const passi = n.turns.length - 1
  // the sample before `t` and how far to the next
  const dove = (t: number) => {
    const x = fra(((t - da) / (a - da)) * passi, 0, passi)
    const i = Math.min(passi - 1, Math.floor(x))
    return { i, k: x - i }
  }
  const giro = (t: number): Giro => {
    const { i, k } = dove(t)
    return giroFra(n.turns[i] ?? inizio, n.turns[i + 1] ?? inizio, k)
  }
  const corpi = new Map(n.bodies.map((b) => [b.key as string, b]))
  const libero = ({ alt, az }: AltAz) => {
    const alto = bordoA(n.to_deg, az)
    return alt >= Math.max(0, bordoA(n.from_deg, az) ?? 0) && (alto === null || alt <= alto)
  }
  const sud = gira(inizio, [0, 0, 1])[1] < 0
  return {
    da,
    a,
    giro,
    sud,
    fermo: sud ? POLO_SUD : POLO_NORD,
    libero,
    altAz: (ra, dec, t) => altAzDi(gira(giro(t), direzione(ra, dec))),
    corpo: (key, t) => {
      const b = corpi.get(key)
      const { i, k } = dove(t)
      const [r0, d0, r1, d1] = [b?.ra_deg[i], b?.dec_deg[i], b?.ra_deg[i + 1], b?.dec_deg[i + 1]]
      if (r0 === undefined || d0 === undefined || r1 === undefined || d1 === undefined) return null
      return { ra: angolo(r0 + svolta(r0, r1) * k), dec: misto(d0, d1, k) }
    },
    giudizio: (p, minima) => {
      if (p.alt < 0) return "sotto"
      if (!libero(p)) return "coperto"
      return p.alt < minima ? "basso" : "alto"
    },
  }
}
