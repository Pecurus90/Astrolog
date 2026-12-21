import type { PianoPagina } from "./api/pianoDellaNotte"
import { Carta } from "./componenti/Carta"
import { oraDelSito, oreEMinuti, t } from "./i18n"
import { rigaDeiTotali } from "./PianoDellaNotteDati"

/**
 * The totals (board v100, "Totali ed export" without the export, D12): the planned hours, the
 * night's line, how N.I.N.A. reads the plan, when the plugin asked and whether it changed since.
 */
export function PianoDellaNotteTotali({ piano }: { piano: PianoPagina }) {
  const tot = piano.totals
  return (
    <Carta formato="desktop" padding="s-6 s-6" gap="s-4" etichetta={t("plan.totals.label")}>
      <div className="al-piano__riga-47">
        <span className="al-colonna al-spazio-2 al-riducibile">
          <span className="al-riga al-riga--base al-spazio-3">
            <span className="al-testo al-testo--numero">
              {tot.planned_s ? oreEMinuti(tot.planned_s) : t("plan.totals.none")}
            </span>
            {tot.planned_s > 0 && (
              <span className="al-testo al-testo--testo al-testo--tenue">
                {t("plan.totals.plannedWord")}
              </span>
            )}
          </span>
          <span className="al-testo al-testo--testo">{rigaDeiTotali(tot)}</span>
        </span>
        <span className="al-piano__colonna-21">
          <span className="al-comune__testo-71 al-testo al-testo--nota al-testo--tenue">
            {t("plan.nina")}
          </span>
          {piano.requested_at && (
            <span className="al-piano__riga-52">
              {"\u2713 "}
              {t("plan.asked", { ora: oraDelSito(piano.requested_at) })}
            </span>
          )}
          {piano.changed_after_request && (
            <span className="al-piano__cambiato" aria-live="polite">
              <b aria-hidden="true">!</b> {t("plan.changed")}
            </span>
          )}
        </span>
      </div>
    </Carta>
  )
}
