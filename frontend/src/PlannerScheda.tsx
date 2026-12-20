import type { CSSProperties } from "react"
import { Link } from "react-router"

import type { PlannerObject } from "./api/planner"
import type { TonightOut as Notte } from "./api/tipi"
import { frameEProduzioni } from "./CieloLista"
import { gradi, oraDelSito, oreOSenzaDurata, t } from "./i18n"
import {
  asseDellaNotte,
  buioSulGrafico,
  datiDelCatalogo,
  oreDellAsse,
  percorso,
  tipoECostellazione,
  verso,
} from "./PlannerDati"

// [T] Planner v84 791: 300 x 90, from -10 to 90 degrees
const W = 300
// height of the object card's altitude curve box
const H = 90
// y on the card's altitude curve of an altitude in degrees, clamped to -10..90
const Y = (h: number) => (90 - Math.max(-10, Math.min(90, h))) * 0.9

/**
 * The card of the chosen object (tavola v139 Planner 56-98): its kind, the catalogue, my shots,
 * the night's curve and two rows. Without the time bar (step 45) it says the night's highest.
 */
export function PlannerScheda({
  oggetto,
  notte,
  onChiudi,
  onPianifica,
  destra,
}: {
  oggetto: PlannerObject
  notte: Notte | undefined
  onChiudi: () => void
  onPianifica: () => void
  /** [T] Planner v139 `disp.schR`: the room the list keeps on its right. */
  destra: string
}) {
  const r = oggetto.row
  const alt = oggetto.altitude_deg ?? 0
  const alto = oggetto.highest
  const sale = alto !== null && alto.altitude_deg > 0
  // Not ready: the hours are being written, a missing highest is not "below the horizon"
  const sotto = oggetto.state === "ready" ? t("planner.card.below") : "\u2014"
  const { x } = asseDellaNotte(oggetto.track, W)
  const { bx, bw } = buioSulGrafico(notte, x)
  const s = r.shot
  const finestra = oggetto.window
  const righe = [
    {
      l: t("planner.card.highest"),
      v: sale
        ? t("planner.card.highest.v", { alt: gradi(alto.altitude_deg), ora: oraDelSito(alto.at) })
        : sotto,
    },
    {
      l: t("planner.card.above", { alt: gradi(alt) }),
      v:
        finestra && finestra.length === 2
          ? `${oraDelSito(finestra[0] ?? "")}\u2013${oraDelSito(finestra[1] ?? "")}`
          : oggetto.state === "ready"
            ? t("planner.card.never")
            : "\u2014",
    },
  ]
  return (
    <aside
      aria-label={t("planner.card", { id: r.name })}
      className="al-pannello al-pannello--sopra al-plan__strato-7 al-entra al-plan__blocco-11"
      style={{ "--plan-right": destra } as CSSProperties}
    >
      <div className="al-riga al-riga--in-alto al-spazio-4">
        <div className="al-colonna al-spazio-2 al-flessibile al-riducibile">
          <span className="al-testo al-testo--nota al-testo--tenue">{tipoECostellazione(r)}</span>
          <b className="al-testo al-testo--titolo-grande al-testo--normale">{r.name}</b>
          {r.common_name && <span className="al-testo al-testo--testo">{r.common_name}</span>}
          <span className="al-testo al-testo--nota al-testo--tenue">
            {datiDelCatalogo(r.magnitude, r.size_arcmin)}
          </span>
        </div>
        <button
          type="button"
          className="al-bottone al-bottone--icona al-bottone--tenue al-fisso"
          onClick={onChiudi}
          aria-label={t("planner.card.close")}
        >
          {"\u00d7"}
        </button>
      </div>

      {s && (
        <div className="al-plan__colonna-8 al-interno">
          <span className="al-testo al-testo--nota al-testo--tenue">{t("planner.list.shots")}</span>
          <span className="al-riga al-riga--base al-a-capo al-spazio-3">
            <b className="al-testo al-testo--numero-enorme">
              {oreOSenzaDurata(s.integration_s, s.untimed)}
            </b>
            <span className="al-testo al-testo--piccolo al-testo--tenue">
              {frameEProduzioni(s.frames, s.productions)}
            </span>
          </span>
        </div>
      )}

      <div className="al-colonna al-spazio-3">
        <span className="al-riga al-riga--base al-spazio-3">
          <b className="al-plan__testo-16 al-testo al-testo--numero-enorme">
            {sale ? gradi(alto.altitude_deg) : "\u2014"}
          </b>
          <span className="al-testo al-testo--piccolo al-testo--tenue">
            {sale
              ? t("planner.card.high", { ora: oraDelSito(alto.at), dir: verso(alto.toward) })
              : sotto}
          </span>
        </span>
        {oggetto.track.length > 1 && (
          <div className="al-colonna al-spazio-2">
            <svg
              viewBox={`0 0 ${W} ${H}`}
              preserveAspectRatio="none"
              role="img"
              aria-label={t("planner.card.curve", { alt: gradi(alt) })}
              className="al-plan__grafico-1"
            >
              <rect x={bx} y={0} width={Math.max(0, bw)} height={H} fill="var(--carta-2)" />
              <line
                x1={0}
                x2={W}
                y1={Y(0)}
                y2={Y(0)}
                stroke="var(--linea)"
                strokeWidth={1}
                vectorEffect="non-scaling-stroke"
              />
              <line
                x1={0}
                x2={W}
                y1={Y(alt)}
                y2={Y(alt)}
                stroke="var(--tenue)"
                strokeWidth={1}
                strokeDasharray="3 4"
                vectorEffect="non-scaling-stroke"
              />
              <path className="al-curva al-tratto--accento" d={percorso(oggetto.track, x, Y)} />
            </svg>
            <div className="al-comune__blocco-12 al-testo al-testo--nota al-testo--tenue">
              {oreDellAsse(oggetto.track, 3).map((h) => (
                <span
                  key={h.x}
                  className="al-comune__strato-3 al-plan__blocco-6"
                  style={{ "--plan-left": h.x } as CSSProperties}
                >
                  {h.l}
                </span>
              ))}
            </div>
          </div>
        )}
        {righe.map((x) => (
          <span
            key={x.l}
            className="al-riga al-riga--estesa al-tra al-spazio-4 al-testo al-testo--piccolo"
          >
            <span className="al-testo al-testo--tenue">{x.l}</span>
            <span className="al-comune__testo-34">{x.v}</span>
          </span>
        ))}
      </div>

      <div className="al-riga al-riga--estesa al-a-capo al-spazio-3">
        <button type="button" className="al-bottone al-bottone--pieno" onClick={onPianifica}>
          {t("planner.card.plan")}
        </button>
        {s && (
          <Link
            to={`/archivio?q=${encodeURIComponent(r.name)}`}
            className="al-bottone al-bottone--tenue"
          >
            {t("planner.card.archive")}
          </Link>
        )}
      </div>
    </aside>
  )
}
