import type {
  CampoDelCorpo,
  Corpo,
  CorpoDalSito,
  DatiDelCorpo,
  Faccia,
  FiltroPlanetario,
} from "./api/solare"
import type { Esito } from "./componenti/Pillola"
import { alPiu, decimali, gradi, numero, oraDelSito, t } from "./i18n"
import { INTERNI, LARGHI, angolo, conSegno, durataDelVideo } from "./PlannerSolareDati"

/** A number of the Ripresa: its label, itself, a verdict and a line under it. */
interface Voce {
  l: string
  v: string
  s?: string | undefined
  g?: { esito: Esito; testo: string } | null
}

/** Arcsec per pixel; under it kilometres on the Moon and the Sun, else pixel and focal. */
function voceDellaScala(c: CampoDelCorpo): Voce {
  const scala = c.scale_arcsec_px
  return {
    l: t("solar.shot.scale"),
    v: t("planner.setup.scale", { s: decimali(scala, scala < 1 ? 3 : 2) }),
    s:
      c.km_per_px === null
        ? t("solar.shot.scale.s", { px: alPiu(c.pixel_um, 2), f: numero(Math.round(c.focal_mm)) })
        : t("solar.shot.km", { km: decimali(c.km_per_px, c.km_per_px < 10 ? 2 : 0) }),
  }
}

/** The field and whether the body is whole in it, else in how many panels. */
function voceDelCampo(c: CampoDelCorpo): Voce {
  const pannelli = c.mosaic?.count
  return {
    l: t("solar.shot.field"),
    v: t("planner.frame.size", { l: angolo(c.width_arcsec), a: angolo(c.height_arcsec) }),
    g: c.fits
      ? { esito: "buona", testo: t("planner.frame.fit.fits") }
      : { esito: "incerta", testo: t("solar.shot.out") },
    s: !c.fits && pannelli ? t("ui.mosaic.panels", { n: numero(pannelli) }) : undefined,
  }
}

/** The setup's focal ratio against the critical one of the filter. */
function voceDelRapporto({ focal_ratio, critical }: CampoDelCorpo): Voce {
  const l = t("solar.shot.ratio")
  const c = decimali(critical.ratio, 1)
  if (focal_ratio === null || critical.reached === null)
    return {
      l,
      v: t("solar.shot.ratio.v", { f: t("ui.word.dash"), c }),
      s: t("solar.shot.noAperture"),
    }
  return {
    l,
    v: t("solar.shot.ratio.v", { f: alPiu(focal_ratio, 1), c }),
    g: critical.reached
      ? { esito: "buona", testo: t("solar.shot.full") }
      : { esito: "incerta", testo: t("meteo.sampling.under") },
    s: critical.factor_needed
      ? t("solar.shot.barlow", { x: decimali(critical.factor_needed, 1) })
      : undefined,
  }
}

/** What the setup makes of the body: size, scale, field, focal ratio, longest video. */
export function vociDellaRipresa(f: Faccia, c: CampoDelCorpo): Voce[] {
  const voci = [
    {
      l: t("solar.shot.diameter"),
      v: t("solar.shot.diameter.v", {
        d: angolo(f.diameter_arcsec),
        px: numero(Math.round(c.diameter_px)),
      }),
    },
    voceDellaScala(c),
    voceDelCampo(c),
    voceDelRapporto(c),
  ]
  if (c.longest_clip_s !== null)
    voci.push({
      l: t("solar.shot.video"),
      v: durataDelVideo(c.longest_clip_s),
      s: t("solar.shot.video.s"),
    })
  return voci
}

/** The Red Spot's passages one can shoot, or that there are none. */
function notaDellaMacchia(q: CorpoDalSito, minima: number): string {
  const alti = q.red_spot.filter((s) => s.usable)
  return alti.length > 0
    ? t("solar.note.spot", { ore: alti.map((s) => oraDelSito(s.at)).join(" \u00b7 ") })
    : t("solar.note.spot.none", { alt: gradi(minima) })
}

/** The angles observers write down for this body. */
const ANGOLI: Partial<Record<Corpo, (f: Faccia) => string>> = {
  saturn: (f) =>
    t(f.latitude_deg < 0 ? "solar.note.rings.south" : "solar.note.rings.north", {
      g: gradi(Math.abs(f.latitude_deg)),
    }),
  mars: (f) => t("solar.note.meridian", { g: gradi(f.meridian_deg) }),
  sun: (f) =>
    t("solar.note.sunAxis", {
      p: alPiu(conSegno(f.axis_deg), 1),
      b: alPiu(f.latitude_deg, 1),
      l: alPiu(f.meridian_deg, 1),
    }),
  moon: (f) =>
    t("solar.note.moonAxis", {
      c: gradi(f.colongitude_deg ?? 0),
      l: alPiu(conSegno(f.meridian_deg), 1),
      b: alPiu(f.latitude_deg, 1),
    }),
}

/** By day a planet inside our orbit is near the Sun: never look for it by eye. */
const notaDelSoleVicino = (corpo: Corpo, f: Faccia): string | false =>
  INTERNI.has(corpo) && t("solar.note.nearSun", { g: gradi(Math.abs(f.elongation_deg)) })

/** The lines under the numbers: what to be careful of, the angles, the advice of planner.md. */
export function noteDellaRipresa(
  corpo: Corpo,
  { here: q, face: f, min_altitude_deg }: DatiDelCorpo,
  filtro: FiltroPlanetario,
): string[] {
  if (!q || !f) return []
  const note = [
    q.daylight && notaDelSoleVicino(corpo, f),
    q.corrector && t("solar.note.corrector", { alt: gradi(q.altitude_deg) }),
    corpo === "sun" && filtro === "ha" && t("solar.note.ha"),
    ANGOLI[corpo]?.(f),
    corpo === "jupiter" && notaDellaMacchia(q, min_altitude_deg),
    !LARGHI.has(corpo) && t("solar.note.planets"),
  ]
  return note.filter((n) => typeof n === "string")
}
