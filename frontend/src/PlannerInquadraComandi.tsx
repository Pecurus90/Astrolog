import { type CSSProperties, type KeyboardEvent, type PointerEvent, useRef } from "react"

import type { SetupFrame } from "./api/planner"
import { Tema } from "./componenti/Tema"
import { gradi, t, maiuscola } from "./i18n"
import { PillolaDelCampo } from "./PlannerInquadraSetup"

// [T] Planner v84 964: the ruler moves 5 px a degree
const PX_PER_GRADO = 5
// [P planner.md "La rotazione"] 0-180: a field turned by a half turn covers the same sky
export const GIRO = 180
// [T] Planner v139 `P.righello.tasti`: arrows a degree, page keys ten
const TASTI: Record<string, number> = { ArrowLeft: -1, ArrowRight: 1, PageDown: -10, PageUp: 10 }

/** The ruler's gestures, drag and keys, and where its ticks sit; `onFine` when a drag ends. */
export function useRighello(rot: number, onRuota: (gradi: number) => void, onFine?: () => void) {
  const presa = useRef<{ x: number; r0: number } | null>(null)
  const lascia = () => {
    if (presa.current) onFine?.()
    presa.current = null
  }
  return {
    posizione: `${-rot * PX_PER_GRADO}px 0`,
    gesti: {
      onPointerDown: (e: PointerEvent<HTMLDivElement>) => {
        e.currentTarget.setPointerCapture(e.pointerId)
        presa.current = { x: e.clientX, r0: rot }
      },
      onPointerMove: (e: PointerEvent<HTMLDivElement>) => {
        const q = presa.current
        if (q) onRuota(q.r0 + (q.x - e.clientX) / PX_PER_GRADO)
      },
      onPointerUp: lascia,
      onPointerCancel: lascia,
      onKeyDown: (e: KeyboardEvent<HTMLDivElement>) => {
        const v = TASTI[e.key]
        if (v === undefined) return
        e.preventDefault()
        e.stopPropagation()
        onRuota(rot + v)
      },
    },
  }
}

/** **Rotazione e mosaico** (tavola v139 Planner 157-164): the ruler, by drag or keys, and the
 *  mosaic tile that opens its card. */
export function RigaDellaRotazione({
  rot,
  onRuota,
  mosaico,
  mosaicoAperto,
  onMosaico,
}: {
  rot: number
  onRuota: (gradi: number) => void
  /** The grid, columns by rows, or how many panels; null: no mosaic for what is framed. */
  mosaico: string | null
  mosaicoAperto: boolean
  onMosaico: () => void
}) {
  const righello = useRighello(rot, onRuota)
  return (
    // over a sky that is dark in every theme: its marks are white
    <Tema modo="scuro">
      <div
        role="group"
        aria-label={t("planner.frame.rotation.group")}
        className="al-plan__strato-36 al-fondo--carta al-tinta--testo al-angolo-5"
      >
        <span className="al-plan__colonna-17 al-interlinea-stretta">
          <span className="al-testo al-testo--nota al-testo--su-cielo">
            {t("planner.frame.rotation")}
          </span>
          <b className="al-testo al-testo--grande al-testo--forte">{gradi(rot)}</b>
        </span>
        <div
          role="slider"
          tabIndex={0}
          aria-label={t("planner.frame.rotation.ruler")}
          aria-valuemin={0}
          aria-valuemax={GIRO - 1}
          aria-valuenow={Math.round(rot)}
          {...righello.gesti}
          className="al-plan__blocco-15 al-contorno-fuori"
        >
          <span
            aria-hidden="true"
            className="al-plan__strato-37 al-righello al-plan__blocco-28"
            style={{ "--plan-background-position": righello.posizione } as CSSProperties}
          />
          <span
            aria-hidden="true"
            className="al-plan__strato-38 al-angolo-0 al-fondo--cielo-accento"
          />
        </div>
        {mosaico !== null && (
          <button
            type="button"
            className="al-bottone al-bottone--tenue al-bottone--tessera al-bottone--mosaico"
            onClick={onMosaico}
            aria-haspopup="dialog"
            aria-expanded={mosaicoAperto}
            aria-label={t("planner.frame.mosaic.aria", { m: mosaico })}
          >
            <span className="al-testo al-testo--nota al-testo--su-cielo">
              {maiuscola(t("ui.word.mosaic"))}
            </span>
            <b className="al-testo al-testo--medio al-testo--forte">{mosaico}</b>
          </button>
        )}
      </div>
    </Tema>
  )
}

/** The **Schema** card (tavola v139 Planner 166-172): grid, why there is no image, legend and
 *  fit, with the compass beside it. */
export function CartaDelloSchema({
  campo,
  griglia,
  stato,
  onRiprova,
  oggetto,
  setup,
}: {
  campo: SetupFrame | null
  griglia: string
  /** Why there is no image. */
  stato: string
  /** "Riprova l'immagine"; null: nothing to try again. */
  onRiprova: (() => void) | null
  oggetto: string
  setup: string
}) {
  if (!campo) return null
  return (
    <>
      <div
        role="note"
        aria-label={t("planner.frame.schema")}
        className="al-plan__strato-41 al-filo al-fondo--carta al-angolo-4 al-testo al-testo--nota al-testo--pieno"
      >
        <span className="al-riga al-riga--base al-tra al-spazio-3">
          <b className="al-testo al-testo--testo al-testo--forte">{t("planner.frame.schema")}</b>
          <span className="al-testo--su-cielo">{griglia}</span>
        </span>
        <span role="status" className="al-testo al-testo--su-cielo">
          {stato}
        </span>
        <span className="al-riga al-spazio-3">
          <i aria-hidden="true" className="al-plan__tondo-12 al-segno-oggetto al-tondo" />
          {oggetto}
        </span>
        <span className="al-riga al-spazio-3">
          <i aria-hidden="true" className="al-plan__testo-40 al-segno-campo" />
          <span className="al-testo al-riducibile">{setup}</span>
        </span>
        <span className="al-riga al-a-capo al-spazio-3">
          <PillolaDelCampo fit={campo.fit} />
          {onRiprova && (
            <button
              type="button"
              onClick={onRiprova}
              className="al-bottone al-bottone--tenue al-a-destra"
            >
              {t("planner.sky.retry")}
            </button>
          )}
        </span>
      </div>
      <svg
        width="64"
        height="64"
        viewBox="0 0 64 64"
        role="img"
        aria-label={t("planner.frame.compass")}
        className="al-plan__grafico-3 al-tinta--cielo-testo"
      >
        <path
          d="M46 46V14M46 46H14"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.6"
          strokeLinecap="round"
        />
        <path
          d="M42 19l4-6 4 6M19 42l-6 4 6 4"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.6"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <text x="46" y="9" textAnchor="middle" fontSize="11" fontWeight="700" fill="currentColor">
          {t("unit.dir.n")}
        </text>
        <text x="6" y="50" textAnchor="middle" fontSize="11" fontWeight="700" fill="currentColor">
          {t("unit.dir.e")}
        </text>
      </svg>
    </>
  )
}
