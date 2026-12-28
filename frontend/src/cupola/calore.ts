/** The heat of my hours over the sky (tavola v139 `cupola.js`, `dipingiCalore`): from violet to light
 *  yellow, by the share of the most shot object. */
import type { OggettoRipreso } from "../api/cupola"
import { direzione, fra, misto, RAD } from "./conti"

// red, green, blue, 0 to 255
type Colore = readonly [number, number, number]

// [T] cupola.js `CALORE`: share, red, green, blue
const SCALA: readonly (readonly [number, Colore])[] = [
  [0, [58, 36, 128]],
  [0.3, [140, 47, 132]],
  [0.58, [226, 82, 74]],
  [0.8, [255, 169, 74]],
  [1, [255, 241, 194]],
]

/** The colour of a share, 0 to 1. */
export function calore(quota: number): Colore {
  const k = fra(quota, 0, 1)
  const i = Math.max(
    1,
    SCALA.findIndex(([q]) => q >= k),
  )
  const [da, a] = SCALA[i - 1] ?? [0, [0, 0, 0]]
  const [fino, b] = SCALA[i] ?? [1, [0, 0, 0]]
  const f = (k - da) / (fino - da)
  return [0, 1, 2].map((j) => Math.round(misto(a[j] ?? 0, b[j] ?? 0, f))) as unknown as Colore
}

/** The same as a CSS colour. */
export const caloreCss = (quota: number): string => `rgb(${calore(quota).join(",")})`

/** The scale as a gradient, for the legend. */
export const SFUMATURA = `linear-gradient(90deg,${[0.05, 0.3, 0.55, 0.8, 1].map(caloreCss).join(",")})`

/** The whole sky painted by my hours: RGBA, right ascension from left, declination from the south. */
export function mappaDelCalore(
  riprese: readonly OggettoRipreso[],
  largo: number,
  alto: number,
): Uint8Array<ArrayBuffer> {
  const somma = new Float32Array(largo * alto)
  const macchie = riprese
    .filter((r) => r.integration_s > 0)
    .map((r) => {
      // [T] cupola.js: a stain of 4.5 to 9 degrees, by the object's size
      const s = fra(((r.size_major_arcmin ?? 10) / 60) * 1.2 + 4, 4.5, 9) * RAD
      return { v: direzione(r.ra_deg, r.dec_deg), s, ore: r.integration_s, fine: Math.cos(s * 3.2) }
    })
  for (let j = 0; j < alto; j++)
    for (let i = 0; i < largo; i++) {
      const p = direzione(((i + 0.5) / largo) * 360, ((j + 0.5) / alto) * 180 - 90)
      let q = 0
      for (const m of macchie) {
        const c = p[0] * m.v[0] + p[1] * m.v[1] + p[2] * m.v[2]
        if (c > m.fine) q += m.ore * Math.exp(-(Math.acos(Math.min(1, c)) ** 2) / (2 * m.s * m.s))
      }
      somma[j * largo + i] = q
    }
  const massimo = somma.reduce((a, b) => Math.max(a, b), 0)
  const dati = new Uint8Array(largo * alto * 4)
  somma.forEach((q, i) => {
    const k = massimo > 0 ? (q / massimo) ** 0.62 : 0
    const sale = fra((k - 0.04) / 0.46, 0, 1)
    dati.set([...calore(k), 255 * sale * sale * (3 - 2 * sale) * misto(0.55, 1, k)], i * 4)
  })
  return dati
}
