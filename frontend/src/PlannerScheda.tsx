import type { CSSProperties } from "react"
import { Link } from "react-router"

import type { PlannerObject } from "./api/planner"
import type { components } from "./api/schema"
import { gradi, numero, oraDelSito, oreEMinuti, t } from "./i18n"
import {
  asseDellaNotte,
  datiDelCatalogo,
  oreDellAsse,
  percorso,
  tipoECostellazione,
  verso,
} from "./PlannerDati"

type Notte = components["schemas"]["TonightOut"]

// [T] Planner v84 791: 300 x 90, from -10 to 90 degrees
const W = 300
const H = 90
const Y = (h: number) => (90 - Math.max(-10, Math.min(90, h))) * 0.9

const RIGA: CSSProperties = {
  display: "flex",
  justifyContent: "space-between",
  gap: 12,
  fontSize: 13,
}

/**
 * The card of the chosen object (tavola v84 Planner 62-98): its kind, the catalogue, my shots,
 * the night's curve and two rows. Without the time bar (step 45) it says the night's highest.
 */
export function PlannerScheda({
  oggetto,
  notte,
  telefono,
  onChiudi,
  onPianifica,
}: {
  oggetto: PlannerObject
  notte: Notte | undefined
  telefono: boolean
  onChiudi: () => void
  onPianifica: () => void
}) {
  const r = oggetto.row
  const alt = oggetto.altitude_deg ?? 0
  const alto = oggetto.highest
  const sale = alto !== null && alto.altitude_deg > 0
  // Not ready: the hours are being written, a missing highest is not "below the horizon"
  const sotto = oggetto.state === "ready" ? t("planner.card.below") : "\u2014"
  const { x } = asseDellaNotte(oggetto.track, W)
  const buio = notte?.chart
  const bx = buio?.dark_from ? x(buio.dark_from) : 0
  const bw = buio?.dark_from && buio.dark_until ? x(buio.dark_until) - bx : 0
  const s = r.shot
  const finestra = oggetto.window
  return (
    <aside
      aria-label={t("planner.card", { id: r.name })}
      style={{
        boxSizing: "border-box",
        background: "var(--carta)",
        color: "var(--testo)",
        borderRadius: 24,
        padding: telefono ? "10px 16px 16px" : "18px 18px 16px",
        display: "flex",
        flexDirection: "column",
        gap: telefono ? 14 : 12,
        boxShadow: "0 24px 60px rgba(0,0,0,.45)",
        animation: "alFadeUp .22s ease-out both",
        overflow: "auto",
      }}
    >
      <div style={{ display: "flex", alignItems: "flex-start", gap: 12 }}>
        <div style={{ display: "flex", flexDirection: "column", gap: 4, flex: 1, minWidth: 0 }}>
          <span style={{ fontSize: 12, color: "var(--tenue)" }}>{tipoECostellazione(r)}</span>
          <b
            style={{
              fontSize: telefono ? 26 : 30,
              fontWeight: 400,
              letterSpacing: "-.01em",
              lineHeight: 1.1,
            }}
          >
            {r.name}
          </b>
          {r.common_name && <span style={{ fontSize: 15 }}>{r.common_name}</span>}
          <span style={{ fontSize: 12, color: "var(--tenue)" }}>
            {datiDelCatalogo(r.magnitude, r.size_arcmin)}
          </span>
        </div>
        <button
          type="button"
          className="al-bottone al-bottone--icona al-bottone--tenue"
          onClick={onChiudi}
          aria-label={t("planner.card.close")}
          style={{ flex: "none" }}
        >
          {"\u00d7"}
        </button>
      </div>

      {s && (
        <div
          style={{
            display: "flex",
            flexDirection: "column",
            gap: 10,
            padding: "14px 16px",
            borderRadius: 18,
            background: "var(--carta-2)",
          }}
        >
          <span style={{ fontSize: 12, color: "var(--tenue)" }}>{t("planner.card.shots")}</span>
          <span style={{ display: "flex", alignItems: "baseline", gap: 10, flexWrap: "wrap" }}>
            <b style={{ fontSize: 44, fontWeight: 300, lineHeight: 1, letterSpacing: "-.02em" }}>
              {s.integration_s > 0 ? oreEMinuti(s.integration_s) : t("planner.list.untimed")}
            </b>
            <span style={{ fontSize: 13, color: "var(--tenue)" }}>
              {t("planner.list.frames", {
                n: numero(s.frames),
                prod:
                  s.productions === 1
                    ? t("planner.list.productions.one")
                    : t("planner.list.productions", { n: numero(s.productions) }),
              })}
            </span>
          </span>
        </div>
      )}

      <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
        <span style={{ display: "flex", alignItems: "baseline", gap: 10 }}>
          <b
            style={{
              fontSize: s ? 30 : telefono ? 38 : 48,
              fontWeight: 300,
              lineHeight: 1,
              letterSpacing: "-.02em",
              fontVariantNumeric: "tabular-nums",
            }}
          >
            {sale ? gradi(alto.altitude_deg) : "\u2014"}
          </b>
          <span style={{ fontSize: 13, color: "var(--tenue)" }}>
            {sale
              ? t("planner.card.high", { ora: oraDelSito(alto.at), dir: verso(alto.toward) })
              : sotto}
          </span>
        </span>
        {oggetto.track.length > 1 && (
          <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
            <svg
              viewBox={`0 0 ${W} ${H}`}
              preserveAspectRatio="none"
              role="img"
              aria-label={t("planner.card.curve", { alt: gradi(alt) })}
              style={{ width: "100%", height: 58, display: "block", overflow: "visible" }}
            >
              <rect x={bx} y={0} width={Math.max(0, bw)} height={H} fill="var(--carta-2)" />
              <line
                x1={0}
                x2={W}
                y1={Y(0)}
                y2={Y(0)}
                stroke="var(--linea)"
                strokeWidth={1}
                vectorEffect="non-scaling-stroke"
              />
              <line
                x1={0}
                x2={W}
                y1={Y(alt)}
                y2={Y(alt)}
                stroke="var(--tenue)"
                strokeWidth={1}
                strokeDasharray="3 4"
                vectorEffect="non-scaling-stroke"
              />
              <path
                d={percorso(oggetto.track, x, Y)}
                fill="none"
                stroke="var(--accento)"
                strokeWidth={2}
                strokeLinejoin="round"
                vectorEffect="non-scaling-stroke"
              />
            </svg>
            <div style={{ position: "relative", height: 14, fontSize: 11, color: "var(--tenue)" }}>
              {oreDellAsse(oggetto.track, 3).map((h) => (
                <span
                  key={h.x}
                  style={{ position: "absolute", left: h.x, transform: "translateX(-50%)" }}
                >
                  {h.l}
                </span>
              ))}
            </div>
          </div>
        )}
        <span style={RIGA}>
          <span style={{ color: "var(--tenue)" }}>{t("planner.card.highest")}</span>
          <span style={{ textAlign: "right" }}>
            {sale
              ? t("planner.card.highest.v", {
                  alt: gradi(alto.altitude_deg),
                  ora: oraDelSito(alto.at),
                })
              : sotto}
          </span>
        </span>
        <span style={RIGA}>
          <span style={{ color: "var(--tenue)" }}>
            {t("planner.card.above", { alt: gradi(alt) })}
          </span>
          <span style={{ textAlign: "right" }}>
            {finestra && finestra.length === 2
              ? `${oraDelSito(finestra[0] ?? "")}\u2013${oraDelSito(finestra[1] ?? "")}`
              : oggetto.state === "ready"
                ? t("planner.card.never")
                : "\u2014"}
          </span>
        </span>
      </div>

      <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
        <button
          type="button"
          className={`al-bottone al-bottone--pieno ${telefono ? "" : "al-bottone--piccolo"}`}
          onClick={onPianifica}
        >
          {t("planner.card.plan")}
        </button>
        {s && (
          <Link
            to={`/archivio?q=${encodeURIComponent(r.name)}`}
            className={`al-bottone al-bottone--tenue ${telefono ? "" : "al-bottone--piccolo"}`}
          >
            {t("planner.card.archive")}
          </Link>
        )}
      </div>
    </aside>
  )
}
