import { PUNTO } from "./ArchivioDati"
import type { components } from "./api/schema"
import { pc } from "./componenti/disegno"
import type { Esito } from "./componenti/Pillola"
import { tintaDi } from "./MisureDati"
import {
  type Chiave,
  decimali,
  giornoDelMese,
  giornoEMese,
  giornoENumero,
  giornoMeseAnno,
  meseEAnno,
  meseIso,
  nessunaDurata,
  nomeDelMese,
  numero,
  oreEMinuti,
  oreOSenzaDurata,
  t,
  annoIso,
  giornoIso,
  numeroDelMese,
  maiuscola,
  unite,
} from "./i18n"

// A project in the Progetti list: object, rig, group, hours against goals, season, tonight.
export type Riga = components["schemas"]["ProjectRow"]
// One project's card: the row with its filters, nights, months and medians.
export type Scheda = components["schemas"]["ProjectDetail"]
// The Progetti group a project falls in: running, waiting, stalled, or finished.
export type Gruppo = Riga["group"]
// The order inside a group: last night first, most missing first, or by name.
export type Ordine = "data" | "manca" | "nome"

// [T] Progetti.dc.html `GR` (189): the groups in the board's order; Sistema solare, last, has rows of
// its own (ProgettiSolari)
export const GRUPPI: readonly Gruppo[] = ["running", "waiting", "stalled", "finished"]

// title of each project group: running, waiting, stalled, finished
export const NOME_GRUPPO: Record<Gruppo, Chiave> = {
  running: "ui.word.inProgress",
  waiting: "ui.word.waiting",
  stalled: "projects.group.stalled",
  finished: "projects.group.finished",
}
// text of a project group with no projects
export const VUOTO_GRUPPO: Record<Gruppo, Chiave> = {
  running: "projects.group.running.empty",
  waiting: "projects.group.waiting.empty",
  stalled: "projects.group.stalled.empty",
  finished: "projects.group.finished.empty",
}
// project list orders: by date, by what is missing, by name
export const ORDINI: [Ordine, Chiave][] = [
  ["data", "projects.order.date"],
  ["manca", "projects.order.missing"],
  ["nome", "ui.word.name"],
]

/** The page's line under its title: how many projects, how many running; `solari`: the bodies. */
export function sottotitoloDeiProgetti(progetti: Riga[], solari = 0): string {
  const corso = numero(progetti.filter((p) => p.group === "running").length)
  const n = progetti.length + solari
  return n === 1 ? t("projects.sub.one", { corso }) : t("projects.sub", { n: numero(n), corso })
}

/** The project's name: the user's, or its object. */
export const nomeDi = (p: Riga): string => p.name ?? p.object_name

/** "1 anno e 5 mesi", from the whole months the API counted. */
export function durataDi(mesi: number): string {
  const anni = Math.floor(mesi / 12)
  const resto = mesi % 12
  const m =
    resto === 0 ? "" : resto === 1 ? t("unit.months.one") : t("unit.months", { n: numero(resto) })
  if (anni === 0) return m || t("projects.months.lessThanOne")
  const a = anni === 1 ? t("projects.years.one") : t("projects.years.many", { n: numero(anni) })
  return m ? t("projects.yearsAndMonths", { anni: a, mesi: m }) : a
}

/** The list row's state line (Progetti.dc.html `statoDi`, 191). */
export function statoDi(p: Riga): string {
  // [T] Progetti.dc.html 191: nato da "In corso" dopo la prima scansione, obiettivo vuoto
  if (p.origin === "first_reading" && p.goal_s === null) return t("projects.row.fromReading")
  switch (p.group) {
    case "running":
      if (p.goal_reached) return t("projects.row.reached")
      if (p.next_night === null) return t("projects.row.noNight")
      return t("projects.row.next", {
        giorno: giornoENumero(p.next_night.night_date, true),
        ore: oreEMinuti(p.next_night.visible_s),
      })
    case "waiting":
      return p.back_month === null
        ? t("projects.row.never")
        : t("projects.row.back", { mese: nomeDelMese(p.back_month) })
    case "stalled":
      return t("projects.row.stalled", { durata: durataDi(p.stalled?.for_months ?? 0) })
    case "finished":
      return t("projects.row.finished", { data: giornoMeseAnno(giornoIso(p.finished_at ?? "")) })
  }
}

/** The right column's small line (`subDi`, 201). */
export function sottoDi(p: Riga): string {
  const sotto =
    p.goal_s === null
      ? t("planner.crea.noGoal")
      : p.over_s > 0
        ? t("projects.row.over", { ore: oreEMinuti(p.over_s) })
        : t("projects.row.of", { ore: oreEMinuti(p.goal_s) })
  // all frames untimed: the hours beside already say "senza durata"
  return nessunaDurata(p.done_s, p.untimed) ? sotto : conSenzaDurata(sotto, p.untimed)
}

/** A text with its frames without a duration after it, as the Archive says them (#141). */
const conSenzaDurata = (testo: string, senza: number): string =>
  senza > 0 ? testo + PUNTO + t("unit.untimed", { n: numero(senza) }) : testo

/** A filter's done hours with its untimed frames after them; all untimed: "senza durata" (#141). */
export const fatteDi = (secondi: number, senza: number): string =>
  nessunaDurata(secondi, senza) ? t("state.untimed") : conSenzaDurata(oreEMinuti(secondi), senza)

/** Hours the N.I.N.A. plugin announced and no scan read, beside the done ones and never added to
 *  them (notte-col-plugin.md par. 2): "1 h 30 provvisorie", "20 min non trovati"; empty: none. */
export function annunciateDi(p: Pick<Riga, "provisional_s" | "not_found_s">): {
  provvisorie: string
  nonTrovate: string
} {
  const detta = (secondi: number, inOre: Chiave, inMinuti: Chiave): string => {
    if (!(secondi > 0)) return ""
    const ore = oreEMinuti(secondi)
    return t(ore.endsWith("min") ? inMinuti : inOre, { ore })
  }
  return {
    provvisorie: detta(p.provisional_s, "projects.provisional", "projects.provisional.minutes"),
    nonTrovate: detta(p.not_found_s, "projects.notFound", "projects.notFound.minutes"),
  }
}

/** The nights not found, each with its filters: "Ha e OIII, notte del 20 settembre; ...". */
export const nottiNonTrovate = (notti: Scheda["not_found"]): string =>
  notti
    .map((n) => {
      const filtri = unite(n.filters.map((f) => f.filter_name ?? t("ui.word.noFilter")))
      return n.night_date === null
        ? filtri
        : t("projects.notFound.night", { filtri, data: giornoDelMese(n.night_date) })
    })
    .join("; ")

/** The ring's text: the percentage, a tick from the goal on, a dash without one. */
export const anelloDi = (p: Pick<Riga, "done_pct" | "goal_reached">): string =>
  p.done_pct === null ? "—" : p.goal_reached ? "✓" : `${numero(p.done_pct)}%` // glifo-ok: segni della tavola

/** The ring's colour per group (`RC`, 199). */
export const COLORE_ANELLO: Record<Gruppo, string> = {
  running: "var(--anello)",
  waiting: "var(--tenue)",
  stalled: "var(--avviso)",
  finished: "var(--buono-testo)",
}

/** The ring as a conic fill: the group's colour over the track. */
export function riempimento(p: Riga): string {
  const pct = Math.min(100, p.done_pct ?? 0)
  return `conic-gradient(${COLORE_ANELLO[p.group]} 0 ${pct}%, var(--traccia) ${pct}% 100%)`
}

/** Search on the name and the common name (`trova`, 214). */
export function trova(p: Riga, cerca: string): boolean {
  const q = cerca.trim().toLowerCase()
  return !q || `${nomeDi(p)} ${p.object_name} ${p.common_name ?? ""}`.toLowerCase().includes(q)
}

/** Order inside a group: last night first, most missing first, or by name. */
export function ordina(righe: Riga[], ordine: Ordine): Riga[] {
  const copia = [...righe]
  if (ordine === "nome")
    return copia.sort((a, b) => nomeDi(a).localeCompare(nomeDi(b), undefined, { numeric: true }))
  if (ordine === "manca") return copia.sort((a, b) => (b.missing_s ?? -1) - (a.missing_s ?? -1))
  return copia.sort((a, b) => (b.last_night ?? "").localeCompare(a.last_night ?? ""))
}

/** The Dashboard's two orders (Dashboard.dc.html:511): most hours done, or most exposure tonight
 *  and the earliest transit; what tonight does not know goes last. */
export type OrdineStanotte = "ore" | "stanotte"
// projects sorted by hours done, or by tonight's exposure then earliest transit
export function ordinaStanotte(righe: Riga[], ordine: OrdineStanotte): Riga[] {
  const copia = [...righe]
  if (ordine === "ore") return copia.sort((a, b) => b.done_s - a.done_s)
  const posa = (p: Riga) => p.tonight?.exposure_s ?? -1
  const transito = (p: Riga) => p.tonight?.transit ?? "\uffff"
  return copia.sort((a, b) => posa(b) - posa(a) || transito(a).localeCompare(transito(b)))
}

/** The row's filters: words, colour and share of the goal (board v139 `segs`, 193); the API's
 *  done past the goal widens it so the bar stays within 100%. */
export function filtriDi(p: Riga): { l: string; c: string; w: string }[] {
  const tutto = p.goal_s === null ? p.done_s : p.goal_s + p.over_s
  return p.bar.map((b) => ({
    l: `${b.filter_name ?? t("ui.word.noFilter")} ${oreOSenzaDurata(b.done_s, b.untimed)}`,
    c: tintaDi(b.passband ?? undefined).fondo,
    w: tutto ? pc(b.done_s, tutto) : "0%",
  }))
}

/** Day, month and year of an ISO date, or empty when there is none. */
const giornoMeseAnnoDi = (iso: string | null): string => (iso ? giornoMeseAnno(giornoIso(iso)) : "")

/** The group's pill (`GRd`, 222): sign, words, the sheet's outcome and the v76 grounds. */
export function pillolaDelGruppo(r: Riga): {
  segno: string
  testo: string
  esito: Esito
  fondo: string
  colore: string
} {
  switch (r.group) {
    case "running":
      return {
        segno: "●", // glifo-ok: segno della tavola
        testo:
          r.goal_s === null
            ? t("projects.card.running.noGoal")
            : maiuscola(t("ui.word.inProgress")),
        esito: "buona",
        fondo: "var(--buono-fondo)",
        colore: "var(--buono-testo)",
      }
    case "waiting":
      return {
        segno: "◷", // glifo-ok: segno della tavola
        testo:
          r.back_month === null
            ? t("projects.card.waiting.never")
            : t("projects.card.waiting", { mese: nomeDelMese(r.back_month) }),
        esito: "neutra",
        fondo: "var(--carta-2)",
        colore: "var(--testo)",
      }
    case "stalled":
      return {
        segno: "!",
        testo: maiuscola(
          t("projects.row.stalled", { durata: durataDi(r.stalled?.for_months ?? 0) }),
        ),
        esito: "incerta",
        fondo: "var(--incerto-fondo)",
        colore: "var(--incerto-testo)",
      }
    case "finished":
      return {
        segno: "✓", // glifo-ok: segno della tavola
        testo: maiuscola(t("projects.row.finished", { data: giornoMeseAnnoDi(r.finished_at) })),
        esito: "neutra",
        fondo: "var(--carta-2)",
        colore: "var(--testo)",
      }
  }
}

/** A project's framing in words: mosaic panels or single frame, with rotation; or none. */
export function inquadratura(r: Riga): string {
  const f = r.framing
  if (!f) return t("projects.framing.none")
  const rot = numero(Math.round(f.rotation_deg))
  return f.cols * f.rows > 1
    ? t("projects.framing", { c: numero(f.cols), r: numero(f.rows), rot })
    : t("projects.framing.single", { rot })
}

/** A row of the card: label, value, the line under it. */
export type Voce = { l: string; v: string; s?: string }

/** A running project's next night: its day and visible hours, or why there is none. */
function prossimaNotte(s: Scheda, senzaCasa: boolean): Voce {
  const l = t("projects.nights.next")
  if (senzaCasa) return { l, v: t("projects.nights.next.noSite"), s: "" }
  const n = s.next_night
  if (!n) return { l, v: t("projects.nights.next.none"), s: "" }
  return {
    l,
    v: giornoEMese(n.night_date),
    s: t("planner.season.night.v", { ore: oreEMinuti(n.visible_s) }),
  }
}

/** A waiting project's good months: when it comes back, and the rule of a good month. */
function mesiBuoni(s: Scheda, meseBuono: number | null): Voce {
  return {
    l: t("planner.season.title"),
    v:
      s.back_month === null
        ? t("projects.nights.months.never")
        : maiuscola(t("projects.row.back", { mese: nomeDelMese(s.back_month) })),
    s: meseBuono === null ? "" : t("projects.nights.months.rule", { ore: numero(meseBuono) }),
  }
}

/** The rows of "Le notti" (`notti`, 256-260): last night, then what the group says next. */
export function vociDelleNotti(s: Scheda, meseBuono: number | null, senzaCasa: boolean): Voce[] {
  const ultima = {
    l: t("projects.nights.last"),
    v: s.last_night ? giornoEMese(s.last_night) : t("projects.nights.none"),
    s: "",
  }
  const dopo: Record<Gruppo, () => Voce> = {
    running: () => prossimaNotte(s, senzaCasa),
    waiting: () => mesiBuoni(s, meseBuono),
    stalled: () => ({
      l: maiuscola(t("ui.word.stalled")),
      v: t("projects.nights.stalled.since", { durata: durataDi(s.stalled?.for_months ?? 0) }),
      s: t("projects.nights.stalled.why", { mesi: corsaDi(s) }),
    }),
    finished: () => ({
      l: maiuscola(t("ui.word.finished")),
      v: giornoMeseAnnoDi(s.finished_at),
      s: t("projects.nights.finished.byYou"),
    }),
  }
  return [ultima, dopo[s.group]()]
}

/** The months with shot nights, oldest first (YYYY-MM). */
export const mesiDelleNotti = (s: Scheda): string[] =>
  [...new Set(s.nights.map((n) => meseIso(n.night_date)))].sort()

/** The calendar's line: nights in months. */
export function sottoDelCalendario(s: Scheda, mesi: number): string {
  return t(s.nights.length === 1 ? "projects.calendar.sub.one" : "projects.calendar.sub.many", {
    n: numero(s.nights.length),
    m: mesi === 1 ? t("unit.months.one") : t("unit.months", { n: numero(mesi) }),
  })
}

/** A shot night's kind in words: broadband, mixed, narrowband. */
export const RIPRESA_DELLA_NOTTE: Record<string, Chiave> = {
  broadband: "band.broad",
  mixed: "projects.shooting.mixed",
  narrowband: "weather.word.moon.nogo",
}

// word for each sampling verdict: under, ideal, over
const CAMPIONAMENTO: Record<string, Chiave> = {
  under: "measures.sampling.under",
  ideal: "measures.sampling.ideal",
  over: "measures.sampling.over",
}

/** The three medians (`mis`, 252-255): numbers, the sampling in words; no verdict (v77 n.11). */
export function vociDelleMisure(x: Scheda["measures"]): Voce[] {
  if (!x) return []
  const fwhm = [
    x.fwhm_arcsec === null ? null : `${decimali(x.fwhm_arcsec, 1)}″`, // glifo-ok: secondi d arco
    x.fwhm_px === null ? null : `${decimali(x.fwhm_px, 1)} px`,
  ].filter(Boolean)
  return [
    {
      l: t("measure.name.fwhm"),
      v: fwhm.join(" · ") || "—", // glifo-ok: segni della tavola
      s: x.sampling ? t(CAMPIONAMENTO[x.sampling] as Chiave) : "",
    },
    {
      l: t("measure.name.eccentricity"),
      v: x.eccentricity === null ? "—" : decimali(x.eccentricity, 2), // glifo-ok: segno della tavola
      s: "",
    },
    {
      l: t("measure.name.sky_brightness"),
      v: x.sqm === null ? "—" : t("measure.unit.sqm", { v: decimali(x.sqm, 1) }), // glifo-ok: segno della tavola
      s: "",
    },
  ]
}

/** The measures card's words: the sampling under the title, the way to the Archive, or why none. */
export function misureDette(s: Scheda) {
  const x = s.measures
  return {
    sotto: x ? t("projects.measures.sub", { n: numero(x.frames) }) : null,
    archivio: `/archivio?q=${encodeURIComponent(s.object_name)}`,
    vuoto: t(s.done_s > 0 ? "projects.measures.notYet" : "projects.measures.none"),
  }
}

/** A percent the API wrote, as a bar's or a ring's part: past the goal it stays full. */
export const parte = (pct: number | null): number => Math.min(100, pct ?? 0)

/** A filter's plan under its bar (`imp`, 246): the exposure, when the plan says it. */
function pianoDelFiltro(b: Riga["bar"][number]): string {
  return b.exposure_s === null ? "" : t("projects.bar.exposure", { s: numero(b.exposure_s) })
}

/** Each filter's bar of the card (`fil`, 246-247): name, colour, part, done and goal, frames and plan. */
export function barreDelProgetto(r: Riga): {
  l: string
  c: string
  w: string
  fatte: string
  ob: string
  fr: string
  imp: string
}[] {
  return r.bar.map((b) => ({
    l: b.filter_name ?? t("ui.word.noFilter"),
    c: tintaDi(b.passband ?? undefined).fondo,
    w: `${parte(b.done_pct)}%`,
    fatte: fatteDi(b.done_s, b.untimed),
    ob: b.goal_s ? ` ${t("projects.row.of", { ore: oreEMinuti(b.goal_s) })}` : "",
    fr:
      b.goal_frames === null
        ? t("unit.frames", { n: numero(b.frames) })
        : t("projects.bar.framesOf", { n: numero(b.frames), m: numero(b.goal_frames) }),
    imp: pianoDelFiltro(b),
  }))
}

/** Each mosaic panel in words (`mos.p`, 297): name, percent, done, goal, bar part. */
export function pannelliDelMosaico(s: Scheda): {
  k: number
  l: string
  pct: string
  fatte: string
  ob: string
  w: string
}[] {
  return s.panels.map((p) => ({
    k: p.panel,
    l: t("projects.mosaic.panel", { i: numero(p.panel) }),
    pct: p.done_pct === null ? "" : `${numero(p.done_pct)}%`,
    fatte: oreOSenzaDurata(p.done_s, p.untimed),
    ob: p.goal_s === null ? "" : t("projects.row.of", { ore: oreEMinuti(p.goal_s) }),
    w: `${parte(p.done_pct)}%`,
  }))
}

/** The mosaic's grid: its columns, at most `fino` (board `gc`, 297: 4 desktop, 2 phone). */
export const colonneDelMosaico = (cols: number, fino: number): string =>
  `repeat(${Math.min(cols, fino)},minmax(0,1fr))`

/** The even share the API wrote on every panel (no panel goals of its own): the board's "a pannello". */
function quotaDelMosaico(s: Scheda): number | null {
  const prima = s.panels[0]?.goal_s ?? null
  return s.panels.every((p) => p.goal_s === prima) ? prima : null
}

/** The mosaic's line under its title: overlap, and the share of each panel when even. */
export function sottoDelMosaico(s: Scheda): string {
  const ov = numero(s.framing?.overlap_pct ?? 0)
  const quota = quotaDelMosaico(s)
  return quota === null
    ? t("projects.mosaic.sub", { ov })
    : t("projects.mosaic.sub.share", { ov, ore: oreEMinuti(quota) })
}

/** The ring's words for who listens: done over the goal, and past it. */
export function ariaDellAnello(riga: Riga, fatte: string): string {
  const ob = riga.goal_s
  if (ob === null) return t("projects.ring.aria.noGoal", { fatte })
  const pct = numero(riga.done_pct ?? 0)
  return riga.over_s > 0
    ? t("projects.ring.aria.over", {
        fatte,
        ob: oreEMinuti(ob),
        pct,
        oltre: oreEMinuti(riga.over_s),
      })
    : t("projects.ring.aria", { fatte, ob: oreEMinuti(ob), pct })
}

/** The goal under the ring: the hours, past it with the hours over, a dash without one. */
export function obiettivoDellAnello(riga: Riga): string {
  const ob = riga.goal_s
  if (ob === null) return "—" // glifo-ok: segno della tavola
  return riga.over_s > 0
    ? t("projects.ring.overGoal", { ob: oreEMinuti(ob), oltre: oreEMinuti(riga.over_s) })
    : oreEMinuti(ob)
}

/** The stalled run as the board writes it: "marzo-giugno 2026", the year once when it is one. */
export function corsaDi(p: Riga): string {
  if (!p.stalled) return ""
  const { first_month: da, last_month: a } = p.stalled
  const inizio = annoIso(da) === annoIso(a) ? nomeDelMese(numeroDelMese(da)) : meseEAnno(da)
  return t("projects.nights.stalled.range", { da: inizio, a: meseEAnno(a) })
}
