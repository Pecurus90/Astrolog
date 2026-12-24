import type { Minimo, Serie, StellaTrovata } from "./api/ricerca"
import { type Chiave, decimali, giornoDelMese, giornoMeseAnno, numero, oraDelSito, t } from "./i18n"
import { daA } from "./PianoDellaNotteDati"

/**
 * The words of the **Ricerca** section, Stanotte (board 24/12): every number and instant comes
 * written by the API, here it becomes a sentence. Nothing is counted.
 */

/** "mag 7,1-8,8 / ultimo minimo misurato nel 2011". */
export function rigaDellaStella(m: Minimo): string {
  return t("research.star", {
    da: decimali(m.mag_max, 1),
    a: decimali(m.mag_min, 1),
    anno: String(m.last_year),
  })
}

/** What keeps a proposal out: another block over it, or no time to change; empty, there is room. */
export function motivoDellEscluso(m: Minimo): string {
  if (m.clash === null) return ""
  return t(m.clash.overlap ? "research.clash" : "research.clash.change", { nome: m.clash.name })
}

/** "minimo 22:51 +- 4 min / blocco 21:05-00:35, ora fissa / altezza 58-44". */
export function rigaDellaSerie(b: Serie): string {
  const prima = b.altitude[0]?.deg ?? 0
  const ultima = b.altitude[b.altitude.length - 1]?.deg ?? 0
  return t("research.editor", {
    ora: oraDelSito(b.minimum),
    // never "+- 0": a prediction always has an error, under a minute it is not worth a digit
    err: numero(Math.max(1, Math.round(b.error_min))),
    blocco: daA(b.start, b.end),
    da: numero(Math.round(prima)),
    a: numero(Math.round(ultima)),
  })
}

/** "256 frame in V, senza dither"; a setup without a filter to name says the frames alone. */
export const frameDellaSerie = (b: Serie): string =>
  b.filter
    ? t("research.series", { n: numero(b.frames), filtro: b.filter })
    : t("research.series.bare", { n: numero(b.frames) })

// Whose the exposure is, in words.
const DA_DOVE: Record<Serie["exposure_from"], Chiave> = {
  frames: "research.exposure.frames",
  start: "research.exposure.start",
  hand: "research.exposure.hand",
}

/** Where a series' exposure comes from, and that a change holds for the night. */
export const origineDellaPosa = (b: Serie): string =>
  t(DA_DOVE[b.exposure_from], { filtro: b.filter ?? "" })

// Why a star is not there tonight.
const MANCA: Record<NonNullable<StellaTrovata["miss"]>, Chiave> = {
  no_minimum: "research.miss.no_minimum",
  day: "research.miss.day",
  low: "research.miss.low",
  base: "research.miss.base",
  flip: "research.miss.flip",
  exposure: "research.miss.exposure",
}

// Tonight's minimum of a star found: in the plan (a free one goes in at once, unless already
// done), or what is in its way.
function stanotteDi(nome: string, m: Minimo, fatta: boolean): string {
  const ora = oraDelSito(m.minimum)
  if (m.clash === null)
    return t(m.planned || !fatta ? "research.found.planned" : "research.found.tonight", {
      nome,
      ora,
    })
  return t(m.clash.overlap ? "research.found.clash" : "research.found.change", {
    ora,
    altro: m.clash.name,
  })
}

/** The answer to "Aggiungi oggetto": already done, tonight's minimum or why there is none, and the
 *  next one when tonight's cannot be shot. */
export function rispostaDellaStella(scritto: string, r: StellaTrovata): string {
  if (r.name === null) return t("research.found.none", { nome: scritto })
  const parti: string[] = []
  if (r.done) parti.push(t("research.found.done", { nome: r.name, giorno: giornoMeseAnno(r.done) }))
  if (r.tonight) parti.push(stanotteDi(r.name, r.tonight, r.done !== null))
  if (r.miss)
    parti.push(t(MANCA[r.miss], { nome: r.name, ora: r.minimum ? oraDelSito(r.minimum) : "" }))
  if (r.next)
    parti.push(
      t("research.next", { giorno: giornoDelMese(r.next.slice(0, 10)), ora: oraDelSito(r.next) }),
    )
  else if (r.miss || r.tonight?.clash) parti.push(t("research.next.none"))
  return parti.join(" ")
}

/** Whether the answer says "e' nel piano": already there, or free and going in at once. */
export const diceNelPiano = (r: StellaTrovata): boolean =>
  r.tonight !== null && (r.tonight.planned || (siAggiunge(r) && !r.done))

/** Whether the answer still holds: "e' nel piano" only while the star has its series there. */
export const valeAncora = (r: StellaTrovata, serie: Serie[]): boolean =>
  !diceNelPiano(r) || serie.some((b) => b.star_id === r.tonight?.star_id)

/** Whether the star found can be added now: its minimum is tonight, free, not planned yet. */
export const siAggiunge = (r: StellaTrovata): r is StellaTrovata & { tonight: Minimo } =>
  r.tonight !== null && !r.tonight.planned && r.tonight.clash === null

// The refusals of the page's actions that have words of their own; the others are the plan's.
export const RIFIUTO_RICERCA: Record<string, Chiave> = {
  bad_exposure: "research.exposure.refused",
}

// What a failed download says, by the service's outcome.
export const SCARICO_FALLITO = {
  unreachable: "research.list.failed.unreachable",
  limited: "research.list.failed.limited",
  refused: "research.list.failed.refused",
  bad_answer: "research.list.failed.bad_answer",
} as const satisfies Record<string, Chiave>
