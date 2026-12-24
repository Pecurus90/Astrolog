import type { InMoto, Minimo, Proposto, Serie, StellaTrovata } from "./api/ricerca"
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

/** The two families of kinds the page lets one tick, with the kinds of each. */
export const FAMIGLIE = {
  binarie: { l: "research.kind.binaries", kinds: ["minimo"] },
  mobili: { l: "research.kind.moving", kinds: ["neo", "cometa"] },
} as const satisfies Record<string, { l: Chiave; kinds: readonly string[] }>
/** A family of kinds. */
export type Famiglia = keyof typeof FAMIGLIE
/** Every family, in the page's order. */
export const TUTTE: readonly Famiglia[] = ["binarie", "mobili"]

/** The families of the address (`?tipi=mobili`): none written, all of them. */
export function famiglieDette(scritto: string | null): Famiglia[] {
  if (scritto === null) return [...TUTTE]
  const dette = scritto.split(",")
  return TUTTE.filter((f) => dette.includes(f))
}

// [T] Ricerca 24/12 `alt`: percent of the block per degree, the curve stays under the words
export const SCALA_ALTEZZA = 0.7
/** The kinds' tints of the sheet. */
export const TINTA_IN_MOTO: Record<InMoto["kind"], string> = {
  neo: "var(--tipo-neo)",
  cometa: "var(--tipo-cometa)",
}
// The kinds' names in a line.
const TIPO: Record<InMoto["kind"], Chiave> = {
  neo: "research.moving.neo",
  cometa: "research.moving.comet",
}

/** "cometa / mag 14,9 / 1,9"/min". */
export function rigaDellOggetto(m: Proposto): string {
  const parti = [t(TIPO[m.kind])]
  if (m.magnitude !== null) parti.push(t("research.moving.mag", { mag: decimali(m.magnitude, 1) }))
  parti.push(t("research.moving.rate", { moto: decimali(m.rate_arcsec_min, 1) }))
  return parti.join(" \u00b7 ")
}

/** Already shot, why it is worth it, or what must not leave the page; empty: nothing to say. */
export function notaDellOggetto(m: Proposto): string {
  const note = []
  if (m.done !== null) note.push(t("research.moving.done", { giorno: giornoDelMese(m.done) }))
  if (m.source === "neocp") note.push(t("research.moving.toConfirm"))
  if (m.wanted && note.length === 0) note.push(t("research.moving.wanted"))
  return note.join(" ")
}

/** Tonight's NEO or comet by name or title, else by a part of the title ("2P", "Encke"); the first
 *  of the list when more share it; null: none has it. */
export function inMotoDetto(scritto: string, stanotte: readonly Proposto[]): Proposto | null {
  const detto = scritto.toLowerCase()
  // a letter alone is the comet's kind ("C/"), not a name
  const parti = (m: Proposto) => m.title.split(/[/()]/).filter((p) => p.trim().length > 1)
  const dice = (nomi: string[]) => nomi.some((n) => n.trim().toLowerCase() === detto)
  return (
    stanotte.find((m) => dice([m.name, m.title])) ?? stanotte.find((m) => dice(parti(m))) ?? null
  )
}

/** What the page answers of a NEO or a comet looked for: in the plan, or no room left. */
export const rispostaInMoto = (m: Proposto): string =>
  t(m.planned ? "research.moving.planned" : "research.moving.noRoomFor", {
    nome: m.title,
  })

/** "blocco 21:05-22:05 / altezza 58-44 / 1,9"/min". */
export function rigaDelMobile(b: InMoto): string {
  return t("research.moving.editor", {
    blocco: daA(b.start, b.end),
    da: numero(Math.round(b.altitude[0]?.deg ?? 0)),
    a: numero(Math.round(b.altitude[b.altitude.length - 1]?.deg ?? 0)),
    moto: decimali(b.rate_arcsec_min, 1),
  })
}

/** "256 frame in V, senza dither"; a setup without a filter to name says the frames alone. */
export const frameDellaSerie = (b: Serie | InMoto): string =>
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
export const origineDellaPosa = (b: Serie | InMoto): string =>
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
  no_room: "research.refused.noRoom",
  not_up: "research.refused.notUp",
}

// The same for the NEOs and comets.
export const SCARICO_IN_MOTO_FALLITO = {
  unreachable: "research.moving.failed.unreachable",
  limited: "research.moving.failed.limited",
  refused: "research.moving.failed.refused",
  bad_answer: "research.moving.failed.bad_answer",
} as const satisfies Record<string, Chiave>

// What a failed download says, by the service's outcome.
export const SCARICO_FALLITO = {
  unreachable: "research.list.failed.unreachable",
  limited: "research.list.failed.limited",
  refused: "research.list.failed.refused",
  bad_answer: "research.list.failed.bad_answer",
} as const satisfies Record<string, Chiave>
