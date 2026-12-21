import type { ReactNode } from "react"

import { type Chiave, t } from "../i18n"
import { PAROLA, SEGNO } from "./esito"
import { Tema } from "./Tema"

/** The outcome as the app sends it: 0 good, 1 uncertain, 2 not suitable, or the delivery's word. */
export type Esito =
  | 0
  | 1
  | 2
  | "buona"
  | "buono"
  | "incerta"
  | "non adatta"
  | "no"
  | "mancante"
  | "ignoto"
  | "neutra"
  | "avviso"
  | "spenta"
  | "contorno"
  | "contorno accento"
  | "scelta"
  | "base"

/** The pill's look, one per outcome family: the many spellings of Esito fold into these. */
type Tono =
  | "buona"
  | "incerta"
  | "non-adatta"
  | "mancante"
  | "neutra"
  | "avviso"
  | "spenta"
  | "contorno"
  | "contorno-accento"
  | "scelta"
  | "base"

// Tone of a pill for each way an outcome is written: index, Italian word, or state.
const TONI: Record<Esito, Tono> = {
  0: "buona",
  1: "incerta",
  2: "non-adatta",
  buona: "buona",
  buono: "buona",
  incerta: "incerta",
  "non adatta": "non-adatta",
  no: "non-adatta",
  mancante: "mancante",
  ignoto: "mancante",
  neutra: "neutra",
  avviso: "avviso",
  spenta: "spenta",
  contorno: "contorno",
  "contorno accento": "contorno-accento",
  scelta: "scelta",
  base: "base",
}

// Signs from the delivery's tema.js (SEGNI); neutral, warning and off carry only the given text.
// The round of an uncertain outcome is the warning one; neutral and off have no round class.
const VESTI: Record<Tono, { segno: string; parola?: Chiave; pillola: string; tondo: string }> = {
  buona: {
    segno: SEGNO[0],
    parola: PAROLA[0],
    pillola: "al-pillola al-pillola--buona",
    tondo: "al-segno al-segno--buona",
  },
  incerta: {
    segno: SEGNO[1],
    parola: PAROLA[1],
    pillola: "al-pillola al-pillola--incerta",
    tondo: "al-segno al-segno--avviso",
  },
  "non-adatta": {
    segno: SEGNO[2],
    parola: PAROLA[2],
    pillola: "al-pillola al-pillola--non-adatta",
    tondo: "al-segno al-segno--non-adatta",
  },
  mancante: {
    segno: "?",
    parola: "state.unavailable.word",
    pillola: "al-pillola al-pillola--mancante",
    tondo: "al-segno al-segno--mancante",
  },
  neutra: { segno: "", pillola: "al-pillola al-pillola--neutra", tondo: "al-segno" },
  // v139 `base`: the sheet's bare pill, its look left to the place's class
  base: { segno: "", pillola: "al-pillola", tondo: "al-segno" },
  avviso: {
    segno: "",
    pillola: "al-pillola al-pillola--avviso",
    tondo: "al-segno al-segno--avviso",
  },
  spenta: { segno: "", pillola: "al-pillola al-pillola--spenta", tondo: "al-segno" },
  // [T] Pillola v139: a key to press, "Esc" or "Invio", drawn only by its outline
  contorno: { segno: "", pillola: "al-pillola al-pillola--contorno", tondo: "al-segno" },
  // [T] Pillola v139: an answer changed and still to apply, outlined in the accent
  "contorno-accento": {
    segno: "",
    pillola: "al-pillola al-pillola--contorno-accento",
    tondo: "al-segno",
  },
  // [T] Pillola v139: the choice's own ground, as on a button to press (theme swatch)
  scelta: { segno: "", pillola: "al-pillola al-pillola--scelta", tondo: "al-segno" },
}

/** A pill's size, from medium down to the micro one inside dense rows. */
export type Dimensione = "media" | "piccola" | "minima" | "micro"

// Extra class of a pill for each size; the medium one has none.
const DIMENSIONI: Record<Dimensione, string> = {
  media: "",
  piccola: " al-pillola--piccola",
  minima: " al-pillola--minima",
  micro: " al-pillola--micro",
}

// [T] tema.js `AL.ALLINEA` (v139): the column's alignment as the board's `data-allinea` word
const ALLINEA: Record<"flex-start" | "center" | "flex-end", string> = {
  "flex-start": "inizio",
  center: "centro",
  "flex-end": "fine",
}

/**
 * The outcome with colour, sign and word (v139 `Pillola`): it shows, never judges. `forma="segno"`
 * is the round alone, aria-hidden, beside a text that already says it.
 */
export function Pillola({
  esito = 0,
  testo,
  segno,
  forma = "pillola",
  dimensione = "media",
  fondo = "carta2",
  acapo = false,
  allinea,
  classe,
  children,
  titolo,
}: {
  esito?: Esito
  /** The word; without it, the outcome's word from the dictionary. */
  testo?: string
  /** The sign; without it, the outcome's sign. An empty string shows no sign. */
  segno?: string
  forma?: "pillola" | "segno"
  dimensione?: Dimensione
  fondo?: "carta2" | "carta"
  acapo?: boolean
  allinea?: "flex-start" | "center" | "flex-end"
  /** A class of the place, from the page's own section of the sheet. */
  classe?: string
  /** What the pill holds instead of sign and word: a filter of the summary (v139). */
  children?: ReactNode
  /** The whole text on hover, for a pill cut with dots. */
  titolo?: string
}) {
  const veste = VESTI[TONI[esito]]
  const piu = classe ? ` ${classe}` : ""
  const scritto = segno ?? veste.segno
  if (forma === "segno") {
    return (
      // used by pages still on the old sheet too: its own ground is the new one
      <Tema foglio="nuovo">
        <span
          aria-hidden="true"
          className={`${veste.tondo}${fondo === "carta2" ? " al-segno--neutra" : ""}${piu} al-riquadro__blocco-1`}
          data-allinea={allinea ? ALLINEA[allinea] : undefined}
        >
          {scritto || "?"}
        </span>
      </Tema>
    )
  }
  const parola = testo ?? (veste.parola ? t(veste.parola) : "")
  return (
    <Tema foglio="nuovo">
      <span
        title={titolo}
        className={`${veste.pillola}${DIMENSIONI[dimensione]}${acapo ? " al-pillola--acapo" : ""}${fondo === "carta" ? " al-pillola--su-carta" : ""}${piu} al-riquadro__blocco-1`}
        data-allinea={allinea ? ALLINEA[allinea] : undefined}
        data-destra={acapo && allinea === "flex-end" ? "true" : undefined}
      >
        {children ?? (scritto ? `${scritto} ${parola}` : parola)}
      </span>
    </Tema>
  )
}
