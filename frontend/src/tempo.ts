/** A minute in milliseconds. */
export const MINUTO_MS = 60_000
/** An hour in milliseconds. */
export const ORA_MS = 60 * MINUTO_MS
/** A day of 24 hours in milliseconds. */
export const GIORNO_MS = 24 * ORA_MS

/** The date it is at a site at an instant (ms), read off another instant written with the site's
 *  offset. */
export function dataLi(ms: number, scritto: string): string {
  const senza = scritto.replace(/(Z|[+-]\d\d:\d\d)$/u, "")
  const scarto = Date.parse(`${senza}Z`) - Date.parse(scritto)
  return new Date(ms + scarto).toISOString().slice(0, 10)
}
