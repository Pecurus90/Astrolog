import { useRef } from "react"

import type { SetupFrame } from "./api/planner"
import { gradi, t } from "./i18n"
import { PillolaDelCampo } from "./PlannerInquadraSetup"
import { VETRO } from "./PlannerInquadraStanotte"

// [T] Planner v84 964: the ruler moves 5 px a degree
const PX_PER_GRADO = 5
// [P planner.md "La rotazione"] 0-180: a field turned by a half turn covers the same sky
export const GIRO = 180

/** **Rotazione e mosaico** (tavola v84 178-185): the ruler, by drag or keys, and the mosaic tile. */
export function RigaDellaRotazione({
  rot,
  onRuota,
  mosaico,
  mosaicoAperto,
  onMosaico,
}: {
  rot: number
  onRuota: (gradi: number) => void
  /** The grid, columns by rows. */
  mosaico: string
  mosaicoAperto: boolean
  onMosaico: () => void
}) {
  const presa = useRef<{ x: number; r0: number } | null>(null)
  return (
    <div
      role="group"
      aria-label={t("planner.frame.rotation.group")}
      style={{
        ...VETRO,
        position: "absolute",
        left: "50%",
        bottom: 18,
        transform: "translateX(-50%)",
        width: "min(540px, calc(100% - 32px))",
        height: 62,
        boxSizing: "border-box",
        display: "flex",
        alignItems: "center",
        gap: 8,
        padding: "0 8px 0 16px",
        borderRadius: 22,
        color: "var(--bianco)",
        zIndex: 5,
        boxShadow: "inset 0 0 0 1px var(--vetro-bordo), var(--ombra-vetro)",
      }}
    >
      <span
        style={{
          display: "flex",
          flexDirection: "column",
          flex: "none",
          minWidth: 92,
          lineHeight: 1.15,
        }}
      >
        <span style={{ fontSize: 11, color: "var(--cielo-testo-2)" }}>
          {t("planner.frame.rotation")}
        </span>
        <b style={{ fontSize: 18, fontWeight: 500, fontVariantNumeric: "tabular-nums" }}>
          {gradi(rot)}
        </b>
        <span style={{ fontSize: 10, color: "var(--cielo-testo-2)" }}>
          {t("planner.frame.rotation.sub")}
        </span>
      </span>
      <div
        role="slider"
        tabIndex={0}
        aria-label={t("planner.frame.rotation.ruler")}
        aria-valuemin={0}
        aria-valuemax={GIRO - 1}
        aria-valuenow={Math.round(rot)}
        onPointerDown={(e) => {
          e.currentTarget.setPointerCapture(e.pointerId)
          presa.current = { x: e.clientX, r0: rot }
        }}
        onPointerMove={(e) => {
          const q = presa.current
          if (q) onRuota(q.r0 + (q.x - e.clientX) / PX_PER_GRADO)
        }}
        onPointerUp={() => (presa.current = null)}
        onPointerCancel={() => (presa.current = null)}
        onKeyDown={(e) => {
          const k: Record<string, number> = {
            ArrowLeft: -1,
            ArrowRight: 1,
            PageDown: -10,
            PageUp: 10,
          }
          const v = k[e.key]
          if (v !== undefined) {
            e.preventDefault()
            e.stopPropagation()
            onRuota(rot + v)
          }
        }}
        style={{
          position: "relative",
          flex: 1,
          height: 44,
          cursor: "ew-resize",
          touchAction: "none",
          outlineOffset: 2,
        }}
      >
        <span
          aria-hidden="true"
          style={{
            position: "absolute",
            left: 0,
            right: 0,
            top: 12,
            height: 20,
            background:
              "repeating-linear-gradient(90deg, rgba(255,255,255,.8) 0 1px, transparent 1px 10px)",
            backgroundPosition: `${-rot * PX_PER_GRADO}px 0`,
            WebkitMask: "linear-gradient(90deg,transparent,#000 22%,#000 78%,transparent)",
            mask: "linear-gradient(90deg,transparent,#000 22%,#000 78%,transparent)",
          }}
        />
        <span
          aria-hidden="true"
          style={{
            position: "absolute",
            left: "50%",
            top: 6,
            bottom: 6,
            width: 2,
            marginLeft: -1,
            borderRadius: 1,
            background: "var(--cielo-accento)",
          }}
        />
      </div>
      <button
        type="button"
        className="al-bottone al-bottone--cielo al-bottone--tessera"
        onClick={onMosaico}
        aria-haspopup="dialog"
        aria-expanded={mosaicoAperto}
        aria-label={t("planner.frame.mosaic.aria", { m: mosaico })}
        style={{
          flex: "none",
          display: "flex",
          flexDirection: "column",
          alignItems: "flex-start",
          justifyContent: "center",
          minWidth: 76,
        }}
      >
        <span style={{ fontSize: 10, color: "var(--cielo-testo-2)" }}>
          {t("planner.frame.mosaic")}
        </span>
        <b style={{ fontSize: 16, fontWeight: 500 }}>{mosaico}</b>
      </button>
    </div>
  )
}

/** The **Schema** card (tavola v84 188-194): grid, why there is no image, legend and fit; the
 *  keys' hint and the compass beside it. */
export function CartaDelloSchema({
  campo,
  griglia,
  oggetto,
  setup,
}: {
  campo: SetupFrame | null
  griglia: string
  oggetto: string
  setup: string
}) {
  return (
    <>
      <span
        style={{
          position: "absolute",
          left: 18,
          bottom: 92,
          fontSize: 11,
          color: "var(--cielo-credito)",
          pointerEvents: "none",
          zIndex: 4,
        }}
      >
        {t("planner.frame.hint")}
      </span>
      {campo && (
        <div
          role="note"
          aria-label={t("planner.frame.schema")}
          style={{
            ...VETRO,
            position: "absolute",
            left: 16,
            bottom: 116,
            width: 280,
            boxSizing: "border-box",
            zIndex: 4,
            padding: "12px 14px",
            borderRadius: 20,
            display: "flex",
            flexDirection: "column",
            gap: 7,
            color: "var(--bianco)",
            fontSize: 12,
          }}
        >
          <span
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "baseline",
              gap: 8,
            }}
          >
            <b style={{ fontSize: 14, fontWeight: 600 }}>{t("planner.frame.schema")}</b>
            <span style={{ color: "var(--cielo-testo-2)" }}>{griglia}</span>
          </span>
          <span style={{ lineHeight: 1.4, color: "var(--cielo-testo-2)", textWrap: "pretty" }}>
            {t("planner.frame.schema.state")}
          </span>
          <span style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <i
              aria-hidden="true"
              style={{
                flex: "none",
                width: 18,
                height: 9,
                boxSizing: "border-box",
                borderRadius: "50%",
                border: "1.5px solid var(--cielo-testo)",
              }}
            />
            {oggetto}
          </span>
          <span style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <i
              aria-hidden="true"
              style={{
                flex: "none",
                width: 16,
                height: 11,
                boxSizing: "border-box",
                border: "1.6px solid var(--cielo-accento)",
              }}
            />
            <span style={{ minWidth: 0, textWrap: "pretty" }}>{setup}</span>
          </span>
          <span style={{ display: "flex" }}>
            <PillolaDelCampo fit={campo.fit} />
          </span>
        </div>
      )}
      <svg
        width="64"
        height="64"
        viewBox="0 0 64 64"
        role="img"
        aria-label={t("planner.frame.compass")}
        style={{
          position: "absolute",
          right: 18,
          bottom: 96,
          zIndex: 4,
          color: "var(--cielo-testo)",
        }}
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
          {t("planner.dir.n")}
        </text>
        <text x="6" y="50" textAnchor="middle" fontSize="11" fontWeight="700" fill="currentColor">
          {t("planner.dir.e")}
        </text>
      </svg>
    </>
  )
}
