import type { Bersaglio as Punti } from "./api/registro"
import { numero, t } from "./i18n"

// The target's side in its own units (board `Ricerca`, `residui`).
const LATO = 470
// Its centre, where the orbit is.
const C = LATO / 2
// How far from the centre a point can fall: the edge less a dot.
const RAGGIO = C - 8
// [T] the rings, in arcseconds: what a good measure keeps to, and the second it should not pass
const CERCHI = [0.5, 1]

/** The residuals around the orbit's place, one dot a measure, red past an arcsecond. Every place
 *  comes from the API, in arcseconds. */
export function Bersaglio({ punti, lato }: { punti: readonly Punti[]; lato: number }) {
  const px = (v: number) => (v / lato) * RAGGIO
  return (
    <svg
      viewBox={`0 0 ${LATO} ${LATO}`}
      width="100%"
      role="img"
      aria-label={t("research.measures.target.aria", { n: numero(punti.length) })}
    >
      <line x1={8} x2={LATO - 8} y1={C} y2={C} stroke="var(--linea)" />
      <line y1={8} y2={LATO - 8} x1={C} x2={C} stroke="var(--linea)" />
      {CERCHI.map((r) => (
        <circle
          key={r}
          cx={C}
          cy={C}
          r={px(r)}
          fill="none"
          stroke="var(--linea)"
          strokeDasharray="3 4"
        />
      ))}
      {punti.map((p) => (
        <circle
          key={p.id}
          cx={(C + px(p.x)).toFixed(1)}
          cy={(C - px(p.y)).toFixed(1)}
          r={3.5}
          fill={p.far ? "var(--male)" : "var(--accento)"}
          opacity={0.85}
        />
      ))}
      <g className="al-testo al-testo--nota" fill="var(--tenue)">
        {CERCHI.map((r) => (
          <text key={r} x={C + px(r) + 4} y={C + 16}>{`${numero(r)}\u2033`}</text>
        ))}
        <text x={LATO - 8} y={C - 8} textAnchor="end">
          {t("research.measures.ra")}
        </text>
        <text x={C + 8} y={18}>
          {t("research.measures.dec")}
        </text>
      </g>
    </svg>
  )
}
