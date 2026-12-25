import { useState } from "react"

import { api } from "./api/client"
import type { SiteOut as Sito } from "./api/tipi"
import { gesto } from "./componenti/gesto"
import { useScriviSito } from "./ImpostazioniSiti"
import { t } from "./i18n"

// The form of an observatory code. [C MPC: a figure or a letter, then two figures]
const CODICE = /^[0-9A-Z]\d\d$/

/** The site's observatory code of the Minor Planet Center: written in place, emptied to take it
 *  away; with one AstroLog asks every day what became of its measures. */
export function RigaCodice({ sito }: { sito: Sito }) {
  const scrivi = useScriviSito(false)
  const [scritto, setScritto] = useState<string | null>(null)
  const codice = (scritto ?? "").trim().toUpperCase()
  const sbagliato = codice !== "" && !CODICE.test(codice)
  const salva = gesto(async () => {
    if (sbagliato) return
    const fatto = await scrivi(() =>
      api.PUT("/api/v1/sites/{site_id}/mpc-code", {
        params: { path: { site_id: sito.id } },
        body: { code: codice || null },
      }),
    )
    if (fatto.data) setScritto(null)
  })
  return (
    <div className="al-imp__griglia-3 al-separato al-separato--riga">
      <span className="al-testo al-testo--testo al-testo--tenue">{t("sites.code")}</span>
      <span className="al-colonna al-colonna--a-sinistra al-spazio-3">
        {scritto === null ? (
          <>
            <b className="al-testo--forte">{sito.mpc_code ?? t("ui.word.noneM")}</b>
            <a
              href="#"
              onClick={gesto(() => setScritto(sito.mpc_code ?? ""))}
              className="al-bottone al-bottone--contorno"
            >
              {t(sito.mpc_code ? "sites.code.change" : "sites.code.write")}
            </a>
          </>
        ) : (
          <span className="al-riga al-a-capo al-spazio-3">
            <input
              value={scritto}
              onChange={(e) => setScritto(e.target.value)}
              aria-label={t("sites.code")}
              aria-invalid={sbagliato ? "true" : "false"}
              className="al-campo al-imp__blocco-4"
            />
            <a
              href="#"
              onClick={salva}
              aria-disabled={sbagliato ? "true" : "false"}
              className="al-bottone al-bottone--pieno"
            >
              {t("action.save")}
            </a>
            <a
              href="#"
              onClick={gesto(() => setScritto(null))}
              className="al-bottone al-bottone--testo"
            >
              {t("action.cancel")}
            </a>
          </span>
        )}
        <span
          className={`al-testo al-testo--nota ${sbagliato ? "al-tinta--male" : "al-testo--tenue"}`}
          aria-live="polite"
        >
          {t(sbagliato ? "sites.code.wrong" : "sites.code.what")}
        </span>
      </span>
    </div>
  )
}
