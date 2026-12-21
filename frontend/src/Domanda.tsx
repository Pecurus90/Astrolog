import { Fragment, type ReactNode, createContext, useContext } from "react"

import { gesto } from "./componenti/gesto"
import { type OpzioneScelta, PillolaScelta } from "./componenti/PillolaScelta"
import { FormatoConf, PillolaDi, type StatoParte, type StatoRisposta } from "./ConfermareGuscio"
import { nessunaDurata, notte, nottiPerMese, numero, oreEMinuti, t, maiuscola } from "./i18n"

/**
 * Quale domanda e' aperta: **una sola in tutta la pagina**. Lo tiene la pagina e lo leggono le
 * domande e le sezioni, senza passarlo di mano in mano per cinque file.
 */
const titoloDi = (id: string) => `domanda-${id.replace(/[^\w-]/g, "_")}`

/** After the gesture that opens a question: its row unmounts with the button that had the focus,
 *  so the focus goes to the open question's title instead of falling back to the page's body. */
export function fuocoSu(id: string) {
  window.setTimeout(() => document.getElementById(titoloDi(id))?.focus(), 0)
}

// Context of the To confirm page: which question is open, one at a time, and how to open one.
export const DomandaAperta = createContext<{ aperta: string | null; apri: (id: string) => void }>({
  aperta: null,
  apri: () => {},
})

/** Sul telefono si vede **un caso alla volta**: quale caso della sezione. `null` sulla pagina larga. */
export const UnCaso = createContext<number | null>(null)

/** Una riga delle prove: la parola, e il dato in una o piu' righe. `tenue` e' cio' che manca. */
export interface Prova {
  nome: string
  righe: readonly ReactNode[]
  tenue?: boolean
}

/** La riga dei frame sotto il nome (tavola v139, `frameL`, 255): pannelli, frame, ore, senza durata. */
export function rigaDeiFrame(
  frames: number,
  secondi?: number,
  senzaDurata = 0,
  pannelli?: number,
): string {
  return [
    pannelli !== undefined && t("unit.panels", { n: numero(pannelli) }),
    t("unit.frames", { n: numero(frames) }),
    secondi !== undefined && !nessunaDurata(secondi, senzaDurata) && oreEMinuti(secondi),
    senzaDurata > 0 && t("unit.untimed", { n: numero(senzaDurata) }),
  ]
    .filter(Boolean)
    .join(" \u00b7 ")
}

/** Le notti nelle prove: una si scrive intera, di piu' una riga per mese (`ago 2025: 12, 13`). */
export function righeDelleNotti(notti: readonly string[]): string[] {
  if (notti.length === 1 && notti[0] !== undefined) return [notte(notti[0])]
  return nottiPerMese(notti).map((m) => `${m.mese}: ${m.giorni}`)
}

/** La durata nelle prove: le ore, anche 0 h, e quanti frame non la dicono (glossario, #141). */
export function provaDellaDurata(secondi: number, senzaDurata: number): Prova {
  if (nessunaDurata(secondi, senzaDurata)) {
    return { nome: maiuscola(t("ui.word.integration")), righe: [t("state.untimed")], tenue: true }
  }
  const righe = [
    oreEMinuti(secondi),
    senzaDurata > 0 && t("unit.untimed", { n: numero(senzaDurata) }),
  ]
  return {
    nome: maiuscola(t("ui.word.integration")),
    righe: [righe.filter(Boolean).join(" \u00b7 ")],
  }
}

/** Il sensore come si legge nelle prove: lati in px, poi il pixel; `null` se i file non lo dicono. */
export function sensore(
  larghi: number | null,
  alti: number | null,
  pixel: number | null,
): string | null {
  if (larghi === null || alti === null) return null
  return [
    `${numero(larghi)} \u00d7 ${numero(alti)} px`,
    pixel !== null && `${numero(pixel)} \u00b5m`,
  ]
    .filter(Boolean)
    .join(" \u00b7 ")
}

/** Una voce di una scelta a risposta: la parola, cosa comporta, se e' scelta, se si puo' scegliere. */
export const voce = (
  sel: boolean,
  l: string,
  on: () => void,
  sub?: string,
  no?: boolean,
): OpzioneScelta => ({
  l,
  sel,
  on,
  ...(sub ? { sub } : {}),
  ...(no ? { no } : {}),
})

// Text key of each answer state, as said on a question's row.
const STATI: Record<
  StatoRisposta,
  "review.state.open" | "review.state.inHand" | "review.state.saved" | "review.state.changed"
> = {
  dare: "review.state.open",
  ora: "review.state.inHand",
  salvata: "review.state.saved",
  cambiata: "review.state.changed",
}

/**
 * Una domanda di *Da confermare* (tavola v139, 51-70): **chiusa** e' una riga (di cosa si parla,
 * la risposta in breve, lo stato, il gesto che la apre); **aperta** e' la scheda con le prove e le
 * parti.
 *
 * - **I controlli esistono solo da aperta**: cio' che la sezione tiene in mano vive nella sezione.
 * - **Il gesto dice di quale riga**: a vista tutti i bottoni si chiamano "Rispondi" o "Cambia".
 */
export function Domanda({
  id,
  voce: chi,
  nome,
  frame,
  prova = [],
  stato,
  era,
  breve,
  detta,
  children,
}: {
  /** Quale domanda e', in tutta la pagina: `sezione:chiave`. */
  id: string
  /** Il nome a parole, per chi ascolta e per il gesto. */
  voce: string
  nome: ReactNode
  /** La riga sotto il nome: `rigaDeiFrame`. */
  frame: string
  prova?: readonly Prova[]
  stato: StatoRisposta
  /** Cosa c'era prima, se la risposta salvata cambia. */
  era?: string | undefined
  /** La risposta in breve, o fra cosa si sceglie. */
  breve: string
  /** `breve` e' una risposta, non l'elenco delle scelte. */
  detta: boolean
  children: ReactNode
}) {
  const { aperta, apri } = useContext(DomandaAperta)
  const tel = useContext(FormatoConf) === "telefono"
  const pillola = <PillolaDi stato={stato} />
  const eraDetta = stato === "cambiata" && era ? t("review.state.was", { era }) : ""

  if (aperta !== id) {
    const parola = t(stato === "dare" ? "action.answer" : "action.change")
    return (
      <div className="al-conf__centro-2 al-interno al-conf__voce">
        <span className="al-colonna al-spazio-1 al-riducibile">
          {/* lo spazio scritto stacca nome e frame per chi legge il testo: in colonna non si vede */}
          <span className="al-testo al-testo--testo al-testo--forte">{nome}</span>{" "}
          <span className="al-testo al-testo--piccolo al-testo--tenue">{frame}</span>
        </span>
        <span
          className="al-conf__blocco-9 al-testo al-testo--testo al-testo--tenue"
          data-fatto={detta ? "true" : undefined}
        >
          {breve}
        </span>
        <span className="al-colonna al-colonna--a-sinistra al-spazio-1">
          {pillola}
          {eraDetta && (
            <span className="al-conf__blocco-10 al-testo al-testo--nota al-testo--tenue">
              {eraDetta}
            </span>
          )}
        </span>
        <a
          href="#"
          role="button"
          onClick={gesto(() => {
            apri(id)
            fuocoSu(id)
          })}
          aria-label={`${parola}: ${chi}`}
          className="al-bottone al-bottone--tenue al-bottone--rovescio al-conf__blocco-11"
        >
          {parola}
        </a>
      </div>
    )
  }
  return (
    <article
      className="al-conf__colonna-16 al-interno"
      aria-label={`${chi}, ${t(STATI[stato])}`}
      data-an="dom"
    >
      <div className="al-colonna al-spazio-2 al-riducibile">
        <div className="al-comune__riga-11">
          <h3
            id={titoloDi(id)}
            tabIndex={-1}
            className={
              tel
                ? "al-conf__blocco-12 al-testo al-testo--forte al-testo--grande"
                : "al-conf__blocco-12 al-testo al-testo--forte al-testo--titolo"
            }
          >
            {nome}
          </h3>
          {pillola}
          {eraDetta && (
            <span className="al-testo al-testo--piccolo al-testo--tenue">{eraDetta}</span>
          )}
        </div>
        <span className="al-testo al-testo--testo al-testo--tenue">{frame}</span>
      </div>
      {prova.length > 0 && (
        <dl className="al-conf__centro-3 al-testo al-testo--testo">
          {prova.map((p) => (
            <Fragment key={p.nome}>
              <dt className="al-testo al-testo--tenue">{p.nome}</dt>
              <dd className="al-conf__colonna-18" data-tenue={p.tenue ? "true" : undefined}>
                {p.righe.map((r, i) => (
                  <span key={i}>{r}</span>
                ))}
              </dd>
            </Fragment>
          ))}
        </dl>
      )}
      {children}
    </article>
  )
}

/** Una parte di una domanda (tavola v139, 56-69): il capo, lo stato se la parte ne ha uno, il resto. */
export function Parte({
  capo,
  stato,
  children,
}: {
  capo: string
  stato?: StatoParte | undefined
  children: ReactNode
}) {
  // the sheet draws the line between two parts (`.al-conf__fin + .al-conf__fin`)
  return (
    <div className="al-conf__fin">
      <span className="al-conf__riga-13">
        <span className="al-testo al-testo--testo al-testo--forte">{capo}</span>
        {stato && <PillolaDi stato={stato} />}
      </span>
      {children}
    </div>
  )
}

/** Le scelte di una parte, a risposta: il gruppo porta il nome della domanda. */
export function Risposte({
  opzioni,
  etichetta,
  multipla = false,
}: {
  opzioni: OpzioneScelta[]
  etichetta: string
  multipla?: boolean
}) {
  return (
    <PillolaScelta
      forma="risposta"
      opzioni={opzioni}
      etichetta={etichetta}
      formato={useContext(FormatoConf)}
      multipla={multipla}
    />
  )
}

/** Un campo da scrivere di una parte. */
export interface CampoConf {
  id: string
  etichetta: string
  valore: string
  onValore: (v: string) => void
  suggerimento?: string
  aiuto?: string
  /** Un numero: la tastiera dei numeri sul telefono. */
  numerico?: boolean
}

/** I campi di una parte (tavola v139, 66): etichetta sopra, aiuto sotto. */
export function Campi({ campi }: { campi: readonly CampoConf[] }) {
  return (
    <div className="al-conf__centro-4">
      {campi.map((f) => (
        <div className="al-colonna al-spazio-2 al-riducibile" key={f.id}>
          <label className="al-testo al-testo--testo al-testo--forte" htmlFor={f.id}>
            {f.etichetta}
          </label>
          <input
            id={f.id}
            value={f.valore}
            onChange={(e) => f.onValore(e.target.value)}
            placeholder={f.suggerimento}
            autoComplete="off"
            spellCheck={false}
            inputMode={f.numerico ? "decimal" : undefined}
            className="al-campo al-conf__blocco-13"
          />
          {f.aiuto && <span className="al-testo al-testo--piccolo al-testo--tenue">{f.aiuto}</span>}
        </div>
      ))}
    </div>
  )
}

/** Le scelte che una risposta apre sotto di se' (tavola v139, 67), col loro titolo se ne hanno uno. */
export function Sotto({
  titolo,
  etichetta,
  opzioni,
  multipla = false,
}: {
  titolo?: string
  etichetta: string
  opzioni: OpzioneScelta[]
  multipla?: boolean
}) {
  return (
    <div className="al-colonna al-spazio-3">
      {titolo && <span className="al-testo al-testo--testo al-testo--forte">{titolo}</span>}
      <Risposte opzioni={opzioni} etichetta={etichetta} multipla={multipla} />
    </div>
  )
}

/** Una nota sotto le scelte (tavola v139, 68). */
export const Nota = ({ children }: { children: ReactNode }) => (
  <span className="al-testo al-testo--piccolo al-testo--tenue" aria-live="polite">
    {children}
  </span>
)
