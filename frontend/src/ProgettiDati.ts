import { PUNTO } from "./ArchivioDati"
import type { components } from "./api/schema"
import {
  giornoENumero,
  giornoMeseAnno,
  meseEAnno,
  nessunaDurata,
  nomeDelMese,
  numero,
  oreEMinuti,
  t,
  annoIso,
  giornoIso,
  numeroDelMese,
} from "./i18n"

// A project in the Progetti list: object, rig, group, hours against goals, season, tonight.
export type Riga = components["schemas"]["ProjectRow"]
// The Progetti group a project falls in: running, waiting, stalled, or finished.
export type Gruppo = Riga["group"]
// The order inside a group: last night first, most missing first, or by name.
export type Ordine = "data" | "manca" | "nome"

// [T] Progetti.dc.html `GR` (189): the groups in the board's order; Sistema solare comes with 45.1
export const GRUPPI: readonly Gruppo[] = ["running", "waiting", "stalled", "finished"]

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

/** The ring's text: the percentage, a tick from the goal on, a dash without one. */
export const anelloDi = (p: Riga): string =>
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

/** The stalled run as the board writes it: "marzo-giugno 2026", the year once when it is one. */
export function corsaDi(p: Riga): string {
  if (!p.stalled) return ""
  const { first_month: da, last_month: a } = p.stalled
  const inizio = annoIso(da) === annoIso(a) ? nomeDelMese(numeroDelMese(da)) : meseEAnno(da)
  return t("projects.nights.stalled.range", { da: inizio, a: meseEAnno(a) })
}
