import type { components } from "./api/schema"
import type { AzionePiano, PianoPagina } from "./api/pianoDellaNotte"
import { ESITO, type EsitoNotte, PAROLA } from "./componenti/esito"
import { ZENIT_DEG } from "./disegnoDellaLuna"
import { type Chiave, minutiOOre, numero, oraDelSito, oreEMinuti, t } from "./i18n"

/**
 * The words and places of the **Piano della notte** (board v100+v101): every number comes
 * written by the API, here it becomes a text or a place on the timeline. Nothing is counted.
 */

/** A planned block with its bands, count, why, conflicts and curve. */
export type Blocco = components["schemas"]["Block"]
/** A line of "Cosa si fa stanotte". */
export type Proposta = components["schemas"]["Proposal"]
// A reason of a block's hour.
type Perche = components["schemas"]["Why"]
// A broken rule on a block.
type Conflitto = components["schemas"]["Conflict"]
// Start, a change, or closing, with its written steps.
type Parte = components["schemas"]["Part"]
/** The timeline's span: the app's night chart axis. */
export type Asse = components["schemas"]["Span"]
/** An action on the plan, sent and answered with the whole plan. */
export type Fai = (d: AzionePiano) => void
// The Moon row: lit at midnight and its track.
type Luna = components["schemas"]["PlanMoon"]
// A Moon band of a proposal: distance, need, whether it passes.
// A stretch of the dark by the Moon rule: the strip under the Moon.
type Tratto = components["schemas"]["ShootingSpan"]

// A minute in the milliseconds of `Date`.
export const MINUTO_MS = 60_000
// [T] Piano della notte v100 `ticks`: a tick every hour of the axis
const ORA_MIN = 60

/** Where an instant falls on the axis, 0-100, held inside. */
export function quota(iso: string, asse: Asse): number {
  const a = Date.parse(asse.start)
  const b = Date.parse(asse.end)
  return Math.min(100, Math.max(0, ((Date.parse(iso) - a) / (b - a || 1)) * 100))
}

/** A length on the axis, 0-100. */
export const larghezza = (da: string, a: string, asse: Asse): number =>
  quota(a, asse) - quota(da, asse)

/** As a CSS length, for the sheet's `--piano-l` and `--piano-w`. */
export const percento = (n: number): string => `${n.toFixed(3)}%`

/** Where a layer sits from `da` to `a` on a span: the sheet's `--piano-l` and `--piano-w`. */
export const posto = (da: string, a: string, su: Asse): { l: string; w: string } => ({
  l: percento(quota(da, su)),
  w: percento(larghezza(da, a, su)),
})

/** The axis' minutes: the drag turns pixels into them. */
export const minutiDellAsse = (asse: Asse): number =>
  (Date.parse(asse.end) - Date.parse(asse.start)) / MINUTO_MS

/** An instant moved by minutes, written with the same offset it came with (the site's). */
export function spostaIso(iso: string, minuti: number): string {
  const scarto = iso.slice(19).replace(/^\.\d+/, "")
  const segno = scarto.startsWith("-") ? -1 : 1
  const [hh, mm] = scarto === "Z" || scarto === "" ? [0, 0] : scarto.slice(1).split(":").map(Number)
  const scartoMin = segno * ((hh ?? 0) * 60 + (mm ?? 0))
  const locale = new Date(Date.parse(iso) + (minuti + scartoMin) * MINUTO_MS)
  return `${locale.toISOString().slice(0, 19)}${scarto || "Z"}`
}

/** The hour ticks under the timeline: each whole hour of the axis, in the site's clock. */
export function tacche(asse: Asse): { l: number; s: string }[] {
  const mm = Number(oraDelSito(asse.start).slice(3, 5))
  const fuori: { l: number; s: string }[] = []
  for (let m = (ORA_MIN - mm) % ORA_MIN; m <= minutiDellAsse(asse); m += ORA_MIN) {
    const ora = spostaIso(asse.start, m)
    fuori.push({ l: quota(ora, asse), s: oraDelSito(ora).slice(0, 2) })
  }
  return fuori
}

/** A filter's name; a setup without a wheel shoots without one. */
export const nomeDelFiltro = (f: string | null): string => f ?? t("ui.word.noFilter")

/** "Ha 1 h / OIII 30 min": what the block shoots, by filter. */
export function filtriDelBlocco(b: Blocco): string {
  return b.count.rows
    .map((r) => `${nomeDelFiltro(r.filter)} ${minutiOOre(r.length_s)}`)
    .join(" \u00b7 ")
}

/** From and to of a block or a stretch: "22:10-00:30". */
export const daA = (da: string, a: string): string => `${oraDelSito(da)}\u2013${oraDelSito(a)}`

// The filter changes of the count, as the board writes them (`contoP`): "filtro 10 x 8 s", one
// change without the times.
function cambiDiFiltro(f: { n: number; s: number }): string {
  const s = numero(f.s)
  return f.n > 1 ? t("plan.count.filters", { n: numero(f.n), s }) : t("plan.count.filter", { s })
}

/** The block's count: "Ha 12 x 300 s = 1 h / dither 4 x 34 s / filtro 8 s / autofocus 1 x 3 min
 *  -> 1 h 05" (piano-della-notte.md, Blocchi); a step not written is not said. */
export function contoDelBlocco(b: Blocco): string {
  const c = b.count
  const parti = c.rows.map((r) =>
    t("plan.count.row", {
      f: nomeDelFiltro(r.filter),
      n: numero(r.frames),
      s: numero(r.exposure_s),
      h: minutiOOre(r.length_s),
    }),
  )
  const volte: [Chiave, typeof c.dither][] = [
    ["plan.count.dither", c.dither],
    ["plan.count.download", c.download],
  ]
  for (const [k, v] of volte) if (v && v.n) parti.push(t(k, { n: numero(v.n), s: numero(v.s) }))
  if (c.filter_change?.n) parti.push(cambiDiFiltro(c.filter_change))
  if (c.autofocus?.n)
    parti.push(t("plan.count.focus", { n: numero(c.autofocus.n), m: numero(c.autofocus.s / 60) }))
  if (c.flip_min) parti.push(t("plan.count.flip", { m: numero(c.flip_min) }))
  const conto = `${parti.join(" \u00b7 ")} \u2192 ${minutiOOre(c.used_s)}`
  if (c.idle_s < 60) return conto
  return `${conto} \u00b7 ${t("plan.count.idle", { h: minutiOOre(c.idle_s) })}`
}

// The filters of a why, joined as the board writes them: "Ha OIII".
const filtri = (f: readonly string[]): string => f.join(" ")

/** A reason of the block's hour (piano-della-notte.md, "Il perche' dell'ora"). */
export function perche(w: Perche): string {
  const ora = w.at ? oraDelSito(w.at) : ""
  switch (w.kind) {
    case "transit":
      return t("plan.why.transit", { ora })
    case "setting":
      return t("plan.why.setting", { n: numero(w.altitude_deg ?? 0), ora })
    case "ceiling":
      return t("plan.why.ceiling", { ora })
    case "horizon":
      return t("plan.why.horizon", { ora })
    case "twilight":
      return t("plan.why.twilight", { f: filtri(w.first), ora })
    case "moon_first":
      return t("plan.why.moonFirst", { f: filtri(w.first), g: filtri(w.then), ora })
    case "moon_after":
      return t("plan.why.moonAfter", { f: filtri(w.first), g: filtri(w.then), ora })
  }
}

/** A broken rule, in red (piano-della-notte.md, "Conflitti in rosso"). */
export function conflitto(c: Conflitto): string {
  const valori = {
    ora: c.at ? oraDelSito(c.at) : "",
    nome: c.other ?? "",
    n: numero(c.kind === "moon" ? (c.moon_deg ?? 0) : (c.altitude_deg ?? 0)),
    m: numero(c.need_deg ?? 0),
  }
  return t(CONFLITTO[c.kind], valori)
}

// Each broken rule's sentence; the values it does not name are left out.
const CONFLITTO: Record<Conflitto["kind"], Chiave> = {
  overlap: "plan.conflict.overlap",
  below: "plan.conflict.below",
  horizon: "plan.conflict.horizon",
  ceiling: "plan.conflict.ceiling",
  moon: "plan.conflict.moon",
  flip_pause: "plan.conflict.flipPause",
}

// The step of a part as the board names it (v98 `passiA`, `passiC`; cambio v100).
const PASSO: Record<components["schemas"]["PartStep"]["step"], Chiave> = {
  cool: "plan.step.cool",
  unpark: "plan.step.unpark",
  open: "plan.step.open",
  slew: "plan.step.slew",
  focus: "plan.step.focus",
  park: "plan.step.park",
  close: "plan.step.close",
  flat: "plan.step.flat",
  warm: "plan.step.warm",
}

// The part's name: Avvio, Cambio, Chiusura.
const PARTE: Record<Parte["kind"], Chiave> = {
  start: "plan.part.start",
  change: "plan.part.change",
  close: "plan.part.close",
}

// A step's name; the flats say how many filters.
const nomeDelPasso = (x: Parte["steps"][number]): string =>
  x.step === "flat" && x.n ? t("plan.step.flats", { n: numero(x.n) }) : t(PASSO[x.step])

/** "Avvio / 18:10-18:35 / raffreddamento / unpark": a dashed part's title. */
export const titoloDellaParte = (p: Parte): string =>
  [t(PARTE[p.kind]), daA(p.start, p.end), ...p.steps.map(nomeDelPasso)].join(" \u00b7 ")

/** "Avvio 18:10 / raffreddamento / unpark": the line under the timeline, start and close; with
 * its times not written, the steps without the hour (board v100 `passi`). */
export const rigaDellaParte = (p: Parte): string =>
  [
    p.written ? `${t(PARTE[p.kind])} ${oraDelSito(p.start)}` : t(PARTE[p.kind]),
    ...p.steps.map(nomeDelPasso),
  ].join(" \u00b7 ")

/** The block's altitude as a path in its own 100 x 100 box (board v100 `curva`); `scala`: percent
 *  of the box per degree, the zenith at its top without one. */
export function curvaDelBlocco(
  b: Pick<Blocco, "start" | "end" | "altitude">,
  scala = 100 / ZENIT_DEG,
): string {
  const da = Date.parse(b.start)
  const lungo = Date.parse(b.end) - da || 1
  return b.altitude
    .map((p, i) => {
      const x = ((Date.parse(p.at) - da) / lungo) * 100
      const y = Math.max(0, 100 - p.deg * scala)
      return `${i ? "L" : "M"}${x.toFixed(1)} ${y.toFixed(1)}`
    })
    .join("")
}

/** The Moon on the axis in a 1000 x 100 box: the thin whole curve and the dashed part where it
 *  counts (board v100 `lunaPath`, `lunaConta`). Below the horizon the pen lifts. */
export function curveDellaLuna(l: Luna, asse: Asse): { tutta: string; conta: string } {
  const traccia = (tieni: (i: number) => boolean) => {
    let d = ""
    let penna = false
    l.track.forEach((p, i) => {
      if (p.alt_deg < 0 || !tieni(i)) {
        penna = false
        return
      }
      const x = quota(p.at, asse) * 10
      const y = 100 - (p.alt_deg / ZENIT_DEG) * 100
      d += `${penna ? "L" : "M"}${x.toFixed(1)} ${y.toFixed(1)}`
      penna = true
    })
    return d
  }
  return { tutta: traccia(() => true), conta: traccia((i) => l.track[i]?.counts === true) }
}

/** The site line's verdict: sign, word, and "6 h 10 di posa su 9 h di buio". */
export function verdettoDellaNotte(v: PianoPagina["verdict"]): {
  esito: EsitoNotte
  parola: string
  sotto: string
} {
  if (!v || !v.verdict) {
    return {
      esito: -1,
      parola: t("plan.verdict.none"),
      sotto: v ? t("dashboard.next.dark", { ore: oreEMinuti(v.dark_s) }) : "",
    }
  }
  const esito = ESITO[v.verdict]
  const parola = t("plan.verdict.night", { esito: t(PAROLA[esito]) })
  const sotto = v.exposure_s
    ? t("nights.sky.exposure", { h: oreEMinuti(v.exposure_s), b: oreEMinuti(v.dark_s) })
    : t("plan.verdict.noExposure", { b: oreEMinuti(v.dark_s) })
  return { esito, parola, sotto }
}

// A Moon band's short name in a pill: larga, OIII, stretta.
const BANDA: Record<string, Chiave> = {
  broad: "plan.band.broad",
  oiii: "plan.band.oiii",
  narrow: "plan.band.narrow",
}

/** The proposal's Moon pill (board v100 `lunaPill`): "OK Luna a 74 deg / servono 45 deg", with more
 *  bands "Luna a 40 deg / larga no / stretta si"; the Moon never counting: "OK Luna giu' stanotte". */
export function lunaDellaProposta(p: Proposta): { ok: boolean; testo: string } | null {
  const f = p.moon_bands
  const prima = f[0]
  if (!prima) return null
  const lontana = p.moon_deg
  if (lontana === null) return { ok: true, testo: t("plan.moon.down") }
  const ok = p.moon_ok
  if (f.length === 1)
    return { ok, testo: t("plan.moon.one", { n: numero(lontana), m: numero(prima.need_deg) }) }
  const bande = f
    .map(
      (x) =>
        `${x.filter ?? t(BANDA[x.band] ?? "plan.band.broad")} ${t(x.moon_ok ? "plan.moon.yes" : "plan.moon.no")}`,
    )
    .join(" \u00b7 ")
  return { ok, testo: t("plan.moon.many", { n: numero(lontana), bande }) }
}

/** The proposal's Ore di posa: "4 h 10 di posa", none, or without a forecast. */
export function oreDellaProposta(p: Proposta): string {
  if (p.exposure_s === null) return t("plan.proposal.noForecast")
  return p.exposure_s
    ? t("dashboard.next.hours", { ore: oreEMinuti(p.exposure_s) })
    : t("dashboard.next.none")
}

/** "Buio 7 h 40 / pianificato 6 h 10 / avvio, cambi, chiusura 1 h 05 / libero 25 min". */
export function rigaDeiTotali(tot: PianoPagina["totals"]): string {
  const parti = [
    tot.dark_s ? t("plan.totals.dark", { h: oreEMinuti(tot.dark_s) }) : t("plan.totals.noDark"),
    tot.planned_s
      ? t("plan.totals.planned", { h: oreEMinuti(tot.planned_s) })
      : t("plan.totals.plannedNone"),
  ]
  if (tot.overhead_s)
    parti.push(
      t(tot.flat ? "plan.totals.overheadFlat" : "plan.totals.overhead", {
        h: oreEMinuti(tot.overhead_s),
      }),
    )
  if (tot.dark_s)
    parti.push(
      tot.free_s ? t("plan.totals.free", { h: oreEMinuti(tot.free_s) }) : t("plan.totals.freeNone"),
    )
  return parti.join(" \u00b7 ")
}

/** The blocks of a proposal already in the plan: "nel piano / 22:10-00:30". */
export function nelPiano(p: Proposta, blocchi: readonly Blocco[]): string {
  const suoi = blocchi.filter((b) => b.project_id === p.project_id)
  return suoi.length
    ? t("plan.proposal.planned", { ore: suoi.map((b) => daA(b.start, b.end)).join(", ") })
    : ""
}

/** Every conflict of the plan, with the block it is on. */
export const conflittiDelPiano = (blocchi: readonly Blocco[]): { b: Blocco; s: string }[] =>
  blocchi.flatMap((b) => b.conflicts.map((c) => ({ b, s: conflitto(c) })))

// [T] tema.js `pal`: the projects' tints, by the API's index (`Proposal.colour`)
const PALETTA = ["var(--setup-2)", "var(--setup-3)", "var(--setup-4)", "var(--setup-5)"]

/** A project's tint on the sheet: its block's ring and curve, its proposal's icon. */
export const coloreDelProgetto = (i: number): string => PALETTA[i] ?? "var(--accento)"

/** "ultime 3 settimane nei mesi buoni": the closing pill's words; null, it does not close. */
export function siChiude(p: Proposta): string | null {
  const n = p.closes_weeks
  if (n === null) return null
  return n === 1 ? t("plan.proposal.closesOne") : t("plan.proposal.closes", { n: numero(n) })
}

/** The refusals of "Aggiungi", said by the proposal asked with its name (collaudo 21/12). */
export const AGGIUNTA: Record<string, Chiave> = {
  no_room: "plan.add.noRoom",
  in_plan: "plan.add.inPlan",
  not_up: "plan.add.notUp",
}

/** A refused action's words by its code; any other code, and no answer, say "riprova". */
export const RIFIUTO: Record<string, Chiave> = {
  candidate_not_found: "plan.refused.candidate_not_found",
  bad_rounds: "plan.refused.bad_rounds",
  bad_span: "plan.refused.bad_span",
  nothing_to_undo: "plan.refused.nothing_to_undo",
  block_not_found: "plan.refused.block_not_found",
}

/** The shooting strip's kinds: the sheet's `data-k` and the legend's words (board v100 `RS`). */
export const RIPRESA: Record<Tratto["kind"], { k: string; parola: Chiave }> = {
  broad: { k: "larga", parola: "band.broad" },
  marginal: { k: "limite", parola: "weather.word.moon.marginal" },
  narrow: { k: "stretta", parola: "weather.word.moon.nogo" },
}

/** The "adesso" line: the browser's `ora` on the axis, written in the site's clock (the axis'
 *  offset); null outside the axis. */
export function adesso(asse: Asse, ora: number): { l: number; s: string } | null {
  const da = Date.parse(asse.start)
  if (ora < da || ora > Date.parse(asse.end)) return null
  const iso = spostaIso(asse.start, (ora - da) / MINUTO_MS)
  return { l: quota(iso, asse), s: oraDelSito(iso) }
}
