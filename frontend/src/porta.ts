/**
 * La porta (ADR 0058): la pagina servita a chi non e' ancora entrato dice cosa chiedergli. Sul
 * computer dove gira AstroLog, e a chi e' gia' entrato, qui non c'e' niente.
 */

// What the page says of itself: its door, and that it may pair as a phone (`abbinamento`).
const SEGNI = 'meta[name="astrolog-door"], meta[name="astrolog-phone"]'
// When the page last reloaded by itself, for this visit.
const RICARICATA = "astrolog-ricarica"

/** What is asked before the app: name and password, or nothing since no password is set yet;
 *  null: the app opens. */
export function porta(): "login" | "closed" | null {
  const segno = document.querySelector('meta[name="astrolog-door"]')?.getAttribute("content")
  return segno === "login" || segno === "closed" ? segno : null
}

/** This device is in: from now on the page is the whole app's, not the door's nor a phone's. */
export function apriTutto(): void {
  for (const segno of document.querySelectorAll(SEGNI)) segno.remove()
}

/** Reloads the page, once a minute at most: a fault that a reload does not cure must not loop. */
export function ricarica(): void {
  if (Date.now() - Number(sessionStorage.getItem(RICARICATA) ?? 0) < 60_000) return
  sessionStorage.setItem(RICARICATA, String(Date.now()))
  window.location.reload()
}

/** Whether what is typed here travels unread: https, or this computer alone (W3C Secure Contexts). */
export function protetta(): boolean {
  const { protocol, hostname } = window.location
  return protocol === "https:" || hostname === "localhost" || hostname === "127.0.0.1"
}
