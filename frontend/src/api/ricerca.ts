import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import { t } from "../i18n"
import { api } from "./client"
import { codiceDi } from "./motivo"
import { PIANI, type QualePiano, RifiutoDelPiano } from "./pianoDellaNotte"
import type { components } from "./schema"

/** The Ricerca night as the page reads it (`POST /research/tonight`). */
export type PianoRicerca = components["schemas"]["ResearchPlan"]
/** A planned series of one star's minimum. */
export type Serie = components["schemas"]["Series"]
/** A proposal: a star's minimum tonight. */
export type Minimo = components["schemas"]["Minimum"]
/** A planned NEO or comet. */
export type InMoto = components["schemas"]["MovingBlock"]
/** A NEO or a comet within the setup's reach tonight. */
export type Proposto = components["schemas"]["MovingProposal"]
/** A planned visit to a pulsating variable. */
export type Visita = components["schemas"]["VisitBlock"]
/** A pulsating variable due for a visit tonight. */
export type DaVisitare = components["schemas"]["VisitProposal"]
/** A planned star the AAVSO asks for. */
export type Campagna = components["schemas"]["CampaignBlock"]
/** A star the AAVSO asks for, due tonight. */
export type CampagnaDaFare = components["schemas"]["CampaignProposal"]
/** A planned supernova. */
export type Supernova = components["schemas"]["SupernovaBlock"]
/** A supernova due tonight. */
export type SupernovaDaFare = components["schemas"]["SupernovaProposal"]
/** What the list says of a star looked for by name. */
export type StellaTrovata = components["schemas"]["StarFound"]
// What the page asks: setup, site, night, an action and what it needs.
type DomandaRicerca = components["schemas"]["ResearchAsk"]
/** An action and what it needs; setup, site and night come from the open plan. */
export type AzioneRicerca = Omit<Partial<DomandaRicerca>, "action"> & Pick<DomandaRicerca, "action">
/** Which night of Ricerca: setup, site and night of the section's filter. */
export type QualeRicerca = QualePiano & { site_id: number | null }

// The cache key of one Ricerca night.
const chiave = (q: QualeRicerca) => [PIANI, "ricerca", q.setup_id, q.site_id, q.night_id]
// The cache key of the binaries' list.
const ELENCO = ["research", "lists"] as const
/** A list the Ricerca downloads whole. */
export type ElencoIntero = components["schemas"]["ListOut"]["key"]
// The cache key of the NEOs and comets, a copy per site.
const MOBILI = ["research", "moving"] as const

// One ask of the page's route; a refusal keeps its code.
async function chiedi(q: QualeRicerca, domanda: AzioneRicerca): Promise<PianoRicerca> {
  const { data, error } = await api.POST("/api/v1/research/tonight", {
    body: { kind: "minimo", cycle: 0, ...q, ...domanda },
  })
  if (error) throw new RifiutoDelPiano(codiceDi(error))
  return data
}

/** The night opened: the saved plan, or the automatic one composed and saved. */
export function useRicerca(q: QualeRicerca) {
  return useQuery({
    queryKey: chiave(q),
    queryFn: () => chiedi(q, { action: "open" }),
    placeholderData: keepPreviousData,
    // the other plan's page may have made its own since
    staleTime: 0,
    retry: false,
  })
}

/** An action on the plan: the answer is the whole night, written over the open one. */
export function useAzioneRicerca(q: QualeRicerca) {
  const cache = useQueryClient()
  return useMutation({
    mutationFn: (domanda: AzioneRicerca) => chiedi(q, domanda),
    onSuccess: (piano) => cache.setQueryData(chiave(q), piano),
  })
}

/** A star looked for by name: changes nothing, says whether tonight has its minimum. */
export function useCercaStella(q: QualeRicerca) {
  return useMutation({
    mutationFn: async (name: string) => {
      const query = Object.fromEntries(Object.entries(q).filter(([, v]) => v !== null))
      const { data, error } = await api.GET("/api/v1/research/binaries/search", {
        params: { query: { name, ...query } },
      })
      if (error) throw new RifiutoDelPiano(codiceDi(error))
      return data
    },
  })
}

/** The local copy of a list: how the last download went, and when. */
export function useElenco(key: ElencoIntero) {
  return useQuery({
    queryKey: [...ELENCO, key],
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/research/lists/{key}", {
        params: { path: { key } },
      })
      if (error) throw new Error(t("state.serviceFailed"))
      return data
    },
  })
}

/** A site's copy of the NEOs and comets: how the last download went, and when. */
export function useInMoto(site_id: number) {
  return useQuery({
    queryKey: [...MOBILI, site_id],
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/research/moving", {
        params: { query: { site_id } },
      })
      if (error) throw new Error(t("state.serviceFailed"))
      return data
    },
  })
}

/** Downloads a site's NEOs and comets; the night is read again with them. */
export function useScaricaInMoto(site_id: number) {
  const cache = useQueryClient()
  return useMutation({
    mutationFn: async () => {
      const { data, error } = await api.POST("/api/v1/research/moving/refresh", {
        params: { query: { site_id } },
      })
      if (error) throw new Error(t("state.serviceFailed"))
      return data
    },
    onSuccess: async (stato) => {
      cache.setQueryData([...MOBILI, site_id], stato)
      if (stato.status === "ok") await cache.invalidateQueries({ queryKey: [PIANI, "ricerca"] })
    },
  })
}

/** Downloads a list; the night is read again with it. */
export function useScaricaElenco(key: ElencoIntero) {
  const cache = useQueryClient()
  return useMutation({
    mutationFn: async () => {
      const { data, error } = await api.POST("/api/v1/research/lists/{key}/refresh", {
        params: { path: { key } },
      })
      if (error) throw new Error(t("state.serviceFailed"))
      return data
    },
    onSuccess: async (stato) => {
      cache.setQueryData([...ELENCO, key], stato)
      if (stato.status === "ok") await cache.invalidateQueries({ queryKey: [PIANI, "ricerca"] })
    },
  })
}
