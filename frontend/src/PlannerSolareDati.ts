import type {
  CampoDelCorpo,
  Corpo,
  CorpoDalSito,
  DatiDelCorpo,
  Faccia,
  FiltroPlanetario,
  ZonaDelMosaico,
} from "./api/solare"
import type { VistaDelGlobo } from "./PlannerSolareGlobo"
import {
  type Chiave,
  decimali,
  giornoENumero,
  giornoIso,
  giornoMeseAnno,
  gradi,
  minutiOOre,
  numero,
  oraDelSito,
  t,
} from "./i18n"
import { TETTO } from "./sito"
import { GIORNO_MS, ORA_MS, dataLi } from "./tempo"

// [T] the hours that part the night from the day, and the day from the evening
const ALBA_H = 8
// from here on it is the evening
const SERA_H = 18

// Half a turn, degrees.
const MEZZO_GIRO = TETTO.lon

// [T] PlannerSolare2 `ORD`: the bodies to choose, the two wide ones first
export const CORPI: readonly Corpo[] = [
  "moon",
  "sun",
  "mercury",
  "venus",
  "mars",
  "jupiter",
  "saturn",
  "uranus",
  "neptune",
]

/** Shot also in daylight: the notice of how near the Sun they are is theirs. */
export const INTERNI: ReadonlySet<Corpo> = new Set(["mercury", "venus"])
// a cloud fades toward the limb, a ground does not
const NUBI: ReadonlySet<Corpo> = new Set(["venus", "jupiter", "saturn", "uranus", "neptune"])
/** Where the page of a body starts: null, now; by day a body of the night from when it can be
 *  shot tonight, or its best hour's stretch would be cut. */
export function partenza(corpo: Corpo, dati: DatiDelCorpo | undefined): string | null {
  const diGiorno = corpo === "sun" || INTERNI.has(corpo)
  return !diGiorno && dati?.here?.daylight ? (dati.here.best?.starts_at ?? null) : null
}

/** The bodies that take a mosaic and say the kilometres of a pixel. */
export const LARGHI: ReadonlySet<Corpo> = new Set(["moon", "sun"])

// the sheet's colour of each body, for the ones without a map
const TINTA: Partial<Record<Corpo, string>> = {
  mercury: "--corpo-mercurio",
  venus: "--corpo-venere",
  mars: "--corpo-marte",
  jupiter: "--corpo-giove",
  saturn: "--corpo-saturno",
  uranus: "--corpo-urano",
  neptune: "--corpo-nettuno",
}

/** The sheet's colour of a body, for a style. */
export const tintaDelCorpo = (c: Corpo): string => `var(${TINTA[c] ?? "--cielo-disco"})`

/** "body:mars", as the dome and the search name a body among the objects. */
export const chiaveDelCorpo = (c: Corpo): string => `body:${c}`

/** The body of such a key; null for an object of the catalogue. */
export function corpoDellaChiave(chiave: string | null): Corpo | null {
  return CORPI.find((c) => chiaveDelCorpo(c) === chiave) ?? null
}

/** A body's name. */
export function nomeDelCorpo(c: Corpo): string {
  if (c === "moon") return t("ui.word.moon")
  if (c === "sun") return t("ui.word.sun")
  return t(`research.planet.${c}` as Chiave)
}

/** The filter's name on a body: on the Sun none is white light, elsewhere nothing to say. */
export function filtroDelCorpo(c: Corpo, f: FiltroPlanetario): string | null {
  if (f !== "none") return t(`solar.filter.${f}`)
  return c === "sun" ? t("solar.sun.white") : null
}

/** A mosaic by how many panels it takes. */
export const mosaicoDi = (n: number): string =>
  n === 1 ? t("ui.word.mosaicPanels.one") : t("ui.mosaic.panels", { n: numero(n) })

/** The bodies whose name begins as what is written, from three letters. */
export function corpiPerNome(q: string): Corpo[] {
  const scritto = q.trim().toLocaleLowerCase()
  if (scritto.length < 3) return []
  return CORPI.filter((c) => nomeDelCorpo(c).toLocaleLowerCase().startsWith(scritto))
}

/** Arcminutes from a minute up, else arcseconds. */
export function angolo(secondi: number): string {
  return secondi >= 60
    ? t("solar.unit.arcmin", { n: decimali(secondi / 60, 1) })
    : t("solar.unit.arcsec", { n: decimali(secondi, 1) })
}

/** Under the body's name: phase and side of the Sun, or distance. */
export function sottoDelCorpo(c: Corpo, f: Faccia): string {
  if (c === "sun") return ""
  if (c === "moon")
    return t(f.elongation_deg > 0 ? "solar.moon.waxing" : "solar.moon.waning", {
      p: numero(Math.round(f.lit_pct)),
    })
  if (INTERNI.has(c))
    return t(f.elongation_deg > 0 ? "solar.inner.evening" : "solar.inner.morning", {
      p: numero(Math.round(f.lit_pct)),
      g: gradi(Math.abs(f.elongation_deg)),
    })
  return t("solar.distance", { d: decimali(f.distance_au, 2) })
}

/** The altitude now, or that it is not up. */
export const altezzaScritta = (g: number): string => (g >= 0 ? gradi(g) : t("solar.under"))

/** An instant moved by milliseconds, as the API takes it. */
export const spostato = (at: string, ms: number): string =>
  new Date(Date.parse(at) + ms).toISOString()

/** The instant's day and hour at the site, in words. */
export function quando(at: string): { giorno: string; ora: string } {
  const iso = giornoIso(at)
  return {
    giorno: `${giornoENumero(iso).replace(/ \d+$/u, "")} ${giornoMeseAnno(iso)}`,
    ora: t("unit.at", { ora: oraDelSito(at) }),
  }
}

/** The date a night or a day at the site belongs to: before eight it is still the night before. */
const nottata = (ms: number, at: string): string => dataLi(ms - ALBA_H * ORA_MS, at)

/** Now, this evening, tonight, today or tomorrow, seen from the clock; further, the date. */
export function giornoDetto(at: string, adesso: number): string {
  const ms = Date.parse(at)
  if (Math.abs(ms - adesso) < ORA_MS / 6) return t("solar.when.now")
  const h = Number(oraDelSito(at).slice(0, 2))
  if (h < ALBA_H)
    return nottata(ms, at) === nottata(adesso, at)
      ? t("solar.when.tonight")
      : giornoENumero(giornoIso(at), true)
  if (giornoIso(at) === dataLi(adesso, at))
    return t(h >= SERA_H ? "solar.when.evening" : "solar.when.today")
  const domani = dataLi(adesso + GIORNO_MS, at)
  return giornoIso(at) === domani ? t("solar.when.tomorrow") : giornoENumero(giornoIso(at), true)
}

/** When the best moment is, how high, and the stretch around it; or how high it gets. */
export function fraseDelMomento(q: CorpoDalSito, dati: DatiDelCorpo, adesso: number): string {
  const minima = gradi(dati.min_altitude_deg)
  if (q.best?.low)
    return t("solar.best.lowSun", {
      quando: giornoDetto(q.best.moment.at, adesso),
      alt: gradi(q.best.moment.altitude_deg),
      da: oraDelSito(q.best.starts_at),
      a: oraDelSito(q.best.ends_at),
    })
  if (!q.best)
    return q.highest
      ? t("solar.best.low", {
          min: minima,
          alt: gradi(q.highest.altitude_deg),
          quando: giornoDetto(q.highest.at, adesso),
          ora: oraDelSito(q.highest.at),
        })
      : t("solar.best.never")
  return t("solar.best.phrase", {
    quando: giornoDetto(q.best.moment.at, adesso),
    alt: gradi(q.best.moment.altitude_deg),
    da: oraDelSito(q.best.starts_at),
    a: oraDelSito(q.best.ends_at),
    durata: minutiOOre(q.best.minutes * 60),
    min: minima,
  })
}

/** Under a day's hour: the altitude, or why there is no hour and how high it gets. */
export function sottoIlGiorno(g: CorpoDalSito["days"][number], passata: boolean): string {
  if (g.best) return gradi(g.best.altitude_deg)
  if (passata) return t("solar.days.over")
  return g.highest
    ? t("solar.days.low", { alt: gradi(g.highest.altitude_deg) })
    : t("solar.days.never")
}

/** An angle of the whole turn as degrees either side of zero. */
export const conSegno = (g: number): number => (g > MEZZO_GIRO ? g - 2 * MEZZO_GIRO : g)

/** [T] PlannerSolare2 `grande`: a field so many times the planet starts close to it. */
export const CAMPO_ENORME = 12
// how much of the sky's side the body takes at the start, close to it or with the field around
const VICINO = 4.5
// the same with the field around it: how much air is left
const ATTORNO = 1.08

/** The field's rectangle around its middle, arcsec: how far it reaches. */
function estremi(campo: CampoDelCorpo): { largo: number; alto: number } {
  const xs = campo.field.map(([x]) => Math.abs(x))
  const ys = campo.field.map(([, y]) => Math.abs(y))
  return { largo: 2 * Math.max(...xs), alto: 2 * Math.max(...ys) }
}

/** Pixels per arcsec before the zoom, and how many times the field is the planet when it starts
 *  out of sight. */
export function scalaDiPartenza(
  corpo: Corpo,
  f: Faccia,
  campo: CampoDelCorpo | null,
  box: { w: number; h: number },
  anelli: number,
): { k: number; volte: number | null } {
  const corpoLargo = f.diameter_arcsec * (corpo === "saturn" ? anelli : 1)
  const lato = Math.min(box.w, box.h)
  if (!campo) return { k: lato / (corpoLargo * ATTORNO), volte: null }
  const corto = Math.min(campo.width_arcsec, campo.height_arcsec)
  if (!LARGHI.has(corpo) && corto > corpoLargo * CAMPO_ENORME)
    return { k: lato / (corpoLargo * VICINO), volte: Math.round(corto / corpoLargo) }
  const c = estremi(campo)
  const largo = Math.max(c.largo, corpoLargo)
  const alto = Math.max(c.alto, corpoLargo)
  return { k: Math.min(box.w / (largo * ATTORNO), box.h / (alto * ATTORNO)), volte: null }
}

/** The sheet's colour as three numbers 0-1. */
function coloreDelCorpo(c: Corpo): [number, number, number] {
  const scritto = getComputedStyle(document.documentElement)
    .getPropertyValue(TINTA[c] ?? "--cielo-disco")
    .trim()
  const n = /^#[0-9a-f]{6}$/iu.test(scritto) ? parseInt(scritto.slice(1), 16) : 0x9a948c
  return [(n >> 16) / 255, ((n >> 8) & 255) / 255, (n & 255) / 255]
}

/** The face as the globe draws it, at its place. */
export function vistaDelGlobo(
  corpo: Corpo,
  f: Faccia,
  posto: { cx: number; cy: number; r: number },
  anelli: readonly [number, number] | null,
): VistaDelGlobo {
  return {
    ...posto,
    asse: f.axis_deg,
    latitudine: f.latitude_deg,
    longitudine: f.map_east_deg,
    schiacciamento: f.flattening,
    luce: f.lit_pct / 100,
    lembo: f.bright_limb_deg,
    colore: coloreDelCorpo(corpo),
    nubi: NUBI.has(corpo),
    anelli: corpo === "saturn" ? anelli : null,
  }
}

/** The terminator on a disc of radius `r` around the origin, with the bright limb up; the turn
 *  that puts it at its place, degrees clockwise. */
export function terminatore(f: Faccia, r: number): { d: string; giro: number } {
  const verso = (2 * f.lit_pct) / 100 - 1
  const mezzo = Math.max(0.01, Math.abs(verso) * r)
  // past half the shadow's edge bows away from the bright limb
  const curva = verso > 0 ? 0 : 1
  return { d: `M${-r} 0A${r} ${mezzo} 0 0 ${curva} ${r} 0`, giro: -f.bright_limb_deg }
}

/** A place on the plane of the disc: arcsec from its middle, West and South. */
export interface Punto {
  x: number
  y: number
}
/** Where the sky is looked from: zoom over the start, and the body moved from the middle, px. */
export interface Sguardo {
  zoom: number
  pan: Punto
  /** What is kept under the sensor, in place of `pan`: its name and its place on the disc. */
  mira: (Punto & { nome: string }) | null
}
/** The start: the whole body in the middle. */
export const SGUARDO: Sguardo = { zoom: 1, pan: { x: 0, y: 0 }, mira: null }

// [T] PlannerSolare2 `zoomIn`: closest look, on the Moon and on the others
const ZOOM = { luna: 12, altri: 6, minimo: 0.01 }

/** How far one may zoom on this body. */
export const zoomEntro = (corpo: Corpo, z: number): number =>
  Math.min(corpo === "moon" ? ZOOM.luna : ZOOM.altri, Math.max(ZOOM.minimo, z))

// how much of the sky's side the sensor takes once something is brought under it
const CAMPO_IN_VISTA = 0.45

/** The zoom that shows the sensor well on a wide disc; without a setup, close enough to a crater. */
export function zoomSulCampo(corpo: Corpo, disco: number, campo: CampoDelCorpo | null): number {
  if (!campo) return zoomEntro(corpo, 4)
  const lungo = Math.max(campo.width_arcsec, campo.height_arcsec)
  return zoomEntro(corpo, Math.max(1, (CAMPO_IN_VISTA * ATTORNO * disco) / lungo))
}

/** A zone from corner to corner, no further from the middle than the disc is wide, `largo`: the
 *  backend refuses one that leaves the body. */
export function zonaFra(a: Punto, b: Punto, largo: number): ZonaDelMosaico {
  const entro = (v: number) => Math.min(largo, Math.max(-largo, v))
  return { x0: entro(a.x), y0: entro(a.y), x1: entro(b.x), y1: entro(b.y) }
}

/** A zone as an SVG rectangle, whichever corner it was started from. */
export const rettangolo = (z: ZonaDelMosaico, k: number) => ({
  x: Math.min(z.x0, z.x1) * k,
  y: Math.min(z.y0, z.y1) * k,
  width: Math.abs(z.x1 - z.x0) * k,
  height: Math.abs(z.y1 - z.y0) * k,
})

/** The highest point of the sensor on the plane: its label goes over it. */
export const cimaDelCampo = (punti: readonly (readonly [number, number])[]): number =>
  Math.min(...punti.map(([, y]) => y))

/** Points of the plane as an SVG polygon, from the middle of the disc. */
export const poligono = (punti: readonly (readonly [number, number])[], k: number): string =>
  punti.map(([x, y]) => `${(x * k).toFixed(1)},${(y * k).toFixed(1)}`).join(" ")

/** The middle of a panel. */
export function centro(punti: readonly (readonly [number, number])[]): { x: number; y: number } {
  const n = punti.length || 1
  return {
    x: punti.reduce((s, [x]) => s + x, 0) / n,
    y: punti.reduce((s, [, y]) => s + y, 0) / n,
  }
}

/** "150 s" as "2 min 30 s", rounded down to ten seconds from a minute up. */
export function durataDelVideo(s: number): string {
  if (s < 60) return t("solar.unit.seconds", { s: numero(s) })
  const min = Math.floor(s / 60)
  const resto = Math.floor((s % 60) / 10) * 10
  return resto === 0
    ? t("solar.unit.minutes", { m: numero(min) })
    : t("solar.unit.minutesSeconds", { m: numero(min), s: numero(resto) })
}
