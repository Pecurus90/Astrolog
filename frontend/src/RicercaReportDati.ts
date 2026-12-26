/**
 * The words of the **report** (Ricerca): counts, places and states come from the API, here they become
 * a sentence or the rows of a table; and the file a template is saved to and read from.
 */
import type {
  Attivita,
  ContiDelReport,
  Modello,
  Pagine,
  Protagonista,
  Report,
  StazioneNelReport,
} from "./api/registro"
import { type Chiave, decimali, mesiBrevi, mesiIniziali, notte, numero, t } from "./i18n"
import { ritardoDetto, secondi } from "./RicercaOggettiDati"
import { grandezza, tipoDellOrbita } from "./RicercaOrbitaDati"

/** The letters a report may have: their name, and what the browser calls them. */
export const CARATTERI: Record<Modello["letters"], { l: Chiave; famiglia: string }> = {
  outfit: { l: "research.report.letters.outfit", famiglia: "'Outfit', sans-serif" },
  jakarta: { l: "research.report.letters.jakarta", famiglia: "'Plus Jakarta Sans', sans-serif" },
  serif: { l: "research.report.letters.serif", famiglia: "georgia, serif" },
}

/** The heads of the three tables. */
export const TESTE = {
  stazioni: [
    "research.rank.station",
    "research.report.nights",
    "research.report.objects",
    "register.col.measures",
    "research.report.confirmed",
    "research.report.provisional",
    "research.report.rejected",
    "research.report.rms",
  ],
  oggetti: [
    "register.col.name",
    "register.kind",
    "research.report.nights",
    "register.col.measures",
    "register.state",
  ],
} as const satisfies Record<string, readonly Chiave[]>

/** "Casa, X99", or the code alone. */
export const nomeDellaStazione = (s: StazioneNelReport): string =>
  s.site ? `${s.site}, ${s.code}` : s.code

/** The parts of a report that can be left out, in the page's order. */
export const PARTI = [
  "activity",
  "stars",
  "precision",
  "standing",
  "stations",
  "notes",
  "objects",
] as const satisfies Modello["hidden"]

/** The four numbers of the cover, each with its word. */
export const numeriDellaCopertina = (r: Report): { k: string; n: number; l: string }[] => [
  { k: "notti", n: r.total.nights, l: t("research.report.big.nights", { n: r.total.nights }) },
  { k: "oggetti", n: r.total.objects, l: t("research.report.big.objects", { n: r.total.objects }) },
  {
    k: "misure",
    n: r.total.measures,
    l: t("research.report.big.measures", { n: r.total.measures }),
  },
  { k: "mpec", n: r.circulars.length, l: t("research.report.big.circulars") },
]

/** Under a bar: a night's day, with its month where it begins; the month's initial, with the year where
 *  it begins; or the year. */
export function nomeDellaBarra(b: Attivita["bars"][number]): string {
  if (b.month === null) return String(b.year)
  if (b.day !== null) {
    // every fifth night: more would touch
    if (b.day === 1) return `1 ${mesiBrevi()[b.month - 1]}`
    return b.day % 5 === 0 && b.day < 30 ? String(b.day) : ""
  }
  const mese = mesiIniziali()[b.month - 1] ?? ""
  return b.month === 1 ? `${mese} ${b.year}` : mese
}

// What became of its measures: one sentence when it is the same of all, else each with its count.
function esito(p: Protagonista): string | null {
  const stati = (["confirmed", "provisional", "rejected"] as const).filter((s) => p[s] > 0)
  const [solo] = stati
  if (stati.length === 1 && solo)
    return solo === "confirmed" && p.circulars.length > 0 ? null : t(`research.report.star.${solo}`)
  return t("research.report.star.mixed", {
    parti: stati.map((s) => t(`research.report.star.some.${s}`, { n: numero(p[s]) })).join(", "),
  })
}

/** How precise the places are, and what they are set against. */
export function precisioneDetta(m: NonNullable<Pagine["precision"]["summary"]>): string {
  const dati = { scarto: secondi(m.rms), n: numero(m.count), k: numero(m.others) }
  if (m.others === 0) return t("research.report.precision", dati)
  return t(
    m.others === m.count ? "research.report.precision.all" : "research.report.precision.others",
    dati,
  )
}

/** The story of an object in the period, a sentence each: what it is, how it was followed, what came
 *  of it, how good its places are. */
export function storiaDi(p: Protagonista): string[] {
  const cosa = [t(`register.kind.${p.kind}`), p.orbit && tipoDellOrbita(p.orbit)]
    .filter((x) => x !== null)
    .join(" \u00b7 ")
  const largo = p.orbit && grandezza(p.orbit)
  const quantoGrande = largo && t("research.report.star.size", { grandezza: largo })
  const quanto = t("research.report.star.followed", {
    misure: t("register.measures", { n: numero(p.measures) }),
    notti: t("research.report.count.nights", { n: numero(p.nights) }),
    quando:
      p.first === p.last
        ? t("research.report.star.on", { giorno: notte(p.first) })
        : t("research.report.star.between", { dal: notte(p.first), al: notte(p.last) }),
  })
  const dove = p.orbit?.view
    ? t("research.report.star.where", {
        terra: t("research.orbit.au", { n: decimali(p.orbit.view.earth_au, 2) }),
      })
    : null
  const dovePubblicato =
    p.circulars.length > 0
      ? t("research.report.star.published", { quali: p.circulars.join(", ") })
      : null
  const buone = p.quality
    ? t("research.report.star.quality", { scarto: secondi(p.quality.rms) })
    : null
  return [
    `${cosa.charAt(0).toUpperCase()}${cosa.slice(1)}.`,
    quantoGrande,
    quanto,
    dove,
    dovePubblicato,
    esito(p),
    buone,
  ].filter((x) => x !== null)
}

// The numbers of a row, in the order of its heads.
const conti = (c: ContiDelReport): number[] => [
  c.nights,
  c.objects,
  c.measures,
  c.confirmed,
  c.provisional,
  c.rejected,
]

/** A row a station; and the total, when they are more than one. */
export const righeDelleStazioni = (r: Report): (string | number)[][] => [
  ...r.stations.map((s) => [
    nomeDellaStazione(s),
    ...conti(s.counts),
    s.quality ? secondi(s.quality.rms) : "",
  ]),
  ...(r.stations.length > 1 ? [[t("research.report.total"), ...conti(r.total), ""]] : []),
]

/** A row an object. */
export const righeDegliOggetti = (r: Report): (string | number)[][] =>
  r.objects.map((o) => [
    o.name,
    t(`register.kind.${o.kind}`),
    o.nights,
    o.measures,
    t(`register.state.${o.state}`),
  ])

/** What is worth knowing: the circulars, what still waits, a clock that is off. */
export const daSapere = (r: Report): string[] => [
  ...(r.circulars.length > 0
    ? [
        t("research.report.circulars", {
          n: numero(r.circulars.length),
          quali: r.circulars.join(", "),
        }),
      ]
    : []),
  ...(r.total.provisional > 0
    ? [t("research.report.waiting", { n: numero(r.total.provisional) })]
    : []),
  ...r.stations.flatMap((s) =>
    s.quality?.clock_off
      ? [
          t("research.report.clock", {
            dove: nomeDellaStazione(s),
            ritardo: ritardoDetto(s.quality),
          }),
        ]
      : [],
  ),
]

/** A file as base64 text, without the head that says its type. */
export const inBase64 = (file: File): Promise<string> =>
  new Promise((fatto, fallito) => {
    const lettore = new FileReader()
    lettore.onload = () => fatto(String(lettore.result).split(",")[1] ?? "")
    lettore.onerror = () => fallito(lettore.error)
    lettore.readAsDataURL(file)
  })

/** The picture a base64 text holds; null: it is not one. */
export function daBase64(testo: string): Blob | null {
  try {
    return new Blob([Uint8Array.from(atob(testo), (c) => c.charCodeAt(0))], { type: "image/png" })
  } catch {
    return null
  }
}

/** The day an address says; null: it says none. */
export const giornoDetto = (s: string | null): string | null =>
  s && /^\d{4}-\d\d-\d\d$/.test(s) && !Number.isNaN(Date.parse(s)) ? s : null

// A colour as its field writes it.
const COLORE = /^#[0-9a-f]{6}$/
// What each field of a template may be.
const AMMESSI: Record<keyof Modello, (v: unknown) => boolean> = {
  title: (v) => typeof v === "string" && v.length <= 120,
  heading: (v) => typeof v === "string" && COLORE.test(v),
  accent: (v) => typeof v === "string" && COLORE.test(v),
  letters: (v) => Object.keys(CARATTERI).includes(String(v)),
  hidden: (v) => Array.isArray(v) && v.every((x) => (PARTI as readonly unknown[]).includes(x)),
  logo: (v) => v === null || (typeof v === "string" && daBase64(v) !== null),
}

// What a field a file leaves out is.
const VUOTI: Record<string, unknown> = { title: "", logo: null, hidden: [] }

/** The template a file holds: its fields and no more, each checked before it is shown, since the
 *  file may be anyone's. Null: it is not one. */
export function modelloLetto(testo: string): Modello | null {
  let letto: unknown
  try {
    letto = JSON.parse(testo)
  } catch {
    return null
  }
  if (typeof letto !== "object" || letto === null) return null
  const campi = Object.fromEntries(
    Object.keys(AMMESSI).map((k) => [k, (letto as Record<string, unknown>)[k] ?? VUOTI[k]]),
  )
  const buono = Object.entries(AMMESSI).every(([k, va]) => va(campi[k]))
  return buono ? (campi as unknown as Modello) : null
}
