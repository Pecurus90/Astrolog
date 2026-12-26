import type { EventoTorre, GraficiTorre, GraficoTorre, RigaDiario, SchedaTorre } from "./api/torre"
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
import { it } from "./i18n/it"

/**
 * The words of the control tower (board `Torre di controllo`): the API's codes and numbers into the
 * pieces' rows. Nothing is computed here.
 */

/** Which chart a tile opens. */
export type QualeGrafico = "altitude" | "guide" | "hfr" | "stars"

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
  grafico?: QualeGrafico
}

// between two facts of a line
const PUNTO = " · " // glifo-ok: board separator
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
const SPUNTA = "✓" // glifo-ok: board sign

// each state's pill: the outcome and the sign (board `ST`)
const STATI: Record<SchedaTorre["state"], { esito: Esito; segno: string }> = {
  ready: { esito: "neutra", segno: CERCHIO },
  waiting: { esito: "incerta", segno: PAUSA },
  shooting: { esito: "buona", segno: PIENO },
  paused: { esito: "incerta", segno: PAUSA },
  silent: { esito: "contorno", segno: CERCHIO },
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
  c.state === "finished" || c.state === "stopped" || c.state === "unclosed"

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
  if (c.state === "silent") return t("tower.before")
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

// under the guide's total its two axes, when the plugin says them
const assiDellaGuida = (f: SchedaTorre["last_frame"]): string =>
  f && f.guide_ra_arcsec !== null && f.guide_dec_arcsec !== null
    ? t("tower.guide.axes", {
        ra: decimali(f.guide_ra_arcsec, 2),
        dec: decimali(f.guide_dec_arcsec, 2),
      })
    : t("tower.guide.sub")

// the object's altitude now, with its flip and its chart; out of a block none of them
function altezza({ altitude_deg: alta, flip_at }: SchedaTorre): Tessera {
  const nome = t("tower.altitude")
  if (alta === null) return { nome, valore: NIENTE, sotto: t("tower.altitude.none") }
  const sotto = flip_at ? t("tower.altitude.flip", { ora: oraDelSito(flip_at) }) : ""
  return { nome, valore: gradi(Math.round(alta)), sotto, grafico: "altitude" }
}

/** The card's six measures (board `num`): altitude, HFR, stars, guiding, sensor, frames. */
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
    {
      nome: t("tower.guide"),
      ...misura(f?.guide_rms_arcsec, secondi, assiDellaGuida(f)),
      grafico: "guide",
    },
    {
      nome: t("tower.camera"),
      ...misura(f?.sensor_temp_c, (v) => `${decimali(v, 1)} °C`, t("tower.last")), // glifo-ok: degrees
    },
    {
      nome: t("tower.frames"),
      valore: numero(c.frames),
      sotto: f
        ? t("tower.frames.sub", {
            ora: oraDelSito(f.at),
            filtro: f.filter ? `${PUNTO}${f.filter}` : "",
          })
        : "",
    },
  ]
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

// a key of the dictionary, when the plugin's code has its words
const chiave = (k: string): Chiave | null => (k in it ? (k as Chiave) : null)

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

/** An event in words: the title, and under it what N.I.N.A. said. A code not known keeps its own. */
export function evento(e: EventoTorre): { nome: string; sotto: string } {
  if (e.kind === "object")
    return { nome: t("tower.event.object", { oggetto: e.object ?? "" }), sotto: "" }
  const sotto = [e.object, e.reason].filter(Boolean).join(PUNTO)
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
}

// the sign of an event the board does not name: its level's
const segnoDi = (e: EventoTorre) => {
  if (fermata(e)) return { segno: FINE, esito: "inc" as const }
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
}

/** A chart's title and how it writes its values. */
export const vesteDelGrafico = (quale: QualeGrafico, oggetto: string | null) => ({
  titolo: t(`tower.chart.${quale}`, { oggetto: oggetto ?? t("tower.object.unnamed") }),
  scritta: SCRITTE[quale],
})

/** The lines of the chart a tile opens: one, or the guide's two axes in PHD2's colours (board
 *  v92.2: RA blue, Dec red). None: nothing to draw. */
export function serieDi(g: GraficiTorre, quale: QualeGrafico): Serie[] {
  const assi: Serie[] = []
  if (quale === "guide") {
    if (g.guide_dec)
      assi.push({ g: g.guide_dec, tinta: "var(--guida-de)", nome: t("tower.guide.dec") })
    if (g.guide_ra)
      assi.push({ g: g.guide_ra, tinta: "var(--guida-ra)", nome: t("tower.guide.ra") })
  }
  if (assi.length > 0) return assi
  const sola = g[quale]
  return sola ? [{ g: sola, tinta: "var(--testo)" }] : []
}

/** "ultimo 0,38, media 0,40", with the line's name when there are two; altitude has none. */
export function voceDellaSerie({ g, nome }: Serie, scritta: (v: number) => string): string | null {
  if (g.last === null || g.mean === null) return null
  const voce = t("tower.chart.legend", { ultimo: scritta(g.last), media: scritta(g.mean) })
  return nome ? t("tower.chart.legend.of", { nome, voce }) : voce
}
