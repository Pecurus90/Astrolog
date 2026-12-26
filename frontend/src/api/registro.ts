import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import { t } from "../i18n"
import { api } from "./client"
import { codiceDi } from "./motivo"
import type { components, operations } from "./schema"

/** An object of the register, with what its measures add up to. */
export type OggettoMisurato = components["schemas"]["RegisterObject"]
/** The same with its measures. */
export type OggettoAperto = components["schemas"]["RegisterObjectDetail"]
/** An orbit, with the Solar system around the object. */
export type OrbitaVista = components["schemas"]["OrbitSaid"]
/** Whether an object has its orbit, and which. */
export type OrbitaDellOggetto = components["schemas"]["ObjectOrbit"]
/** A planet or the object on its orbit, seen from above. */
export type CorpoDallAlto = components["schemas"]["Drawn"]
/** A measure of an object, as the newest file says. */
export type Misura = components["schemas"]["RegisterMeasure"]
/** The magnitudes of an object in a band, placed on their drawing. */
export type Curva = components["schemas"]["LightCurve"]
/** A station measured from. */
export type Stazione = components["schemas"]["RegisterStation"]
/** A file of the register. */
export type FileLetto = components["schemas"]["RegisterFile"]
/** A place measured, with its residual. */
export type LuogoMisurato = components["schemas"]["MeasuredPlace"]
/** The places with what their residuals say together. */
export type LuoghiMisurati = components["schemas"]["MeasuredPlaces"]
/** A residual on the target. */
export type Bersaglio = LuoghiMisurati["dots"][number]
/** What some residuals say together. */
export type Medie = NonNullable<LuoghiMisurati["summary"]>
/** The brightness of an object in a night, in a band. */
export type SerieDiLuce = components["schemas"]["MeasuredSeries"]["series"][number]
// What the page may ask of the measures.
type Domanda = NonNullable<operations["read_places"]["parameters"]["query"]>
/** Which measures: a null, all. */
export type QualiMisure = { [K in keyof Domanda]-?: NonNullable<Domanda[K]> | null }
/** The register at a glance. */
export type Panoramica = components["schemas"]["RegisterOverview"]
/** What an agency said of an object's measures in one go. */
export type Novita = Panoramica["news"][number]
/** What the user writes on an object, as it is sent. */
export type Parole = components["schemas"]["RegisterWordsIn"]
/** What the user marks an object as. */
export type Segni = OggettoMisurato["marks"]
/** The register of a year by numbers. */
export type Statistiche = components["schemas"]["RegisterStatistics"]
/** How the residuals go with a factor. */
export type Dipendenza = Statistiche["quality"][number]
/** The report of a period. */
export type Report = components["schemas"]["PeriodReport"]
/** What a report draws. */
export type Pagine = Report["pages"]
/** When it was worked. */
export type Attivita = Pagine["activity"]
/** The nights of a year. */
export type Calendario = Attivita["calendars"][number]
/** An object with a page of its own. */
export type Protagonista = Pagine["stars"][number]
/** How sure the places of a period are. */
export type Precisione = Pagine["precision"]
/** The user's words for a period, and the objects with a page of their own. */
export type Numero = components["schemas"]["ReportIssue"]
/** What was measured from a station, in a report. */
export type StazioneNelReport = Report["stations"][number]
/** What was measured, counted. */
export type ContiDelReport = Report["total"]
/** How the user's report looks. */
export type Modello = components["schemas"]["ReportTemplate"]
/** Where the user's stations stand in a year. */
export type Classificati = components["schemas"]["Standing"]
/** A station and its place among the others. */
export type StazioneInClassifica = components["schemas"]["RankedStation"]
/** How good the places of an object are. */
export type QualitaDeiPosti = NonNullable<OggettoMisurato["quality"]>
/** What was sent, and the agencies asked of it. */
export type Invii = components["schemas"]["Sendings"]
/** Some measures sent together. */
export type Invio = Invii["sendings"][number]
/** The last question to an agency. */
export type Ente = Invii["checks"][number]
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

// The question without what it leaves open.
const domanda = (q: QualiMisure) =>
  Object.fromEntries(Object.entries(q).filter(([, v]) => v !== null))

/** The places measured with their residuals. `attiva` false: only what was read already. */
export function useLuoghiMisurati(q: QualiMisure, attiva = true) {
  return useQuery({
    queryKey: [...REGISTRO, "places", q],
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/research/register/measures/places", {
        params: { query: domanda(q) },
      })
      if (error) throw new Error(t("state.serviceFailed"))
      return data
    },
    placeholderData: keepPreviousData,
    enabled: attiva,
  })
}

/** The brightness measured, by series. `attiva` false: only what was read already. */
export function useSerieDiLuce(q: QualiMisure, attiva = true) {
  return useQuery({
    queryKey: [...REGISTRO, "series", q],
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/research/register/measures/series", {
        params: { query: domanda(q) },
      })
      if (error) throw new Error(t("state.serviceFailed"))
      return data
    },
    placeholderData: keepPreviousData,
    enabled: attiva,
  })
}

/** Asks JPL Horizons now for the residuals still missing. */
export function useChiediResidui() {
  const rileggi = useRileggi()
  return useMutation({
    mutationFn: async () => {
      const { data, error } = await api.POST("/api/v1/research/register/measures/residuals")
      if (error) throw new Error(t("state.serviceFailed"))
      return data
    },
    onSettled: rileggi,
  })
}

/** The register at a glance: from a station, or from all. */
export function usePanoramica(station: string | null) {
  return useQuery({
    queryKey: [...REGISTRO, "overview", station],
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/research/register/overview", {
        params: { query: station === null ? {} : { station } },
      })
      if (error) throw new Error(t("state.serviceFailed"))
      return data
    },
  })
}

/** Where a station, or all the user's, stand in a year. */
export function usePosto(station: string | null, year: number) {
  return useQuery({
    queryKey: [...REGISTRO, "standing", station, year],
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/research/register/standing", {
        params: { query: { year, ...(station === null ? {} : { station }) } },
      })
      if (error) throw new Error(t("state.serviceFailed"))
      return data
    },
    placeholderData: keepPreviousData,
  })
}

/** The numbers of a year, the last one if null: from a station, or from all. */
export function useStatistiche(station: string | null, year: number | null) {
  return useQuery({
    queryKey: [...REGISTRO, "statistics", station, year],
    queryFn: async () => {
      const query = { ...(station === null ? {} : { station }), ...(year === null ? {} : { year }) }
      const { data, error } = await api.GET("/api/v1/research/register/statistics", {
        params: { query },
      })
      if (error) throw new Error(t("state.serviceFailed"))
      return data
    },
    placeholderData: keepPreviousData,
  })
}

/** The user has seen the news shown: up to when, and of which station. */
export function useSegnaLette() {
  const rileggi = useRileggi()
  return useMutation({
    mutationFn: async (visto: components["schemas"]["NewsRead"]) => {
      const { error } = await api.PUT("/api/v1/research/register/news/read", { body: visto })
      if (error) throw new Error(t("state.serviceFailed"))
    },
    onSettled: rileggi,
  })
}

/** What was sent and the agencies asked: from a station, or from all. */
export function useInvii(station: string | null) {
  return useQuery({
    queryKey: [...REGISTRO, "sent", station],
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/research/register/sent", {
        params: { query: station === null ? {} : { station } },
      })
      if (error) throw new Error(t("state.serviceFailed"))
      return data
    },
  })
}

/** The measures of a sending to the Minor Planet Center: from a station, or from all. */
export function useMisureDellInvio(submission: string, station: string | null) {
  return useQuery({
    queryKey: [...REGISTRO, "sent", "measures", submission, station],
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/research/register/sent/measures", {
        params: { query: station === null ? { submission } : { submission, station } },
      })
      if (error) throw new Error(t("state.serviceFailed"))
      return data
    },
  })
}

/** Asks the Minor Planet Center now what became of the measures. */
export function useControllaEnte() {
  const rileggi = useRileggi()
  return useMutation({
    mutationFn: async () => {
      const { data, error } = await api.POST("/api/v1/research/register/check")
      if (error) throw new Error(t("state.serviceFailed"))
      return data
    },
    onSettled: rileggi,
  })
}

/** Marks a file of the AAVSO's as published, or takes that back. */
export function useSegnaPubblicato() {
  const rileggi = useRileggi()
  return useMutation({
    mutationFn: async ({ id, si }: { id: number; si: boolean }) => {
      const { error } = await api.PUT("/api/v1/research/register/files/{file_id}/published", {
        params: { path: { file_id: id } },
        body: { published: si },
      })
      if (error) throw new Error(t("state.serviceFailed"))
    },
    onSettled: rileggi,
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

/** Writes the user's note, names and marks on an object, one writing after the other. */
export function useScriviParole(object_id: number) {
  const rileggi = useRileggi()
  return useMutation({
    scope: { id: `words.${object_id}` },
    mutationFn: async (parole: Parole) => {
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

/** What was measured from a night to another, from a station or from all. */
export function useReport(
  station: string | null,
  first: string,
  last: string,
  stars: readonly string[] | undefined,
) {
  return useQuery({
    queryKey: [...REGISTRO, "report", station, first, last, stars],
    enabled: stars !== undefined,
    // another choice of objects: what is there stays until the answer
    placeholderData: (prima) => (prima?.first === first && prima.last === last ? prima : undefined),
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/research/report", {
        params: {
          query: {
            first,
            last,
            stars: [...(stars ?? [])],
            ...(station === null ? {} : { station }),
          },
        },
      })
      if (error) throw new Error(t("state.serviceFailed"))
      return data
    },
  })
}

// What the user added to a period, in the cache.
const numeroDi = (station: string | null, first: string, last: string) => [
  "research-report-issue",
  station,
  first,
  last,
]

/** What the user added to the report of a period. */
export function useNumero(station: string | null, first: string, last: string) {
  return useQuery({
    queryKey: numeroDi(station, first, last),
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/research/report/issue", {
        params: { query: { first, last, ...(station === null ? {} : { station }) } },
      })
      if (error) throw new Error(t("state.serviceFailed"))
      return data
    },
  })
}

/** Writes what the user adds to the report of a period. */
export function useScriviNumero(station: string | null, first: string, last: string) {
  const memoria = useQueryClient()
  const chiave = numeroDi(station, first, last)
  return useMutation({
    mutationFn: async (body: Numero) => {
      const { data, error } = await api.PUT("/api/v1/research/report/issue", {
        params: { query: { first, last, ...(station === null ? {} : { station }) } },
        body,
      })
      if (error || !data) throw new Error(t("state.serviceFailed"))
      return data
    },
    // one at a time: two answers out of order would leave the older choice
    scope: { id: "research-report-issue" },
    onMutate: (body) => {
      const prima = memoria.getQueryData<Numero>(chiave)
      memoria.setQueryData(chiave, body)
      return prima
    },
    onError: (_, __, prima) => {
      memoria.setQueryData(chiave, prima)
      void memoria.invalidateQueries({ queryKey: chiave })
    },
  })
}

/** The periods a report is asked of without writing the dates. */
export function usePeriodi() {
  return useQuery({
    queryKey: [...REGISTRO, "report-periods"],
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/research/report/periods")
      if (error) throw new Error(t("state.serviceFailed"))
      return data
    },
  })
}

/** The months measured in, the last first. */
export function useMesiMisurati(station: string | null) {
  return useQuery({
    queryKey: [...REGISTRO, "report-months", station],
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/research/report/months", {
        params: { query: station === null ? {} : { station } },
      })
      if (error) throw new Error(t("state.serviceFailed"))
      return data
    },
  })
}

// How the report looks, in the cache.
const MODELLO = ["research-report-template"]

/** How the user's report looks. */
export function useModello() {
  return useQuery({
    queryKey: MODELLO,
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/research/report/template")
      if (error) throw new Error(t("state.serviceFailed"))
      return data
    },
  })
}

/** The service does not take a template: a colour or a logo is not one. */
export class ModelloRifiutato extends Error {}

/** Writes how the report looks. */
export function useScriviModello() {
  const memoria = useQueryClient()
  return useMutation({
    mutationFn: async (body: Modello) => {
      const { data, error, response } = await api.PUT("/api/v1/research/report/template", {
        body,
      })
      if (response.status === 422) throw new ModelloRifiutato()
      if (error || !data) throw new Error(t("state.serviceFailed"))
      return data
    },
    // a window opened again before the answer starts from what was chosen
    onMutate: (body) => {
      const prima = memoria.getQueryData<Modello>(MODELLO)
      memoria.setQueryData(MODELLO, body)
      return prima
    },
    onSuccess: (data) => memoria.setQueryData(MODELLO, data),
    // what was not taken is not there: neither here, nor for a window opened later
    onError: (_, __, prima) => {
      memoria.setQueryData(MODELLO, prima)
      void memoria.invalidateQueries({ queryKey: MODELLO })
    },
  })
}

/** The orbit of an asteroid or a comet, and the Solar system so many months from today. */
export function useOrbita(object_id: number, months: number, enabled = true) {
  return useQuery({
    queryKey: [...REGISTRO, "orbit", object_id, months],
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/research/register/objects/{object_id}/orbit", {
        params: { path: { object_id }, query: { months } },
      })
      if (error) throw new Error(t("state.serviceFailed"))
      return data
    },
    enabled,
    placeholderData: (prima) => prima,
  })
}

/** Asks the JPL now for the orbit of an object never asked. */
export function useChiediOrbita(object_id: number) {
  const rileggi = useRileggi()
  return useMutation({
    mutationFn: async () => {
      const { error } = await api.POST("/api/v1/research/register/objects/{object_id}/orbit", {
        params: { path: { object_id } },
      })
      if (error) throw new Error(t("state.serviceFailed"))
    },
    onSettled: rileggi,
  })
}
