import { useQuery } from "@tanstack/react-query"

import { t } from "../i18n"
import { api } from "./client"
import { useImmagine } from "./immagine"
import type { components } from "./schema"

/** The control tower: a card per setup and the night's diary. */
export type Torre = components["schemas"]["Tower"]
/** A setup's night. */
export type SchedaTorre = components["schemas"]["TowerCard"]
/** An event as a card keeps it. */
export type EventoTorre = components["schemas"]["TowerEntry"]
/** A line of the diary, with whose it is. */
export type RigaDiario = components["schemas"]["DiaryEntry"]
/** A card's charts, placed. */
export type GraficiTorre = components["schemas"]["TowerCharts"]
/** The curve of the last autofocus, placed. */
export type CurvaDelFuoco = NonNullable<GraficiTorre["focus"]>
/** One of them. */
export type GraficoTorre = components["schemas"]["TowerChart"]

// how often the open page reads the night again: a change is sent at once (ACCORDO)
const OGNI_MS = 5_000
// how often an open chart does: it moves frame by frame
const GRAFICI_OGNI_MS = 15_000
// how often the round mark does, on every page
const TESTA_OGNI_MS = 60_000

/** The page, read again while it is in sight. */
export function useTorre() {
  return useQuery({
    queryKey: ["tower"],
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/tower")
      if (error) throw new Error(t("tower.failed"))
      return data
    },
    refetchInterval: OGNI_MS,
    staleTime: 0,
  })
}

/** The round mark in the frame: whether to show it and how many setups are shooting. */
export function useTestaDellaTorre() {
  return useQuery({
    queryKey: ["tower", "head"],
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/tower/head")
      if (error) throw new Error(t("tower.failed"))
      return data
    },
    refetchInterval: TESTA_OGNI_MS,
  })
}

/** The charts of a card, asked when one is opened. */
export function useGraficiTorre(setup: number) {
  return useQuery({
    queryKey: ["tower", "charts", setup],
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/tower/{setup_id}/charts", {
        params: { path: { setup_id: setup } },
      })
      if (error) throw new Error(t("tower.chart.failed"))
      return data
    },
    refetchInterval: GRAFICI_OGNI_MS,
    staleTime: 0,
  })
}

/** The picture of the setup's last frame; null while it is read or without one. */
export function useFotoTorre({ setup_id, picture }: SchedaTorre): string | null {
  return useImmagine(picture ? `${setup_id} ${picture.frame_id}` : null, (signal) =>
    api.GET("/api/v1/tower/{setup_id}/picture", {
      params: { path: { setup_id } },
      parseAs: "blob",
      signal,
    }),
  )
}

/** What the plugin told of a saved night. */
export function useDiarioDellaNotte(notte: number) {
  return useQuery({
    queryKey: ["nights", "diary", notte],
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/nights/{night_id}/diary", {
        params: { path: { night_id: notte } },
      })
      if (error) throw new Error(t("state.unreachable"))
      return data
    },
  })
}
