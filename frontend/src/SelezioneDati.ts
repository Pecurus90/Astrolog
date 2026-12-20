/**
 * I dati della **Selezione dei frame**: le tre letture (notti scelte, grafico di una linguetta,
 * gruppo con le soglie) e come si scrivono a schermo misure, motivi, stati e linguette. Conti e
 * soglie sono dell'API (`selection/view.py`, `rewrite.py`): qui si sceglie la parola.
 */
import { useQuery, useQueryClient } from "@tanstack/react-query"

import { api } from "./api/client"
import type { components } from "./api/schema"
import { nomeDelFiltro } from "./FiltriUsati"
import { type Chiave, decimali, numero, t } from "./i18n"

// Answer of `GET /selection/view`: calendar, summary, discard, remain, set aside, filter tabs.
export type Vista = components["schemas"]["SelectionViewOut"]
// A filter tab: filter, exposure, gain, offset, binning; flags say which tell it apart.
export type Linguetta = components["schemas"]["TabOut"]
// A frame on a tab's chart: values, state, verdicts, and the key of its group.
export type FrameG = components["schemas"]["ChartFrameOut"]
// A selection group (object, setup, filter, exposure, camera settings) with discard counts.
export type Gruppo = components["schemas"]["SelectionGroupOut"]
// Answer of `GET /selection/group`: one group's rows, formula, statistics and all its frames.
export type Dettaglio = components["schemas"]["SelectionGroupDetailOut"]
// A group's discard row on one measure: setting, written bound, frames it takes, origin.
export type Regola = components["schemas"]["RuleOut"]
// A row or the formula that takes a frame, to discard or at the limit, with value and bound.
export type Motivo = components["schemas"]["VerdictOut"]
// How moving, returning or deleting frames' files went: done, failed, size, folders.
export type Esito = components["schemas"]["FilesOutcomeOut"]
// What Elimina would delete, for its confirmation: frames, size, folders, trash per root.
export type Piano = components["schemas"]["DeletionPlanOut"]
// A frame's selection state: kept or discarded by the rows or by hand, or not measured.
type StatoFrame = FrameG["state"]

// query key prefix of every frame selection read, to reread them together
export const CHIAVE = ["selection"] as const

// The project in progress the chosen frames come from (board `PC`, its ring and bars).
export type ProgettoScelto = components["schemas"]["ProjectProgressOut"]
// A project in progress of the dropdown: names, goals per filter, frames.
export type ProgettoInCorso = components["schemas"]["ProjectChoiceOut"]

/** Where the frames come from (tavola v139 "Parti da"): the nights, or a project in all of its. */
export interface Fonte {
  notti: readonly string[]
  /** Null: the nights. */
  progetto: number | null
}

// the query of a source: a project's id, else the nights
const domanda = (f: Fonte) =>
  f.progetto === null ? { night: [...f.notti] } : { project: f.progetto }

/** The project asked is not there (404 `project_not_found`): the page falls back, as the board. */
export class ProgettoAssente extends Error {}

// whether an answer of the API says the project asked is not there
const assente = (e: unknown): boolean =>
  (e as { detail?: { code?: string } } | undefined)?.detail?.code === "project_not_found"

// whether the client's own rule asks again (react-query: 3 times when none is set)
const ancora = (regola: unknown, n: number, e: Error): boolean =>
  typeof regola === "function"
    ? regola(n, e)
    : typeof regola === "number"
      ? n < regola
      : (regola ?? true) && n < 3

// reads the frame selection view: nights to pick from, chosen ones, discard and remain totals;
// `attiva` false: not read
export function useVista(fonte: Fonte, attiva = true) {
  const solito = useQueryClient().getDefaultOptions().queries?.retry
  return useQuery({
    queryKey: [...CHIAVE, "view", fonte.notti, fonte.progetto],
    enabled: attiva,
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/selection/view", {
        params: { query: domanda(fonte) },
      })
      if (error) throw assente(error) ? new ProgettoAssente() : new Error(t("selection.failed"))
      return data
    },
    // a project that is not there is not asked again: the page falls back at once
    retry: (n, e) => !(e instanceof ProgettoAssente) && ancora(solito, n, e),
    // other nights keep the page while they load; another source (a project) does not
    placeholderData: (prima) =>
      (prima?.project?.id ?? null) === fonte.progetto ? prima : undefined,
  })
}

// a selection read's data, or the page's failure when the API says no
async function letta<T>(risposta: Promise<{ data?: T; error?: unknown }>): Promise<T> {
  const { data, error } = await risposta
  if (error || data === undefined) throw new Error(t("selection.failed"))
  return data
}

// reads the frames of one selection tab, with their measures, for the chart
export function useGrafico(fonte: Fonte, linguetta: string | null) {
  return useQuery({
    queryKey: [...CHIAVE, "frames", fonte.notti, fonte.progetto, linguetta],
    enabled: linguetta !== null,
    queryFn: () =>
      letta(
        api.GET("/api/v1/selection/frames", {
          params: { query: { ...domanda(fonte), tab: linguetta ?? "" } },
        }),
      ),
    placeholderData: (prima) => prima,
  })
}

// reads one selection group's detail: its threshold rules, expression and what they discard
export function useDettaglio(chiave: string | null) {
  return useQuery({
    queryKey: [...CHIAVE, "group", chiave],
    enabled: chiave !== null,
    queryFn: () =>
      letta(api.GET("/api/v1/selection/group", { params: { query: { key: chiave ?? "" } } })),
    placeholderData: (prima) => prima,
  })
}

/** Come si scrive un valore: intero, a due decimali, in gradi, in percento (tavola, `fmtS`). */
type Forma = "intero" | "due" | "uno" | "gradi" | "percento" | "sqm" | "sig"

/** A selection measure as the page writes it: API key, name, number format, unit. */
export interface Misura {
  k: string
  nome: Chiave
  forma: Forma
  /** L'unita' accanto; `""` per nessuna; la FWHM la sceglie la scala del gruppo. */
  unita: string
}

// a selection measure from its key, number format and unit; the name key follows the key
const m = (k: string, forma: Forma, unita = ""): Misura => ({
  k,
  nome: `measure.name.${k}` as Chiave,
  forma,
  unita,
})

/** Le misure in linguette (tavola, `MK0`). */
export const MISURE: readonly Misura[] = [
  m("fwhm", "due", "\u2033"),
  m("hfd", "due", "\u2033"),
  m("eccentricity", "due"),
  m("stars", "intero"),
  m("snr", "sig"),
  m("background", "intero", "ADU"),
  m("gradient", "uno", "noise"),
  m("airmass", "due"),
  m("sky_brightness", "sqm"),
  m("altitude", "gradi"),
]

/** Le altre, in tendina (tavola, `MKN`). */
export const ALTRE_MISURE: readonly Misura[] = [
  m("signal_weight", "due"),
  m("trails", "intero"),
  m("sky_rate", "due", "ADU/s"),
  m("moon_altitude", "gradi"),
  m("moon_separation", "gradi"),
  m("moon_illumination", "percento"),
]

// every selection measure, tabs and dropdown, by key
const TUTTE = new Map([...MISURE, ...ALTRE_MISURE].map((x) => [x.k, x]))

// a selection measure by key; an unknown one gets two decimals and no unit
export function misuraDi(k: string): Misura {
  return TUTTE.get(k) ?? m(k, "due")
}

// a selection measure's translated name, or its key when unknown
export function nomeMisura(k: string): string {
  return TUTTE.has(k) ? t(misuraDi(k).nome) : k
}

/** I decimali di una misura a schermo (tavola, `fmtS`). L'SNR della tavola era intero (393); quello
 *  della PSF che l'app misura sta sotto 1: tre decimali sotto 10, uno fino a 100. */
export function cifre(k: string, v: number): number {
  const forma = misuraDi(k).forma
  if (forma === "intero" || forma === "gradi" || forma === "percento") return 0
  if (forma === "uno") return 1
  if (forma === "sig") return Math.abs(v) >= 100 ? 0 : Math.abs(v) >= 10 ? 1 : 3
  return 2
}

/** Un valore con la sua unita', come la tavola: `4,29"`, `2,1 px`, `780 ADU`, `65%`, `SQM 19,62`. */
export function valore(k: string, v: number, arcsec: boolean): string {
  const x = misuraDi(k)
  const angolo = x.unita === "\u2033"
  const scritto = decimali(v, cifre(k, v))
  if (x.forma === "intero") return x.unita ? `${scritto} ${x.unita}` : scritto
  if (x.forma === "gradi") return `${scritto}\u00b0`
  if (x.forma === "percento") return `${scritto}%`
  if (x.forma === "sqm") return t("measure.unit.sqm", { v: scritto })
  if (angolo) return arcsec ? `${scritto}\u2033` : `${scritto} px`
  if (x.unita === "noise") return `${scritto} ${t("measure.unit.noise")}`
  return x.unita ? `${scritto} ${x.unita}` : scritto
}

/** I confronti di una riga, con la parola della tavola. */
export const CONFRONTI: readonly (readonly [">" | ">=" | "<" | "<=", Chiave])[] = [
  [">", "selection.rules.cmp.over"],
  [">=", "selection.rules.cmp.from"],
  ["<", "selection.rules.cmp.under"],
  ["<=", "selection.rules.cmp.upTo"],
]

/** Quelli che la riga ammette (`rules.allowed`): eccentricita' solo verso l'alto. */
export function confrontiDi(measure: string) {
  return CONFRONTI.filter(([c]) => measure !== "eccentricity" || c.startsWith(">"))
}

/** L'unita' accanto al campo di una soglia a valore; `""` per nessuna. */
export function unitaDi(k: string, arcsec: boolean): string {
  const x = misuraDi(k)
  if (x.unita === "\u2033") return arcsec ? "\u2033" : "px"
  if (x.forma === "gradi") return "\u00b0"
  if (x.forma === "percento") return "%"
  return x.unita === "noise" ? t("measure.unit.noise") : x.unita
}

/** Il segno del confronto a schermo (tavola: `> \u2265 < \u2264`). */
export const SEGNO: Record<string, string> = { ">": ">", ">=": "\u2265", "<": "<", "<=": "\u2264" }

/** Un motivo: "FWHM > 4,29"" (tavola v56.31, solo il valore); la formula col suo nome. */
export function motivo(v: Motivo, arcsec: boolean): string {
  if (v.rule === "formula") return t("selection.formula.switch")
  const soglia = v.bound === null ? "" : ` ${valore(v.rule, v.bound, arcsec)}`
  return `${nomeMisura(v.rule)} ${SEGNO[v.comparison ?? ">"] ?? ""}${soglia}`
}

/** I motivi che scartano, senza quelli al limite. */
export function motiviCheScartano(f: FrameG, arcsec: boolean): string[] {
  return f.verdicts.filter((v) => !v.at_limit).map((v) => motivo(v, arcsec))
}

/** Lo stato del frame a schermo: segno, parola, la classe del segno (tavola, `ST`). */
export type Stato = "aside" | "discardByHand" | "keptByHand" | "notMeasured" | "discard" | "kept"

// a frame's on-screen state: set aside, kept or discarded by hand or by thresholds, unmeasured
export function statoDi(f: FrameG): Stato {
  if (f.in_scartate) return "aside"
  const per: Record<StatoFrame, Stato> = {
    discard_by_hand: "discardByHand",
    kept_by_hand: "keptByHand",
    not_measured: "notMeasured",
    discard: "discard",
    kept: "kept",
  }
  return per[f.state]
}

// sign of each frame state: arrow for set aside, cross for discard, check for kept
export const SEGNO_STATO: Record<Stato, string> = {
  aside: "\u2192",
  discardByHand: "\u2715",
  keptByHand: "\u2713",
  notMeasured: "?",
  discard: "\u2715",
  kept: "\u2713",
}

/** La tinta del segno, dopo `al-segno` (tavola v139, `SG`). */
export const CLASSE_STATO: Record<Stato, string> = {
  aside: "al-segno--carta-2 al-sel__segno--scartata",
  discardByHand: "al-segno--non-adatta",
  keptByHand: "al-segno--buona",
  notMeasured: "al-segno--carta-2",
  discard: "al-segno--non-adatta",
  kept: "al-segno--carta-2",
}

// whether a frame state means it goes to discard, by thresholds or by hand
export const daScartare = (s: Stato): boolean => s === "discard" || s === "discardByHand"

/** Il nome di una linguetta: "L - 300 s - guadagno 0", solo cio' che la distingue (tavola `cfO`). */
export function nomeLinguetta(l: Linguetta): string {
  const parti = [l.filter_name === null ? t("filters.none") : nomeDelFiltro(l.filter_name)]
  if (l.shows_exposure && l.exposure_s !== null)
    parti.push(t("selection.combo.exposure", { s: numero(l.exposure_s) }))
  if (l.shows_gain && l.gain !== null) parti.push(t("selection.combo.gain", { g: String(l.gain) }))
  if (l.shows_offset && l.offset !== null)
    parti.push(t("projects.bar.offset", { o: String(l.offset) }))
  if (l.shows_binning && l.binning !== null)
    parti.push(t("selection.combo.binning", { b: String(l.binning) }))
  return parti.join(" \u00b7 ")
}

/** Il gruppo per esteso, nel piede delle soglie: "M 31 - setup - L - 300 s - guadagno 100". */
export function nomeGruppo(g: Gruppo): string {
  const parti = [
    g.object_name,
    g.setup_name ?? "",
    g.filter_name === null ? t("filters.none") : nomeDelFiltro(g.filter_name),
  ]
  if (g.exposure_s !== null) parti.push(t("selection.combo.exposure", { s: numero(g.exposure_s) }))
  if (g.gain !== null) parti.push(t("selection.combo.gain", { g: String(g.gain) }))
  return parti.filter(Boolean).join(" \u00b7 ")
}

/** What one row says of a frame: out, at the limit, in, or the row is switched off. */
export type Giudizio = "fuori" | "limite" | "dentro" | "spenta"

/** Il giudizio di una riga sul frame, dai motivi scritti: null quando la riga non lo dice (frame
 *  non misurato, misura che manca, soglia che tace). */
export function giudizioDi(f: FrameG, r: Regola): Giudizio | null {
  if (!r.enabled) return "spenta"
  const v = f.verdicts.find((x) => x.rule === r.measure)
  if (v) return v.at_limit ? "limite" : "fuori"
  if (f.state === "not_measured" || f.values[r.measure] === undefined || r.silent !== null)
    return null
  return "dentro"
}

// pill outcome, sign and word of a rule's verdict on a frame: in, at limit, out, off
export const PILLOLA_GIUDIZIO: Record<
  Giudizio,
  { es: "buona" | "avviso" | "no" | "spenta"; s: string; t: Chiave }
> = {
  dentro: { es: "buona", s: "\u2713", t: "selection.verdict.in" },
  limite: { es: "avviso", s: "!", t: "selection.verdict.limit" },
  fuori: { es: "no", s: "\u2715", t: "selection.verdict.out" },
  spenta: { es: "spenta", s: "", t: "selection.verdict.off" },
}

/** La scelta a mano che il frame porta: da riprendere con Annulla. */
export function sceltaDi(f: FrameG): "keep" | "discard" | null {
  if (f.state === "kept_by_hand") return "keep"
  if (f.state === "discard_by_hand") return "discard"
  return null
}
