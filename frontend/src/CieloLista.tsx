import type { ReactNode } from "react"

import type { ListRow, PlannerList } from "./api/planner"
import { type Chiave, gradi, numero, oraDelSito, oreEMinuti, t } from "./i18n"

export type QualeLista = "best" | "projects" | "shots"

// [D tavola v84 Planner:870] twelve rows, then "Mostra tutti"
export const RIGHE_DELLA_LISTA = 12

const TITOLI: Record<QualeLista, Chiave> = {
  best: "planner.list.best",
  projects: "planner.list.projects",
  shots: "planner.list.shots",
}

function produzioni(n: number): string {
  return n === 1
    ? t("planner.list.productions.one")
    : t("planner.list.productions", { n: numero(n) })
}

/** What a row says on its right and under its name, by list (tavola v84 Planner 863-868). */
function riga(quale: QualeLista, r: ListRow) {
  if (quale === "shots") {
    const s = r.shot
    return {
      v: s && s.integration_s > 0 ? oreEMinuti(s.integration_s) : t("planner.list.untimed"),
      vSub: t("planner.list.exposure"),
      info: s
        ? t("planner.list.frames", { n: numero(s.frames), prod: produzioni(s.productions) })
        : "",
    }
  }
  const sale = r.visible_min !== null && r.visible_min > 0
  const info =
    r.highest_alt !== null && r.highest_at !== null
      ? t(r.moon_deg === null ? "planner.list.info.noMoon" : "planner.list.info", {
          alt: gradi(r.highest_alt),
          ora: oraDelSito(r.highest_at),
          luna: r.moon_deg === null ? "" : gradi(r.moon_deg),
        })
      : ""
  return {
    v: sale ? oreEMinuti((r.visible_min ?? 0) * 60) : "\u2014",
    vSub: t(sale ? "planner.list.visible" : "planner.list.notRising"),
    info: quale === "projects" ? "" : info,
  }
}

/**
 * **CieloLista** (tavola v84): one of the three lists, rows as the backend sends them in its order.
 * The number in the circle is the row's place, the marks on the map arrive with step 45.
 */
export function CieloLista({
  quale,
  lista,
  sotto,
  criteri,
  tutti,
  onTutti,
  scelto,
  onScegli,
}: {
  quale: QualeLista
  lista: PlannerList | undefined
  sotto: string
  criteri: ReactNode
  tutti: boolean
  onTutti: () => void
  scelto: string | null
  onScegli: (key: string) => void
}) {
  const righe = lista?.rows ?? []
  const totale = lista?.total ?? 0
  const unita =
    quale === "best"
      ? t(totale === 1 ? "planner.list.unit.best.one" : "planner.list.unit.best")
      : t(quale === "projects" ? "planner.list.unit.projects" : "planner.list.unit.shots")
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 14, minWidth: 0 }}>
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "flex-start",
          gap: 16,
        }}
      >
        <div style={{ display: "flex", flexDirection: "column", gap: 4, minWidth: 0 }}>
          <span style={{ fontSize: 22, fontWeight: 500 }}>{t(TITOLI[quale])}</span>
          <span style={{ fontSize: 13, color: "var(--tenue)", textWrap: "pretty" }}>{sotto}</span>
        </div>
        <span
          style={{
            display: "flex",
            flexDirection: "column",
            alignItems: "flex-end",
            gap: 2,
            flex: "none",
            textAlign: "right",
          }}
        >
          <b style={{ fontSize: 44, fontWeight: 300, lineHeight: 1, letterSpacing: "-.02em" }}>
            {numero(totale)}
          </b>
          <span style={{ fontSize: 12, color: "var(--tenue)" }}>{unita}</span>
        </span>
      </div>
      {criteri}
      <div style={{ display: "flex", flexDirection: "column" }}>
        {righe.map((r, i) => {
          const d = riga(quale, r)
          const corrente = scelto === r.key
          const p = r.project
          return (
            <button
              key={r.key}
              type="button"
              onClick={() => onScegli(r.key)}
              aria-current={corrente ? "true" : undefined}
              style={{
                display: "grid",
                gridTemplateColumns: "26px minmax(0,1fr) auto",
                gap: 12,
                alignItems: "center",
                minHeight: 52,
                padding: "6px 10px",
                margin: "0 -10px",
                border: 0,
                borderRadius: 14,
                background: corrente ? "var(--carta-2)" : "transparent",
                color: "inherit",
                textAlign: "left",
                cursor: "pointer",
              }}
            >
              <b
                aria-hidden="true"
                style={{
                  display: "grid",
                  placeItems: "center",
                  width: 24,
                  height: 24,
                  borderRadius: 999,
                  background: "var(--scelta)",
                  color: "var(--scelta-testo)",
                  fontSize: 12,
                  fontWeight: 700,
                }}
              >
                {numero(i + 1)}
              </b>
              <span style={{ display: "flex", flexDirection: "column", gap: 3, minWidth: 0 }}>
                <span
                  style={{
                    display: "flex",
                    alignItems: "baseline",
                    gap: 8,
                    minWidth: 0,
                    whiteSpace: "nowrap",
                    overflow: "hidden",
                  }}
                >
                  <b style={{ fontWeight: 600 }}>{r.name}</b>
                  {r.common_name && (
                    <span
                      style={{
                        color: "var(--tenue)",
                        fontSize: 13,
                        overflow: "hidden",
                        textOverflow: "ellipsis",
                      }}
                    >
                      {r.common_name}
                    </span>
                  )}
                </span>
                {p && (
                  <span
                    style={{
                      display: "flex",
                      alignItems: "center",
                      gap: 8,
                      fontSize: 12,
                      color: "var(--tenue)",
                      minWidth: 0,
                    }}
                  >
                    <span
                      style={{
                        flex: "none",
                        width: 72,
                        height: 6,
                        borderRadius: 999,
                        background: "var(--traccia)",
                        overflow: "hidden",
                      }}
                    >
                      <i
                        style={{
                          display: "block",
                          height: "100%",
                          borderRadius: 999,
                          background: "var(--accento)",
                          width: `min(100%, ${p.done_pct ?? 0}%)`,
                        }}
                      />
                    </span>
                    <span
                      style={{ whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}
                    >
                      {p.goal_s === null
                        ? t("planner.list.project.noGoal", {
                            fatte: oreEMinuti(p.done_s),
                            setup: p.rig_title ?? "",
                          })
                        : t("planner.list.project", {
                            fatte: oreEMinuti(p.done_s),
                            obiettivo: oreEMinuti(p.goal_s),
                            setup: p.rig_title ?? "",
                          })}
                    </span>
                  </span>
                )}
                {d.info && (
                  <span
                    style={{
                      fontSize: 12,
                      color: "var(--tenue)",
                      whiteSpace: "nowrap",
                      overflow: "hidden",
                      textOverflow: "ellipsis",
                    }}
                  >
                    {d.info}
                  </span>
                )}
              </span>
              <span
                style={{ display: "flex", flexDirection: "column", alignItems: "flex-end", gap: 1 }}
              >
                <b
                  style={{
                    fontWeight: 500,
                    fontVariantNumeric: "tabular-nums",
                    whiteSpace: "nowrap",
                  }}
                >
                  {d.v}
                </b>
                <span style={{ fontSize: 11, color: "var(--tenue)", whiteSpace: "nowrap" }}>
                  {d.vSub}
                </span>
              </span>
            </button>
          )
        })}
      </div>
      {lista && righe.length === 0 && quale === "best" && (
        <span
          style={{
            padding: "14px 16px",
            borderRadius: 16,
            background: "var(--carta-2)",
            fontSize: 13,
            textWrap: "pretty",
          }}
        >
          {t("planner.list.empty")}
        </span>
      )}
      {totale > RIGHE_DELLA_LISTA && (
        <button
          type="button"
          className="al-bottone al-bottone--tenue al-bottone--piccolo"
          onClick={onTutti}
          style={{ alignSelf: "flex-start" }}
        >
          {tutti
            ? t("planner.list.first", { n: numero(RIGHE_DELLA_LISTA) })
            : t("planner.list.all", { n: numero(totale) })}
        </button>
      )}
    </div>
  )
}
