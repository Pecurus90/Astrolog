import { type CSSProperties, useState } from "react"
import { Link, useSearchParams } from "react-router"

import {
  type ProgettoSolare,
  useEliminaProgettoSolare,
  useProgettiSolari,
  useProgettoSolare,
} from "./api/progettiSolari"
import { type DatiDelCorpo, useCampoDelCorpo, useCorpo } from "./api/solare"
import { Carta } from "./componenti/Carta"
import { Pillola } from "./componenti/Pillola"
import { RigaElenco } from "./componenti/RigaElenco"
import { oraDelSito, t } from "./i18n"
import { fraseDelMomento, giornoDetto } from "./PlannerSolareDati"
import { contoDeiPannelli } from "./PlannerSolareStato"
import type { Ordine, Voce } from "./ProgettiDati"
import { ChiediDiEliminare, PAD } from "./ProgettiPezzi"
import {
  campoDelProgetto,
  nelPlanner,
  nomeSolare,
  segnoDelCorpo,
  setupSolare,
  solariTrovati,
  sottoSolare,
  vociSolari,
} from "./ProgettiSolariDati"

/**
 * The saved bodies in the page (`?s=`): the list by the page's search and order, the chosen one.
 * With no deep-sky project the page opens on the first of them.
 */
export function useSolariDellaPagina(cerca: string, ordine: Ordine, altri: number) {
  const [indirizzo, setIndirizzo] = useSearchParams()
  const elenco = useProgettiSolari(true)
  const tutti = elenco.data?.projects ?? []
  const chiesto = Number(indirizzo.get("s")) || null
  return {
    elenco,
    tutti,
    scelto: tutti.find((p) => p.id === chiesto) ?? (altri === 0 ? (tutti[0] ?? null) : null),
    nuovo: indirizzo.get("nuovo") === "1" ? chiesto : null,
    scegli: (id: number | null) =>
      setIndirizzo(id === null ? {} : { s: String(id) }, { replace: true }),
    righe: solariTrovati(tutti, cerca, ordine),
  }
}
/** What `useSolariDellaPagina` gives to the page. */
export type SolariDellaPagina = ReturnType<typeof useSolariDellaPagina>

/** A row of the group (`riga`, 190-199, `x.sol`): the body's sign in the ring's place, no hours. */
export function RigaSolare({
  p,
  scelto,
  nuovo,
  onScegli,
}: {
  p: ProgettoSolare
  scelto: boolean
  nuovo: boolean
  onScegli: () => void
}) {
  const sotto = sottoSolare(p)
  return (
    <RigaElenco
      classe="al-prog__griglia-1"
      titolo={nomeSolare(p)}
      attiva={scelto}
      evidenza={nuovo}
      onScegli={onScegli}
    >
      <span
        className="al-prog__tondo-3 al-sfondo"
        style={{ "--sfondo": "var(--carta-2)" } as CSSProperties}
        aria-hidden="true"
      >
        <span
          className="al-prog__tondo-4 al-testo al-testo--grande al-testo--forte"
          data-grande="true"
        >
          {segnoDelCorpo(p.body)}
        </span>
      </span>
      <span className="al-colonna al-spazio-1 al-riducibile">
        <b className="al-testo al-testo--medio al-testo--forte al-prog__taglia">{nomeSolare(p)}</b>
        <span className="al-testo al-testo--piccolo al-testo--tenue al-prog__taglia">
          {setupSolare(p)}
        </span>
        {sotto && (
          <span className="al-prog__blocco-7 al-puntini al-testo al-testo--piccolo al-prog__taglia">
            {sotto}
          </span>
        )}
      </span>
    </RigaElenco>
  )
}

/** When it is best in the next 24 hours, as the Planner says it; null while it is asked. */
function voceDelMomento(dati: DatiDelCorpo | undefined): Voce | null {
  if (!dati) return null
  const l = t("solar.best")
  const qui = dati.here
  if (!qui) return { l, v: t("projects.nights.next.noSite") }
  const adesso = Date.now()
  const at = qui.best?.moment.at
  return {
    l,
    v: at ? `${giornoDetto(at, adesso, dati.tonight)}, ${oraDelSito(at)}` : t("solar.best.none"),
    s: fraseDelMomento(qui, dati, adesso),
  }
}

/** The panels of its mosaic at the best moment, or now without one; null: none, or not known. */
function usePannelli(p: ProgettoSolare, qui: DatiDelCorpo["here"] | undefined): string | null {
  const at = qui?.best?.moment.at ?? null
  const aperto = useProgettoSolare(p.mosaic && qui ? p.id : null, at).data
  const chiesto = campoDelProgetto(aperto ?? p, at)
  const campo = useCampoDelCorpo(p.body, chiesto, p.rig_id !== null && !!aperto).data
  return campo ? contoDeiPannelli(campo) : null
}

/**
 * The card of a saved body (`sol`, 222-274): what the Planner saved and when it is best, no ring
 * and no nights. It opens in the Planner as it was; Elimina asks first.
 */
export function SchedaSolare({ p, onVia }: { p: ProgettoSolare; onVia: () => void }) {
  const [conferma, setConferma] = useState(false)
  const elimina = useEliminaProgettoSolare(p.id, onVia)
  const dati = useCorpo(p.body, null).data
  const quando = voceDelMomento(dati)
  const voci = [...vociSolari(p, usePannelli(p, dati?.here)), ...(quando ? [quando] : [])]
  return (
    <div className="al-prog__colonna-6 al-entra">
      <Carta formato="desktop" padding={PAD} gap="s-5" etichetta={nomeSolare(p)}>
        <div className="al-riga al-a-capo al-tra al-spazio-4">
          <Pillola esito="neutra" segno={segnoDelCorpo(p.body)} testo={t("ui.word.solarSystem")} />
          <span className="al-riga al-riga--estesa al-a-capo al-spazio-3 al-prog__azioni">
            <Link className="al-bottone al-bottone--pieno" to={nelPlanner(p)}>
              {t("projects.solar.open")}
            </Link>
            <button
              type="button"
              className="al-bottone al-bottone--contorno"
              onClick={() => setConferma(true)}
            >
              {t("action.delete")}
            </button>
          </span>
        </div>
        <span className="al-testo al-testo--forte al-testo--compatto al-testo--numero">
          {nomeSolare(p)}
        </span>
        {conferma && (
          <ChiediDiEliminare
            cosa={t("projects.solar.delete.what")}
            fallita={elimina.isError}
            spento={elimina.isPending}
            onElimina={() => elimina.mutate()}
            onAnnulla={() => setConferma(false)}
          />
        )}
        <div className="al-colonna">
          {voci.map((v) => (
            <div
              key={v.l}
              className="al-prog__centro-4 al-separato al-separato--riga al-prog__blocco-1"
              data-vista="desktop"
            >
              <span className="al-testo al-testo--piccolo al-testo--tenue">{v.l}</span>
              <span className="al-colonna al-spazio-1">
                <b className="al-testo al-testo--testo al-testo--forte">{v.v}</b>
                {v.s && <span className="al-testo al-testo--nota al-testo--tenue">{v.s}</span>}
              </span>
            </div>
          ))}
        </div>
      </Carta>
    </div>
  )
}
