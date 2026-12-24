import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import { api } from "./client"
import { codiceDi } from "./motivo"
import type { components } from "./schema"

/** The night plan as the page reads it (`POST /stanotte/piano/pagina`). */
export type PianoPagina = components["schemas"]["PagePlan"]
/** What the page asks: the plan's setup and night, an action and what it needs. */
type DomandaPiano = components["schemas"]["PageAsk"]
/** An action and what it needs; setup and night come from the open plan. */
export type AzionePiano = Omit<Partial<DomandaPiano>, "action"> & Pick<DomandaPiano, "action">

/** A refusal of the plan's route: its code (`no_active_site`, `no_room`, ...). */
export class RifiutoDelPiano extends Error {
  // keeps the refusal's code; without one, the route failed
  constructor(readonly codice: string | undefined) {
    super(codice ?? "plan")
  }
}

/** The code of a refused ask, for the line that says it: "" without a code, null when none was. */
export const codiceDelRifiuto = (e: unknown): string | null =>
  e instanceof RifiutoDelPiano ? (e.codice ?? "") : e ? "" : null

/** The address asks a night gone by (an old tab, a bookmark) or no date: tonight's instead. */
export const notteSuperata = (codice: string | null): boolean =>
  codice === "notte_passata" || codice === "notte_non_valida"

/** The night's plans in the cache, Deep sky and Ricerca: the settings that move them say this. */
export const PIANI = "night-plan"

/** Which plan: the setup chosen in the dropdown and the night of the strip. */
export type QualePiano = { setup_id: number | null; night_id: string | null }

// The cache key of one plan: setup and night.
const chiave = (q: QualePiano) => [PIANI, "deepsky", q.setup_id, q.night_id]

// One ask of the page's route; a refusal keeps its code.
async function chiedi(q: QualePiano, domanda: AzionePiano): Promise<PianoPagina> {
  const { data, error } = await api.POST("/api/v1/stanotte/piano/pagina", {
    body: { panel: 0, ...q, ...domanda },
  })
  if (error) throw new RifiutoDelPiano(codiceDi(error))
  return data
}

/** The plan opened: the saved one, or the automatic one the backend composes and saves; its
 * answer brings the dropdown's setups too. A failure shows at once (board v100 `errore`). */
export function usePianoDellaNotte(q: QualePiano, attiva: boolean) {
  return useQuery({
    queryKey: chiave(q),
    queryFn: () => chiedi(q, { action: "open" }),
    enabled: attiva,
    placeholderData: keepPreviousData,
    // the Ricerca page may have made its own plan since: `other_site_id` is read again
    staleTime: 0,
    retry: false,
  })
}

/** An action on the plan: the answer is the whole plan, written over the open one. */
export function useAzioneSulPiano(q: QualePiano) {
  const cache = useQueryClient()
  return useMutation({
    mutationFn: (domanda: AzionePiano) => chiedi(q, domanda),
    onSuccess: (piano) => cache.setQueryData(chiave(q), piano),
  })
}
