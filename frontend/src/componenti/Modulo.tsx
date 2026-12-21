import { type CSSProperties, type ReactNode, useId } from "react"

import { gesto } from "./gesto"
import { Icona } from "./Icona"
import { Pillola } from "./Pillola"
import type { TintaDelFiltro } from "./PillolaScelta"
import { type Formato, Tema, useTema } from "./Tema"
import { t, maiuscola } from "../i18n"

/** A warning line under the blocks (`m.righe`), also the line atop the search results. */
export interface RigaDelModulo {
  segno: string
  testo: string
  avviso?: boolean
}

/** A kind of a new form: its word and its sprite icon's name (`m.tipi`, `m.tipo`). */
export interface TipoDelModulo {
  l: string
  icona: string
}

/**
 * Il **Modulo** della consegna (v139 `componenti/Modulo`): titolo, i campi, l'errore, Salva e
 * Annulla col perche' accanto quando Salva e' spento. `dentro` e' quello aperto in una carta;
 * senza, quello in testa alla pagina. Sul telefono la riga dei bottoni resta attaccata al fondo.
 *
 * `blocchi`: i figli sono gia' `BloccoDelModulo`; senza, un blocco solo senza titolo. `elimina`
 * sta in fondo, sotto i bottoni. Un modulo nuovo sceglie prima il tipo a tasselli (`tipi`), poi lo
 * dice con "Cambia" (`tipo`).
 */
export function Modulo(props: PropsDelModulo) {
  return (
    // used by pages still on the old sheet too: its own ground is the new one
    <Tema foglio="nuovo">
      <Corpo {...props} />
    </Tema>
  )
}

/** What the Modulo takes: title, format, its blocks and rows, Salva, Annulla, Elimina. */
export interface PropsDelModulo {
  titolo: string
  formato: Formato
  dentro?: boolean
  disco?: TintaDelFiltro
  /** A new form with no kind yet: the tiles to choose it. */
  tipi?: (TipoDelModulo & { on: () => void })[]
  /** The kind chosen, said with "Cambia". */
  tipo?: TipoDelModulo & { onCambia: () => void }
  blocchi?: boolean
  righe?: RigaDelModulo[]
  /** The refusal, already in words. */
  errore?: string | null
  /** Null: the form only cancels (nothing to save, "aggiungine uno"). */
  salva: { onSalva: () => void; occupato: boolean; spento: boolean } | null
  onAnnulla: () => void
  /** Why Salva is off. */
  perche?: string
  elimina?: ReactNode
  /** None while the kind is still to choose. */
  children?: ReactNode
}

// The board's title size: the page's top on desktop, the top on the phone, or inside a card.
const TITOLO = {
  pagina: "al-testo al-testo--titolo-grande al-testo--forte",
  telefono: "al-testo al-testo--titolo al-testo--forte",
  dentro: "al-testo al-testo--grande al-testo--forte",
} as const

// [T] Modulo.dc.html: the form itself, inside the nearest theme.
function Corpo({
  titolo,
  formato,
  dentro = false,
  disco,
  tipi,
  tipo,
  blocchi = false,
  righe = [],
  errore,
  salva,
  onAnnulla,
  perche,
  elimina,
  children,
}: PropsDelModulo) {
  const { modo, accento } = useTema()
  // [T] Attrezzatura.dc.html `modulo` (222): the tiles' ground, card 2 on top, card inside
  const sotto = dentro ? "var(--carta)" : "var(--carta-2)"
  return (
    <div className="al-riquadro__riga" data-modo={modo} data-accento={accento}>
      <section
        className="al-c-carta__blocco-1 al-c-modulo__colonna-1"
        role="group"
        aria-label={titolo}
        data-ctx={dentro ? "dentro" : "pagina"}
        data-formato={formato}
        data-schema={modo}
      >
        <Testa titolo={titolo} disco={disco} sotto={sotto} dentro={dentro} formato={formato} />
        {tipi && <Tipi tipi={tipi} sotto={sotto} />}
        {tipo && <TipoScelto tipo={tipo} />}
        <Blocchi blocchi={blocchi}>{children}</Blocchi>
        <Righe righe={righe} errore={errore} />
        <Piede salva={salva} onAnnulla={onAnnulla} perche={perche} />
        {elimina}
      </section>
    </div>
  )
}

// The title, with a filter's colour beside it; its size by place and format.
function Testa({
  titolo,
  disco,
  sotto,
  dentro,
  formato,
}: {
  titolo: string
  disco: TintaDelFiltro | undefined
  sotto: string
  dentro: boolean
  formato: Formato
}) {
  const testa = dentro ? TITOLO.dentro : formato === "telefono" ? TITOLO.telefono : TITOLO.pagina
  return (
    <div className="al-riga al-spazio-4 al-riducibile">
      {disco && <Disco disco={disco} sotto={sotto} />}
      <h2 className={`al-c-modulo__blocco-2 ${testa}`}>{titolo}</h2>
    </div>
  )
}

// The tiles to choose a new form's kind (`m.tipi`).
function Tipi({ tipi, sotto }: { tipi: NonNullable<PropsDelModulo["tipi"]>; sotto: string }) {
  const idTipo = useId()
  return (
    <div className="al-comune__colonna-10">
      <span className="al-testo al-testo--testo al-testo--forte" id={idTipo}>
        {maiuscola(t("ui.word.type"))}
      </span>
      <div
        className="al-comune__centro-3 al-c-modulo__tipi"
        role="radiogroup"
        aria-labelledby={idTipo}
      >
        {tipi.map((x) => (
          <a
            key={x.l}
            className="al-c-modulo__colonna-3 al-sfondo"
            href="#"
            role="radio"
            aria-checked="false"
            onClick={gesto(x.on)}
            style={{ "--sfondo": sotto } as CSSProperties}
          >
            <Icona nome={x.icona} classe="al-icona--grande" />
            <span className="al-testo al-testo--piccolo al-testo--forte">{x.l}</span>
          </a>
        ))}
      </div>
    </div>
  )
}

// Salva with its spinner, Annulla, and why Salva is off (`riga-9`).
function Piede({
  salva,
  onAnnulla,
  perche,
}: {
  salva: PropsDelModulo["salva"]
  onAnnulla: () => void
  perche: string | undefined
}) {
  return (
    <div className="al-c-modulo__riga-9">
      {salva && <Salva salva={salva} />}
      <a
        href="#"
        role="button"
        onClick={gesto(onAnnulla)}
        className="al-bottone al-bottone--contorno"
      >
        {t("action.cancel")}
      </a>
      {perche && (
        <span
          className="al-c-modulo__blocco-7 al-testo al-testo--testo al-testo--tenue"
          aria-live="polite"
        >
          {perche}
        </span>
      )}
    </div>
  )
}

// A filter's colour beside the title, on the tiles' ground.
function Disco({ disco, sotto }: { disco: TintaDelFiltro; sotto: string }) {
  return (
    <span
      className="al-c-modulo__centro-1 al-sfondo"
      aria-hidden="true"
      style={{ "--sfondo": sotto } as CSSProperties}
    >
      <span
        className="al-c-modulo__tondo-1 al-c-modulo__blocco-3 al-sfondo"
        style={
          {
            "--sfondo": disco.fondo,
            "--modulo-border": disco.bordo ?? "0",
          } as CSSProperties
        }
      />
    </span>
  )
}

// The warning lines under the blocks, then the refusal with its "!".
function Righe({ righe, errore }: { righe: RigaDelModulo[]; errore: string | null | undefined }) {
  return (
    <>
      {righe.map((r) => (
        <div
          key={r.testo}
          className="al-riga al-riga--in-alto al-spazio-3 al-testo al-testo--testo"
        >
          <span
            className="al-c-modulo__tondo-2 al-testo al-testo--nota al-testo--forte al-c-modulo__blocco-10 al-sfondo al-colore"
            aria-hidden="true"
            style={
              {
                "--sfondo": r.avviso ? "var(--avviso)" : "transparent",
                "--colore": r.avviso ? "var(--avviso-testo)" : "var(--testo)",
                "--modulo-border": r.avviso ? "0" : "var(--z-1-5) solid var(--accento)",
              } as CSSProperties
            }
          >
            {r.segno}
          </span>
          <span className="al-comune__blocco-5">{r.testo}</span>
        </div>
      ))}
      {errore && (
        <div
          className="al-riga al-riga--in-alto al-spazio-3 al-testo al-testo--testo al-testo--forte"
          role="alert"
        >
          <span className="al-segno al-segno--avviso" aria-hidden="true">
            !
          </span>
          <span className="al-comune__blocco-5">{errore}</span>
        </div>
      )}
    </>
  )
}

// Salva: off says why beside it, busy turns and does not fade.
function Salva({ salva }: { salva: NonNullable<PropsDelModulo["salva"]> }) {
  const spento = salva.spento || salva.occupato
  return (
    <a
      href="#"
      role="button"
      aria-disabled={spento ? "true" : undefined}
      aria-busy={salva.occupato ? "true" : undefined}
      onClick={gesto(() => {
        if (!spento) salva.onSalva()
      })}
      className="al-bottone al-bottone--pieno al-opacita"
      style={{ "--opacita": spento && !salva.occupato ? 0.45 : 1 } as CSSProperties}
    >
      {salva.occupato && <span className="al-in-corso" aria-hidden="true" />}
      {t(salva.occupato ? "state.saving" : "action.save")}
    </a>
  )
}

// The kind chosen, said with "Cambia" (`m.tipo`).
function TipoScelto({ tipo }: { tipo: NonNullable<PropsDelModulo["tipo"]> }) {
  return (
    <div className="al-tessera al-tessera--riga">
      <Icona nome={tipo.icona} classe="al-icona--grande" />
      <span className="al-flessibile al-riducibile al-testo al-testo--testo">
        {maiuscola(t("ui.word.type"))}: <b className="al-testo al-testo--forte">{tipo.l}</b>
      </span>
      <a
        href="#"
        role="button"
        onClick={gesto(tipo.onCambia)}
        className="al-bottone al-bottone--contorno"
      >
        {t("action.change")}
      </a>
    </div>
  )
}

// The form's blocks; without titles, one block that is always open. None while the kind is open.
function Blocchi({ blocchi, children }: { blocchi: boolean; children: ReactNode }) {
  if (children === null || children === undefined || children === false) return null
  return (
    <div className="al-c-modulo__centro-3 al-c-modulo__blocchi">
      {blocchi ? children : <BloccoSenzaTitolo>{children}</BloccoSenzaTitolo>}
    </div>
  )
}

/** A block without a title, always open: the board's `blocco` with no `titolo`. */
export function BloccoSenzaTitolo({ children }: { children: ReactNode }) {
  return (
    <section className="al-c-modulo__colonna-4">
      <div className="al-c-modulo__griglia-1">{children}</div>
    </section>
  )
}

/**
 * Un blocco del Modulo col titolo e il riassunto ("3 di 4 scritti"). Sul telefono si piega: aperto
 * il primo, gli altri si aprono toccando il titolo; sul desktop restano aperti (tavola `blocco`).
 */
export function BloccoDelModulo({
  titolo,
  riassunto,
  formato,
  aperto,
  onApri,
  children,
}: {
  titolo: string
  riassunto: string
  formato: Formato
  /** On the phone one block at a time (board `passo`): the form says which. */
  aperto: boolean
  onApri: (si: boolean) => void
  children: ReactNode
}) {
  const fisso = formato !== "telefono"
  const visto = fisso || aperto
  return (
    <section className="al-c-modulo__colonna-4 al-separato">
      <h3 className="al-c-modulo__testo-4">
        <button
          className="al-c-modulo__riga-3 al-senza-bordo al-c-modulo__blocco-8"
          type="button"
          aria-expanded={visto ? "true" : "false"}
          onClick={() => onApri(!aperto)}
          disabled={fisso}
        >
          <span className="al-c-modulo__riga-4">
            <span className="al-testo al-testo--testo al-testo--forte">{titolo}</span>
            <span className="al-testo al-testo--piccolo al-testo--tenue">{riassunto}</span>
          </span>
          {!fisso && <Icona nome={visto ? "su" : "giu"} />}
        </button>
      </h3>
      {visto && <div className="al-c-modulo__griglia-1">{children}</div>}
    </section>
  )
}

/** Un campo del Modulo: l'etichetta col suo controllo; `largo` prende la riga intera. `origine`:
 *  "dai file", "inserito" o "calcolato" accanto all'etichetta. */
export function CampoDelModulo({
  id,
  etichetta,
  largo = false,
  origine,
  children,
}: {
  id: string
  etichetta: string
  largo?: boolean
  origine?: string | undefined
  children: ReactNode
}) {
  return (
    <div
      className="al-colonna al-spazio-2 al-riducibile al-c-modulo__blocco-9"
      data-largo={largo ? "intera" : undefined}
    >
      {etichetta && (
        <span className="al-c-modulo__riga-5">
          <label className="al-testo al-testo--testo al-testo--forte" htmlFor={id} id={`${id}-l`}>
            {etichetta}
          </label>
          {origine && <Pillola esito="contorno" dimensione="piccola" testo={origine} />}
        </span>
      )}
      {children}
    </div>
  )
}

/** Un valore che il Modulo non chiede: lo calcola il backend; senza i dati, cosa manca. */
export function CalcolatoDelModulo({
  id,
  etichetta,
  valore,
  manca,
}: {
  id: string
  etichetta: string
  valore: string | null
  manca: string
}) {
  return (
    <CampoDelModulo id={id} etichetta={etichetta} origine={t("gear.form.computed")}>
      <output
        className={
          valore
            ? "al-testo al-testo--medio al-c-modulo__riga-6"
            : "al-testo al-testo--testo al-testo--tenue al-c-modulo__riga-6"
        }
        id={id}
      >
        {valore ?? manca}
      </output>
    </CampoDelModulo>
  )
}

/** Il campo di testo del Modulo. */
export function TestoDelModulo({
  id,
  valore,
  onValore,
}: {
  id: string
  valore: string
  onValore: (v: string) => void
}) {
  return (
    <input
      id={id}
      value={valore}
      onChange={(e) => onValore(e.target.value)}
      autoComplete="off"
      spellCheck={false}
      className="al-campo al-campo--piena"
    />
  )
}

/** La tendina del Modulo, con la freccia della consegna. */
export function TendinaDelModulo({
  id,
  valore,
  voci,
  onValore,
}: {
  id: string
  valore: string
  voci: { valore: string; l: string }[]
  onValore: (v: string) => void
}) {
  return (
    <div className="al-comune__blocco-4">
      <select
        id={id}
        value={valore}
        onChange={(e) => onValore(e.target.value)}
        className="al-tendina al-tendina--freccia al-campo--piena"
      >
        {voci.map((v) => (
          <option key={v.valore} value={v.valore}>
            {v.l}
          </option>
        ))}
      </select>
      <Icona nome="giu" classe="al-tendina__freccia" />
    </div>
  )
}
