import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import { t } from "../i18n"
import { MINUTO_MS } from "../tempo"
import { api } from "./client"
import { useImmagine } from "./immagine"
import { MENTRE_LEGGE_MS } from "./rilettura"
import type { components } from "./schema"

/** Answer of `GET /planner/events`: the events of the home site's sky, in time order. */
export type EventiDelCielo = components["schemas"]["PlannerEvents"]
/** One of them, with its clouds. */
export type Evento = EventiDelCielo["events"][number]
/** A satellite's passage before the Sun or the Moon. */
export type PassaggioDiSatellite = NonNullable<Evento["satellite"]>

// where the answer is kept, for the reading and for Riprova
const CHIAVE = ["planner", "events"]

/** The events, read again every minute: the round in the background may have rewritten them. */
export function useEventi() {
  return useQuery({
    queryKey: CHIAVE,
    refetchInterval: ({ state }) => (state.data?.state === "pending" ? MENTRE_LEGGE_MS : MINUTO_MS),
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/planner/events")
      if (error) throw new Error(t("state.unreachable"))
      return data as EventiDelCielo
    },
  })
}

/** Riprova: the satellites' orbits asked again, at most once every two hours. */
export function useRiprovaOrbite() {
  const cache = useQueryClient()
  return useMutation({
    mutationFn: async () => {
      const { data, error } = await api.POST("/api/v1/planner/events/refresh")
      if (error) throw new Error(t("state.unreachable"))
      return data as EventiDelCielo
    },
    onSuccess: (data) => cache.setQueryData(CHIAVE, data),
  })
}

/** The street map's bounds and who made it. */
export function useCartaStradale() {
  return useQuery({
    queryKey: ["planner", "ground"],
    staleTime: Infinity,
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/planner/ground")
      if (error) throw new Error(t("state.unreachable"))
      return data
    },
  })
}

/** A tile of the street map, in the browser's memory while it is in sight; `onMuta`: the map's
 *  own server does not answer. */
export function useTesseraStradale(
  { z, x, y }: { z: number; x: number; y: number },
  onMuta: () => void,
) {
  return useImmagine(`${z}/${x}/${y}`, async (signal) => {
    const r = await api.GET("/api/v1/planner/ground/{z}/{x}/{y}", {
      params: { path: { z, x, y } },
      parseAs: "blob",
      signal,
    })
    // [C RFC 9110 15.6.5: 504 Gateway Timeout]
    if (r.response.status === 504 && !signal.aborted) onMuta()
    return r
  })
}

/** What this computer's clock lacks, seconds, asked to a public time server through the backend. */
export function useScartoDellOrologio() {
  return useMutation({
    mutationFn: async () => {
      const chiesto = Date.now()
      const { data, error } = await api.POST("/api/v1/planner/clock")
      const avuto = Date.now()
      if (error) throw new Error(t("state.unreachable"))
      // [C RFC 5905 8: theta = 1/2 [(T2 - T1) + (T3 - T4)]]
      return { scarto_s: (data.received_ms - chiesto + data.replied_ms - avuto) / 2000 }
    },
  })
}
