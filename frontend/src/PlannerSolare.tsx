import { type CSSProperties, type KeyboardEvent, useState } from "react"

import type { ProgettoSolareAperto } from "./api/progettiSolari"
import type { Corpo, DatiDelCorpo } from "./api/solare"
import { Avviso } from "./componenti/Avviso"
import { maiuscola, t } from "./i18n"
import {
  type Aperto,
  ComandiSopra,
  ComandiSotto,
  SceltaDelCorpo,
  SceltaDelMosaico,
  SceltaDelSetup,
} from "./PlannerSolareComandi"
import { nomeDelCorpo } from "./PlannerSolareDati"
import { CartaDelleLune } from "./PlannerSolareLune"
import { CartaDelQuando } from "./PlannerSolareQuando"
import { CartaDellaRipresa } from "./PlannerSolareRipresa"
import { SalvaDelCorpo } from "./PlannerSolareSalva"
import { ScenaDelCorpo } from "./PlannerSolareScena"
import { CartaDelleStagioni } from "./PlannerSolareStagioni"
import { CartaDelTerminatore } from "./PlannerSolareTerminatore"
import {
  type Avvio,
  type PianoSolare,
  useAvvio,
  useCredito,
  usePianoSolare,
} from "./PlannerSolareStato"
import { ErroreDeiProgetti } from "./ProgettiPezzi"

/** The body in its sky, with the commands over and under it and the choice that is open. */
function Cielo({
  corpo,
  piano,
  onCorpo,
}: {
  corpo: Corpo
  piano: PianoSolare
  onCorpo: (c: Corpo) => void
}) {
  const [aperto, setAperto] = useState<Aperto>(null)
  const credito = useCredito(corpo, piano.sole)
  const dati = piano.dati.data
  const chiudi = () => setAperto(null)
  const apri = (p: Aperto) => setAperto(aperto === p ? null : p)
  const tasto = (e: KeyboardEvent<HTMLDivElement>) => {
    if (e.key === "Escape") chiudi()
    if (e.key === "ArrowLeft") piano.gira(piano.rot - 1)
    if (e.key === "ArrowRight") piano.gira(piano.rot + 1)
  }
  return (
    <section
      className="al-c-planner-solare__strato-13 al-cielo al-tinta--cielo-testo"
      aria-label={t("solar.sky", { corpo: nomeDelCorpo(corpo) })}
    >
      {dati?.face && (
        <ScenaDelCorpo corpo={corpo} faccia={dati.face} piano={piano} onTasto={tasto} />
      )}
      <ComandiSopra corpo={corpo} dati={dati} piano={piano} aperto={aperto} onApri={apri} />
      <ComandiSotto corpo={corpo} piano={piano} aperto={aperto} onApri={apri} />
      {credito && (
        <span className="al-plan__strato-39" data-stretto>
          {credito}
        </span>
      )}
      {aperto === "corpo" && (
        <SceltaDelCorpo
          corpo={corpo}
          dati={dati}
          onChiudi={chiudi}
          onCorpo={(c) => {
            piano.riparti()
            chiudi()
            onCorpo(c)
          }}
        />
      )}
      {aperto === "setup" && <SceltaDelSetup setup={piano.setup} onChiudi={chiudi} />}
      {aperto === "mosaico" && <SceltaDelMosaico corpo={corpo} piano={piano} onChiudi={chiudi} />}
    </section>
  )
}

/** On the Sun, before anything else: the filter in front of the optics. */
export function FiltroSolare() {
  return (
    <div className="al-fisso">
      <Avviso
        tipo="riga"
        segno="!"
        titolo={t("solar.sun.filter")}
        testo={t("solar.sun.filter.why")}
      />
    </div>
  )
}

/** When and how to shoot it, beside the sky; on the Sun the filter comes first. */
function Fianco({
  corpo,
  dati,
  piano,
  progetto,
}: {
  corpo: Corpo
  dati: DatiDelCorpo | undefined
  piano: PianoSolare
  progetto: ProgettoSolareAperto | null
}) {
  return (
    <aside
      className="al-c-planner-solare__strato-27"
      aria-label={t("solar.plan", { corpo: nomeDelCorpo(corpo) })}
    >
      {corpo === "sun" && <FiltroSolare />}
      <div className="al-c-planner-solare__colonna-22">
        {dati?.here ? (
          <>
            <CartaDelQuando
              corpo={corpo}
              dati={dati}
              qui={dati.here}
              adesso={piano.at === null}
              onOra={piano.setAt}
            />
            {corpo === "moon" && <CartaDelTerminatore piano={piano} />}
            {corpo === "jupiter" && <CartaDelleLune dati={dati} piano={piano} />}
            <CartaDellaRipresa corpo={corpo} dati={dati} piano={piano} />
            {corpo !== "sun" && corpo !== "moon" && (
              <CartaDelleStagioni corpo={corpo} piano={piano} />
            )}
          </>
        ) : (
          <span className="al-testo al-testo--testo al-testo--tenue">{t("state.loading")}</span>
        )}
      </div>
      {dati?.here && (
        <div className="al-fisso">
          <SalvaDelCorpo corpo={corpo} piano={piano} progetto={progetto} />
        </div>
      )}
    </aside>
  )
}

/** What the page of a body is given, whatever it starts from. */
interface DellaPagina {
  corpo: Corpo
  /** The rig the address asks. */
  setupIniziale: number | null
  /** The sky's height, the same as the deep sky's. */
  altezza: string
  onCorpo: (c: Corpo) => void
  onSito: () => void
}

/**
 * **Planner > Sistema solare** (tavola v139 PlannerSolare2, sistema-solare.md): the body as it is
 * from the home site at an instant, through a setup, and when to shoot it. The numbers are the
 * backend's; here the hour, the setup and the look are chosen. A saved project is read first: the
 * page starts from its choices.
 */
export function PlannerSolare({
  progetto,
  ...pagina
}: DellaPagina & {
  /** The saved project the address asks. */
  progetto: number | null
}) {
  const { legge, rifai, avvio } = useAvvio(pagina.corpo, progetto)
  if (rifai) return <ErroreDeiProgetti formato="desktop" tipo="blocco" onRiprova={rifai} />
  if (legge)
    return <span className="al-testo al-testo--testo al-testo--tenue">{t("state.loading")}</span>
  return <PaginaDelCorpo {...pagina} avvio={avvio} />
}

/** The page once it knows where to start from. */
function PaginaDelCorpo({
  corpo,
  setupIniziale,
  avvio,
  altezza,
  onCorpo,
  onSito,
}: DellaPagina & { avvio: Avvio | null }) {
  const piano = usePianoSolare(corpo, setupIniziale, avvio)
  const { dati } = piano
  if (dati.isError && !dati.data)
    return (
      <ErroreDeiProgetti formato="desktop" tipo="blocco" onRiprova={() => void dati.refetch()} />
    )
  if (dati.data?.state === "no_site")
    return (
      <Avviso
        tipo="blocco"
        segno="?"
        titolo={maiuscola(t("state.noSite.word"))}
        testo={t("solar.noSite.why")}
        azione={t("action.addSite")}
        onAzione={onSito}
      />
    )
  return (
    <div
      className="al-c-planner-solare__blocco-17 al-carattere al-tinta--testo al-c-planner-solare__blocco-1"
      style={{ "--planner-solare-height": altezza } as CSSProperties}
    >
      <Cielo corpo={corpo} piano={piano} onCorpo={onCorpo} />
      <Fianco corpo={corpo} dati={dati.data} piano={piano} progetto={avvio?.progetto ?? null} />
    </div>
  )
}
