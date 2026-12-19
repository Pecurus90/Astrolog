import type { CSSProperties } from "react"

import { numero, t } from "../i18n"
import { gesto } from "./gesto"
import { type OpzioneScelta, PillolaScelta } from "./PillolaScelta"
import { type Formato, Tema } from "./Tema"

/** A group of criteria: its name and its options, as PillolaScelta takes them. */
export interface GruppoFiltri {
  l: string
  opz: OpzioneScelta[]
}

/**
 * The criteria (board v139 `Filtri`) in three parts: `bottone` opens them, `togli` clears them,
 * `corpo` holds search field, groups and, on the phone, the foot that shows the result. Which
 * options combine is the page's, not this.
 */
export function Filtri({
  parte = "corpo",
  gruppi = [],
  colonne = 1,
  campo,
  q = "",
  onCerca,
  attivi = 0,
  aperto = false,
  freccia = true,
  onApri,
  onTogli,
  mostra,
  onMostra,
  formato = "desktop",
}: {
  parte?: "corpo" | "bottone" | "togli"
  gruppi?: GruppoFiltri[]
  /** Columns of the groups on desktop; the phone has one. */
  colonne?: number
  /** Placeholder of the search field; without it there is no field. */
  campo?: string
  q?: string
  onCerca?: (q: string) => void
  /** How many criteria are on, as the page counts them. */
  attivi?: number
  aperto?: boolean
  freccia?: boolean
  onApri?: () => void
  onTogli?: () => void
  /** Phone only: the words of the button that closes and shows the result. */
  mostra?: string
  onMostra?: () => void
  formato?: Formato
}) {
  const telefono = formato === "telefono"
  const acceso = attivi > 0

  if (parte === "bottone")
    return (
      <Tema foglio="nuovo">
        <a
          className="al-bottone al-bottone--tenue"
          href="#"
          onClick={gesto(onApri)}
          aria-expanded={aperto ? "true" : "false"}
          data-acceso={acceso ? "true" : "false"}
        >
          {t("ui.filters.criteria")}
          {acceso && <span className="al-scelta__conto">{numero(attivi)}</span>}
          {freccia && (
            <span className="al-testo al-testo--nota" aria-hidden="true">
              {aperto ? "\u25B4" : "\u25BE"}
            </span>
          )}
        </a>
      </Tema>
    )
  if (parte === "togli")
    return acceso ? (
      <Tema foglio="nuovo">
        <a className="al-bottone al-bottone--testo" href="#" onClick={gesto(onTogli)}>
          {t("ui.filters.clear")}
        </a>
      </Tema>
    ) : null
  return (
    <Tema foglio="nuovo">
      <div className="al-colonna al-spazio-4">
        {campo && (
          <label className="al-colonna al-spazio-2">
            <span className="al-testo al-testo--piccolo al-testo--tenue">
              {t("ui.filters.object")}
            </span>
            <input
              value={q}
              onChange={(e) => onCerca?.(e.target.value)}
              placeholder={campo}
              className="al-campo"
            />
          </label>
        )}
        <div
          className="al-c-filtri__gruppi"
          style={{ "--filtri-colonne": telefono ? 1 : colonne } as CSSProperties}
        >
          {gruppi.map((g) => (
            <div
              key={g.l}
              className="al-colonna al-spazio-3 al-riducibile al-separato"
              role="group"
              aria-label={g.l}
            >
              <span className="al-testo al-testo--piccolo al-testo--tenue">{g.l}</span>
              <PillolaScelta opzioni={g.opz} etichetta={g.l} formato={formato} />
            </div>
          ))}
        </div>
        {telefono && mostra && (
          <div className="al-colonna al-spazio-3 al-separato">
            <a
              href="#"
              onClick={gesto(onMostra)}
              className="al-bottone al-bottone--pieno al-bottone--blocco"
            >
              {mostra}
            </a>
            {acceso && (
              <a
                href="#"
                onClick={gesto(onTogli)}
                className="al-bottone al-bottone--testo al-bottone--blocco al-bottone--a-sinistra"
              >
                {t("ui.filters.clear")}
              </a>
            )}
          </div>
        )}
      </div>
    </Tema>
  )
}
