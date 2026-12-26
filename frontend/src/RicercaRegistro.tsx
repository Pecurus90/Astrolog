import { type ReactNode, useEffect, useEffectEvent, useState } from "react"
import { useLocation, useSearchParams } from "react-router"

import { type OggettoMisurato, type Stazione, useOggettiMisurati } from "./api/registro"
import { Avviso } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { Scheletro } from "./componenti/Scheletro"
import { t } from "./i18n"
import { FinestraImporta } from "./RicercaImporta"
import { FinestraOggetto } from "./RicercaOggetto"

/** What a tab of the register gets: what was measured, and the two windows to open. */
export interface RegistroAperto {
  oggetti: readonly OggettoMisurato[]
  stazioni: readonly Stazione[]
  /** The one whose measures alone count; null: all. */
  stazione: string | null
  /** Being read again: what is missing may be about to come. */
  rilegge: boolean
  apri: (id: number) => void
  importa: () => void
}

// What in the address belongs to one tab: station, site, setup and night are the section's.
const SUOI = ["scheda", "oggetto", "misurato", "anno", "genere"]

/** How to go to another tab of the section, Stanotte without a name: its filters go along. */
export function useVaiAllaScheda() {
  const [, cambia] = useSearchParams()
  return (scheda: string | null) => () =>
    cambia((p) => {
      for (const k of SUOI) p.delete(k)
      if (scheda) p.set("scheda", scheda)
      return p
    })
}

/** Takes a filter out of the address once what it chose is no longer there: it would go on filtering
 *  unseen. */
export function useSparito(sparito: boolean, togli: () => void) {
  const via = useEffectEvent(togli)
  // again at each change: of two taken out together the router keeps the last alone
  const { search } = useLocation()
  useEffect(() => {
    if (sparito) via()
  }, [sparito, search])
}

// The register of the station in the address, and how the address changes. A station whose last file
// was taken out is no longer there to choose: it leaves the address.
function useRegistro() {
  const [indirizzo, cambia] = useSearchParams()
  const stazione = indirizzo.get("stazione")
  const letti = useOggettiMisurati(stazione)
  const scrivi = (k: string, v: string | null) =>
    cambia(
      (p) => {
        if (v === null) p.delete(k)
        else p.set(k, v)
        return p
      },
      { replace: true },
    )
  const sparita =
    stazione !== null &&
    !letti.isFetching &&
    letti.data?.stations.every((s) => s.code !== stazione) === true
  useSparito(sparita, () => scrivi("stazione", null))
  const oggetto = Number(indirizzo.get("oggetto")) || null
  return { letti, attesa: letti.isPending || sparita, stazione, oggetto, scrivi }
}

/** What the tabs of the register share (board `Ricerca`): the station above, the window of an object,
 *  the import, and what is said while it is read, when it does not read, when it is empty. */
export function Registro({
  vuoto,
  children,
}: {
  /** What the tab says without any measure. */
  vuoto: { titolo: string; testo: string }
  children: (r: RegistroAperto) => ReactNode
}) {
  const { letti, attesa, stazione, oggetto, scrivi } = useRegistro()
  const [importa, setImporta] = useState(false)
  if (attesa) return <Scheletro testo={t("register.loading")} />
  if (!letti.data)
    return (
      <Avviso
        tipo="pagina"
        titolo={t("register.failed")}
        azione={t("action.retry")}
        onAzione={() => void letti.refetch()}
      />
    )
  const { objects, stations } = letti.data
  return (
    <>
      {(stations.length > 1 || stazione !== null) && (
        <Stazioni stazioni={stations} scelta={stazione} scegli={(s) => scrivi("stazione", s)} />
      )}
      {stations.length === 0 ? (
        <Carta etichetta={vuoto.titolo}>
          <Avviso
            tipo="vuoto"
            {...vuoto}
            azione={t("register.import")}
            onAzione={() => setImporta(true)}
          />
        </Carta>
      ) : (
        children({
          oggetti: objects,
          stazioni: stations,
          stazione,
          rilegge: letti.isFetching,
          apri: (id) => scrivi("oggetto", String(id)),
          importa: () => setImporta(true),
        })
      )}
      {oggetto !== null && (
        <FinestraOggetto
          key={oggetto}
          id={oggetto}
          altri={objects}
          apri={(id) => scrivi("oggetto", id === null ? null : String(id))}
        />
      )}
      {importa && <FinestraImporta onChiudi={() => setImporta(false)} />}
    </>
  )
}

// The station whose measures alone count; a site's name beside its code.
function Stazioni({
  stazioni,
  scelta,
  scegli,
}: {
  stazioni: readonly Stazione[]
  scelta: string | null
  scegli: (codice: string | null) => void
}) {
  return (
    <div className="al-riga">
      <select
        value={scelta ?? ""}
        onChange={(e) => scegli(e.target.value || null)}
        aria-label={t("register.station")}
        className="al-tendina al-tendina--tondo"
      >
        <option value="">{t("register.station.all")}</option>
        {stazioni.map((s) => (
          <option key={s.code} value={s.code}>
            {s.site === null
              ? s.code
              : t("register.station.with", { codice: s.code, sito: s.site })}
          </option>
        ))}
      </select>
    </div>
  )
}
