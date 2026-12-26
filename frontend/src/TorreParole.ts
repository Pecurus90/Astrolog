import type { Chiave } from "./i18n"
import { it } from "./i18n/it"

/** Between two facts of a line. */
export const PUNTO = " · " // glifo-ok: board separator

/** A key of the dictionary, when the plugin's code has its words. */
export const chiave = (k: string): Chiave | null => (k in it ? (k as Chiave) : null)
