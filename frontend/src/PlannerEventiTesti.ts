import type { Evento, PassaggioDiSatellite } from "./api/eventi"
import { ESITO, SEGNO } from "./componenti/esito"
import type { Esito } from "./componenti/Pillola"
import {
  type Chiave,
  decimali,
  giornoIso,
  giornoMeseAnno,
  gradi,
  numero,
  oraDelSito,
  t,
  unisci,
} from "./i18n"
import {
  capiVisti,
  chilometri,
  durataSulDisco,
  lunaIlluminata,
  momento,
  nomeDellaLuna,
  nomeDelSatellite,
  ombreSulDisco,
  oraAlSecondo,
  oraDelMassimo,
  rispettoAllaStriscia,
} from "./PlannerEventiDati"
import { angolo, nomeDelCorpo } from "./PlannerSolareDati"

/** A verdict on the event: its colour, its sign, its words. */
export interface Giudizio {
  esito: Esito
  segno: string
  testo: string
}
/** A label with its number, and a line under it. */
export interface Dato {
  l: string
  v: string
  s?: string
}

/** A verdict in favour, with its check mark. */
export const buona = (testo: string): Giudizio => ({ esito: "buona", segno: SEGNO[0], testo })
/** A verdict that asks for care. */
export const incerta = (testo: string): Giudizio => ({ esito: "incerta", segno: SEGNO[1], testo })

/** "Altezza della Luna", with the body's article. */
export function altezzaDi(e: Evento): string {
  if (e.body === "sun") return t("selection.add.SoleAltezza")
  if (e.body === "moon") return t("measure.name.moon_altitude")
  return t("events.altitude.planet", { corpo: nomeDelCorpo(e.body) })
}

/** How high the body is against the lowest altitude of the settings. */
function giudizioDellAltezza(e: Evento, minima: number): Giudizio {
  const min = gradi(minima)
  if (e.low) return incerta(t("solar.best.low.pill", { min }))
  // over it, but not at the instant shown: an eclipse at sunset
  if (e.altitude_deg < minima) return incerta(t("events.altitude.partly", { min }))
  return buona(t("events.altitude.over", { min }))
}

/** What to know first: in the strip or not, high enough or not. */
export function giudiziDellEvento(e: Evento, minima: number): Giudizio[] {
  const s = e.satellite
  const alto = giudizioDellAltezza(e, minima)
  if (!s) return [alto]
  const detto = rispettoAllaStriscia(s)
  const posto = s.inside ? buona(detto) : incerta(detto)
  return alto.esito === "buona" ? [posto] : [posto, alto]
}

/** The clouds of the hour, with the Meteo's sign. */
export function meteoDellEvento(e: Evento): Giudizio | null {
  if (!e.clouds) return null
  const esito = ESITO[e.clouds.level]
  const testo = t("events.clouds.pct", { n: numero(e.clouds.cloud_pct) })
  return { esito, segno: SEGNO[esito], testo }
}

/** Beside the date: at what hour and for how long, or from when to when. */
export function oraDetta(e: Evento): string {
  if (e.satellite)
    return unisci([
      t("unit.at", { ora: oraAlSecondo(e.at) }),
      e.satellite.duration_s !== null &&
        t("events.sub.lasts", { durata: durataSulDisco(e.satellite.duration_s) }),
    ])
  if (e.eclipse?.maximum_visible) return t("events.sub.maximum", { ora: oraDelMassimo(e) })
  if (e.occultation) return capiVisti(e)
  if (e.shadows.length > 0) return t("unit.span", ombreSulDisco(e))
  return t("unit.at", { ora: oraDelSito(e.at) })
}

// one of the instants of an event
type Momento = Evento["moments"][number]

/** A moment's words: whose shadow, which phase. */
function parolaDelMomento(e: Evento, m: Momento): string {
  const anello = e.eclipse?.kind === "annular" ? ".annular" : ""
  const piena = m.key === "full_begins" || m.key === "full_ends"
  const chiave = `events.moment.${m.key}${piena ? anello : ""}` as Chiave
  return t(chiave, m.moon ? { luna: nomeDellaLuna(m.moon) } : {})
}

// what the sky leaves to the Dettagli: the penumbra, and the moons beside their shadows
const MINORI: ReadonlySet<Momento["key"]> = new Set([
  "penumbra_begins",
  "penumbra_ends",
  "moon_enters",
  "moon_leaves",
])

/** The moments written over the sky: the main ones, with the body up. */
export function fasiDellEvento(e: Evento): Dato[] {
  const su = e.moments.filter((m) => m.altitude_deg >= 0)
  const principali = su.filter((m) => !MINORI.has(m.key))
  return (principali.length > 0 ? principali : su).map((m) => ({
    l: parolaDelMomento(e, m),
    v: e.satellite ? oraAlSecondo(m.at, true) : oraDelSito(m.at),
  }))
}

/** Every moment of an eclipse or a shadow, with its altitude. */
export function contattiDellEvento(e: Evento): (Dato & { alt: string })[] {
  if (!e.eclipse && e.shadows.length === 0) return []
  return e.moments.map((m) => {
    const su = m.altitude_deg >= 0
    return {
      l: parolaDelMomento(e, m),
      v: su ? oraDelSito(m.at) : t("solar.under"),
      alt: su ? gradi(m.altitude_deg) : "",
    }
  })
}

/** A satellite's numbers. */
function numeriDelPassaggio(e: Evento, s: PassaggioDiSatellite): Dato[] {
  return [
    {
      l:
        s.name === "iss"
          ? t("events.diameter.iss")
          : t("events.diameter", { corpo: nomeDelSatellite(s) }),
      v: angolo(s.size_arcsec),
      s: t(e.body === "sun" ? "events.satellite.disc.sun" : "events.satellite.disc.moon", {
        d: angolo(e.face.diameter_arcsec),
      }),
    },
    {
      l: t("events.satellite.range"),
      v: t("events.km", { n: numero(Math.round(s.range_km)) }),
    },
    { l: t("events.strip.width"), v: chilometri(s.strip_km) },
    {
      l: t("events.satellite.duration"),
      v: s.duration_s === null ? t("ui.word.dash") : durataSulDisco(s.duration_s),
      s: t("events.satellite.longest", { durata: durataSulDisco(s.longest_s) }),
    },
  ]
}

/** How wide a body looks. */
const diametro = (corpo: Evento["body"], arcsec: number): Dato => ({
  l:
    corpo === "moon"
      ? t("events.diameter.moon")
      : t("events.diameter", { corpo: nomeDelCorpo(corpo) }),
  v: angolo(arcsec),
})

/** An occultation's: when, and at which edge of the Moon. */
function numeriDellOccultazione(e: Evento, o: NonNullable<Evento["occultation"]>): Dato[] {
  const capo = (k: "vanishes" | "returns", chiaro: boolean): Dato => {
    const m = momento(e, k)
    return {
      l: t(k === "vanishes" ? "events.occultation.vanishes" : "events.occultation.returns"),
      v: m && m.altitude_deg >= 0 ? oraDelSito(m.at) : t("solar.under"),
      s: t(chiaro ? "events.limb.bright" : "events.limb.dark"),
    }
  }
  return [
    capo("vanishes", o.vanishes_lit),
    capo("returns", o.returns_lit),
    { ...diametro(o.planet, o.planet_arcsec), s: lunaIlluminata(e) },
  ]
}

/** An eclipse's: how much is covered, how high at the maximum. */
function numeriDellEclisse(e: Evento, x: NonNullable<Evento["eclipse"]>): Dato[] {
  const alto = momento(e, "maximum")
  return [
    {
      l: t(e.body === "sun" ? "events.magnitude.site" : "events.magnitude"),
      v: decimali(x.magnitude, 2),
      ...(x.kind === "penumbral" && { s: t("events.magnitude.penumbra") }),
    },
    {
      l: t("events.eclipse.altitude"),
      v: alto && x.maximum_visible ? gradi(alto.altitude_deg) : t("solar.under"),
    },
  ]
}

/** The numbers of the Dettagli, one list a type. */
export function numeriDellEvento(e: Evento): Dato[] {
  if (e.satellite) return numeriDelPassaggio(e, e.satellite)
  if (e.occultation) return numeriDellOccultazione(e, e.occultation)
  if (e.eclipse) return numeriDellEclisse(e, e.eclipse)
  const primo = diametro(e.body, e.face.diameter_arcsec)
  if (!e.meeting) return [primo]
  return [
    {
      l: t("events.meeting.apart"),
      v: t("events.degrees", { g: decimali(e.meeting.apart_deg, 1) }),
    },
    primo,
    diametro(e.meeting.other, e.meeting.other_arcsec),
  ]
}

/** The lines at the foot of the Dettagli: how old the orbit is, a maximum out of sight, who to
 *  thank. */
export function noteDellEvento(e: Evento, credito: string | null): string[] {
  const s = e.satellite
  const x = e.eclipse
  const note = [
    s && t("events.orbits.of", { giorno: giornoMeseAnno(giornoIso(s.orbit_at)) }),
    x && !x.maximum_visible && t("events.eclipse.under", { ora: oraDelSito(e.at) }),
    x?.credit,
    credito && t("events.picture", { chi: credito }),
  ]
  return note.filter((n) => typeof n === "string")
}
