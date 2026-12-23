import { type CSSProperties, type KeyboardEvent, type PointerEvent, useState } from "react"

import { Carta } from "./componenti/Carta"
import { puntoDellaLinea } from "./componenti/disegno"
import { gesto } from "./componenti/gesto"
import { type Formato, useTema } from "./componenti/Tema"
import { api } from "./api/client"
import { ZENIT_DEG } from "./disegnoDellaLuna"
import { type Orizzonte, useScriviOrizzonte } from "./ImpostazioniSitiBordi"
import type { SiteOut as Sito } from "./api/tipi"
import { type Chiave, gradi, maiuscola, numero, t } from "./i18n"
import { DIREZIONI, verso } from "./PlannerDati"
import { usePreferenze } from "./preferenze"

// A measured point of the low or the high edge.
type Punto = NonNullable<Orizzonte["table"]>["points"][number]
// One list of the horizon: an altitude per degree, null where free, null without that edge.
type Profilo = readonly (number | null)[] | null

/* The tavola's drawing (Impostazioni.dc.html v139 502-533): seen from above, the rim is 0 deg, the
   centre the zenith, north up and east right. */
const S = 400
// Centre of the horizon drawing: the zenith.
const C = S / 2
// Radius of the horizon drawing's rim, altitude 0.
const RR = C - 30
// Radians per degree.
const RAD = Math.PI / 180
// Distance from the centre of an altitude in degrees, clamped between horizon and zenith.
const raggio = (alt: number) => RR * (1 - Math.max(0, Math.min(ZENIT_DEG, alt)) / ZENIT_DEG)
// Point of the horizon drawing at an azimuth and altitude, north up and east right.
const punto = (az: number, alt: number): [number, number] => [
  C + raggio(alt) * Math.sin(az * RAD),
  C - raggio(alt) * Math.cos(az * RAD),
]
// Cardinal points around the horizon drawing, each with its azimuth.
const CARDINALI: readonly [Chiave, number][] = [
  ["unit.dir.n", 0],
  ["unit.dir.e", 90],
  ["unit.dir.s", 180],
  ["unit.dir.w", 270],
]
// [T] the tavola's: one degree per arrow, fifteen with Shift
const PASSO = 1
const GRADO = "°" // glifo-ok: the tavola's degree sign
// Degrees an arrow key moves with Shift held.
const PASSO_LUNGO = 15

// An azimuth in whole degrees, 0 to 359.
const giro = (az: number) => ((az % 360) + 360) % 360
// A profile's altitude at an azimuth; null where free or without that edge.
const altezzaA = (p: Profilo | undefined, az: number) => p?.[giro(az)] ?? null
// "Sud-est": the compass word of an azimuth.
const direzione = (az: number) => maiuscola(verso(DIREZIONI[Math.round(az / 45) % 8] ?? "n"))
// A point's identity: one per edge and direction.
const chiaveDi = (p: Punto) => `${p.edge}-${p.azimuth_deg}`
// The word of a point's edge, in "bordo {basso}".
const bordo = (p: Punto) => t(p.edge === "low" ? "sites.horizon.low" : "sites.horizon.high")

// SVG path under the low edge: the rim circle and the profile, filled even-odd between.
function sagoma(basso: Profilo): string {
  const cerchio = `M${C} ${C - RR} A${RR} ${RR} 0 1 1 ${C} ${C + RR} A${RR} ${RR} 0 1 1 ${C} ${C - RR} Z `
  const linea = Array.from({ length: 361 }, (_, az) => {
    const [x, y] = punto(az, altezzaA(basso, az) ?? 0)
    return puntoDellaLinea(az > 0, x, y)
  })
  return `${cerchio}${linea.join(" ")} Z`
}

/** SVG path over the high edge, a slice from the centre for each stretch that has one. */
function coperchio(alto: Profilo): string {
  let d = ""
  let dentro = false
  for (let az = 0; az <= 360; az += 1) {
    const h = altezzaA(alto, az)
    if (h !== null) {
      const [x, y] = punto(az, h)
      d += `${dentro ? "" : `M${C} ${C} `}${puntoDellaLinea(true, x, y)} `
    } else if (dentro) d += "Z "
    dentro = h !== null
  }
  return dentro ? `${d}Z` : d
}

/** Where the low edge with its margin rises past the minimum: the thick stroke of the tavola. */
function sopra(o: Orizzonte, minimo: number): string {
  let d = ""
  let dentro = false
  for (let az = 0; az <= 360; az += 1) {
    const h = altezzaA(o.low_deg, az)
    if (h === null || (altezzaA(o.from_deg, az) ?? 0) <= minimo) {
      dentro = false
      continue
    }
    const [x, y] = punto(az, h)
    d += `${puntoDellaLinea(dentro, x, y)} `
    dentro = true
  }
  return d
}

// The lowest altitude that counts: the Planner's minimum, or the low edge with its margin.
const daDove = (minimo: number | null, h: number) => Math.max(minimo ?? 0, h)

// "bordo basso 40 deg", and when the minimum altitude counts instead.
function letturaBasso(basso: number | null, da: number, minimo: number | null): string {
  if (basso === null) return t("sites.horizon.reading.noLow")
  const h = gradi(basso)
  if (minimo === null || da > minimo) return t("sites.horizon.reading.low", { h })
  return t("sites.horizon.reading.floor", { h, n: gradi(minimo) })
}

// "bordo alto 60 deg: il cielo utile va da 42 a 58", or free to the zenith.
function letturaAlto(alto: number | null, da: number, a: number | null): string {
  if (alto === null || a === null)
    return t(da < ZENIT_DEG ? "sites.horizon.reading.free" : "sites.horizon.reading.walled")
  const h = gradi(alto)
  if (a <= da) return t("sites.horizon.reading.closed", { h })
  return t("sites.horizon.reading.high", { h, da: gradi(da), a: gradi(a) })
}

/** What one direction says (tavola v139 515): the low edge, then the open sky under the high one. */
function letturaDi(o: Orizzonte | null, az: number, minimo: number | null): string {
  if (!o) return t("sites.horizon.none")
  const da = daDove(minimo, altezzaA(o.from_deg, az) ?? 0)
  const basso = letturaBasso(altezzaA(o.low_deg, az), da, minimo)
  const alto = letturaAlto(altezzaA(o.high_deg, az), da, altezzaA(o.to_deg, az))
  return `${direzione(az)} ${numero(az)}${GRADO}: ${basso} \u00b7 ${alto}`
}

/** The sky from above, the same for every site: rim, 60 degrees, zenith, a tick every 30. */
function Cielo() {
  return (
    <>
      <circle cx={C} cy={C} r={RR} fill="var(--carta-2)" />
      <circle
        cx={C}
        cy={C}
        r={raggio(60)}
        fill="none"
        stroke="var(--tenue)"
        strokeOpacity={0.3}
        strokeDasharray="2 4"
      />
      <circle cx={C} cy={C} r={2} fill="var(--tenue)" />
      {Array.from({ length: 12 }, (_, k) => {
        const a = k * 30
        const [x1, y1] = punto(a, 0)
        return (
          <line
            key={a}
            x1={x1}
            y1={y1}
            x2={C + (RR + 6) * Math.sin(a * RAD)}
            y2={C - (RR + 6) * Math.cos(a * RAD)}
            stroke="var(--tenue)"
            strokeOpacity={0.6}
          />
        )
      })}
    </>
  )
}

/** The degrees of the circles and the cardinal points. */
function Lettere({ minimo }: { minimo: number | null }) {
  const vicino = minimo !== null && Math.abs(minimo - 60) <= 8
  const cerchi = [...(minimo === null ? [] : [minimo]), ...(vicino ? [] : [60])]
  return (
    <>
      {cerchi.map((a) => (
        <text key={a} x={C + 5} y={C - raggio(a) - 4} fill="var(--tenue)" fontSize={11}>
          {`${a}${GRADO}`}
        </text>
      ))}
      {CARDINALI.map(([k, a]) => (
        <text
          key={k}
          x={C + (RR + 18) * Math.sin(a * RAD)}
          y={C - (RR + 18) * Math.cos(a * RAD) + 4.5}
          fill="var(--testo)"
          fontSize={13}
          fontWeight={600}
          textAnchor="middle"
        >
          {t(k)}
        </text>
      ))}
    </>
  )
}

/** The covered sky, under the low edge and over the high one. */
function Coperto({ o }: { o: Orizzonte | null }) {
  const scuro = useTema().modo === "scuro"
  const veste = {
    className: "al-imp__orizzonte-sagoma",
    fillOpacity: scuro ? 0.42 : 0.32,
    fill: "var(--tenue)",
    stroke: "var(--testo)",
    strokeOpacity: 0.55,
    strokeWidth: 1,
  }
  return (
    <>
      {o?.low_deg && <path d={sagoma(o.low_deg)} fillRule="evenodd" {...veste} />}
      {o?.high_deg && <path d={coperchio(o.high_deg)} {...veste} />}
    </>
  )
}

/** A measured point: filled on the low edge, hollow on the high one. */
function Segnato({ p, suo, onScelto }: { p: Punto; suo: boolean; onScelto: (p: Punto) => void }) {
  const [x, y] = punto(p.azimuth_deg, p.altitude_deg)
  return (
    <circle
      cx={x}
      cy={y}
      r={suo ? 7 : 4.5}
      fill={p.edge === "low" ? "var(--testo)" : "var(--carta-2)"}
      stroke={suo ? "var(--accento)" : "var(--testo)"}
      strokeWidth={suo ? 3 : 1.5}
      className="al-imp__orizzonte-punto"
      onClick={() => onScelto(p)}
    >
      <title>{nomeDelPunto(p)}</title>
    </circle>
  )
}

/** The horizon seen from above: a slider over the azimuth, the measured points to choose. */
function Disegno({
  o,
  minimo,
  az,
  onAz,
  scelto,
  onScelto,
  lettura,
}: {
  o: Orizzonte | null
  minimo: number | null
  az: number
  onAz: (az: number) => void
  scelto: string | null
  onScelto: (p: Punto) => void
  lettura: string
}) {
  const scegli = (e: PointerEvent<SVGSVGElement>) => {
    const r = e.currentTarget.getBoundingClientRect()
    const dx = e.clientX - (r.left + r.width / 2)
    const dy = e.clientY - (r.top + r.height / 2)
    onAz(giro(Math.round(Math.atan2(dx, -dy) / RAD)))
  }
  const tasto = (e: KeyboardEvent<SVGSVGElement>) => {
    const passo = e.shiftKey ? PASSO_LUNGO : PASSO
    const verso = { ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1 }[e.key]
    if (!verso) return
    e.preventDefault()
    onAz(giro(az + verso * passo))
  }
  const [px, py] = punto(az, daDove(minimo, altezzaA(o?.from_deg, az) ?? 0))
  const [ex, ey] = punto(az, 0)
  return (
    <div className="al-imp__orizzonte-disegno">
      <svg
        viewBox={`0 0 ${S} ${S}`}
        width="100%"
        height="100%"
        role="slider"
        tabIndex={0}
        aria-label={t("sites.horizon.aria")}
        aria-valuemin={0}
        aria-valuemax={359}
        aria-valuenow={az}
        aria-valuetext={lettura}
        onPointerMove={scegli}
        onPointerDown={scegli}
        onKeyDown={tasto}
        className="al-imp__orizzonte"
      >
        <Cielo />
        <Coperto o={o} />
        {minimo !== null && (
          <circle
            cx={C}
            cy={C}
            r={raggio(minimo)}
            fill="none"
            stroke="var(--testo)"
            strokeWidth={1.5}
            strokeDasharray="6 4"
            strokeOpacity={0.85}
          />
        )}
        {o?.table?.points.map((p) => (
          <Segnato key={chiaveDi(p)} p={p} suo={scelto === chiaveDi(p)} onScelto={onScelto} />
        ))}
        {o && minimo !== null && (
          <path
            d={sopra(o, minimo)}
            fill="none"
            stroke="var(--testo)"
            strokeWidth={3.5}
            strokeLinecap="round"
            strokeLinejoin="round"
            pointerEvents="none"
          />
        )}
        <Lettere minimo={minimo} />
        <line
          x1={ex}
          y1={ey}
          x2={C}
          y2={C}
          stroke="var(--accento)"
          strokeWidth={1.5}
          strokeDasharray="3 3"
        />
        <circle
          cx={px}
          cy={py}
          r={6}
          fill="var(--su-immagine)"
          stroke="var(--accento)"
          strokeWidth={2.5}
          pointerEvents="none"
        />
      </svg>
    </div>
  )
}

// "Est 90 deg, bordo basso 12": a point in the list and on the drawing.
function nomeDelPunto(p: Punto): string {
  return t("sites.horizon.point", {
    direzione: direzione(p.azimuth_deg),
    az: numero(p.azimuth_deg),
    bordo: bordo(p),
    h: numero(p.altitude_deg),
  })
}

/** The points under the drawing (tavola v139 98-99): one chosen is seen on it, a wrong one goes
 *  with Togli and comes back with Annulla. */
function ElencoDeiPunti({
  sito,
  punti,
  scelto,
  onScelto,
}: {
  sito: Sito
  punti: readonly Punto[]
  scelto: string | null
  onScelto: (p: Punto) => void
}) {
  const scrivi = useScriviOrizzonte(sito)
  const [tolto, setTolto] = useState<Punto | null>(null)
  const rotta = "/api/v1/sites/{site_id}/horizon/point"
  const path = { site_id: sito.id }
  const togli = (p: Punto) =>
    gesto(async () => {
      if (!p.removable) return
      const query = { azimuth_deg: p.azimuth_deg, edge: p.edge }
      const fatto = await scrivi(() => api.DELETE(rotta, { params: { path, query } }))
      if (fatto.data) setTolto(p)
    })
  const annulla = (p: Punto) =>
    gesto(async () => {
      const body = { azimuth_deg: p.azimuth_deg, altitude_deg: p.altitude_deg, edge: p.edge }
      const fatto = await scrivi(() => api.PUT(rotta, { params: { path }, body }))
      if (fatto.data) setTolto(null)
    })
  return (
    <>
      <div
        className="al-imp__oz-lista al-separato"
        role="list"
        aria-label={t("sites.horizon.points")}
      >
        {punti.map((p) => (
          <span
            key={chiaveDi(p)}
            className="al-imp__oz-voce"
            role="listitem"
            aria-current={scelto === chiaveDi(p) ? "true" : "false"}
          >
            <a
              href="#"
              onClick={gesto(() => onScelto(p))}
              className="al-imp__oz-voce-t al-testo al-testo--piccolo"
            >
              {nomeDelPunto(p)}
            </a>
            <a
              href="#"
              onClick={togli(p)}
              aria-disabled={p.removable ? "false" : "true"}
              title={p.removable ? undefined : t("sites.horizon.point.last")}
              aria-label={t("sites.horizon.point.remove", {
                az: numero(p.azimuth_deg),
                bordo: bordo(p),
              })}
              className="al-bottone al-bottone--testo"
            >
              {t("action.remove")}
            </a>
          </span>
        ))}
      </div>
      {tolto && !punti.some((p) => chiaveDi(p) === chiaveDi(tolto)) && (
        <span className="al-testo al-testo--piccolo" role="status">
          {t("sites.horizon.point.removed")}{" "}
          <a href="#" onClick={annulla(tolto)} className="al-bottone al-bottone--testo">
            {t("sites.horizon.point.undo")}
          </a>
        </span>
      )}
    </>
  )
}

/** **L'orizzonte a 360** (tavola v139 87-103): the two edges, the Planner's minimum dashed, the
 *  direction under the pointer or the arrows read aloud, and the measured points. */
export function OrizzonteA360({ formato, sito }: { formato: Formato; sito: Sito }) {
  const tel = formato === "telefono"
  const scritto = usePreferenze().data?.values.planner_alt_deg
  const minimo = typeof scritto === "number" ? scritto : null
  const [az, setAz] = useState(90)
  const [scelto, setScelto] = useState<string | null>(null)
  const scuro = useTema().modo === "scuro"
  const o = sito.horizon
  const punti = o?.table?.points ?? []
  const lettura = letturaDi(o, az, minimo)
  const scegli = (p: Punto) => {
    setScelto((prima) => (prima === chiaveDi(p) ? null : chiaveDi(p)))
    setAz(giro(Math.round(p.azimuth_deg)))
  }
  const disegno = (
    <Disegno
      o={o}
      minimo={minimo}
      az={az}
      onAz={setAz}
      scelto={scelto}
      onScelto={scegli}
      lettura={lettura}
    />
  )
  // [T] v139 534: the shape's swatch in its fill, the two lines by data-linea
  const sagomaFondo = `color-mix(in srgb, var(--tenue) ${scuro ? 42 : 32}%, transparent)`
  const legenda = [
    o
      ? {
          n: t(o.high_deg ? "sites.horizon.legend.covered" : "sites.horizon.legend.shape"),
          fondo: sagomaFondo,
          linea: undefined,
        }
      : null,
    punti.length
      ? { n: t("sites.horizon.legend.points"), fondo: "transparent", linea: undefined }
      : null,
    minimo !== null
      ? { n: t("sites.horizon.legend.floor", { n: minimo }), fondo: "transparent", linea: "minima" }
      : null,
    o?.low_deg
      ? { n: t("sites.horizon.legend.over"), fondo: "transparent", linea: "spessa" }
      : null,
  ].filter((v) => v !== null)
  const voci = legenda.map((l) => (
    <span key={l.n} className="al-imp__riga-8">
      <i
        className="al-imp__blocco-6 al-imp__blocco-23"
        data-linea={l.linea}
        style={{ "--imp-background": l.fondo } as CSSProperties}
      />
      <span>{l.n}</span>
    </span>
  ))
  // keyed by the import: a new table drops the undo of the old one
  const elenco = o?.table && punti.length > 0 && (
    <ElencoDeiPunti
      key={o.table.imported_at}
      sito={sito}
      punti={punti}
      scelto={scelto}
      onScelto={scegli}
    />
  )
  if (tel) {
    return (
      <Carta
        formato={formato}
        ritardo={60}
        padding="20px 12px"
        gap={12}
        etichetta={t("sites.horizon.card")}
      >
        <span className="al-testo al-testo--titolo al-testo--forte">{t("sites.horizon.card")}</span>
        {disegno}
        <span className="al-testo al-testo--testo al-testo--forte" aria-live="polite">
          {lettura}
        </span>
        <span className="al-colonna al-spazio-2 al-testo al-testo--nota al-testo--tenue">
          {voci}
        </span>
        {elenco}
      </Carta>
    )
  }
  return (
    <Carta
      formato={formato}
      colonne={12}
      ritardo={120}
      padding="24px 28px"
      gap={14}
      etichetta={t("sites.horizon.card")}
    >
      <div className="al-riga al-riga--base al-a-capo al-tra al-spazio-4">
        <span className="al-testo al-testo--titolo al-testo--forte al-testo--di-fila">
          {t("sites.horizon.card")}
        </span>
        <span className="al-testo al-testo--piccolo al-testo--tenue">
          {t("sites.horizon.card.sub")}
        </span>
      </div>
      <div className="al-imp__griglia-5">
        <div className="al-imp__blocco-5">{disegno}</div>
        <div className="al-colonna al-spazio-5 al-riducibile">
          <span className="al-testo al-testo--grande al-testo--forte" aria-live="polite">
            {lettura}
          </span>
          <span className="al-colonna al-spazio-3 al-testo al-testo--piccolo al-testo--tenue">
            {voci}
          </span>
          {elenco}
        </div>
      </div>
    </Carta>
  )
}
