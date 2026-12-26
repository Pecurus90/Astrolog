import { type CSSProperties, useState } from "react"

import type { Curva } from "./api/registro"
import { Carta } from "./componenti/Carta"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { giornoIso, notte, numero, oraDelSito, t } from "./i18n"
import { magnitudine } from "./RicercaOggettiDati"

/** A drawing's width in its own units, in the object's window (board `Ricerca`). */
export const W = 620
// Its height.
const H = 340
// Its left edge, past the magnitudes.
const X0 = 58
// Its right edge.
const X1 = W - 14
// Its top edge, the brightest.
const Y0 = 24
// Its bottom edge, over the dates.
const Y1 = H - 40

/** A magnitude on the drawing. */
type Punto = Curva["points"][number]

// The night a measure belongs to, or its day where the calendar ends.
const notteDi = (m: Punto) => notte(m.night ?? giornoIso(m.at_utc))
// "02:08 UT".
const oraDi = (m: Punto) => t("register.curve.hour", { ora: oraDelSito(m.at_utc) })

// "8 dic 2026, 02:08 UT: 18,2", or "... non vista, piu' debole di 14,5".
const etichetta = (p: Punto) =>
  t("register.curve.point", {
    giorno: notteDi(p),
    ora: oraDi(p),
    mag: p.fainter ? `${t("register.curve.fainter")} ${magnitudine(p.mag)}` : magnitudine(p.mag),
  })

// What is under the drawing: the hours of one night, or the first and the last night.
function piede(misure: readonly Punto[]): { da: string; a: string; centro: string } {
  const [prima, ultima] = [misure[0], misure[misure.length - 1]]
  if (!prima || !ultima) return { da: "", a: "", centro: "" }
  if (prima === ultima) return { da: "", a: "", centro: `${notteDi(prima)}, ${oraDi(prima)}` }
  if (notteDi(prima) === notteDi(ultima))
    return { da: oraDi(prima), a: oraDi(ultima), centro: notteDi(prima) }
  return { da: notteDi(prima), a: notteDi(ultima), centro: "" }
}

/** A word on a drawing, in the note's size. */
export function Scritta({
  x,
  y,
  dove = "start",
  tinta = "var(--tenue)",
  children,
}: {
  x: number
  y: number
  dove?: "start" | "end" | "middle"
  tinta?: string
  children: string | undefined
}) {
  return (
    <text x={x} y={y} textAnchor={dove} className="al-testo al-testo--nota" fill={tinta}>
      {children}
    </text>
  )
}

/** A dot of the legend with its word. */
export function VoceDiLegenda({ colore, children }: { colore: string; children: string }) {
  return (
    <span className="al-legenda__voce">
      <i
        className="al-legenda__pallino"
        aria-hidden="true"
        style={{ "--legenda-colore": colore } as CSSProperties}
      />
      {children}
    </span>
  )
}

/** A band's magnitudes drawn: a dot each, grey where it was not seen. */
export function DisegnoDellaCurva({ curva }: { curva: Curva }) {
  const { band, points } = curva
  const sotto = piede(points)
  return (
    <div className="al-ric__grafico al-interno">
      <svg
        viewBox={`0 0 ${W} ${H}`}
        width="100%"
        role="img"
        aria-label={t("register.curve.aria", {
          banda: band ?? "",
          misure: t("register.measures", { n: numero(points.length) }),
          chiara: magnitudine(curva.brightest),
          debole: magnitudine(curva.faintest),
        })}
      >
        {[Y0, Y1].map((y) => (
          <line key={y} x1={X0} x2={X1} y1={y} y2={y} stroke="var(--linea)" />
        ))}
        {points.map((p) => (
          <circle
            key={p.id}
            cx={(X0 + p.x * (X1 - X0)).toFixed(1)}
            cy={(Y0 + p.y * (Y1 - Y0)).toFixed(1)}
            r={points.length < 50 ? 4.5 : 2.5}
            fill={p.fainter ? "var(--tenue)" : "var(--accento)"}
          >
            <title>{etichetta(p)}</title>
          </circle>
        ))}
        <Scritta x={X0 - 8} y={Y0 + 4} dove="end">
          {magnitudine(curva.top)}
        </Scritta>
        <Scritta x={X0 - 8} y={Y1 + 4} dove="end">
          {magnitudine(curva.bottom)}
        </Scritta>
        <Scritta x={X0} y={H - 8} dove="start">
          {sotto.da}
        </Scritta>
        <Scritta x={(X0 + X1) / 2} y={H - 8} dove="middle">
          {sotto.centro}
        </Scritta>
        <Scritta x={X1} y={H - 8} dove="end">
          {sotto.a}
        </Scritta>
      </svg>
    </div>
  )
}

/** The magnitudes the user measured of an object, a filter at a time: a dot each, grey where it was
 *  not seen. Every place comes from the API. */
export function CurvaDiLuce({
  curve,
  banda,
}: {
  curve: readonly Curva[]
  /** The filter open at first. */
  banda: string | null
}) {
  const [scelta, setScelta] = useState(banda)
  const aperta = curve.find((c) => c.band === scelta) ?? curve[0]
  if (!aperta)
    return (
      <Carta colonne={7} padding="s-6 s-5" gap="s-4" etichetta={t("register.curve")}>
        <span className="al-testo al-testo--piccolo al-testo--tenue">
          {t("register.curve.none")}
        </span>
      </Carta>
    )
  const { band, points } = aperta
  const titolo = band ? t("register.curve.in", { banda: band }) : t("register.curve")
  return (
    <Carta colonne={7} padding="s-6 s-5" gap="s-4" etichetta={titolo}>
      <h2 className="al-ric__blocco-t al-testo al-testo--nota al-testo--forte al-testo--tenue">
        {titolo}
      </h2>
      {curve.length > 1 && (
        <PillolaScelta
          misura="piccola"
          fondo="carta2"
          etichetta={t("register.curve.band")}
          opzioni={curve.map((c) => ({
            l: c.band ?? "?",
            sel: c === aperta,
            on: () => setScelta(c.band),
          }))}
        />
      )}
      <DisegnoDellaCurva curva={aperta} />
      <span className="al-legenda">
        <VoceDiLegenda colore="var(--accento)">{t("register.curve.seen")}</VoceDiLegenda>
        {points.some((p) => p.fainter) && (
          <VoceDiLegenda colore="var(--tenue)">{t("register.curve.notSeen")}</VoceDiLegenda>
        )}
      </span>
    </Carta>
  )
}
