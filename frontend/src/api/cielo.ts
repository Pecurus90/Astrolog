import { keepPreviousData, useQuery } from "@tanstack/react-query"

import { t } from "../i18n"
import { api } from "./client"
import type { components, operations } from "./schema"

/** A map of the photographed sky: its tiles on our server, whether it covers the place, credit. */
export type MappaDelCielo = components["schemas"]["SkyMapOut"]

/** A view of the sky and what the page's filters keep of it (`GET /sky/objects`). */
export type VistaDelCielo = operations["sky_objects_in_view"]["parameters"]["query"]
/** A point of the sky with its reach, same filters (`GET /sky/objects/at`). */
export type PuntoDelCielo = operations["sky_objects_at"]["parameters"]["query"]
/** An object to draw over the sky: label, group of the legend, ellipse, tonight, panels. */
export type OggettoSulCielo = components["schemas"]["SkyObjectOut"]
/** An object under a point, with its row of the Planner's lists. */
export type OggettoSotto = components["schemas"]["SkyUnderOut"]
/** One of the legend's groups. */
export type GruppoDelCielo = components["schemas"]["SkyGroup"]

/** The objects to draw over a view; null: none is asked. The ones there stay while others come. */
export function useOggettiDelCielo(vista: VistaDelCielo | null) {
  return useQuery({
    queryKey: ["planner", "sky", vista],
    enabled: vista !== null,
    placeholderData: keepPreviousData,
    queryFn: async () => {
      if (!vista) return null
      const { data, error } = await api.GET("/api/v1/sky/objects", { params: { query: vista } })
      if (error) throw new Error(t("state.unreachable"))
      return data
    },
  })
}

/** Everything under a point of the sky, the largest first; null: no point. */
export function useOggettiSotto(punto: PuntoDelCielo | null) {
  return useQuery({
    queryKey: ["planner", "under", punto],
    enabled: punto !== null,
    queryFn: async () => {
      if (!punto) return []
      const { data, error } = await api.GET("/api/v1/sky/objects/at", { params: { query: punto } })
      if (error) throw new Error(t("state.unreachable"))
      return data.objects
    },
  })
}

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
