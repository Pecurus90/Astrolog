import type { components } from "./api/schema"
import type { Band as Banda } from "./api/tipi"

/**
 * Le bande di un filtro, nell'ordine in cui si leggono: le usano *Da confermare* e i moduli dei
 * filtri dell'Attrezzatura, che sono la stessa domanda.
 *
 * Sono il dominio chiuso di `backend/astrolog/vocab/filters.py`, che arriva qui nel tipo generato:
 * il compilatore controlla che non ne manchi nessuna e che non ce ne sia una in piu'.
 */
export const BANDE = [
  "L",
  "R",
  "G",
  "B",
  "HA",
  "HB",
  "OIII",
  "SII",
] as const satisfies readonly Banda[]
// The backend's bands missing from BANDE: must stay `never`.
type Mancanti = Exclude<Banda, (typeof BANDE)[number]>
// se il backend aggiunge una banda, questa riga non compila finche' non entra nell'elenco
const _tutte: [Mancanti] extends [never] ? true : Mancanti = true
void _tutte

// A filter's mounting size as the backend's closed list names it ("1.25in", "2in", ...).
type Misura = NonNullable<components["schemas"]["InstrumentCorrection"]["filter_size"]>

/** Le misure di un filtro, nell'ordine della tavola (Attrezzatura.dc.html `MISURE`, 427-429): le
 * usano il modulo del filtro e quello della ruota, che sono la stessa domanda. */
export const MISURE_DEL_FILTRO = [
  "1.25in",
  "31mm",
  "36mm",
  "2in",
  "50mm_square",
] as const satisfies readonly Misura[]
// The backend's filter sizes missing from MISURE_DEL_FILTRO: must stay `never`.
type MisureMancanti = Exclude<Misura, (typeof MISURE_DEL_FILTRO)[number]>
// se il backend aggiunge una misura, questa riga non compila finche' non entra nell'elenco
const _tutteLeMisure: [MisureMancanti] extends [never] ? true : MisureMancanti = true
void _tutteLeMisure

// [T] Da confermare.dc.html `BANDE` (349): come si scrivono, uguali in ogni lingua
const SCRITTE: Partial<Record<Banda, string>> = { HA: "Hα", HB: "Hβ" } // glifo-ok: board text

/** Una banda come si legge: H-alfa con la lettera greca, `OIII` com'e'. */
export const nomeDellaBanda = (b: Banda): string => SCRITTE[b] ?? b
