import { useNavigate } from "react-router"

import { CalendarioDelProgettoTelefono } from "./componenti/CalendarioDelProgettoTelefono"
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

// [T] Progetti.dc.html `RIP` (261): the shooting's swatch, the same three as the Nights
const CAMPIONE: Record<string, { background: string; boxShadow: string }> = {
  broadband: { background: "color-mix(in srgb, var(--testo) 55%, transparent)", boxShadow: "none" },
  mixed: {
    background:
      "linear-gradient(90deg, color-mix(in srgb, var(--testo) 55%, transparent) 50%, transparent 50%)",
    boxShadow: "inset 0 0 0 1px color-mix(in srgb, var(--testo) 55%, transparent)",
  },
  narrowband: {
    background: "transparent",
    boxShadow: "inset 0 0 0 1px color-mix(in srgb, var(--testo) 55%, transparent)",
  },
}

/** "Le notti" on the phone (board v82 until step 48): the rows, then the calendar of the nights. */
export function ProgettiNottiTelefono({ s, senzaCasa }: { s: Scheda; senzaCasa: boolean }) {
  const vai = useNavigate()
  const c = useNottiDelProgetto(s)
  const righe = vociDelleNotti(s, c.meseBuono, senzaCasa)
  const scelta = c.scelta
  return (
    <Carta formato="telefono" padding="20px" gap={0} etichetta={t("projects.nights")}>
      <span className="al-prog__testo-29">{t("projects.nights")}</span>
      {righe.map((r) => (
        <div
          key={r.l}
          className="al-prog__colonna-17"
          style={{ borderTop: "1px solid var(--linea)" }}
        >
          <span className="al-prog__testo-16">{r.l}</span>
          <b className="al-prog__testo-30">{r.v}</b>
          {r.s && <span className="al-prog__testo-7">{r.s}</span>}
        </div>
      ))}
      {c.qui !== null && (
        <div className="al-prog__colonna-18">
          <span className="al-prog__testo-16">{sottoDelCalendario(s, c.mesi.length)}</span>
          <CalendarioDelProgettoTelefono
            anno={c.anno}
            mese={c.mese}
            giorni={c.giorni}
            legenda={t("projects.calendar.legend")}
            onPrima={c.prima}
            onDopo={c.dopo}
            primaNo={c.primaNo}
            dopoNo={c.dopoNo}
            formato="telefono"
          />
          {scelta && (
            <div className="al-prog__griglia-2">
              <b className="al-prog__testo-31">{giornoEMese(scelta.night_date)}</b>
              <span className="al-prog__testo-32">
                {oreOSenzaDurata(scelta.integration_s, scelta.untimed)}
              </span>
              {scelta.shooting && (
                <span className="al-prog__riga-24">
                  <span
                    className="al-prog__pillola-3"
                    aria-hidden="true"
                    style={CAMPIONE[scelta.shooting]}
                  />
                  {t(RIPRESA_DELLA_NOTTE[scelta.shooting] ?? "band.broad")}
                </span>
              )}
              <a
                className="al-prog__riga-25"
                href={`/notti?notte=${scelta.night_id}`}
                onClick={gesto(() => void vai(`/notti?notte=${scelta.night_id}`))}
                style={{ minHeight: "44px" }}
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
