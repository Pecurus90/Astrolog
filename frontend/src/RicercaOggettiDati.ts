/**
 * The words of the **register** (Ricerca, tab Oggetti): counts, nights and magnitudes come from the
 * API, here they become a sentence, a row or a line of CSV. Searching and sorting are the reader's.
 */
import type { OggettoAperto, OggettoMisurato, QualitaDeiPosti, StatoMisura } from "./api/registro"
import type { Esito } from "./componenti/Pillola"
import { csv } from "./csv"
import { type Chiave, decimali, notte, numero, t } from "./i18n"

/** What an object is, in the order of the pills. */
export const TIPI = ["asteroid", "comet", "star"] as const
/** What became of its measures, in the order of the pills. */
export const STATI = ["confirmed", "provisional", "rejected"] as const
/** The look of each state's pill. */
export const ESITO_DELLO_STATO: Record<StatoMisura, Esito> = {
  confirmed: "buona",
  provisional: "incerta",
  rejected: "non adatta",
}

/** `0,31` with its sign for arcseconds. */
export const secondi = (v: number): string => `${decimali(v, 2)}\u2033`
/** The look of how good some places are. */
export const ESITO_DELLA_QUALITA: Record<QualitaDeiPosti["grade"], Esito> = {
  good: "buona",
  fair: "incerta",
  poor: "non adatta",
}

/** A number with its plus written: it leans one way or the other. */
export const conSegno = (v: number, scritto: (n: number) => string): string =>
  (v > 0 ? "+" : "") + scritto(v)

/** How late the clock is, with its own error; or that what was measured is too slow to tell. */
export const ritardoDetto = (q: QualitaDeiPosti): string =>
  q.clock_s === null || q.clock_unsure_s === null
    ? t("research.measures.clock.slow")
    : t("research.measures.clock.value", {
        ritardo: conSegno(q.clock_s, (n) => decimali(n, 1)),
        errore: decimali(q.clock_unsure_s, 1),
      })

// The look of the clock, and what goes with how late it is.
function orologio(q: QualitaDeiPosti): { e: Esito; v: string } {
  const ritardo = ritardoDetto(q)
  if (q.clock_s === null) return { e: "neutra", v: ritardo }
  return q.clock_off
    ? { e: "incerta", v: t("research.quality.clock.off", { ritardo }) }
    : { e: "buona", v: t("research.quality.clock.fine", { ritardo }) }
}

/** What the places of an object say of their quality, a sentence each with its look. */
export const qualitaDetta = (q: QualitaDeiPosti): { e: Esito; k: Chiave; v: string }[] => [
  {
    e: ESITO_DELLA_QUALITA[q.grade],
    k: "research.measures.residuals",
    v:
      t("research.quality.residuals.value", { scarto: secondi(q.rms), n: numero(q.count) }) +
      (q.others > 0 ? `, ${t("research.measures.compared", { n: numero(q.others) })}` : ""),
  },
  { k: "research.quality.clock", ...orologio(q) },
]

/** What the list is looked at by: words, kind and state; null: any. */
export interface Criteri {
  testo: string
  tipo: OggettoMisurato["kind"] | null
  stato: StatoMisura | null
  /** With the ones the user put away. */
  archiviati: boolean
}
/** No criterion at all. */
export const NESSUN_CRITERIO: Criteri = { testo: "", tipo: null, stato: null, archiviati: false }

/** Three names, and how many more. */
export const nomiInBreve = (nomi: readonly string[]): string =>
  nomi.slice(0, 3).join(", ") +
  (nomi.length > 3 ? ` ${t("research.sent.more", { n: numero(nomi.slice(3).length) })}` : "")

/** The columns that sort the list. */
export type Colonna = "name" | "kind" | "measures" | "first" | "last" | "mag" | "quality" | "state"
/** The column that sorts, and which way. */
export interface Ordine {
  colonna: Colonna
  giu: boolean
}

/** A magnitude as it was measured: up to three decimals, the zeros at the end not written. */
export const magnitudine = (m: number): string => numero(Math.round(m * 1000) / 1000)

/** "17,9-18,4 G", "18,2 G": the brightest and the faintest in the last band; null: never seen. */
export function magnitudini(o: OggettoMisurato): string | null {
  if (o.mag_min === null || o.mag_max === null) return null
  const da = decimali(o.mag_min, 1)
  const a = decimali(o.mag_max, 1)
  return `${da === a ? da : `${da}\u2013${a}`} ${o.band ?? ""}`.trim()
}

/** "8 misure in 2 notti, dal 2 nov al 18 nov": the window's first line. */
export function rigaDellOggetto(o: OggettoMisurato): string {
  const misure = t("register.measures", { n: numero(o.measures) })
  if (o.first_night === null || o.last_night === null) return misure
  if (o.nights === 1) return t("register.line.one", { misure, giorno: notte(o.first_night) })
  return t("register.line.many", {
    misure,
    notti: numero(o.nights),
    da: notte(o.first_night),
    a: notte(o.last_night),
  })
}

// A name as it is looked for: "2026 xa912" finds "2026 XA912", spaced or not.
const cercato = (s: string) => s.replace(/\s/g, "").toUpperCase()

/** The objects that match, by any of their names. */
export function filtrati(oggetti: readonly OggettoMisurato[], c: Criteri): OggettoMisurato[] {
  const testo = cercato(c.testo)
  return oggetti.filter(
    (o) =>
      (c.archiviati || !o.marks.archived) &&
      (c.tipo === null || o.kind === c.tipo) &&
      (c.stato === null || o.state === c.stato) &&
      [o.name, ...o.names, o.own_names].some((n) => cercato(n).includes(testo)),
  )
}

// What each column sorts by.
const CHIAVE: Record<Colonna, (o: OggettoMisurato) => string | number | null> = {
  name: (o) => o.name,
  kind: (o) => o.kind,
  measures: (o) => o.measures,
  first: (o) => o.first_night,
  last: (o) => o.last_night,
  mag: (o) => o.mag_min,
  quality: (o) => o.quality?.rms ?? null,
  state: (o) => o.state,
}

/** The objects by a column; who has nothing there stays last, both ways. */
export function ordinati(oggetti: readonly OggettoMisurato[], { colonna, giu }: Ordine) {
  const di = CHIAVE[colonna]
  const verso = giu ? -1 : 1
  return [...oggetti].sort((x, y) => {
    const a = di(x)
    const b = di(y)
    if (a === null || b === null) return Number(a === null) - Number(b === null)
    if (typeof a === "number" && typeof b === "number") return verso * (a - b)
    return verso * String(a).localeCompare(String(b), undefined, { numeric: true })
  })
}

/** The objects as CSV. */
export const inCsv = (oggetti: readonly OggettoMisurato[]): Blob =>
  csv(
    [
      "name",
      "other_names",
      "kind",
      "measures",
      "first_night",
      "last_night",
      "mag_min",
      "mag_max",
      "band",
      "state",
      "note",
    ],
    oggetti.map((o) => [
      o.name,
      [...o.names, o.own_names].filter(Boolean).join("; "),
      o.kind,
      o.measures,
      o.first_night,
      o.last_night,
      o.mag_min,
      o.mag_max,
      o.band,
      o.state,
      o.note,
    ]),
  )

/** The rows of the window's data, those with something to say. */
export function datiDellOggetto({
  object: o,
  measures,
}: OggettoAperto): { k: Chiave; v: string }[] {
  const diverse = (v: (string | null)[]) => [...new Set(v.filter((x) => x !== null))].join(", ")
  const stati = STATI.filter((s) => o.states[s] > 0).map(
    (s) =>
      `${numero(o.states[s])} ${t(`register.state.${s}${o.states[s] === 1 ? "" : ".many"}`).toLowerCase()}`,
  )
  const righe: { k: Chiave; v: string | null }[] = [
    { k: "register.data.names", v: o.names.join(", ") },
    { k: "register.data.mag", v: magnitudini(o) },
    { k: "register.data.states", v: stati.join(", ") },
    { k: "register.data.published", v: diverse(measures.map((m) => m.published_in)) },
    {
      k: "register.data.rejected",
      v: diverse(measures.map((m) => (m.state === "rejected" ? m.said : null))),
    },
  ]
  return righe.flatMap(({ k, v }) => (v ? [{ k, v }] : []))
}

/** Where the object is described: the Center and the JPL, or the AAVSO's index of variables. */
export function collegamenti(o: OggettoMisurato): { l: string; href: string }[] {
  // "(3202)" is looked for as "3202", "73P-B" as it is
  const nome = encodeURIComponent(o.name.replace(/[()]/g, ""))
  if (o.kind === "star")
    return [{ l: "VSX", href: `https://vsx.aavso.org/index.php?view=results.get&ident=${nome}` }]
  return [
    { l: "MPC", href: `https://minorplanetcenter.net/db_search/show_object?object_id=${nome}` },
    { l: "JPL", href: `https://ssd.jpl.nasa.gov/tools/sbdb_lookup.html#/?sstr=${nome}` },
  ]
}
