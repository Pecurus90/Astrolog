import { useQuery } from "@tanstack/react-query"

import { t } from "../i18n"
import { api } from "./client"
import { useImmagine } from "./immagine"
import { MENTRE_LEGGE_MS } from "./rilettura"
import type { components } from "./schema"

/** The sky that does not change with the night: stars, constellation figures, ecliptic. */
export type CartaDelCielo = components["schemas"]["SkyChart"]
/** Tonight over the home site: the sky's turn, Sun, Moon and planets, the site's edges. */
export type NotteDelCielo = components["schemas"]["SkyNight"]
/** An object of the archive on the dome, with its hours. */
export type OggettoRipreso = components["schemas"]["ShotObject"]
/** The three ways to see the sky (glossary `sky_view`): Cupola, Sfera, Dentro. */
export type Vista = "dome" | "sphere" | "inside"

/** The fixed sky, once: the browser keeps it until the app changes it. */
export function useCartaDelCielo(acceso: boolean) {
  return useQuery({
    queryKey: ["sky", "chart"],
    enabled: acceso,
    staleTime: Infinity,
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/sky/chart")
      if (error) throw new Error(t("state.unreachable"))
      // the client's types lose the pairs of the schema
      return data as CartaDelCielo
    },
  })
}

// at the site's noon tonight becomes the next night: the page left open follows it
const OGNI_ORA_MS = 60 * 60 * 1000

/** Tonight's sky over the home site; its key is `/tonight`'s, so a site changed reads it again. */
export function useNotteDelCielo(acceso: boolean) {
  return useQuery({
    queryKey: ["tonight", "dome"],
    enabled: acceso,
    staleTime: OGNI_ORA_MS,
    refetchInterval: (q) => (q.state.data?.state === "pending" ? MENTRE_LEGGE_MS : OGNI_ORA_MS),
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/sky/night")
      if (error) throw new Error(t("state.unreachable"))
      return data as NotteDelCielo
    },
  })
}

/** What the archive holds, where it is in the sky, with its hours. */
export function useCieloRipreso(acceso: boolean) {
  return useQuery({
    queryKey: ["planner", "shot"],
    enabled: acceso,
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/sky/shot")
      if (error) throw new Error(t("state.unreachable"))
      return data.objects
    },
  })
}

/** The Milky Way's light, a picture in the browser's memory. */
export function useViaLattea(acceso: boolean): string | null {
  return useImmagine(acceso ? "via-lattea" : null, (signal) =>
    api.GET("/api/v1/sky/milky-way", { parseAs: "blob", signal }),
  )
}
