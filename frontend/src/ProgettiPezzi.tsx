import { useNavigate } from "react-router"

import { Avviso, type TipoAvviso } from "./componenti/Avviso"
import { gesto } from "./componenti/gesto"
import type { Formato } from "./componenti/Tema"
import { t, maiuscola } from "./i18n"

// [T] Progetti.dc.html `L` (302): the desktop card's padding
export const PAD = "var(--s-6) var(--s-7)"

/** The plan cannot be read (projects or the Planner's list): it says so, and Riprova reads again. */
export function ErroreDeiProgetti({
  formato,
  tipo = "pagina",
  onRiprova,
}: {
  formato: Formato
  tipo?: TipoAvviso
  onRiprova: () => void
}) {
  return (
    <Avviso
      tipo={tipo}
      formato={formato}
      segno="!"
      titolo={t("state.unreachable")}
      testo={t("planner.failed.why")}
      azione={t("action.retry")}
      onAzione={onRiprova}
    />
  )
}

/** No home site: the projects' nights cannot be counted, the way to add one. */
export function ProgettiSenzaSito({ formato }: { formato: Formato }) {
  const vai = useNavigate()
  return (
    <Avviso
      tipo="riga"
      formato={formato}
      segno="!"
      titolo={maiuscola(t("state.noSite.word"))}
      testo={t("projects.noSite.why")}
      azione={t("action.addSite")}
      onAzione={() => void vai("/impostazioni/siti")}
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

/** Elimina asks first (board 54), saying what goes; not done, it says so and Riprova. */
export function ChiediDiEliminare({
  cosa,
  fallita,
  spento,
  onElimina,
  onAnnulla,
}: {
  cosa: string
  fallita: boolean
  spento: boolean
  onElimina: () => void
  onAnnulla: () => void
}) {
  return (
    <div
      className="al-prog__riga-13 al-entra al-interno"
      role="alertdialog"
      aria-label={t("projects.delete.aria")}
    >
      <span className="al-prog__tondo-6 al-peso-700 al-prog__tondo-6--elimina" aria-hidden="true">
        {"\u2715"}
      </span>
      <b className="al-prog__blocco-10 al-testo al-testo--forte al-prog__blocco-10--elimina">
        {cosa}
      </b>
      {fallita && <Avviso tipo="riga" segno="!" titolo={t("projects.delete.failed")} />}
      <BottoniSiNo
        pericolo
        salvaL={fallita ? t("action.retry") : t("action.delete")}
        spento={spento}
        onSalva={onElimina}
        onAnnulla={onAnnulla}
      />
    </div>
  )
}

/** The yes and the Annulla of Modifica (board 61) and of Elimina (board 54). */
export function BottoniSiNo({
  telefono = false,
  pericolo = false,
  salvaL,
  spento,
  onSalva,
  onAnnulla,
}: {
  /** The phone's row (v76) instead of the board's. */
  telefono?: boolean
  /** Elimina's yes: the danger button. */
  pericolo?: boolean
  salvaL: string
  spento: boolean
  onSalva: () => void
  onAnnulla: () => void
}) {
  return (
    <span className={telefono ? "al-riga al-spazio-3" : "al-riga al-riga--estesa al-spazio-3"}>
      <a
        href="#"
        onClick={gesto(onSalva)}
        aria-disabled={spento ? "true" : undefined}
        className={
          pericolo
            ? "al-bottone al-bottone--pericolo"
            : "al-bottone al-bottone--pieno al-bottone--blocco al-bottone--a-sinistra"
        }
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
