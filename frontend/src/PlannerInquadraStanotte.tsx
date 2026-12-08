import type { CSSProperties } from "react"
import { Link } from "react-router"

import type { PlannerObject } from "./api/planner"
import type { components } from "./api/schema"
import { ZENIT_DEG } from "./disegnoDellaLuna"
import { gradi, oraDelSito, t } from "./i18n"
import { asseDellaNotte, oreDellAsse, percorso, verso } from "./PlannerDati"

type Notte = components["schemas"]["TonightOut"]

// [T] Planner v84 1038: 600 x 200, from the horizon to the zenith
const W = 600
const H = 200
const Y = (a: number) => H - (Math.max(0, Math.min(ZENIT_DEG, a)) / ZENIT_DEG) * H

export const VETRO: CSSProperties = {
  background: "var(--vetro)",
  backdropFilter: "var(--vetro-filtro)",
  WebkitBackdropFilter: "var(--vetro-filtro)",
  boxShadow: "inset 0 0 0 1px var(--vetro-bordo)",
}

/**
 * **Stanotte** over the Inquadratura (tavola v84 166-177): the object's curve with the dark, the
 * minimum altitude and now, the useful window and the highest. All from the object's card.
 */
export function PlannerInquadraStanotte({
  oggetto,
  notte,
  adesso,
  onChiudi,
}: {
  oggetto: PlannerObject
  notte: Notte | undefined
  /** "52 degrees", or null outside the night. */
  adesso: string | null
  onChiudi: () => void
}) {
  const senzaSito = oggetto.state === "no_site"
  const pronto = oggetto.state === "ready"
  const traccia = oggetto.track
  const { x } = asseDellaNotte(traccia, W)
  const buio = notte?.chart
  const bx = buio?.dark_from ? x(buio.dark_from) : 0
  const bw = buio?.dark_from && buio.dark_until ? x(buio.dark_until) - bx : 0
  const alto = oggetto.highest
  const finestra = oggetto.window
  // The line of now only inside the night the track covers (adesso is null outside)
  const xOra = adesso !== null ? x(new Date().toISOString()) : null
  const d = percorso(traccia, x, Y)
  const righe = senzaSito
    ? [{ l: t("planner.frame.tonight.site"), v: t("planner.frame.tonight.site.v") }]
    : alto && alto.altitude_deg < 0
      ? [{ l: t("planner.frame.tonight.title"), v: t("planner.frame.tonight.never") }]
      : [
          {
            l: t("planner.night.window"),
            v: !pronto
              ? "\u{2014}"
              : finestra && finestra.length === 2
                ? `${oraDelSito(finestra[0] ?? "")} \u{2013} ${oraDelSito(finestra[1] ?? "")}`
                : t("planner.night.window.none"),
          },
          {
            l: t("planner.frame.tonight.highest"),
            v:
              pronto && alto
                ? t("planner.frame.tonight.highest.v", {
                    ora: oraDelSito(alto.at),
                    alt: gradi(alto.altitude_deg),
                    dir: verso(alto.toward),
                  })
                : "\u{2014}",
          },
        ]
  const alt = oggetto.altitude_deg ?? 0

  return (
    <section
      aria-label={t("planner.frame.tonight.title")}
      style={{
        ...VETRO,
        position: "absolute",
        top: 64,
        right: 16,
        width: 300,
        boxSizing: "border-box",
        zIndex: 4,
        borderRadius: 22,
        padding: "12px 16px",
        display: "flex",
        flexDirection: "column",
        gap: 6,
        color: "var(--bianco)",
        boxShadow: "inset 0 0 0 1px var(--vetro-bordo), var(--ombra-vetro)",
      }}
    >
      <span
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "baseline",
          gap: 10,
        }}
      >
        <button
          type="button"
          onClick={onChiudi}
          aria-expanded="true"
          aria-label={t("planner.frame.tonight.close.aria")}
          style={{
            display: "flex",
            alignItems: "center",
            gap: 6,
            minHeight: 32,
            padding: 0,
            border: 0,
            background: "transparent",
            color: "inherit",
            font: "inherit",
            fontSize: 15,
            fontWeight: 600,
            cursor: "pointer",
          }}
        >
          {t("planner.frame.tonight.close")}
        </button>
        <span style={{ fontSize: 12, color: "var(--cielo-tenue)" }}>
          {senzaSito
            ? t("planner.frame.tonight.noSite")
            : t("planner.frame.tonight.now", { ora: adesso ?? "\u{2014}" })}
        </span>
      </span>
      {!senzaSito && traccia.length > 1 && (
        <div style={{ display: "flex", flexDirection: "column", gap: 3 }}>
          <svg
            viewBox={`0 0 ${W} ${H}`}
            preserveAspectRatio="none"
            role="img"
            aria-label={t("planner.frame.tonight.curve")}
            style={{ width: "100%", height: 52, display: "block", overflow: "visible" }}
          >
            <rect x={bx} y={0} width={Math.max(0, bw)} height={H} fill="rgba(255,255,255,.07)" />
            <line
              x1={0}
              x2={W}
              y1={Y(alt)}
              y2={Y(alt)}
              stroke="var(--cielo-tenue)"
              strokeWidth={1}
              strokeDasharray="3 4"
              vectorEffect="non-scaling-stroke"
            />
            <path
              d={`${d}L${W} ${H}L0 ${H}Z`}
              fill="color-mix(in srgb, var(--cielo-accento) 16%, transparent)"
            />
            <path
              d={d}
              fill="none"
              stroke="var(--cielo-accento)"
              strokeWidth={2.5}
              strokeLinejoin="round"
              vectorEffect="non-scaling-stroke"
            />
            {xOra !== null && (
              <line
                x1={xOra}
                x2={xOra}
                y1={0}
                y2={H}
                stroke="var(--cielo-testo)"
                strokeWidth={1.5}
                vectorEffect="non-scaling-stroke"
              />
            )}
          </svg>
          <div
            style={{ position: "relative", height: 13, fontSize: 10, color: "var(--cielo-tenue)" }}
          >
            {oreDellAsse(traccia, 2).map((o) => (
              <span
                key={o.x}
                style={{ position: "absolute", left: o.x, transform: "translateX(-50%)" }}
              >
                {o.l}
              </span>
            ))}
          </div>
        </div>
      )}
      {righe.map((r) => (
        <span
          key={r.l}
          style={{ display: "flex", justifyContent: "space-between", gap: 12, fontSize: 13 }}
        >
          <span style={{ color: "var(--cielo-tenue)" }}>{r.l}</span>
          <span style={{ textAlign: "right" }}>{r.v}</span>
        </span>
      ))}
      {senzaSito && (
        <Link
          to="/impostazioni/siti"
          style={{
            alignSelf: "flex-start",
            minHeight: 32,
            display: "flex",
            alignItems: "center",
            fontSize: 13,
            fontWeight: 600,
            color: "var(--cielo-accento)",
          }}
        >
          {t("planner.frame.tonight.addSite")}
        </Link>
      )}
    </section>
  )
}
