import type { CSSProperties, PointerEvent as EventoPuntatore, ReactNode } from "react"
import { useRef } from "react"

import type { PlannerFrame, SetupFrame } from "./api/planner"
import { Copia } from "./componenti/Copia"
import { Icona } from "./componenti/Icona"
import type { Scarto } from "./cielo/messaggi"
import { t } from "./i18n"
import { misuraAngolare } from "./PlannerDati"
import { postiDelCampo } from "./PlannerInquadraPosti"

// An [x, y] point of the framing plane in arcmin, x toward West, y toward South: outline, panels.
type Punto = PlannerFrame["outline"][number]

// [T] Planner v84 531-532: the free box of the desktop sky, between the controls and the ruler
const ALTO = 246
// px kept free under the field on the desktop sky, for the ruler
const BASSO = 186
// px kept free each side of the field on the desktop sky
const LATI = 60
// [T] Planner v84 1091: grid steps in arcmin (6' to 10 deg), the first at least 70 px apart
const PASSI = [6, 15, 30, 60, 120, 300, 600]
// least px between two framing grid lines
const PASSO_PX = 70
// the grid's step at this scale, arcmin
const passoInArcmin = (d: Disposizione) =>
  PASSI.find((g) => g * d.k >= PASSO_PX) ?? PASSI[PASSI.length - 1] ?? 600
// [T] Planner v139 `cY`: the centre's pill 32 px under the label
const SOTTO = 32

/** A layout of the backend's plane (arcmin, x toward West, y toward South) on the box. */
export interface Disposizione {
  cx: number
  cy: number
  /** px per arcmin */
  k: number
}

/** The phone's sheet: closed, half, full; `mos` while the Mosaico card is open. */
export type Foglio = "chiuso" | "meta" | "pieno" | "mos"

// [T] Planner v84 533: on the phone the field follows the sheet: centre y and box height as
// fractions of the height, then a zoom factor; 30 px a side
const TELEFONO: Record<Foglio, readonly [number, number, number]> = {
  chiuso: [0.51, 0.45, 1],
  meta: [0.27, 0.45, 0.7],
  pieno: [0.12, 0.45, 0.6],
  mos: [0.305, 0.22, 1],
}
// px kept free each side of the field on the phone
const LATI_TEL = 30

/** Where the plane sits: the field's centre in the free box, the whole drawing inside it at
 *  any angle (its farthest point as radius), times the zoom. Layout only. */
export function disponi(
  larghezza: number,
  altezza: number,
  punti: readonly Punto[],
  zoom: number,
  foglio: Foglio | null = null,
): Disposizione {
  const raggio = Math.max(1, ...punti.map(([x, y]) => Math.hypot(x, y)))
  if (foglio) {
    const [fy, fh, zf] = TELEFONO[foglio]
    const lato = Math.min(Math.max(200, larghezza - 2 * LATI_TEL), altezza * fh)
    return { cx: larghezza / 2, cy: altezza * fy, k: (lato / (2 * raggio)) * zoom * zf }
  }
  const alto = Math.max(110, altezza - BASSO - ALTO)
  const cy = ALTO + alto / 2
  const k = (Math.min(Math.max(220, larghezza - 2 * LATI), alto) / (2 * raggio)) * zoom
  return { cx: larghezza / 2, cy, k }
}

// SVG polygon points of plane outline points, placed on the box by the layout
function poligono(pp: readonly Punto[], d: Disposizione): string {
  return pp
    .map(([x, y]) => `${(d.cx + x * d.k).toFixed(1)},${(d.cy + y * d.k).toFixed(1)}`)
    .join(" ")
}

// The middle of the object's ellipse, px from the field's centre; null without an ellipse.
function mezzo(contorno: readonly Punto[], d: Disposizione): Scarto | null {
  const [a, b] = [contorno[0], contorno[contorno.length / 2]]
  return a && b ? { x: ((a[0] + b[0]) / 2) * d.k, y: ((a[1] + b[1]) / 2) * d.k } : null
}

/** Where the ellipse goes when the sky has been moved under it: from its own middle to the
 *  object's px from the field's centre. */
function spostato(contorno: readonly Punto[], d: Disposizione, segno: Scarto | null): string {
  const m = mezzo(contorno, d)
  if (!segno || !m) return ""
  return `translate(${(segno.x - m.x).toFixed(1)} ${(segno.y - m.y).toFixed(1)})`
}

// The round handle on the field: dragged around its centre, it turns the field.
function Maniglia({
  posto,
  ritirata,
  onRotazione,
}: {
  posto: Scarto
  ritirata: boolean
  onRotazione: (gradi: number) => void
}) {
  const presa = useRef<boolean>(false)
  const tira = (e: EventoPuntatore<HTMLButtonElement>) => {
    if (!presa.current) return
    const box = e.currentTarget.parentElement?.getBoundingClientRect()
    if (!box) return
    const a = Math.atan2(-(e.clientX - box.left), -(e.clientY - box.top))
    onRotazione((a * 180) / Math.PI)
  }
  return (
    <button
      type="button"
      className="al-tocco al-cliccabile al-plan__strato-29 al-plan__blocco-26 al-opacita"
      data-pieno={ritirata}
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
      style={
        {
          "--plan-left": `${posto.x}px`,
          "--plan-top": `${posto.y}px`,
          "--opacita": ritirata ? 0 : 1,
        } as CSSProperties
      }
    >
      <span
        aria-hidden="true"
        className="al-plan__tondo-11 al-alone-scuro al-fondo--cielo-accento al-tinta--cielo-accento-testo al-tondo"
      >
        <Icona nome="rotatore" piccola />
      </span>
    </button>
  )
}

/**
 * The field over the sky (planner.md, "La carta"; tavola v84 143-150): the field or the mosaic's
 * panels and the second setup dashed, as the backend drew them on the plane, with the rotation
 * handle, and a ring on the object's place. **Without the image**, the schema: a grid and the
 * object's ellipse too. Nothing is computed: the shapes are the route's.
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
  sotto,
  segno,
  conImmagine,
  ritirati,
}: {
  /** Null on the phone (tavola v84 348-357 has none). */
  centro: Centro | null
  /** Drawn on the sky under the field: the catalogue's objects. */
  sotto?: ReactNode
  /** Where Aladin says the object is; null: where the backend drew it. */
  segno: Scarto | null
  /** The photographed sky is there, under the field. */
  conImmagine: boolean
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
  /** Handle and label withdrawn (phone, sheet full: tavola v84 1116 `hOp`). */
  ritirati: boolean
}) {
  const posti = postiDelCampo(campo.panels, d, altezza, rotazione)
  const anello = segno ?? (conImmagine ? null : mezzo(contorno, d))
  return (
    <>
      <svg aria-hidden="true" width={larghezza} height={altezza} className="al-plan__strato-25">
        {!conImmagine && <CieloDisegnato contorno={contorno} d={d} segno={segno} />}
        {sotto}
        {campo.panels.map((pp, i) => (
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
      <div
        className="al-plan__strato-21 al-plan__blocco-18"
        style={{ "--plan-left": `${d.cx}px`, "--plan-top": `${d.cy}px` } as CSSProperties}
      >
        {anello && (
          <span
            aria-hidden="true"
            className="al-plan__tondo-10 al-tondo al-plan__blocco-18"
            style={
              { "--plan-left": `${anello.x}px`, "--plan-top": `${anello.y}px` } as CSSProperties
            }
          />
        )}
        <Maniglia posto={posti.maniglia} ritirata={ritirati} onRotazione={onRotazione} />
        <span
          className="al-plan__strato-30 al-dissolvenza al-legenda--piccola al-fondo--cielo-accento al-tinta--cielo-accento-testo al-peso-600 al-angolo-pillola al-plan__blocco-27 al-opacita"
          style={
            { "--plan-top": `${posti.etichetta}px`, "--opacita": ritirati ? 0 : 1 } as CSSProperties
          }
        >
          {etichetta}
        </span>
        {centro && <PillolaDelCentro centro={centro} y={posti.etichetta + SOTTO} />}
      </div>
    </>
  )
}

/** The centre's pill: "21h 12m 03s, +59 deg 59' 10", 20 deg", the text "Copia" writes and, off the
 *  object, "Rimetti al centro". */
export type Centro = { l: string; copia: string; ricentra: (() => void) | null }

// The centre's pill under the field's label, `y` px below the field's centre.
function PillolaDelCentro({ centro, y }: { centro: Centro; y: number }) {
  return (
    <div
      className="al-plan__strato-31 al-filo al-fondo--carta al-angolo-pillola al-testo al-testo--piccolo al-testo--pieno al-plan__blocco-3"
      style={{ "--plan-top": `${y}px` } as CSSProperties}
    >
      <span className="al-comune__testo-72">{centro.l}</span>
      {centro.ricentra && (
        <button
          type="button"
          className="al-bottone al-bottone--testo al-testo--su-cielo-tenue"
          onClick={centro.ricentra}
        >
          {t("planner.sky.recentre")}
        </button>
      )}
      <Copia testo={centro.copia} aria={t("planner.frame.copy.aria")} />
    </div>
  )
}

// The schema without the image: the grid and the object's ellipse, where the sky has it now.
function CieloDisegnato({
  contorno,
  d,
  segno,
}: {
  contorno: readonly Punto[]
  d: Disposizione
  segno: Scarto | null
}) {
  const pg = passoInArcmin(d) * d.k
  return (
    <>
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
      <rect width="100%" height="100%" fill="url(#planner-griglia)" />
      {contorno.length > 0 && (
        <polygon
          points={poligono(contorno, d)}
          transform={spostato(contorno, d, segno)}
          fill="color-mix(in srgb, var(--cielo-testo) 10%, transparent)"
          stroke="var(--cielo-testo)"
          strokeWidth={1.5}
        />
      )}
    </>
  )
}

/** The grid's step as the Schema card writes it: "griglia di 30 arcmin". */
export function passoDellaGriglia(d: Disposizione): string {
  return t("planner.frame.schema.grid", { g: misuraAngolare(passoInArcmin(d)) })
}
