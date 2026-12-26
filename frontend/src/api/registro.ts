import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import { t } from "../i18n"
import { api } from "./client"
import { codiceDi } from "./motivo"
import type { components } from "./schema"

/** An object of the register, with what its measures add up to. */
export type OggettoMisurato = components["schemas"]["RegisterObject"]
/** The same with its measures. */
export type OggettoAperto = components["schemas"]["RegisterObjectDetail"]
/** A measure of an object, as the newest file says. */
export type Misura = components["schemas"]["RegisterMeasure"]
/** The magnitudes of an object in a band, placed on their drawing. */
export type Curva = components["schemas"]["LightCurve"]
/** A station measured from. */
export type Stazione = components["schemas"]["RegisterStation"]
/** A file of the register. */
export type FileLetto = components["schemas"]["RegisterFile"]
/** What became of a measure. */
export type StatoMisura = OggettoMisurato["state"]
/** How the import of one file went: what it brought; null: nothing in it reads. */
export type Importato = {
  nome: string
  letto: components["schemas"]["RegisterImport"] | null
}

// The cache key of the register: every change in it reads all of it again.
const REGISTRO = ["research", "register"] as const

/** The objects measured, from a station or from all, and the stations. */
export function useOggettiMisurati(station: string | null) {
  return useQuery({
    queryKey: [...REGISTRO, "objects", station],
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/research/register/objects", {
        params: { query: station === null ? {} : { station } },
      })
      if (error) throw new Error(t("state.serviceFailed"))
      return data
    },
  })
}

/** An object with its measures; `null`: no longer there. */
export function useOggettoMisurato(object_id: number) {
  return useQuery({
    queryKey: [...REGISTRO, "object", object_id],
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/research/register/objects/{object_id}", {
        params: { path: { object_id } },
      })
      if (error && codiceDi(error) === "object_not_found") return null
      if (error || !data) throw new Error(t("state.serviceFailed"))
      return data
    },
    retry: false,
  })
}

/** The files imported, the newest first. */
export function useFileLetti() {
  return useQuery({
    queryKey: [...REGISTRO, "files"],
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/research/register/files")
      if (error) throw new Error(t("state.serviceFailed"))
      return data
    },
  })
}

// Reads the whole register again after a change.
function useRileggi() {
  const cache = useQueryClient()
  return () => cache.invalidateQueries({ queryKey: REGISTRO })
}

// One file sent whole; one that is no report says so, and the others go on.
async function manda(file: File): Promise<Importato> {
  const { data, error } = await api.POST("/api/v1/research/register/files", {
    body: { name: file.name, text: await file.text() },
  })
  if (error && codiceDi(error) !== "not_measures") throw new Error(t("state.serviceFailed"))
  return { nome: file.name, letto: data ?? null }
}

/** Imports some files, one after the other: how each went. */
export function useImportaFile() {
  const rileggi = useRileggi()
  return useMutation({
    mutationFn: async (files: readonly File[]) => {
      const esiti: Importato[] = []
      for (const f of files) esiti.push(await manda(f))
      return esiti
    },
    onSettled: rileggi,
  })
}

/** Takes a file out, with the measures no other file holds. */
export function useTogliFile() {
  const rileggi = useRileggi()
  return useMutation({
    mutationFn: async (file_id: number) => {
      const { error } = await api.DELETE("/api/v1/research/register/files/{file_id}", {
        params: { path: { file_id } },
      })
      if (error) throw new Error(t("state.serviceFailed"))
    },
    onSettled: rileggi,
  })
}

/** Writes the user's note and names on an object. */
export function useScriviParole(object_id: number) {
  const rileggi = useRileggi()
  return useMutation({
    mutationFn: async (parole: components["schemas"]["RegisterWordsIn"]) => {
      const { error } = await api.PUT("/api/v1/research/register/objects/{object_id}/words", {
        params: { path: { object_id } },
        body: parole,
      })
      if (error) throw new Error(t("state.serviceFailed"))
    },
    onSettled: rileggi,
  })
}

/** Makes two objects one; `apri` gets the one that stays before the register is read again: the
 *  other's window has nothing left to show. */
export function useUnisci(object_id: number, apri: (id: number) => void) {
  const rileggi = useRileggi()
  return useMutation({
    mutationFn: async (other_id: number) => {
      const { data, error } = await api.POST("/api/v1/research/register/objects/{object_id}/join", {
        params: { path: { object_id } },
        body: { other_id },
      })
      if (error || !data) throw new Error(t("state.serviceFailed"))
      return data.object.id
    },
    onSuccess: apri,
    onSettled: rileggi,
  })
}
