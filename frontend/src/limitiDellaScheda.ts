/**
 * The numbers of a gear form before they leave: the backend gives each field its range
 * (`/gear/ranges`) and refuses the rest, here the form says which field and how far it may go.
 */
import { useQuery } from "@tanstack/react-query"

import { api } from "./api/client"
import { numero, t } from "./i18n"
import { numeroScritto } from "./scritto"

/** Lowest and highest number of each field, ends included. */
export type Limiti = Record<string, [number, number]>

/** The ranges, read once; none yet: the backend still refuses. */
export function useLimitiDellaScheda(): Limiti {
  const { data } = useQuery({
    queryKey: ["gear-ranges"],
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/gear/ranges")
      if (error) throw new Error(t("state.unreachable"))
      return data as Limiti
    },
    staleTime: Infinity,
  })
  return data ?? {}
}

/** Ranges not read yet: more than zero, but for a telescope without obstruction. */
const senzaLimiti = (campo: string): [number, number] => [
  campo === "obstruction_pct" ? 0 : Number.MIN_VALUE,
  Infinity,
]

/** Whether a number may leave: read, between its two ends, whole where it must be. */
const va = (n: number | undefined, [min, max]: [number, number], intero: boolean) =>
  n !== undefined && n >= min && n <= max && (!intero || Number.isInteger(n))

/** Why a number typed in `campo` cannot go; empty when it can, or with nothing typed. */
export function percheNo(
  campo: string,
  etichetta: string,
  scritto: string,
  limiti: Limiti,
  intero = false,
): string {
  if (!scritto.trim()) return ""
  const estremi = limiti[campo] ?? senzaLimiti(campo)
  if (va(numeroScritto(scritto), estremi, intero)) return ""
  const [min, max] = estremi
  return max === Infinity
    ? t("gear.form.notNumber", { campo: etichetta })
    : t(intero ? "gear.form.rangeWhole" : "gear.form.range", {
        campo: etichetta,
        min: numero(min),
        max: numero(max),
      })
}
