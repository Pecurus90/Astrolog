import type { PointerEvent as EventoPuntatore } from "react"
import { useRef } from "react"

import type { PlannerFrame, SetupFrame } from "./api/planner"
import { t } from "./i18n"
import { misuraAngolare } from "./PlannerDati"
import { VETRO } from "./PlannerInquadraStanotte"

type Punto = PlannerFrame["outline"][number]

// [T] Planner v84 531-532: the free box of the desktop sky, between the controls and the ruler
const ALTO = 246
const BASSO = 186
const LATI = 60
// [T] Planner v84 1091: grid steps in arcmin (6' to 10 deg), the first at least 70 px apart
const PASSI = [6, 15, 30, 60, 120, 300, 600]
const PASSO_PX = 70
// [T] Planner v84 1087: the handle 34 px past the field's edge
const OLTRE = 34

/** A layout of the backend's plane (arcmin, x toward West, y toward South) on the box. */
export interface Disposizione {
  cx: number
  cy: number
  /** px per arcmin */
  k: number
}

/** Where the plane sits: the field's centre in the free box, the whole drawing inside it at
 *  any angle (its farthest point as radius), times the zoom. Layout only. */
export function disponi(
  larghezza: number,
  altezza: number,
  punti: readonly Punto[],
  zoom: number,
): Disposizione {
  const alto = Math.max(110, altezza - BASSO - ALTO)
  const cy = ALTO + alto / 2
  const raggio = Math.max(1, ...punti.map(([x, y]) => Math.hypot(x, y)))
  const k = (Math.min(Math.max(220, larghezza - 2 * LATI), alto) / (2 * raggio)) * zoom
  return { cx: larghezza / 2, cy, k }
}

function poligono(pp: readonly Punto[], d: Disposizione): string {
  return pp
    .map(([x, y]) => `${(d.cx + x * d.k).toFixed(1)},${(d.cy + y * d.k).toFixed(1)}`)
    .join(" ")
}

/**
 * **Schema senza carta** (planner.md, "La carta"; tavola v84 147-150): the object's ellipse, the
 * field or the mosaic's panels and the second setup dashed, as the backend drew them on the
 * plane, with a grid and the rotation handle. Nothing is computed: the shapes are the route's.
 */
export function PlannerInquadraSchema({
  contorno,
  campo,
  confronto,
  d,
  larghezza,
  altezza,
  rotazione,
  onRotazione,
  etichetta,
  centro,
}: {
  /** "Centro: 21h 12m ...", the field's centre as sent. */
  centro: string
  /** The object's ellipse; empty without a size. */
  contorno: readonly Punto[]
  campo: SetupFrame
  confronto: SetupFrame | null
  d: Disposizione
  larghezza: number
  altezza: number
  rotazione: number
  onRotazione: (gradi: number) => void
  etichetta: string
}) {
  const presa = useRef<boolean>(false)
  const passo = PASSI.find((g) => g * d.k >= PASSO_PX) ?? PASSI[PASSI.length - 1] ?? 600
  const pg = passo * d.k
  const pannelli = campo.panels
  const angoli = pannelli.flat()
  const fondo = Math.max(0, ...angoli.map(([, y]) => y))
  const raggio = Math.max(0, ...angoli.map(([x, y]) => Math.hypot(x, y)))
  const r = raggio * d.k + OLTRE
  const giro = (rotazione * Math.PI) / 180
  // East left: an angle from North through East turns the field's top toward the left
  const maniglia = { x: d.cx - r * Math.sin(giro), y: d.cy - r * Math.cos(giro) }

  const tira = (e: EventoPuntatore<HTMLButtonElement>) => {
    if (!presa.current) return
    const box = e.currentTarget.parentElement?.getBoundingClientRect()
    if (!box) return
    const a = Math.atan2(-(e.clientX - box.left - d.cx), -(e.clientY - box.top - d.cy))
    onRotazione((a * 180) / Math.PI)
  }

  return (
    <>
      <svg
        aria-hidden="true"
        width={larghezza}
        height={altezza}
        style={{ position: "absolute", left: 0, top: 0, pointerEvents: "none" }}
      >
        <defs>
          <pattern
            id="planner-griglia"
            width={pg}
            height={pg}
            patternUnits="userSpaceOnUse"
            x={d.cx % pg}
            y={d.cy % pg}
          >
            <path d={`M0 0H${pg}M0 0V${pg}`} stroke="rgba(255,255,255,.08)" strokeWidth={1} />
          </pattern>
        </defs>
        <rect width={larghezza} height={altezza} fill="url(#planner-griglia)" />
        {contorno.length > 0 && (
          <polygon
            points={poligono(contorno, d)}
            fill="color-mix(in srgb, var(--cielo-testo) 10%, transparent)"
            stroke="var(--cielo-testo)"
            strokeWidth={1.5}
          />
        )}
        {pannelli.map((pp, i) => (
          <polygon
            key={i}
            points={poligono(pp, d)}
            fill="color-mix(in srgb, var(--cielo-accento) 7%, transparent)"
            stroke="var(--cielo-accento)"
            strokeWidth={1.6}
          />
        ))}
        {confronto?.panels[0] && (
          <polygon
            points={poligono(confronto.panels[0], d)}
            fill="none"
            stroke="var(--cielo-testo)"
            strokeWidth={1.5}
            strokeDasharray="6 4"
          />
        )}
      </svg>
      <button
        type="button"
        className="al-tocco"
        aria-label={t("planner.frame.rotation.handle")}
        title={t("planner.frame.rotation.handle.title")}
        onPointerDown={(e) => {
          e.stopPropagation()
          e.currentTarget.setPointerCapture(e.pointerId)
          presa.current = true
        }}
        onPointerMove={tira}
        onPointerUp={() => (presa.current = false)}
        onPointerCancel={() => (presa.current = false)}
        style={{
          position: "absolute",
          left: maniglia.x,
          top: maniglia.y,
          width: 44,
          height: 44,
          margin: "-22px 0 0 -22px",
          touchAction: "none",
          display: "grid",
          placeItems: "center",
          border: 0,
          background: "transparent",
          padding: 0,
          cursor: "grab",
        }}
      >
        <span
          aria-hidden="true"
          style={{
            width: 24,
            height: 24,
            borderRadius: "50%",
            background: "var(--cielo-accento)",
            color: "var(--cielo-accento-testo)",
            boxShadow: "0 0 0 3px rgba(0,0,0,.45)",
            display: "grid",
            placeItems: "center",
          }}
        >
          <svg
            width="13"
            height="13"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2.6"
            strokeLinecap="round"
            aria-hidden="true"
          >
            <path d="M20 12a8 8 0 1 1-2.3-5.6M20 4v5h-5" />
          </svg>
        </span>
      </button>
      <span
        style={{
          position: "absolute",
          left: d.cx,
          top: d.cy + fondo * d.k + 14,
          transform: "translateX(-50%)",
          fontSize: 12,
          fontWeight: 600,
          padding: "4px 10px",
          borderRadius: 999,
          background: "var(--cielo-accento)",
          color: "var(--cielo-accento-testo)",
          whiteSpace: "nowrap",
          pointerEvents: "none",
        }}
      >
        {etichetta}
      </span>
      <span
        style={{
          ...VETRO,
          position: "absolute",
          left: d.cx,
          top: d.cy + fondo * d.k + 46,
          transform: "translateX(-50%)",
          display: "flex",
          alignItems: "center",
          height: 36,
          padding: "0 14px",
          borderRadius: 999,
          color: "var(--bianco)",
          fontSize: 13,
          whiteSpace: "nowrap",
          fontVariantNumeric: "tabular-nums",
          pointerEvents: "none",
        }}
      >
        {centro}
      </span>
    </>
  )
}

/** The grid's step as the Schema card writes it: "griglia di 30 arcmin". */
export function passoDellaGriglia(d: Disposizione): string {
  const passo = PASSI.find((g) => g * d.k >= PASSO_PX) ?? PASSI[PASSI.length - 1] ?? 600
  return t("planner.frame.schema.grid", { g: misuraAngolare(passo) })
}
