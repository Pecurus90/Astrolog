/**
 * Le misure dei frame per lo schermo (tavola v76, `componenti/MisureFrame.dc.html`, `MET` e
 * `AMG`): nome e forma di ogni misura. Mediane, quartili, estremi e giudizi arrivano dall'API
 * (`GET /api/v1/nights/{id}/measures`, `GET /api/v1/objects/{key}/measures`); qui si scrivono e basta.
 */
import type { components } from "./api/schema"
import { puntoDellaLinea } from "./componenti/disegno"
import { ESITO, type Livello } from "./componenti/esito"
import type { PillolaMeteo } from "./componenti/CardMeteo"
import type { Esito } from "./componenti/Pillola"
import type { TintaDelFiltro } from "./componenti/PillolaScelta"
import { inchiostriDi, inchiostro, strisce, varianteDi } from "./FiltriUsati"
import { type Chiave, decimali, giornoEMese, gradi, maiuscola, numero, t } from "./i18n"

// Frame measures of a night or an object: `/nights/{id}/measures`, `/objects/{key}/measures`.
export type Misure =
  components["schemas"]["NightMeasures"] | components["schemas"]["ObjectMeasures"]
// The statistics of a set of frames: all, a group, a filter, or a group in a filter.
export type Insieme = components["schemas"]["MeasureSet"]
// One measure over a set of frames: median, extremes and the rest of the tiles' numbers.
export type Statistica = components["schemas"]["MeasureStat"]
// One frame in shooting order with its measured values and state, a bar of Frame per frame.
export type FrameMisurato = components["schemas"]["MeasuredFrame"]
// One group the measures compare: an object of the night or a night of the object, with counts.
export type Gruppo = components["schemas"]["MeasuredGroup"]
/** L'esito di un gruppo accanto alla sua riga (tavola, MisureFrame 333): la notte dell'oggetto. */
export interface EsitoDelGruppo {
  esito: Esito
  testo: string
  segno: string
}
/** Cosa si confronta (MisureFrame `tipo`): gli oggetti di una notte, le notti di un oggetto. */
export type Tipo = "notte" | "oggetto"

// a measure value rounded to a whole number
const intero = (v: number) => numero(Math.round(v))
// a signal to noise ratio, decimals where a whole number would read 0
const rapporto = (v: number) => decimali(v, v >= 10 ? 0 : v >= 1 ? 1 : 2)
// a value with d decimals and a plus sign when positive
const conSegno = (v: number, d: number) => `${v >= 0.005 ? "+" : ""}${decimali(v, d)}`

/** Come si scrive il valore di ogni misura, dalla tavola (`MET[k].fmt`, `AMG`). */
const FORMATI: Record<string, (v: number) => string> = {
  fwhm_arcsec: (v) => `${decimali(v, 1)}\u2033`,
  hfd_arcsec: (v) => `${decimali(v, 1)}\u2033`,
  fwhm_zenith_arcsec: (v) => `${decimali(v, 1)}\u2033`,
  fwhm_px: (v) => `${decimali(v, 1)} px`,
  hfd_px: (v) => `${decimali(v, 1)} px`,
  stars: intero,
  saturated: intero,
  snr: rapporto,
  psf_count: intero,
  kept: intero,
  shape_stars: intero,
  trails: intero,
  calibration_stars: intero,
  psf_snr: rapporto,
  psf_residual_sigma: (v) => decimali(v, 3),
  ceiling_adu: (v) => `${intero(v)} ADU`,
  sky_adu: (v) => `${intero(v)} ADU`,
  angle_deg: gradi,
  angle_pa_deg: gradi,
  gradient_angle_deg: gradi,
  eccentricity: (v) => decimali(v, 2),
  eccentricity_sigma: (v) => decimali(v, 2),
  elongation_coherence: (v) => decimali(v, 2),
  airmass: (v) => decimali(v, 2),
  background_adu: (v) => `${intero(v)} ADU`,
  noise_adu: (v) => `${intero(v)} ADU`,
  median_adu: (v) => `${intero(v)} ADU`,
  psf_flux_adu: intero,
  psf_mean_flux_adu: intero,
  sigma_adu: (v) => `${decimali(v, 1)} ADU`,
  mstar_adu: (v) => `${decimali(v, 1)} ADU`,
  nstar_adu: (v) => `${decimali(v, 1)} ADU`,
  gradient_noise: (v) => `${decimali(v, 1)} ${t("measure.unit.noise")}`,
  row_banding: (v) => `${decimali(v, 2)} ${t("measure.unit.noise")}`,
  column_banding: (v) => `${decimali(v, 2)} ${t("measure.unit.noise")}`,
  hfd_tilt_pct: (v) => `${intero(v)}%`,
  off_axis_px: (v) => `${conSegno(v, 2)} px`,
  off_axis_arcsec: (v) => `${conSegno(v, 1)}\u2033`,
  fwhm_tilt: (v) => decimali(v, 2),
  fwhm_curvature: (v) => decimali(v, 2),
  sqm: (v) => `SQM ${decimali(v, 1)}`,
  psf_residual: (v) => decimali(v, 3),
  fwhm_sigma_px: (v) => `${decimali(v, 2)} px`,
  psf_signal_weight: (v) => decimali(v, 2),
  sky_rate_adu_s: (v) => `${decimali(v, 2)} ADU/s`,
  entropy_bits: (v) => decimali(v, 2),
  noise_ratio: (v) => decimali(v, 3),
  elongation_angle_deg: gradi,
  gradient_pa_deg: gradi,
  azimuth_deg: gradi,
  altitude_deg: gradi,
  moon_altitude_deg: gradi,
  moon_separation_deg: gradi,
  sun_altitude_deg: gradi,
  hour_angle_h: (v) => `${conSegno(v, 1)} h`,
  zero_point_mag: (v) => `${decimali(v, 2)} mag`,
  moon_illumination: (v) => `${intero(v * 100)}%`,
}

/** Il valore di una misura per lo schermo, o la lineetta. */
export function scritto(chiave: string, v: number | null | undefined): string {
  if (v === null || v === undefined) return "\u2014"
  return (FORMATI[chiave] ?? ((x: number) => decimali(x, 2)))(v)
}

/** Una tessera: il suo nome, la misura che la regge e quella in pixel quando c'e' la scala. */
export interface Tessera {
  id: string
  nome: string
  chiave: string
  px?: string
}

// Names: the reference programs' technical terms, untranslated (misure.md).
export const TESSERE: Tessera[] = [
  { id: "fwhm", nome: "FWHM", chiave: "fwhm_arcsec", px: "fwhm_px" },
  { id: "hfd", nome: "HFD", chiave: "hfd_arcsec", px: "hfd_px" },
  { id: "stars", nome: "Stars", chiave: "stars" },
  { id: "eccentricity", nome: "Eccentricity", chiave: "eccentricity" },
  { id: "snr", nome: "SNR", chiave: "snr" },
  { id: "background", nome: "Background", chiave: "background_adu" },
  { id: "noise", nome: "Noise", chiave: "noise_adu" },
  { id: "gradient", nome: "Gradient", chiave: "gradient_noise" },
  { id: "tilt", nome: "Tilt", chiave: "hfd_tilt_pct" },
  { id: "curvature", nome: "Curvature", chiave: "off_axis_px" },
  { id: "sqm", nome: "SQM", chiave: "sqm" },
  { id: "airmass", nome: "Airmass", chiave: "airmass" },
]

// Le misure che dipendono da camera, guadagno e posa (tavola, `perF`, `mixPo`).
export const DAL_SETUP = new Set(["background_adu", "noise_adu"])

// Il lato del pilastro: un fatto dell'header, non una misura; niente grafico ne' confronto.
export const PILASTRO = "pier_side"

/** Il lato del pilastro dell'insieme dai suoi conti (tavola MisureFrame 248). */
export function latoDelPilastro(s: Insieme | undefined): { v: string; sub: string } {
  const est = s?.pier_side?.east ?? 0
  const ovest = s?.pier_side?.west ?? 0
  if (!est && !ovest) return { v: scritto(PILASTRO, null), sub: t("measures.none") }
  const lato = est && ovest ? "measures.pier.both" : ovest ? "unit.compass.W" : "unit.compass.E"
  return {
    v: t(lato),
    sub: t("measures.pier.of", { w: numero(ovest), n: numero(est + ovest) }),
  }
}

/** Le altre misure, a gruppi come la tavola (`AMG`), coi nomi tecnici come le tessere. */
export const ALTRE: { gruppo: Chiave; voci: { chiave: string; nome: string }[] }[] = [
  {
    gruppo: "measure.group.stars_shape",
    voci: [
      { chiave: "kept", nome: "HFD Stars" },
      { chiave: "shape_stars", nome: "Shape Stars" },
      { chiave: "psf_residual", nome: "PSF Residual" },
      { chiave: "psf_residual_sigma", nome: "PSF Residual Sigma" },
      { chiave: "fwhm_sigma_px", nome: "FWHM Sigma" },
      { chiave: "eccentricity_sigma", nome: "Eccentricity Sigma" },
      { chiave: "angle_deg", nome: "Angle" },
      { chiave: "angle_pa_deg", nome: "Angle PA" },
      { chiave: "elongation_angle_deg", nome: "Elongation Angle" },
      { chiave: "elongation_coherence", nome: "Elongation Coherence" },
      { chiave: "saturated", nome: "Saturated" },
    ],
  },
  {
    gruppo: "measure.group.signal",
    voci: [
      { chiave: "psf_snr", nome: "PSF SNR" },
      { chiave: "psf_signal_weight", nome: "PSF Signal Weight" },
      { chiave: "psf_flux_adu", nome: "PSF Flux" },
      { chiave: "psf_mean_flux_adu", nome: "PSF Mean Flux" },
      { chiave: "psf_count", nome: "PSF Count" },
    ],
  },
  {
    gruppo: "measure.group.background",
    voci: [
      { chiave: "sky_rate_adu_s", nome: "Sky Rate" },
      { chiave: "median_adu", nome: "Median" },
      { chiave: "sigma_adu", nome: "Sigma" },
      { chiave: "entropy_bits", nome: "Entropy" },
      { chiave: "noise_ratio", nome: "Noise Ratio" },
      { chiave: "mstar_adu", nome: "M*" },
      { chiave: "nstar_adu", nome: "N*" },
      { chiave: "ceiling_adu", nome: "Saturation Level" },
      { chiave: "row_banding", nome: "Row Banding" },
      { chiave: "column_banding", nome: "Column Banding" },
      { chiave: "gradient_angle_deg", nome: "Gradient Angle" },
      { chiave: "gradient_pa_deg", nome: "Gradient PA" },
      { chiave: "trails", nome: "Trails" },
    ],
  },
  {
    gruppo: "ui.word.sky",
    voci: [
      { chiave: "altitude_deg", nome: "Altitude" },
      { chiave: "azimuth_deg", nome: "Azimuth" },
      { chiave: "hour_angle_h", nome: "Hour Angle" },
      { chiave: PILASTRO, nome: "Pier Side" },
      { chiave: "zero_point_mag", nome: "Zero Point" },
      { chiave: "calibration_stars", nome: "Calibration Stars" },
      { chiave: "sky_adu", nome: "Sky ADU" },
    ],
  },
  {
    gruppo: "measure.group.moon_sun",
    voci: [
      { chiave: "moon_altitude_deg", nome: "Moon Altitude" },
      { chiave: "moon_separation_deg", nome: "Moon Separation" },
      { chiave: "moon_illumination", nome: "Moon Illumination" },
      { chiave: "sun_altitude_deg", nome: "Sun Altitude" },
    ],
  },
]

// display name of every frame measure, tiles and other measures, by id
const NOMI = new Map([
  ...TESSERE.map((x) => [x.id, x.nome] as const),
  ...ALTRE.flatMap((g) => g.voci.map((v) => [v.chiave, v.nome] as const)),
])

/** Il nome di una misura, tessera o altra. */
export function nomeDi(id: string): string {
  return NOMI.get(id) ?? id
}

/** La chiave della misura dietro una tessera o un'altra misura. */
export function chiaveDi(id: string): string {
  return TESSERE.find((x) => x.id === id)?.chiave ?? id
}

/** Come `chiaveDi`, ma FWHM e HFD senza scala nell'insieme passano ai pixel (tavola, `noScala`). */
export function chiaveIn(id: string, s: Insieme | undefined): string {
  const tessera = TESSERE.find((x) => x.id === id)
  if (tessera?.px && statistica(s, tessera.chiave)?.median == null) return tessera.px
  return chiaveDi(id)
}

/** L'insieme per gruppo e filtro, `null` = tutti. */
export function insieme(
  m: Misure,
  gruppo: string | null,
  filtro: string | null,
): Insieme | undefined {
  return m.sets.find((s) => s.group === gruppo && s.filter === filtro)
}

/** Il nome di un gruppo: l'oggetto della notte, la notte dell'oggetto (*Mercoledi' 16 settembre*, Riepilogo 121). */
export function nomeDelGruppo(g: Gruppo): string {
  return g.name ?? (g.night_date ? maiuscola(giornoEMese(g.night_date)) : g.key)
}

// the statistics (median, quartiles, trend, verdict) of one measure in a frame set
export function statistica(s: Insieme | undefined, chiave: string): Statistica | undefined {
  return s?.measures.find((x) => x.key === chiave)
}

/** Il primo e il terzo quartile, col trattino lungo fra i due. */
export function quartili(chiave: string, s: Statistica | undefined): string {
  if (!s || s.q1 === null || s.q3 === null) return ""
  return `${scritto(chiave, s.q1)} \u2013 ${scritto(chiave, s.q3)}`
}

/** La curvatura in px e in \u2033, solo px senza scala (tavola MisureFrame 159, `cvF`). */
export function curvatura(set: Insieme | undefined, p: "median" | "q1" | "q3"): string {
  const px = scritto("off_axis_px", statistica(set, "off_axis_px")?.[p])
  const arc = statistica(set, "off_axis_arcsec")?.[p]
  return arc == null ? px : `${px} \u00b7 ${scritto("off_axis_arcsec", arc)}`
}

/** I quartili della curvatura, in px e in \u2033 come la mediana. */
export function quartiliDellaCurvatura(set: Insieme | undefined): string {
  const s = statistica(set, "off_axis_px")
  if (!s || s.q1 === null || s.q3 === null) return ""
  return `${curvatura(set, "q1")} \u2013 ${curvatura(set, "q3")}`
}

/** La riga sotto una tessera, dai 24 punti della notte: un disegno, non un conto (tavola, `spark`). */
export function linea(trend: number[] | null | undefined): string {
  if (!trend || trend.length < 2) return ""
  const basso = Math.min(...trend)
  const alto = Math.max(...trend)
  const r = alto - basso || 1
  const passo = 100 / (trend.length - 1)
  return trend
    .map((b, i) => puntoDellaLinea(i > 0, i * passo, 27 - ((b - basso) / r) * 24))
    .join("")
}

/** Dove sta un valore sulla scala comune di *A confronto*, in %. */
export function posizione(v: number, basso: number, alto: number): string {
  return `${(((v - basso) / (alto - basso || 1)) * 100).toFixed(1)}%`
}

/** Lo SQM sul Bortle del sito, dall'API (tavola `MS.cielo`: buono o avviso). */
const CIELO: Record<string, { esito: 0 | 1; chiave: Chiave }> = {
  as_site: { esito: 0, chiave: "measures.sky.asSite" },
  brighter: { esito: 1, chiave: "measures.sky.brighter" },
}

/** A verdict as a tile's pill: tilt (go, marginal, nogo) or the sky on the site's Bortle; none
 *  without a verdict. */
export function giudizio(
  misura: "tilt" | "sqm",
  verdetto: string | null | undefined,
): PillolaMeteo | undefined {
  if (!verdetto) return undefined
  if (misura === "sqm") {
    const g = CIELO[verdetto]
    return g ? { esito: g.esito, testo: t(g.chiave) } : undefined
  }
  return { esito: ESITO[verdetto as Livello] ?? 0, testo: t(`measures.tilt.${verdetto as "go"}`) }
}

/** La classe del sito della notte; `undefined` nella finestra dell'oggetto, che non ne ha una. */
export const bortleDelSito = (m: Misure): number | null | undefined =>
  "site_bortle" in m ? (m.site_bortle ?? null) : undefined

/** Il gruppo (oggetto della notte, notte dell'oggetto) e il filtro scelti; `null`: tutti. */
export interface Scelta {
  gruppo: string | null
  filtro: string | null
}

/** I filtri che hanno frame nel gruppo scelto, nell'ordine dell'app. */
export function filtriDi(m: Misure, gruppo: string | null): Misure["filters"] {
  return m.filters.filter((f) => insieme(m, gruppo, f.name))
}

/** A filter's dot is dashed for unknown and none (board `blocco-2`, `data-vuoto`). */
export const vuotoDi = (x: TintaDelFiltro) => (x.vuoto || x.anello ? "true" : "false")

/** Il colore del filtro (tema.js `tinta`): l'ignoto e' un filo tratteggiato, senza filtro il
 *  tenue, piu' righe sono strisce oblique. */
export function tintaDi(passband: string | undefined): TintaDelFiltro {
  const variante = varianteDi(passband)
  if (variante === "ignoto") {
    return { fondo: "transparent", bordo: "var(--z-1-5) dashed var(--tenue)", vuoto: true }
  }
  if (variante === "senza") return { fondo: "var(--tenue)", anello: true }
  const indici = inchiostriDi(passband)
  return { fondo: indici.length > 1 ? strisce(indici) : inchiostro(indici[0] ?? 0) }
}

/** Lo stile di un pallino di filtro: fondo e, per ignoto e senza, il filo. */
export function pallinoDi(passband: string | undefined): { background: string; border?: string } {
  const t = tintaDi(passband)
  return t.bordo ? { background: t.fondo, border: t.bordo } : { background: t.fondo }
}

// what differs between frames, one word: the camera is the word every page says
const parolaDiversa = (d: Insieme["differs"][number]): string =>
  t(d === "camera" ? "kind.camera" : `measures.differs.${d}`)

/** Cosa cambia fra i frame, a parole: "camera e guadagno". */
export function diversi(differs: Insieme["differs"]): string {
  const parole = differs.map(parolaDiversa)
  if (parole.length < 2) return parole[0] ?? ""
  return t("unit.pair", { a: parole.slice(0, -1).join(", "), b: parole.at(-1) ?? "" })
}

/** Cosa cambia coi suoi valori (tavola MisureFrame `nonConf`); null se un valore manca. */
export function diversiCoiValori(
  differs: Insieme["differs"],
  valori: Insieme["differs_values"],
): string | null {
  const parti = differs.map((d) => {
    const v = valori?.[d]
    if (!v || v.length < 2) return null
    const scritti = v.map((x) =>
      typeof x === "string" ? x : d === "exposure" ? `${numero(x)} s` : numero(x),
    )
    const elenco = t("unit.pair", {
      a: scritti.slice(0, -1).join(", "),
      b: scritti.at(-1) ?? "",
    })
    return `${parolaDiversa(d)} (${elenco})`
  })
  return parti.every((p) => p !== null) && parti.length ? parti.join(", ") : null
}

/**
 * FWHM e SNR mediani in testa alla finestra (tavola, Riepilogo 165): la FWHM in secondi d'arco,
 * in pixel solo senza scala; con piu' produzioni insieme ne' l'SNR ne' i pixel (ADR 0022).
 */
export function medianeInTesta(m: Misure | undefined): Mediana[] {
  if (!m)
    return [
      { v: "\u2026", l: t("window.fwhm") },
      { v: "\u2026", l: t("window.snr") },
    ]
  const una = !("one_production" in m) || m.one_production
  const tutta = insieme(m, null, null)
  const arc = statistica(tutta, "fwhm_arcsec")?.median
  const chiave = arc != null || !una ? "fwhm_arcsec" : "fwhm_px"
  const kpi = [mediana(chiave, statistica(tutta, chiave), "window.fwhm")]
  return una ? [...kpi, mediana("snr", statistica(tutta, "snr"), "window.snr")] : kpi
}

/** Un numero in testa: valore, nome, e perche' manca quando manca (Marco 21/12, Issue #160). */
export interface Mediana {
  v: string
  l: string
  perche?: string
}

/** A head median written, with the measures' reason when it is missing. */
function mediana(chiave: string, s: Statistica | undefined, nome: Chiave): Mediana {
  const out: Mediana = { v: scritto(chiave, s?.median), l: t(nome) }
  if (s?.median == null) out.perche = t(s?.silent ? TACE[s.silent].oggetto : "measures.none")
  return out
}

// Why a tile has no median: still measuring, no value, SQM not for this filter, no camera bias.
type Tace = NonNullable<Statistica["silent"]>

/** Why a measure is silent, by window; the board says "in questa notte", the object's window
 *  keeps the sentence without the place. Tiles and head medians alike. */
export const TACE: Record<Tace, Record<Tipo, Chiave>> = {
  measuring: { notte: "measures.pending", oggetto: "measures.pending" },
  no_value: { notte: "measures.none", oggetto: "measures.none" },
  sqm_not_this_filter: { notte: "measures.sqm.notThisFilter", oggetto: "measures.sqm.noLOrColour" },
  needs_camera_bias: { notte: "measures.sqm.needsBias", oggetto: "measures.sqm.needsBias" },
}
