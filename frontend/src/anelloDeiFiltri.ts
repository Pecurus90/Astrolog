import type { Spicchio } from "./componenti/Anello"
import { inchiostriDi, inchiostro } from "./FiltriUsati"

/** A slice of a filter ring as the API sends it: where it starts and ends, in percent. */
export interface Fetta {
  ring_from: number
  ring_to: number
  passband: string
}

/** I colori del pezzo d'anello (Dashboard v139 `fette`): piu' righe sono una fetta ciascuna,
 *  ignoto e senza filtro il grigio tenue. */
export function tinte(banda: string): string[] {
  const indici = inchiostriDi(banda)
  return indici.length ? indici.map(inchiostro) : ["var(--tenue)"]
}

/** L'anello dei filtri (Dashboard `filterRing`, Attrezzatura `anello`): i pezzi dall'API,
 *  separati da un filo di carta largo `filo` percento. */
export function anello(fette: readonly Fetta[], filo: number): string {
  const pezzi = fette.map((f) => {
    const fine = Math.max(f.ring_from, f.ring_to - filo)
    const colori = tinte(f.passband)
    const passo = (fine - f.ring_from) / colori.length
    const strisce = colori.map((c, i) => {
      const da = f.ring_from + i * passo
      return `${c} ${da}% ${i === colori.length - 1 ? fine : da + passo}%`
    })
    return `${strisce.join(", ")}, var(--carta) ${fine}% ${f.ring_to}%`
  })
  return `conic-gradient(${pezzi.join(", ")})`
}

/** The filter ring as the common Anello's slices (board v139 `anelloF`): each filter's colours
 *  share its piece, then a paper thread `filo` percent wide. */
export function spicchi(fette: readonly Fetta[], filo: number): Spicchio[] {
  return fette.flatMap((f) => {
    const colori = tinte(f.passband)
    const resto = Math.max(0, f.ring_to - f.ring_from - filo)
    return [
      ...colori.map((c) => ({ v: resto / colori.length, c })),
      { v: f.ring_to - f.ring_from - resto, c: "var(--carta)" },
    ]
  })
}
