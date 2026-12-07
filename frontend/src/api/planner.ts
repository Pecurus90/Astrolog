import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import { t } from "../i18n"
import { api } from "./client"
import { MENTRE_LEGGE_MS } from "./rilettura"
import type { components, operations } from "./schema"

export type ListQuery = NonNullable<operations["planner_list_rows"]["parameters"]["query"]>
export type PlannerList = components["schemas"]["PlannerList"]
export type ListRow = components["schemas"]["ListRow"]
export type PlannerObject = components["schemas"]["PlannerObject"]
export type NameRow = components["schemas"]["NameRow"]
export type MoonChoice = NonNullable<ListQuery["moon"]>

/** Objects by name, the Criteri do not count (`GET /planner/search`). Blank: nothing asked. */
export function useCercaNome(q: string, limite: number) {
  const scritto = q.trim()
  return useQuery({
    queryKey: ["planner", "search", scritto, limite],
    enabled: scritto !== "",
    placeholderData: keepPreviousData,
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/planner/search", {
        params: { query: { q: scritto, limit: limite } },
      })
      if (error) throw new Error(t("planner.failed"))
      return data
    },
  })
}

/** Sesame of the CDS for a name the catalogue lacks; asked only when `chiedi`. */
export function useCercaOnline(nome: string, chiedi: boolean) {
  const scritto = nome.trim()
  return useQuery({
    queryKey: ["planner", "online", scritto],
    enabled: chiedi && scritto !== "",
    staleTime: Infinity,
    queryFn: async () => {
      const { data, error } = await api.POST("/api/v1/planner/online", {
        body: { name: scritto },
      })
      if (error) throw new Error(t("planner.failed"))
      return data
    },
  })
}

/** "Vola fin l\u00ec" on an object found online: adds it, the answer is its key. */
export function useAggiungi() {
  const cache = useQueryClient()
  return useMutation({
    mutationFn: async (nome: string) => {
      const { data, error } = await api.POST("/api/v1/planner/added", { body: { name: nome } })
      if (error) throw new Error(t("planner.failed"))
      return data.key
    },
    onSuccess: () => cache.invalidateQueries({ queryKey: ["planner"] }),
  })
}

/** A list of tonight, as the sky round wrote it (`GET /planner/list`). */
export function useListaPlanner(query: ListQuery, attiva = true) {
  return useQuery({
    queryKey: ["planner", "list", query],
    enabled: attiva,
    placeholderData: keepPreviousData,
    refetchInterval: (q) => (inPreparazione(q.state.data?.state) ? MENTRE_LEGGE_MS : false),
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/planner/list", { params: { query } })
      if (error) throw new Error(t("planner.failed"))
      return data
    },
  })
}

/** One object's card tonight and over the year (`GET /planner/object/{key}`). */
export function useOggettoPlanner(key: string | null, altitudine: number | null, luna: MoonChoice) {
  return useQuery({
    queryKey: ["planner", "object", key, altitudine, luna],
    enabled: key !== null,
    placeholderData: keepPreviousData,
    refetchInterval: (q) => (inPreparazione(q.state.data?.state) ? MENTRE_LEGGE_MS : false),
    queryFn: async () => {
      const { data, error, response } = await api.GET("/api/v1/planner/object/{key}", {
        params: { path: { key: key ?? "" }, query: { altitude_deg: altitudine, moon: luna } },
      })
      // 404: an old ?sel= link or a removed object; anything else, the backend failed
      if (error) throw new Error(t(response.status === 404 ? "archive.gone" : "planner.failed"))
      return data
    },
  })
}

// The sky round rewrites these: read again until ready (as Notti while scanning).
function inPreparazione(stato: PlannerList["state"] | undefined): boolean {
  return stato === "pending" || stato === "stale"
}
