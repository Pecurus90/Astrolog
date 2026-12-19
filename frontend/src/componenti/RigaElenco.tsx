import type { MouseEvent } from "react"
import { Link } from "react-router"

import { Icona } from "./Icona"

// The row's classes and state attributes, shared by the link and the gesture.
function attributi(
  ruolo: "menuitem" | undefined,
  conIcona: boolean,
  attiva: boolean,
  occupata: boolean,
  spenta: boolean,
) {
  const senza = conIcona ? "" : " al-riga-elenco--senza-numero"
  return {
    className: `al-riga-elenco${senza}${spenta ? " al-riga-elenco--spenta" : ""}`,
    role: ruolo,
    "aria-current": attiva ? ("true" as const) : undefined,
    "aria-disabled": occupata || spenta || undefined,
  }
}

/**
 * The standard list row (delivery `componenti/RigaElenco` v119), in the parts the app uses: an
 * icon, a title and its info line. `a` leads to a page; without it the row is a gesture.
 */
export function RigaElenco({
  a,
  ruolo,
  attiva = false,
  occupata = false,
  spenta = false,
  icona,
  titolo,
  info,
  onScegli,
}: {
  /** The page the row opens. */
  a?: string
  ruolo?: "menuitem"
  attiva?: boolean
  /** A gesture already sent: the row says it is busy. */
  occupata?: boolean
  /** A gesture that cannot be made now: the info line says why, a touch does nothing. */
  spenta?: boolean
  /** The sprite's name, without `ico-`. */
  icona?: string | undefined
  titolo: string
  info?: string | undefined
  onScegli?: (e: MouseEvent) => void
}) {
  const dentro = (
    <>
      {icona && (
        <b className="al-riga-elenco__numero" aria-hidden="true">
          <Icona nome={icona} piccola />
        </b>
      )}
      <span className="al-riga-elenco__testi">
        <span className="al-riga-elenco__titoli">
          <b className="al-riga-elenco__titolo">{titolo}</b>
        </span>
        {/* the sheet cuts a long info line with dots: the title keeps it whole */}
        {info && (
          <span className="al-riga-elenco__info" title={info}>
            {info}
          </span>
        )}
      </span>
    </>
  )
  const comune = attributi(ruolo, !!icona, attiva, occupata, spenta)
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
