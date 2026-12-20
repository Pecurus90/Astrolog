import { useNavigate } from "react-router"

import { Avviso } from "./componenti/Avviso"
import { gesto } from "./componenti/gesto"
import type { Formato } from "./componenti/Tema"
import { t } from "./i18n"

/** The page that cannot read the projects: it says so, and Riprova reads again. */
export function ErroreDeiProgetti({
  formato,
  onRiprova,
}: {
  formato: Formato
  onRiprova: () => void
}) {
  return (
    <Avviso
      tipo="pagina"
      formato={formato}
      segno="!"
      titolo={t("state.unreachable")}
      testo={t("planner.failed.why")}
      azione={t("action.retry")}
      onAzione={onRiprova}
    />
  )
}

/** No project yet: the way to make one, the Planner (board 23). */
export function ApriIlPlanner() {
  const vai = useNavigate()
  return (
    <a
      href="/planner"
      onClick={gesto(() => void vai("/planner"))}
      className="al-bottone al-bottone--pieno al-bottone--blocco al-bottone--a-sinistra"
    >
      {t("projects.empty.how")}
    </a>
  )
}

/** The yes and the Annulla of Modifica (board 61) and of Elimina (board 54). */
export function BottoniSiNo({
  classe,
  si = "al-bottone al-bottone--pieno al-bottone--blocco al-bottone--a-sinistra",
  salvaL,
  spento,
  onSalva,
  onAnnulla,
}: {
  classe: string
  /** The yes button's classes: full, or the danger one. */
  si?: string
  salvaL: string
  spento: boolean
  onSalva: () => void
  onAnnulla: () => void
}) {
  return (
    <span className={classe}>
      <a
        href="#"
        onClick={gesto(onSalva)}
        aria-disabled={spento ? "true" : undefined}
        className={si}
      >
        {salvaL}
      </a>
      <a
        href="#"
        onClick={gesto(onAnnulla)}
        className="al-bottone al-bottone--contorno al-bottone--blocco al-bottone--a-sinistra"
      >
        {t("action.cancel")}
      </a>
    </span>
  )
}
