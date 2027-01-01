import type {
  Campagna,
  CampagnaDaFare,
  DaVisitare,
  InMoto,
  Minimo,
  PianoRicerca,
  Proposto,
  Serie,
  StellaTrovata,
  Supernova,
  SupernovaDaFare,
  Visita,
} from "./api/ricerca"
import {
  type Chiave,
  decimali,
  giornoDelMese,
  giornoMeseAnno,
  numero,
  oraDelSito,
  t,
  unite,
} from "./i18n"
import { type Asse, daA, larghezza, quota } from "./PianoDellaNotteDati"

// [T] minutes a planet must be early or late for its row to say so
const OC_DETTO_MIN = 5

/**
 * The words of the **Ricerca** section, Stanotte (board 24/12): every number and instant comes
 * written by the API, here it becomes a sentence. Nothing is counted.
 */

// An event's name in a sentence, by its kind.
const EVENTO: Record<Serie["kind"], Chiave> = {
  minimo: "research.event.minimum",
  transito: "research.event.transit",
}

/** The dashed line's and the curve's tint, by kind (the sheet's). */
export const TINTA_DELL_EVENTO: Record<Serie["kind"], string> = {
  minimo: "var(--tipo-ecl)",
  transito: "var(--tipo-exo)",
}

/** "minimo 22:51" or "transito 22:51", as the block says it. */
export const oraDellEvento = (b: Serie): string =>
  t("research.block.minimum", { evento: t(EVENTO[b.kind]), ora: oraDelSito(b.minimum) })

/** The block said whole: who, what and when, from when to when. */
export const etichettaDellaSerie = (b: Serie): string =>
  t("research.block.aria", {
    nome: b.name,
    evento: t(EVENTO[b.kind]),
    ora: oraDelSito(b.minimum),
    da: oraDelSito(b.start),
    a: oraDelSito(b.end),
  })

/** "minimo 22:51 / binaria a eclisse", or "transito 22:51 / dalle 21:20 alle 00:20". */
export const quandoCade = (m: Minimo): string =>
  m.planet === null
    ? t("research.minimum", { ora: oraDelSito(m.minimum) })
    : t("research.transit", {
        ora: oraDelSito(m.minimum),
        da: oraDelSito(m.first),
        a: oraDelSito(m.last),
      })

// How much ExoClock wants a planet.
const PRIORITA: Record<NonNullable<Minimo["planet"]>["priority"], Chiave> = {
  alert: "research.priority.alert",
  high: "research.priority.high",
  medium: "research.priority.medium",
  low: "research.priority.low",
  unfollowed: "research.priority.unfollowed",
}

/** What a planet's row adds: already shot, found early or late, the telescope it takes. */
export function noteDelPianeta(m: Minimo): string[] {
  const p = m.planet
  if (p === null) return []
  const note: string[] = []
  if (m.done !== null) note.push(t("research.moving.done", { giorno: giornoDelMese(m.done) }))
  const min = Math.round(Math.abs(p.oc_min))
  // under a few minutes the block does not change: nothing to say
  if (min >= OC_DETTO_MIN)
    note.push(
      t(p.oc_min > 0 ? "research.planet.late" : "research.planet.early", { min: numero(min) }),
    )
  if (!p.aperture_known)
    note.push(t("research.planet.aperture", { mm: numero(Math.ceil(p.aperture_mm)) }))
  return note
}

/** "mag 7,1-8,8 / ultimo minimo misurato nel 2011", or what ExoClock says of a planet. */
export function rigaDellaStella(m: Minimo): string {
  if (m.planet !== null)
    return t("research.planet", {
      priorita: t(PRIORITA[m.planet.priority]),
      prof: decimali(m.planet.depth_mmag, 1),
      mag: decimali(m.mag_max, 1),
    })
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
    evento: t(EVENTO[b.kind]),
    ora: oraDelSito(b.minimum),
    // never "+- 0": a prediction always has an error, under a minute it is not worth a digit
    err: numero(Math.max(1, Math.round(b.error_min))),
    blocco: daA(b.start, b.end),
    da: numero(Math.round(prima)),
    a: numero(Math.round(ultima)),
  })
}

/** The families of kinds the page lets one tick, with the kinds of each. */
export const FAMIGLIE = {
  binarie: { l: "research.kind.binaries", kinds: ["minimo"] },
  pianeti: { l: "research.kind.planets", kinds: ["transito"] },
  variabili: { l: "research.kind.variables", kinds: ["variabile"] },
  campagne: { l: "research.kind.campaigns", kinds: ["campagna"] },
  supernove: { l: "research.kind.supernovae", kinds: ["supernova"] },
  mobili: { l: "research.kind.moving", kinds: ["neo", "cometa"] },
} as const satisfies Record<string, { l: Chiave; kinds: readonly string[] }>
/** A family of kinds. */
export type Famiglia = keyof typeof FAMIGLIE
/** Every family, in the page's order. */
export const TUTTE: readonly Famiglia[] = [
  "binarie",
  "pianeti",
  "variabili",
  "campagne",
  "supernove",
  "mobili",
]

/** The families of the address (`?tipi=mobili`): none written, all of them. */
export function famiglieDette(scritto: string | null): Famiglia[] {
  if (scritto === null) return [...TUTTE]
  const dette = scritto.split(",")
  return TUTTE.filter((f) => dette.includes(f))
}

// [T] Ricerca 24/12 `alt`: percent of the block per degree, the curve stays under the words
export const SCALA_ALTEZZA = 0.7
/** A block that stands at any hour: it may be dragged. */
export type Libero = InMoto | Visita | Campagna | Supernova

// [T] Under this share of the track, some 30 px, a block is a thin bar with its name alone: visits
// of five minutes stand a quarter of an hour apart
export const CORTO_PCT = 4
// [T] What a thin bar takes of the track, 10 px of some 700: closer than this, two would overlap
const BARRA_PCT = 1.4
// The rows the sheet has: a third of the track still holds a short name.
const FILE = 3

/** The row of each thin bar, "1-3" the first of three: those too close share the track's height. */
export function fileDeiCorti(liberi: Libero[], asse: Asse): Map<string, string> {
  const corti = liberi
    .filter((b) => larghezza(b.start, b.end, asse) < CORTO_PCT)
    .map((b) => ({ id: b.id, da: quota(b.start, asse), a: quota(b.end, asse) }))
    .sort((x, y) => x.da - y.da)
  const out = new Map<string, string>()
  let vicini: { id: string; n: number }[] = []
  let fine: number[] = [] // where each row of the group is free again
  for (const { id, da, a } of corti) {
    if (fine.every((f) => f <= da)) {
      vicini = []
      fine = []
    }
    let n = fine.findIndex((f) => f <= da)
    if (n < 0) n = fine.length < FILE ? fine.length : fine.indexOf(Math.min(...fine))
    fine[n] = Math.max(a, da + BARRA_PCT)
    vicini.push({ id, n })
    for (const v of vicini) out.set(v.id, `${v.n + 1}-${fine.length}`)
  }
  return out
}

/** The kinds' tints of the sheet. */
export const TINTA_LIBERI: Record<Libero["kind"], string> = {
  variabile: "var(--tipo-var)",
  campagna: "var(--tipo-aavso)",
  supernova: "var(--tipo-sn)",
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

// The hours of a block and its altitude at the two ends.
const bloccoEAltezza = (b: Libero) => ({
  blocco: daA(b.start, b.end),
  da: numero(Math.round(b.altitude[0]?.deg ?? 0)),
  a: numero(Math.round(b.altitude[b.altitude.length - 1]?.deg ?? 0)),
})

/** "blocco 21:05-22:05 / altezza 58-44 / 1,9"/min". */
export const rigaDelMobile = (b: InMoto): string =>
  t("research.moving.editor", { ...bloccoEAltezza(b), moto: decimali(b.rate_arcsec_min, 1) })

/** How a block that may be dragged is called: whole, or as its list writes it. */
export const nomeDi = (b: Libero): string => ("title" in b ? b.title : b.name)

// How the VSX's types are called.
const TIPO_DI_VARIABILE: Record<DaVisitare["type"], Chiave> = {
  M: "research.visit.mira",
  SR: "research.visit.semiregular",
  SRA: "research.visit.semiregular",
  SRB: "research.visit.semiregular",
  SRC: "research.visit.semiregular",
  DCEP: "research.visit.cepheid",
  DCEPS: "research.visit.cepheid",
  CEP: "research.visit.cepheid",
  CWA: "research.visit.cepheid2",
  CWB: "research.visit.cepheid2",
  CW: "research.visit.cepheid2",
  RV: "research.visit.rvTauri",
  RVA: "research.visit.rvTauri",
  RVB: "research.visit.rvTauri",
  HADS: "research.visit.hads",
  SXPHE: "research.visit.sxphe",
  RRAB: "research.visit.rrLyrae",
  RRC: "research.visit.rrLyrae",
}

// One of three: around its maximum, a whole cycle, a few frames.
const comeSiSegue = (v: DaVisitare | Visita, massimo: Chiave, ciclo: Chiave, visita: Chiave) =>
  v.peak ? massimo : v.tonight === null ? ciclo : visita

/** "Mira / mag 4,4-11,0 / periodo 312 giorni", in hours for a fast one. */
export const rigaDellaVariabile = (v: DaVisitare): string =>
  t(comeSiSegue(v, "research.visit.peak", "research.visit.fast", "research.visit"), {
    tipo: t(TIPO_DI_VARIABILE[v.type]),
    da: decimali(v.mag_max, 1),
    a: decimali(v.mag_min, 1),
    // a Cepheid's days need their tenth, a Mira's do not
    giorni: decimali(v.period_d, v.period_d < 100 ? 1 : 0),
    ore: decimali(v.period_d * 24, 1),
    ora: v.peak ? oraDelSito(v.peak) : "",
  })

// Between which magnitudes a slow one is tonight.
const luminosita = (m: NonNullable<DaVisitare["tonight"]>) => ({
  chiara: decimali(m.bright, 1),
  debole: decimali(m.faint, 1),
})

/** How bright tonight, how often it asks for a visit, and the last one. */
export function noteDellaVariabile(v: DaVisitare): string[] {
  const n = numero(v.cadence_days)
  const note = [
    v.tonight === null
      ? t(v.peak ? "research.visit.around" : "research.visit.cycle")
      : t(v.cadence_days === 1 ? "research.visit.now.nightly" : "research.visit.now", {
          ...luminosita(v.tonight),
          n,
        }),
  ]
  if (v.last !== null) note.push(t("research.visit.last", { giorno: giornoDelMese(v.last) }))
  return note
}

/** "blocco 21:05-21:10 / altezza 58-59 / stanotte fra mag 7,4 e 9,1". */
export const rigaDellaVisita = (b: Visita): string =>
  b.tonight === null
    ? t(b.peak ? "research.visit.editor.peak" : "research.visit.editor.fast", {
        ...bloccoEAltezza(b),
        ora: b.peak ? oraDelSito(b.peak) : "",
      })
    : t("research.visit.editor", { ...bloccoEAltezza(b), ...luminosita(b.tonight) })

// Followed for hours in one filter, not a few frames in each.
const aSerie = (b: Libero): boolean => "series_h" in b && b.series_h !== null

/** "blocco 21:05-21:15 / altezza 58-59", with the filters shot one after another. */
export const rigaDellaCampagnaMessa = (b: Campagna | Supernova): string =>
  t(aSerie(b) ? "research.campaign.editor.series" : "research.campaign.editor", {
    ...bloccoEAltezza(b),
    filtri: b.bands.join(", "),
  })

/** "ZAND+SR / mag 5,6-10,1 / in V, B": what a campaign is and how it is shot. */
export function rigaDellaCampagna(c: CampagnaDaFare): string {
  const parti = c.type ? [c.type] : []
  parti.push(
    c.mag_min === null
      ? t("research.moving.mag", { mag: decimali(c.mag_max, 1) })
      : t("research.campaign.range", { da: decimali(c.mag_max, 1), a: decimali(c.mag_min, 1) }),
  )
  parti.push(t("research.campaign.bands", { filtri: c.bands.join(", ") }))
  return parti.join(" \u00b7 ")
}

/** How often it is wanted and anybody's last observation; wanted first; the user's last one. */
export function noteDellaCampagna(c: CampagnaDaFare): string[] {
  const n = decimali(c.cadence_days, Number.isInteger(c.cadence_days) ? 0 : 1)
  const ogni =
    c.series_h === null
      ? t(c.cadence_days === 1 ? "research.campaign.nightly" : "research.campaign.every", { n })
      : t("research.campaign.series", { ore: decimali(c.series_h, 1) })
  const note = [
    c.lately === null
      ? ogni
      : `${ogni} \u00b7 ${t("research.campaign.lately", { giorno: giornoMeseAnno(c.lately.slice(0, 10)) })}`,
  ]
  if (c.priority) note.push(t("research.campaign.priority"))
  if (c.last !== null) note.push(t("research.visit.last", { giorno: giornoDelMese(c.last) }))
  if (c.note) note.push(t("research.campaign.note", { testo: c.note }))
  return note
}

/** "Ia / NGC 1433 / mag 13,4 il 16 dicembre / in V, B": what it is and when it was last measured. */
export function rigaDellaSupernova(s: SupernovaDaFare): string {
  const parti = [s.type ?? t("research.supernova.unknown")]
  if (s.host) parti.push(s.host)
  parti.push(
    t("research.supernova.mag", { mag: decimali(s.mag, 1), giorno: giornoDelMese(s.seen) }),
    t("research.campaign.bands", { filtri: s.bands.join(", ") }),
  )
  return parti.join(" \u00b7 ")
}

/** Its maximum so far, how often it wants a visit, the user's last one. */
export function noteDellaSupernova(s: SupernovaDaFare): string[] {
  const note = [
    t("research.supernova.peak", {
      mag: decimali(s.peak_mag, 1),
      giorno: giornoDelMese(s.peak_day),
      n: numero(s.cadence_days),
    }),
  ]
  if (s.last !== null) note.push(t("research.visit.last", { giorno: giornoDelMese(s.last) }))
  if (s.alone) return [t("research.supernova.alone"), ...note.slice(1)]
  if (s.galaxy_night !== null)
    note.push(t("research.supernova.galaxy", { giorno: giornoMeseAnno(s.galaxy_night) }))
  else if (s.last !== null) note.push(t("research.supernova.galaxy.later"))
  return note
}

/** "V (V) 60 s / Blu (TB) 120 s": each filter as a report to the AAVSO calls it, and its exposure. */
export const filtriNelRapporto = (b: Serie | Libero): string =>
  t("research.filters", {
    filtri: b.filters
      .map((f) =>
        t("research.filters.one", {
          nome: f.name ?? t("research.filters.bare"),
          codice: f.code,
          s: numero(f.exposure_s),
        }),
      )
      .join(" \u00b7 "),
  })

// Over it no frame goes, whatever the block. [C AAVSO Guide 2022: series from 30 s to 5 min]
const POSA_MASSIMA_S = 300

/** What the exposure of a block that may be dragged stops at, and why. */
export function massimoDellaPosa(b: Libero): string {
  const s = numero(b.exposure_most_s)
  if ("title" in b) return t("research.moving.most", { s })
  if (b.exposure_most_s === POSA_MASSIMA_S) return t("research.exposure.most", { s })
  if (aSerie(b)) return t("research.visit.most.fast", { s })
  if (b.kind === "campagna" || b.kind === "supernova") return t("research.rounds.most", { s })
  return t(b.tonight === null ? "research.visit.most.fast" : "research.visit.most", { s })
}

/** What the page answers of a variable looked for: planned, no room, back on a day, or out of
 *  the setup's reach; null: it goes in at once. */
export function rispostaDellaVariabile(
  r: StellaTrovata,
  v: DaVisitare | CampagnaDaFare | SupernovaDaFare | undefined,
): string | null {
  const nome = r.name ?? ""
  if (v?.planned) return t("research.moving.planned", { nome })
  if (v) return v.room ? null : t("research.moving.noRoomFor", { nome })
  if (r.done && r.back)
    return t("research.visit.back", {
      nome,
      giorno: giornoDelMese(r.done),
      torna: giornoDelMese(r.back),
    })
  if (r.miss === "bright") return t("research.miss.bright", { nome })
  return t(r.kind === "supernova" ? "research.supernova.out" : "research.visit.out", { nome })
}

/** The setup's numbers to write in Gear before exposures may be longer; null: none is missing. */
export function datiDaScrivere(piano: Pick<PianoRicerca, "unwritten" | "gain">): string | null {
  if (piano.unwritten.length === 0) return null
  const cosa = unite(
    piano.unwritten.map((c) =>
      c === "e_per_adu" && piano.gain !== null
        ? t("research.unwritten.e_per_adu.gain", { gain: numero(piano.gain) })
        : t(`research.unwritten.${c}`),
    ),
  )
  return t("research.unwritten", { cosa })
}

/** "256 frame in V, senza dither"; a setup without a filter to name says the frames alone, and
 *  pixels put together are said. */
export function frameDellaSerie(b: Serie | Libero): string {
  const frame = b.filter
    ? t("research.series", { n: numero(b.frames), filtro: b.filter })
    : t("research.series.bare", { n: numero(b.frames) })
  return b.binning > 1
    ? `${frame}, ${t("research.series.binning", { n: numero(b.binning) })}`
    : frame
}

// Whose the exposure is, in words.
const DA_DOVE: Record<Serie["exposure_from"], Chiave> = {
  frames: "research.exposure.frames",
  start: "research.exposure.start",
  hand: "research.exposure.hand",
}

/** Where a series' exposure comes from, and that a change holds for the night. */
export const origineDellaPosa = (b: Serie | Libero): string =>
  t(DA_DOVE[b.exposure_from], { filtro: b.filter ?? "" })

// Why a star is not there tonight.
const MANCA: Record<NonNullable<StellaTrovata["miss"]>, Chiave> = {
  no_minimum: "research.miss.no_minimum",
  day: "research.miss.day",
  low: "research.miss.low",
  base: "research.miss.base",
  flip: "research.miss.flip",
  bright: "research.miss.bright",
  faint: "research.miss.faint",
  short: "research.miss.short",
  aperture: "research.miss.aperture",
}

// Tonight's minimum of a star found: in the plan (a free one goes in at once, unless already
// done), or what is in its way.
function stanotteDi(nome: string, m: Minimo, fatta: boolean): string {
  const ora = oraDelSito(m.minimum)
  const evento = t(EVENTO[m.kind])
  if (m.clash === null)
    return t(m.planned || !fatta ? "research.found.planned" : "research.found.tonight", {
      nome,
      evento,
      ora,
    })
  return t(m.clash.overlap ? "research.found.clash" : "research.found.change", {
    evento,
    ora,
    altro: m.clash.name,
  })
}

// Why no night will do: another setup is needed, or the event never holds its frames.
const MAI: StellaTrovata["miss"][] = ["aperture", "bright", "faint", "short"]

// The next event the setup shoots whole, or that there is none; empty when tonight's can be shot,
// or when no night will do.
function prossimoDi(r: StellaTrovata, evento: string): string {
  if (r.next)
    return t("research.next", {
      giorno: giornoDelMese(r.next.slice(0, 10)),
      ora: oraDelSito(r.next),
    })
  if (MAI.includes(r.miss) || (!r.miss && !r.tonight?.clash)) return ""
  return t("research.next.none", { evento })
}

/** The answer to "Aggiungi oggetto": already done, tonight's minimum or why there is none, and the
 *  next one when tonight's cannot be shot. */
export function rispostaDellaStella(scritto: string, r: StellaTrovata): string {
  if (r.name === null) return t("research.found.none", { nome: scritto })
  const evento = t(EVENTO[r.kind === "transito" ? "transito" : "minimo"])
  const parti: string[] = []
  if (r.done) parti.push(t("research.found.done", { nome: r.name, giorno: giornoMeseAnno(r.done) }))
  if (r.tonight) parti.push(stanotteDi(r.name, r.tonight, r.done !== null))
  if (r.miss)
    parti.push(
      t(MANCA[r.miss], { nome: r.name, evento, ora: r.minimum ? oraDelSito(r.minimum) : "" }),
    )
  parti.push(prossimoDi(r, evento))
  return parti.filter(Boolean).join(" ")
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
