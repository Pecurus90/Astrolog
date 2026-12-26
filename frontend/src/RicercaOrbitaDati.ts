/**
 * The words of an **orbit** (Ricerca, the window of an asteroid or a comet): the numbers come from the
 * API, here they become a sentence each.
 */
import type { OrbitaVista } from "./api/registro"
import { type Chiave, decimali, giorno, numero, t } from "./i18n"

// What each of the JPL's codes means. A code not here is written as it is.
const TIPI_DI_ORBITA: Record<string, Chiave> = {
  IEO: "research.orbit.class.IEO",
  ATE: "research.orbit.class.ATE",
  APO: "research.orbit.class.APO",
  AMO: "research.orbit.class.AMO",
  MCA: "research.orbit.class.MCA",
  IMB: "research.orbit.class.IMB",
  MBA: "research.orbit.class.MBA",
  OMB: "research.orbit.class.OMB",
  TJN: "research.orbit.class.TJN",
  CEN: "research.orbit.class.CEN",
  TNO: "research.orbit.class.TNO",
  PAA: "research.orbit.class.PAA",
  HYA: "research.orbit.class.HYA",
  ETc: "research.orbit.class.ETc",
  JFc: "research.orbit.class.JFc",
  JFC: "research.orbit.class.JFc",
  HTC: "research.orbit.class.HTC",
  CTc: "research.orbit.class.CTc",
  COM: "research.orbit.class.COM",
  PAR: "research.orbit.class.PAR",
  HYP: "research.orbit.class.HYP",
}

// The parts of a sentence that are there.
const unite = (parti: (string | null)[]): string => parti.filter((x) => x !== null).join(" \u00b7 ")

// "16,8 km", or "43 m" under a kilometre.
const lungo = (km: number): string =>
  km < 1 ? `${numero(Math.round(km * 1000))} m` : `${decimali(km, 1)} km`

/** How large it is: measured, or between what its brightness allows. */
export function grandezza(o: OrbitaVista): string | null {
  if (o.diameter_km !== null) return lungo(o.diameter_km)
  if (o.likely_from_km === null || o.likely_to_km === null) return null
  return t("research.orbit.size.likely", {
    meno: lungo(o.likely_from_km),
    piu: lungo(o.likely_to_km),
  })
}

/** What kind of orbit it is, in words where the JPL's code has them. */
export function tipoDellOrbita(o: OrbitaVista): string {
  const k = TIPI_DI_ORBITA[o.orbit_class]
  return unite([k ? t(k) : o.orbit_class, o.hazardous ? t("research.orbit.hazardous") : null])
}

/** What is told of an orbit, a row each; none while there is none. */
export function datiDellOrbita(o: OrbitaVista | null | undefined): { k: Chiave; v: string }[] {
  if (!o) return []
  const au = (v: number, d = 2) => t("research.orbit.au", { n: decimali(v, d) })
  const righe: { k: Chiave; v: string | null }[] = [
    { k: "research.orbit.kind", v: tipoDellOrbita(o) },
    {
      k: "research.orbit.today",
      v:
        o.view &&
        t("research.orbit.where", { terra: au(o.view.earth_au), sole: au(o.view.sun_au) }),
    },
    { k: "research.orbit.speed", v: o.view && `${decimali(o.view.sky_arcsec_min, 1)}\u2033/min` },
    { k: "research.orbit.sizes", v: grandezza(o) },
    { k: "research.orbit.moid", v: o.moid_au === null ? null : au(o.moid_au, 3) },
    {
      k: "research.orbit.perihelion",
      v: unite([o.perihelion_at && giorno(o.perihelion_at), au(o.perihelion_au)]),
    },
    {
      k: "research.orbit",
      v: unite([
        o.period_y === null
          ? t("research.orbit.open")
          : t("research.orbit.period", { n: decimali(o.period_y, o.period_y < 100 ? 2 : 0) }),
        t("research.orbit.incl", { n: decimali(o.incl_deg, 0) }),
        t("research.orbit.ecc", { n: decimali(o.e, 2) }),
      ]),
    },
  ]
  return righe.flatMap(({ k, v }) => (v ? [{ k, v }] : []))
}
