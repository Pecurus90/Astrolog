import { type CSSProperties, type KeyboardEvent, useState } from "react"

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
import { CartaDelQuando } from "./PlannerSolareQuando"
import { CartaDellaRipresa } from "./PlannerSolareRipresa"
import { ScenaDelCorpo } from "./PlannerSolareScena"
import { type PianoSolare, useCredito, usePianoSolare } from "./PlannerSolareStato"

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

/** When and how to shoot it, beside the sky; on the Sun the filter comes first. */
function Fianco({
  corpo,
  dati,
  piano,
}: {
  corpo: Corpo
  dati: DatiDelCorpo | undefined
  piano: PianoSolare
}) {
  return (
    <aside
      className="al-c-planner-solare__strato-27"
      aria-label={t("solar.plan", { corpo: nomeDelCorpo(corpo) })}
    >
      {corpo === "sun" && (
        <div className="al-fisso">
          <Avviso
            tipo="riga"
            segno="!"
            titolo={t("solar.sun.filter")}
            testo={t("solar.sun.filter.why")}
          />
        </div>
      )}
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
            <CartaDellaRipresa corpo={corpo} dati={dati} piano={piano} />
          </>
        ) : (
          <span className="al-testo al-testo--testo al-testo--tenue">{t("state.loading")}</span>
        )}
      </div>
    </aside>
  )
}

/**
 * **Planner > Sistema solare** (tavola v139 PlannerSolare2, sistema-solare.md): the body as it is
 * from the home site at an instant, through a setup, and when to shoot it. The numbers are the
 * backend's; here the hour, the setup and the look are chosen.
 */
export function PlannerSolare({
  corpo,
  setupIniziale,
  altezza,
  onCorpo,
  onSito,
}: {
  corpo: Corpo
  /** The rig the address asks. */
  setupIniziale: number | null
  /** The sky's height, the same as the deep sky's. */
  altezza: string
  onCorpo: (c: Corpo) => void
  onSito: () => void
}) {
  const piano = usePianoSolare(corpo, setupIniziale)
  const { dati } = piano
  if (dati.isError && !dati.data)
    return (
      <Avviso
        tipo="blocco"
        segno="!"
        titolo={t("state.unreachable")}
        testo={t("planner.failed.why")}
        azione={t("action.retry")}
        onAzione={() => void dati.refetch()}
      />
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
      <Fianco corpo={corpo} dati={dati.data} piano={piano} />
    </div>
  )
}
