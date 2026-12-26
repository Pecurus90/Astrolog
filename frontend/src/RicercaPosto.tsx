import { Fragment, useState } from "react"

import { type Classificati, type StazioneInClassifica, usePosto } from "./api/registro"
import { Carta } from "./componenti/Carta"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { giorno, numero, t } from "./i18n"
import { Attesa } from "./RicercaMisure"

/** The card **Il tuo posto fra gli altri** (board `Ricerca`, `stat`): the user's stations among those
 *  of their country and of the world, by the circulars that name them in a year. */
export function IlTuoPosto({ stazione, anno }: { stazione: string | null; anno: number }) {
  const letto = usePosto(stazione, anno)
  const [mondo, setMondo] = useState(false)
  const { year, country, world } = letto.data ?? { year: anno, country: [], world: [] }
  const righe = mondo || country.length === 0 ? world : country
  const dove = (l: string, on: boolean) => ({ l, sel: mondo === on, on: () => setMondo(on) })
  return (
    <Carta colonne={12} gap="s-4" etichetta={t("research.rank")}>
      <div className="al-riga al-a-capo al-tra al-spazio-4">
        <span className="al-colonna al-spazio-1">
          <h2 className="al-testo al-testo--grande al-testo--forte">{t("research.rank")}</h2>
          <span className="al-testo al-testo--piccolo al-testo--tenue">
            {t("research.rank.what", { anno: String(year) })}
          </span>
        </span>
        {country.length > 0 && (
          <PillolaScelta
            forma="segmentato"
            etichetta={t("research.rank.where")}
            opzioni={[
              dove(t("research.rank.country"), false),
              dove(t("research.rank.world"), true),
            ]}
          />
        )}
      </div>
      {letto.data ? (
        <Contenuto righe={righe} letto={letto.data} />
      ) : (
        <Attesa fallita={letto.isError} riprova={() => void letto.refetch()} />
      )}
    </Carta>
  )
}

// The table and when it was counted; or why there is none.
function Contenuto({
  righe,
  letto,
}: {
  righe: readonly StazioneInClassifica[]
  letto: Classificati
}) {
  const quando = letto.updated_at
  const niente = quando === null ? "research.rank.unread" : "research.rank.unknown"
  return (
    <>
      {righe.length > 0 ? (
        <Classifica righe={righe} />
      ) : (
        <span className="al-testo al-testo--testo al-testo--tenue">
          {t(niente, { anno: String(letto.year) })}
        </span>
      )}
      {quando !== null && (
        <span className="al-testo al-testo--nota al-testo--tenue">
          {t("research.rank.source", { giorno: giorno(quando) })}
        </span>
      )}
    </>
  )
}

/** The stations, the user's in bold; a row of dots where others stand between. */
export function Classifica({ righe }: { righe: readonly StazioneInClassifica[] }) {
  return (
    <table className="al-ric__tabella al-testo al-testo--piccolo">
      <thead>
        <tr>
          <th scope="col">{t("research.rank.place")}</th>
          <th scope="col">{t("research.rank.code")}</th>
          <th scope="col">{t("research.rank.station")}</th>
          <th scope="col">{t("research.rank.mpecs")}</th>
        </tr>
      </thead>
      <tbody>
        {righe.map((r) => (
          <Fragment key={r.code}>
            {r.after_gap && (
              <tr>
                <td colSpan={4}>{"\u2026"}</td>
              </tr>
            )}
            <tr>
              <td>{r.place === null ? "\u2014" : numero(r.place)}</td>
              <td>{r.code}</td>
              <td>{r.mine ? <b>{r.name}</b> : r.name}</td>
              <td>{numero(r.mpecs)}</td>
            </tr>
          </Fragment>
        ))}
      </tbody>
    </table>
  )
}
