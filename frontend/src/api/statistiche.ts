import { keepPreviousData, useQuery } from "@tanstack/react-query"

import { t } from "../i18n"
import { api } from "./client"
import type { components, operations } from "./schema"

/** Statistics of a site: a year beside another. */
export type Statistiche = components["schemas"]["StatisticsOut"]
/** One measure of the frames, night by night. */
export type Capacita = components["schemas"]["StatsQuality"]
/** Months by years of one measure. */
export type Stagioni = components["schemas"]["StatsSeasons"]
/** A cell of that grid. */
export type Casella = components["schemas"]["StatsCell"]
/** An axis with its round values. */
export type Asse = components["schemas"]["StatsAxis"]
/** A setup used at the site. */
export type SetupUsato = components["schemas"]["StatsRig"]
/** What the page is asked: site, years and setup, as the address keeps them. */
export type Domanda = NonNullable<operations["statistics"]["parameters"]["query"]>
/** The same for the night by night chart. */
export type DomandaCapacita = NonNullable<operations["quality"]["parameters"]["query"]>
/** The same for the seasons. */
export type DomandaStagioni = NonNullable<operations["seasons"]["parameters"]["query"]>
/** A line's points: 0-1 along the period, and the value. */
export type PuntiDellaLinea = components["schemas"]["StatsSpot"][]
/** The measures of the grid. */
export type MisuraDelleStagioni = NonNullable<DomandaStagioni["measure"]>

/** The page; changing a choice keeps what was there until the new one comes. */
export function useStatistiche(query: Domanda) {
  return useQuery({
    queryKey: ["statistics", query],
    placeholderData: keepPreviousData,
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/statistics", { params: { query } })
      if (error) throw new Error(t("stats.failed"))
      return data
    },
  })
}

/** The night by night chart of one measure. */
export function useCapacita(query: DomandaCapacita) {
  return useQuery({
    queryKey: ["statistics", "quality", query.measure, query] as const,
    // another measure has another unit: its old numbers do not stay
    placeholderData: (prima, chiesta) =>
      chiesta?.queryKey[2] === query.measure ? prima : undefined,
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/statistics/quality", { params: { query } })
      if (error) throw new Error(t("stats.failed"))
      return data
    },
  })
}

/** Months by years of one measure. */
export function useStagioni(query: DomandaStagioni) {
  return useQuery({
    queryKey: ["statistics", "seasons", query],
    placeholderData: keepPreviousData,
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/statistics/seasons", { params: { query } })
      if (error) throw new Error(t("stats.failed"))
      return data
    },
  })
}
