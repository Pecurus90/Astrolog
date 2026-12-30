import type { ListQuery, NameRow, PlannerObject } from "./api/planner"
import type { components } from "./api/schema"
import type { TonightOut as Notte } from "./api/tipi"
import { puntoDellaLinea } from "./componenti/disegno"
import { costellazione } from "./costellazioni"
import { type Chiave, alPiu, gradi, oraDelSito, t } from "./i18n"
import { tipoDi } from "./RigaDellArchivio"

// A 45-degree sector of the sky from north, as the Criteri's direction filter sends it.
type Direction = components["schemas"]["Direction"]
// One point of the object's track tonight, every 15 minutes while the Sun is down.
type Punto = PlannerObject["track"][number]

// [T] Planner v84 734: the Criteri's eight sectors, in catalog_sky's order
export const DIREZIONI: readonly Direction[] = ["n", "ne", "e", "se", "s", "sw", "w", "nw"]

/** The word of the backend's sector ("sud-est"). */
export function verso(settore: Direction): string {
  return t(`unit.compass.${settore.toUpperCase()}` as Chiave)
}

/** The word of the direction nearest to an azimuth: "nord-est". */
export const versoDi = (azimut: number): string =>
  verso(DIREZIONI[Math.round(azimut / 45) % DIREZIONI.length] ?? "n")

/** "nebulosa a emissione , Cygnus": the catalogue's type word and the constellation's name. */
export function tipoECostellazione(
  r: Pick<NameRow, "type_code" | "constellation" | "candidate">,
): string {
  const tipo = tipoDi(r)
  const detto = tipo ? t(tipo) : ""
  return [
    detto && r.candidate ? t("planner.card.candidate", { type: detto }) : detto,
    r.constellation ? costellazione(r.constellation) : "",
  ]
    .filter(Boolean)
    .join(" \u00b7 ")
}

/** "magnitudine 3,4 , grande 3,2 deg": what the catalogue says, as the tavola writes it (789). */
export function datiDelCatalogo(magnitudine: number | null, dimensione: number | null): string {
  const parti: string[] = []
  if (magnitudine !== null) parti.push(t("planner.card.magnitude", { m: decimale(magnitudine) }))
  if (dimensione !== null) parti.push(t("planner.card.size", { d: misuraAngolare(dimensione) }))
  return parti.join(" \u00b7 ")
}

// a number with at most one decimal
function decimale(n: number): string {
  return alPiu(n, 1)
}

// [T] Planner v84 786: a degree from 60 arcmin up, whole arcmin from 10
export function misuraAngolare(arcmin: number): string {
  if (arcmin >= 60) return `${decimale(arcmin / 60)}\u00b0`
  return `${arcmin >= 10 ? Math.round(arcmin) : decimale(arcmin)}\u2032`
}

/** A field as the tavola writes it (947): "1,2\u00b0 \u00d7 0,8\u00b0", from the backend's degrees. */
export function campoScritto(larghezza: number, altezza: number): string {
  return t("planner.frame.size", {
    l: misuraAngolare(larghezza * 60),
    a: misuraAngolare(altezza * 60),
  })
}

/** The track's point nearest the computer's clock, or null outside the night it covers. */
export function puntoDiAdesso(track: readonly Punto[], adesso = Date.now()): Punto | null {
  const primo = track[0]
  const ultimo = track[track.length - 1]
  if (!primo || !ultimo || adesso < Date.parse(primo.at) || adesso > Date.parse(ultimo.at))
    return null
  let vicino = primo
  for (const p of track)
    if (Math.abs(Date.parse(p.at) - adesso) < Math.abs(Date.parse(vicino.at) - adesso)) vicino = p
  return vicino
}

// [T] v84 1037 (the year card, gone in v93): a month's bar at 12 h fills 80%
const ORE_PIENE_S = 12 * 3600

/** A month's bar height, its visible hours on a 12 h scale, never under `minimo` percent. */
export function altezzaDelMese(visibili: number, minimo: number): string {
  return `max(${minimo}%, min(100%, ${((visibili / ORE_PIENE_S) * 80).toFixed(0)}%))`
}

/** The night's frame of a curve: x of an instant over the track's span, 0..larghezza. */
export function asseDellaNotte(track: readonly Pick<Punto, "at">[], larghezza: number) {
  const t0 = Date.parse(track[0]?.at ?? "")
  const t1 = Date.parse(track[track.length - 1]?.at ?? "")
  const x = (istante: string) =>
    t1 > t0 ? ((Date.parse(istante) - t0) / (t1 - t0)) * larghezza : 0
  return { x, t0, t1 }
}

/** The dark band on a night curve's box: where it starts and how wide, 0 without a dark. */
export function buioSulGrafico(
  notte: Notte | undefined,
  x: (iso: string) => number,
): { bx: number; bw: number } {
  const buio = notte?.chart
  const bx = buio?.dark_from ? x(buio.dark_from) : 0
  const bw = buio?.dark_from && buio.dark_until ? x(buio.dark_until) - bx : 0
  return { bx, bw }
}

/** Every `ogni`-th whole hour of the track, as a label at its share of the width. */
export function oreDellAsse(track: readonly Pick<Punto, "at">[], ogni: number) {
  const { x } = asseDellaNotte(track, 100)
  return track
    .filter((p) => p.at.slice(14, 16) === "00")
    .filter((_, i) => i % ogni === 0)
    .map((p) => ({ x: `${x(p.at).toFixed(2)}%`, l: oraDelSito(p.at).slice(0, 2) }))
}

/** An SVG path through the points; `dentro` keeps only the stretch the backend called useful. */
export function percorso(
  track: readonly Punto[],
  x: (istante: string) => number,
  y: (alt: number) => number,
  dentro?: readonly [string, string] | null,
): string {
  const a = dentro ? Date.parse(dentro[0]) : -Infinity
  const b = dentro ? Date.parse(dentro[1]) : Infinity
  return track
    .filter((p) => Date.parse(p.at) >= a && Date.parse(p.at) <= b)
    .map((p, i) => puntoDellaLinea(i > 0, x(p.at), y(p.altitude_deg)))
    .join("")
}

/** "21:00-23:12, 02:30-04:00": the stretches an object is visible tonight. */
export function trattiVisibili(tratti: PlannerObject["windows"]): string {
  const uno = ([da = "", a = ""]: string[]) =>
    t("frame.tonight.stretch", { da: oraDelSito(da), a: oraDelSito(a) })
  return tratti.map(uno).join(", ")
}

/** The Criteri the user chose; null fields are the Impostazioni's (planner.md, "Trova"). */
export type Criteri = {
  alt: number | null
  dur: number | null
  luna: NonNullable<ListQuery["moon"]>
  dir: Direction[]
  tipi: NonNullable<ListQuery["kind"]>
  cats: NonNullable<ListQuery["catalogue"]>
  arch: NonNullable<ListQuery["archive"]>
  altri: Record<CampoAltro, string>
  cost: string
  ord: NonNullable<ListQuery["order"]>
}

// Planner "other criteria" fields: magnitude, surface brightness, size, Dec and RA bounds
export const CAMPI_ALTRI = [
  "magnitude_max",
  "surface_max",
  "size_min",
  "size_max",
  "dec_min",
  "dec_max",
  "ra_min",
  "ra_max",
] as const
// One "other criteria" field: a magnitude, surface brightness, size, Dec or RA bound.
export type CampoAltro = (typeof CAMPI_ALTRI)[number]

// Planner criteria at start: none set, broadband Moon, all of the archive, ordered by hours
export const CRITERI_DI_PARTENZA: Criteri = {
  alt: null,
  dur: null,
  luna: "broad",
  dir: [],
  tipi: [],
  cats: [],
  arch: "all",
  altri: Object.fromEntries(CAMPI_ALTRI.map((k) => [k, ""])) as Record<CampoAltro, string>,
  cost: "",
  ord: "hours",
}

/** A number the user wrote, comma or point; blank or unreadable: not a criterion. */
function letto(scritto: string): number | null {
  const s = scritto.trim().replace(",", ".").replace("\u2212", "-")
  if (s === "") return null
  const n = Number(s)
  return Number.isFinite(n) ? n : null
}

/** The query of a list from the Criteri: what the user chose, nothing derived. */
export function domanda(
  c: Criteri,
  quale: NonNullable<ListQuery["which"]>,
  limite: number,
): ListQuery {
  const altri = Object.fromEntries(CAMPI_ALTRI.map((k) => [k, letto(c.altri[k])]))
  return {
    which: quale,
    order: c.ord,
    limit: limite,
    altitude_deg: c.alt,
    duration_min: c.dur,
    moon: c.luna,
    direction: c.dir,
    kind: c.tipi,
    catalogue: c.cats,
    archive: c.arch,
    constellation: c.cost || null,
    ...altri,
  }
}

/** How many "Altri criteri" are written (CieloCriteri "Altri criteri , n"). */
export function altriScritti(c: Criteri): number {
  return CAMPI_ALTRI.filter((k) => letto(c.altri[k]) !== null).length + (c.cost ? 1 : 0)
}

/** The Criteri's one line under the list (Planner v84 874), without the Moon's degrees. */
export function riassunto(c: Criteri, alt: number, durataScritta: string): string {
  const parti = [t("planner.criteria.summary", { alt: gradi(alt), durata: durataScritta })]
  parti.push(
    c.luna === "none"
      ? t("planner.criteria.summary.moonNone")
      : t("planner.criteria.summary.moon", {
          banda: t(
            ({ broad: "band.broad", oiii: "band.oiii", narrow: "band.narrow" } as const)[c.luna],
          ),
        }),
  )
  if (c.dir.length)
    parti.push(
      t("planner.criteria.summary.toward", {
        dir: c.dir.map((d) => t(`unit.dir.${d}` as Chiave)).join(", "),
      }),
    )
  if (c.tipi.length) parti.push(c.tipi.map((k) => t(`planner.kind.${k}` as Chiave)).join(", "))
  if (c.cats.length) parti.push(c.cats.map(nomeDelCatalogo).join(", "))
  if (c.arch !== "all")
    parti.push(
      t(c.arch === "never" ? "planner.criteria.summary.never" : "planner.criteria.summary.shot"),
    )
  const n = altriScritti(c)
  if (n) parti.push(t("planner.criteria.summary.others", { n }))
  return parti.join(" \u00b7 ")
}

// [T] Planner v84 886: the catalogues' own names, never translated
const CATALOGHI: Record<string, string> = { messier: "Messier", ngc: "NGC", ic: "IC", sh2: "Sh2" }

// a catalogue's own name (Messier, NGC, IC, Sh2), or "other"
export function nomeDelCatalogo(k: string): string {
  return CATALOGHI[k] ?? t("planner.criteria.catalogue.other")
}
