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

/** The bands' key under a night chart: day with the sunset, each twilight the night has, the
 *  dark with its `buio` words, the sunrise; without dark the deepest twilight says so (boards v139
 *  `bandKey`, Dashboard and Weather, `senzaBuio`). */
export function chiaveDelleFasce(
  fasce: readonly Fascia[],
  buio: string,
): { n: string; o: number }[] {
  const tramonto = fasce[0]?.kind === "day" ? fasce[0].ends_at : null
  const ultima = fasce[fasce.length - 1]
  const alba = ultima?.kind === "day" ? ultima.starts_at : null
  const tipi = new Set<string>(fasce.map((f) => f.kind))
  const mezzo = [
    { k: "civil", n: t("dashboard.band.civil"), o: 1 },
    { k: "nautical", n: t("dashboard.band.nautical"), o: 2 },
    { k: "astronomical", n: t("dashboard.band.astronomical"), o: 3 },
    { k: "dark", n: buio, o: 4 },
  ]
  const giorno = tramonto
    ? t("dashboard.band.day.sunset", { ora: oraDelSito(tramonto) })
    : t("dashboard.band.day")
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

/** Every edge between two bands, strong where the dark begins or ends. */
export function confiniDi(fasce: readonly Fascia[], x: (iso: string) => number): Confine[] {
  return fasce.slice(1).map((b, k) => ({
    x: x(b.starts_at),
    l: oraDelSito(b.starts_at),
    forte: b.kind === "dark" || fasce[k]?.kind === "dark",
  }))
}
