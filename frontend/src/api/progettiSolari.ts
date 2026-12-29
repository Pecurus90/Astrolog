import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import { t } from "../i18n"
import { api } from "./client"
import { codiceDi } from "./motivo"
import type { components } from "./schema"

/** A body saved from the Planner, as Progetti lists it. */
export type ProgettoSolare = components["schemas"]["SolarProjectRow"]
/** The same with its zone where it is on the disc at an instant: what the Planner opens on. */
export type ProgettoSolareAperto = components["schemas"]["SolarProjectDetail"]
/** What the Planner sends to save a body. */
export type ProgettoSolareChiesto = components["schemas"]["SolarProjectIn"]

// the queries of the saved bodies, read again together after a gesture
const CHIAVE = ["solar-projects"] as const

/** Every saved body, last made first. */
export function useProgettiSolari(attiva: boolean) {
  return useQuery({
    queryKey: CHIAVE,
    enabled: attiva,
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/solar-projects")
      if (error) throw new Error(t("state.unreachable"))
      return data
    },
  })
}

/** One saved body with its zone at an instant, null: now; null id: none asked. A project that is
 *  gone answers null, not an error. */
export function useProgettoSolare(id: number | null, at: string | null) {
  return useQuery({
    queryKey: [...CHIAVE, id, at],
    enabled: id !== null,
    // the next hour of the same project takes the place of this one, never another's
    placeholderData: (prima: ProgettoSolareAperto | null | undefined) =>
      prima?.id === id ? prima : undefined,
    queryFn: async (): Promise<ProgettoSolareAperto | null> => {
      const { data, response } = await api.GET("/api/v1/solar-projects/{project_id}", {
        params: { path: { project_id: id ?? 0 }, query: at === null ? {} : { at } },
      })
      if (data) return data
      if (response.status === 404) return null
      throw new Error(t("state.unreachable"))
    },
  })
}

/** The project a refusal says is already there with the same choices. */
function giaSalvato(error: unknown): number | null {
  if (codiceDi(error) !== "project_exists") return null
  return (error as { detail: { project_id: number } }).detail.project_id
}

/** Salva come progetto, or Aggiorna with an id: the id of the project that has these choices, and
 *  whether it is born now. */
export function useSalvaProgettoSolare() {
  const cache = useQueryClient()
  return useMutation({
    mutationFn: async ({
      id,
      body,
      stessaZona,
    }: {
      id: number | null
      body: ProgettoSolareChiesto
      /** The project's own zone, not drawn again: its place stays, even behind the limb. */
      stessaZona: boolean
    }) => {
      const { data, error } =
        id === null
          ? await api.POST("/api/v1/solar-projects", { body })
          : await api.PUT("/api/v1/solar-projects/{project_id}", {
              params: { path: { project_id: id } },
              body: { ...body, same_zone: stessaZona },
            })
      if (data) {
        // at that hour the zone is already the new one, before any reading again
        cache.setQueryData([...CHIAVE, data.id, body.at ?? null], data)
        return { id: data.id, nuovo: id === null }
      }
      const altro = giaSalvato(error)
      if (altro === null) throw new Error(t("planner.save.failed"))
      return { id: altro, nuovo: false }
    },
    onSuccess: () => void cache.invalidateQueries({ queryKey: CHIAVE }),
  })
}

/** Elimina: the saved body goes. */
export function useEliminaProgettoSolare(id: number, onVia: () => void) {
  const cache = useQueryClient()
  return useMutation({
    mutationFn: async () => {
      const { error } = await api.DELETE("/api/v1/solar-projects/{project_id}", {
        params: { path: { project_id: id } },
      })
      if (error) throw new Error(t("projects.delete.failed"))
    },
    onSuccess: async () => {
      onVia()
      // the list alone: its card, still there, would ask for what is gone
      await cache.invalidateQueries({ queryKey: CHIAVE, exact: true })
    },
  })
}
