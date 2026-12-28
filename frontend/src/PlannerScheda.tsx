import type { CSSProperties, ReactNode } from "react"
import { Link } from "react-router"

import type { PlannerObject } from "./api/planner"
import type { TonightOut as Notte } from "./api/tipi"
import { frameEProduzioni } from "./CieloLista"
import { PillolaDiAdesso } from "./CupolaComandi"
import type { Adesso } from "./CupolaDati"
import { gradi, oraDelSito, oraNelFuso, oreOSenzaDurata, t } from "./i18n"
import {
  asseDellaNotte,
  buioSulGrafico,
  datiDelCatalogo,
  DIREZIONI,
  oreDellAsse,
  percorso,
  trattiVisibili,
  tipoECostellazione,
  verso,
} from "./PlannerDati"

// [T] Planner v84 791: 300 x 90, from -10 to 90 degrees
const W = 300
// height of the object card's altitude curve box
const H = 90
// y on the card's altitude curve of an altitude in degrees, clamped to -10..90
const Y = (h: number) => (90 - Math.max(-10, Math.min(90, h))) * 0.9

// An altitude in large, what it is beside it, and how it stands; null: not known, or under.
function Altezza({
  alta,
  detto,
  children,
}: {
  alta: number | null
  detto: string
  children?: ReactNode
}) {
  return (
    <span className="al-riga al-tra al-spazio-3">
      <span className="al-riga al-riga--base al-spazio-3">
        <b className="al-plan__testo-16 al-testo al-testo--numero-enorme">
          {alta !== null && alta >= 0 ? gradi(alta) : "\u2014"}
        </b>
        <span className="al-testo al-testo--piccolo al-testo--tenue">{detto}</span>
      </span>
      {children}
    </span>
  )
}

// "alto alle 21:40, verso est", or under the horizon at that hour
function dettoAdesso({ alt, az, t: istante, zona }: Adesso): string {
  const ora = oraNelFuso(istante, zona)
  const dove = DIREZIONI[Math.round(az / 45) % 8]
  return alt < 0 || !dove
    ? t("planner.card.belowAt", { ora })
    : t("planner.card.high", { ora, dir: verso(dove) })
}

// The hour shown on the night's curve; outside the track there is nothing to mark.
function SegnoDellOra({ x }: { x: number }) {
  if (x < 0 || x > W) return null
  return (
    <line
      x1={x}
      x2={x}
      y1={0}
      y2={H}
      stroke="var(--testo)"
      strokeWidth={1.5}
      vectorEffect="non-scaling-stroke"
      data-ora="mostrata"
    />
  )
}

/**
 * The card of the chosen object (tavola v139 Planner 56-98): its kind, the catalogue, my shots,
 * the night's curve and two rows. With the dome it stands in the list's column (Marco 28/12) and says
 * where the object is at the hour shown; on the phone, the night's highest.
 */
export function PlannerScheda({
  oggetto,
  notte,
  onChiudi,
  onPianifica,
  destra,
  adesso = null,
}: {
  oggetto: PlannerObject
  notte: Notte | undefined
  onChiudi: () => void
  onPianifica: () => void
  /** The phone's card, over the sky: its room on the right. Absent: it is in the list's column. */
  destra?: string
  /** Where it stands at the hour the dome shows; null: no dome, the night's highest. */
  adesso?: Adesso | null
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
  const righe = [
    {
      l: t("planner.card.highest"),
      v: sale
        ? t("planner.card.highest.v", { alt: gradi(alto.altitude_deg), ora: oraDelSito(alto.at) })
        : sotto,
    },
    {
      l: t("planner.card.above", { alt: gradi(alt) }),
      v: oggetto.windows.length
        ? trattiVisibili(oggetto.windows)
        : oggetto.state === "ready"
          ? t("planner.card.never")
          : "\u2014",
    },
  ]
  // in the column it stays in sight however low the screen; the phone keeps it at the end
  const pianifica = (
    <button type="button" className="al-bottone al-bottone--pieno" onClick={onPianifica}>
      {t("planner.card.plan")}
    </button>
  )
  return (
    <aside
      aria-label={t("planner.card", { id: r.name })}
      className={`al-pannello al-pannello--sopra al-entra ${destra ? "al-plan__strato-7 al-plan__blocco-11" : "al-plan__scheda"}`}
      style={{ "--plan-right": destra } as CSSProperties}
    >
      {!destra && (
        <div className="al-riga al-tra al-spazio-3">
          <button type="button" className="al-bottone al-bottone--tenue" onClick={onChiudi}>
            {t("planner.card.back")}
          </button>
          {pianifica}
        </div>
      )}
      <div className="al-riga al-riga--in-alto al-spazio-4">
        <div className="al-colonna al-spazio-2 al-flessibile al-riducibile">
          <span className="al-testo al-testo--nota al-testo--tenue">{tipoECostellazione(r)}</span>
          <b className="al-testo al-testo--titolo-grande al-testo--normale">{r.name}</b>
          {r.common_name && <span className="al-testo al-testo--testo">{r.common_name}</span>}
          <span className="al-testo al-testo--nota al-testo--tenue">
            {datiDelCatalogo(r.magnitude, r.size_arcmin)}
          </span>
        </div>
        {destra && (
          <button
            type="button"
            className="al-bottone al-bottone--icona al-bottone--tenue al-fisso"
            onClick={onChiudi}
            aria-label={t("planner.card.close")}
          >
            {"\u00d7"}
          </button>
        )}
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
        {adesso ? (
          <Altezza alta={adesso.alt} detto={dettoAdesso(adesso)}>
            <PillolaDiAdesso giudizio={adesso.giudizio} />
          </Altezza>
        ) : (
          <Altezza
            alta={sale ? alto.altitude_deg : null}
            detto={
              sale
                ? t("planner.card.high", { ora: oraDelSito(alto.at), dir: verso(alto.toward) })
                : sotto
            }
          />
        )}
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
              {adesso && <SegnoDellOra x={x(new Date(adesso.t).toISOString())} />}
            </svg>
            <div className="al-comune__blocco-12 al-testo al-testo--nota al-testo--tenue">
              {oreDellAsse(oggetto.track, 3).map((h) => (
                <span
                  key={h.x}
                  className="al-comune__strato-3"
                  style={{ "--piano-l": h.x } as CSSProperties}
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
        {destra && pianifica}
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
