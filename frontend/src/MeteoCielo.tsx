import type { CSSProperties, KeyboardEvent, MouseEvent, TouchEvent } from "react"

import { bandeDi, confiniDi, type Tacco, tacchiDi } from "./CieloFasce"
import { lineaSpezzata } from "./componenti/disegno"
import {
  AsseDelGrafico,
  CursoreDelGrafico,
  FondoDelGrafico,
  LineaDelGrafico,
  OreDelGrafico,
  passoDaiTasti,
  passoSottoIlDito,
  PuntoDelGrafico,
  SvgDelGrafico,
} from "./componenti/Grafico"
import { quotaSulloZenit } from "./disegnoDellaLuna"
import { ESITO, PAROLA as PAROLA_ORA, SEGNO, TINTA } from "./componenti/esito"
import { numero, oraDelSito, oreEMinuti, t, maiuscola } from "./i18n"
import {
  type Codice,
  type Ora,
  conUnita,
  disegnate,
  FORME,
  livelloDellOra,
  nomeDellaMisura,
  parola,
  quota,
} from "./MeteoDati"
import { MeteoCieloTelefono } from "./MeteoCieloTelefono"
import { dataDi, dice, eGiorno, type Periodo } from "./MeteoPeriodo"

/**
 * The sky of the night (board v139 `chart`): twilight bands to the minute, the three cloud layers,
 * the Transparency line and the measures switched on; a thread that carries every card to an hour.
 * Nothing is computed here: every number is an hour the backend wrote, placed on its scale.
 */

/** Width of the night's sky chart in its own units, from shown_from to shown_until. */
const W = 1000
/** Cloud layers of the sky chart, high to low, with fill opacity, line opacity and width. */
const STRATI = [
  { campo: "cloud_high_pct", o: 0.1, so: 0.45, w: 1.25 },
  { campo: "cloud_mid_pct", o: 0.17, so: 0.6, w: 1.25 },
  { campo: "cloud_low_pct", o: 0.28, so: 0.9, w: 1.75 },
] as const

/** A measure on the chart: humidity in % on the left scale, one judged measure on the right. */
export type Accesa = "humidity" | Codice
/** Colour of humidity on the sky chart and its legend. */
export const UMIDITA = "var(--umidita)"
/** Colour of the Sun's curve on a day's chart and its legend (board `AL.SOLE`). */
export const SOLE = "var(--sole)"

/** Vertical position on the sky chart of a percentage, 0 at the bottom. */
export const y = (v: number) => 195 - (v / 100) * 185

/** SVG path of the filled area under a percentage curve, one piece per unbroken stretch. */
function area(punti: { x: number; v: number | null }[]): string {
  let d = ""
  let tratto: { x: number; v: number }[] = []
  const chiudi = () => {
    const a = tratto[0]
    const b = tratto[tratto.length - 1]
    if (a && b && tratto.length > 1) {
      d += `M${a.x.toFixed(1)} 195 ${tratto.map((p) => `L${p.x.toFixed(1)} ${y(p.v).toFixed(1)}`).join(" ")} L${b.x.toFixed(1)} 195 Z `
    }
    tratto = []
  }
  for (const p of punti) {
    if (p.v === null) chiudi()
    else tratto.push({ x: p.x, v: p.v })
  }
  chiudi()
  return d
}

// what the hour gives the night, its Ore di posa; for the Sun the hour's word
function cieloDellOra(qui: Ora, n: Periodo): string {
  if (!qui.judged && qui.exposure_s == null) return dice(n, "meteo.chart.outside")
  if (eGiorno(n) && qui.verdict) return t(PAROLA_ORA[ESITO[qui.verdict]])
  return qui.exposure_s == null
    ? maiuscola(t("state.unavailable.word"))
    : t("meteo.chart.exposure", { n: oreEMinuti(qui.exposure_s) })
}

// the Sun's altitude at a drawn hour, from the curve the backend wrote
function soleAllOra(qui: Ora, n: Periodo): { n: string; c: string; v: string }[] {
  if (!eGiorno(n)) return []
  const p = n.sun_track.find((s) => Date.parse(s.at) === Date.parse(qui.at))
  if (!p) return []
  const v =
    p.altitude_deg < 0
      ? t("meteo.day.below")
      : t("unit.deg", { n: numero(Math.round(p.altitude_deg)) })
  return [{ n: maiuscola(t("ui.word.sun")), c: SOLE, v }]
}

/** The tooltip's rows at the chosen hour: Transparency, the layers, the measures on, the sky. */
function righeDellOra(
  n: Periodo,
  qui: Ora,
  umidita: boolean,
  destra: Codice | undefined,
): { n: string; c: string; v: string }[] {
  const pct = (v: number | null) =>
    v === null ? maiuscola(t("state.unavailable.word")) : `${numero(Math.round(v))}%`
  const righe = [
    {
      n: t("dashboard.chart.transparency"),
      c: "var(--prot-barra)",
      v:
        qui.transparency == null
          ? maiuscola(t("state.unavailable.word"))
          : numero(Math.round(qui.transparency)),
    },
    { n: t("weather.measure.cloud_low"), c: "var(--prot-testo)", v: pct(qui.cloud_low_pct) },
    { n: t("meteo.chart.mid"), c: "var(--prot-tenue)", v: pct(qui.cloud_mid_pct) },
    { n: t("meteo.chart.high"), c: "var(--prot-tenue)", v: pct(qui.cloud_high_pct) },
  ]
  if (umidita) righe.push({ n: t("meteo.chart.humidity"), c: UMIDITA, v: pct(qui.humidity_pct) })
  righe.push(...soleAllOra(qui, n), ...righeDellaMisura(qui, destra))
  righe.push({
    n: maiuscola(t("ui.word.sky")),
    c: "var(--prot-barra)",
    v: cieloDellOra(qui, n),
  })
  return righe
}

/** The tooltip's rows of the measure on the right, and the dew threshold beside condensation. */
function righeDellaMisura(
  qui: Ora,
  destra: Codice | undefined,
): { n: string; c: string; v: string }[] {
  const forma = destra ? FORME[destra] : undefined
  const righe: { n: string; c: string; v: string }[] = []
  if (destra && forma) {
    const v = qui[forma.campo]
    const lv = livelloDellOra(qui, destra)
    righe.push({
      n: nomeDellaMisura(destra),
      c: "var(--prot-testo)",
      v:
        v === null
          ? maiuscola(t("state.unavailable.word"))
          : `${conUnita(destra, v)}${lv ? ` \u00b7 ${parola(destra, lv)}` : ""}`,
    })
    if (destra === "condensation") {
      righe.push({
        n: t("meteo.chart.dewThreshold"),
        c: "var(--prot-tenue)",
        v: conUnita(destra, qui.dew_threshold_c ?? null),
      })
    }
  }
  return righe
}

/** The right measure's word where it changes inside the window, and its coloured stretches. */
function misuraADestra(ore: Ora[], destra: Codice | undefined, x: (iso: string) => number) {
  const forma = destra ? FORME[destra] : undefined
  const parole: { x: number; v: number; lv: NonNullable<ReturnType<typeof livelloDellOra>> }[] = []
  const tratti: {
    a: Ora
    b: Ora
    va: number
    vb: number
    lv: ReturnType<typeof livelloDellOra>
    dentro: boolean
  }[] = []
  if (!destra || !forma) return { parole, tratti }
  let prima: string | null = null
  ore.forEach((o, i) => {
    const v = o[forma.campo]
    const lv = livelloDellOra(o, destra)
    const b = ore[i + 1]
    const vb = b?.[forma.campo] ?? null
    if (b && v !== null && vb !== null) tratti.push({ a: o, b, va: v, vb, lv, dentro: o.judged })
    if (v === null || !o.judged || !lv) {
      prima = null
      return
    }
    if (lv !== prima) parole.push({ x: x(o.at), v, lv })
    prima = lv
  })
  return { parole, tratti }
}

/** The chart worked out once for both forms: hours, places, the right measure, the thread's hour. */
/** The drawn hours and the place of an instant on the chart, from shown_from to shown_until. */
function scalaDelCielo(n: Periodo) {
  const ore = disegnate(n)
  const t0 = Date.parse(n.shown_from ?? ore[0]?.at ?? "")
  const t1 = Date.parse(n.shown_until ?? ore[ore.length - 1]?.at ?? "")
  const x = (iso: string) => Math.min(W, Math.max(0, ((Date.parse(iso) - t0) / (t1 - t0 || 1)) * W))
  return { ore, x }
}

/** What the thread says at its hour: the rows, the same as one line, and the hour. */
function dettoDellOra(
  n: Periodo,
  qui: Ora | undefined,
  umidita: boolean,
  destra: Codice | undefined,
) {
  const righe = qui ? righeDellOra(n, qui, umidita, destra) : []
  return {
    righe,
    valori: righe.map((r) => `${r.n} ${r.v}`).join(", "),
    oraQui: qui ? oraDelSito(qui.at) : "",
  }
}

/** The Sun over the horizon on the percent scale, the zenith at the top; nothing below it, nor on
 *  a night (board `body`). */
function puntiDelSole(n: Periodo, x: (iso: string) => number): { x: number; v: number | null }[] {
  if (!eGiorno(n)) return []
  return n.sun_track.map((p) => {
    const quotaSole = quotaSulloZenit(p.altitude_deg)
    return { x: x(p.at), v: quotaSole < 0 ? null : quotaSole }
  })
}

/** Everything the sky chart draws for a night: scale, layers, bands, measure, the hour read. */
export function datiDelCielo(n: Periodo, accese: Accesa[], ora: number | null) {
  const { ore, x } = scalaDelCielo(n)
  const fasce = n.sky_bands ?? []
  const destra = accese.find((a): a is Codice => a !== "humidity")
  const misura = destra ? n.measures.find((m) => m.code === destra) : undefined
  const umidita = accese.includes("humidity")
  const qui = ora === null ? undefined : ore[ora]
  // what a trend's mean is said over: the dark, or the day
  const giudicate = fasce.filter((b) => b.kind === (eGiorno(n) ? "day" : "dark"))
  return {
    ore,
    x,
    punti: (f: (o: Ora) => number | null) => ore.map((o) => ({ x: x(o.at), v: f(o) })),
    interattivo: !n.trend && ore.length > 0,
    fasce,
    confini: confiniDi(fasce, x, eGiorno(n) ? "day" : "dark"),
    sole: puntiDelSole(n, x),
    // the first hour without the clouds: hatched from there, and said
    manca: n.trend ? -1 : ore.findIndex((o) => o.cloud_low_pct === null),
    destra,
    misura,
    yd: (v: number) => 185 - Math.max(0, Math.min(1, quota(misura, v))) * 160,
    umidita,
    qui,
    sinistra: qui ? x(qui.at) / 10 : 0,
    ...dettoDellOra(n, qui, umidita, destra),
    ...misuraADestra(ore, destra, x),
    media: n.cloud_total_pct ?? 0,
    primoBuio: giudicate[0],
    ultimoBuio: giudicate[giudicate.length - 1],
  }
}

/** The thread moved by keys: arrows an hour, Home and End the ends, Esc back to the night. */
function tastoDelCielo(
  ev: KeyboardEvent<HTMLDivElement>,
  ora: number | null,
  ultima: number,
  scegliOra: (i: number | null) => void,
) {
  if (ev.key === "Escape") {
    scegliOra(null)
    return
  }
  const i = passoDaiTasti(ev.key, false, ora ?? 0, ultima + 1)
  if (i === null) return
  ev.preventDefault()
  scegliOra(i)
}

/** The chart's area as a slider over the hours: finger, mouse and keys; a picture on a trend.
 *  `lascia`: the mouse leaving goes back to the night (not on the phone, where a tap stays). */
export function gestiDelCielo(
  c: ReturnType<typeof datiDelCielo>,
  ora: number | null,
  scegliOra: (i: number | null) => void,
  aria: string,
  lascia: boolean,
) {
  const { ore, x } = c
  if (!c.interattivo) return { tabIndex: -1, role: "img", "aria-label": aria }
  const muovi = (ev: MouseEvent<HTMLDivElement> | TouchEvent<HTMLDivElement>) => {
    const migliore = passoSottoIlDito(ev, ore.length, (i) => x(ore[i]?.at ?? "") / W)
    if (migliore !== ora) scegliOra(migliore)
  }
  return {
    onMouseMove: muovi,
    onMouseLeave: lascia ? () => scegliOra(null) : undefined,
    onTouchStart: muovi,
    onTouchMove: muovi,
    onKeyDown: (ev: KeyboardEvent<HTMLDivElement>) =>
      tastoDelCielo(ev, ora, ore.length - 1, scegliOra),
    tabIndex: 0,
    role: "slider",
    "aria-label": aria,
    "aria-valuemin": 0,
    "aria-valuemax": ore.length - 1,
    "aria-valuenow": ora ?? 0,
    "aria-valuetext": c.qui ? t("unit.atValues", { ora: c.oraQui, valori: c.valori }) : undefined,
  }
}

/** The hatch the chart wears from the first hour without clouds. */
export function MotivoDelMancante({ notte }: { notte: string }) {
  return (
    <defs>
      <pattern
        id={`meteo-manca-${notte}`}
        width={6}
        height={6}
        patternUnits="userSpaceOnUse"
        patternTransform="rotate(45)"
      >
        <line
          x1={0}
          y1={0}
          x2={0}
          y2={6}
          stroke="var(--prot-tenue)"
          strokeOpacity={0.5}
          strokeWidth={1.5}
        />
      </pattern>
    </defs>
  )
}

/** The hatched stretch from `x` to the chart's end: the hours without clouds. */
export function MancanteDelCielo({ x, notte }: { x: number; notte: string }) {
  return <rect x={x} y={0} width={W - x} height={195} fill={`url(#meteo-manca-${notte})`} />
}

/** The three cloud layers, each an area and its edge; `anima`: they come in one after another. */
export function StratiDelCielo({
  punti,
  anima = false,
}: {
  punti: ReturnType<typeof datiDelCielo>["punti"]
  anima?: boolean
}) {
  return STRATI.map((s, k) => {
    const p = punti((o) => o[s.campo])
    return (
      <g
        key={s.campo}
        data-moto={anima ? "appare" : undefined}
        style={{ "--grafico-ritardo": `${k * 0.1}s` } as CSSProperties}
      >
        <path d={area(p)} fill="var(--prot-testo)" fillOpacity={s.o} />
        <path
          d={lineaSpezzata(p, y)}
          fill="none"
          stroke="var(--prot-testo)"
          strokeOpacity={s.so}
          strokeWidth={s.w}
          vectorEffect="non-scaling-stroke"
          strokeLinejoin="round"
        />
      </g>
    )
  })
}

// [T] Meteo v139 `LVC`: a judged stretch in the outcome's fixed ink, the rest quiet
const PAROLA = {
  0: "al-pillola--buona",
  1: "al-pillola--incerta",
  2: "al-pillola--non-adatta",
} as const

/** What the sky chart draws, the same on desktop and phone. */
export interface CieloDaDisegnare {
  notte: Periodo
  accese: Accesa[]
  /** The hour the thread is on, as an index of the drawn hours; `null`: the night. */
  ora: number | null
  scegliOra: (i: number | null) => void
  telefono: boolean
  aria: string
}

/** Sky chart of a night: twilight bands, cloud layers, Transparency, chosen measures, hour thread.
 *  The phone keeps its v76 drawing (`MeteoCieloTelefono`) until step 48. */
export function MeteoCielo(props: CieloDaDisegnare) {
  if (props.telefono) return <MeteoCieloTelefono {...props} />
  return <CieloDesktop {...props} />
}

// [T] Meteo.dc.html 459-545, `chart`: the sheet's hours chart on the pieces of `grafico.js`
function CieloDesktop({
  notte: n,
  accese,
  ora,
  scegliOra,
  aria,
}: Omit<CieloDaDisegnare, "telefono">) {
  const c = datiDelCielo(n, accese, ora)
  const { x, interattivo, qui } = c
  const mancaDa = c.ore[c.manca]
  return (
    <div className="al-grafico-ore">
      <OreDelGrafico confini={c.confini} />
      <div className="al-grafico-ore__cielo">
        <AsseDelGrafico etichette={["100%", "50%", "0"]} />
        <div
          className="al-grafico-ore__area"
          data-attivo={interattivo ? "si" : "no"}
          {...gestiDelCielo(c, ora, scegliOra, aria, true)}
        >
          <SvgDelGrafico>
            <MotivoDelMancante notte={dataDi(n)} />
            <FondoDelGrafico bande={bandeDi(c.fasce, x)} crepuscoli={c.confini.map((b) => b.x)} />
            <CurvaDelSole punti={c.sole} />
            {!n.trend && <StratiDelCielo punti={c.punti} anima />}
            {mancaDa && <MancanteDelCielo x={x(mancaDa.at)} notte={dataDi(n)} />}
            <LineeDelCielo c={c} trend={n.trend} />
          </SvgDelGrafico>
          <ScritteDelCielo c={c} n={n} />
          {interattivo && qui && <FiloDelCielo c={c} qui={qui} />}
        </div>
      </div>
    </div>
  )
}

/** The Sun's altitude over a day, dashed; nothing on a night (board `body`). */
export function CurvaDelSole({ punti }: { punti: ReturnType<typeof datiDelCielo>["sole"] }) {
  if (punti.length === 0) return null
  return (
    <path
      data-curva="sole"
      d={lineaSpezzata(punti, y)}
      fill="none"
      stroke={SOLE}
      strokeWidth={1.75}
      strokeDasharray="6 4"
      vectorEffect="non-scaling-stroke"
      strokeLinecap="round"
    />
  )
}

/** The chart's lines over the clouds: Transparency, humidity, dew threshold, the right-hand
 *  measure judged hour by hour, and the trend's mean. */
function LineeDelCielo({ c, trend }: { c: ReturnType<typeof datiDelCielo>; trend: boolean }) {
  const { x, punti, destra, yd } = c
  return (
    <>
      {!trend && (
        <LineaDelGrafico
          d={lineaSpezzata(
            punti((o) => o.transparency ?? null),
            y,
          )}
          c="var(--prot-barra)"
          alone
        />
      )}
      {c.umidita && (
        <LineaDelGrafico
          d={lineaSpezzata(
            punti((o) => o.humidity_pct),
            y,
          )}
          c={UMIDITA}
        />
      )}
      {destra === "condensation" && (
        <path
          d={lineaSpezzata(
            punti((o) => o.dew_threshold_c ?? null),
            yd,
          )}
          fill="none"
          stroke="var(--prot-testo)"
          strokeOpacity={0.85}
          strokeWidth={1.5}
          strokeDasharray="6 4"
          vectorEffect="non-scaling-stroke"
        />
      )}
      {c.tratti.map((s) => (
        <path
          key={s.a.at}
          d={`M${x(s.a.at).toFixed(1)} ${yd(s.va).toFixed(1)} L${x(s.b.at).toFixed(1)} ${yd(s.vb).toFixed(1)}`}
          fill="none"
          stroke={s.dentro && s.lv ? TINTA[ESITO[s.lv]].testo : "var(--prot-tenue)"}
          strokeOpacity={s.dentro ? 1 : 0.45}
          strokeWidth={s.dentro ? 2.5 : 1.25}
          vectorEffect="non-scaling-stroke"
          strokeLinecap="round"
        />
      ))}
      {trend && c.primoBuio && c.ultimoBuio && (
        <line
          x1={x(c.primoBuio.starts_at)}
          x2={x(c.ultimoBuio.ends_at)}
          y1={y(c.media)}
          y2={y(c.media)}
          stroke="var(--prot-testo)"
          strokeWidth={1.75}
          strokeDasharray="6 5"
          vectorEffect="non-scaling-stroke"
        />
      )}
    </>
  )
}

/** The trend's sky in words, on its line from the dark's start, or from the day's. */
function NotaDellaTendenza({
  n,
  cielo,
  media,
}: {
  n: Periodo
  cielo: NonNullable<Periodo["sky_word"]>
  media: number
}) {
  return (
    <span
      className="al-meteo__tendenza-nota al-tinta--testo"
      style={
        {
          "--tendenza-x": eGiorno(n) ? "12%" : "21%",
          "--tendenza-y": `${y(media) / 2}%`,
        } as CSSProperties
      }
    >
      {dice(n, "meteo.chart.trend", {
        cielo: t(`weather.sky.word.${cielo}`),
        pct: numero(n.cloud_shown_pct ?? 0),
      })}
    </span>
  )
}

/** The words on the chart: where the clouds stop, the trend's sky, the measure's judgements and
 *  its scale on the right. */
function ScritteDelCielo({ c, n }: { c: ReturnType<typeof datiDelCielo>; n: Periodo }) {
  const { x, destra, misura, yd } = c
  const mancaDa = c.ore[c.manca]
  return (
    <>
      {mancaDa && (
        <span
          className="al-meteo__mancanti al-fondo--carta al-tinta--testo"
          style={{ "--mancanti-x": `${x(mancaDa.at) / 10 + 1}%` } as CSSProperties}
        >
          {t("meteo.chart.missing", { ora: oraDelSito(mancaDa.at) })}
        </span>
      )}
      {n.trend && n.sky_word && <NotaDellaTendenza n={n} cielo={n.sky_word} media={c.media} />}
      {destra &&
        c.parole.map((p) => (
          <span
            key={`w${p.x}`}
            className={`al-pillola al-pillola--micro al-meteo__parola ${PAROLA[ESITO[p.lv]]}`}
            style={
              {
                "--parola-x": `${p.x / 10}%`,
                "--parola-y": `${yd(p.v) / 2}%`,
                "--grafico-ritardo": `${(0.15 + (p.x / W) * 0.8).toFixed(2)}s`,
              } as CSSProperties
            }
          >
            {SEGNO[ESITO[p.lv]]} {parola(destra, p.lv)}
          </span>
        ))}
      {destra &&
        misura?.axis_max != null &&
        misura.axis_min != null &&
        [
          [misura.axis_max, 12.5],
          [misura.axis_min, 92.5],
        ].map(([v, top]) => (
          <span
            key={`ax${top}`}
            className="al-meteo__asse-misura al-tinta--tenue"
            style={{ "--asse-y": `${top}%` } as CSSProperties}
          >
            {conUnita(destra, v ?? 0)}
          </span>
        ))}
    </>
  )
}

/** The hours under the chart: every two hours, every four on the phone. A day reads them off the
 *  Sun's curve, which a trend has too. */
export function oreSotto(n: Periodo, telefono: boolean): Tacco[] {
  const { ore, x } = scalaDelCielo(n)
  return tacchiDi(eGiorno(n) ? n.sun_track : ore, x, telefono ? 4 : 2)
}

// [T] Meteo.dc.html 530-545: the thread, its point on the Transparency and the hour's tooltip
function FiloDelCielo({ c, qui }: { c: ReturnType<typeof datiDelCielo>; qui: Ora }) {
  const sinistra = c.sinistra
  return (
    <>
      <CursoreDelGrafico x={sinistra} />
      {qui.transparency != null && (
        <PuntoDelGrafico x={sinistra} y={y(qui.transparency) / 2} c="var(--prot-barra)" />
      )}
      <div
        className="al-riquadro al-riquadro--lista al-nuvoletta-grafico"
        role="tooltip"
        data-lato={sinistra > 60 ? "sinistra" : "destra"}
        style={{ "--nuvoletta-x": `${sinistra}%` } as CSSProperties}
      >
        <b className="al-nuvoletta-grafico-ora">{t("unit.at", { ora: c.oraQui })}</b>
        {c.righe.map((r) => (
          <span key={r.n} className="al-nuvoletta-grafico-riga">
            <i
              className="al-nuvoletta-grafico-segno"
              style={{ "--segno-colore": r.c } as CSSProperties}
            />
            <span className="al-nuvoletta-grafico-nome">{r.n}</span>
            <b className="al-nuvoletta-grafico-valore">{r.v}</b>
          </span>
        ))}
      </div>
    </>
  )
}
