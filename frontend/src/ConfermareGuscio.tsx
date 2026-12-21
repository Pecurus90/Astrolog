import { type CSSProperties, type ReactNode, createContext, useState } from "react"

import { gesto } from "./componenti/gesto"
import { type Esito, Pillola } from "./componenti/Pillola"
import { RigaElenco } from "./componenti/RigaElenco"
import type { CartaScheletro } from "./componenti/Scheletro"
import { type Formato, Tema } from "./componenti/Tema"
import { type Chiave, numero, t, maiuscola, minuscola } from "./i18n"
import { type QualeSezione, SEZIONI } from "./sezioniDaConfermare"

/** Come sta una risposta: senza, in mano da applicare, salvata, salvata e cambiata in mano. */
export type StatoRisposta = "dare" | "ora" | "salvata" | "cambiata"

// State of an answer from whether one is saved and whether one is in hand.
export function statoDi(salvata: boolean, inMano: boolean): StatoRisposta {
  if (inMano) return salvata ? "cambiata" : "ora"
  return salvata ? "salvata" : "dare"
}

/** Il formato della pagina, per le domande e le sezioni: una casa, non un ascoltatore per riga. */
export const FormatoConf = createContext<Formato>("desktop")

// [T] Da confermare.dc.html `SK` (v139): the skeleton with the page's cards
export const SCHELETRO: Record<Formato, CartaScheletro[]> = {
  desktop: [
    {
      col: "1",
      h: "var(--z-190)",
      blocchi: [
        { h: "var(--s-9)", w: "var(--z-120)" },
        { h: "var(--z-14)" },
        { h: "var(--z-14)", w: "70%" },
      ],
    },
    {
      col: "2",
      h: "var(--z-72)",
      blocchi: [{ riga: [{ h: "var(--z-22)", w: "var(--z-240)" }, t("state.loading")], tra: true }],
    },
    {
      col: "1",
      h: "var(--z-380)",
      blocchi: [
        { h: "var(--z-14)", w: "var(--z-80)" },
        { h: "var(--s-8)" },
        { h: "var(--s-8)" },
        { h: "var(--s-8)" },
        { h: "var(--s-8)" },
      ],
    },
    {
      col: "2",
      h: "var(--z-420)",
      blocchi: [{ h: "var(--z-26)", w: "var(--z-200)" }, { h: "var(--z-56)" }, { flex: "1" }],
    },
  ],
  telefono: [
    {
      h: "var(--z-120)",
      blocchi: [
        { riga: [{ h: "var(--s-8)", w: "var(--z-90)" }, t("state.loading")], tra: true },
        { h: "var(--z-14)" },
      ],
    },
    {
      h: "var(--z-320)",
      blocchi: [
        { h: "var(--z-14)", w: "var(--z-120)" },
        { h: "var(--z-72)" },
        { h: "var(--z-72)" },
        { h: "var(--z-72)" },
      ],
    },
  ],
}

/** The skeleton's grid: the board's two columns on the desktop, one on the phone. */
export const GRIGLIA_SCHELETRO: Record<Formato, string> = {
  desktop: "var(--z-300) minmax(0,1fr)",
  telefono: "minmax(0,1fr)",
}

/** Lo stato di una parte di una domanda: come una risposta, o ancora da indicare. */
export type StatoParte = StatoRisposta | "indicare"

// [T] Da confermare.dc.html `PL` (v139): look and sign of each state, never colour alone
const PILLOLE: Record<StatoParte, { esito: Esito; segno: string }> = {
  indicare: { esito: "contorno", segno: "\u25cb" },
  dare: { esito: "contorno", segno: "\u25cb" },
  ora: { esito: "scelta", segno: "\u25cf" },
  salvata: { esito: "buona", segno: "\u2713" },
  cambiata: { esito: "contorno accento", segno: "\u25d0" },
}

// Text key of "N unanswered / in hand / saved / changed" on a section of the phone's type list.
const TIPI: Record<StatoRisposta, Chiave> = {
  dare: "unit.unanswered",
  ora: "review.type.inHand",
  salvata: "review.type.saved",
  cambiata: "review.type.changed",
}

// [T] Da confermare.dc.html `PL` (v139): the word of each state
const PAROLE: Record<StatoParte, Chiave> = {
  dare: "review.state.open",
  ora: "review.state.inHand",
  salvata: "review.state.saved",
  cambiata: "review.state.changed",
  indicare: "gear.part.toSay",
}

/** La pillola con la parola del suo stato. */
export const PillolaDi = ({ stato }: { stato: StatoParte }) => (
  <PillolaDelloStato stato={stato} testo={t(PAROLE[stato])} />
)

/** The board's pill of an answer state: its look and sign, before the given words. */
function PillolaDelloStato({ stato, testo }: { stato: StatoParte; testo: string }) {
  const p = PILLOLE[stato]
  return <Pillola esito={p.esito} segno={p.segno} testo={testo} />
}

/** Il guscio: a sinistra il conto e l'indice (se ci sono), a destra il resto. */
export function Guscio({
  formato,
  sinistra,
  children,
}: {
  formato: Formato
  sinistra?: ReactNode
  children: ReactNode
}) {
  return (
    <Tema foglio="nuovo">
      {/* one column without the left one: the board's `data-carica` grid */}
      <div
        className="al-conf__centro-1"
        data-formato={formato}
        data-carica={sinistra ? undefined : "true"}
      >
        {sinistra && <div className="al-conf__colonna-1">{sinistra}</div>}
        <div className="al-colonna al-riducibile al-conf__gruppo">{children}</div>
      </div>
    </Tema>
  )
}

/** Il conto vivo, una tacca per domanda. */
export function CartaDelConto({
  conto,
  tacche,
}: {
  conto: number
  tacche: readonly StatoRisposta[]
}) {
  const conRisposta = tacche.filter((x) => x !== "dare").length
  return (
    <section className="al-conf__colonna-2 al-fondo--carta" aria-label={t("review.count.label")}>
      <span className="al-riga al-riga--base al-spazio-4">
        <span
          className="al-testo al-testo--leggero al-testo--compatto al-testo--numero-enorme"
          data-an="conto"
        >
          {numero(conto)}
        </span>
        <span className="al-testo al-testo--grande">{minuscola(t("nav.review"))}</span>
      </span>
      {tacche.length > 0 && (
        <span
          className="al-riga al-riga--estesa al-a-capo al-spazio-1"
          role="img"
          aria-label={t("review.ticks", { k: numero(conRisposta), n: numero(tacche.length) })}
        >
          {tacche.map((x, i) => (
            <span key={i} className="al-conf__blocco-2" data-st={x} />
          ))}
        </span>
      )}
    </section>
  )
}

/** One entry of the desktop section index: which section, how many wait, whether it is open. */
export interface VoceIndice {
  sezione: QualeSezione
  aspettano: number
  corrente: boolean
  /** Decido dopo: closed by a gesture, not by answers (board v139 `indice`, 288). */
  rimandata?: boolean
}

/** L'indice delle sezioni: quante aspettano, e la corrente. Spento mentre Applica lavora. */
export function Indice({
  voci,
  ferma,
  onVai,
}: {
  voci: readonly VoceIndice[]
  ferma: boolean
  onVai: (s: QualeSezione) => void
}) {
  return (
    <nav
      className="al-conf__colonna-3 al-dissolvenza al-fondo--carta"
      aria-labelledby="conf-indice"
      aria-disabled={ferma ? "true" : undefined}
      inert={ferma}
    >
      <span
        className="al-conf__blocco-3 al-testo al-testo--piccolo al-testo--tenue"
        id="conf-indice"
      >
        {t("review.index")}
      </span>
      <ol className="al-passi">
        {voci.map((v) => (
          <li key={v.sezione}>
            <RigaElenco
              a={`#${SEZIONI[v.sezione].ancora}`}
              attiva={v.corrente}
              numero={v.aspettano ? numero(v.aspettano) : "\u2713"}
              titolo={maiuscola(t(SEZIONI[v.sezione].titolo))}
              info={
                v.rimandata
                  ? t("review.projects.closed")
                  : v.aspettano
                    ? t("unit.unanswered", { n: numero(v.aspettano) })
                    : t("review.index.done")
              }
              onScegli={(e) => {
                e.preventDefault()
                onVai(v.sezione)
              }}
            />
          </li>
        ))}
      </ol>
    </nav>
  )
}

/** Il piede: quante modifiche partono, l'avviso dell'unione, Applica. */
export function Piede({
  inMano,
  unisce,
  ferma,
  formato,
  onApplica,
}: {
  inMano: number
  unisce: boolean
  ferma: boolean
  formato: Formato
  onApplica: () => void
}) {
  const [avvisoAperto, setAvvisoAperto] = useState(false)
  const tel = formato === "telefono"
  const spento = ferma || inMano === 0
  const testoUnione = tel && unisce && avvisoAperto
  const unione = (
    <>
      <b className="al-testo al-testo--forte">{t("review.merge.warning")}</b>{" "}
      {t("review.merge.warning.rest")}
    </>
  )
  return (
    <div
      className="al-conf__riga-17 al-ombra-2 al-fondo--carta"
      role="region"
      aria-label={t("review.inHand.label")}
      data-unione={testoUnione ? "true" : undefined}
    >
      <p className="al-conf__riga-18" aria-live="polite">
        <span
          className="al-testo al-testo--leggero al-testo--compatto al-testo--titolo-grande"
          data-an="piede"
        >
          {numero(inMano)}
        </span>
        <span className="al-testo al-testo--testo al-testo--di-fila">
          {tel ? t("review.state.inHand") : t("review.inHand.word", { n: inMano })}
        </span>
      </p>
      {tel && unisce && (
        <a
          className="al-bottone al-bottone--tenue al-bottone--icona"
          href="#"
          role="button"
          aria-expanded={avvisoAperto ? "true" : "false"}
          aria-label={`${t("review.merge.warning")} ${t("review.merge.show")}`}
          onClick={gesto(() => setAvvisoAperto(!avvisoAperto))}
        >
          <span className="al-segno al-segno--avviso" aria-hidden="true">
            !
          </span>
        </a>
      )}
      {!tel && unisce && (
        <span className="al-conf__riga-19 al-testo al-testo--testo">
          <span className="al-segno al-segno--avviso" aria-hidden="true">
            !
          </span>
          <span>{unione}</span>
        </span>
      )}
      <span className="al-conf__blocco-17" />
      <a
        className="al-bottone al-bottone--pieno"
        href="#"
        role="button"
        aria-disabled={spento ? "true" : undefined}
        aria-busy={ferma ? "true" : undefined}
        onClick={gesto(() => {
          if (!spento) onApplica()
        })}
      >
        {ferma && <span className="al-in-corso" aria-hidden="true" />}
        {ferma ? t("review.applying") : t("action.apply")}
      </a>
      {testoUnione && <p className="al-conf__blocco-18 al-testo al-testo--testo">{unione}</p>}
    </div>
  )
}

/** L'esito dell'Applica: fatto (si chiude) o rifiutato col motivo. */
export function Esito({
  segno,
  titolo,
  testo,
  onChiudi,
}: {
  segno: "\u2713" | "!"
  titolo: string
  testo: string
  onChiudi?: () => void
}) {
  return (
    // un rifiuto annulla tutte le risposte: si annuncia subito, non quando capita
    <div
      className="al-conf__riga-4 al-fondo--carta"
      role={segno === "!" ? "alert" : "status"}
      data-an="esito"
    >
      {/* the board's round is the good one for both: a refusal takes the warning round */}
      <span
        className={
          segno === "!"
            ? "al-segno al-segno--avviso"
            : "al-comune__tondo-2 al-testo al-testo--medio al-testo--forte al-conf__ok"
        }
        aria-hidden="true"
      >
        {segno}
      </span>
      <span className="al-conf__colonna-7">
        <b className="al-testo al-testo--medio al-testo--forte">{titolo}</b>
        {testo && <span className="al-testo al-testo--testo al-testo--tenue">{testo}</span>}
      </span>
      {onChiudi && (
        <a
          href="#"
          role="button"
          onClick={gesto(onChiudi)}
          className="al-bottone al-bottone--contorno"
        >
          {t("action.close")}
        </a>
      )}
    </div>
  )
}

/** Una sezione con tutte le risposte, chiusa in una riga: porta l'ancora, l'indice arriva qui. */
export function SezioneChiusa({
  sezione,
  inMano,
  salvate,
  pillola,
  onRiapri,
}: {
  sezione: QualeSezione
  inMano: number
  salvate: number
  /** Al posto del conto: una sezione chiusa da un gesto, non dalle risposte (Decido dopo). */
  pillola?: string | undefined
  onRiapri: () => void
}) {
  const nome = maiuscola(t(SEZIONI[sezione].titolo))
  return (
    <div className="al-conf__riga-9 al-fondo--carta" id={SEZIONI[sezione].ancora}>
      <h2 className="al-conf__blocco-7 al-testo al-testo--grande al-testo--forte">{nome}</h2>
      <PillolaDelloStato
        // Decido dopo is no answer: the board's "senza risposta" pill (v139, 270)
        stato={inMano > 0 ? "ora" : pillola ? "dare" : "salvata"}
        testo={
          pillola ??
          (inMano > 0
            ? t("review.closed.inHand", { n: numero(inMano) })
            : t("review.closed.saved", { n: numero(salvate) }))
        }
      />
      <a
        className="al-bottone al-bottone--contorno al-conf__riga-10"
        href="#"
        role="button"
        aria-label={`${t("action.reopen")}: ${nome}`}
        onClick={gesto(onRiapri)}
      >
        {t("action.reopen")}
      </a>
    </div>
  )
}

/** One question type on the phone's list: its section and how many cards are in each state. */
export interface VoceTipo {
  sezione: QualeSezione
  stati: readonly { stato: StatoRisposta; n: number }[]
}

/** Il telefono, prima di un caso: i tipi di domanda coi loro stati. */
export function TipiDiDomanda({
  voci,
  ferma,
  onTipo,
}: {
  voci: readonly VoceTipo[]
  ferma: boolean
  onTipo: (s: QualeSezione) => void
}) {
  return (
    <section
      className="al-conf__colonna-8 al-fondo--carta"
      aria-labelledby="conf-tipi"
      aria-disabled={ferma ? "true" : undefined}
      inert={ferma}
    >
      <span
        className="al-comune__blocco-14 al-testo al-testo--piccolo al-testo--tenue"
        id="conf-tipi"
      >
        {t("review.types")}
      </span>
      <ul className="al-comune__colonna-6">
        {voci.map((v) => (
          <li key={v.sezione}>
            <a
              className="al-conf__colonna-10 al-interno"
              href="#"
              onClick={gesto(() => onTipo(v.sezione))}
            >
              <span className="al-riga al-spazio-3">
                <span className="al-flessibile al-testo al-testo--medio al-testo--forte">
                  {maiuscola(t(SEZIONI[v.sezione].titolo))}
                </span>
                <span
                  aria-hidden="true"
                  className="al-conf__vai al-fondo--carta-2 al-testo al-testo--testo al-testo--pieno"
                >
                  {"\u2197"}
                </span>
              </span>
              <span className="al-riga al-riga--estesa al-a-capo al-spazio-2">
                {v.stati.map((x) => (
                  <PillolaDelloStato
                    key={x.stato}
                    stato={x.stato}
                    testo={t(TIPI[x.stato], { n: numero(x.n) })}
                  />
                ))}
              </span>
            </a>
          </li>
        ))}
      </ul>
    </section>
  )
}

/** Domanda prima e Domanda dopo, sempre tutti e due: ai bordi spenti. */
export function CasoAccanto({ k, n, onVai }: { k: number; n: number; onVai: (j: number) => void }) {
  const gestoVerso = (j: number, chiave: Chiave) => {
    const fuori = j < 0 || j >= n
    return (
      <a
        href="#"
        role="button"
        aria-disabled={fuori ? "true" : undefined}
        onClick={gesto(() => {
          if (!fuori) onVai(j)
        })}
        className="al-bottone al-bottone--tenue al-bottone--rovescio al-bottone--blocco al-opacita"
        style={{ "--opacita": fuori ? ".4" : "1" } as CSSProperties}
      >
        {t(chiave)}
      </a>
    )
  }
  return (
    <div className="al-comune__griglia-1">
      {gestoVerso(k - 1, "review.phone.before")}
      {gestoVerso(k + 1, "review.phone.after")}
    </div>
  )
}
