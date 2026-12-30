import { useScartoDellOrologio } from "./api/eventi"
import { Pillola } from "./componenti/Pillola"
import { decimali, t } from "./i18n"
import { type Giudizio, buona, incerta } from "./PlannerEventiTesti"

// [T] from here the clock is off by as much as a transit lasts
const FUORI_S = 1

/** What to say of this computer's clock: how far, which way, whether to set it. */
export function giudizioDellOrologio(scarto_s: number): Giudizio {
  const s = decimali(Math.abs(scarto_s), 1)
  // rounded as it is written: never "0,0 s late"
  if (Math.round(scarto_s * 10) === 0) return buona(t("events.clock.right"))
  // what the clock lacks: over zero it is late
  const detto = t(scarto_s > 0 ? "events.clock.late" : "events.clock.early", { s })
  return Math.abs(scarto_s) < FUORI_S ? buona(detto) : incerta(t("events.clock.set", { detto }))
}

/** **The computer's clock** (tavola v139 PlannerEventi2, "Orologio del computer"): checked against a
 *  public time server when asked; the hours of a transit hold only with a clock that is right. */
export function OrologioDelComputer() {
  const chiede = useScartoDellOrologio()
  const g = chiede.data === undefined ? null : giudizioDellOrologio(chiede.data.scarto_s)
  return (
    <span className="al-riga al-riga--estesa al-tra al-a-capo al-spazio-3 al-testo al-testo--piccolo">
      <span className="al-testo--tenue">{t("events.clock")}</span>
      <span className="al-riga al-spazio-2">
        {g && <Pillola {...g} dimensione="piccola" acapo />}
        {chiede.isError && (
          <Pillola esito="incerta" testo={t("events.clock.failed")} dimensione="piccola" acapo />
        )}
        <button
          type="button"
          className="al-bottone al-bottone--contorno"
          disabled={chiede.isPending}
          onClick={() => chiede.mutate()}
        >
          {t("events.clock.check")}
        </button>
      </span>
    </span>
  )
}
