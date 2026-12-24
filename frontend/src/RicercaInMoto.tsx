import type { CSSProperties } from "react"

import { type AzioneRicerca, type InMoto, type Proposto, useInMoto } from "./api/ricerca"
import { fa, t } from "./i18n"
import { type Asse, curvaDelBlocco, daA, larghezza } from "./PianoDellaNotteDati"
import { LARGO_PCT } from "./PianoDellaNotteBlocco"
import { RiquadroDelBlocco } from "./PianoDellaNotteRiquadro"
import { useTrascina } from "./PianoDellaNotteTrascina"
import { notaDellOggetto, rigaDellOggetto, SCALA_ALTEZZA, TINTA_IN_MOTO } from "./RicercaDati"

/**
 * NEOs and comets in the Ricerca (board 24/12, "Asteroidi e comete"; contract `ricerca.md`): the
 * proposal's row, the block that may be dragged, the download from the Minor Planet Center.
 */

/** One NEO or comet: how bright, how fast, whether more positions help; in the plan, or free. */
export function RigaInMoto({ m, fai }: { m: Proposto; fai: (d: AzioneRicerca) => void }) {
  const nota = notaDellOggetto(m)
  return (
    <div className="al-riga al-riga--in-alto al-separato al-spazio-3">
      <span className="al-colonna al-spazio-1 al-flessibile al-riducibile">
        <b className="al-testo al-testo--testo al-testo--forte">{m.title}</b>
        <span className="al-testo al-testo--piccolo">{rigaDellOggetto(m)}</span>
        {nota && <span className="al-testo al-testo--nota al-testo--tenue">{nota}</span>}
        {!m.planned && !m.room && (
          <span className="al-testo al-testo--nota">{t("research.moving.noRoom")}</span>
        )}
      </span>
      {m.planned && (
        <span className="al-testo al-testo--piccolo al-testo--tenue al-testo--di-fila">
          {t("research.planned")}
        </span>
      )}
      {!m.planned && m.room && (
        <button
          type="button"
          className="al-bottone al-bottone--tenue"
          aria-label={t("plan.add.aria", { nome: m.title })}
          onClick={() => fai({ action: "add", kind: m.kind, target_id: m.target_id })}
        >
          {t("plan.add")}
        </button>
      )}
    </div>
  )
}

/** A NEO or a comet on the track: it moves whole, by pointer or by arrows; Canc takes it out. */
export function BloccoInMoto({
  b,
  asse,
  larga,
  scelto,
  scegli,
  fai,
}: {
  b: InMoto
  asse: Asse
  larga: () => number
  scelto: boolean
  scegli: () => void
  fai: (d: AzioneRicerca) => void
}) {
  const { span, trascinato, inizia, tasto } = useTrascina({
    b,
    asse,
    larga,
    sposta: ({ start }) => fai({ action: "put", block_id: b.id, start }),
    togli: () => fai({ action: "remove", block_id: b.id }),
    scegli,
  })
  const colore = TINTA_IN_MOTO[b.kind]
  const ore = daA(span.start, span.end)
  const largo = larghezza(span.start, span.end, asse) >= LARGO_PCT
  return (
    <RiquadroDelBlocco
      da={span.start}
      a={span.end}
      asse={asse}
      colore={colore}
      scelto={scelto}
      title={`${b.title} \u00b7 ${ore}`}
      aria-label={t("research.moving.aria", { nome: b.title, ore })}
      data-attuale={trascinato}
      onPointerDown={(e) => inizia(e, "m")}
      onKeyDown={tasto}
    >
      <svg
        className="al-piano__grafico-2"
        aria-hidden="true"
        viewBox="0 0 100 100"
        preserveAspectRatio="none"
      >
        <path
          className="al-curva"
          d={curvaDelBlocco(b, SCALA_ALTEZZA)}
          style={{ "--curva-colore": colore } as CSSProperties}
        />
      </svg>
      <div className="al-piano__colonna-16" data-stretto={largo ? "no" : "si"}>
        <b className="al-piano__blocco-19 al-testo al-testo--testo al-testo--forte al-testo--una-riga">
          {b.name}
        </b>
        {largo && <span className="al-testo al-testo--nota al-testo--una-riga">{ore}</span>}
      </div>
    </RiquadroDelBlocco>
  )
}

/** "Letti 2 ore fa / Minor Planet Center": the credit, the copy's age, a failed last try. */
export function CreditoInMoto({ sito }: { sito: number }) {
  const stato = useInMoto(sito).data
  if (!stato?.succeeded_at) return null
  return (
    <span className="al-testo al-testo--nota al-testo--tenue">
      {t("research.moving.credit", { quando: fa(stato.succeeded_at) })}
      {stato.status !== "ok" && ` ${t("research.moving.stale")}`}
    </span>
  )
}
