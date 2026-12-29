/**
 * What is written over the dome and where (tavola v139 `cupola.js`, `etichette`): names, numbers of
 * the list, the Moon, my shots, the night's path. Who comes first keeps the place: two never cover.
 */
import type { OggettoSulCielo } from "../api/cielo"
import type { CartaDelCielo, OggettoRipreso } from "../api/cupola"
import { costellazione } from "../costellazioni"
import { DIREZIONI } from "../PlannerDati"
import {
  type AltAz,
  altAzDi,
  angolo,
  daAltAz,
  direzione,
  fra,
  gira,
  type Notte,
  type V3,
} from "./conti"
import { per, proiezione, type Sguardo } from "./vista"

/** What the user keeps lit on the sky (tavola v139 "Mostra"). */
export const VOCI = [
  "bodies",
  "constellations",
  "milkyWay",
  "ecliptic",
  "grid",
  "names",
  "minimum",
  "numbers",
] as const
/** One switch of "Mostra". */
export type Voce = (typeof VOCI)[number]
/** Which switches are on. */
export type Mostra = Readonly<Record<Voce, boolean>>

/** An object the page puts on the sky: the one chosen, or a row of the list. */
export interface Sulla {
  key: string
  nome: string
  ra: number
  dec: number
  /** Arcmin; null: nobody knows. */
  misura: number | null
}

/** ms between two points of the night's path: a curve without corners. */
export const PASSO_DEL_PERCORSO = 5 * 60_000

/** A point of the night's path of the object chosen. */
export interface PassoDelPercorso extends AltAz {
  t: number
  libero: boolean
  /** The hour at the site when it is a whole one, "23"; else null. */
  ora: string | null
}

/** Everything the dome draws, as the page has it. */
export interface Dati {
  notte: Notte
  carta: CartaDelCielo
  /** The instant shown, ms. */
  t: number
  oggetti: readonly OggettoSulCielo[]
  /** The archive's objects when the sky is coloured by my hours; null: tonight's sky. */
  riprese: readonly OggettoRipreso[] | null
  numeri: readonly Sulla[]
  scelto: Sulla | null
  percorso: readonly PassoDelPercorso[]
  mostra: Mostra
  /** The minimum altitude of the Criteri, degrees. */
  minima: number
}

/** A stretch of the path: in free sky, behind the site's edges, on the dome's open side. */
export type TrattoDelPercorso = "libero" | "coperto" | "davanti"

/** What each kind of mark says, drawn its own way. */
type Detto =
  | { tipo: "scelto"; raggio: number }
  | {
      tipo: "percorso"
      largo: number
      alto: number
      tratti: Record<TrattoDelPercorso, string>
      ore: { x: number; y: number }[]
    }
  | { tipo: "numero"; numero: number; sigla: string | null }
  | { tipo: "anello"; misura: number; quota: number }
  | { tipo: "ore"; misura: number; quota: number; riga: OggettoRipreso }
  | { tipo: "corpo"; corpo: string }
  | { tipo: "cardinale"; verso: (typeof DIREZIONI)[number]; grande: boolean }
  | { tipo: "costellazione"; sigla: string }
  | { tipo: "nome"; di: "oggetto" | "stella" | "ora" | "minima"; testo: string }
  | { tipo: "puntino" }
  | { tipo: "eclittica" }
  | { tipo: "qui" }

/** A mark at its place on the screen. */
export type Segno = {
  chiave: string
  x: number
  y: number
  opacita: number
  /** The object a click chooses; null: only to read. */
  scegli: string | null
} & Detto

// [T] cupola.js: from outside only the names of the brightest stars and figures
const STELLA_DA_FUORI = 1.4
// from inside, by the height of the field, then all 426: few names are of use from afar
const STELLE_DA_DENTRO: readonly (readonly [campo: number, magnitudine: number])[] = [
  [60, 2.5],
  [30, 3.5],
]
// and the figures with a star at least this bright
const FIGURA_DA_FUORI = 2.2
// [T] cupola.js: px of a letter, by the size it is written in
const LETTERA = 7
// a star's name is smaller
const LETTERA_PICCOLA = 6.4
// the capitals of a constellation, with their spacing
const LETTERA_SPAZIATA = 9.5
// px around a tap where a mark answers ([T] cupola.js `scegli`)
const DITO = 16

/** The Sun, the Moon and the planets, the ones that matter most first. */
const CORPI = [
  "moon",
  "sun",
  "venus",
  "jupiter",
  "saturn",
  "mars",
  "mercury",
  "uranus",
  "neptune",
] as const

/** A place on the screen, the px a radian takes there, how faint it is. */
type Punto = { x: number; y: number; k: number; opacita: number }

/** A rectangle asked around a place: px from it, wide and high. */
type Posto = readonly [dx: number, dy: number, largo: number, alto: number]

/** The page being written: the marks so far, and the places they took. */
function foglio() {
  const segni: Segno[] = []
  const presi: [number, number, number, number][] = []
  const prendi = (p: { x: number; y: number }, [dx, dy, w, h]: Posto) =>
    void presi.push([p.x + dx, p.y + dy, w, h])
  return {
    segni,
    prendi,
    libero: (p: { x: number; y: number }, posto: Posto): boolean => {
      const [x, y, w, h] = [p.x + posto[0], p.y + posto[1], posto[2], posto[3]]
      if (presi.some(([a, b, c, d]) => x < a + c && x + w > a && y < b + d && y + h > b))
        return false
      prendi(p, posto)
      return true
    },
    /** Writes a mark; whole px, or the text trembles while the sky turns. */
    metti: (
      p: { x: number; y: number; opacita?: number },
      chiave: string,
      detto: Detto,
      scegli: string | null = null,
    ) =>
      void segni.push({
        chiave,
        x: Math.round(p.x),
        y: Math.round(p.y),
        opacita: p.opacita ?? 1,
        scegli,
        ...detto,
      }),
  }
}

/** Where things of the sky and of the ground fall on the screen at this moment. */
function mirino({ notte, t }: Pick<Dati, "notte" | "t">, s: Sguardo) {
  const { camera, giri, occhio, quadro } = s
  const proietta = proiezione(occhio, quadro)
  const dentro = camera.dentro > 0.5
  const sfera = camera.sfera > 0.5
  const vero = notte.giro(t)
  const nelQuadro = (w: V3): Punto | null => {
    const p = proietta(w)
    if (!p || p.x < -60 || p.x > quadro.largo + 60 || p.y < -40 || p.y > quadro.alto + 40)
      return null
    // the sphere is glass: its far side fainter
    const lontano = sfera && !dentro && per(w, occhio.posto) < 0
    return { ...p, opacita: lontano ? 0.5 : 1 }
  }
  const davanti = (w: V3) => occhio.aperta > 0.5 && per(w, occhio.davanti) > 0.09
  // the ground hides it; from inside the site's edges too, as the trees do
  const nascosto = (v: V3, sempre: boolean) => {
    if (sfera) return false
    const su = altAzDi(gira(vero, v))
    return su.alt < 0.2 || (dentro && !sempre && !notte.libero(su))
  }
  return {
    dentro,
    sfera,
    /** A fixed place of the sky; null: out of view, hidden, on the open side. */
    cielo: (ra: number, dec: number, sempre = false): Punto | null => {
      const v = direzione(ra, dec)
      const w = gira(giri.cielo, v)
      return davanti(w) || nascosto(v, sempre) ? null : nelQuadro(w)
    },
    /** A place over the site's horizon, and whether it is on the open side. */
    terra: (p: AltAz, r = 1) => {
      const w = gira(giri.terra, daAltAz(p, r))
      return { p: nelQuadro(w), aperto: davanti(w) }
    },
    centro: () => nelQuadro([0, 0, 0]),
  }
}

/** What every kind of mark is written with. */
interface Penna {
  d: Dati
  s: Sguardo
  m: ReturnType<typeof mirino>
  f: ReturnType<typeof foglio>
}

/** The marks over the dome at one moment, and what a tap chooses. */
export function segniDelCielo(d: Dati, s: Sguardo) {
  const p: Penna = { d, s, m: mirino(d, s), f: foglio() }
  const { mostra } = d
  // who comes first keeps the place
  segnaScelto(p)
  segnaPercorso(p)
  if (mostra.numbers) segnaNumeri(p)
  if (d.riprese) segnaRiprese(p, d.riprese)
  if (mostra.bodies) segnaCorpi(p)
  segnaTerra(p)
  if (mostra.minimum && !p.m.sfera) segnaMinima(p)
  if (mostra.constellations) segnaFigure(p)
  if (mostra.ecliptic) segnaEclittica(p)
  if (mostra.names) {
    segnaOggetti(p)
    segnaStelle(p)
  }
  return { segni: p.f.segni, sotto: (x: number, y: number) => sottoIlDito(p, x, y) }
}

// the sight on the object chosen, as wide as it is
function segnaScelto({ d: { scelto: o }, m, f }: Penna) {
  const p = o && m.cielo(o.ra, o.dec, true)
  if (!p) return
  const raggio = fra(raggioInPx(o.misura, p.k) * 1.24, 18, 160)
  f.metti(p, "scelto", { tipo: "scelto", raggio })
  f.prendi(p, [-raggio, -raggio, 2 * raggio, 2 * raggio])
}

/** The night's path of the object chosen, with a tick at each whole hour. */
function segnaPercorso({ d: { percorso }, s: { quadro }, m, f }: Penna) {
  if (percorso.length === 0) return
  const tratti: Record<TrattoDelPercorso, string> = { libero: "", coperto: "", davanti: "" }
  const ore: { x: number; y: number; ora: string }[] = []
  let prima: Punto | null = null
  let quando = 0
  // the ground hides the rest
  for (const passo of percorso.filter((x) => m.sfera || x.alt >= 0)) {
    const { p, aperto } = m.terra(passo)
    // a gap in the night breaks the line too: it sets, and rises again
    if (p && prima && passo.t - quando <= PASSO_DEL_PERCORSO) {
      tratti[trattoDi(passo, aperto)] += `M${scritto(prima)}L${scritto(p)}`
      if (passo.ora !== null && !aperto) ore.push({ x: p.x, y: p.y, ora: passo.ora })
    }
    prima = p
    quando = passo.t
  }
  const { largo, alto } = quadro
  f.metti({ x: 0, y: 0 }, "percorso", { tipo: "percorso", largo, alto, tratti, ore })
  for (const o of ore)
    if (f.libero(o, [-11, 6, 22, 15]))
      f.metti(o, `h:${o.ora}`, { tipo: "nome", di: "ora", testo: o.ora })
}

// which stretch a step of the path belongs to
const trattoDi = (passo: PassoDelPercorso, aperto: boolean): TrattoDelPercorso => {
  if (aperto) return "davanti"
  return passo.libero ? "libero" : "coperto"
}

// a point as an SVG path writes it
const scritto = (p: { x: number; y: number }) => `${p.x.toFixed(1)} ${p.y.toFixed(1)}`

// the list's numbers, with the name where it fits
function segnaNumeri({ d, m, f }: Penna) {
  d.numeri.forEach((o, i) => {
    const p = m.cielo(o.ra, o.dec)
    if (!p) return
    // one that would cover another stays a dot
    if (!f.libero(p, [-11, -11, 22, 22]))
      return f.metti(p, `n:${o.key}`, { tipo: "puntino" }, o.key)
    // my shots write their name with the hours
    const conNome = !d.riprese && f.libero(p, [12, -9, o.nome.length * LETTERA + 8, 18])
    f.metti(
      p,
      `n:${o.key}`,
      { tipo: "numero", numero: i + 1, sigla: conNome ? o.nome : null },
      o.key,
    )
  })
}

/** My shots: a ring as large as its hours, and the hours under it where they fit. */
function segnaRiprese({ m, f }: Penna, riprese: readonly OggettoRipreso[]) {
  const massimo = Math.max(1, ...riprese.map((r) => r.integration_s))
  const visti = riprese.flatMap((riga) => {
    const p = m.cielo(riga.ra_deg, riga.dec_deg)
    const quota = riga.integration_s / massimo
    return p ? [{ riga, p, quota, misura: Math.round(16 + 16 * Math.sqrt(quota)) }] : []
  })
  for (const { riga, p, quota, misura } of visti)
    f.metti(p, `a:${riga.key}`, { tipo: "anello", misura, quota }, riga.key)
  for (const { riga, p, quota, misura } of visti) {
    const largo = (riga.label.length + 7) * LETTERA + 24
    if (f.libero(p, [-largo / 2, misura / 2 + 2, largo, 20]))
      f.metti(p, `r:${riga.key}`, { tipo: "ore", misura, quota, riga }, riga.key)
  }
}

// the Moon, the Sun and the planets
function segnaCorpi({ d, m, f }: Penna) {
  for (const corpo of CORPI) {
    const b = d.notte.corpo(corpo, d.t)
    const p = b && m.cielo(b.ra, b.dec)
    if (p && f.libero(p, [-12, -12, 90, 22]))
      f.metti(p, `c:${corpo}`, { tipo: "corpo", corpo }, `body:${corpo}`)
  }
}

/** The directions along the horizon, and the site under the eye. */
function segnaTerra({ s: { camera }, m, f }: Penna) {
  const [alt, r] = m.dentro ? [1.2, 1] : [-1.5, 1.07]
  DIREZIONI.forEach((verso, i) => {
    const { p } = m.terra({ alt, az: i * 45 }, r)
    const grande = i % 2 === 0
    const opacita = (grande ? 1 : 0.85) * (1 - camera.sfera * 0.5)
    if (p) f.metti({ ...p, opacita }, `v:${verso}`, { tipo: "cardinale", verso, grande })
  })
  const qui = m.dentro || m.sfera ? null : m.centro()
  if (qui) f.metti(qui, "qui", { tipo: "qui" })
}

/** The minimum altitude's number: beside the middle from outside, in the middle from inside. */
function segnaMinima({ d, s: { camera }, m, f }: Penna) {
  for (const az of m.dentro ? [camera.az] : [camera.daAz + 118, camera.daAz + 242]) {
    const { p } = m.terra({ alt: d.minima, az: angolo(az) })
    if (p && f.libero(p, [-14, -20, 30, 15]))
      f.metti(p, `m:${az}`, { tipo: "nome", di: "minima", testo: `${d.minima}\u00b0` })
  }
}

// the constellations' names; from outside only the bright ones
function segnaFigure({ d, m, f }: Penna) {
  // the brightest first: they keep the place
  for (const c of [...d.carta.constellations].sort((a, b) => a.brightest - b.brightest)) {
    if (!m.dentro && c.brightest > FIGURA_DA_FUORI) break
    const p = m.cielo(c.label_ra_deg, c.label_dec_deg)
    const largo = costellazione(c.code).length * LETTERA_SPAZIATA
    if (p && f.libero(p, [-largo / 2, -7, largo, 14]))
      f.metti({ ...p, opacita: 0.9 * p.opacita }, `k:${c.code}`, {
        tipo: "costellazione",
        sigla: c.code,
      })
  }
}

// its word in four places along the line
function segnaEclittica({ d: { carta }, m, f }: Penna) {
  for (const parte of [1 / 6, 5 / 12, 2 / 3, 11 / 12]) {
    const l = carta.ecliptic[Math.round(parte * (carta.ecliptic.length - 1))]
    const p = l && m.cielo(l[0], l[1])
    if (p && f.libero(p, [0, -14, 66, 13]))
      f.metti({ ...p, opacita: 0.85 * p.opacita }, `e:${parte}`, { tipo: "eclittica" })
  }
}

// the catalogue's objects, the ones that come first in front
function segnaOggetti({ d, m, f }: Penna) {
  // already written with their hours, or framed
  const detti = new Set([d.scelto?.key, ...(d.riprese ?? []).map((r) => r.key)])
  for (const o of d.oggetti) {
    if (detti.has(o.key)) continue
    const p = m.cielo(o.ra_deg, o.dec_deg)
    if (p && f.libero(p, [6, -16, o.label.length * LETTERA + 6, 15]))
      f.metti(p, `o:${o.key}`, { tipo: "nome", di: "oggetto", testo: o.label }, o.key)
  }
}

// the faintest star named from inside, by the height of the field
const stelleDaDentro = (campo: number): number =>
  STELLE_DA_DENTRO.find(([largo]) => campo > largo)?.[1] ?? Infinity

// the stars' proper names
function segnaStelle({ d, s: { camera }, m, f }: Penna) {
  const fino = m.dentro ? stelleDaDentro(camera.campo) : STELLA_DA_FUORI
  const { ra_deg, dec_deg, magnitude, names } = d.carta.stars
  for (const { star, name } of names) {
    // the brightest first
    if ((magnitude[star] ?? Infinity) > fino) break
    const p = m.cielo(ra_deg[star] ?? 0, dec_deg[star] ?? 0)
    if (p && f.libero(p, [5, 2, name.length * LETTERA_PICCOLA + 6, 13]))
      f.metti(p, `s:${name}`, { tipo: "nome", di: "stella", testo: name })
  }
}

/** The object under a tap: the nearest, else the smallest whose region holds it. */
function sottoIlDito({ d, m }: Penna, x: number, y: number): string | null {
  let scelto: string | null = null
  let quanto = Infinity
  const prova = (key: string, ra: number, dec: number, misura: number | null) => {
    const p = m.cielo(ra, dec)
    if (!p) return
    const lontano = Math.hypot(p.x - x, p.y - y)
    const raggio = raggioInPx(misura, p.k)
    // a region counts after every centre at hand
    const conta = lontano < DITO ? lontano : lontano < raggio ? DITO + raggio : Infinity
    if (conta < quanto) [scelto, quanto] = [key, conta]
  }
  if (d.mostra.numbers) for (const o of d.numeri) prova(o.key, o.ra, o.dec, null)
  for (const o of d.riprese ?? []) prova(o.key, o.ra_deg, o.dec_deg, null)
  for (const o of d.oggetti) prova(o.key, o.ra_deg, o.dec_deg, o.size_major_arcmin)
  return scelto
}

// half of a region, px
const raggioInPx = (arcmin: number | null, k: number): number =>
  (((arcmin ?? 0) / 120) * Math.PI * k) / 180
