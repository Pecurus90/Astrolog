import { keepPreviousData, useQuery } from "@tanstack/react-query"

import { t } from "../i18n"
import { api } from "./client"
import type { components } from "./schema"

/** A map of the photographed sky: its tiles on our server, whether it covers the place, credit. */
export type MappaDelCielo = components["schemas"]["SkyMapOut"]

/** The maps to put under the field, each judged at this declination (`GET /sky/maps`). */
export function useMappeDelCielo(dec: number, attiva: boolean) {
  return useQuery({
    queryKey: ["sky", "maps", dec],
    enabled: attiva,
    placeholderData: keepPreviousData,
    // the maps are the app's own list: they change with it alone
    staleTime: Infinity,
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/sky/maps", {
        params: { query: { dec_deg: dec } },
      })
      if (error) throw new Error(t("state.unreachable"))
      return data.maps
    },
  })
}
