import type { CSSProperties, ReactNode } from "react"
import { Link } from "react-router"

import type { Salva } from "./PlannerInquadraSalva"

/** The phone's toast with Annulla or Riprova (tavola v84 457), on the v76 rules until step 48;
 *  `alto` lifts it above the folded ruler. */
export function AvvisoDelSalva({ s, alto }: { s: Salva; alto: boolean }): ReactNode {
  const a = s.avviso
  if (!a) return null
  return (
    <div
      aria-live="polite"
      data-toast=""
      data-alto={alto}
      className="al-plan__salvato app-toast-tel"
    >
      <span className="al-plan__testo-72">{a.testo}</span>
      <button
        type="button"
        className="al-bottone al-bottone--testo al-bottone--piccolo al-plan__testo-4"
        onClick={a.on}
      >
        {a.az}
      </button>
    </div>
  )
}

/** The phone's running project bar, linked to Progetti (tavola v84 394). */
export function BarraInCorso({ inCorso }: { inCorso: { pct: number; l: string; id: number } }) {
  return (
    <Link to={`/progetti?p=${inCorso.id}`} className="al-plan__salva-riga app-in-corso-tel">
      <span aria-hidden="true" className="al-plan__testo-68">
        <i
          className="al-plan__testo-69"
          style={{ "--plan-width": `${inCorso.pct}%` } as CSSProperties}
        />
      </span>
      <span className="al-plan__testo-70">
        {inCorso.l}
        {" \u{2197}"}
      </span>
    </Link>
  )
}
