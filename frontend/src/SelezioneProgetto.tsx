/**
 * La Selezione da **un progetto in corso** (tavola v139, carta "La scelta", `DD` e `PC`): la tendina
 * dei progetti in corso con la ricerca, e l'anello delle ore tenute sull'obiettivo, filtro per
 * filtro. Conti dell'API (`selection/project.py`): qui si scrivono le parole.
 */
import { type KeyboardEvent, useRef, useState } from "react"

import { Avanzamento } from "./componenti/Avanzamento"
import { gesto } from "./componenti/gesto"
import { RigaElenco } from "./componenti/RigaElenco"
import type { Formato } from "./componenti/Tema"
import { numero, oreEMinuti, t, maiuscola } from "./i18n"
import { tintaDi } from "./MisureDati"
import { anelloDi, parte } from "./ProgettiDati"
import type { ProgettoInCorso, ProgettoScelto } from "./SelezioneDati"

/** A project's name as the board writes it (`P0.n`): the user's, else object and common name. */
export const nomeDelProgetto = (p: ProgettoInCorso | ProgettoScelto): string =>
  p.name ?? [p.object_name, p.common_name].filter(Boolean).join(" \u00b7 ")

// the board's search: no case, no blanks
const piano = (s: string): string => s.toLowerCase().replace(/\s+/g, "")

// the line under a project of the dropdown: goal per filter, then its frames (board `vociDD`)
const sotto = (p: ProgettoInCorso): string => {
  const ob = p.goals
    .map((g) => `${g.filter_name ?? t("ui.word.noFilter")} ${oreEMinuti(g.goal_s)}`)
    .join(" \u00b7 ")
  const fr = t("unit.frames", { n: numero(p.frames) })
  return ob ? t("selection.project.goals", { ob, fr }) : fr
}

/** The dropdown of the projects in progress, with its search (board `DD`). */
export function TendinaProgetti({
  progetti,
  scelto,
  nome,
  onScegli,
}: {
  progetti: ProgettoInCorso[]
  scelto: number
  /** The name of the project shown: one in waiting or stalled, opened by link, is not listed. */
  nome: string
  onScegli: (id: number) => void
}) {
  const [aperta, setAperta] = useState(false)
  const [q, setQ] = useState("")
  const campo = useRef<HTMLInputElement>(null)
  const voci = progetti.filter((p) => !piano(q) || piano(nomeDelProgetto(p)).includes(piano(q)))
  const chiudi = () => {
    setAperta(false)
    setQ("")
  }
  const scegli = (id: number) => {
    onScegli(id)
    chiudi()
  }
  const tasti = (e: KeyboardEvent) => {
    if (e.key === "Escape") chiudi()
    else if (e.key === "Enter" && voci[0]) scegli(voci[0].id)
  }
  return (
    <div className="al-sel__colonna-5">
      <span className="al-testo al-testo--piccolo al-testo--tenue">
        {maiuscola(t("ui.word.project"))}
      </span>
      <a
        href="#"
        onClick={gesto(() => {
          setQ("")
          setAperta(!aperta)
          if (!aperta) setTimeout(() => campo.current?.focus(), 0)
        })}
        aria-haspopup="listbox"
        aria-expanded={aperta ? "true" : "false"}
        className="al-tendina al-sel__riga-2"
      >
        <span className="al-sel__blocco-2 al-puntini">{nome}</span>
        <span className="al-testo al-testo--tenue" aria-hidden="true">
          {"\u25be"}
        </span>
      </a>
      {aperta && (
        <>
          <div className="al-sel__strato-1" onClick={chiudi} />
          <div className="al-sel__strato-2 al-fondo--carta al-angolo-4">
            <input
              ref={campo}
              value={q}
              onChange={(e) => setQ(e.target.value)}
              onKeyDown={tasti}
              role="combobox"
              aria-expanded="true"
              aria-controls="sel-lista"
              aria-autocomplete="list"
              aria-label={t("projects.search")}
              placeholder={t("projects.search")}
              className="al-campo al-campo--piena"
            />
            <span className="al-sel__blocco-3 al-testo al-testo--nota al-testo--forte al-testo--tenue">
              {t("ui.projectsInProgress")}
            </span>
            <div
              className="al-sel__colonna-6"
              id="sel-lista"
              role="listbox"
              aria-label={t("ui.projectsInProgress")}
            >
              {voci.map((p) => (
                <RigaElenco
                  key={p.id}
                  ruolo="option"
                  attiva={p.id === scelto}
                  titolo={nomeDelProgetto(p)}
                  nome={p.rig_title}
                  info={sotto(p)}
                  onScegli={() => scegli(p.id)}
                />
              ))}
              {!voci.length && (
                <span className="al-sel__blocco-4 al-testo al-testo--testo al-testo--tenue">
                  {t("selection.project.none", { q: q.trim() })}
                </span>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  )
}

// the line under the bars: the frames to discard left out, and the hours with every frame
const nota = (p: ProgettoScelto): string =>
  p.not_kept
    ? t(p.not_kept === 1 ? "selection.project.without.one" : "selection.project.without.many", {
        n: numero(p.not_kept),
        ore: oreEMinuti(p.total_s),
      })
    : ""

/** The ring of the kept hours over the goal, a bar per filter with a goal (board `PC`). */
export function AnelloDelProgetto({ p, formato }: { p: ProgettoScelto; formato: Formato }) {
  const fatte = oreEMinuti(p.kept_s)
  const ob = p.goal_s === null ? "" : oreEMinuti(p.goal_s)
  return (
    <div className="al-sel__centro-2">
      <Avanzamento
        percento={parte(p.done_pct)}
        testo={anelloDi(p)}
        sotto={t("projects.ring.of")}
        fatte={fatte}
        obiettivo={ob ? t("projects.row.of", { ore: ob }) : ""}
        aria={
          p.goal_s === null
            ? t("projects.ring.aria.noGoal", { fatte })
            : t("projects.ring.aria", { fatte, ob, pct: numero(p.done_pct ?? 0) })
        }
        titolo={t("perfilter.title")}
        filtri={p.filters.map((f) => ({
          l: f.filter_name ?? t("ui.word.noFilter"),
          c: tintaDi(f.passband ?? undefined).fondo,
          w: `${parte(f.done_pct)}%`,
          fatte: oreEMinuti(f.kept_s),
          ob: ` ${t("projects.row.of", { ore: oreEMinuti(f.goal_s) })}`,
        }))}
        nota={nota(p)}
        formato={formato}
      />
    </div>
  )
}
