import { lettoDalBrowser, scrittoNelBrowser } from "./memoriaDelBrowser"

/**
 * Il telefono abbinato (ADR 0056): la pagina servita dalla porta https dice di esserlo, e la chiave
 * e' sua, tenuta nel browser del telefono. Sul PC e sul NAS qui non c'e' niente.
 */

// Where the phone keeps its key.
const RICORDA = "astrolog-telefono"
// The key of this visit, for a private window that remembers nothing.
let inMano: string | null = null

/** The page says it is on a phone, that pairs and sees the tower alone. */
export function suTelefono(doc: Pick<Document, "querySelector"> = document): boolean {
  return doc.querySelector('meta[name="astrolog-phone"]') !== null
}

/** The phone's key; null: not paired, or not a phone. */
export function chiaveDelTelefono(): string | null {
  return suTelefono() ? (inMano ?? lettoDalBrowser(RICORDA)) : null
}

/** Keeps the key just given; null forgets it. */
export function tieniLaChiave(chiave: string | null): void {
  inMano = chiave
  scrittoNelBrowser(RICORDA, chiave)
}
