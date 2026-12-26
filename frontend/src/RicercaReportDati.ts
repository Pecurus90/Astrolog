/**
 * The words of the **report** (Ricerca): counts, places and states come from the API, here they become
 * a sentence or the rows of a table; and the file a template is saved to and read from.
 */
import type { ContiDelReport, Modello, Report, StazioneNelReport } from "./api/registro"
import { type Chiave, numero, t } from "./i18n"
import { ritardoDetto, secondi } from "./RicercaOggettiDati"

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
  ],
  qualita: [
    "research.rank.station",
    "research.report.positions",
    "research.report.rms",
    "research.quality.clock",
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

/** The report in one sentence. */
export const frase = (c: ContiDelReport): string =>
  t("research.report.sentence", {
    notti: t("research.report.count.nights", { n: numero(c.nights) }),
    oggetti: t("research.stats.objects", { n: numero(c.objects) }),
    misure: t("register.measures", { n: numero(c.measures) }),
    confermate: t("research.report.count.confirmed", { n: numero(c.confirmed) }),
  })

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
  ...r.stations.map((s) => [nomeDellaStazione(s), ...conti(s.counts)]),
  ...(r.stations.length > 1 ? [[t("research.report.total"), ...conti(r.total)]] : []),
]

/** How good the places of each station are, of those with enough to tell. */
export const righeDellaQualita = (r: Report): (string | number)[][] =>
  r.stations.flatMap((s) =>
    s.quality
      ? [[nomeDellaStazione(s), s.quality.count, secondi(s.quality.rms), ritardoDetto(s.quality)]]
      : [],
  )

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
  logo: (v) => v === null || (typeof v === "string" && daBase64(v) !== null),
}

/** The template a file holds: its five fields and no more, each checked before it is shown, since the
 *  file may be anyone's. Null: it is not one. */
export function modelloLetto(testo: string): Modello | null {
  let letto: unknown
  try {
    letto = JSON.parse(testo)
  } catch {
    return null
  }
  if (typeof letto !== "object" || letto === null) return null
  const { title = "", heading, accent, letters, logo = null } = letto as Record<string, unknown>
  const campi = { title, heading, accent, letters, logo }
  const buono = Object.entries(AMMESSI).every(([k, va]) => va(campi[k as keyof Modello]))
  return buono ? (campi as Modello) : null
}
