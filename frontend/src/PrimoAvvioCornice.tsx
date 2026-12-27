import type { ReactNode } from "react"
import { useId } from "react"

import { Avviso } from "./componenti/Avviso"
import { useFormato } from "./componenti/formato"
import { gesto } from "./componenti/gesto"
import { Pillola } from "./componenti/Pillola"
import { Scheletro } from "./componenti/Scheletro"
import { type Formato, Tema } from "./componenti/Tema"
import { numero, t } from "./i18n"

/** How a step stands: given, skipped, the one on screen, still to come. */
export type Tappa = "fatto" | "saltato" | "ora" | "dopo"

// the board's Segno piece per state (`SEG`): given, skipped, here, later, to look at
const SEGNI = {
  fatto: "al-segno--buona",
  saltato: "al-segno--neutra",
  ora: "al-segno--neutra al-segno--anello",
  dopo: "al-segno--neutra",
  avviso: "al-segno--avviso",
} as const

/** The board's Segno (`sg`): word or number inside, and never the colour alone. */
export function Segno({ tappa, n = 0 }: { tappa: Tappa | "avviso"; n?: number }) {
  const testo =
    tappa === "fatto"
      ? "✓" // glifo-ok: segno della tavola
      : tappa === "saltato"
        ? "–" // glifo-ok: segno della tavola
        : tappa === "avviso"
          ? "!"
          : String(n)
  return (
    <span className={`al-segno ${SEGNI[tappa]}`} aria-hidden="true">
      {testo}
    </span>
  )
}

// button style classes of a first-run command: full, muted, inverted, outline, plain word
const VERSO = {
  pieno: "al-bottone--pieno",
  tenue: "al-bottone--tenue",
  rovescio: "al-bottone--tenue al-bottone--rovescio",
  contorno: "al-bottone--contorno",
  testo: "al-bottone--testo",
} as const

/** A command of the board (`B`): a `<a role="button">`, its spinner and word while it works. */
export function Comando({
  testo,
  verso,
  spento = false,
  occupato,
  etichetta,
  onClick,
}: {
  testo: string
  verso: keyof typeof VERSO
  spento?: boolean
  /** The word while it works ("Ripristino..."); set, the command is busy. */
  occupato?: string | undefined
  /** The spoken name, when the word alone does not say which (Apri, Seleziona). */
  etichetta?: string
  onClick: () => void
}) {
  return (
    <a
      href="#"
      role="button"
      aria-label={etichetta}
      aria-disabled={spento ? "true" : undefined}
      aria-busy={occupato ? "true" : undefined}
      onClick={gesto(() => {
        if (!spento && !occupato) onClick()
      })}
      className={`al-bottone ${VERSO[verso]} al-fisso`}
    >
      {occupato && <span className="al-in-corso" aria-hidden="true" />}
      {occupato ?? testo}
    </a>
  )
}

/** One step in the side list: its name, how it stands, and its number. */
export interface Passo {
  nome: string
  tappa: Tappa
}

// spoken word of each first-run step state: done, skipped, here, later
const PAROLA: Record<
  Tappa,
  "ui.word.done" | "wizard.mark.skipped" | "wizard.mark.here" | "ui.word.todo"
> = {
  fatto: "ui.word.done",
  saltato: "wizard.mark.skipped",
  ora: "wizard.mark.here",
  dopo: "ui.word.todo",
}

// first-run step list with "step n of total": signs on a thread on the phone, a list on desktop
function Tappe({ passi, formato }: { passi: readonly Passo[]; formato: Formato }) {
  const corrente = passi.findIndex((p) => p.tappa === "ora")
  const quanti =
    corrente >= 0 ? t("wizard.passo", { n: numero(corrente + 1), tot: numero(passi.length) }) : ""
  const etichetta = (p: Passo) => `${p.nome}, ${t(PAROLA[p.tappa])}`
  const attuale = (p: Passo) => (p.tappa === "ora" ? "step" : undefined)
  if (formato === "telefono")
    return (
      <div className="al-colonna al-spazio-3">
        <ol className="al-avvio__riga-2" aria-label={t("wizard.steps")}>
          {passi.map((p, j) => (
            <li
              key={p.nome}
              className="al-riga al-riducibile al-avvio__blocco-1"
              aria-current={attuale(p)}
              aria-label={etichetta(p)}
              data-linea={String(j > 0)}
            >
              <span
                className="al-avvio__riquadro-1 al-fondo--linea"
                aria-hidden="true"
                data-mostra={String(j > 0)}
              />
              <Segno tappa={p.tappa} n={j + 1} />
            </li>
          ))}
        </ol>
        {quanti && (
          <span className="al-testo al-testo--testo">
            <b className="al-testo al-testo--forte">{quanti}</b>
            <span className="al-testo al-testo--tenue">
              {` · ${passi[corrente]!.nome}` /* glifo-ok: punto della tavola */}
            </span>
          </span>
        )}
      </div>
    )
  return (
    <div className="al-colonna al-spazio-3">
      {quanti && (
        <span className="al-avvio__blocco-2 al-testo al-testo--piccolo al-testo--tenue">
          {quanti}
        </span>
      )}
      <ol className="al-passi" aria-label={t("wizard.steps")}>
        {passi.map((p, j) => (
          <li
            key={p.nome}
            className="al-passi__passo al-avvio__riga-1"
            aria-current={attuale(p)}
            aria-label={etichetta(p)}
          >
            <Segno tappa={p.tappa} n={j + 1} />
            <span className="al-comune__colonna-1">
              <span
                className="al-testo al-testo--testo al-avvio__nome al-testo--pieno"
                data-stato={p.tappa}
              >
                {p.nome}
              </span>
              {(p.tappa === "fatto" || p.tappa === "saltato") && (
                <span className="al-testo al-testo--nota al-testo--tenue">
                  {t(PAROLA[p.tappa])}
                </span>
              )}
            </span>
          </li>
        ))}
      </ol>
    </div>
  )
}

/** The page of the first run: the board's root, the saved theme, no frame around it. */
export function Fondo({ formato, children }: { formato: Formato; children: ReactNode }) {
  return (
    <Tema>
      <div
        className="al-avvio__colonna-1 al-carattere al-tinta--testo al-fondo--telaio"
        data-screen-label={t("wizard.title")}
        data-formato={formato}
      >
        {children}
      </div>
    </Tema>
  )
}

/** Settings still unread (`appCar`): the board's skeleton, inside the first run's page. */
export function AvvioInAttesa() {
  const formato = useFormato()
  return (
    <Fondo formato={formato}>
      <div className="al-avvio__contenitore">
        <Scheletro
          formato={formato}
          griglia="minmax(0,1fr)"
          // [T] Primo avvio.dc.html `appSk` (186), one column as the board's line 16
          carte={[
            { h: "120px", blocchi: [{ h: "32px", w: "50%" }, t("state.loading")] },
            { h: "280px", blocchi: [{ h: "28px", w: "40%" }, { flex: "1" }] },
          ]}
        />
      </div>
    </Fondo>
  )
}

/** Settings that do not answer (`appErr`): nothing is guessed, and the retry is there. */
export function AvvioNonRisponde({ onRiprova }: { onRiprova: () => void }) {
  return (
    <AvvisoDiAvvio
      titolo={t("state.unreachable")}
      testo={t("wizard.unreachable.text")}
      azione={t("action.retry")}
      onAzione={onRiprova}
    />
  )
}

/** A page notice in the first start's frame (`appErr`): its margins, not the edges of the window. */
export function AvvisoDiAvvio({
  titolo,
  testo,
  azione,
  onAzione,
}: {
  titolo: string
  testo: string
  azione: string
  onAzione: () => void
}) {
  const formato = useFormato()
  return (
    <Fondo formato={formato}>
      <div className="al-avvio__contenitore">
        <Avviso
          tipo="pagina"
          formato={formato}
          segno="!"
          titolo={titolo}
          testo={testo}
          azione={azione}
          onAzione={onAzione}
        />
      </div>
    </Fondo>
  )
}

/** The ASTAP step's pill in the title (`pastiglia`): found, or what is still missing. */
export interface Pastiglia {
  testo: string
  buono: boolean
}

/** The step card's head: its name, ASTAP's pill beside it, and why the app asks. */
function TestaDelPasso({
  id,
  tel,
  titolo,
  pastiglia,
  perche,
}: {
  id: string
  tel: boolean
  titolo: string
  pastiglia?: Pastiglia | undefined
  perche?: string | undefined
}) {
  return (
    <header className="al-colonna al-spazio-3">
      <h2
        className={`al-avvio__riga-4 al-testo al-testo--forte ${tel ? "al-testo--titolo" : "al-testo--titolo-grande"}`}
        id={id}
      >
        <span>{titolo}</span>
        {pastiglia && (
          <Pillola
            esito={pastiglia.buono ? "buona" : "incerta"}
            segno={pastiglia.buono ? "✓" : "!"} // glifo-ok: segno della tavola
            testo={pastiglia.testo}
          />
        )}
      </h2>
      {perche && (
        <p className="al-avvio__blocco-3 al-testo al-testo--testo al-testo--tenue">{perche}</p>
      )}
    </header>
  )
}

/**
 * The first run's frame (tavola v139 `Primo avvio`): title and steps on the side, the step in a
 * card with its name and reason, the gestures at the card's foot or, on the phone, in a bar.
 */
export function CorniceAvvio({
  passi,
  titolo,
  pastiglia,
  perche,
  gesti,
  children,
}: {
  /** The side list; none for the backup's question, which comes before the steps. */
  passi?: readonly Passo[]
  titolo: string
  pastiglia?: Pastiglia | undefined
  perche?: string | undefined
  gesti?: ReactNode
  children: ReactNode
}) {
  const formato = useFormato()
  const tel = formato === "telefono"
  const idTitolo = useId()
  return (
    <Fondo formato={formato}>
      <main className="al-avvio__centro-1">
        <div className="al-avvio__colonna-2">
          <div className="al-colonna al-spazio-2">
            <h1 className="al-titolo-pagina">{t("wizard.title")}</h1>
            <p className="al-testo al-testo--testo al-testo--tenue">{t("wizard.reassure")}</p>
          </div>
          {passi && <Tappe passi={passi} formato={formato} />}
        </div>

        <section className="al-avvio__colonna-8 al-fondo--carta" aria-labelledby={idTitolo}>
          <TestaDelPasso
            id={idTitolo}
            tel={tel}
            titolo={titolo}
            pastiglia={pastiglia}
            perche={perche}
          />
          {children}
          {gesti && !tel && <div className="al-avvio__riga-16 al-separato">{gesti}</div>}
        </section>
      </main>
      {gesti && tel && (
        <div className="al-avvio__riga-18 al-fondo--carta al-separato al-separato--riga">
          {gesti}
        </div>
      )}
    </Fondo>
  )
}

/** A field of the board (`F`): label, input, the reason under it once there is one. */
export function CampoAvvio({
  id,
  etichetta,
  valore,
  onScrivi,
  onLascia,
  segnaposto = "",
  errore,
  dopo,
  aiuto,
  tipo = "text",
  completa = "off",
}: {
  id: string
  etichetta: string
  valore: string
  onScrivi: (v: string) => void
  onLascia?: () => void
  segnaposto?: string
  errore?: string | undefined
  /** The command on the same row (Cerca, Verifica). */
  dopo?: ReactNode
  aiuto?: string | undefined
  tipo?: "text" | "password"
  /** What the browser may fill in (`autocomplete`): the login's fields say it. */
  completa?: string
}) {
  return (
    <div className="al-colonna al-spazio-2 al-riducibile">
      <label className="al-testo al-testo--testo al-testo--forte" htmlFor={id}>
        {etichetta}
      </label>
      {/* a password's own gesture is a word: it stays beside its field on a phone too */}
      <div
        className={`al-riga al-spazio-3 al-riducibile ${completa.endsWith("password") ? "" : "al-a-capo"}`}
      >
        <input
          id={id}
          type={tipo}
          className="al-campo al-avvio__blocco-6"
          value={valore}
          onChange={(e) => onScrivi(e.target.value)}
          onBlur={onLascia}
          placeholder={segnaposto}
          aria-invalid={errore ? "true" : "false"}
          aria-describedby={`${id}-e`}
          autoComplete={completa}
          autoCapitalize={completa === "off" ? undefined : "none"}
          spellCheck={false}
        />
        {dopo}
      </div>
      {errore && (
        <span
          className="al-avvio__riga-7 al-interlinea-ampia al-tinta--non-adatto-testo"
          id={`${id}-e`}
        >
          <b aria-hidden="true">!</b>
          {errore}
        </span>
      )}
      {aiuto !== undefined && (
        <span className="al-testo al-testo--piccolo al-testo--tenue">{aiuto}</span>
      )}
    </div>
  )
}

/** A group of a step (`al-conf__fin`, `al-avvio__colonna-15`): its bold name, then its parts. */
export function Gruppo({
  nome,
  nota,
  separato = false,
  children,
}: {
  nome: string
  /** The line under the name ("Si scrivono anche senza rete."). */
  nota?: string
  separato?: boolean
  children: ReactNode
}) {
  const titolo = <span className="al-testo al-testo--testo al-testo--forte">{nome}</span>
  return (
    <div className={separato ? "al-avvio__colonna-15 al-separato" : "al-conf__fin"}>
      {nota ? (
        <span className="al-colonna al-spazio-1">
          {titolo}
          <span className="al-testo al-testo--piccolo al-testo--tenue">{nota}</span>
        </span>
      ) : (
        titolo
      )}
      {children}
    </div>
  )
}
