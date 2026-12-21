import type { CSSProperties } from "react"
import { Link } from "react-router"

import type { PlannerObject } from "./api/planner"
import type { TonightOut as Notte } from "./api/tipi"
import {
  AreaDelGrafico,
  FondoDelGrafico,
  LineaDelGrafico,
  SvgDelGrafico,
} from "./componenti/Grafico"
import { ZENIT_DEG } from "./disegnoDellaLuna"
import { type Chiave, giornoEMese, gradi, numero, oraDelSito, t, maiuscola } from "./i18n"
import { asseDellaNotte, buioSulGrafico, oreDellAsse, percorso, verso } from "./PlannerDati"

// the common night chart's box (componenti/Grafico): 1000 x 200
const W = 1000
// Height of the night altitude chart, in its own units.
const H = 200
// [T] Planner v139 862 `lvl: [0, 4, 0]`: the dark is the band's deepest level
const BUIO = 4
// Filter bands judged against the Moon: broadband, OIII, narrowband.
const BANDE = ["broad", "oiii", "narrow"] as const
// each band's short word, the one the Dashboard says too
const CORTA: Record<(typeof BANDE)[number], Chiave> = {
  broad: "band.broad.short",
  oiii: "band.oiii",
  narrow: "band.narrow.short",
}

/** "Luna, per il filtro": lit part and distance, then each band with or without the Moon. */
function lunaPerFiltro(oggetto: PlannerObject, notte: Notte | undefined): string {
  const luna = notte?.moon
  const d = oggetto.row.moon_deg
  if (!luna || d === null) return "\u2014"
  return [
    t("planner.night.moon.v", { pct: `${numero(luna.illumination_pct)}%`, luna: gradi(d) }),
    ...BANDE.map((b) => `${oggetto.moon_near.includes(b) ? "\u2715" : "\u2713"} ${t(CORTA[b])}`),
  ].join(" \u00b7 ")
}

/** "Passa al meridiano": hour, altitude and direction, or not tonight. */
function meridianoDi(oggetto: PlannerObject): string {
  const m = oggetto.transit
  if (oggetto.state !== "ready") return "\u2014"
  return m
    ? t("planner.night.meridian.v", {
        ora: oraDelSito(m.at),
        alt: gradi(m.altitude_deg),
        dir: verso(m.toward),
      })
    : t("ui.word.notTonight")
}

// y on the altitude chart of an altitude in degrees, clamped from horizon to zenith
const Y = (a: number) => H - (Math.max(0, Math.min(ZENIT_DEG, a)) / ZENIT_DEG) * H

// A label and value row under the curve: tonight's window, the highest point.
type Riga = { l: string; v: string }

/** The curve (tavola v139 Planner 195, 862-865): the dark, the minimum altitude dashed, the
 *  object's path with its area and the line of now, then the hours under it. */
function Curva({
  oggetto,
  notte,
  adesso,
}: {
  oggetto: PlannerObject
  notte: Notte | undefined
  adesso: string | null
}) {
  const { x } = asseDellaNotte(oggetto.track, W)
  const { bx, bw } = buioSulGrafico(notte, x)
  const d = percorso(oggetto.track, x, Y)
  // the line of now only inside the night the track covers (adesso is null outside)
  const xOra = adesso !== null ? x(new Date().toISOString()) : null
  const yMin = Y(oggetto.altitude_deg ?? 0)
  return (
    <div className="al-colonna al-spazio-1">
      <div
        className="al-plan__grafico-2 al-grafico-notte__cornice"
        role="img"
        aria-label={t("planner.frame.tonight.curve")}
      >
        <SvgDelGrafico>
          <FondoDelGrafico
            bande={[{ x0: bx, x1: bx + Math.max(0, bw), livello: BUIO }]}
            griglia={false}
          />
          <line
            x1={0}
            x2={W}
            y1={yMin}
            y2={yMin}
            stroke="var(--tenue)"
            strokeWidth={1}
            strokeDasharray="3 4"
            vectorEffect="non-scaling-stroke"
          />
          <AreaDelGrafico id="stanotte-area" d={`${d}L${W} ${H}L0 ${H}Z`} c="var(--accento)" />
          <LineaDelGrafico d={d} c="var(--accento)" />
          {xOra !== null && (
            <line
              x1={xOra}
              x2={xOra}
              y1={0}
              y2={H}
              stroke="var(--testo)"
              strokeWidth={1.5}
              vectorEffect="non-scaling-stroke"
            />
          )}
        </SvgDelGrafico>
      </div>
      <div className="al-plan__blocco-14 al-legenda--piccola al-testo--su-cielo-tenue">
        {oreDellAsse(oggetto.track, 2).map((o) => (
          <span
            key={o.x}
            className="al-comune__strato-3 al-plan__blocco-6"
            style={{ "--plan-left": o.x } as CSSProperties}
          >
            {o.l}
          </span>
        ))}
      </div>
    </div>
  )
}

/** Window and highest (tavola v139 Planner 857 `R2`); no site or never up: one row that says so. */
function righeDiStanotte(oggetto: PlannerObject): Riga[] {
  const pronto = oggetto.state === "ready"
  const alto = oggetto.highest
  const finestra = oggetto.window
  if (oggetto.state === "no_site")
    return [{ l: t("planner.frame.tonight.site"), v: t("planner.frame.tonight.site.v") }]
  if (alto && alto.altitude_deg < 0)
    return [{ l: maiuscola(t("ui.word.tonight")), v: t("planner.frame.tonight.never") }]
  return [
    {
      l: t("planner.night.window"),
      v: !pronto
        ? "\u{2014}"
        : finestra && finestra.length === 2
          ? `${oraDelSito(finestra[0] ?? "")} \u{2013} ${oraDelSito(finestra[1] ?? "")}`
          : t("planner.night.window.none"),
    },
    {
      l: t("planner.frame.tonight.highest"),
      v:
        pronto && alto
          ? t("planner.frame.tonight.highest.v", {
              ora: oraDelSito(alto.at),
              alt: gradi(alto.altitude_deg),
              dir: verso(alto.toward),
            })
          : "\u{2014}",
    },
  ]
}

// The section's rows: window and highest; the phone adds Moon per filter and meridian.
function righeDellaSezione(oggetto: PlannerObject, notte: Notte | undefined, telefono: boolean) {
  const base = righeDiStanotte(oggetto)
  const mai = oggetto.highest !== null && oggetto.highest.altitude_deg < 0
  if (!telefono || oggetto.state === "no_site" || mai) return base
  return [
    ...base,
    { l: t("planner.criteria.moon"), v: lunaPerFiltro(oggetto, notte) },
    { l: t("planner.night.meridian"), v: meridianoDi(oggetto) },
  ]
}

/**
 * **Stanotte** (tavola v139 Planner 193-198, 857-865): the curve, window and highest; in the
 * phone's sheet (`telefono`, the board's `righeT`) also the Moon per filter and the meridian.
 */
export function SezioneStanotte({
  oggetto,
  notte,
  adesso,
  telefono = false,
}: {
  oggetto: PlannerObject
  notte: Notte | undefined
  /** "52 degrees", or null outside the night. */
  adesso: string | null
  telefono?: boolean
}) {
  const senzaSito = oggetto.state === "no_site"
  const righe = righeDellaSezione(oggetto, notte, telefono)
  return (
    <section
      aria-label={maiuscola(t("ui.word.tonight"))}
      className="al-pannello al-pannello--in-colonna"
    >
      <span className="al-riga al-riga--base al-tra al-spazio-3">
        <b className="al-testo al-testo--testo al-testo--forte">
          {maiuscola(t("ui.word.tonight"))}
        </b>
        <span className="al-testo al-testo--nota al-testo--tenue">
          {senzaSito
            ? t("state.noSite.word")
            : t("planner.frame.tonight.now", { ora: adesso ?? "\u{2014}" })}
          {telefono && oggetto.night && ` \u00b7 ${giornoEMese(oggetto.night)}`}
        </span>
      </span>
      {!senzaSito && oggetto.track.length > 1 && (
        <Curva oggetto={oggetto} notte={notte} adesso={adesso} />
      )}
      {righe.map((r) => (
        <span
          key={r.l}
          className="al-riga al-riga--estesa al-tra al-spazio-4 al-testo al-testo--piccolo"
        >
          <span className="al-testo--su-cielo-tenue">{r.l}</span>
          <span className="al-comune__testo-34">{r.v}</span>
        </span>
      ))}
      {senzaSito && (
        <Link to="/impostazioni/siti" className="al-bottone al-bottone--testo al-fisso">
          {t("planner.frame.tonight.addSite")}
        </Link>
      )}
    </section>
  )
}
