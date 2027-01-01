import type {
  CurvaDelFuoco,
  EventoTorre,
  GraficiTorre,
  GraficoTorre,
  RigaDiario,
  SchedaTorre,
} from "./api/torre"
import { coloreDelFiltro } from "./componenti/BarraFiltri"
import type { BarraAvanzamento } from "./componenti/Avanzamento"
import type { RigaEvento } from "./componenti/Eventi"
import type { Esito } from "./componenti/Pillola"
import {
  type Chiave,
  decimali,
  giornoEMese,
  gradi,
  minutiOOre,
  numero,
  oraDelSito,
  t,
} from "./i18n"
import { secondi } from "./RicercaOggettiDati"
import { chiave, PUNTO } from "./TorreParole"

/**
 * The words of the control tower (board `Torre di controllo`): the API's codes and numbers into the
 * pieces' rows. Nothing is computed here.
 */

/** Which chart a tile opens. */
export type QualeGrafico = "altitude" | "guide" | "hfr" | "stars" | "focus" | "background"

/** A line of a chart: its points, its ink, and its name when it is not alone. */
export interface Serie {
  g: GraficoTorre
  tinta: string
  nome?: string
}

/** A measure of a card, as its tile shows it. */
export interface Tessera {
  nome: string
  valore: string
  sotto: string
  esito?: "ok" | "inc" | "no"
  grafico?: QualeGrafico
}

// what nobody said
const NIENTE = "—" // glifo-ok: board text
// the board's signs
const CERCHIO = "○" // glifo-ok: board sign
const PAUSA = "‖" // glifo-ok: board sign
const PIENO = "●" // glifo-ok: board sign
const FINE = "■" // glifo-ok: board sign
const CROCE = "✕" // glifo-ok: board sign
const FRECCIA = "→" // glifo-ok: board sign
const AVVIO = "▶" // glifo-ok: board sign
const GIRO = "↻" // glifo-ok: board sign
const FUOCO = "◎" // glifo-ok: board sign
const SPUNTA = "✓" // glifo-ok: board sign

// each state's pill: the outcome and the sign (board `ST`)
const STATI: Record<SchedaTorre["state"], { esito: Esito; segno: string }> = {
  idle: { esito: "neutra", segno: CERCHIO },
  ready: { esito: "neutra", segno: CERCHIO },
  waiting: { esito: "incerta", segno: PAUSA },
  shooting: { esito: "buona", segno: PIENO },
  paused: { esito: "incerta", segno: PAUSA },
  silent: { esito: "contorno", segno: CERCHIO },
  offline: { esito: "contorno", segno: CERCHIO },
  closed: { esito: "neutra", segno: FINE },
  closing: { esito: "neutra", segno: SPUNTA },
  finished: { esito: "neutra", segno: FINE },
  stopped: { esito: "avviso", segno: FINE },
  unclosed: { esito: "contorno", segno: CERCHIO },
}

/** The card's pill: outcome, sign and word. */
export const statoDellaScheda = (c: SchedaTorre) => ({
  ...STATI[c.state],
  testo: t(`tower.state.${c.state}`, { tempo: minutiOOre((c.silent_min ?? 0) * 60) }),
})

/** The night is over: the card sums it up. */
export const nottePassata = (c: SchedaTorre): boolean =>
  c.state === "finished" || c.state === "stopped" || c.state === "closed" || c.state === "unclosed"

/** "2 oggetti, 3 h 10": the night's sum, or that nothing was shot. */
export function sommaDellaNotte(c: SchedaTorre): string {
  if (c.frames === 0) return t("tower.objects.none")
  return t("tower.objects", {
    oggetti: t("unit.objects", { n: numero(c.objects.length) }),
    ore: minutiOOre(c.exposure_s),
  })
}

/** "NGC 7000, 36 frame, 3 h": a line per object. */
export const oggettiDellaNotte = (c: SchedaTorre): string[] =>
  c.objects.map((o) =>
    t("tower.object.line", {
      nome: o.name ?? t("tower.object.unnamed"),
      frame: t("unit.frames", { n: numero(o.frames) }),
      ore: minutiOOre(o.exposure_s),
    }),
  )

/** The line over the object: now, now in Ricerca, the last news, or which night. */
export function sopraLOggetto(c: SchedaTorre): string {
  if (nottePassata(c) || !c.tonight)
    return t("weather.night.name", { giorno: giornoEMese(c.night) })
  if (c.state === "silent" || c.state === "offline") return t("tower.before")
  return t(
    c.kind && c.kind !== "oggetto" && c.kind !== "stelle" ? "tower.now.research" : "tower.now",
  )
}

/** The block's filters, a bar each: frames announced of those planned. */
export const filtriDelBlocco = (piano: NonNullable<SchedaTorre["plan"]>): BarraAvanzamento[] =>
  piano.rows.map((r) => {
    const { c, vuoto } = coloreDelFiltro(r.passband ?? undefined)
    return {
      l: r.filter ?? t("tower.plan.nofilter"),
      c: vuoto ? "var(--tenue)" : c,
      w: `${r.percent}%`,
      fatte: "",
      ob: "",
      fr: `${numero(r.done)}/${numero(r.frames)}`,
      imp: `${numero(r.exposure_s)} s`,
    }
  })

// a measure of the last frame with its unit, or that N.I.N.A. did not say it; no frame yet: nothing
const misura = (v: number | null | undefined, scritta: (v: number) => string, sotto: string) =>
  v === null || v === undefined
    ? { valore: NIENTE, sotto: v === null ? t("tower.unsaid") : "" }
    : { valore: scritta(v), sotto }

// "1,87 px": the stars' HFR
const pixel = (v: number) => `${decimali(v, 2)} px`

// the background's median
const adu = (v: number) => `${numero(Math.round(v))} ADU`

// under the guide's total its two axes, when the plugin says them
const assi = (ra: number | null, dec: number | null, senza: Chiave): string =>
  ra !== null && dec !== null
    ? t("tower.guide.axes", { ra: decimali(ra, 2), dec: decimali(dec, 2) })
    : t(senza)

// the guide now, in words when it does not guide
function guidaViva(g: NonNullable<SchedaTorre["guide"]>, persa: string | null) {
  if (g.phase === null || g.phase === "guida")
    return misura(g.rms_arcsec, secondi, assi(g.ra_arcsec, g.dec_arcsec, "tower.guide.now"))
  const nota = chiave(`tower.guide.${g.phase}`)
  const valore = nota ? t(nota) : g.phase
  if (g.phase !== "stella_persa") return { valore, sotto: "" }
  const sotto = persa ? t("tower.since", { ora: oraDelSito(persa) }) : ""
  return { valore, sotto, esito: "no" as const }
}

// the last frame's guide, for a plugin without a live status
const guidaDelFrame = (f: SchedaTorre["last_frame"]) =>
  misura(
    f?.guide_rms_arcsec,
    secondi,
    f ? assi(f.guide_ra_arcsec, f.guide_dec_arcsec, "tower.guide.sub") : "",
  )

// the guide's tile
const guida = (c: SchedaTorre): Tessera => ({
  nome: t("tower.guide"),
  ...(c.guide ? guidaViva(c.guide, c.star_lost_at) : guidaDelFrame(c.last_frame)),
  grafico: "guide",
})

// the last autofocus: where it stopped, when, and how well its curve fits
function fuoco({ focus: f }: SchedaTorre): Tessera {
  const nome = t("tower.focus")
  if (!f) return { nome, valore: NIENTE, sotto: t("tower.focus.none") }
  const r2 = f.r2 === null ? "" : t("tower.focus.r2", { r2: decimali(f.r2, 2) })
  const sotto = [t("tower.at", { ora: oraDelSito(f.at) }), r2].filter(Boolean).join(PUNTO)
  return {
    nome,
    valore: f.position === null ? NIENTE : numero(f.position),
    sotto,
    grafico: "focus",
  }
}

// the object's altitude now, with its flip and its chart; out of a block none of them
function altezza({ altitude_deg: alta, flip_at }: SchedaTorre): Tessera {
  const nome = t("tower.altitude")
  if (alta === null) return { nome, valore: NIENTE, sotto: t("tower.altitude.none") }
  const sotto = flip_at ? t("tower.altitude.flip", { ora: oraDelSito(flip_at) }) : ""
  return { nome, valore: gradi(Math.round(alta)), sotto, grafico: "altitude" }
}

/** The card's six measures (board `num`): altitude, HFR, stars, guiding, focus, background. */
export function tessere(c: SchedaTorre): Tessera[] {
  const f = c.last_frame
  return [
    altezza(c),
    {
      nome: t("tower.hfr"),
      ...misura(f?.hfr_px, pixel, t("tower.last")),
      grafico: "hfr",
    },
    { nome: t("tower.stars"), ...misura(f?.star_count, numero, t("tower.last")), grafico: "stars" },
    guida(c),
    fuoco(c),
    {
      nome: t("tower.background"),
      ...misura(f?.background_adu, adu, t("tower.last")),
      grafico: "background",
    },
  ]
}

/** "ultimo frame alle 23:44, Ha, 300 s": under the picture. */
export const didascalia = (p: NonNullable<SchedaTorre["picture"]>): string =>
  [
    t("tower.picture", { ora: oraDelSito(p.at) }),
    p.filter,
    p.exposure_s === null ? "" : `${numero(p.exposure_s)} s`,
  ]
    .filter(Boolean)
    .join(PUNTO)

/** What N.I.N.A. does this minute: the exposure going on, or until when it waits. */
export function adesso(c: SchedaTorre): string {
  if (c.waits_until) return t("tower.waits", { ora: oraDelSito(c.waits_until) })
  const e = c.exposure
  if (!e) return ""
  if (e.exposure_s === null) return t("tower.exposure.other")
  const tutta = numero(e.exposure_s)
  const quanto =
    e.elapsed_s === null
      ? `${tutta} s`
      : t("tower.exposure.of", { fatti: numero(Math.round(e.elapsed_s)), tutti: tutta })
  const bin = e.binning && e.binning > 1 ? `bin ${numero(e.binning)}` : ""
  return [t("tower.exposure"), e.filter, quanto, bin].filter(Boolean).join(PUNTO)
}

/** "12 frame stanotte, ultimo alle 23:37, L": the night so far. */
export function frameFinora({ frames, last_frame: f }: SchedaTorre): string {
  if (!f) return ""
  const ultimo = t("tower.frames.sub", { ora: oraDelSito(f.at) })
  return [t("unit.frames", { n: numero(frames) }), ultimo, f.filter].filter(Boolean).join(PUNTO)
}

/** What comes: flip, next blocks, the night's end. */
export const righeDopo = (c: SchedaTorre): RigaEvento[] =>
  c.next.map((x) => {
    const nome =
      x.kind === "flip"
        ? t("tower.next.flip")
        : x.kind === "end"
          ? t("tower.next.end")
          : (x.object ?? t("tower.object.unnamed"))
    const ora = oraDelSito(x.at)
    return { chiave: `${x.kind}${x.at}`, ora, nome, tipo: "anello", aria: `${ora}, ${nome}` }
  })

// an event the app has no words for, by its level
const ALTRO: Record<string, Chiave> = {
  avviso: "tower.event.other.warning",
  errore: "tower.event.other.error",
}

// the sequence stopped before its end
const fermata = (e: EventoTorre) => e.kind === "sequenza_finita" && e.outcome !== "completata"

// the titles that need more than the event's kind: which instruction, which device, how it ended
function colSuo(e: EventoTorre): string | null {
  if (fermata(e)) return t("tower.event.sequenza_fermata")
  if (e.kind === "istruzione_fallita" && e.instruction)
    return t("tower.event.istruzione_fallita.of", { istruzione: e.instruction })
  if (e.kind !== "dispositivo_scollegato" || !e.device) return null
  const nota = chiave(`tower.device.${e.device}`)
  return t("tower.event.dispositivo_scollegato.of", { dispositivo: nota ? t(nota) : e.device })
}

// an autofocus in numbers: its HFR, where it stopped
const delFuoco = ({ hfr_px, position }: EventoTorre): string[] => [
  hfr_px === null ? "" : t("tower.event.focus.hfr", { hfr: pixel(hfr_px) }),
  position === null ? "" : t("tower.event.focus.at", { posizione: numero(position) }),
]

// N.I.N.A.'s clock: how far it was, the plugin's vote, and whose hour it spoils
function delOrologio(e: EventoTorre): { nome: string; sotto: string } {
  if (e.clock_error_s === null) return { nome: t("tower.event.clock.unmeasured"), sotto: "" }
  const verso = e.clock_error_s < 0 ? "behind" : "ahead"
  const voto = chiave(`tower.clock.vote.${e.clock_vote}`)
  const di = e.clock_unreliable.join(", ")
  return {
    nome: t(`tower.event.clock.${verso}`, { s: decimali(Math.abs(e.clock_error_s), 2) }),
    sotto: [
      voto ? t("tower.clock.vote", { voto: t(voto) }) : "",
      di && t("tower.clock.unreliable", { oggetti: di }),
    ]
      .filter(Boolean)
      .join(PUNTO),
  }
}

/** An event in words: the title, and under it what N.I.N.A. said. A code not known keeps its own. */
export const evento = (e: EventoTorre): { nome: string; sotto: string } =>
  e.kind === "orologio" ? delOrologio(e) : degliAltri(e)

// every other event
function degliAltri(e: EventoTorre): { nome: string; sotto: string } {
  if (e.kind === "object")
    return { nome: t("tower.event.object", { oggetto: e.object ?? "" }), sotto: "" }
  const sotto = [e.object, ...delFuoco(e), e.reason].filter(Boolean).join(PUNTO)
  const nome = colSuo(e)
  if (nome) return { nome, sotto }
  const nota = e.kind && e.kind !== "other" ? chiave(`tower.event.${e.kind}`) : null
  if (nota) return { nome: t(nota), sotto }
  const codice = e.kind ? t("tower.event.other.code", { codice: e.kind }) : ""
  return {
    nome: t(ALTRO[e.level ?? ""] ?? "tower.event.other"),
    sotto: [codice, sotto].filter(Boolean).join(PUNTO),
  }
}

/** The card's last error and last warning, or that there was none. */
export function ultimi(c: SchedaTorre): RigaEvento[] {
  const riga = (
    e: EventoTorre | null,
    quale: { chiave: string; esito: "no" | "inc"; segno: string; niente: Chiave; sotto: string },
  ): RigaEvento => {
    const detto = e && evento(e)
    const nome = detto?.nome ?? t(quale.niente)
    const sotto = detto ? detto.sotto || (e?.kind === "non_sicuro" ? "" : quale.sotto) : ""
    const ora = e ? oraDelSito(e.at) : ""
    return {
      chiave: quale.chiave,
      ora,
      nome,
      sotto,
      tipo: "esito",
      esito: e ? quale.esito : "ignoto",
      segno: quale.segno,
      aria: [ora, nome, sotto].filter(Boolean).join(", "),
    }
  }
  return [
    riga(c.last_error, {
      chiave: "errore",
      esito: "no",
      segno: CROCE,
      niente: "tower.error.none",
      sotto: "",
    }),
    riga(c.last_warning, {
      chiave: "avviso",
      esito: "inc",
      segno: "!",
      niente: "tower.warning.none",
      sotto: t("tower.warning.sub"),
    }),
  ]
}

// the diary's signs by kind (board `SEG`)
const SEGNI: Record<string, { segno: string; esito: NonNullable<RigaEvento["esito"]> }> = {
  object: { segno: FRECCIA, esito: "ignoto" },
  sequenza_avviata: { segno: AVVIO, esito: "ok" },
  sequenza_finita: { segno: SPUNTA, esito: "ok" },
  non_sicuro: { segno: PAUSA, esito: "inc" },
  sicuro: { segno: SPUNTA, esito: "ok" },
  guide_back: { segno: SPUNTA, esito: "ok" },
  messa_a_fuoco: { segno: FUOCO, esito: "ignoto" },
  flip: { segno: GIRO, esito: "ignoto" },
  nina_chiuso: { segno: FINE, esito: "ignoto" },
}

// the sign of an event the board does not name: its level's
const segnoDi = (e: EventoTorre) => {
  if (fermata(e)) return { segno: FINE, esito: "inc" as const }
  if (e.clock_unreliable.length > 0) return { segno: "!", esito: "inc" as const }
  const noto = e.kind ? SEGNI[e.kind] : undefined
  if (noto) return noto
  if (e.level === "errore") return { segno: CROCE, esito: "no" as const }
  if (e.level === "info") return { segno: PIENO, esito: "ignoto" as const }
  return { segno: "!", esito: "inc" as const }
}

/** The diary's rows; `nomi` the setups' names, said when there is more than one. */
export const righeDiario = (
  righe: readonly RigaDiario[],
  nomi: ReadonlyMap<number, string>,
): RigaEvento[] =>
  righe.map((e, i) => {
    const detto = evento(e)
    const ora = oraDelSito(e.at)
    const di = nomi.size > 1 ? nomi.get(e.setup_id) : undefined
    const sotto = [detto.sotto, di].filter(Boolean).join(PUNTO)
    return {
      chiave: `${e.setup_id}-${e.at}-${righe.length - i}`,
      ora,
      nome: detto.nome,
      sotto,
      tipo: "esito",
      ...segnoDi(e),
      forte: e.level === "errore" || e.kind === "non_sicuro",
      aria: [ora, detto.nome, sotto].filter(Boolean).join(", "),
    }
  })

// how each chart writes its values
const SCRITTE: Record<QualeGrafico, (v: number) => string> = {
  altitude: (v) => gradi(Math.round(v)),
  guide: secondi,
  hfr: pixel,
  stars: (v) => numero(Math.round(v)),
  focus: pixel,
  background: adu,
}

/** A chart's title and how it writes its values. */
export const vesteDelGrafico = (quale: QualeGrafico, oggetto: string | null) => ({
  titolo: t(`tower.chart.${quale}`, { oggetto: oggetto ?? t("tower.object.unnamed") }),
  scritta: SCRITTE[quale],
})

/** The lines of the chart a tile opens: one, or the guide's two axes in PHD2's colours (board
 *  v92.2: RA blue, Dec red). None: nothing to draw. */
export function serieDi(g: GraficiTorre, quale: QualeGrafico): Serie[] {
  const due: Serie[] = []
  if (quale === "guide") {
    if (g.guide_dec)
      due.push({ g: g.guide_dec, tinta: "var(--guida-de)", nome: t("tower.guide.dec") })
    if (g.guide_ra) due.push({ g: g.guide_ra, tinta: "var(--guida-ra)", nome: t("tower.guide.ra") })
  }
  if (due.length > 0) return due
  if (quale === "focus") return []
  const sola = g[quale]
  return sola ? [{ g: sola, tinta: "var(--testo)" }] : []
}

/** "ultimo 0,38, media 0,40", with the line's name when there are two; altitude has none. */
export function voceDellaSerie({ g, nome }: Serie, scritta: (v: number) => string): string | null {
  if (g.last === null || g.mean === null) return null
  const voce = t("tower.chart.legend", { ultimo: scritta(g.last), media: scritta(g.mean) })
  return nome ? t("tower.chart.legend.of", { nome, voce }) : voce
}

/** Under the autofocus' curve: its points, how well it fits, where it stopped. */
export const vociDelFuoco = (f: CurvaDelFuoco): { tinta: string; voce: string }[] => {
  const punti = t("tower.chart.focus.points", { n: numero(f.points.length) })
  const r2 = f.r2 === null ? "" : t("tower.focus.r2", { r2: decimali(f.r2, 2) })
  const scelta = f.chosen === null ? "" : t("tower.chart.focus.chosen", { n: numero(f.chosen) })
  return [
    { tinta: "var(--testo)", voce: [punti, r2].filter(Boolean).join(PUNTO) },
    ...(scelta ? [{ tinta: "var(--accento)", voce: scelta }] : []),
  ]
}
