import type { ReactNode } from "react"
import { Link } from "react-router"

import { t } from "../i18n"
import { Carta } from "./Carta"
import { type Formato, Tema } from "./Tema"

/** "!" something failed, "?" a datum is missing, check mark: done (first start's outcomes). */
export type SegnoAvviso = "!" | "?" | "\u2713"
/** How much a notice takes: the whole page, a block in it, one row, or an empty list (no sign). */
export type TipoAvviso = "pagina" | "blocco" | "riga" | "vuoto"

/** A notice as a page keeps it before drawing it with `Avviso`. */
export interface ContenutoAvviso {
  segno: SegnoAvviso
  titolo: string
  testo?: string
  azione?: string
  onAzione?: () => void
}

/**
 * A notice of page, block or row, with its sign and its action (v139 `Avviso`). The sign is
 * aria-hidden: the title says it in words, so colour never speaks alone.
 */
export function Avviso({
  tipo = "blocco",
  formato = "desktop",
  segno = "!",
  titolo,
  testo,
  azione,
  onAzione,
  a,
  colonne,
}: {
  tipo?: TipoAvviso
  formato?: Formato
  segno?: SegnoAvviso
  titolo: string
  testo?: string
  azione?: string
  onAzione?: () => void
  /** Where the action leads, as a link dressed as its button (the empty state's `href`). */
  a?: string
  /** Grid columns of the page notice on desktop: a number is a span, a string goes as it is. */
  colonne?: number | string
}) {
  // [T] Avviso v139 `s`: "!" is a failure, its tile red
  const rossa = segno === "!"
  const telefono = formato === "telefono"
  const tondo = (
    <span
      className={
        rossa
          ? "al-segno al-segno--avviso"
          : segno === "?"
            ? "al-segno al-segno--neutra"
            : "al-segno al-segno--buona"
      }
      aria-hidden="true"
    >
      {segno}
    </span>
  )
  const gesto = (classe: string): ReactNode =>
    !azione ? null : a ? (
      // an action that leads elsewhere is a link, dressed as the button
      <Link className={`${classe}`} to={a}>
        {azione}
      </Link>
    ) : (
      // classes literal at each call: the template only keeps the sheet guard able to read this one
      <button type="button" className={`${classe}`} onClick={onAzione}>
        {azione}
      </button>
    )

  let corpo: ReactNode
  if (tipo === "vuoto") {
    // [T] Avviso v139 `vuoto`: title, text, an optional action, no sign
    corpo = (
      <div className="al-vuoto" role="status">
        <b className="al-testo al-testo--testo al-testo--forte">{titolo}</b>
        {testo && <span className="al-testo al-testo--piccolo al-testo--tenue">{testo}</span>}
        {azione && (
          <span className="al-vuoto__azioni">{gesto("al-bottone al-bottone--pieno")}</span>
        )}
      </div>
    )
  } else if (tipo === "pagina") {
    corpo = (
      <Carta formato={formato} colonne={colonne ?? 12} etichetta={titolo}>
        {telefono ? (
          <div className="al-colonna al-spazio-4" role="status">
            <span className="al-riga al-spazio-4">
              {tondo}
              <b className="al-testo al-testo--medio al-testo--forte">{titolo}</b>
            </span>
            {testo && <span className="al-testo al-testo--testo al-testo--tenue">{testo}</span>}
            {gesto("al-bottone al-bottone--contorno al-bottone--blocco")}
          </div>
        ) : (
          <div className="al-riga al-spazio-4" role="status">
            {tondo}
            <span className="al-colonna al-spazio-2 al-flessibile">
              <b className="al-testo al-testo--grande al-testo--forte">{titolo}</b>
              {testo && <span className="al-testo al-testo--testo al-testo--tenue">{testo}</span>}
            </span>
            {gesto("al-bottone al-bottone--contorno")}
          </div>
        )}
      </Carta>
    )
  } else if (tipo === "blocco" && !telefono) {
    corpo = (
      <div
        className={
          rossa
            ? "al-tessera al-tessera--non-adatta al-tessera--riga al-tessera--fissa"
            : "al-tessera al-tessera--riga al-tessera--fissa"
        }
        role="status"
      >
        {tondo}
        <span className="al-colonna al-spazio-2 al-flessibile al-riducibile">
          <b className="al-testo al-testo--medio al-testo--forte">{titolo}</b>
          {testo && <span className="al-testo al-testo--testo al-testo--tenue">{testo}</span>}
        </span>
        {gesto("al-bottone al-bottone--contorno")}
      </div>
    )
  } else if (tipo === "blocco") {
    corpo = (
      <div
        className={
          rossa
            ? "al-tessera al-tessera--non-adatta al-tessera--fissa al-spazio-3"
            : "al-tessera al-tessera--fissa al-spazio-3"
        }
        role="status"
      >
        <span className="al-riga al-spazio-3">
          {tondo}
          <b className="al-testo al-testo--medio al-testo--forte">{titolo}</b>
        </span>
        {testo && <span className="al-testo al-testo--piccolo al-testo--tenue">{testo}</span>}
        {gesto("al-bottone al-bottone--contorno al-bottone--blocco")}
      </div>
    )
  } else {
    // a row: its title and, after a space, the why in the quiet tone
    const detto = (
      <>
        {titolo}
        {testo && (
          <>
            {" "}
            <span className="al-testo al-testo--testo al-testo--tenue">{testo}</span>
          </>
        )}
      </>
    )
    corpo = telefono ? (
      <div className="al-tessera al-tessera--fissa al-spazio-3" role="status">
        <span className="al-riga al-riga--in-alto al-spazio-3">
          {tondo}
          <span className="al-testo al-testo--testo">{detto}</span>
        </span>
        {gesto("al-bottone al-bottone--testo al-bottone--blocco al-bottone--a-sinistra")}
      </div>
    ) : (
      <div className="al-tessera al-tessera--riga al-tessera--fissa" role="status">
        {tondo}
        <span className="al-testo al-testo--testo al-flessibile">{detto}</span>
        {gesto("al-bottone al-bottone--testo")}
      </div>
    )
  }

  return (
    // the delivery's sheet even inside a page not yet moved (piano 44.3.2.5)
    <Tema foglio="nuovo">{corpo}</Tema>
  )
}

/** A load that failed (Marco 11/12/2026): "X non disponibile", under it why, and Riprova. */
export function NonDisponibile({
  tipo = "pagina",
  formato,
  titolo,
  riprova,
}: {
  tipo?: "pagina" | "blocco"
  formato: Formato
  titolo: string
  riprova: () => void
}) {
  return (
    <Avviso
      tipo={tipo}
      formato={formato}
      segno="!"
      titolo={titolo}
      testo={t("state.unreachable")}
      azione={t("action.retry")}
      onAzione={riprova}
    />
  )
}
