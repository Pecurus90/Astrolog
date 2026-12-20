import type { CSSProperties } from "react"

import { numero, t } from "../i18n"
import { gesto } from "./gesto"
import { type FormaScelta, type OpzioneScelta, PillolaScelta } from "./PillolaScelta"
import { type Formato, Tema } from "./Tema"

/** A number to write in a group (v115 `campi`): its name, value, placeholder, change. */
interface CampoFiltri {
  l: string
  v: string
  ph: string
  on: (v: string) => void
}

/** A drop-down in a group (v115 `tendina`): its name, value, options and change. */
interface TendinaFiltri {
  l: string
  v: string
  opz: { v: string; l: string }[]
  on: (v: string) => void
}

/**
 * A group of criteria: its name and its options, as PillolaScelta takes them. v115: also the
 * form, role and size of the choice, a line under it, numbers to write and a drop-down.
 */
export interface GruppoFiltri {
  l: string
  opz?: OpzioneScelta[]
  forma?: FormaScelta
  ruolo?: "radio"
  misura?: "normale" | "piccola"
  nota?: string
  campi?: CampoFiltri[]
  tendina?: TendinaFiltri
}

// One group: its name, the choice, the numbers, the drop-down, the line under it.
function Gruppo({ g, formato }: { g: GruppoFiltri; formato: Formato }) {
  return (
    <div className="al-colonna al-spazio-3 al-riducibile al-separato" role="group" aria-label={g.l}>
      <span className="al-testo al-testo--piccolo al-testo--tenue">{g.l}</span>
      {g.opz && (
        <PillolaScelta
          opzioni={g.opz}
          etichetta={g.l}
          formato={formato}
          {...(g.forma && { forma: g.forma })}
          {...(g.ruolo && { ruolo: g.ruolo })}
          {...(g.misura && { misura: g.misura })}
        />
      )}
      {g.campi && (
        <span className="al-c-filtri__campi">
          {g.campi.map((c) => (
            <label key={c.l} className="al-colonna al-spazio-2 al-riducibile">
              <span className="al-testo al-testo--nota al-testo--tenue">{c.l}</span>
              <input
                value={c.v}
                onChange={(e) => c.on(e.target.value)}
                placeholder={c.ph}
                inputMode="decimal"
                className="al-campo"
              />
            </label>
          ))}
        </span>
      )}
      {g.tendina && (
        <label className="al-colonna al-spazio-2 al-riducibile">
          <span className="al-testo al-testo--nota al-testo--tenue">{g.tendina.l}</span>
          <select
            value={g.tendina.v}
            onChange={(e) => g.tendina?.on(e.target.value)}
            className="al-tendina"
          >
            {g.tendina.opz.map((o) => (
              <option key={o.v} value={o.v}>
                {o.l}
              </option>
            ))}
          </select>
        </label>
      )}
      {g.nota && <span className="al-testo al-testo--nota al-testo--tenue">{g.nota}</span>}
    </div>
  )
}

/**
 * The criteria (board v139 `Filtri`) in three parts: `bottone` opens them, `togli` clears them,
 * `corpo` holds search field, groups and the foot that shows the result. Which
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
  etichetta,
  onApri,
  onTogli,
  piede,
  conto,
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
  /** The button's word, when not "Criteri" (v139 `etichetta`). */
  etichetta?: string
  onApri?: () => void
  onTogli?: () => void
  /** The foot with the count, the show button and "Togli i criteri"; the phone's by default. */
  piede?: boolean
  conto?: string
  /** The words of the button that closes and shows the result. */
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
          {etichetta ?? t("ui.filters.criteria")}
          {acceso && <span className="al-scelta__conto">{numero(attivi)}</span>}
          {freccia && (
            <span className="al-testo al-testo--nota" aria-hidden="true">
              {aperto ? "\u25b4" : "\u25be"}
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
  const conPiede = piede ?? (telefono && !!mostra)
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
            <Gruppo key={g.l} g={g} formato={formato} />
          ))}
        </div>
        {conPiede && (
          <div className="al-colonna al-spazio-3 al-separato">
            {conto && <span className="al-testo al-testo--piccolo al-testo--tenue">{conto}</span>}
            {mostra && (
              <a
                href="#"
                onClick={gesto(onMostra)}
                className="al-bottone al-bottone--pieno al-bottone--blocco"
              >
                {mostra}
              </a>
            )}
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
