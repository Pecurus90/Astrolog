import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import { t } from "../i18n"
import { api } from "./client"

/** I progetti come li scrive il backend: li leggono Progetti e la carta della Dashboard. */
export function useProgetti(attiva = true) {
  return useQuery({
    queryKey: ["projects"],
    enabled: attiva,
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/projects")
      if (error) throw new Error(t("projects.failed"))
      return data
    },
  })
}

/**
 * I gesti della domanda della prima scansione fuori da Da confermare (ADR 0052): *Tutti finiti*
 * chiude la domanda, *Decido dopo* toglie le carte, *Riapri* le riporta. Dopo, si rileggono progetti e domande: il conto della barra e la sezione cambiano con loro.
 */
export function useDomandaDeiFiniti() {
  const cache = useQueryClient()
  const dopo = async () => {
    await cache.invalidateQueries({ queryKey: ["projects"] })
    await cache.invalidateQueries({ queryKey: ["review"] })
  }
  const tutti = useMutation({
    mutationFn: async () => {
      const { error } = await api.POST("/api/v1/projects/offers/finished")
      if (error) throw new Error(t("review.projects.failed"))
    },
    onSuccess: dopo,
  })
  const rimanda = useMutation({
    mutationFn: async () => {
      const { error } = await api.PUT("/api/v1/projects/offers/later", { body: { later: true } })
      if (error) throw new Error(t("review.projects.failed"))
    },
    onSuccess: dopo,
  })
  const riapri = useMutation({
    mutationFn: async () => {
      const { error } = await api.PUT("/api/v1/projects/offers/later", { body: { later: false } })
      if (error) throw new Error(t("review.projects.failed"))
    },
    onSuccess: dopo,
  })
  return { tutti, rimanda, riapri }
}
