/**
 * Il grafico **Frame per frame** della Selezione (tavola v139, `G`): una barra o un punto per
 * frame, la seconda misura in tratti, la soglia tratteggiata, i segni dello stato sotto, la
 * finestra quando i frame non ci stanno. Disegna e basta: valori, stati e soglia arrivano fatti.
 */
import {
  type CSSProperties,
  type KeyboardEvent,
  type PointerEvent,
  type ReactNode,
  useRef,
  useState,
} from "react"

import { pc, puntoDellaLinea } from "./componenti/disegno"
import { Pillola } from "./componenti/Pillola"
import { type Chiave, giornoDelMese, oraDelSito, t } from "./i18n"
import { type FrameG, type Stato, daScartare, nomeMisura, statoDi, valore } from "./SelezioneDati"

/** The pill under the hovered frame: the row's verdict as outcome, sign, text with the bound. */
export interface Giudizio {
  es: "buona" | "avviso" | "no"
  s: string
  t: string
}

/** The "Usa ..." pill: the hovered value as the group's bound, where it goes, and the click. */
export interface Usa {
  l: string
  aria: string
  dove: string
  inUso: boolean
  on: () => void
}

// the board's stroke classes, by the name a piece carries
const TRATTO = {
  nessuno: "",
  accento: "al-tratto--accento",
  tenue: "al-tratto--tenue",
  testo: "al-tratto--testo",
} as const

/** A drawn piece of the chart (board v139): its series and state for the sheet, its stroke. */
interface Pezzo {
  d: string
  serie: "barra" | "punto" | "segno" | "linea" | "legenda"
  stato: string
  /** The stroke of the board: accent, muted or text; none when absent. */
  tratto?: "accento" | "tenue" | "testo"
}

// SVG path of a circle centred on x, y
const circ = (x: number, y: number, r: number) =>
  `M${(x - r).toFixed(1)} ${y.toFixed(1)}a${r} ${r} 0 1 0 ${2 * r} 0a${r} ${r} 0 1 0 ${-2 * r} 0`

// the small mark under a chart frame: dot if kept by hand, cross to discard, dash if set aside
function segnetto(k: Stato, x: number, bot: number): Pezzo | null {
  if (k === "keptByHand") return { d: circ(x, bot + 7, 2.2), serie: "segno", stato: "tenuto" }
  if (daScartare(k))
    return {
      d: `M${(x - 2.6).toFixed(1)} ${bot + 4.4}l5.2 5.2m0 -5.2l-5.2 5.2`,
      serie: "segno",
      stato: "",
    }
  if (k === "aside")
    return {
      d: `M${(x - 3).toFixed(1)} ${bot + 7}h6`,
      serie: "segno",
      stato: "scartata",
      tratto: "tenue",
    }
  return null
}

// state of a frame's bar (board `b.st`): current, selected, to discard, and set aside
function statoBarra(k: Stato, acceso: boolean, scelto: boolean): string {
  const base = acceso ? "accesa" : scelto ? "scelta" : daScartare(k) ? "da-scartare" : ""
  return k === "aside" && !acceso ? `${base} scartata`.trim() : base
}

// state of a frame's point in the line chart (board `p.st`)
function statoPunto(k: Stato, acceso: boolean): string {
  if (acceso) return "accesa"
  return daScartare(k) ? "da-scartare" : k === "aside" ? "scartata" : ""
}

// The selection chart's size in its own units: width, chart height, plot edges, top and axis.
interface Geometria {
  W: number
  Hc: number
  x0: number
  x1: number
  top: number
  bot: number
}

// chart box size and plot margins, for phone or desktop and one or two measures
function geometria(tel: boolean, due: boolean): Geometria {
  const W = tel ? 360 : 1000
  const x0 = tel ? 36 : 50
  const Hc = tel ? 190 : 260
  return { W, Hc, x0, x1: W - (due ? x0 : 8), top: 12, bot: Hc - 14 }
}

/** Il campo dei valori con un margine del 15 %, la soglia dentro (tavola, `lo`/`hi`). */
function campo(valori: number[], soglia: number | null): [number, number] {
  let lo = valori.length ? Math.min(...valori) : 0
  let hi = valori.length ? Math.max(...valori) : 1
  if (soglia !== null) {
    lo = Math.min(lo, soglia)
    hi = Math.max(hi, soglia)
  }
  const pd = (hi - lo) * 0.15 || 0.5
  return [lo - pd, hi + pd]
}

// frame selection chart: one bar or point per frame, threshold line, marks and "Use" pill
export function Grafico({
  frames,
  arcsec,
  misura,
  misuraB,
  linee,
  perValore,
  tel,
  soglia,
  cur,
  sel,
  setCur,
  setSel,
  scarta,
  tieni,
  usa,
  scelto,
  giudizio,
  aiuto,
  children,
}: {
  /** I frame nell'ordine a schermo (per ora o per valore). */
  frames: FrameG[]
  arcsec: (f: FrameG) => boolean
  misura: string
  misuraB: string | null
  linee: boolean
  perValore: boolean
  tel: boolean
  /** La soglia della misura, se il gruppo e' uno e la riga e' accesa. */
  soglia: number | null
  cur: number | null
  sel: ReadonlySet<number>
  setCur: (id: number) => void
  setSel: (s: Set<number>) => void
  scarta: (ids: number[]) => void
  tieni: (ids: number[]) => void
  usa: (f: FrameG, v: number) => Usa | null
  giudizio: (f: FrameG, m: string) => Giudizio | null
  aiuto: string
  /** Il frame nel riquadro l'ha scelto l'utente: solo allora "Usa ..." (tavola v56.29). */
  scelto: boolean
  /** What follows the chart in its column: the thresholds (board v139, `al-sel__colonna-16`). */
  children?: ReactNode
}) {
  const g = geometria(tel, misuraB !== null)
  const [hov, setHov] = useState<number | null>(null)
  const [br, setBr] = useState<{ a: number; b: number } | null>(null)
  const [win, setWin] = useState<number | null>(null)
  const trascina = useRef<{ i0: number; add: boolean } | null>(null)
  const val = (f: FrameG, m: string) => f.values[m] ?? null

  // la finestra segue il frame nel riquadro (tavola, `maxN`)
  const maxN = Math.floor((g.x1 - g.x0) / (tel ? 4 : 5))
  const iCur = Math.max(
    0,
    frames.findIndex((f) => f.id === cur),
  )
  let da = 0
  let vf = frames
  if (frames.length > maxN) {
    da = win ?? iCur - Math.floor(maxN / 2)
    if (iCur < da || iCur >= da + maxN) da = iCur - Math.floor(maxN / 2)
    da = Math.max(0, Math.min(frames.length - maxN, da))
    vf = frames.slice(da, da + maxN)
  }
  const n = vf.length
  const slot = (g.x1 - g.x0) / Math.max(1, n)
  const bw = Math.max(1.5, Math.min(14, slot * 0.62))
  const cx = (i: number) => g.x0 + slot * (i + 0.5)
  const [lo, hi] = campo(
    vf.map((f) => val(f, misura)).filter((v): v is number => v !== null),
    soglia,
  )
  const [loB, hiB] = campo(
    misuraB ? vf.map((f) => val(f, misuraB)).filter((v): v is number => v !== null) : [],
    null,
  )
  const Y = (v: number) => g.bot - ((v - lo) / (hi - lo)) * (g.bot - g.top)
  const YB = (v: number) => g.bot - ((v - loB) / (hiB - loB)) * (g.bot - g.top)

  const barre: (Pezzo & { x: string; y: string; w: string; h: string; r: string; id: number })[] =
    []
  const punti: (Pezzo & { id: number })[] = []
  const tratti: string[] = []
  const segni: Pezzo[] = []
  const sep: number[] = []
  const notti: { x: number; l: string }[] = []
  let dA = ""
  let dB = ""
  vf.forEach((f, i) => {
    const x = cx(i)
    const k = statoDi(f)
    const nuova = !perValore && (i === 0 || vf[i - 1]?.night !== f.night)
    if (nuova) {
      if (i) sep.push(g.x0 + slot * i)
      const xg = g.x0 + slot * i
      const l = f.night ? giornoDelMese(f.night) : ""
      const pr = notti.at(-1)
      if (!pr || xg - pr.x > pr.l.length * 6.4 + 10) notti.push({ x: xg, l })
    }
    const s = segnetto(k, x, g.bot)
    if (s) segni.push(s)
    const v = val(f, misura)
    if (v === null) {
      segni.push({
        d: `M${(x - 2.5).toFixed(1)} ${g.bot - 6}h5v5h-5z`,
        serie: "segno",
        stato: "non-misurato",
        tratto: "tenue",
      })
      return
    }
    const y = Y(v)
    const acceso = f.id === hov || f.id === cur
    const scelta = sel.has(f.id)
    if (!linee) {
      const h = Math.max(bw, g.bot - y)
      barre.push({
        x: (x - bw / 2).toFixed(1),
        y: (g.bot - h).toFixed(1),
        w: bw.toFixed(1),
        h: h.toFixed(1),
        r: Math.min(bw / 2, 4).toFixed(1),
        d: "",
        serie: "barra",
        stato: statoBarra(k, acceso, scelta),
        ...(acceso || scelta ? { tratto: "accento" as const } : {}),
        id: f.id,
      })
    } else {
      dA += puntoDellaLinea(dA !== "" && !nuova, x, y)
      punti.push({
        d: circ(x, y, acceso ? 5 : scelta ? 4 : 2.6),
        serie: "punto",
        stato: statoPunto(k, acceso || scelta),
        id: f.id,
      })
    }
    const vb = misuraB ? val(f, misuraB) : null
    if (vb !== null) {
      const yb = YB(vb)
      if (!linee)
        tratti.push(
          `M${(x - bw / 2 - 1.5).toFixed(1)} ${yb.toFixed(1)}H${(x + bw / 2 + 1.5).toFixed(1)}`,
        )
      else dB += puntoDellaLinea(dB !== "" && !nuova, x, yb)
    }
  })

  const indice = (e: PointerEvent<HTMLDivElement>) => {
    const r = e.currentTarget.getBoundingClientRect()
    const xv = ((e.clientX - r.left) / r.width) * g.W
    return Math.max(0, Math.min(n - 1, Math.floor((xv - g.x0) / slot)))
  }
  const vai = (d: number) => {
    const j = Math.max(0, Math.min(frames.length - 1, iCur + d))
    const f = frames[j]
    if (f) {
      setCur(f.id)
      setWin(null)
      setHov(null)
    }
  }
  const giu = (e: PointerEvent<HTMLDivElement>) => {
    if (e.button || !n) return
    trascina.current = { i0: indice(e), add: e.shiftKey || e.metaKey || e.ctrlKey }
    try {
      e.currentTarget.setPointerCapture(e.pointerId)
    } catch {
      // un puntatore gia' rilasciato non si cattura: il gesto resta un clic
    }
  }
  const muovi = (e: PointerEvent<HTMLDivElement>) => {
    if (!n) return
    const i = indice(e)
    const d = trascina.current
    if (d && i !== d.i0) {
      setBr({ a: Math.min(d.i0, i), b: Math.max(d.i0, i) })
      return
    }
    const f = vf[i]
    if (!tel && f) setHov(f.id)
  }
  const su = (e: PointerEvent<HTMLDivElement>) => {
    const d = trascina.current
    trascina.current = null
    setBr(null)
    if (!d || !n) return
    const i = indice(e)
    const a = Math.min(d.i0, i)
    const b = Math.max(d.i0, i)
    const f = vf[a]
    if (a === b && f) {
      if (!d.add) return setCur(f.id)
      const s = new Set(sel)
      if (s.has(f.id)) s.delete(f.id)
      else s.add(f.id)
      return setSel(s)
    }
    const s = d.add ? new Set(sel) : new Set<number>()
    vf.slice(a, b + 1).forEach((x) => s.add(x.id))
    setSel(s)
  }
  const tasti = (e: KeyboardEvent<HTMLDivElement>) => {
    const k = e.key.toLowerCase()
    const f = frames[iCur]
    if (k === "arrowright" || k === "arrowleft") {
      e.preventDefault()
      vai(k === "arrowright" ? 1 : -1)
    } else if (k === "s" && f) {
      e.preventDefault()
      scarta([f.id])
    } else if (k === "t" && f) {
      e.preventDefault()
      tieni([f.id])
    } else if (k === "escape") {
      setSel(new Set())
      setHov(null)
    }
  }

  const corrente = vf.findIndex((f) => f.id === cur)
  const fc = vf[corrente]
  const vc = fc ? val(fc, misura) : null
  const pill = scelto && fc && vc !== null ? usa(fc, vc) : null
  const px = corrente >= 0 ? cx(corrente) / g.W : 0
  const hI = vf.findIndex((f) => f.id === hov)
  const fh = hI >= 0 && vf[hI]?.id !== cur ? vf[hI] : undefined
  const etichette = [0.1, 0.5, 0.9]
  const scrivi = (m: string, v: number, f?: FrameG) =>
    valore(m, v, f ? arcsec(f) : arcsec(vf[0] as FrameG))
  // a legend swatch draws as the piece it names: the board's own series where its legend has none
  const legenda: (Pezzo & { l: string })[] = [
    {
      l: t("selection.state.kept"),
      d: "M4 3h6v10h-6z",
      serie: "legenda",
      stato: "tenuto",
    },
    {
      l: t("selection.state.keptByHand"),
      d: circ(7, 7, 2.6),
      serie: "segno",
      stato: "tenuto",
    },
    {
      l: t("selection.state.discard"),
      d: "M3.5 3.5l7 7m0 -7l-7 7",
      serie: "legenda",
      stato: "da-scartare",
    },
    {
      l: t("selection.state.aside"),
      d: "M3 7h8",
      serie: "legenda",
      stato: "scartata",
      tratto: "tenue",
    },
    {
      l: t("selection.legend.current"),
      d: "M4 3h6v10h-6z",
      serie: "barra",
      stato: "accesa",
      tratto: "accento",
    },
    {
      l: t("selection.legend.selected"),
      d: "M4 3h6v10h-6z",
      serie: "legenda",
      stato: "scelta",
      tratto: "accento",
    },
    ...(misuraB
      ? [
          {
            l: t("selection.legend.second", { misura: nomeMisura(misuraB) }),
            d: linee ? "M0 7h14" : "M2 7h10",
            serie: "legenda" as const,
            stato: linee ? "seconda seconda-linee" : "seconda",
            tratto: "testo" as const,
          },
        ]
      : []),
    ...(soglia !== null
      ? [
          {
            l: t("selection.legend.bound"),
            d: "M0 7h14",
            serie: "legenda" as const,
            stato: "soglia",
            tratto: "testo" as const,
          },
        ]
      : []),
    ...(vf.some((f) => f.state === "not_measured")
      ? [
          {
            l: t("selection.state.notMeasured"),
            d: "M4.5 4.5h5v5h-5z",
            serie: "segno" as const,
            stato: "non-misurato",
            tratto: "tenue" as const,
          },
        ]
      : []),
  ]
  const nomeA = nomeMisura(misura)
  const aria = misuraB
    ? t("selection.chart.aria.two", {
        misura: nomeA,
        altra: nomeMisura(misuraB),
        n: String(n),
        filtro: "",
      })
    : t("selection.chart.aria", { misura: nomeA, n: String(n), filtro: "" })
  const z = fh ? giudizio(fh, misura) : null
  const vh = fh ? val(fh, misura) : null
  const ml = pc(g.x0, g.W)
  const mr = pc(g.W - g.x1, g.W)
  const vista = t("selection.chart.window.text", {
    da: String(da + 1),
    a: String(da + n),
    n: String(frames.length),
  })

  return (
    <div
      className="al-colonna al-spazio-2 al-riducibile"
      style={{ "--grafico-ml": ml, "--grafico-mr": mr } as CSSProperties}
    >
      <div
        className="al-sel__blocco-11 al-angolo-2"
        tabIndex={0}
        role="group"
        aria-label={aria}
        onKeyDown={tasti}
        onPointerDown={giu}
        onPointerMove={muovi}
        onPointerUp={su}
        onPointerLeave={() => !trascina.current && setHov(null)}
      >
        {pill && (
          <div
            className="al-sel__sugg al-sel__blocco-14"
            style={
              {
                "--sel-left": `${(px * 100).toFixed(2)}%`,
                "--sel-top": `calc(${((Math.max(g.top, Math.min(g.bot, Y(vc as number))) / g.Hc) * 100).toFixed(2)}% - var(--s-3))`,
                "--sel-transform":
                  px > 0.7
                    ? "translate(-100%,-100%)"
                    : px < 0.3
                      ? "translate(0,-100%)"
                      : "translate(-50%,-100%)",
              } as CSSProperties
            }
            onPointerDown={(e) => e.stopPropagation()}
          >
            {pill.inUso ? (
              <span aria-live="polite">
                <Pillola esito="buona" segno="" classe="al-sel__usa">
                  <span aria-hidden="true">{"\u2713"}</span>
                  {t("selection.use.done", { soglia: pill.l })}
                </Pillola>
              </span>
            ) : (
              <button
                type="button"
                className="al-bottone al-bottone--pieno"
                onClick={pill.on}
                aria-label={pill.aria}
                title={pill.dove}
              >
                {t("selection.use", { soglia: pill.l })}
              </button>
            )}
          </div>
        )}
        <svg
          className="al-grafico-misura__svg"
          viewBox={`0 0 ${g.W} ${g.Hc}`}
          width="100%"
          aria-hidden="true"
        >
          {etichette.map((q) => (
            <line
              key={q}
              className="al-grafico-misura__griglia"
              x1={g.x0}
              x2={g.x1}
              y1={(g.bot - q * (g.bot - g.top)).toFixed(1)}
              y2={(g.bot - q * (g.bot - g.top)).toFixed(1)}
              strokeWidth="1"
            />
          ))}
          <line
            className="al-grafico-misura__griglia"
            x1={g.x0}
            x2={g.x1}
            y1={g.bot}
            y2={g.bot}
            strokeWidth="1"
          />
          {sep.map((x) => (
            <line
              key={x}
              className="al-grafico-misura__separa"
              x1={x}
              x2={x}
              y1={g.top}
              y2={g.bot}
              strokeWidth="1"
              strokeDasharray="3 4"
            />
          ))}
          {br && (
            <rect
              className="al-c-misure-frame__barra--accesa"
              x={g.x0 + slot * br.a}
              y={g.top}
              width={slot * (br.b - br.a + 1)}
              height={g.bot - g.top}
              rx="6"
              fillOpacity=".12"
              strokeWidth="1"
              strokeDasharray="4 3"
            />
          )}
          {barre.map((b) => (
            <rect
              key={b.id}
              className={TRATTO[b.tratto ?? "nessuno"]}
              data-serie={b.serie}
              data-stato={b.stato}
              x={b.x}
              y={b.y}
              width={b.w}
              height={b.h}
              rx={b.r}
            />
          ))}
          {tratti.map((d) => (
            <g key={d}>
              <path
                className="al-grafico-misura__segno-alone"
                d={d}
                strokeWidth="3.5"
                strokeLinecap="round"
              />
              <path
                className="al-grafico-misura__segno"
                d={d}
                strokeWidth="1.5"
                strokeLinecap="round"
              />
            </g>
          ))}
          {linee && dA && (
            <path
              className="al-riempi--nessuno al-tratto--testo"
              data-serie="linea"
              data-stato=""
              d={dA}
              strokeLinejoin="round"
              strokeLinecap="round"
            />
          )}
          {linee && dB && (
            <path
              className="al-riempi--nessuno al-tratto--testo"
              data-serie="linea"
              data-stato="seconda"
              d={dB}
              strokeLinejoin="round"
              strokeLinecap="round"
            />
          )}
          {punti.map((p) => (
            <path key={p.id} data-serie={p.serie} data-stato={p.stato} d={p.d} />
          ))}
          {soglia !== null && (
            <line
              className="al-grafico-misura__soglia"
              x1={g.x0}
              x2={g.x1}
              y1={Y(soglia)}
              y2={Y(soglia)}
              strokeWidth="1.25"
              strokeDasharray="6 5"
            />
          )}
          {segni.map((s, i) => (
            <path
              key={`${s.d}${i}`}
              className={TRATTO[s.tratto ?? "nessuno"]}
              data-serie={s.serie}
              data-stato={s.stato}
              d={s.d}
              strokeLinecap="round"
            />
          ))}
          {fh && (
            <line
              className="al-grafico-misura__cursore"
              x1={cx(hI)}
              x2={cx(hI)}
              y1={g.top}
              y2={g.bot}
              strokeWidth="1"
            />
          )}
        </svg>
        {etichette.map((q) => (
          <span
            key={q}
            className="al-grafico-misura__etichetta al-testo al-testo--nota al-testo--tenue"
            aria-hidden="true"
            style={{ "--etichetta-y": pc(g.bot - q * (g.bot - g.top), g.Hc) } as CSSProperties}
          >
            {vf.length ? scrivi(misura, lo + q * (hi - lo)) : ""}
          </span>
        ))}
        {misuraB &&
          etichette.map((q) => (
            <span
              key={q}
              className="al-sel__strato-6 al-testo al-testo--nota al-testo--tenue al-sel__blocco-15"
              aria-hidden="true"
              style={{ "--sel-top": pc(g.bot - q * (g.bot - g.top), g.Hc) } as CSSProperties}
            >
              {vf.length ? scrivi(misuraB, loB + q * (hiB - loB)) : ""}
            </span>
          ))}
        {soglia !== null && (
          <span
            className="al-sel__strato-7 al-fondo--carta al-angolo-1 al-testo al-testo--nota al-testo--forte al-sel__blocco-18"
            aria-hidden="true"
            style={{ "--sel-right": mr, "--sel-top": pc(Y(soglia), g.Hc) } as CSSProperties}
          >
            {t("selection.chart.bound", { v: scrivi(misura, soglia) })}
          </span>
        )}
        {fh && (
          <div
            role="tooltip"
            className="al-riquadro al-grafico-misura__suggerimento"
            style={
              {
                "--suggerimento-x": pc(cx(hI), g.W),
                "--suggerimento-tr":
                  cx(hI) > g.W * 0.6
                    ? "translateX(calc(-100% - var(--z-14)))"
                    : "translateX(var(--z-14))",
              } as CSSProperties
            }
          >
            <b className="al-riquadro__titolo">{fh.name ?? ""}</b>
            <span className="al-riquadro__sotto">
              {[
                fh.night ? giornoDelMese(fh.night) : "",
                fh.start ? oraDelSito(fh.start) : "",
                t(`selection.state.${statoDi(fh)}` as Chiave),
              ]
                .filter(Boolean)
                .join(" \u00b7 ")}
            </span>
            <span>{nomeA}</span>
            <b className="al-riquadro__valore">{vh === null ? "\u2014" : scrivi(misura, vh, fh)}</b>
            {z && <Pillola esito={z.es} segno={z.s} testo={z.t} classe="al-sel__pillola-2" />}
          </div>
        )}
      </div>
      <div className="al-grafico-misura__gruppi al-grafico-misura__sotto">
        {notti.map((x) => (
          <span
            key={x.x}
            className="al-grafico-misura__gruppo al-testo al-testo--nota al-testo--tenue"
            style={{ "--gruppo-x": `calc(${pc(x.x, g.W)} - ${ml})` } as CSSProperties}
          >
            {x.l}
          </span>
        ))}
      </div>
      {frames.length > maxN && (
        <div className="al-riga al-spazio-3 al-grafico-misura__sotto">
          <button
            type="button"
            onClick={() => {
              const s = Math.max(0, da - Math.floor(maxN * 0.8))
              setWin(s)
              const f = frames[s]
              if (f) setCur(f.id)
            }}
            aria-label={t("shot.prev")}
            className="al-bottone al-bottone--tenue al-bottone--icona"
          >
            {"\u2039"}
          </button>
          <div
            className="al-sel__riquadro-1 al-fondo--carta-2 al-angolo-2"
            role="slider"
            aria-label={t("chart.window.label")}
            aria-valuetext={vista}
            aria-valuenow={da + 1}
            tabIndex={-1}
          >
            <span
              className="al-sel__strato-9 al-fondo--accento al-angolo-2 al-sel__blocco-27"
              style={
                {
                  "--sel-left": pc(da, frames.length),
                  "--sel-width": pc(n, frames.length),
                } as CSSProperties
              }
            />
          </div>
          <button
            type="button"
            onClick={() => {
              const s = Math.min(frames.length - maxN, da + Math.floor(maxN * 0.8))
              setWin(s)
              const f = frames[s]
              if (f) setCur(f.id)
            }}
            aria-label={t("shot.next")}
            className="al-bottone al-bottone--tenue al-bottone--icona"
          >
            {"\u203a"}
          </button>
          <span className="al-testo al-testo--nota al-testo--tenue al-testo--di-fila">{vista}</span>
        </div>
      )}
      {perValore && (
        <span className="al-riga al-riga--estesa al-tra al-testo al-testo--nota al-testo--tenue al-grafico-misura__sotto">
          <span>{t("chart.low")}</span>
          <span>{t("selection.order.to", { misura: nomeA })}</span>
        </span>
      )}
      <div className="al-sel__riga-20 al-testo al-testo--nota al-testo--tenue">
        {legenda.map((l) => (
          <span key={l.l} className="al-comune__riga-65">
            <svg aria-hidden="true" width="14" height="14" viewBox="0 0 14 14">
              <path
                className={TRATTO[l.tratto ?? "nessuno"]}
                data-serie={l.serie}
                data-stato={l.stato}
                d={l.d}
                strokeLinecap="round"
              />
            </svg>
            {l.l}
          </span>
        ))}
      </div>
      <span className="al-testo al-testo--nota al-testo--tenue">{aiuto}</span>
      {children}
    </div>
  )
}
