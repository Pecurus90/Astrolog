import type { ReactNode } from "react"

import type { ListRow, PlannerList } from "./api/planner"
import type { components } from "./api/schema"
import { type Chiave, gradi, numero, oraDelSito, oreEMinuti, oreOSenzaDurata, t } from "./i18n"

// Which Planner list: the best tonight, the projects, or the objects already shot.
export type QualeLista = components["schemas"]["ListName"]

// [D tavola v84 Planner:870] twelve rows, then "Mostra tutti"
export const RIGHE_DELLA_LISTA = 12

// Title key of each Planner list: best tonight, projects, shots.
const TITOLI: Record<QualeLista, Chiave> = {
  best: "planner.list.best",
  projects: "planner.list.projects",
  shots: "planner.list.shots",
}

// "1 production" or "N productions", in the user's language.
function produzioni(n: number): string {
  return n === 1 ? t("unit.productions.one") : t("unit.productions", { n: numero(n) })
}

/** What a row says on its right and under its name, by list (tavola v84 Planner 863-868). */
function riga(quale: QualeLista, r: ListRow) {
  if (quale === "shots") {
    const s = r.shot
    return {
      v: s ? oreOSenzaDurata(s.integration_s, s.untimed) : t("state.untimed"),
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
    <div className="al-plan__colonna-60">
      <div className="al-plan__riga-80">
        <div className="al-plan__colonna-61">
          <span className="al-plan__testo-101">{t(TITOLI[quale])}</span>
          <span className="al-plan__testo-102">{sotto}</span>
        </div>
        <span className="al-plan__colonna-62">
          <b className="al-plan__testo-103">{numero(totale)}</b>
          <span className="al-plan__testo-104">{unita}</span>
        </span>
      </div>
      {criteri}
      <div className="al-plan__colonna-63">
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
              className="al-plan__griglia-16"
              style={{ background: corrente ? "var(--carta-2)" : "transparent" }}
            >
              <b aria-hidden="true" className="al-plan__tondo-24">
                {numero(i + 1)}
              </b>
              <span className="al-plan__colonna-64">
                <span className="al-plan__riga-82">
                  <b className="al-plan__testo-107">{r.name}</b>
                  {r.common_name && <span className="al-plan__testo-108">{r.common_name}</span>}
                </span>
                {p && (
                  <span className="al-plan__riga-83">
                    <span className="al-plan__tondo-25">
                      <i
                        className="al-plan__testo-109"
                        style={{ width: `min(100%, ${p.done_pct ?? 0}%)` }}
                      />
                    </span>
                    <span className="al-plan__testo-110">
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
                {d.info && <span className="al-plan__testo-111">{d.info}</span>}
              </span>
              <span className="al-plan__colonna-65">
                <b className="al-plan__testo-112">{d.v}</b>
                <span className="al-plan__testo-113">{d.vSub}</span>
              </span>
            </button>
          )
        })}
      </div>
      {lista && righe.length === 0 && quale === "best" && (
        <span className="al-plan__testo-115">{t("planner.list.empty")}</span>
      )}
      {totale > RIGHE_DELLA_LISTA && (
        <button
          type="button"
          className="al-bottone al-bottone--tenue al-bottone--piccolo al-plan__blocco-41"
          onClick={onTutti}
        >
          {tutti
            ? t("planner.list.first", { n: numero(RIGHE_DELLA_LISTA) })
            : t("planner.list.all", { n: numero(totale) })}
        </button>
      )}
    </div>
  )
}
