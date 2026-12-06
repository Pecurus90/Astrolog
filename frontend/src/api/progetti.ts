import { useQuery } from "@tanstack/react-query"

import { t } from "../i18n"
import { api } from "./client"

/** I progetti come li scrive il backend: li leggono Progetti e la carta della Dashboard. */
export function useProgetti() {
  return useQuery({
    queryKey: ["projects"],
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/projects")
      if (error) throw new Error(t("projects.failed"))
      return data
    },
  })
}
