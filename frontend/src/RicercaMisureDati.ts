/**
 * The words of the tab **Misure** (Ricerca): places, residuals and series come from the API, here they
 * become a row, a sentence or a line of CSV.
 */
import type { LuogoMisurato, Medie, SerieDiLuce } from "./api/registro"
import { csv } from "./csv"
import { type Chiave, giorno, giornoIso, notte, numero, t } from "./i18n"
import { conSegno, ritardoDetto, secondi } from "./RicercaOggettiDati"

/** What the tab shows, in the order of its bar. */
export const GENERI = ["astrometria", "curve", "file"] as const
/** One of them. */
export type Genere = (typeof GENERI)[number]
/** The genre an address says; the first when it says none. */
export const genereDetto = (s: string | null): Genere => GENERI.find((g) => g === s) ?? GENERI[0]

/** `9 dic 2026, 02:08:11`: an instant as it was measured, to the second, in universal time. */
export const istante = (iso: string): string => `${notte(giornoIso(iso))}, ${iso.slice(11, 19)}`

/** What the residuals say together, a row each: where they lean, and the clock. */
export const righeDelleMedie = (m: Medie): { k: Chiave; v: string }[] => [
  { k: "research.measures.mean.ra", v: conSegno(m.ra, secondi) },
  { k: "research.measures.mean.dec", v: conSegno(m.dec, secondi) },
  { k: "research.measures.clock", v: ritardoDetto(m) },
]

/** The places as CSV. */
export const luoghiInCsv = (luoghi: readonly LuogoMisurato[]): Blob =>
  csv(
    [
      "object",
      "station",
      "utc",
      "ra_deg",
      "dec_deg",
      "mag",
      "band",
      "residual_ra_arcsec",
      "residual_dec_arcsec",
      "others_arcsec",
      "others_measures",
      "others_stations",
      "state",
      "published_in",
    ],
    luoghi.map((l) => [
      l.name,
      l.station,
      l.at_utc,
      l.ra_deg,
      l.dec_deg,
      l.mag,
      l.band,
      l.residual_ra,
      l.residual_dec,
      l.others_arcsec,
      l.their_measures,
      l.their_stations,
      l.state,
      l.published_in,
    ]),
  )

/** The series as CSV. */
export const serieInCsv = (serie: readonly SerieDiLuce[]): Blob =>
  csv(
    ["object", "night", "band", "points", "typical_error", "brightest", "faintest", "state"],
    serie.map((s) => [
      s.name,
      s.night,
      s.band,
      s.count,
      s.mag_err,
      s.brightest,
      s.faintest,
      s.state,
    ]),
  )

/** "12 misure giudicate", and those left out when there are. */
export const quanteGiudicate = (m: Medie, incerte: number): string =>
  t("research.measures.rms.of", { n: numero(m.count) }) +
  (m.others > 0 ? `, ${t("research.measures.compared", { n: numero(m.others) })}` : "") +
  (incerte > 0 ? `; ${t("research.measures.unsure", { n: numero(incerte) })}` : "")

/** What the distance from the others comes from. */
export const confrontoDetto = (l: LuogoMisurato): string =>
  l.others_arcsec === null
    ? t("research.measures.others.none")
    : t("research.measures.others.of", {
        n: numero(l.their_measures),
        m: numero(l.their_stations),
      })

/** Where the residuals come from, and when they were last asked. */
export const fonteDeiResidui = (letti: string | null): string =>
  letti === null
    ? t("research.measures.source.never")
    : t("research.measures.source", { giorno: giorno(letti) })
