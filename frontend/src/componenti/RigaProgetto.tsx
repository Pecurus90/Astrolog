import type { CSSProperties } from "react"
import { Link } from "react-router"

import { Anello } from "./Anello"
import { Pillola } from "./Pillola"
import { Tema } from "./Tema"

/** A filter's piece of the bar: its words, its colour and its share of the goal. */
export interface PezzoDelProgetto {
  l: string
  c: string
  w: string
}

/**
 * The project row (board v139 `RigaProgetto`, Dashboard and Progetti): ring, name, kind, done
 * hours, window, the filters' bar and legend, then tonight's exposure, transit and Moon distance.
 * Every word arrives written by the caller.
 */
export function RigaProgetto({
  a,
  nome,
  tipo,
  fatte,
  finestra,
  provvisorie,
  nonTrovate,
  percento,
  anello,
  coloreAnello,
  aria,
  filtri,
  extra,
  posa,
  oreL,
  transito,
  luna,
  parole,
  ferma = false,
}: {
  /** Where the row opens. */
  a: string
  nome: string
  tipo: string
  /** "14 h 20 di 20 h". */
  fatte: string
  finestra?: string
  /** "1 h 30 provvisorie", announced and not read yet; empty: none. */
  provvisorie?: string
  /** "1 h 20 non trovate", announced and not in the files; empty: none. */
  nonTrovate?: string
  /** The ring's filled part, 0-100. */
  percento: number
  /** The ring's text: the percentage, a tick, a dash. */
  anello: string
  coloreAnello?: string
  aria: string
  filtri: PezzoDelProgetto[]
  extra?: string
  posa: string
  oreL: string
  transito: string
  luna: string
  /** The words under the two cells: "transito", "dalla Luna". */
  parole: { transito: string; luna: string }
  /** Keeps its height instead of filling the card (board: one or two projects). */
  ferma?: boolean
}) {
  return (
    <Tema foglio="nuovo">
      <Link
        className="al-riga-progetto al-separato al-separato--riga"
        to={a}
        data-flex={ferma ? "none" : undefined}
      >
        <Anello valore={percento} testo={anello} aria={aria} colore={coloreAnello} />
        <span className="al-riga-progetto__testi">
          <span className="al-riga-progetto__testa">
            <b className="al-testo al-testo--medio al-testo--forte">{nome}</b>
            {tipo && <span className="al-testo al-testo--piccolo al-testo--tenue">{tipo}</span>}
            <Pillola esito="neutra" dimensione="piccola" testo={fatte} />
            {finestra && (
              <span className="al-riga-progetto__finestra al-testo al-testo--piccolo al-testo--tenue">
                {finestra}
              </span>
            )}
            {provvisorie && <Pillola esito="contorno" dimensione="piccola" testo={provvisorie} />}
            {nonTrovate && (
              <Pillola esito="incerta" segno="" dimensione="piccola" testo={nonTrovate} />
            )}
          </span>
          <span className="al-barra al-barra--spessa al-barra--a-pezzi" aria-hidden="true">
            {filtri.map((s) => (
              <span
                key={s.l}
                className="al-barra__pieno"
                style={{ "--barra-parte": s.w, "--barra-colore": s.c } as CSSProperties}
              />
            ))}
          </span>
          <span className="al-legenda al-legenda--piccola al-riga-progetto__legenda">
            {filtri.map((s) => (
              <span key={s.l} className="al-legenda__voce">
                <i
                  className="al-legenda__pallino"
                  style={{ "--legenda-colore": s.c } as CSSProperties}
                />
                {s.l}
              </span>
            ))}
            {extra && <span>{extra}</span>}
          </span>
        </span>
        <span className="al-riga-progetto__cifra">
          <b className="al-testo al-testo--grande">{posa}</b>
          <span className="al-testo al-testo--nota al-testo--tenue">{oreL}</span>
        </span>
        <span className="al-riga-progetto__cifra">
          <span>{transito}</span>
          <span className="al-testo al-testo--nota al-testo--tenue">{parole.transito}</span>
        </span>
        <span className="al-riga-progetto__cifra">
          <span>{luna}</span>
          <span className="al-testo al-testo--nota al-testo--tenue">{parole.luna}</span>
        </span>
      </Link>
    </Tema>
  )
}
