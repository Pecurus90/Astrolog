/**
 * Cosa vuol dire, come risposta, cio' che l'utente ha scritto in un campo.
 *
 * Una casa sola perche' lo fanno tutte le sezioni che hanno un campo, e il vincolo e' lo stesso:
 * **l'Applica e' una transazione sola**, quindi un valore che l'API rifiuterebbe (un nome vuoto,
 * una misura a zero) non deve partire -- tornerebbe un 422 che annulla anche le risposte buone.
 * Qui non si valida al posto del backend: si decide solo se c'e' una risposta o no.
 */

/** Un testo che dice qualcosa, o niente: vuoto, o uguale a cio' che c'era, non e' una risposta. */
export function testo(scritto: string, cheCera?: string | null) {
  return scritto.trim() && scritto !== cheCera ? scritto : undefined
}

/** Una misura vale solo positiva -- uno zero e' un vuoto scritto male -- e un conto solo intero. */
function misura(scritto: string, intero: boolean) {
  const n = Number(scritto)
  return scritto !== "" && n > 0 && (!intero || Number.isInteger(n)) ? n : undefined
}

/** Un numero scritto in un campo, la virgola come il punto: niente se il campo e' vuoto o non e' un
 *  numero (`Number("")` fa zero). */
export function numeroScritto(scritto: string): number | undefined {
  const n = Number(scritto.replace(",", "."))
  return scritto.trim() === "" || Number.isNaN(n) ? undefined : n
}

/** An id of the address: a whole number from one up, or none. */
export function idDi(s: string | null): number | null {
  const n = Number(s)
  return Number.isInteger(n) && n > 0 ? n : null
}

/** La stessa misura scritta all'italiana: la virgola e' il punto decimale. */
export function misuraConVirgola(scritto: string, intero = false) {
  return misura(scritto.trim().replace(",", "."), intero)
}
