import { useMutation, useQueryClient } from "@tanstack/react-query"

import { t } from "../i18n"
import { api } from "./client"
import { codiceDi } from "./motivo"
import type { components } from "./schema"
import type { ProjectDetail as Dettaglio, GoalIn as Obiettivo } from "./tipi"

/** Body of `POST /projects` from Planner's Salva: object, rig, name, framing, goal, star rows. */
export type ProgettoNuovo = components["schemas"]["ProjectCreate"]
/** Body of `PATCH /projects/{id}`: sent fields win, missing ones stay; also Annulla's undo. */
export type ProgettoCambiato = components["schemas"]["ProjectEdit"]

/** Planner's Salva: a new project, or the one of this object and setup. */
export type Salvataggio =
  | { nuovo: ProgettoNuovo }
  | { id: number; cambi: Omit<ProgettoCambiato, "confirm">; conferma: boolean }

/** How a save ended: saved (with what Annulla puts back), asked first, or already there. */
export type Esito =
  | { ok: true; id: number; aggiornato: boolean; prima: ProgettoCambiato | null }
  | { ok: false; codice: "hours_would_drop"; perse: number }
  | { ok: false; codice: "project_exists" }

/** What a goal row needs, shared by a saved plan's row and Crea's proposed filter row. */
type RigaConObiettivo = {
  [K in "goal_s" | "exposure_s" | "gain" | "offset" | "binning"]: number | null
} & { filter_name: string | null }

/** One goal row as the project writes it, for `panel` (0 the whole field). */
export function obiettivoDi(x: RigaConObiettivo, panel: number): Obiettivo {
  return {
    filter: x.filter_name,
    panel,
    goal_s: x.goal_s,
    exposure_s: x.exposure_s,
    gain: x.gain,
    offset: x.offset,
    binning: x.binning,
  }
}

/** The project as it was, as a PATCH that writes it back (rows Gear no longer names stay out). */
function comeEra(d: Dettaglio): ProgettoCambiato {
  const righe = (ruolo: "light" | "stars"): Obiettivo[] =>
    d.plan
      .filter((g) => g.role === ruolo && (g.filter_key === "" || g.filter_name !== null))
      .map((g) => obiettivoDi(g, g.panel))
  return {
    name: d.name,
    framing: d.framing,
    goals: righe("light"),
    stars: righe("stars"),
    priority: d.priority,
    // a goal raised reopens a finished project: Annulla closes it again
    finished: d.finished_at !== null,
    confirm: true,
  }
}

// Code and lost seconds a 409 on PATCH carries in its detail, or nothing.
function dettaglioDi(error: unknown): { code?: string; lost_s?: number } {
  return (error as { detail?: { code?: string; lost_s?: number } }).detail ?? {}
}

/** Salva (POST or PATCH `/projects`); 409s come back as an answer, not as an error. */
export function useSalvaProgetto() {
  const cache = useQueryClient()
  return useMutation({
    mutationFn: async (s: Salvataggio): Promise<Esito> => {
      if ("nuovo" in s) {
        const { data, error, response } = await api.POST("/api/v1/projects", { body: s.nuovo })
        if (data) return { ok: true, id: data.id, aggiornato: false, prima: null }
        if (response.status === 409 && codiceDi(error) === "project_exists")
          return { ok: false, codice: "project_exists" }
        throw new Error(t("planner.save.failed"))
      }
      const prima = await api.GET("/api/v1/projects/{project_id}", {
        params: { path: { project_id: s.id } },
      })
      if (!prima.data) throw new Error(t("planner.save.failed"))
      const { data, error, response } = await api.PATCH("/api/v1/projects/{project_id}", {
        params: { path: { project_id: s.id } },
        body: { ...s.cambi, confirm: s.conferma },
      })
      if (data) return { ok: true, id: data.id, aggiornato: true, prima: comeEra(prima.data) }
      const d = dettaglioDi(error)
      if (response.status === 409 && d.code === "hours_would_drop")
        return { ok: false, codice: "hours_would_drop", perse: d.lost_s ?? 0 }
      if (response.status === 409 && d.code === "project_exists")
        return { ok: false, codice: "project_exists" }
      throw new Error(t("planner.save.failed"))
    },
    // not awaited: the answer shows at once, the Planner reads again behind it
    onSuccess: () => void cache.invalidateQueries({ queryKey: ["projects"] }),
    onSettled: () => void cache.invalidateQueries({ queryKey: ["planner"] }),
  })
}

/** The toast's Annulla: a new project goes away, an updated one gets back what it had. */
export function useAnnullaSalvataggio() {
  const cache = useQueryClient()
  return useMutation({
    mutationFn: async (e: Extract<Esito, { ok: true }>) => {
      const path = { params: { path: { project_id: e.id } } }
      const { error } = e.prima
        ? await api.PATCH("/api/v1/projects/{project_id}", { ...path, body: e.prima })
        : await api.DELETE("/api/v1/projects/{project_id}", path)
      if (error) throw new Error(t("planner.save.failed"))
    },
    onSettled: () => {
      void cache.invalidateQueries({ queryKey: ["projects"] })
      void cache.invalidateQueries({ queryKey: ["planner"] })
    },
  })
}
