import type { components } from "../api/schema"
import type { Chiave } from "../i18n"

/** A verdict as the API writes it: good, uncertain, not suitable. */
export type Livello = components["schemas"]["Verdict"]

/** A night's outcome in the calendar: 0 good, 1 uncertain, 2 not suitable, -1 no weather. */
export type EsitoNotte = 0 | 1 | 2 | -1

/** The outcome's index on the board: 0 good, 1 uncertain, 2 not suitable. */
export const ESITO: Record<Livello, 0 | 1 | 2> = { go: 0, marginal: 1, nogo: 2 }

/** Sign of each outcome, from the delivery's tema.js (SEGNI); "?" for no weather. */
export const SEGNO: Record<EsitoNotte, string> = { 0: "\u2713", 1: "!", 2: "\u2715", [-1]: "?" }

/** Background and ink of each outcome. */
export const TINTA: Record<0 | 1 | 2, { fondo: string; testo: string }> = {
  0: { fondo: "var(--buono-fondo)", testo: "var(--buono-testo)" },
  1: { fondo: "var(--incerto-fondo)", testo: "var(--incerto-testo)" },
  2: { fondo: "var(--non-adatto-fondo)", testo: "var(--non-adatto-testo)" },
}

/** Text key of each outcome. */
export const PAROLA: Record<0 | 1 | 2, Chiave> = {
  0: "ui.outcome.good",
  1: "ui.outcome.uncertain",
  2: "ui.outcome.unsuitable",
}
