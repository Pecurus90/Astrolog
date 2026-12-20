import { useNavigate } from "react-router"

import { CalendarioDelProgetto } from "./componenti/CalendarioDelProgetto"
import { Carta } from "./componenti/Carta"
import { gesto } from "./componenti/gesto"
import { useNottiDelProgetto } from "./ProgettiAzioni"
import {
  RIPRESA_DELLA_NOTTE,
  type Scheda,
  sottoDelCalendario,
  vociDelleNotti,
} from "./ProgettiDati"
import { giornoEMese, oreOSenzaDurata, t } from "./i18n"

// [T] Progetti.dc.html `RIP` (261): the shooting's swatch on the sheet
const RIP: Record<string, string> = { broadband: "l", mixed: "m", narrowband: "s" }

/** "Le notti" (`notti`, 256-260, `cal`, 268-271): the rows, then the calendar of the nights. */
export function ProgettiNotti({ s, senzaCasa }: { s: Scheda; senzaCasa: boolean }) {
  const vai = useNavigate()
  const c = useNottiDelProgetto(s)
  const scelta = c.scelta
  return (
    <Carta
      formato="desktop"
      ritardo={120}
      padding="var(--s-6) var(--s-7)"
      gap="0"
      etichetta={t("projects.nights")}
    >
      <span className="al-prog__testo-29 al-testo al-testo--grande al-testo--forte">
        {t("projects.nights")}
      </span>
      {vociDelleNotti(s, c.meseBuono, senzaCasa).map((r) => (
        <div key={r.l} className="al-prog__colonna-17 al-separato al-separato--riga">
          <span className="al-testo al-testo--piccolo al-testo--tenue">{r.l}</span>
          <b className="al-testo al-testo--medio al-testo--forte">{r.v}</b>
          {r.s && <span className="al-testo al-testo--nota al-testo--tenue">{r.s}</span>}
        </div>
      ))}
      {c.qui !== null && (
        <div className="al-comune__colonna-27 al-separato">
          <span className="al-testo al-testo--piccolo al-testo--tenue">
            {sottoDelCalendario(s, c.mesi.length)}
          </span>
          <CalendarioDelProgetto
            anno={c.anno}
            mese={c.mese}
            giorni={c.giorni}
            legenda={t("projects.calendar.legend")}
            onPrima={c.prima}
            onDopo={c.dopo}
            primaNo={c.primaNo}
            dopoNo={c.dopoNo}
          />
          {scelta && (
            <div className="al-prog__griglia-2 al-entra al-interno">
              <b className="al-testo al-testo--testo al-testo--forte">
                {giornoEMese(scelta.night_date)}
              </b>
              <span className="al-testo al-testo--testo al-testo--di-fila">
                {oreOSenzaDurata(scelta.integration_s, scelta.untimed)}
              </span>
              {scelta.shooting && (
                <span className="al-riga al-spazio-2 al-testo al-testo--nota al-testo--tenue">
                  <span
                    className="al-prog__pillola-3"
                    aria-hidden="true"
                    data-rip={RIP[scelta.shooting]}
                  />
                  {t(RIPRESA_DELLA_NOTTE[scelta.shooting] ?? "band.broad")}
                </span>
              )}
              <a
                className="al-prog__riga-25 al-testo al-testo--piccolo al-testo--forte al-prog__blocco-6"
                href={`/notti?notte=${scelta.night_id}`}
                onClick={gesto(() => void vai(`/notti?notte=${scelta.night_id}`))}
              >
                {t("projects.openNight")}
              </a>
            </div>
          )}
        </div>
      )}
    </Carta>
  )
}
