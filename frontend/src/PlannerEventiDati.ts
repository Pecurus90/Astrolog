import type { EventiDelCielo, Evento, PassaggioDiSatellite } from "./api/eventi"
import {
  type Chiave,
  alPiu,
  decimali,
  giornoIso,
  giornoMeseAnno,
  gradi,
  numero,
  oraDelSito,
  t,
  unisci,
  unite,
} from "./i18n"
import { nomeDelCorpo } from "./PlannerSolareDati"
import { GIORNO_MS } from "./tempo"

/** The type chosen in the list; `all` leaves out what comes too often (`everyday`). */
export type TipoScelto = Evento["type"] | "all"
/** The types in the list's menu, in the tavola's order. */
export const TIPI: readonly TipoScelto[] = [
  "all",
  "satellite",
  "eclipse",
  "occultation",
  "meeting",
  "shadow",
]
/** [T] PlannerEventi2 `periodo`: how many days ahead the list looks. */
export const PERIODI = [30, 90, 365, 1100] as const

// satellites' own names, the same in every language
const SATELLITI = { iss: "ISS", tiangong: "Tiangong", hubble: "Hubble" } as const

/** A satellite's name. */
export const nomeDelSatellite = (s: PassaggioDiSatellite): string => SATELLITI[s.name]

/** The name of one of Jupiter's moons. */
export const nomeDellaLuna = (m: Evento["shadows"][number]["moon"]): string => t(`events.moon.${m}`)

/** What the event is, in a line: "ISS sul Sole", "Luna e Giove a 2,1°". */ // glifo-ok: a degree
export function titoloDellEvento(e: Evento): string {
  if (e.satellite)
    return t(e.body === "sun" ? "events.title.satellite.sun" : "events.title.satellite.moon", {
      nome: nomeDelSatellite(e.satellite),
    })
  if (e.eclipse) return t(`events.title.eclipse.${e.body}.${e.eclipse.kind}` as Chiave)
  if (e.occultation)
    return t("events.title.occultation", { corpo: nomeDelCorpo(e.occultation.planet) })
  if (e.meeting)
    return t("events.title.meeting", {
      a: nomeDelCorpo(e.body),
      b: nomeDelCorpo(e.meeting.other),
      g: decimali(e.meeting.apart_deg, 1),
    })
  return t(e.shadows.length > 1 ? "events.title.shadows" : "events.title.shadow", {
    luna: unite(e.shadows.map((s) => nomeDellaLuna(s.moon))),
  })
}

/** An hour with its seconds, and tenths where a disc is crossed in one: "03:41:11,6". */
export function oraAlSecondo(at: string, decimi = false): string {
  if (!decimi) return at.slice(11, 19)
  return `${oraDelSito(at)}:${decimali(Number(at.slice(17, 21)), 1).padStart(4, "0")}`
}

/** The hour the event is counted to: to the second for a satellite. */
export const oraDellEvento = (e: Evento): string =>
  e.satellite ? oraAlSecondo(e.at) : oraDelSito(e.at)

/** Kilometres with a decimal. */
export const chilometri = (km: number): string => t("events.km", { n: alPiu(km, 1) })

/** Where the site is from the strip: in it, on its edge, or how far out. */
export function rispettoAllaStriscia(s: PassaggioDiSatellite): string {
  if (s.inside) return t("events.strip.in")
  // rounded to the decimal it is written with: never "0 km out"
  return Math.round(s.outside_km * 10) === 0
    ? t("events.strip.edge")
    : t("events.strip.out", { d: chilometri(s.outside_km) })
}

/** How long the disc is crossed for. */
export const durataSulDisco = (s: number): string => t("solar.unit.seconds", { s: decimali(s, 1) })

/** One of the event's moments; undefined where it has none. */
export const momento = (e: Evento, k: Evento["moments"][number]["key"]) =>
  e.moments.find((m) => m.key === k)

/** When the planet vanishes and returns, each only with the Moon up. */
export function capiVisti(e: Evento): string {
  const capo = (k: "vanishes" | "returns") => {
    const m = momento(e, k)
    return m && m.altitude_deg >= 0 && t(`events.sub.${k}`, { ora: oraDelSito(m.at) })
  }
  return unisci([capo("vanishes"), capo("returns")])
}

/** From when to when every shadow of the event is on Jupiter. */
export function ombreSulDisco(e: Evento): { da: string; a: string } {
  // the moments come in time order: the last to enter, the first to leave
  const entra = e.moments.filter((m) => m.key === "shadow_enters").at(-1)
  return {
    da: oraDelSito(entra?.at ?? e.starts_at),
    a: oraDelSito(momento(e, "shadow_leaves")?.at ?? e.ends_at),
  }
}

/** The hour of an eclipse's maximum. */
export const oraDelMassimo = (e: Evento): string => oraDelSito(momento(e, "maximum")?.at ?? e.at)

/** How much of the Moon is lit. */
export const lunaIlluminata = (e: Evento): string =>
  t("events.sub.lit", { n: numero(Math.round(e.face.lit_pct)) })

/** Under the event's title in the list. */
export function sottoDellEvento(e: Evento): string {
  if (e.satellite)
    return e.satellite.duration_s === null
      ? rispettoAllaStriscia(e.satellite)
      : t("events.sub.lasts", { durata: durataSulDisco(e.satellite.duration_s) })
  if (e.eclipse)
    return unisci([
      t("events.sub.magnitude", { n: decimali(e.eclipse.magnitude, 2) }),
      e.eclipse.maximum_visible && t("events.sub.maximum", { ora: oraDelMassimo(e) }),
    ])
  if (e.occultation) return capiVisti(e)
  if (e.meeting)
    return unisci([
      e.body === "moon" && lunaIlluminata(e),
      e.low && t("events.sub.low", { alt: gradi(e.altitude_deg) }),
    ])
  return t("unit.span", ombreSulDisco(e))
}

// how long an event stays in the list once it went by. [P docs/domini/eventi.md]
const PASSATI_MS = 7 * GIORNO_MS

/** Whether the event belongs to the list as chosen. */
const neFaParte = (e: Evento, tipo: TipoScelto, fine: number): boolean =>
  (tipo === "all" ? !e.everyday : e.type === tipo) && Date.parse(e.at) <= fine

/** The list as chosen: what comes, the nearest first, and what went by, the latest first. */
export function elencoDegliEventi(
  eventi: readonly Evento[],
  tipo: TipoScelto,
  giorni: number,
  adesso: number,
): { futuri: Evento[]; passati: Evento[] } {
  const scelti = eventi.filter((e) => neFaParte(e, tipo, adesso + giorni * GIORNO_MS))
  return {
    futuri: scelti.filter((e) => Date.parse(e.at) >= adesso),
    passati: scelti
      .filter((e) => Date.parse(e.at) < adesso && Date.parse(e.at) >= adesso - PASSATI_MS)
      .reverse(),
  }
}

/** What happens between two instants, without what comes too often; begun before, it counts. */
export const eventiFra = (eventi: readonly Evento[], da: string, a: string): Evento[] =>
  eventi.filter(
    (e) =>
      !e.everyday &&
      Date.parse(e.ends_at) >= Date.parse(da) &&
      Date.parse(e.starts_at) <= Date.parse(a),
  )

/** How far a type is looked for. */
function fineDellaRicerca(dati: EventiDelCielo, tipo: TipoScelto): string | null {
  if (tipo === "satellite") return dati.satellites_until
  return tipo === "shadow" ? dati.shadows_until : dati.until
}

/** The day a type is looked for up to, when it comes before the period's end; else null. */
export function cercatiFinoA(
  dati: EventiDelCielo,
  tipo: TipoScelto,
  giorni: number,
  adesso: number,
): string | null {
  const fino = fineDellaRicerca(dati, tipo)
  if (!fino || Date.parse(fino) >= adesso + giorni * GIORNO_MS) return null
  return giornoMeseAnno(giornoIso(fino))
}

/** The orbits did not come at the last round: what the list says of it; null: they did. */
export function orbiteMancanti({ orbits }: EventiDelCielo): Chiave | null {
  if (orbits.status === null || orbits.status === "ok") return null
  return orbits.kept ? "events.orbits.old" : "events.orbits.none"
}

/** Why the list has nothing. */
export function perchEVuoto(
  dati: EventiDelCielo,
  tipo: TipoScelto,
  giorni: number,
  adesso: number,
): string {
  const sito = dati.site ?? ""
  const fino = cercatiFinoA(dati, tipo, giorni, adesso)
  if (tipo === "satellite" && !dati.orbits.kept) return t("events.orbits.none")
  if (fino) return t("events.none.until", { sito, giorno: fino })
  return t(tipo === "all" ? "events.none" : "events.none.type", { sito, n: numero(giorni) })
}
