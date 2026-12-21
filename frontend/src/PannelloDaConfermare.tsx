import { Link } from "react-router"

import type { components } from "./api/schema"
import { numero, t, maiuscola, minuscola } from "./i18n"
import { SEZIONI } from "./sezioniDaConfermare"

// A Da confermare section with open questions and how many: one row of the panel.
type SezioneAperta = components["schemas"]["ReviewSectionOut"]

/**
 * Il pannello di *Da confermare* (tavola `DaConfermare` v139): quante domande aspettano, e le
 * sezioni che ne hanno, ognuna col suo *Rispondi* che apre la pagina su quella sezione.
 *
 * Il totale e i conti arrivano dal backend (`to_confirm`, `sections`): qui non si somma niente.
 */
export function PannelloDaConfermare({
  quante,
  sezioni,
}: {
  quante: number
  sezioni: readonly SezioneAperta[]
}) {
  return (
    <div
      className="al-pannello al-c-da-confermare"
      role="dialog"
      aria-label={t("nav.review")}
      data-menu="1"
    >
      <span className="al-riga al-riga--base al-spazio-3">
        <span className="al-testo al-testo--numero">{numero(quante)}</span>
        <span className="al-testo al-testo--testo">{minuscola(t("nav.review"))}</span>
      </span>
      <ul className="al-elenco al-colonna al-spazio-1" aria-label={t("review.index")}>
        {sezioni.map((s) => {
          const nome = maiuscola(t(SEZIONI[s.key].titolo))
          return (
            <li className="al-tessera al-tessera--riga" key={s.key}>
              <span className="al-colonna al-spazio-1 al-flessibile">
                <span className="al-testo al-testo--testo al-testo--forte">{nome}</span>
                <span className="al-testo al-testo--nota al-testo--tenue">
                  {t("unit.questions", { n: numero(s.count) })}
                </span>
              </span>
              <Link
                className="al-bottone al-bottone--tenue"
                to={`/da-confermare#${SEZIONI[s.key].ancora}`}
                aria-label={t("frame.todo.answer.aria", { sezione: nome })}
              >
                {t("action.answer")}
              </Link>
            </li>
          )
        })}
      </ul>
    </div>
  )
}
