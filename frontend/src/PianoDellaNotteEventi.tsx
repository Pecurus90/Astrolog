import { useEventi } from "./api/eventi"
import type { PianoPagina } from "./api/pianoDellaNotte"
import { tramontoEAlba } from "./CieloFasce"
import { Carta } from "./componenti/Carta"
import { RigaElenco } from "./componenti/RigaElenco"
import { t } from "./i18n"
import {
  eventiFra,
  orbiteMancanti,
  oraDellEvento,
  sottoDellEvento,
  titoloDellEvento,
} from "./PlannerEventiDati"

/**
 * **Eventi di stanotte** (board v100 80-87): what happens in the plan's sky between its sunset and
 * its sunrise, from the Planner's events. Only to know: never a block, never in the plugin's plan
 * (Marco 7/12). The events are written for the home site: another site's plan has no card.
 */
export function PianoDellaNotteEventi({ piano }: { piano: PianoPagina }) {
  const dati = useEventi().data
  if (dati?.state !== "ready" || dati.site !== piano.site || !piano.axis) return null
  // the axis has margins into the day: only without a sunset or a sunrise its edge stands in
  const { tramonto, alba } = tramontoEAlba(piano.sky_bands)
  const eventi = eventiFra(dati.events, tramonto ?? piano.axis.start, alba ?? piano.axis.end)
  // without orbits an empty list does not say that nothing passes
  const manca = orbiteMancanti(dati)
  return (
    <Carta formato="desktop" padding="s-6 s-5" gap="s-4" etichetta={t("plan.events")}>
      <div className="al-comune__colonna-21">
        <span className="al-testo al-testo--grande al-testo--forte">{t("plan.events")}</span>
        <span className="al-testo al-testo--nota al-testo--tenue">{t("plan.events.how")}</span>
      </div>
      {eventi.map((e) => (
        <RigaElenco
          key={e.id}
          a={`/planner?evento=${encodeURIComponent(e.id)}`}
          icona="orologio"
          titolo={titoloDellEvento(e)}
          info={sottoDellEvento(e)}
          valore={oraDellEvento(e)}
        />
      ))}
      {manca && (
        <span className="al-testo al-testo--piccolo al-testo--tenue" role="status">
          {t(manca)}
        </span>
      )}
      {eventi.length === 0 && (
        <span className="al-piano__blocco-12 al-testo al-testo--testo al-testo--tenue">
          {t("plan.events.none")}
        </span>
      )}
    </Carta>
  )
}
