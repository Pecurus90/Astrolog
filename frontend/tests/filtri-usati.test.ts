/**
 * La **pastiglia di un filtro** e il vocabolario che le da' il colore.
 *
 * Una mappa scritta a mano che traduce un dominio chiuso e' la cosa che invecchia in silenzio: il
 * giorno che il vocabolario impara una banda nuova, la pastiglia prenderebbe il colore di "non si
 * sa" e nessuno se ne accorgerebbe -- il colore sbagliato non rompe niente. Quindi la copertura si
 * legge dal **vocabolario vero**, come la prova dei tipi di oggetto legge il catalogo vero.
 */
import { readFileSync } from "node:fs"
import { resolve } from "node:path"

import { describe, expect, it } from "vitest"

import { INCHIOSTRI, VARIANTE } from "../src/FiltriUsati"

/** Le bande che il backend puo' scrivere in `passband`: i valori di `class Passband(StrEnum)`,
 *  dopo la docstring, fino alla prima riga vuota. Da `frontend/`, dove vitest gira: sotto jsdom `import.meta.url` e'
 *  un indirizzo web e non porta al repo. */
function bandeDelVocabolario(): string[] {
  const file = resolve(process.cwd(), "..", "backend", "astrolog", "vocab", "filters.py")
  const righe = readFileSync(file, "utf-8").split(/\r?\n/)
  const inizio = righe.indexOf("class Passband(StrEnum):")
  expect(inizio, "class Passband(StrEnum) non trovata").toBeGreaterThanOrEqual(0)
  // la docstring di una riga e la riga vuota dopo non sono bande
  const docstring = /^ {4}""".*"""$/.test(righe[inizio + 1] ?? "") && righe[inizio + 2] === ""
  const primo = docstring ? inizio + 3 : inizio + 1
  const fine = righe.indexOf("", primo)
  const blocco = righe.slice(primo, fine === -1 ? undefined : fine)
  // una riga che non si legge non si salta: nasconderebbe una banda
  const strane = blocco.filter((r) => !/^ {4}[A-Z0-9_]+ = "[A-Z0-9_]+"$/.test(r))
  expect(strane, "righe di Passband che la prova non legge").toEqual([])
  return blocco.map((r) => (/"([A-Z0-9_]+)"/.exec(r) as RegExpExecArray)[1] as string)
}

/** I filtri della tavola (`tema.js`, `FD`): chiave e inchiostro, come la tavola li scrive. */
function filtriDellaTavola(): Record<string, unknown> {
  const file = resolve(process.cwd(), "..", "handoff", "desktop", "pagine", "componenti", "tema.js")
  const riga = /const FD = \{(.*)\};/.exec(readFileSync(file, "utf-8"))?.[1] ?? ""
  const voci = [...riga.matchAll(/'?([a-z-]+)'?: \['[^']*', ([^\]]*\]|[^\]]*)\]/g)]
  return Object.fromEntries(
    voci.map((m) => [m[1], JSON.parse((m[2] as string).replace(/'/g, '"'))]),
  )
}

describe("la pastiglia di un filtro", () => {
  it("conosce ogni banda che il vocabolario produce", () => {
    const bande = bandeDelVocabolario()
    expect(bande.length).toBeGreaterThan(0)

    const senza = bande.filter((b) => !(b in VARIANTE))

    expect(senza, `bande senza un colore: ${senza.join(", ")}`).toEqual([])
  })

  it("non conosce bande che il vocabolario non produce", () => {
    // L'altro verso: una voce rimasta dopo che il vocabolario l'ha tolta e' codice morto che
    // sembra vivo, e il prossimo che legge la mappa crede che quella banda esista ancora.
    const bande = new Set(bandeDelVocabolario())

    expect(Object.keys(VARIANTE).filter((b) => !bande.has(b))).toEqual([])
  })

  it("ogni chiave e ogni inchiostro sono quelli della tavola, e il foglio ha i token", () => {
    // L'altra meta', e la piu' insidiosa: una chiave **inventata** non rompe niente -- prende il
    // grigio di "non si sa". Qui ogni chiave e il suo inchiostro si leggono dalla tavola.
    const tavola = filtriDellaTavola()
    expect(Object.keys(tavola).length).toBeGreaterThan(0)
    for (const chiave of Object.values(VARIANTE)) {
      expect(INCHIOSTRI[chiave], chiave).toEqual(tavola[chiave])
    }
    const foglio = readFileSync(
      resolve(process.cwd(), "src", "stili", "consegna", "astrolog.css"),
      "utf-8",
    )
    for (const i of Object.values(INCHIOSTRI).flat()) {
      if (typeof i === "number") expect(foglio, `--filtro-${i}`).toContain(`--filtro-${i}:`)
    }
  })

  it("ogni banda ha il SUO colore, non quello di una vicina", () => {
    // Il foglio v30 ne disegna una per banda (Marco, 8/10/2026). Accorpare due bande -- le due
    // `OSC*`, le due `DUO_*` -- vuol dire dare a un filtro il colore di un altro, e chi riprende in
    // banda stretta con due duo-band si ritroverebbe due pezzi identici nella barra.
    const colori = Object.values(VARIANTE)

    expect(new Set(colori).size).toBe(colori.length)
  })
})
