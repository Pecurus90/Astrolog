import { useState } from "react"
import { keepPreviousData, useQuery } from "@tanstack/react-query"

import { t } from "../i18n"
import { api } from "./client"
import { useImmagine } from "./immagine"
import type { components } from "./schema"
import { MINUTO_MS } from "../tempo"

/** The Sun, the Moon or a planet: the bodies the Solar system mode plans. */
export type Corpo = components["schemas"]["PlannerBody"]["body"]
/** Answer of `GET /planner/bodies/{body}`: how it looks, when to shoot it, from the home site. */
export type DatiDelCorpo = components["schemas"]["PlannerBody"]
/** How the body looks at the instant asked. */
export type Faccia = components["schemas"]["BodyFace"]
/** One of Jupiter's moons at the instant asked. */
export type LunaDiGiove = components["schemas"]["MoonThen"]
/** What one of them does in the night: over Jupiter, behind it, in its shadow. */
export type PassaggioDiLuna = components["schemas"]["MoonStretch"]
/** The body in the site's sky: altitude, best moment, days, curve. */
export type CorpoDalSito = components["schemas"]["BodyHere"]
/** Body of `POST /planner/bodies/{body}/frame`: one setup, its Barlow, filter, angle, mosaic. */
export type CampoChiesto = components["schemas"]["BodyFrameIn"]
/** Its answer: the body in the field, sampling, longest video, panels. */
export type CampoDelCorpo = components["schemas"]["PlannerBodyFrame"]
/** The two lights the Sun's picture comes in. */
export type LuceDelSole = components["schemas"]["SunLight"]
/** A rectangle drawn on the disc, by two opposite corners. */
export type ZonaDelMosaico = NonNullable<NonNullable<CampoChiesto["mosaic"]>["zone"]>
/** The filter the critical ratio is computed for. */
export type FiltroPlanetario = CampoDelCorpo["filters"][number]["key"]

/** A body at an instant; `at` null: now, asked again every minute. */
export function useCorpo(corpo: Corpo, at: string | null, acceso = true) {
  return useQuery({
    enabled: acceso,
    queryKey: ["planner", "body", corpo, at],
    // the next hour of the same body takes the place of this one, never another body's
    placeholderData: (prima: DatiDelCorpo | undefined) =>
      prima?.body === corpo ? prima : undefined,
    // left open, the page follows the sky; a chosen instant stays as it is
    refetchInterval: at === null ? MINUTO_MS : false,
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/planner/bodies/{body}", {
        params: { path: { body: corpo }, query: at === null ? {} : { at } },
      })
      if (error) throw new Error(t("state.unreachable"))
      return data as DatiDelCorpo
    },
  })
}

/** The body in a setup's field; asked only when there is a setup. */
export function useCampoDelCorpo(corpo: Corpo, chiesto: CampoChiesto, acceso: boolean) {
  return useQuery({
    queryKey: ["planner", "body-frame", corpo, chiesto],
    enabled: acceso,
    placeholderData: keepPreviousData,
    queryFn: async () => {
      const { data, error } = await api.POST("/api/v1/planner/bodies/{body}/frame", {
        params: { path: { body: corpo } },
        body: chiesto,
      })
      if (error) throw new Error(t("state.unreachable"))
      return { ...data, body: corpo } as CampoDelCorpo & { body: Corpo }
    },
  })
}

/** The maps shipped with the app and who to thank for each. */
export function useMappeDeiCorpi() {
  return useQuery({
    queryKey: ["planner", "globes"],
    staleTime: Infinity,
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/planner/globes")
      if (error) throw new Error(t("state.unreachable"))
      return data
    },
  })
}

/** A map by its file's name, in the browser's memory; null: this body has none. */
export function useMappa(url: string | null): string | null {
  const file = url?.split("/").at(-1) ?? null
  return useImmagine(file, (signal) =>
    api.GET("/api/v1/planner/globes/{file}", {
      params: { path: { file: file as "moon.webp" } },
      parseAs: "blob",
      signal,
    }),
  )
}

/** The Sun's activity as the background round wrote it; looked at more often until it has. */
export function useAttivitaDelSole() {
  return useQuery({
    queryKey: ["sun-activity"],
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/sun/activity")
      if (error) throw new Error(t("state.unreachable"))
      return data
    },
    refetchInterval: (q) => (q.state.data?.card ? 10 * MINUTO_MS : MINUTO_MS / 4),
  })
}

/** The Sun's last picture in a light; null: not looking at the Sun. */
export function useSoleDiOggi(luce: LuceDelSole | null) {
  // the address of the picture that did not arrive
  const [persa, setPersa] = useState<string | null>(null)
  const sole = useQuery({
    queryKey: ["planner", "sun", luce],
    enabled: luce !== null,
    retry: false,
    refetchInterval: 10 * MINUTO_MS,
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/planner/sun/{light}", {
        params: { path: { light: luce ?? "white" } },
      })
      if (error) throw new Error(t("state.unreachable"))
      return data
    },
  })
  const url = sole.data && luce ? sole.data.url : null
  const foto = useImmagine(url, async (signal) => {
    const risposta = await api
      .GET("/api/v1/planner/sun/{light}/picture", {
        params: { path: { light: luce ?? "white" } },
        parseAs: "blob",
        signal,
      })
      .catch(() => ({ data: undefined }))
    if (!signal.aborted) setPersa(risposta.data ? null : url)
    return risposta
  })
  // a later round that fails leaves the picture there was
  const manca = (sole.isError && !sole.data) || (url !== null && persa === url)
  return { dati: sole.data ?? null, foto, manca }
}

/** What is under a click on the Moon; null: nothing clicked. */
export function useNomeDellaLuna(punto: { x: number; y: number } | null, at: string | null) {
  return useQuery({
    queryKey: ["planner", "moon-name", punto, at],
    enabled: punto !== null,
    staleTime: Infinity,
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/planner/moon/name", {
        params: { query: { x: punto?.x ?? 0, y: punto?.y ?? 0, ...(at === null ? {} : { at }) } },
      })
      if (error) throw new Error(t("state.unreachable"))
      return data.feature
    },
  })
}

/** An opposition, or a greatest elongation, as the home site sees it. */
export type StagioneDelPianeta = components["schemas"]["BodySeason"]

/** A planet's next ones, from now whatever hour one looks at. */
export function useStagioniDelPianeta(corpo: Corpo) {
  return useQuery({
    queryKey: ["planner", "body-seasons", corpo],
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/planner/bodies/{body}/seasons", {
        params: { path: { body: corpo } },
      })
      if (error) throw new Error(t("state.unreachable"))
      return data
    },
  })
}

/** A crater or a mountain near the terminator. */
export type RilievoLunare = components["schemas"]["Relief"]

/** What stands out on the Moon at the instant looked at. */
export function useTerminatore(at: string | null) {
  return useQuery({
    queryKey: ["planner", "moon-terminator", at],
    enabled: at !== null,
    placeholderData: keepPreviousData,
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/planner/moon/terminator", {
        params: { query: at === null ? {} : { at } },
      })
      if (error) throw new Error(t("state.unreachable"))
      return data as components["schemas"]["MoonTerminator"]
    },
  })
}
