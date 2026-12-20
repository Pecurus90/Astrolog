import type { components } from "./api/schema"
import { t } from "./i18n"

/**
 * **Il colore di un filtro**, uno in tutta l'app: pallini, barre, anelli e curve lo leggono da qui.
 *
 * - **Il colore viene dalla banda, non dal nome.** Il nome lo sceglie chi ha scritto il file o
 *   l'utente (`Lum`, `H`, `Ha 3nm`) e a una macchina non dice niente; la banda canonica e' un
 *   dominio chiuso che il backend ha gia' deciso. Leggere il colore dal nome vorrebbe dire
 *   indovinare, e sbagliare sul filtro di chiunque non scriva come Marco.
 * - **Una banda che non conosciamo non sparisce**: prende il tratteggio dell'ignoto, che e'
 *   un'informazione -- hai ripreso con qualcosa, e l'app non sa cosa.
 */

/** Dalla banda canonica alla chiave dei filtri della tavola (`tema.js`, `FD`): **una per banda**,
 *  accorparne due darebbe a un filtro il colore di un altro. Che ci sia ogni banda del vocabolario
 *  e che ogni chiave sia della tavola lo prova `frontend/tests/filtri-usati.test.ts`. */
export const VARIANTE: Record<string, string> = {
  L: "l",
  R: "r",
  G: "g",
  B: "b",
  HA: "ha",
  HB: "hb",
  OIII: "oiii",
  SII: "sii",
  DUO_HAOIII: "ha-oiii",
  DUO_SIIOIII: "sii-oiii",
  TRI_NB: "tri",
  MULTI_NB: "quad",
  OSC: "colori",
  OSC_UVIR: "colori-uvir",
  NONE: "senza",
  UNKNOWN: "ignoto",
}

/** The board's key of a band; a band we do not know is the unknown one. */
export function varianteDi(passband: string | undefined): string {
  return VARIANTE[passband ?? ""] ?? "ignoto"
}

// [T] tema.js `FD`: a band's ink as an index in `FC`, several are oblique stripes; null is the
// unknown (dashed), "tenue" no filter
export const INCHIOSTRI: Record<string, number | number[] | null | "tenue"> = {
  l: 3,
  r: 5,
  g: 6,
  b: 4,
  ha: 0,
  hb: 7,
  oiii: 1,
  sii: 2,
  colori: [5, 6, 4],
  "colori-uvir": 9,
  "ha-oiii": [0, 1],
  "sii-oiii": [2, 1],
  tri: [0, 7, 1],
  quad: [0, 7, 1, 2],
  ignoto: null,
  senza: "tenue",
}

/** [T] tema.js `FC`: the sheet's filter token of an index. */
export const inchiostro = (i: number): string => `var(--filtro-${i})`

/** The inks of a band: one, the stripes' several, none for the unknown and no filter. */
export function inchiostriDi(passband: string | undefined): number[] {
  const c = INCHIOSTRI[varianteDi(passband)]
  return Array.isArray(c) ? c : typeof c === "number" ? [c] : []
}

/** [T] tema.js `strisce`: a band of several lines as 3 px oblique stripes. */
export function strisce(indici: readonly number[]): string {
  const parti = indici.map(
    (j, i) => `${inchiostro(j)} calc(${i} * var(--z-3)) calc(${i + 1} * var(--z-3))`,
  )
  return `repeating-linear-gradient(135deg, ${parti.join(", ")})`
}

/** La chiave dell'API per i frame che non nominano un filtro (Notti e misure della notte). */
export const SENZA_FILTRO: components["schemas"]["NoFilter"] = "__no_filter__"

/** Il nome di un filtro a schermo: la chiave dei frame senza filtro diventa parole. */
export function nomeDelFiltro(nome: string): string {
  return nome === SENZA_FILTRO ? t("filters.none") : nome
}
