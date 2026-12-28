import type {
  Asse,
  Capacita,
  Casella,
  MisuraDelleStagioni,
  PuntiDellaLinea,
  SetupUsato,
  Statistiche,
} from "./api/statistiche"
import { colonna } from "./componenti/CalendarioNotti"
import { fra } from "./cupola/conti"
import {
  alPiu,
  annoIso,
  decimali,
  giornoDellaSettimana,
  giornoDelMese,
  giornoMeseAnno,
  maiuscola,
  mesiBrevi,
  numero,
  numeroDelGiorno,
  numeroDelMese,
  oreEMinuti,
  t,
} from "./i18n"
import { ORA_S } from "./NottiDati"

/** A line of the box over a chart: a label and its value, or a sentence alone. */
export type RigaDelRiquadro = [etichetta: string, valore?: string]
/** What the box over a chart says. */
export interface ContenutoDelRiquadro {
  titolo: string
  righe: RigaDelRiquadro[]
}

/** Hours, from the backend's seconds. */
export const inOre = (secondi: number): number => secondi / ORA_S

// -- the box --

/** Where the box is: over its voice, or under it near the card's top. */
export interface PostoDelRiquadro {
  voce: string
  x: number
  y: number
  sotto: boolean
}

// [D tavola v139, Statistiche:272] half a box, so it stays inside
const MEZZO_RIQUADRO = 90
// [D tavola v139, Statistiche:272] the room it needs above
const SPAZIO_SOPRA = 96

/** The place of the box over a voice's rectangle, in its container's; `cima`: how much lower the
 *  drawing starts inside it. */
export function postoSu(voce: string, a: DOMRect, b: DOMRect, cima: number): PostoDelRiquadro {
  const alto = a.top - b.top + cima
  const sotto = alto < SPAZIO_SOPRA && b.height > 2 * SPAZIO_SOPRA
  return {
    voce,
    x: Math.round(fra(a.left + a.width / 2 - b.left, MEZZO_RIQUADRO, b.width - MEZZO_RIQUADRO)),
    y: Math.round(sotto ? a.bottom - b.top : alto),
    sotto,
  }
}

/** The voice a key leads to, or none for another key; the first key opens the first voice. */
export function voceDopo(
  tasto: string,
  ora: number,
  quante: number,
  passi: { riga: number; colonna: number },
): number | null {
  const mosse: Record<string, number> = {
    ArrowRight: ora + passi.colonna,
    ArrowLeft: ora - passi.colonna,
    ArrowDown: ora + passi.riga,
    ArrowUp: ora - passi.riga,
    Home: 0,
    End: quante - 1,
  }
  const meta = mosse[tasto]
  if (meta === undefined) return null
  return ora < 0 && tasto !== "End" ? 0 : fra(meta, 0, quante - 1)
}

// -- drawing --

// [D tavola v139, Statistiche:280] room around a drawing: labels left and below
const MARGINI = { sinistra: 40, destra: 10, sopra: 12, sotto: 22 }

/** Where values fall in a drawing `w` by `h`: `x` takes 0-1, `y` a value of the axis. */
export interface Scala {
  w: number
  h: number
  x: (parte: number) => number
  y: (valore: number) => number
  sinistra: number
  destra: number
  cima: number
  base: number
}

/** The scale of a chart on the axis the backend sends. */
export function scala(w: number, h: number, asse: Asse): Scala {
  const { sinistra, destra, sopra, sotto } = MARGINI
  const alta = h - sopra - sotto
  return {
    w,
    h,
    x: (parte) => sinistra + parte * (w - sinistra - destra),
    y: (valore) => sopra + (1 - (valore - asse.low) / (asse.high - asse.low)) * alta,
    sinistra,
    destra: w - destra,
    cima: sopra,
    base: h - sotto,
  }
}

/** Where the twelve months are written on a year's axis: the middle of each. */
export const postiDeiMesi = (): { x: number; l: string }[] =>
  mesiBrevi().map((l, i) => ({ x: (i + 0.5) / 12, l }))

/** Where the years are written when all of them show: the middle of each, up to today. */
function postiDegliAnni(anni: readonly number[], oggi: string): { x: number; l: string }[] {
  const primo = Date.UTC(anni[0] ?? 0, 0, 1)
  const lungo = Date.parse(oggi) - primo
  return anni
    .map((a) => ({ x: (Date.UTC(a, 6, 1) - primo) / lungo, l: String(a) }))
    .filter((p) => p.x <= 1)
}

/** The marks under the page's time axis: the months of a year, or the years. */
export const postiDelTempo = (dati: Statistiche): { x: number; l: string }[] =>
  dati.chosen?.year == null
    ? postiDegliAnni(dati.choices.years, dati.choices.today)
    : postiDeiMesi()

/** The hours added up as a path: flat between the nights, up on each. */
export function scalini(punti: PuntiDellaLinea, fine: number, s: Scala): string {
  let d = `M${s.x(0).toFixed(1)} ${s.y(0).toFixed(1)}`
  for (const p of punti) d += `H${s.x(p.x).toFixed(1)}V${s.y(inOre(p.value)).toFixed(1)}`
  return `${d}H${s.x(fine).toFixed(1)}`
}

/** How many months the axis of every year has: from the first January to today, empty years too. */
export const mesiDellAsse = (anni: readonly number[], oggi: string): number =>
  (Number(annoIso(oggi)) - (anni[0] ?? 0)) * 12 + numeroDelMese(oggi)

/** A bar of hours: its own rectangle and the wider one the pointer finds, at least `dito` px. */
export function barra(s: Scala, x: number, secondi: number, quante: number, dito: number) {
  const passo = (s.destra - s.sinistra) / quante
  // [D tavola v139, Statistiche:343] at least two px wide
  const larga = Math.max(2, passo * 0.8)
  const tocco = Math.max(dito, passo)
  const cima = s.y(inOre(secondi))
  return {
    disegno: { x: s.x(x) - larga / 2, y: cima, width: larga, height: s.base - cima },
    sotto: { x: s.x(x) - tocco / 2, y: s.cima, width: tocco, height: s.base - s.cima },
    cima: cima - s.cima,
  }
}

// [D tavola v139, Statistiche:374-377] circle, diamond, square, triangle
const FORME = [
  (x: number, y: number, r: number) =>
    `M${x - r} ${y}a${r} ${r} 0 1 0 ${2 * r} 0a${r} ${r} 0 1 0 ${-2 * r} 0`,
  (x: number, y: number, r: number) =>
    `M${x} ${y - r * 1.25}l${r * 1.25} ${r * 1.25}l${-r * 1.25} ${r * 1.25}l${-r * 1.25} ${-r * 1.25}Z`,
  (x: number, y: number, r: number) => `M${x - r} ${y - r}h${2 * r}v${2 * r}h${-2 * r}Z`,
  (x: number, y: number, r: number) => `M${x} ${y - r * 1.3}l${r * 1.2} ${r * 2.2}h${-r * 2.4}Z`,
]

/** Finds a setup by id. */
export type SetupPerId = (id: number | null) => {
  nome: string
  colore: string
  forma: (x: number, y: number, r: number) => string
}

/** The setups of the page by id, with name and mark; past the fourth the colours come back with
 *  another mark. */
export function setupPerId(rigs: readonly SetupUsato[]): SetupPerId {
  const trovati = new Map(rigs.map((r) => [r.id, r]))
  return (id) => {
    const r = trovati.get(id)
    const slot = r?.slot ?? 0
    const giro = Math.floor(slot / FORME.length)
    return {
      nome: r?.title ?? t("window.rig.unknown"),
      colore: `var(--strumento-${(slot % FORME.length) + 1})`,
      forma: FORME[(slot + giro) % FORME.length] ?? FORME[0]!,
    }
  }
}

// -- words --

/** The period in words: `scritto` *2026* or *2021-2026*, `quando` *nel 2026*, and the compared
 *  year as *l'anno scorso* or *nel 2023*, empty without one. */
export function periodo(dati: Statistiche): { scritto: string; quando: string; accanto: string } {
  const { years } = dati.choices
  const [anno, altro] = [dati.chosen?.year ?? null, dati.chosen?.compare ?? null]
  if (anno === null) {
    const scritto = [...new Set([years[0], years.at(-1)])].join("–") // glifo-ok: range dash
    return { scritto, quando: scritto, accanto: "" }
  }
  const nel = (a: number) => t("stats.inYear", { anno: String(a) })
  const prima = altro === anno - 1 ? t("stats.lastYear") : nel(altro ?? 0)
  return { scritto: String(anno), quando: nel(anno), accanto: altro === null ? "" : prima }
}

/** Whole hours, as the page's totals: `107 h`. */
export const oreIntere = (secondi: number): string => `${numero(Math.round(inOre(secondi)))} h`

/** The day over a chart: *sab 3 gen*, with the year when several show. */
export const nomeDellaNotte = (data: string, conAnno = false): string =>
  [
    giornoDellaSettimana(data, true),
    numeroDelGiorno(data),
    mesiBrevi()[numeroDelMese(data) - 1],
    ...(conAnno ? [annoIso(data)] : []),
  ].join(" ")

/** Seconds of arc and pixels of a size, the pixels where the scale is known. */
function inDueUnita(arcsec: number, px: number | null): string {
  const secondi = `${decimali(arcsec, 1)}″` // glifo-ok: arcseconds
  return px === null ? secondi : `${secondi} · ${decimali(px, 1)} px` // glifo-ok: board separator
}

/** A difference: which way it goes, its sign with its figure, and the compared year's own. */
export interface Differenza {
  verso: "su" | "giu" | "pari"
  detto: string
  prima: string
}

/** One of the year's four numbers. */
export interface NumeroDellAnno {
  nome: string
  valore: string
  delta: Differenza | null
}

// How a difference reads: its sign, its arrow and its words.
function differenza(n: number, scrivi: (n: number) => string, prima: string): Differenza {
  if (n === 0) return { verso: "pari", detto: t("stats.same"), prima }
  return n > 0
    ? { verso: "su", detto: `+${scrivi(n)}`, prima }
    : { verso: "giu", detto: `−${scrivi(-n)}`, prima } // glifo-ok: minus sign
}

// The year at a glance, as the backend sends it.
type Vista = NonNullable<Statistiche["glance"]>
// A period in numbers.
type Totali = Vista["now"]

// A percent, or a dash.
const percento = (n: number | null): string => (n === null ? t("ui.word.dash") : `${numero(n)}%`)

// The four numbers: how a period writes each, and how its difference reads.
const NUMERI: {
  nome: () => string
  valore: (p: Totali) => string
  piu: (m: NonNullable<Vista["more"]>) => number | null
  scrivi: (n: number) => string
}[] = [
  {
    nome: () => t("stats.nightsOut"),
    valore: (p) => numero(p.nights),
    piu: (m) => m.nights,
    scrivi: numero,
  },
  {
    nome: () => t("stats.glance.integration"),
    valore: (p) => oreIntere(p.integration_s),
    piu: (m) => m.hours,
    scrivi: (n) => `${numero(n)} h`,
  },
  {
    nome: () => t("stats.frames"),
    valore: (p) => numero(p.frames),
    piu: (m) => m.frames,
    scrivi: numero,
  },
  {
    nome: () => t("stats.glance.dark"),
    valore: (p) => percento(p.dark_yield_pct),
    piu: (m) => m.dark_yield_points,
    scrivi: (n) => t("stats.glance.points", { n: numero(n) }),
  },
]

/** The year's four numbers, each beside the compared year's. */
export function numeriDellAnno({ now, before, more }: Vista, accanto: string): NumeroDellAnno[] {
  return NUMERI.map(({ nome, valore, piu, scrivi }) => {
    const n = more && piu(more)
    const delta =
      before && n !== null ? differenza(n, scrivi, `${accanto} ${valore(before)}`) : null
    return { nome: nome(), valore: valore(now), delta }
  })
}

/** The notes under the year: where the comparison stops, the nights whose weather is coming. */
export function noteDellAnno({ now, same_day, until }: Vista): string[] {
  const note = []
  if (same_day) note.push(t("stats.glance.until", { giorno: giornoDelMese(until) }))
  if (now.waiting > 0) note.push(t("stats.glance.missing", { n: numero(now.waiting) }))
  return note
}

// A night of the calendar, as the backend sends it.
type NotteDelCalendario = NonNullable<Statistiche["calendar"]>["days"][number]

/** What the box says of a night of the calendar. */
export function dettoDellaNotte(n: NotteDelCalendario): ContenutoDelRiquadro {
  const righe: RigaDelRiquadro[] =
    n.kind === "out"
      ? [[t("stats.hours"), oreEMinuti(n.integration_s)]]
      : [[t(`stats.day.${n.kind === "future" ? "quiet" : n.kind}`)]]
  if (n.transparency !== null) righe.push([t("stats.transparency.short"), numero(n.transparency)])
  return { titolo: nomeDellaNotte(n.date), righe }
}

/** In which week of the calendar a month starts, from 1. */
export function settimanaDelMese(anno: number, mese: number): number {
  const giorni = (Date.UTC(anno, mese - 1, 1) - Date.UTC(anno, 0, 1)) / 86_400_000
  return Math.floor((giorni + colonna(anno, 0, 1)) / 7) + 1
}

/** A square's side, from the room there is [D tavola v139, Statistiche:319]: 11 to 19 px, 3 between
 *  them, 34 for the days beside. */
export const latoDelQuadretto = (larga: number, settimane: number): number =>
  fra(Math.floor((larga - 34) / settimane) - 3, 11, 19)

/** The calendar's four steps of the accent, by hours. */
export const ORE_DEL_CALENDARIO = [34, 55, 78, 100].map(
  (quota) => `color-mix(in srgb, var(--accento) ${quota}%, transparent)`,
)

// -- the quality --

/** The measures of the night by night chart, in the menu's order. */
export const MISURE_DEI_FRAME = ["fwhm", "hfd", "eccentricity"] as const
/** One of them. */
export type MisuraDeiFrame = (typeof MISURE_DEI_FRAME)[number]

/** A value of the frames' chart: arcseconds with pixels, or a plain ratio. */
const valoreDellaMisura = (misura: MisuraDeiFrame, v: number, px: number | null = null): string =>
  misura === "eccentricity" ? decimali(v, 2) : inDueUnita(v, px)

/** The points in drawing order: the hollow ones behind. */
export const vuotiDietro = (punti: Capacita["points"]): Capacita["points"] => [
  ...punti.filter((p) => p.second),
  ...punti.filter((p) => !p.second),
]

/** What the box says of a night of a setup; its name only where there are more. */
export function dettoDelPunto(
  misura: MisuraDeiFrame,
  p: Capacita["points"][number],
  nomeDelSetup: string | null,
): ContenutoDelRiquadro {
  const righe: RigaDelRiquadro[] = [
    [t(`stats.measure.${misura}`), valoreDellaMisura(misura, p.median, p.px)],
  ]
  if (p.q1 !== null && p.q3 !== null) {
    const estremi = [p.q1, p.q3].map((v) => valoreDellaMisura(misura, v))
    righe.push([t("stats.quality.quartiles"), estremi.join("–")]) // glifo-ok: range dash
  }
  righe.push([t("stats.frames"), numero(p.frames)])
  if (nomeDelSetup !== null) righe.push([t("ui.word.rig"), nomeDelSetup])
  return { titolo: nomeDellaNotte(p.date, true), righe }
}

/** A setup's medians in words: this period's and the compared year's. */
export function mediane(
  misura: MisuraDeiFrame,
  l: Capacita["legend"][number],
  anno: string,
  altro: string,
): string {
  const scritta = (v: number | null, px: number | null) =>
    v === null ? null : valoreDellaMisura(misura, v, px)
  const [v, prima] = [scritta(l.median, l.px), scritta(l.before, l.before_px)]
  const ora = v === null ? t("stats.quality.noNight", { anno }) : t("stats.quality.median", { v })
  return prima === null ? ora : `${ora} · ${altro} ${prima}` // glifo-ok: board separator
}

// -- the seasons --

/** The grid's measures by group, as the menu lists them. */
export const GRUPPI: [gruppo: "sky" | "frames" | "volumes", misure: MisuraDelleStagioni[]][] = [
  ["sky", ["nights", "transparency", "seeing"]],
  ["frames", ["fwhm", "hfd", "eccentricity", "sqm"]],
  ["volumes", ["hours"]],
]

/** What follows a value on the lines' axis. */
export const UNITA: Partial<Record<MisuraDelleStagioni, string>> = {
  hours: " h",
  fwhm: "″", // glifo-ok: arcseconds
  hfd: "″", // glifo-ok: arcseconds
  seeing: "″", // glifo-ok: arcseconds
}

/** Sizes: in pixels they depend on the setup. */
export const dipendeDalSetup = (misura: MisuraDelleStagioni): boolean =>
  misura === "fwhm" || misura === "hfd"

// A value of the grid as its cell writes it: nights are whole in a month, to a tenth in a mean.
function valoreDellaCasella(misura: MisuraDelleStagioni, c: Casella, v: number | null): string {
  if (v === null) return t("ui.word.dash")
  if (misura === "hours") return oreIntere(v)
  if (misura === "transparency") return numero(Math.round(v))
  if (misura === "eccentricity" || misura === "sqm") return decimali(v, 2)
  if (misura === "nights") return c.years === null ? numero(v) : decimali(v, 1)
  return `${decimali(v, 1)}″` // glifo-ok: arcseconds
}

/** The cell's text: a dash when empty; of the nights, the good ones and those out. */
export function testoDellaCasella(misura: MisuraDelleStagioni, c: Casella): string {
  const valore = valoreDellaCasella(misura, c, c.value)
  if (misura !== "nights" || c.value === null) return valore
  return `${valoreDellaCasella(misura, c, c.good)} · ${valore}` // glifo-ok: board separator
}

/** The cell's one value, as the lines draw it. */
export const valoreDellaLinea = (misura: MisuraDelleStagioni, c: Casella | undefined): string =>
  c ? valoreDellaCasella(misura, c, c.value) : t("ui.word.dash")

// Why a cell is empty.
function perche(c: Casella, seeingDal: string | null): string {
  const motivo = c.empty ?? "no_data"
  return motivo === "not_archived" && seeingDal !== null
    ? t("stats.empty.not_archived.since", { giorno: giornoMeseAnno(seeingDal) })
    : t(`stats.empty.${motivo}`)
}

/** What the box says of a cell: its values, or why it is empty. */
export function dettoDellaCasella(
  misura: MisuraDelleStagioni,
  c: Casella,
  titolo: string,
  seeingDal: string | null,
): ContenutoDelRiquadro {
  const nome = maiuscola(titolo)
  if (c.value === null) return { titolo: nome, righe: [[perche(c, seeingDal)]] }
  const anni: RigaDelRiquadro[] = c.years === null ? [] : [[t("stats.years"), numero(c.years)]]
  if (misura === "nights") {
    const [buone, uscite] = [
      valoreDellaCasella(misura, c, c.good),
      valoreDellaCasella(misura, c, c.value),
    ]
    return {
      titolo: nome,
      righe: [[t("stats.goodNights"), buone], [t("stats.nightsOut"), uscite], ...anni],
    }
  }
  const valore =
    misura === "hours"
      ? oreEMinuti(c.value)
      : c.px === null
        ? valoreDellaCasella(misura, c, c.value)
        : inDueUnita(c.value, c.px)
  const notti: RigaDelRiquadro[] = anni.length > 0 ? anni : [[t("stats.nights"), numero(c.nights)]]
  return { titolo: nome, righe: [[t(`stats.measure.${misura}`), valore], ...notti] }
}

/** A cell's ground and text per step, 0 the worst to 4 the best: every pair over 4.5:1 in the ten
 *  themes (measured 28/12/2026). */
export const PASSI: { fondo: string; testo: string }[] = [
  [12, "testo"],
  [28, "testo"],
  [46, "testo"],
  [68, "nero"],
  [90, "carta"],
].map(([quota, testo]) => ({
  fondo: `color-mix(in srgb, var(--accento) ${quota}%, var(--carta))`,
  testo: `var(--${testo})`,
}))

/** A season's months, in the order the backend sends them. */
export const STAGIONI: { chiave: "winter" | "spring" | "summer" | "autumn"; mesi: number[] }[] = [
  { chiave: "winter", mesi: [12, 1, 2] },
  { chiave: "spring", mesi: [3, 4, 5] },
  { chiave: "summer", mesi: [6, 7, 8] },
  { chiave: "autumn", mesi: [9, 10, 11] },
]

// -- the filters --

/** The hours over a stack, as wide as a column: to a tenth under ten, then whole. */
export function oreSullaPila(secondi: number): string {
  if (secondi === 0) return ""
  const ore = inOre(secondi)
  return ore < 9.95 ? alPiu(ore, 1) : numero(Math.round(ore))
}

/** A piece of a stack, px: the tallest is 150, the smallest still shows
 *  [D tavola v139, Statistiche:547]. */
export const altoDelPezzo = (parte: number): string => `${Math.max(2, Math.round(parte * 150))}px`
