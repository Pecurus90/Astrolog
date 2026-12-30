import type { WeatherOut as Meteo } from "./api/tipi"
import { type Chiave, t } from "./i18n"

/**
 * A night for the deep sky or a day for the Sun: the Weather draws both with the same pieces, and
 * only their words change.
 */

// One forecast night of the Weather page: verdict, measures, hours, events, setups.
export type Notte = Meteo["nights"][number]
// One forecast day for the Sun: verdict, good hours, best seeing, measures, hours.
export type Giorno = Meteo["days"][number]
// What the page's pieces draw: a night or a day.
export type Periodo = Notte | Giorno

/** Whether it is a day for the Sun. */
export const eGiorno = (p: Periodo): p is Giorno => "good_hours" in p

/** The date it goes by. */
export const dataDi = (p: Periodo): string => (eGiorno(p) ? p.day : p.night)

// the base of a `.day` key, when it is a key too
type DiGiorno<K> = K extends `${infer Base}.day` ? (Base extends Chiave ? Base : never) : never
/** A key of the night with its sibling for the day (`it-giorni.ts`, `.day`). */
export type Doppia = DiGiorno<Chiave>

/** A text said of a night, or its sibling said of a day; without either, the night's. */
export const dice = (
  p: Periodo | undefined,
  chiave: Doppia,
  valori?: Record<string, string | number>,
): string => t(p && eGiorno(p) ? (`${chiave}.day` as Chiave) : chiave, valori)
