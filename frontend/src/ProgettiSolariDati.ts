import type { ProgettoSolare, ProgettoSolareAperto } from "./api/progettiSolari"
import type { CampoChiesto, Corpo } from "./api/solare"
import { alPiu, gradi, maiuscola, minuscola, numero, t, unisci } from "./i18n"
import { chiaveDelCorpo, filtroDelCorpo, nomeDelCorpo } from "./PlannerSolareDati"
import type { Ordine, Voce } from "./ProgettiDati"

// [T] Progetti.dc.html `glifo` (157-161): the sign of a body in the ring's place
const SEGNO: Partial<Record<Corpo, string>> = { moon: "\u25d0", sun: "\u25ce" }

/** The body's sign: half lit for the Moon, a dot in a ring for the Sun. */
export const segnoDelCorpo = (c: Corpo): string => SEGNO[c] ?? "\u25cf"

/** What a mosaic covers: the whole body, the crater a zone is on, or a zone. */
function coperto(p: ProgettoSolare): string | null {
  if (!p.mosaic) return null
  if (p.mosaic.whole) return t("ui.word.mosaic")
  return p.mosaic.place ?? minuscola(t("solar.mosaic.zone"))
}

/** The body, what the mosaic covers, the filter: what tells it from the others. */
export const nomeSolare = (p: ProgettoSolare): string =>
  unisci([nomeDelCorpo(p.body), coperto(p), filtroDelCorpo(p.body, p.filter)])

/** The Barlow or the reducer: its name and its factor; null without one. */
function davanti(p: ProgettoSolare): { l: string; v: string } | null {
  if (p.factor === 1) return null
  const x = alPiu(p.factor, Number.isInteger(p.factor * 10) ? 1 : 2)
  return {
    l: t(p.factor > 1 ? "solar.barlow" : "solar.barlow.reducer"),
    v: t("planner.trial.factor.v", { x }),
  }
}

/** The setup it was saved with, or that it is gone from Attrezzatura. */
export const setupSolare = (p: ProgettoSolare): string => p.rig_title ?? t("window.rig.unknown")

/** Under the setup in the list: what stands in front of it, the camera's angle. */
export function sottoSolare(p: ProgettoSolare): string {
  const d = davanti(p)
  return unisci([
    d && minuscola(`${d.l} ${d.v}`),
    p.rotation_deg > 0 && t("projects.framing.single", { rot: numero(p.rotation_deg) }),
  ])
}

/** What the mosaic covers and with what overlap; `pannelli`: how many, at the best hour. */
function voceDelMosaico(p: ProgettoSolare, pannelli: string | null): Voce | null {
  if (!p.mosaic) return null
  const intero = t(p.body === "moon" ? "solar.mosaic.moon" : "solar.mosaic.sun")
  return {
    l: maiuscola(t("ui.word.mosaic")),
    v: p.mosaic.whole ? intero : unisci([t("solar.mosaic.zone"), p.mosaic.place]),
    s: unisci([pannelli, t("projects.mosaic.sub", { ov: numero(p.mosaic.overlap_pct) })]),
  }
}

/** The card's rows (board `sol`, 273): what the Planner saved. */
export function vociSolari(p: ProgettoSolare, pannelli: string | null): Voce[] {
  const filtro = filtroDelCorpo(p.body, p.filter) ?? t("solar.filter.none")
  const voci = [
    { l: t("ui.word.rig"), v: setupSolare(p) },
    davanti(p),
    voceDelMosaico(p, pannelli),
    { l: t("solar.filter"), v: maiuscola(filtro) },
    { l: t("planner.frame.rotation"), v: gradi(p.rotation_deg) },
  ]
  return voci.filter((v) => v !== null)
}

/** The question of its field at an instant: the setup, what is in front of it, its mosaic. */
export function campoDelProgetto(
  p: ProgettoSolare & Partial<Pick<ProgettoSolareAperto, "zone">>,
  at: string | null,
): CampoChiesto {
  const { rig_id, factor, filter, rotation_deg } = p
  const mosaic = { zone: p.zone ?? null, overlap_pct: p.mosaic?.overlap_pct ?? 0 }
  return { at, rig_id, trial: null, factor, filter, rotation_deg, mosaic }
}

/** The ones whose name has what is searched, by name or as they come: last saved first. There are
 *  no hours to order by. */
export function solariTrovati(tutti: ProgettoSolare[], cerca: string, ordine: Ordine) {
  const q = cerca.trim().toLowerCase()
  const trovati = tutti.filter((p) => nomeSolare(p).toLowerCase().includes(q))
  if (ordine !== "nome") return trovati
  return trovati.sort((a, b) => nomeSolare(a).localeCompare(nomeSolare(b)))
}

/** Where the Planner opens it. */
export const nelPlanner = (p: ProgettoSolare): string =>
  `/planner?corpo=${chiaveDelCorpo(p.body)}&progetto=${p.id}`
