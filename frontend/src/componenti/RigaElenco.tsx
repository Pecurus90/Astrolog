import type { MouseEvent } from "react"
import { Link } from "react-router"

import { Icona } from "./Icona"

/**
 * The standard list row (delivery `componenti/RigaElenco` v119), in the parts the app uses: an
 * icon, a title and its info line. `a` leads to a page; without it the row is a gesture.
 */
export function RigaElenco({
  a,
  ruolo,
  attiva = false,
  occupata = false,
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
  /** The sprite's name, without `ico-`. */
  icona?: string | undefined
  titolo: string
  info?: string | undefined
  onScegli?: (e: MouseEvent) => void
}) {
  const classi = icona ? "al-riga-elenco" : "al-riga-elenco al-riga-elenco--senza-numero"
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
        {info && <span className="al-riga-elenco__info">{info}</span>}
      </span>
    </>
  )
  const comune = {
    className: classi,
    role: ruolo,
    "aria-current": attiva ? ("true" as const) : undefined,
    "aria-disabled": occupata || undefined,
  }
  if (a)
    return (
      <Link {...comune} to={a} onClick={onScegli}>
        {dentro}
      </Link>
    )
  return (
    <a
      {...comune}
      href="#"
      onClick={(e) => {
        e.preventDefault()
        onScegli?.(e)
      }}
    >
      {dentro}
    </a>
  )
}
