import type { CSSProperties } from "react"

import type { components } from "./api/schema"
import { oraDelSito, t } from "./i18n"

/**
 * The sky's background shared by the Dashboard's and the Weather's charts (boards v79 and v82):
 * the Sun's bands, their key and their edges. Only placed: the bands arrive written by the
 * backend. The phone's pieces are in `CieloFasceTelefono`.
 */

/** A stretch of night with one sky (day, twilights, dark), from `/tonight` or the forecast. */
export type Fascia = components["schemas"]["SkyBandOut"]
/** An edge between two bands: its x on the chart, its time, strong at the dark's ends. */
export type Confine = { x: number; l: string; forte: boolean }

/** The band's step of darkness, as the sheet's `--banda-N`. */
export const LIVELLO = { day: 0, civil: 1, nautical: 2, astronomical: 3, dark: 4 } as const

/** The bands as the night chart's background stretches (`FondoDelGrafico`): from, to, darkness. */
export function bandeDi(
  fasce: readonly Fascia[],
  x: (iso: string) => number,
): { x0: number; x1: number; livello: number }[] {
  return fasce.map((b) => ({ x0: x(b.starts_at), x1: x(b.ends_at), livello: LIVELLO[b.kind] }))
}

/** The sunset and the sunrise, edges of the day's bands; null when the night has none. */
export function tramontoEAlba(fasce: readonly Fascia[]): {
  tramonto: string | null
  alba: string | null
} {
  const prima = fasce[0]
  const ultima = fasce[fasce.length - 1]
  return {
    tramonto: prima?.kind === "day" ? prima.ends_at : null,
    alba: ultima?.kind === "day" ? ultima.starts_at : null,
  }
}

/** The bands' key under a night chart: day with the sunset, each twilight the night has, the
 *  dark with its `buio` words, the sunrise; without dark the deepest twilight says so (boards v139
 *  `bandKey`, Dashboard and Weather, `senzaBuio`). */
export function chiaveDelleFasce(
  fasce: readonly Fascia[],
  buio: string,
): { n: string; o: number }[] {
  const { tramonto, alba } = tramontoEAlba(fasce)
  const tipi = new Set<string>(fasce.map((f) => f.kind))
  const mezzo = [
    { k: "civil", n: t("dashboard.band.civil"), o: 1 },
    { k: "nautical", n: t("dashboard.band.nautical"), o: 2 },
    { k: "astronomical", n: t("dashboard.band.astronomical"), o: 3 },
    { k: "dark", n: buio, o: 4 },
  ]
  const giorno = tramonto
    ? t("dashboard.band.day.sunset", { ora: oraDelSito(tramonto) })
    : t("ui.word.day")
  const presenti = mezzo.filter((m) => tipi.has(m.k))
  const scura = tipi.has("dark") ? null : presenti[presenti.length - 1]
  return [
    { n: giorno, o: 0 },
    ...presenti.map(({ n, o }) => ({
      n: o === scura?.o ? t("dashboard.band.neverDark", { fascia: n }) : n,
      o,
    })),
    ...(alba ? [{ n: t("dashboard.band.sunrise", { ora: oraDelSito(alba) }), o: 0 }] : []),
  ]
}

/** Every edge between two bands, strong where the dark begins or ends; for the Sun, the day. */
export function confiniDi(
  fasce: readonly Fascia[],
  x: (iso: string) => number,
  forte: "dark" | "day" = "dark",
): Confine[] {
  return fasce.slice(1).map((b, k) => ({
    x: x(b.starts_at),
    l: oraDelSito(b.starts_at),
    forte: b.kind === forte || fasce[k]?.kind === forte,
  }))
}

/** An hour written under a chart: its two digits and its place, in percent. */
export type Tacco = { h: string; x: number }

/** Every `ogni` whole hours, read in the site's zone from the curve's steps. */
export function tacchiDi(passi: { at: string }[], x: (iso: string) => number, ogni = 2): Tacco[] {
  return passi
    .filter((p) => {
      const o = oraDelSito(p.at)
      return o.endsWith(":00") && Number(o.slice(0, 2)) % ogni === 0
    })
    .map((p) => ({ h: oraDelSito(p.at).slice(0, 2), x: x(p.at) / 10 }))
}

/** The hours under a chart, each at its own place. */
export function ScalaDelleOre({ tacchi }: { tacchi: Tacco[] }) {
  return (
    <span className="al-dash__scala al-flessibile">
      {tacchi.map((h) => (
        <span
          key={h.x}
          className="al-dash__scala-voce"
          style={{ "--scala-x": `${h.x}%` } as CSSProperties}
        >
          {h.h}
        </span>
      ))}
    </span>
  )
}
