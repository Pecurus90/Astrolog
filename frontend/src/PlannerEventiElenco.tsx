import type { CSSProperties } from "react"

import { type EventiDelCielo, type Evento, useRiprovaOrbite } from "./api/eventi"
import { Avviso } from "./componenti/Avviso"
import {
  annoIso,
  giornoDellaSettimana,
  giornoIso,
  meseBreve,
  numero,
  numeroDelGiorno,
  quantoManca,
  t,
} from "./i18n"
import {
  PERIODI,
  TIPI,
  type TipoScelto,
  cercatiFinoA,
  oraDellEvento,
  orbiteMancanti,
  perchEVuoto,
  sottoDellEvento,
  titoloDellEvento,
} from "./PlannerEventiDati"
import { Riquadro } from "./PlannerInquadraSetup"
import { dataLi } from "./tempo"

/** What the list shows, and how to change it. */
interface SceltaDellElenco {
  tipo: TipoScelto
  giorni: number
  onTipo: (t: TipoScelto) => void
  onGiorni: (n: number) => void
}

/** One event: its day, what it is, its hour and how far it is. */
function Riga({
  e,
  scelto,
  adesso,
  onScegli,
}: {
  e: Evento
  scelto: boolean
  adesso: number
  onScegli: () => void
}) {
  const g = giornoIso(e.at)
  const altroAnno = annoIso(g) !== annoIso(dataLi(adesso, e.at))
  return (
    <button
      type="button"
      role="option"
      aria-selected={scelto}
      className="al-bottone al-bottone--riga al-c-planner-eventi__griglia-5 al-opacita"
      style={{ "--opacita": Date.parse(e.at) < adesso ? 0.62 : 1 } as CSSProperties}
      onClick={onScegli}
    >
      <span className="al-c-planner-eventi__colonna-9">
        <span className="al-testo al-testo--nota al-testo--tenue">
          {giornoDellaSettimana(g, true)}
        </span>
        <b className="al-testo al-testo--grande al-testo--forte">{numeroDelGiorno(g)}</b>
        <span className="al-testo al-testo--nota al-testo--tenue al-testo--di-fila">
          {altroAnno ? `${meseBreve(g)} ${annoIso(g)}` : meseBreve(g)}
        </span>
      </span>
      <span className="al-c-planner-eventi__colonna-10">
        <b className="al-testo al-testo--testo al-testo--forte al-testo--una-riga">
          {titoloDellEvento(e)}
        </b>
        <span className="al-testo al-testo--nota al-testo--tenue al-testo--una-riga">
          {sottoDellEvento(e)}
        </span>
      </span>
      <span className="al-c-planner-eventi__colonna-11">
        <b className="al-testo al-testo--piccolo al-testo--forte">{oraDellEvento(e)}</b>
        <span className="al-testo al-testo--nota al-testo--tenue al-testo--di-fila">
          {quantoManca(e.at, adesso)}
        </span>
      </span>
    </button>
  )
}

/** The orbits did not come: what is missing, and Riprova. */
function OrbiteMancanti({ dati }: { dati: EventiDelCielo }) {
  const riprova = useRiprovaOrbite()
  const manca = orbiteMancanti(dati)
  if (!manca) return null
  return (
    <Avviso
      tipo="riga"
      segno="!"
      titolo={t(riprova.isSuccess ? "events.orbits.wait" : manca)}
      azione={t("action.retry")}
      onAzione={() => {
        if (!riprova.isPending) riprova.mutate()
      }}
    />
  )
}

/** The two menus over the list: which type, how many days ahead. */
function Menu({ scelta }: { scelta: SceltaDellElenco }) {
  return (
    <div className="al-c-planner-eventi__griglia-4">
      <select
        className="al-tendina al-c-planner-eventi__blocco-12"
        aria-label={t("events.type")}
        value={scelta.tipo}
        onChange={(e) => scelta.onTipo(e.target.value as TipoScelto)}
      >
        {TIPI.map((k) => (
          <option key={k} value={k}>
            {t(`events.type.${k}`)}
          </option>
        ))}
      </select>
      <select
        className="al-tendina al-c-planner-eventi__blocco-12"
        aria-label={t("events.period")}
        value={scelta.giorni}
        onChange={(e) => scelta.onGiorni(Number(e.target.value))}
      >
        {PERIODI.map((n) => (
          <option key={n} value={n}>
            {t("events.period.days", { n: numero(n) })}
          </option>
        ))}
      </select>
    </div>
  )
}

/** A line of the list that is no event. */
const Nota = ({ testo }: { testo: string }) => (
  <span className="al-c-planner-eventi__testo-29 al-testo al-testo--nota al-testo--tenue">
    {testo}
  </span>
)

/** **The events' list** (tavola v139 PlannerEventi2 23-28): type and period to choose, what comes
 *  by date, what went by in the last week. */
export function ElencoDegliEventi({
  dati,
  futuri,
  passati,
  scelto,
  scelta,
  adesso,
  onScegli,
  onChiudi,
}: {
  dati: EventiDelCielo
  futuri: Evento[]
  passati: Evento[]
  scelto: string | null
  scelta: SceltaDellElenco
  adesso: number
  onScegli: (id: string) => void
  onChiudi: () => void
}) {
  const { tipo, giorni } = scelta
  const fino = cercatiFinoA(dati, tipo, giorni, adesso)
  const righe = (eventi: Evento[], etichetta: string) => (
    <div className="al-colonna al-spazio-1" role="listbox" aria-label={etichetta}>
      {eventi.map((e) => (
        <Riga
          key={e.id}
          e={e}
          scelto={e.id === scelto}
          adesso={adesso}
          onScegli={() => onScegli(e.id)}
        />
      ))}
    </div>
  )
  return (
    <Riquadro posto="eventi" aria={t("events.list", { sito: dati.site ?? "" })} onChiudi={onChiudi}>
      <Menu scelta={scelta} />
      {(tipo === "all" || tipo === "satellite") && <OrbiteMancanti dati={dati} />}
      {futuri.length > 0 ? (
        <>
          {righe(futuri, t("events.next"))}
          {fino && <Nota testo={t("events.until", { giorno: fino })} />}
        </>
      ) : (
        <Nota testo={perchEVuoto(dati, tipo, giorni, adesso)} />
      )}
      {passati.length > 0 && (
        <>
          <Nota testo={t("events.past")} />
          {righe(passati, t("events.past.list"))}
        </>
      )}
    </Riquadro>
  )
}
