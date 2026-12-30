import { type Corpo, type StagioneDelPianeta, useStagioniDelPianeta } from "./api/solare"
import { Carta } from "./componenti/Carta"
import { RigaElenco } from "./componenti/RigaElenco"
import { giornoIso, giornoMeseAnno, gradi, numero, t } from "./i18n"
import { angolo } from "./PlannerSolareDati"
import type { PianoSolare } from "./PlannerSolareStato"

/** On which side of the Sun and how lit; an opposition is always the whole night, full. */
const infoDellaStagione = (s: StagioneDelPianeta): string | undefined =>
  s.kind === "opposition"
    ? undefined
    : t(s.elongation_deg > 0 ? "solar.season.evening" : "solar.season.morning", {
        g: gradi(Math.abs(s.elongation_deg)),
        p: numero(Math.round(s.lit_pct)),
      })

/** How high it gets, and whether that is low. */
function altezzaDellaStagione(s: StagioneDelPianeta): string {
  if (s.top_altitude_deg < 0) return t("solar.days.never")
  return t(s.usable ? "solar.season.top" : "events.sub.low", { alt: gradi(s.top_altitude_deg) })
}

/**
 * **Le prossime opposizioni** (sistema-solare.md, "Le opposizioni in fila"), or greatest
 * elongations: one under the other, how wide the planet is and how high it gets from the site; a
 * click goes to when it is highest.
 */
export function CartaDelleStagioni({ corpo, piano }: { corpo: Corpo; piano: PianoSolare }) {
  const { data: dati } = useStagioniDelPianeta(corpo)
  const prima = dati?.seasons[0]
  if (!dati || !prima) return null
  const titolo = t(`solar.season.${prima.kind}`)
  return (
    <Carta etichetta={titolo} padding="s-5" gap="s-3">
      <div className="al-comune__colonna-21">
        <b className="al-testo al-testo--testo al-testo--forte">{titolo}</b>
        <span className="al-testo al-testo--nota al-testo--tenue">
          {t("solar.season.how", { min: gradi(dati.min_altitude_deg) })}
        </span>
      </div>
      <div className="al-colonna al-spazio-1">
        {dati.seasons.map((s) => (
          <RigaElenco
            key={s.at}
            titolo={giornoMeseAnno(giornoIso(s.at))}
            info={infoDellaStagione(s)}
            valore={angolo(s.diameter_arcsec)}
            sotto={altezzaDellaStagione(s)}
            attiva={piano.at === s.top_at}
            onScegli={() => piano.setAt(s.top_at)}
          />
        ))}
      </div>
    </Carta>
  )
}
