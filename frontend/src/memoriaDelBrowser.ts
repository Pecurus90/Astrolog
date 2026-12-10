/**
 * What this browser remembers between visits (localStorage). A private window that refuses it
 * reads nothing and forgets writes: the choice lasts until the page closes.
 */
export function lettoDalBrowser(chiave: string): string | null {
  try {
    return localStorage.getItem(chiave)
  } catch {
    return null
  }
}

/** Writes `valore` under `chiave`; null forgets it. */
export function scrittoNelBrowser(chiave: string, valore: string | null): void {
  try {
    if (valore) localStorage.setItem(chiave, valore)
    else localStorage.removeItem(chiave)
  } catch {
    // private window: nothing remembered, nothing to say
  }
}
