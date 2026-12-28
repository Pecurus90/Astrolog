import { memo, type ReactNode, useCallback, useRef } from "react"

import type { ListRow, PlannerList } from "./api/planner"
import type { components } from "./api/schema"
import { Icona } from "./componenti/Icona"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { RigaElenco } from "./componenti/RigaElenco"
import type { Formato } from "./componenti/Tema"
import { PillolaDiAdesso } from "./CupolaComandi"
import type { Giudizio } from "./cupola/conti"
import { type Chiave, gradi, numero, oraDelSito, oreEMinuti, oreOSenzaDurata, t } from "./i18n"

// Which Planner list: the best tonight, the projects, or the objects already shot.
export type QualeLista = components["schemas"]["ListName"]

// [D tavola v84 Planner:870] twelve rows, then "Mostra tutti"
export const RIGHE_DELLA_LISTA = 12

// Planner list shortcuts: best tonight, projects in progress, objects already shot
export const LISTE: readonly QualeLista[] = ["best", "projects", "shots"]

// Title key of each Planner list: best tonight, projects, shots.
const TITOLI: Record<QualeLista, Chiave> = {
  best: "planner.list.best",
  projects: "ui.projectsInProgress",
  shots: "planner.list.shots",
}

/** The title of a Planner list, in the user's language. */
export const titoloDellaLista = (quale: QualeLista) => t(TITOLI[quale])

// "N frames - M productions" of my shots, in the user's language: list row and object card.
export function frameEProduzioni(frames: number, prod: number): string {
  return t("planner.list.frames", {
    n: numero(frames),
    prod: prod === 1 ? t("unit.productions.one") : t("unit.productions", { n: numero(prod) }),
  })
}

/** What a row says on its right and under its name, by list (tavola v84 Planner 863-868). */
function riga(quale: QualeLista, r: ListRow) {
  if (quale === "shots") {
    const s = r.shot
    return {
      v: s ? oreOSenzaDurata(s.integration_s, s.untimed) : t("state.untimed"),
      vSub: t("planner.list.exposure"),
      info: s ? frameEProduzioni(s.frames, s.productions) : "",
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

// A project row's bar: done hours on the goal and the rig (tavola v139 CieloLista `avanzamento`).
function avanzamento(r: ListRow) {
  const p = r.project
  if (!p) return undefined
  const l =
    p.goal_s === null
      ? t("planner.list.project.noGoal", { fatte: oreEMinuti(p.done_s), setup: p.rig_title ?? "" })
      : t("planner.list.project", {
          fatte: oreEMinuti(p.done_s),
          obiettivo: oreEMinuti(p.goal_s),
          setup: p.rig_title ?? "",
        })
  return { parte: `min(100%, ${p.done_pct ?? 0}%)`, l }
}

// [T] Planner Cielo senza carta 27: six waiting rows under the line
const SEGNAPOSTO = [0, 1, 2, 3, 4, 5]

/** No list yet (the board's "lista in preparazione"): loading with its rows, or the failure. */
function Attesa({ errore }: { errore: boolean }) {
  return (
    <div className="al-colonna al-spazio-3" role="status">
      <span className="al-riga al-spazio-3 al-testo al-testo--testo al-testo--tenue">
        {!errore && <span className="al-in-corso" aria-hidden="true" />}
        {t(errore ? "state.unreachable" : "state.loading")}
      </span>
      {!errore &&
        SEGNAPOSTO.map((i) => (
          <span key={i} className="al-plan__testo-140 al-interno" aria-hidden="true" />
        ))}
    </div>
  )
}

/** A row of the list. The night runs over thousands of them: only the ones that change are drawn. */
const Riga = memo(function Riga({
  r,
  posto,
  quale,
  attiva,
  giudizio,
  onScegli,
}: {
  r: ListRow
  posto: number
  quale: QualeLista
  attiva: boolean
  giudizio: Giudizio | undefined
  onScegli: (key: string) => void
}) {
  const d = riga(quale, r)
  return (
    <RigaElenco
      numero={numero(posto)}
      titolo={r.name}
      nome={r.common_name}
      info={d.info || undefined}
      avanzamento={avanzamento(r)}
      valore={d.v}
      sotto={d.vSub}
      pillola={giudizio && <PillolaDiAdesso giudizio={giudizio} />}
      attiva={attiva}
      onScegli={() => onScegli(r.key)}
    />
  )
})

/**
 * **CieloLista** (tavola v139 componenti/CieloLista): one of the three lists, rows as the backend
 * sends them in its order. The number in the circle is the row's place, the same on the dome.
 */
export function CieloLista({
  quale,
  lista,
  sotto,
  onQuale,
  criteri,
  critOn,
  onCriteri,
  critInline,
  tutti,
  onTutti,
  onRiduci,
  scelto,
  onScegli,
  formato,
  errore = false,
  giudizio,
}: {
  /** How a row stands at the hour the dome shows; absent: there is no dome. */
  giudizio?: ((r: ListRow) => Giudizio | undefined) | undefined
  quale: QualeLista
  /** Undefined while it loads or when the API failed: no count, the board's waiting line. */
  lista: PlannerList | undefined
  sotto: string
  onQuale: (k: QualeLista) => void
  /** The summary of the Criteri, only on Migliori di stanotte. */
  criteri: string | null
  critOn: boolean
  onCriteri: () => void
  /** The phone's Criteri, open inside the list. */
  critInline: ReactNode
  tutti: boolean
  onTutti: () => void
  onRiduci?: (() => void) | undefined
  scelto: string | null
  onScegli: (key: string) => void
  formato: Formato
  /** The list's request failed: the waiting line says so instead of loading. */
  errore?: boolean
}) {
  // always the same one: a row draws again only when it says something else
  const scegli = useRef(onScegli)
  scegli.current = onScegli
  const clic = useCallback((key: string) => scegli.current(key), [])
  // tonight not written yet: the board's waiting line, no count (Cielo senza carta 63-65)
  const pronta = lista?.state === "pending" ? undefined : lista
  const righe = pronta?.rows ?? []
  const totale = pronta?.total ?? 0
  const unita =
    quale === "best"
      ? t(totale === 1 ? "ui.word.object" : "ui.word.objects")
      : t(quale === "projects" ? "ui.word.inProgress" : "planner.list.unit.shots")
  return (
    <div className="al-colonna al-spazio-4 al-riducibile">
      <div className="al-riga al-riga--in-alto al-tra al-spazio-5">
        <div className="al-colonna al-spazio-2 al-riducibile">
          <span className="al-testo al-testo--titolo al-testo--forte">
            {titoloDellaLista(quale)}
          </span>
          <span className="al-testo al-testo--piccolo al-testo--tenue">{sotto}</span>
        </div>
        {pronta && (
          <span className="al-colonna al-colonna--a-destra al-spazio-1 al-fisso">
            <b className="al-testo al-testo--numero-enorme">{numero(totale)}</b>
            <span className="al-testo al-testo--nota al-testo--tenue">{unita}</span>
          </span>
        )}
        {onRiduci && (
          <button
            type="button"
            className="al-bottone al-bottone--tenue al-bottone--icona"
            onClick={onRiduci}
            aria-label={t("planner.list.reduce")}
          >
            {"\u25b4"}
          </button>
        )}
      </div>
      <PillolaScelta
        forma="segmentato"
        misura="piccola"
        scorre
        etichetta={t("planner.list.onMap")}
        formato={formato}
        opzioni={LISTE.map((k) => ({
          l: titoloDellaLista(k),
          sel: quale === k,
          on: () => onQuale(k),
        }))}
      />
      {criteri !== null && (
        <a
          href="#"
          role="button"
          className="al-tessera al-tessera--riga"
          onClick={(e) => {
            e.preventDefault()
            onCriteri()
          }}
          aria-expanded={critOn}
        >
          <Icona nome="filtri" />
          <span className="al-testo al-testo--piccolo al-flessibile">{criteri}</span>
          <span className="al-fisso al-testo al-testo--forte">
            {t(critInline ? "action.close" : "action.change")}
          </span>
        </a>
      )}
      {critInline && <div className="al-plan__blocco-40">{critInline}</div>}
      {!pronta && <Attesa errore={errore} />}
      <div className="al-colonna">
        {righe.map((r, i) => (
          <Riga
            key={r.key}
            r={r}
            posto={i + 1}
            quale={quale}
            attiva={scelto === r.key}
            giudizio={giudizio?.(r)}
            onScegli={clic}
          />
        ))}
      </div>
      {lista?.state === "ready" && righe.length === 0 && quale === "best" && (
        <span className="al-plan__testo-115 al-interno al-testo al-testo--piccolo">
          {t("planner.list.empty")}
        </span>
      )}
      {totale > RIGHE_DELLA_LISTA && (
        <button
          type="button"
          className="al-bottone al-bottone--tenue al-plan__blocco-41"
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
