import { type CSSProperties, type ReactNode, useState } from "react"

import { useAdesso } from "./adesso"
import { type EventiDelCielo, type Evento, useEventi } from "./api/eventi"
import { useSoleDiOggi } from "./api/solare"
import { Avviso } from "./componenti/Avviso"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { giornoENumero, giornoIso, maiuscola, meseBreve, t, unisci } from "./i18n"
import { campoScritto } from "./PlannerDati"
import { CartaDeiDettagli, CartaDelConto } from "./PlannerEventiCarte"
import {
  PERIODI,
  type TipoScelto,
  elencoDegliEventi,
  oraDellEvento,
  perchEVuoto,
  titoloDellEvento,
} from "./PlannerEventiDati"
import { ElencoDegliEventi } from "./PlannerEventiElenco"
import { MappaDellaStriscia } from "./PlannerEventiMappa"
import { ScenaDellEvento } from "./PlannerEventiScena"
import { Riquadro } from "./PlannerInquadraSetup"
import { FiltroSolare } from "./PlannerSolare"
import { ElencoDeiRig } from "./PlannerSolareComandi"
import { useCredito, useRigConCampo } from "./PlannerSolareStato"
import { ErroreDeiProgetti } from "./ProgettiPezzi"

// The choice open over the sky.
type Aperto = "eventi" | "setup" | null

/** The list as chosen, and the event shown: the asked one, else the next. */
function useScelto(dati: EventiDelCielo, chiesto: string | null) {
  const [tipo, onTipo] = useState<TipoScelto>("all")
  const [giorni, onGiorni] = useState<number>(PERIODI[2])
  const adesso = useAdesso()
  const elenco = elencoDegliEventi(dati.events, tipo, giorni, adesso)
  const suo = dati.events.find((e) => e.id === chiesto)
  return {
    ...elenco,
    adesso,
    scelta: { tipo, giorni, onTipo, onGiorni },
    evento: suo ?? elenco.futuri[0] ?? null,
    vuoto: perchEVuoto(dati, tipo, giorni, adesso),
  }
}

// a rig of Attrezzatura, with its field
type RigInUso = ReturnType<typeof useRigConCampo>["rig"]

/** A rig's field, as Cielo profondo writes it; nothing without a rig. */
function campoDelRig(rig: RigInUso): string {
  const f = rig?.numbers?.field
  if (f?.width == null || f.height == null) return ""
  return campoScritto(f.width, f.height)
}

/** The sky or the street map: only a satellite has a strip on the ground. */
function SceltaDellaVista({ mappa, onMappa }: { mappa: boolean; onMappa: (si: boolean) => void }) {
  return (
    <div className="al-c-planner-eventi__riga-12">
      <PillolaScelta
        ruolo="radio"
        etichetta={t("events.view")}
        opzioni={[
          { l: t("events.view.disc"), sel: !mappa, on: () => onMappa(false) },
          { l: t("events.view.map"), sel: mappa, on: () => onMappa(true) },
        ]}
      />
    </div>
  )
}

/** The two choices over the sky: which event, which setup. */
function Comandi({
  evento,
  rig,
  aperto,
  onApri,
  vista,
}: {
  /** The switch between the sky and the map, where there is one. */
  vista: ReactNode
  evento: Evento | null
  rig: RigInUso
  aperto: Aperto
  onApri: (a: Aperto) => void
}) {
  const titolo = evento ? titoloDellEvento(evento) : t("events.nothing")
  const g = giornoIso(evento?.at ?? "")
  const freccia = (
    <span className="al-testo--tenue al-testo--nota" aria-hidden="true">
      {"\u25be"}
    </span>
  )
  return (
    <div className="al-c-planner-eventi__strato-7 al-tinta--testo">
      <button
        type="button"
        className="al-bottone al-bottone--tenue al-c-planner-eventi__riga-10"
        aria-haspopup="dialog"
        aria-expanded={aperto === "eventi"}
        aria-label={t("events.change", { evento: titolo })}
        onClick={() => onApri("eventi")}
      >
        <b className="al-testo al-testo--forte al-testo--una-riga">{titolo}</b>
        {evento && (
          <span className="al-testo--tenue al-testo--di-fila">
            {unisci([`${giornoENumero(g, true)} ${meseBreve(g)}`, oraDellEvento(evento)])}
          </span>
        )}
        {freccia}
      </button>
      <button
        type="button"
        className="al-bottone al-bottone--tenue al-c-planner-eventi__riga-11"
        aria-haspopup="dialog"
        aria-expanded={aperto === "setup"}
        onClick={() => onApri("setup")}
      >
        <span className="al-testo--tenue">{t("ui.word.rig")}</span>
        <b className="al-testo al-testo--forte al-testo--di-fila">
          {rig?.title ?? t("solar.setup.none")}
        </b>
        {rig && <span className="al-testo--tenue al-testo--di-fila">{campoDelRig(rig)}</span>}
        {freccia}
      </button>
      {vista}
    </div>
  )
}

/** The rigs to draw the field of, or that there is none. */
function SceltaDelRig({
  rigs,
  scelto,
  onRig,
  onChiudi,
}: {
  rigs: ReturnType<typeof useRigConCampo>["rigs"]
  scelto: number | null
  onRig: (id: number) => void
  onChiudi: () => void
}) {
  return (
    <Riquadro posto="setupEventi" aria={t("planner.setup.list")} onChiudi={onChiudi}>
      {rigs.length > 0 ? (
        <ElencoDeiRig rigs={rigs} scelto={scelto} onRig={onRig} />
      ) : (
        <span className="al-testo al-testo--piccolo al-testo--tenue">
          {t("solar.setup.none.why")}
        </span>
      )}
    </Riquadro>
  )
}

/** The two commands and the choice one of them opens. */
function Scelte({
  evento,
  rig,
  vista,
  eventi,
  rigs,
}: {
  evento: Evento | null
  rig: RigInUso
  vista: ReactNode
  eventi: (chiudi: () => void) => ReactNode
  rigs: (chiudi: () => void) => ReactNode
}) {
  const [aperto, setAperto] = useState<Aperto>(null)
  const chiudi = () => setAperto(null)
  return (
    // the focus may still be on the button that opened the choice
    <div onKeyDown={(e) => e.key === "Escape" && chiudi()}>
      <Comandi
        evento={evento}
        rig={rig}
        aperto={aperto}
        vista={vista}
        onApri={(a) => setAperto(aperto === a ? null : a)}
      />
      {aperto === "eventi" && eventi(chiudi)}
      {aperto === "setup" && rigs(chiudi)}
    </div>
  )
}

/** Beside the sky: on the Sun the filter first, then when it is and its numbers. */
function Fianco({ e, dati, adesso }: { e: Evento; dati: EventiDelCielo; adesso: number }) {
  const credito = useCredito(e.body, useSoleDiOggi(e.body === "sun" ? "white" : null))
  return (
    <>
      {e.body === "sun" && <FiltroSolare />}
      <div className="al-c-planner-eventi__colonna-12">
        <CartaDelConto e={e} dati={dati} adesso={adesso} />
        <CartaDeiDettagli e={e} sito={dati.site ?? ""} credito={credito} />
      </div>
    </>
  )
}

/** The event in the sky, or its strip on the street map. */
function Cielo({
  e,
  dati,
  rig,
  mappa,
}: {
  e: Evento
  dati: EventiDelCielo
  rig: RigInUso
  mappa: boolean
}) {
  const nome = dati.site ?? ""
  return mappa && e.satellite && dati.place ? (
    <MappaDellaStriscia key={e.id} s={e.satellite} sito={dati.place} nome={nome} />
  ) : (
    <ScenaDellEvento e={e} sito={nome} rig={rig} />
  )
}

/** What the page is given, whatever it shows. */
interface DellaPagina {
  /** The event the address asks; null or gone: the next one. */
  chiesto: string | null
  setupIniziale: number | null
  /** The sky's height, the same as the other modes'. */
  altezza: string
  onEvento: (id: string) => void
}

/** The page once the events are written. */
function PaginaDegliEventi({
  dati,
  chiesto,
  setupIniziale,
  altezza,
  onEvento,
}: DellaPagina & { dati: EventiDelCielo }) {
  const { evento: e, vuoto, ...elenco } = useScelto(dati, chiesto)
  const [setup, usa] = useState(setupIniziale)
  const [mappa, onMappa] = useState(false)
  const { rigs, rig } = useRigConCampo(setup)
  return (
    <div
      className="al-c-planner-solare__blocco-17 al-carattere al-tinta--testo al-c-planner-solare__blocco-1"
      style={{ "--planner-solare-height": altezza } as CSSProperties}
    >
      <section
        className="al-c-planner-eventi__strato-3 al-cielo al-tinta--cielo-testo"
        aria-label={t("events.stage")}
      >
        {e ? (
          <Cielo e={e} dati={dati} rig={rig} mappa={mappa} />
        ) : (
          <div className="al-c-planner-eventi__strato-6 al-filo al-fondo--carta">
            <Avviso tipo="vuoto" titolo={vuoto} />
          </div>
        )}
        <Scelte
          vista={e?.satellite && <SceltaDellaVista mappa={mappa} onMappa={onMappa} />}
          evento={e}
          rig={rig}
          eventi={(onChiudi) => (
            <ElencoDegliEventi
              {...elenco}
              dati={dati}
              scelto={e?.id ?? null}
              onScegli={(id) => {
                onEvento(id)
                onChiudi()
              }}
              onChiudi={onChiudi}
            />
          )}
          rigs={(onChiudi) => (
            <SceltaDelRig
              rigs={rigs}
              scelto={rig?.id ?? null}
              onRig={(id) => {
                usa(id)
                onChiudi()
              }}
              onChiudi={onChiudi}
            />
          )}
        />
      </section>
      <aside className="al-c-planner-eventi__strato-13" aria-label={t("events.aside")}>
        {e ? (
          <Fianco e={e} dati={dati} adesso={elenco.adesso} />
        ) : (
          <section className="al-c-planner-eventi__colonna-21 al-fondo--carta al-tinta--testo">
            <b className="al-testo al-testo--testo al-testo--forte">{t("events.nothing")}</b>
            <span className="al-testo al-testo--piccolo al-testo--tenue">{vuoto}</span>
          </section>
        )}
      </aside>
    </div>
  )
}

/**
 * **Planner > Eventi** (tavola v139 PlannerEventi2, eventi.md): what happens in the sky of the home
 * site, when and for how long, drawn in the setup's field. The backend finds the events and writes
 * their numbers; here one is chosen and shown.
 */
export function PlannerEventi({ onSito, ...pagina }: DellaPagina & { onSito: () => void }) {
  const { data: dati, isError, refetch } = useEventi()
  if (!dati)
    return isError ? (
      <ErroreDeiProgetti formato="desktop" tipo="blocco" onRiprova={() => void refetch()} />
    ) : (
      <span className="al-testo al-testo--testo al-testo--tenue">{t("state.loading")}</span>
    )
  if (dati.state === "no_site")
    return (
      <Avviso
        tipo="blocco"
        segno="?"
        titolo={maiuscola(t("state.noSite.word"))}
        testo={t("events.noSite.why")}
        azione={t("action.addSite")}
        onAzione={onSito}
      />
    )
  if (dati.state === "pending")
    return (
      <Avviso
        tipo="blocco"
        segno="?"
        titolo={t("events.pending")}
        testo={t("events.pending.why")}
      />
    )
  return <PaginaDegliEventi {...pagina} dati={dati} />
}
