/**
 * La guardia delle traduzioni: ogni lingua attiva dice tutto quello che dice la sorgente.
 *
 * Legge le lingue da `src/i18n/lingue.ts`, che e' il posto solo dove sono scritte: una guardia
 * che si costruisse il proprio elenco sarebbe cieca per costruzione, perche' una lingua aggiunta
 * la' non arriverebbe mai qui.
 *
 * L'ultima prova e' la macchina che dimostra se stessa: due elenchi vuoti confrontati danno
 * sempre "tutto a posto", e senza una violazione finta il verde delle prove sopra non
 * distinguerebbe "le traduzioni ci sono" da "il confronto non guarda niente".
 */
import { beforeAll, describe, expect, it as prova } from "vitest"

import { DIZIONARI, caricaLingua, numero, t } from "../src/i18n"
import { it } from "../src/i18n/it"
import { LINGUE } from "../src/i18n/lingue"

/** Le chiavi che `sorgente` ha e `altra` no. */
function mancanti(sorgente: Record<string, string>, altra: Record<string, string>) {
  return Object.keys(sorgente).filter((chiave) => !(chiave in altra))
}

describe("le traduzioni", () => {
  // each language downloads when chosen: here all of them, to compare
  beforeAll(() => Promise.all(LINGUE.map(caricaLingua)))

  prova.each([...LINGUE])("la lingua %s dice tutto quello che dice la sorgente", (lingua) => {
    expect(mancanti(it, DIZIONARI[lingua]!)).toEqual([])
  })

  prova.each([...LINGUE])("e la lingua %s non dice niente che la sorgente non dica", (lingua) => {
    // Una chiave in piu' e' una stringa che nessuno mostra: o la sorgente l'ha persa, o e'
    // l'avanzo di un testo tolto. In tutti e due i casi qualcuno deve guardarla.
    expect(mancanti(DIZIONARI[lingua]!, it)).toEqual([])
  })

  prova("un segnaposto senza valore resta visibile invece di sparire", () => {
    // Un buco silenzioso diventa un testo scritto male che nessuno spiega; un `{n}` a schermo
    // si nota e si ripara.
    expect(t("site.bortle", {})).toContain("{n}")
  })

  prova("i conteggi si scrivono come li scrive la lingua", () => {
    expect(numero(22080)).toBe("22\u202F080")
  })

  prova("e la guardia morde davvero quando una chiave manca", () => {
    expect(mancanti({ "a.b": "x" }, {})).toEqual(["a.b"])
  })

  prova("l'inglese non torna alle parole scartate (Issue #141)", () => {
    // the Italian ones are tools/glossario.py's, which skips en.ts
    expect(scartate(DIZIONARI.en!)).toEqual([])
  })

  prova("e la guardia delle parole scartate morde davvero", () => {
    expect(scartate({ "a.b": "Narrowband only" })).toEqual(["a.b: narrowband only"])
  })
})

/** English forms groups 11 and 12 of Issue #141 replaced: the glossary row names the form kept. */
const SCARTATE = [
  "without duration",
  "with no duration",
  "narrowband only",
  "only narrowband",
  "at the limit",
  "borderline",
  "the app is not responding",
  "the app did not respond",
  "missing site",
  "site missing",
  "loading the selection",
  "not known",
  // group 12 (Marco, 11/12/2026): Select, third person, exposure, Remove, yet, the same words
  "choose the folder",
  "choose a folder",
  "select folder",
  "select this folder",
  "choose the site",
  "choose a measure",
  "i will try again",
  "i will not overwrite",
  "i no longer ask",
  "exposure time",
  "remove key",
  "clear the",
  "drop the",
  "no scan so far",
  ", so far",
  "no project named",
  "no place with this name",
  "the selection cannot be read",
  "weather unreachable",
  "reading is starting",
  "reading not completed",
  "while reading",
  "reading of a folder",
  "previous case",
  "next case",
  "cases to confirm",
  "case {k}",
  "night shot for",
  "hours already done",
  "already shot would",
  "exposure hours",
  "another piece",
  "select a piece",
  "in components",
]

function scartate(dizionario: Record<string, string>): string[] {
  return Object.entries(dizionario).flatMap(([chiave, testo]) =>
    SCARTATE.filter((f) => testo.toLowerCase().includes(f)).map((f) => `${chiave}: ${f}`),
  )
}
