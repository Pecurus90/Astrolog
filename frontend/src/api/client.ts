import createClient from "openapi-fetch"

import { chiaveDelTelefono, suTelefono } from "../abbinamento"
import { ricarica } from "../porta"
import type { paths } from "./schema"
import { tokenFromPage } from "./token"

/**
 * Il client dell'API, tipizzato sullo schema **generato** dal backend.
 *
 * `paths` viene da `schema.d.ts`, che nessuno scrive a mano: lo produce `tools/tipi.py` dallo
 * schema OpenAPI, e il cancello si accorge se ha smesso di corrispondere. Chiedere una rotta che
 * non esiste, o leggere un campo che l'API non manda, non compila.
 *
 * Vincolo non ovvio: il nome dell'intestazione e' scritto **anche** nel backend
 * (`astrolog/api/app.py`, `TOKEN_HEADER`) e nessuna macchina tiene insieme le due case -- non
 * viaggia nello schema, quindi non si puo' generare. Se una cambia, l'altra tace.
 */
const CHIAVE_HEADER = "X-AstroLog-Token"

// The access token the page carries, or null when it carries none (as on the NAS).
const chiave = tokenFromPage(document)

// Typed API client: every request of the app goes through it, with the token when there is one.
export const api = createClient<paths>({
  baseUrl: "/",
  // Senza chiave NON si manda l'intestazione: e' il caso del NAS, e una intestazione vuota
  // sarebbe una chiave sbagliata, cioe' un 401 su ogni richiesta.
  ...(chiave === null ? {} : { headers: { [CHIAVE_HEADER]: chiave } }),
})

/** Un rifiuto con un corpo che dice perche', come quelli del backend. */
function rifiuto(status: number, code: string): Response {
  return new Response(JSON.stringify({ detail: { code } }), { status, headers: { "Content-Type": "application/json" } })
}

// The phone's key comes after the page, with the code: read at each request, not at the start.
if (suTelefono())
  api.use({
    onRequest({ request }) {
      const sua = chiaveDelTelefono()
      if (sua !== null) request.headers.set(CHIAVE_HEADER, sua)
      return request
    },
  })

// Taken off the list, over, or a password just set: the page comes back with its door (ADR 0058).
api.use({
  async onResponse({ response }) {
    if (response.status === 401 && (await response.clone().text()).includes("login_required"))
      ricarica()
    return undefined
  },
})

// Un errore senza corpo (il 502 di un proxy) darebbe `error` vuoto, e chi chiama `if (error)` non
// se ne accorgerebbe; una rete caduta lancerebbe l'errore del browser. Tutti e due diventano rifiuti.
api.use({
  async onResponse({ response }) {
    if (response.ok || (await response.clone().text()) !== "") return undefined
    return rifiuto(response.status, "no_body")
  },
  onError({ error }) {
    // un annullamento non e' un guasto: resta un'eccezione, che chi annulla scarta
    if (error instanceof DOMException && error.name === "AbortError") return undefined
    return rifiuto(503, "unreachable")
  },
})

/** I dati di una risposta, o il suo rifiuto lanciato com'e' (chi lo prende ne legge il codice). */
export async function datiOppureRifiuto<T>(
  risposta: Promise<{ data?: T; error?: unknown }>,
): Promise<T | undefined> {
  const { data, error } = await risposta
  if (error) throw error
  return data
}
