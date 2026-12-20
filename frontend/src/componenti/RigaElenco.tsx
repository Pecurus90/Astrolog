import type { CSSProperties, MouseEvent, ReactNode } from "react"
import { Link } from "react-router"

import { Icona } from "./Icona"

/** The row's role: a menu entry, an option of a listbox (Cerca), or a plain link. */
type Ruolo = "menuitem" | "option" | undefined

// The row's classes and state attributes, shared by the link and the gesture. An option says
// it is chosen with `aria-selected`, every other row with `aria-current` (board v119).
function attributi(
  ruolo: Ruolo,
  conIcona: boolean,
  attiva: boolean,
  { occupata, spenta, classe }: { occupata: boolean; spenta: boolean; classe?: string | undefined },
) {
  const senza = conIcona ? "" : " al-riga-elenco--senza-numero"
  const opzione = ruolo === "option"
  return {
    className: `al-riga-elenco${senza}${spenta ? " al-riga-elenco--spenta" : ""}${classe ? ` ${classe}` : ""}`,
    role: ruolo,
    "aria-current": !opzione && attiva ? ("true" as const) : undefined,
    "aria-selected": opzione ? attiva : undefined,
    // the focus stays in the field that names the option: not a Tab stop
    tabIndex: opzione ? -1 : undefined,
    "aria-disabled": occupata || spenta || undefined,
  }
}

// The accent ring's state attribute (v139 `evidenza`), absent when off.
const acceso = (si: boolean | undefined) => (si ? ("true" as const) : undefined)

/** A row's progress bar (v119 `avanzamento`): the filled part as a CSS length, and its line. */
export interface AvanzamentoDellaRiga {
  parte: string
  l: string
}

// The row's bar under the title, with its line.
function Barra({ avanzamento }: { avanzamento: AvanzamentoDellaRiga }) {
  return (
    <span className="al-riga-elenco__avanzamento">
      <span className="al-barra al-riga-elenco__barra">
        <i
          className="al-barra__pieno"
          style={{ "--barra-parte": avanzamento.parte } as CSSProperties}
        />
      </span>
      <span className="al-riga-elenco__info">{avanzamento.l}</span>
    </span>
  )
}

// The row's end: the value with its line under it, then the pill.
function Fine({
  valore,
  sotto,
  pillola,
  opzione,
}: {
  valore: string | undefined
  sotto: string | undefined
  pillola: ReactNode
  opzione: boolean
}) {
  if (!pillola && !valore) return null
  return (
    <span className="al-riga-elenco__fine" aria-hidden={opzione || undefined}>
      {valore && (
        <span className="al-riga-elenco__valori">
          <b className="al-riga-elenco__valore">{valore}</b>
          {sotto && <span className="al-riga-elenco__sotto">{sotto}</span>}
        </span>
      )}
      {pillola}
    </span>
  )
}

// What the row says: icon, title with its name, progress or info line, value and pill at the end.
function Dentro({
  numero,
  icona,
  titolo,
  nome,
  info,
  avanzamento,
  valore,
  sotto,
  pillola,
  opzione,
}: {
  numero: string | undefined
  icona: string | undefined
  titolo: string
  nome: string | null | undefined
  info: string | undefined
  avanzamento: AvanzamentoDellaRiga | undefined
  valore: string | undefined
  sotto: string | undefined
  pillola: ReactNode
  opzione: boolean
}) {
  return (
    <>
      {numero && (
        <b className="al-riga-elenco__numero" aria-hidden="true">
          {numero}
        </b>
      )}
      {icona && (
        <b className="al-riga-elenco__numero" aria-hidden="true">
          <Icona nome={icona} piccola />
        </b>
      )}
      <span className="al-riga-elenco__testi">
        <span className="al-riga-elenco__titoli">
          <b className="al-riga-elenco__titolo">{titolo}</b>
          {nome && <span className="al-riga-elenco__nome">{nome}</span>}
        </span>
        {avanzamento && <Barra avanzamento={avanzamento} />}
        {/* the sheet cuts a long info line with dots: the title keeps it whole */}
        {info && (
          <span className="al-riga-elenco__info" title={info}>
            {info}
          </span>
        )}
      </span>
      <Fine valore={valore} sotto={sotto} pillola={pillola} opzione={opzione} />
    </>
  )
}

/**
 * The standard list row (delivery `componenti/RigaElenco` v119), in the parts the app uses: an
 * icon, a title with the name beside it, its info line, a pill at the end. `a` leads to a page;
 * without it the row is a gesture.
 */
export function RigaElenco({
  a,
  id,
  ruolo,
  attiva = false,
  occupata = false,
  spenta = false,
  numero,
  icona,
  titolo,
  nome,
  info,
  avanzamento,
  valore,
  sotto,
  pillola,
  onScegli,
  onPassa,
  classe,
  etichetta,
  an,
  evidenza,
  children,
}: {
  /** The page the row opens. */
  a?: string
  /** DOM id: an option is named by the field's `aria-activedescendant`. */
  id?: string
  ruolo?: Ruolo
  attiva?: boolean
  /** A gesture already sent: the row says it is busy. */
  occupata?: boolean
  /** A gesture that cannot be made now: the info line says why, a touch does nothing. */
  spenta?: boolean
  /** What the round at the start says, a count or a sign (v139 `numero`). */
  numero?: string | undefined
  /** The sprite's name, without `ico-`. */
  icona?: string | undefined
  titolo: string
  /** The other name, beside the title and lighter. */
  nome?: string | null | undefined
  info?: string | undefined
  /** A bar under the title with its line (v119 `avanzamento`), as a project's hours. */
  avanzamento?: AvanzamentoDellaRiga | undefined
  /** The number at the end, with its line under it (v119 `valore`, `sotto`). */
  valore?: string | undefined
  sotto?: string | undefined
  /** At the end of the row; an option's end is hidden, the field already says it. */
  pillola?: ReactNode
  onScegli?: (e: MouseEvent) => void
  onPassa?: () => void
  /** The page's columns for a row of its own (v139 `classe`), with `children` in place of the texts. */
  classe?: string
  /** The row's name for who listens, when its columns do not say it in order. */
  etichetta?: string
  /** The sheet's entrance (`data-an`). */
  an?: string
  /** The accent ring (v139 `evidenza`): the row just made. */
  evidenza?: boolean
  children?: ReactNode
}) {
  const dentro = children ?? (
    <Dentro
      numero={numero}
      icona={icona}
      titolo={titolo}
      nome={nome}
      info={info}
      avanzamento={avanzamento}
      valore={valore}
      sotto={sotto}
      pillola={pillola}
      opzione={ruolo === "option"}
    />
  )
  const comune = {
    ...attributi(ruolo, !!icona || !!numero || !!children, attiva, { occupata, spenta, classe }),
    id,
    "aria-label": etichetta,
    "data-an": an,
    "data-evidenza": acceso(evidenza),
    onMouseMove: onPassa,
  }
  const scegli = spenta ? undefined : onScegli
  // a row that cannot be used leads nowhere either
  if (a && !spenta)
    return (
      <Link {...comune} to={a} onClick={scegli}>
        {dentro}
      </Link>
    )
  return (
    <a
      {...comune}
      href="#"
      onClick={(e) => {
        e.preventDefault()
        scegli?.(e)
      }}
    >
      {dentro}
    </a>
  )
}
