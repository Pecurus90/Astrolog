import type { CSSProperties, MouseEvent, ReactNode, TouchEvent } from "react"

/**
 * The night's chart, one piece (board v139 `grafico.js`): the dark's bands, the twilight lines,
 * the grid, the curves, the cursor and the point. Its look is the sheet's (`al-grafico-notte`);
 * here the shapes are only placed, on a 1000-wide box.
 */

// the grid's three heights on a 200-high box (board `GRIGLIA`)
const GRIGLIA = [10, 102.5, 195]

/** A stretch of the night's background: from, to, and its darkness 0-4 (day to dark). */
export interface Banda {
  x0: number
  x1: number
  livello: number
}

/** How a curve comes in: drawn along, faded in, or still. */
type Moto = "disegna" | "appare" | "ferma"

/** The entrance's attributes: the sheet animates `data-moto` after `--grafico-ritardo`. */
function moto(come: Moto, ritardo = 0): Record<string, unknown> {
  if (come === "ferma") return {}
  const tempo = { style: { "--grafico-ritardo": `${ritardo}s` } as CSSProperties }
  if (come === "appare") return { "data-moto": "appare", ...tempo }
  return { pathLength: 1, strokeDasharray: 1, "data-moto": "disegna", ...tempo }
}

/**
 * The step nearest the pointer or the finger over the chart: `posto(i)` is step i's place,
 * 0 at the left edge and 1 at the right.
 */
export function passoSottoIlDito(
  ev: MouseEvent<HTMLElement> | TouchEvent<HTMLElement>,
  n: number,
  posto: (i: number) => number,
): number {
  const r = ev.currentTarget.getBoundingClientRect()
  const cx = "touches" in ev ? (ev.touches[0]?.clientX ?? 0) : ev.clientX
  const fr = (cx - r.left) / r.width
  let migliore = 0
  for (let i = 1; i < n; i++) {
    if (Math.abs(posto(i) - fr) < Math.abs(posto(migliore) - fr)) migliore = i
  }
  return migliore
}

/** The step a key moves to, inside the N steps; null for a key that does not move. */
export function passoDaiTasti(key: string, maiuscolo: boolean, da: number, N: number) {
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

/** The drawing's box: 1000 wide, 200 high on the big chart, stretched to its place. */
export function SvgDelGrafico({ h = 200, children }: { h?: number; children: ReactNode }) {
  return (
    <svg
      className="al-grafico-notte"
      viewBox={`0 0 1000 ${h}`}
      preserveAspectRatio="none"
      aria-hidden="true"
    >
      {children}
    </svg>
  )
}

/** The background: the dark's bands, the twilight lines at `crepuscoli`, the grid unless left out. */
export function FondoDelGrafico({
  bande = [],
  crepuscoli = [],
  h = 200,
  griglia = true,
}: {
  bande?: readonly Banda[]
  crepuscoli?: readonly number[]
  h?: number
  griglia?: boolean
}) {
  return (
    <>
      {bande.map((b) => (
        <rect
          key={`b${b.x0}`}
          className="al-grafico-notte__banda"
          x={b.x0}
          y={0}
          width={b.x1 - b.x0}
          height={h}
          data-livello={b.livello}
        />
      ))}
      {crepuscoli.map((x) => (
        <line
          key={`t${x}`}
          className="al-grafico-notte__crepuscolo"
          x1={x}
          x2={x}
          y1={0}
          y2={h}
          vectorEffect="non-scaling-stroke"
        />
      ))}
      {griglia &&
        GRIGLIA.map((y) => (
          <line
            key={`g${y}`}
            className="al-grafico-notte__griglia"
            x1={0}
            x2={1000}
            y1={(y * h) / 200}
            y2={(y * h) / 200}
            vectorEffect="non-scaling-stroke"
          />
        ))}
    </>
  )
}

/** A curve: the main one 1.75 thick, the others 1.25; `alone` a wide faint trace below it,
 *  `tratteggio` the dashed comparison. */
export function LineaDelGrafico({
  d,
  c,
  principale = true,
  alone = false,
  tratteggio = false,
}: {
  d: string
  c: string
  principale?: boolean
  alone?: boolean
  tratteggio?: boolean
}) {
  const base = {
    fill: "none",
    stroke: c,
    vectorEffect: "non-scaling-stroke" as const,
    strokeLinecap: "round" as const,
    strokeLinejoin: "round" as const,
  }
  return (
    <>
      {alone && (
        <path
          {...base}
          d={d}
          strokeWidth={principale ? 6 : 4}
          strokeOpacity={0.14}
          {...moto("appare", 0.4)}
        />
      )}
      <path
        {...base}
        d={d}
        strokeWidth={principale ? 1.75 : 1.25}
        {...(tratteggio ? { strokeDasharray: "4 4", ...moto("appare", 0.2) } : moto("disegna"))}
      />
    </>
  )
}

/** The area under the main curve: its colour fading to the ground. */
export function AreaDelGrafico({ id, d, c }: { id: string; d: string; c: string }) {
  return (
    <>
      <defs>
        <linearGradient id={id} x1={0} y1={0} x2={0} y2={1}>
          <stop offset="0%" stopColor={c} stopOpacity={0.32} />
          <stop offset="100%" stopColor={c} stopOpacity={0} />
        </linearGradient>
      </defs>
      <path d={d} fill={`url(#${id})`} {...moto("appare", 0.35)} />
    </>
  )
}

/** Over the drawing: the line of the chosen moment, at `x` percent. */
export function CursoreDelGrafico({ x }: { x: number }) {
  return (
    <span
      className="al-grafico-notte__cursore"
      style={{ "--grafico-x": `${x}%` } as CSSProperties}
    />
  )
}

/** The point on a curve's value, at `x` and `y` percent; the main curve's is on top. */
export function PuntoDelGrafico({
  x,
  y,
  c,
  primo = true,
}: {
  x: number
  y: number
  c: string
  primo?: boolean
}) {
  return (
    <span
      className={
        primo ? "al-grafico-notte__punto al-grafico-notte__punto--primo" : "al-grafico-notte__punto"
      }
      style={
        { "--grafico-x": `${x}%`, "--grafico-y": `${y}%`, "--grafico-colore": c } as CSSProperties
      }
    >
      <span className="al-grafico-notte__alone" />
      <span className="al-grafico-notte__centro" />
    </span>
  )
}

/** The hours of the band edges over the chart (board `al-grafico-ore__luci`), two rows staggered. */
export function OreDelGrafico({
  confini,
  pieno = false,
}: {
  confini: readonly { x: number; l: string; forte: boolean }[]
  /** The full-width chart of the Dashboard's big card. */
  pieno?: boolean
}) {
  return (
    <div
      className={
        pieno ? "al-grafico-ore__luci al-grafico-ore__luci--pieno" : "al-grafico-ore__luci"
      }
    >
      {confini.map((b, k) => (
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
  )
}

/** The left scale's three words, top, middle and bottom (board `al-grafico-ore__asse`). */
export function AsseDelGrafico({ etichette }: { etichette: readonly string[] }) {
  return etichette.map((l, k) => (
    <span
      key={l}
      className="al-grafico-ore__asse"
      style={{ "--asse-y": `${[5, 51.25, 97.5][k]}%` } as CSSProperties}
    >
      {l}
    </span>
  ))
}
