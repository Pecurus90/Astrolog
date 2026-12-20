import {
  type CSSProperties,
  type KeyboardEvent,
  type MouseEvent,
  type TouchEvent,
  useState,
} from "react"

import { bandeDi, confiniDi, type Fascia } from "./CieloFasce"
import { Carta } from "./componenti/Carta"
import { lineaSpezzata } from "./componenti/disegno"
import {
  AreaDelGrafico,
  CursoreDelGrafico,
  FondoDelGrafico,
  LineaDelGrafico,
  passoSottoIlDito,
  PuntoDelGrafico,
  SvgDelGrafico,
} from "./componenti/Grafico"
import { Pillola } from "./componenti/Pillola"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { Ripresa } from "./componenti/Ripresa"
import type { Formato } from "./componenti/Tema"
import {
  type Breve,
  type NotteMeteo,
  nomeDellaBanda,
  orePosa,
  pillolaDellaNotte,
  ripresaDiStanotte,
  sottoDellaNotte,
} from "./DashboardDati"
import type { TonightOut as Stanotte } from "./api/tipi"
import { quotaSulloZenit, ZENIT_DEG } from "./disegnoDellaLuna"
import { giornoDelMese, giornoIso, numero, oraDelSito, oreEMinuti, t } from "./i18n"
import { buioDellaNotte, trattiDelBuio, trattiSenzaLuna } from "./Stanotte"

/**
 * The Dashboard's big card (board v139, `Dashboard.dc.html` 29-38): tonight's chart, the Night
 * view (Transparency hour by hour and the Moon) or the Solar System one (the four planets and
 * the Moon). Times and heights arrive from `/tonight` and `/weather`; here they are only placed.
 * The phone keeps its v76 card (`DashboardNotteTelefono`) until step 48.
 */

// The tonight chart's tab: Night (transparency and Moon) or Solar System (planets and Moon).
type Vista = "notte" | "sole"
/** One line on the tonight chart: name, points, colour, dashed or not, hover text per point. */
export type Serie = {
  n: string
  punti: { x: number; v: number }[]
  c: string
  tratteggio?: boolean
  scrivi: (v: number) => string
}

// Width of the tonight chart in its own units: the night from start to end.
const W = 1000
// Planets drawn on the tonight chart's Sun view.
const PIANETI = ["saturn", "jupiter", "mars", "venus"] as const
// Line colour of each planet on the tonight chart.
const COLORE_PIANETA = {
  saturn: "var(--pianeta-0)",
  jupiter: "var(--pianeta-1)",
  mars: "var(--pianeta-2)",
  venus: "var(--pianeta-3)",
}
// Line colour of the Moon on the tonight chart.
const LUNA = "var(--luna-linea)"

/** The chart's head for the shown tab: label, big value, pill and its outcome, the line under. */
export type Testa = {
  label: string
  value: string
  pill: string
  esito: 0 | 1 | 2 | "neutra"
  sub: string
  /** The night with its forecast: the board (`hv.normale`) draws no line under the number. */
  normale?: boolean
}

// An altitude as rounded degrees, or "below the horizon" when negative.
const sottoOrizzonte = (a: number) =>
  a < 0 ? t("dashboard.chart.below") : `${numero(Math.round(a))}\u00b0`

/** The head of the Night view: exposure hours, or what is known without the forecast. */
function testaDellaNotte(s: Stanotte, w: Breve | null): Testa {
  if (s.night === null) {
    return {
      label: t("dashboard.head.dark"),
      value: "?",
      pill: t("dashboard.head.noZone.pill"),
      esito: "neutra",
      sub: t("dashboard.head.noZone.sub"),
    }
  }
  if (s.dark_s === 0) {
    return {
      label: t("dashboard.head.dark"),
      value: t("weather.verdict.noNight"),
      pill: t("dashboard.head.polar.pill"),
      esito: "neutra",
      sub: s.dark_returns
        ? t("dashboard.head.polar.subUntil", { data: giornoDelMese(s.dark_returns) })
        : t("dashboard.head.polar.sub"),
    }
  }
  if (!w || !w.verdict || w.exposure_s == null) {
    return {
      label: t("dashboard.head.darkComputed"),
      value: s.dark_s ? oreEMinuti(s.dark_s) : "?",
      pill: t("dashboard.head.noWeather.pill"),
      esito: "neutra",
      sub: [buioDellaNotte(s), t("dashboard.head.noWeather.sub")].filter(Boolean).join(" \u00b7 "),
    }
  }
  const p = pillolaDellaNotte(w.verdict)
  return {
    label: t("dashboard.head.exposure"),
    value: orePosa(w.exposure_s),
    pill: p.testo,
    esito: p.esito,
    sub: sottoDellaNotte(s, w),
    normale: true,
  }
}

/** The head of the Solar System view: the highest planet tonight and the others' rise or set. */
function testaDelSole(s: Stanotte): Testa | null {
  // the backend chose it (`highest_planet`): here it is only found by its key
  const alto = s.planets.find((p) => p.key === s.highest_planet)
  const h = alto?.highest
  if (!alto || !h) return null
  const altri = s.planets
    .filter((p) => p !== alto)
    .map((p) => quandoDelPianeta(p))
    .filter(Boolean)
  return {
    label: t("dashboard.head.solar"),
    value: alto.name,
    pill: t("dashboard.head.solar.pill", {
      gradi: numero(Math.round(h.altitude_deg)),
      ora: oraDelSito(h.at),
    }),
    esito: "neutra",
    sub: altri.join(" \u00b7 "),
  }
}

/** "Giove sorge alle 22:10" in the head, "sorge 22:10" in the legend. */
function quandoDelPianeta(p: Stanotte["planets"][number], conNome = true): string {
  const nome = p.name
  const k = conNome ? "" : ".short"
  if (p.rise) return t(`dashboard.planet.rises${k}`, { nome, ora: oraDelSito(p.rise) })
  if (p.set) return t(`dashboard.planet.sets${k}`, { nome, ora: oraDelSito(p.set) })
  if (!p.highest) return ""
  return t(`dashboard.planet.top${k}`, { nome, gradi: numero(Math.round(p.highest.altitude_deg)) })
}

/** The legend's dark: "20:48-05:48, senza Luna 20:48-23:40". */
function notaDelBuio(s: Stanotte): string {
  const buio = trattiDelBuio(s)
  const senza = trattiSenzaLuna(s)
  const parti = buio ? [buio] : []
  if (senza) parti.push(t("frame.tonight.moonless", { tratti: senza }))
  return parti.join(" \u00b7 ")
}

/** "sorge 09:49" or "sorge domani 09:49": after the night's date it is tomorrow. */
export function quandoDellEvento(s: Stanotte, k: "rise" | "set" | "at", istante: string): string {
  const domani = s.night !== null && giornoIso(istante) > s.night
  return t(`dashboard.moon.${k}${domani ? ".tomorrow" : ""}`, { ora: oraDelSito(istante) })
}

/** "sorge 23:40, tramonta domani 15:17" in time order, or the Moon that does not rise or set. */
export function quandoDellaLuna(s: Stanotte): string {
  const l = s.moon
  if (!l) return ""
  if (!l.rise && !l.set)
    return l.highest.altitude_deg < 0 ? t("dashboard.moon.never") : t("dashboard.moon.always")
  const eventi = [
    ...(l.rise ? [{ k: "rise" as const, at: l.rise }] : []),
    ...(l.set ? [{ k: "set" as const, at: l.set }] : []),
  ].sort((a, b) => Date.parse(a.at) - Date.parse(b.at))
  const detti = eventi.map((e) => quandoDellEvento(s, e.k, e.at))
  if (!l.rise) detti.push(t("dashboard.moon.noRiseTonight"))
  if (!l.set) detti.push(t("dashboard.moon.noSetTonight"))
  return detti.join(" \u00b7 ")
}

/** The chart's time axis: place of an instant, inside or not, the forecast's hours, half an hour. */
type Asse = {
  x: (iso: string) => number
  dentro: (iso: string) => boolean
  ore: NotteMeteo["hours"]
  mezzora: number
  /** A stretch from `a` to `b` overlaps the chart's span. */
  copre: (a: string, b: string) => boolean
}

/** The time axis of the chart's span, from its start and end instants. */
function asseDi(chart: Stanotte["chart"], notte: NotteMeteo | undefined): Asse {
  const t0 = chart ? Date.parse(chart.starts_at) : 0
  const t1 = chart ? Date.parse(chart.ends_at) : 1
  const dentro = (iso: string) => {
    const ms = Date.parse(iso)
    return ms >= t0 && ms <= t1
  }
  return {
    x: (iso) => Math.min(W, Math.max(0, ((Date.parse(iso) - t0) / (t1 - t0)) * W)),
    dentro,
    ore: (notte?.hours ?? []).filter((o) => o.transparency != null && dentro(o.at)),
    mezzora: (1800000 / (t1 - t0)) * W,
    copre: (a, b) => Date.parse(b) > t0 && Date.parse(a) < t1,
  }
}

/** Where the drawn line passes at `xx`: outside its stretches, null. */
function sullaLinea(punti: Serie["punti"], xx: number): number | null {
  const k = punti.findIndex((p) => p.x >= xx)
  const b = punti[k]
  const a = punti[k - 1]
  if (b && b.x === xx) return b.v < 0 ? null : b.v
  if (!a || !b || a.v < 0 || b.v < 0) return null
  return a.v + ((b.v - a.v) * (xx - a.x)) / (b.x - a.x)
}

/** The area under the first curve, down to the floor; none without the forecast's hours. */
function areaDi(prima: Serie | undefined, y: (v: number) => number): string {
  if (!prima?.punti.length) return ""
  const p = prima.punti
  const su = p.map((q) => `L${q.x.toFixed(1)} ${y(q.v).toFixed(1)}`).join(" ")
  return `M${p[0]?.x ?? 0} 195 ${su} L${p[p.length - 1]?.x ?? 0} 195 Z`
}

/** Every two whole hours, read in the site's zone from the curve's steps. */
function tacchiDi(passi: { at: string }[], x: (iso: string) => number) {
  return passi
    .filter((p) => {
      const o = oraDelSito(p.at)
      return o.endsWith(":00") && Number(o.slice(0, 2)) % 2 === 0
    })
    .map((p) => ({ h: oraDelSito(p.at).slice(0, 2), x: x(p.at) / 10 }))
}

/** The shooting band's stretches, in percent of the chart: from, length, broad or narrow. */
function trattiDi(s: Stanotte, x: (iso: string) => number) {
  return (s.shooting ?? []).map((tr, k) => {
    const a = x(tr.starts_at) / 10
    return {
      k: tr.starts_at,
      primo: k === 0,
      a,
      l: x(tr.ends_at) / 10 - a,
      larga: tr.band === "broadband",
      nome: nomeDellaBanda(tr.band),
    }
  })
}

/** The curves of the shown view, on the chart's 1000 units: the Night's or the Solar System's. */
function serieDi(
  s: Stanotte,
  v: Vista,
  { x, dentro, ore, mezzora }: Asse,
): { serie: Serie[]; passi: NonNullable<Stanotte["moon"]>["track"] } {
  const passi = (s.moon?.track ?? []).filter((p) => dentro(p.at))
  const luna: Serie = {
    n: t("dashboard.chart.moon.name"),
    punti: passi.map((p) => ({
      x: x(p.at),
      v: v === "notte" ? quotaSulloZenit(p.altitude_deg) : p.altitude_deg < 0 ? -1 : p.altitude_deg,
    })),
    c: LUNA,
    tratteggio: true,
    scrivi: (i) => {
      const p = passi[i]
      if (!p) return ""
      const ms = Date.parse(p.at)
      const tratto = (s.shooting ?? []).find(
        (r) => Date.parse(r.starts_at) <= ms && ms < Date.parse(r.ends_at),
      )
      return (
        sottoOrizzonte(p.altitude_deg) +
        (p.altitude_deg >= 0 && s.moon
          ? t("dashboard.chart.moon.lit", { pct: numero(s.moon.illumination_pct) })
          : "") +
        (tratto ? ` \u00b7 ${nomeDellaBanda(tratto.band)}` : "")
      )
    },
  }
  if (v === "notte") {
    const trasparenza: Serie[] = ore.length
      ? [
          {
            n: t("dashboard.chart.transparency"),
            punti: ore.map((o) => ({
              x: x(o.at) + mezzora,
              v: o.transparency ?? 0,
            })),
            c: "var(--prot-barra)",
            scrivi: (i: number) => {
              const at = passi[i]?.at
              const o = at
                ? ore.find(
                    (h) =>
                      Date.parse(h.at) <= Date.parse(at) &&
                      Date.parse(at) < Date.parse(h.at) + 3600000,
                  )
                : undefined
              return o?.transparency != null
                ? numero(Math.round(o.transparency))
                : t("state.unavailable.word")
            },
          },
        ]
      : []
    return { serie: [...trasparenza, luna], passi }
  }
  const pianeti = PIANETI.flatMap((k) => {
    const p = s.planets.find((q) => q.key === k)
    if (!p) return []
    const punti = p.track.filter((q) => dentro(q.at))
    return [
      {
        n: p.name,
        punti: punti.map((q) => ({ x: x(q.at), v: q.altitude_deg })),
        c: COLORE_PIANETA[k],
        scrivi: (i: number) => {
          const at = passi[i]?.at
          const q = at ? punti.find((r) => Date.parse(r.at) === Date.parse(at)) : undefined
          return q ? sottoOrizzonte(q.altitude_deg) : t("state.unavailable.word")
        },
      },
    ]
  })
  return { serie: [...pianeti, luna], passi }
}

/** The legend under the chart: each curve with its colour and when it rises or sets. */
function legendaDi(s: Stanotte, v: Vista, conOre: boolean) {
  const luna = { n: t("dashboard.chart.moon.name"), c: LUNA, note: quandoDellaLuna(s) }
  if (v === "notte")
    return [
      {
        n: t("dashboard.legend.transparency"),
        c: "var(--prot-barra)",
        note: conOre ? "" : t("dashboard.legend.needsForecast"),
      },
      luna,
      { n: t("dashboard.legend.dark"), c: "var(--prot-tenue)", note: notaDelBuio(s) },
    ]
  return [
    ...PIANETI.flatMap((k) => {
      const p = s.planets.find((q) => q.key === k)
      return p ? [{ n: p.name, c: COLORE_PIANETA[k], note: quandoDelPianeta(p, false) }] : []
    }),
    luna,
  ]
}

/** The key of the sky's bands: day with the sunset, the twilights, the dark, the sunrise. */
function chiaveDi(s: Stanotte, fasce: readonly Fascia[]): { n: string; o: number }[] {
  const tramonto = fasce[0]?.kind === "day" ? fasce[0].ends_at : null
  const ultima = fasce[fasce.length - 1]
  const alba = ultima?.kind === "day" ? ultima.starts_at : null
  const buio = trattiDelBuio(s)
  return [
    {
      n: tramonto
        ? t("dashboard.band.day.sunset", { ora: oraDelSito(tramonto) })
        : t("dashboard.band.day"),
      o: 0,
    },
    { n: t("dashboard.band.civil"), o: 1 },
    { n: t("dashboard.band.nautical"), o: 2 },
    { n: t("dashboard.band.astronomical"), o: 3 },
    { n: buio ? t("frame.tonight.dark", { tratti: buio }) : t("dashboard.band.dark"), o: 4 },
    ...(alba ? [{ n: t("dashboard.band.sunrise", { ora: oraDelSito(alba) }), o: 0 }] : []),
  ]
}

/**
 * Tonight's chart, worked out once for both forms: the head, the curves, the bands, the moment
 * the pointer chose and its values, the legends. Only placing: nothing here judges.
 */
export function useGraficoDellaNotte(s: Stanotte, notte: NotteMeteo | undefined) {
  const [vista, setVista] = useState<Vista>("notte")
  const chart = s.chart
  const { v, testa, sole } = vistaDi(s, vista)
  const notturna = v === "notte"
  const asse = asseDi(chart, notte)
  const { x } = asse
  const vmax = notturna ? 100 : ZENIT_DEG
  const { serie, passi } = serieDi(s, v, asse)
  const y = (val: number) => 195 - (val / vmax) * 185
  const fasce = s.sky_bands.filter((b) => asse.copre(b.starts_at, b.ends_at))
  const c = useCursore(passi, x, inizioDi(passi, chart))
  const m = momentoDi(passi[c.idx], serie, x, y)
  const valori = serie.map((sr) => `${sr.n} ${sr.scrivi(c.idx)}`).join(", ")
  const scegli = (k: Vista) => () => {
    setVista(k)
    c.scorda()
  }
  const viste = [
    { l: t("dashboard.view.night"), sel: notturna, on: scegli("notte") },
    ...(sole ? [{ l: t("dashboard.view.solar"), sel: !notturna, on: scegli("sole") }] : []),
  ]
  return {
    v,
    testa,
    rip: notturna ? ripresaDiStanotte(s) : null,
    serie,
    x,
    // a stretch below the horizon (negative) breaks the curve
    linea: (p: Serie["punti"]) => lineaSpezzata(p, y, (v) => v < 0),
    area: notturna && asse.ore.length ? areaDi(serie[0], y) : "",
    fasce,
    confini: confiniDi(fasce, x),
    idx: c.idx,
    qui: m.qui,
    sinistra: m.sinistra,
    sopra: c.sopra,
    ora: m.ora,
    cursore: {
      ...c.gesti,
      tabIndex: 0,
      role: "slider",
      "aria-label": t("dashboard.chart.aria", {
        label: testa.label,
        value: testa.value,
        sub: testa.sub,
      }),
      "aria-valuemin": 0,
      "aria-valuemax": c.ultimo,
      "aria-valuenow": c.idx,
      "aria-valuetext": t("unit.atValues", { ora: m.ora, valori }),
    },
    viste,
    legenda: legendaDi(s, v, asse.ore.length > 0),
    chiave: chiaveDi(s, fasce),
    tacchi: tacchiDi(passi, x),
    tratti: notturna ? trattiDi(s, x) : [],
    punti: m.punti,
    disegnato: chart !== null && chart !== undefined,
  }
}

/** The shown view and its head: the Solar System only with a highest planet to say. */
function vistaDi(s: Stanotte, vista: Vista) {
  const sole = testaDelSole(s)
  if (vista === "sole" && sole) return { v: "sole" as Vista, testa: sole, sole }
  return { v: "notte" as Vista, testa: testaDellaNotte(s, s.weather ?? null), sole }
}

/** The cursor's first step: where astronomical dark starts, else the first. */
function inizioDi(passi: { at: string }[], chart: Stanotte["chart"]): number {
  const buio = chart?.dark_from
  const i = buio ? passi.findIndex((p) => Date.parse(p.at) >= Date.parse(buio)) : -1
  return i < 0 ? 0 : i
}

/** The chosen step: its time, its place in percent, a point on each curve that passes there. */
function momentoDi(
  qui: { at: string } | undefined,
  serie: Serie[],
  x: (iso: string) => number,
  y: (v: number) => number,
) {
  if (!qui) return { qui, ora: "", sinistra: 0, punti: [] }
  const xx = x(qui.at)
  const punti = serie.flatMap((sr, k) => {
    const val = sullaLinea(sr.punti, xx)
    return val == null ? [] : [{ sr, k, y: y(val) / 2 }]
  })
  return { qui, ora: oraDelSito(qui.at), sinistra: xx / 10, punti }
}

/**
 * The chart's cursor: the step the pointer, the finger or the keys chose, else `inizio`; arrows
 * by one, with Shift by four, Home and End, never out of the night.
 */
function useCursore(passi: { at: string }[], x: (iso: string) => number, inizio: number) {
  const [sopra, setSopra] = useState<number | null>(null)
  const N = passi.length
  const idx = sopra ?? inizio
  const ultimo = Math.max(0, N - 1)
  const muovi = (ev: MouseEvent<HTMLDivElement> | TouchEvent<HTMLDivElement>) => {
    const i = passoSottoIlDito(ev, passi.length, (k) => x(passi[k]?.at ?? "") / W)
    if (i !== sopra) setSopra(i)
  }
  const tasto = (ev: KeyboardEvent<HTMLDivElement>) => {
    const i = passoDaiTasti(ev.key, ev.shiftKey, idx, N)
    if (i === null) return
    ev.preventDefault()
    setSopra(i)
  }
  return {
    idx,
    sopra,
    ultimo,
    scorda: () => setSopra(null),
    gesti: { onMouseMove: muovi, onTouchStart: muovi, onTouchMove: muovi, onKeyDown: tasto },
  }
}

/** The step a key moves to, inside the N steps; null for a key that does not move. */
function passoDaiTasti(key: string, maiuscolo: boolean, da: number, N: number) {
  const passo = maiuscolo ? 4 : 1
  const verso: Record<string, number> = {
    ArrowRight: da + passo,
    ArrowUp: da + passo,
    ArrowLeft: da - passo,
    ArrowDown: da - passo,
    Home: 0,
    End: N - 1,
  }
  const i = verso[key]
  return i === undefined ? null : Math.max(0, Math.min(N - 1, i))
}

/** What `useGraficoDellaNotte` works out, for the two forms of the card. */
export type GraficoDellaNotte = ReturnType<typeof useGraficoDellaNotte>

/** The chart itself on the board's pieces: edges' times, scale, drawing, cursor, points, tip. */
function Grafico({ g }: { g: GraficoDellaNotte }) {
  const vmaxL =
    g.v === "notte" ? ["100", "50", "0"] : [ZENIT_DEG, ZENIT_DEG / 2, 0].map((d) => `${d}\u00b0`)
  return (
    <div className="al-grafico-ore">
      <div className="al-grafico-ore__luci al-grafico-ore__luci--pieno">
        {g.confini.map((b, k) => (
          <span
            key={b.x}
            className="al-grafico-ore__luce al-testo--normale"
            data-riga={k % 2 ? "due" : "una"}
            data-forte={b.forte ? "si" : "no"}
            style={{ "--ora-x": `${b.x / 10}%` } as CSSProperties}
          >
            {b.l}
          </span>
        ))}
      </div>
      <div className="al-grafico-ore__cielo al-grafico-ore__cielo--basso">
        {vmaxL.map((l, k) => (
          <span
            key={l}
            className="al-grafico-ore__asse"
            style={{ "--asse-y": `${[5, 51.25, 97.5][k]}%` } as CSSProperties}
          >
            {l}
          </span>
        ))}
        <div
          {...g.cursore}
          className="al-grafico-ore__area al-grafico-ore__area--pieno"
          data-attivo="si"
        >
          <SvgDelGrafico key={g.v}>
            <FondoDelGrafico bande={bandeDi(g.fasce, g.x)} crepuscoli={g.confini.map((b) => b.x)} />
            {g.area && <AreaDelGrafico id={`dash-${g.v}`} d={g.area} c="var(--prot-barra)" />}
            {g.serie.map((sr, k) => (
              <LineaDelGrafico
                key={sr.n}
                d={g.linea(sr.punti)}
                c={sr.c}
                principale={k === 0}
                alone
                tratteggio={sr.tratteggio === true}
              />
            ))}
          </SvgDelGrafico>
          <CursoreDelGrafico x={g.sinistra} />
          {g.punti.map((p) => (
            <PuntoDelGrafico key={p.sr.n} x={g.sinistra} y={p.y} c={p.sr.c} primo={p.k === 0} />
          ))}
          {g.qui && (
            <div
              className="al-riquadro al-riquadro--lista al-nuvoletta-grafico"
              role="tooltip"
              data-lato={g.sinistra > 60 ? "sinistra" : "destra"}
              style={{ "--nuvoletta-x": `${g.sinistra}%` } as CSSProperties}
            >
              <b className="al-nuvoletta-grafico-ora">{t("unit.at", { ora: g.ora })}</b>
              {g.serie.map((sr) => (
                <span key={sr.n} className="al-nuvoletta-grafico-riga">
                  <i
                    className="al-nuvoletta-grafico-segno"
                    style={{ "--segno-colore": sr.c } as CSSProperties}
                  />
                  <span className="al-nuvoletta-grafico-nome">{sr.n}</span>
                  <b className="al-nuvoletta-grafico-valore">{sr.scrivi(g.idx)}</b>
                </span>
              ))}
            </div>
          )}
        </div>
      </div>
      {g.tratti.length > 0 && (
        <div aria-hidden="true" className="al-dash__ripresa">
          {g.tratti.map((tr) => (
            <span
              key={tr.k}
              className="al-dash__ripresa-tratto al-peso-600 al-tinta--testo"
              data-tipo={tr.larga ? "larga" : "stretta"}
              data-moto="appare"
              style={
                {
                  "--tratto-x": `${tr.a}%`,
                  "--tratto-l": `${tr.l}%`,
                  "--tratto-stacco": tr.primo ? "0px" : "var(--s-1)",
                  "--grafico-ritardo": ".5s",
                } as CSSProperties
              }
            >
              <span className="al-dash__ripresa-nome">
                {tr.l > 14
                  ? tr.nome
                  : t(tr.larga ? "dashboard.band.broad.short" : "dashboard.band.narrow.short")}
              </span>
            </span>
          ))}
        </div>
      )}
    </div>
  )
}

/** The Dashboard's tonight card on desktop: the view, the head, the chart and its legends. */
export function DashboardNotte({
  stanotte: s,
  notte,
}: {
  stanotte: Stanotte
  notte: NotteMeteo | undefined
  formato?: Formato
}) {
  const g = useGraficoDellaNotte(s, notte)
  return (
    <Carta tono="protagonista" colonne={7} ritardo={0}>
      <div className="al-riga al-tra al-spazio-5">
        <PillolaScelta
          forma="segmentato"
          classe="al-scelta--sottili"
          fondo="protagonista"
          opzioni={g.viste}
          etichetta={t("dashboard.view.label")}
        />
      </div>
      <div className="al-colonna al-spazio-2 al-riducibile">
        <span className="al-dash__testo-5 al-tinta--prot-tenue">{g.testa.label}</span>
        <span className="al-dash__riga-3">
          <span className="al-testo al-testo--numero-enorme al-testo--di-fila">
            <span key={`${g.v}${g.testa.value}`} className="al-valore-entra">
              {g.testa.value}
            </span>
          </span>
          <Pillola esito={g.testa.esito} segno="" testo={g.testa.pill} />
        </span>
        {g.rip && (
          <span className="al-comune__riga-36">
            <Ripresa tipo={g.rip.tipo} testo={g.rip.testo} forma="riga" />
          </span>
        )}
        {/* [T] Dashboard `hvSub`: only when the night is not the normal one */}
        {g.testa.sub && !g.testa.normale && (
          <span className="al-dash__blocco-2 al-puntini al-tinta--prot-tenue" title={g.testa.sub}>
            {g.testa.sub}
          </span>
        )}
      </div>
      <div className="al-colonna al-spazio-3">
        {g.disegnato && <Grafico g={g} />}
        <div className="al-dash__riga-5 al-tinta--prot-tenue" aria-hidden="true">
          <span className="al-dash__scala al-flessibile">
            {g.tacchi.map((h) => (
              <span
                key={h.x}
                className="al-dash__scala-voce"
                style={{ "--scala-x": `${h.x}%` } as CSSProperties}
              >
                {h.h}
              </span>
            ))}
          </span>
        </div>
        <div className="al-comune__riga-37">
          {g.chiave.map((k) => (
            <span key={k.n} className="al-riga al-spazio-2">
              <i
                className="al-comune__blocco-9 al-sfondo"
                style={
                  {
                    "--sfondo": `color-mix(in srgb, var(--banda-colore) calc(var(--banda-${k.o}) * 100%), transparent)`,
                  } as CSSProperties
                }
              />
              {k.n}
            </span>
          ))}
        </div>
      </div>
      <div className="al-legenda">
        {g.legenda.map((l) => (
          <span key={l.n} className="al-legenda__voce">
            <i
              className="al-legenda__pallino"
              aria-hidden="true"
              style={{ "--legenda-colore": l.c } as CSSProperties}
            />
            <b className="al-testo al-testo--forte">{l.n}</b>
            <span className="al-comune__testo-41">{l.note}</span>
          </span>
        ))}
      </div>
    </Carta>
  )
}
