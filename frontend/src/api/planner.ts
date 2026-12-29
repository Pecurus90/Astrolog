import {
  keepPreviousData,
  useMutation,
  useQueries,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query"

import { t } from "../i18n"
import { api } from "./client"
import { MENTRE_LEGGE_MS } from "./rilettura"
import type { components, operations } from "./schema"

/** Query of `GET /planner/list`: which list, the Criteri's filters, order, altitude, Moon band. */
export type ListQuery = NonNullable<operations["planner_list_rows"]["parameters"]["query"]>
/** Answer of `GET /planner/list`: tonight's rows of one list, its state; CieloLista draws it. */
export type PlannerList = components["schemas"]["PlannerList"]
/** One object of a Planner list: catalogue data, visibility tonight, frames shot, its project. */
export type ListRow = components["schemas"]["ListRow"]
/** Answer of `GET /planner/object/{key}`: the object's card tonight and over the year. */
export type PlannerObject = components["schemas"]["PlannerObject"]
/** One hit of the name search (`GET /planner/search`): designation, type, position. */
export type NameRow = components["schemas"]["NameRow"]
/** The band whose Moon rule counts for the object's card; `none`: the Moon does not count. */
export type MoonChoice = NonNullable<ListQuery["moon"]>

/** Objects by name, the Criteri do not count (`GET /planner/search`). Blank: nothing asked. */
export function useCercaNome(q: string, limite?: number) {
  const scritto = q.trim()
  return useQuery({
    queryKey: ["planner", "search", scritto, limite],
    enabled: scritto !== "",
    placeholderData: keepPreviousData,
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/planner/search", {
        params: { query: { q: scritto, ...(limite === undefined ? {} : { limit: limite }) } },
      })
      if (error) throw new Error(t("state.unreachable"))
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
      if (error) throw new Error(t("state.unreachable"))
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
      if (error) throw new Error(t("state.unreachable"))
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
      if (error) throw new Error(t("state.unreachable"))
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
    refetchInterval: (q) =>
      inPreparazione(q.state.data?.state) || q.state.data?.season === "pending"
        ? MENTRE_LEGGE_MS
        : false,
    queryFn: async () => {
      const { data, error, response } = await api.GET("/api/v1/planner/object/{key}", {
        params: { path: { key: key ?? "" }, query: { altitude_deg: altitudine, moon: luna } },
      })
      // 404: an old ?sel= link or a removed object; anything else, the backend failed
      if (error) throw new Error(t(response.status === 404 ? "object.gone" : "state.unreachable"))
      return data
    },
  })
}

/** Body of `POST .../frame`: rigs or trial setup, angle, mosaic grid, centre, altitude. */
export type FrameIn = components["schemas"]["FrameIn"]
/** Answer of `POST .../frame`: the object's outline and each setup's field, for Inquadra. */
export type PlannerFrame = components["schemas"]["PlannerFrame"]
/** One setup's field on the object: sizes, scale, focal, fit, panel corners, sampling. */
export type SetupFrame = components["schemas"]["SetupFrame"]
/** Inquadra's trial setup: focal, factor, pixels, aperture; only to look, never saved. */
export type TrialIn = components["schemas"]["TrialIn"]
/** Body of `POST .../create`: a rig (`rig_id`) or the trial setup, plus scheme and edited rows. */
export type CreateIn = components["schemas"]["CreateIn"]
/** Answer of `POST .../create`: Crea's proposed rows, hours and project, nothing written. */
export type PlannerCreate = components["schemas"]["PlannerCreate"]
/** A sensor offered for the trial setup (`GET /planner/sensors`): pixels, size, colour. */
export type SensorOut = components["schemas"]["SensorOut"]

/** Why the field has no answer: the object is gone, a rig lacks its field, or the backend. */
export type ErroreCampo = "not_found" | "no_field" | "failed"

/** The object in the field of each setup at the angle and mosaic asked (`POST .../frame`). */
export function useCampoPlanner(key: string, domanda: FrameIn, attiva = true) {
  return useQuery({
    queryKey: ["planner", "frame", key, domanda],
    enabled: attiva,
    placeholderData: keepPreviousData,
    retry: false,
    queryFn: async () => {
      const { data, error, response } = await api.POST("/api/v1/planner/object/{key}/frame", {
        params: { path: { key } },
        body: domanda,
      })
      if (error) {
        const codice: ErroreCampo =
          response.status === 404 ? "not_found" : response.status === 409 ? "no_field" : "failed"
        throw new Error(codice)
      }
      // openapi-fetch widens the points' [x, y] pairs to number[]: the schema's own type
      return data as PlannerFrame
    },
  })
}

/** One field per setup of the list, as `useCampoPlanner` (the Setup popover: each row its own field). */
export function useCampiDeiSetup(key: string, domande: readonly FrameIn[], attiva: boolean) {
  return useQueries({
    queries: domande.map((domanda) => ({
      queryKey: ["planner", "frame", key, domanda],
      enabled: attiva,
      retry: false,
      queryFn: async () => {
        const { data, error } = await api.POST("/api/v1/planner/object/{key}/frame", {
          params: { path: { key } },
          body: domanda,
        })
        if (error) throw new Error("failed")
        return data as PlannerFrame
      },
    })),
  })
}

/** Crea's proposal for this object and setup (`POST .../create`): name, best month, rows. */
export function useCreaPlanner(key: string, domanda: CreateIn, attiva = true) {
  return useQuery({
    queryKey: ["planner", "create", key, domanda],
    enabled: attiva,
    placeholderData: keepPreviousData,
    refetchInterval: (q) => (q.state.data?.sky === "pending" ? MENTRE_LEGGE_MS : false),
    queryFn: async () => {
      const { data, error } = await api.POST("/api/v1/planner/object/{key}/create", {
        params: { path: { key } },
        body: domanda,
      })
      if (error) throw new Error(t("state.unreachable"))
      return data
    },
  })
}

/** Our sensors for the trial setup, those made for `primo` first (`GET /planner/sensors`). */
export function useSensori(
  attiva: boolean,
  primo: "deep_sky" | "planetary" | "solar" = "deep_sky",
) {
  return useQuery({
    queryKey: ["planner", "sensors", primo],
    enabled: attiva,
    staleTime: Infinity,
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/planner/sensors", {
        params: { query: { first: primo } },
      })
      if (error) throw new Error(t("state.unreachable"))
      return data
    },
  })
}

/** Attrezzatura's rigs, as Progetti's Modifica reads them. */
export function useSetupDellAttrezzatura() {
  return useQuery({
    queryKey: ["gear"],
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/gear")
      if (error) throw new Error(t("state.unreachable"))
      return data
    },
  })
}

// The sky round rewrites these: read again until ready (as Notti while scanning).
function inPreparazione(stato: PlannerList["state"] | undefined): boolean {
  return stato === "pending" || stato === "stale"
}
