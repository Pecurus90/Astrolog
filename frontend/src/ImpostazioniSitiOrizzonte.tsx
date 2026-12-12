import { useQueryClient } from "@tanstack/react-query"
import { type ChangeEvent, type KeyboardEvent, type PointerEvent, useRef, useState } from "react"

import { Carta } from "./componenti/Carta"
import { puntoDellaLinea } from "./componenti/disegno"
import { gesto } from "./componenti/gesto"
import type { Formato } from "./componenti/Tema"
import { api } from "./api/client"
import { ZENIT_DEG } from "./disegnoDellaLuna"
import { useScriviSito } from "./ImpostazioniSiti"
import type { SiteOut as Sito } from "./api/tipi"
import { type Chiave, giorno, maiuscola, numero, t } from "./i18n"
import { DIREZIONI, verso } from "./PlannerDati"
import { usePreferenze } from "./preferenze"

// The site's imported N.I.N.A. horizon file: an altitude at each whole degree of azimuth.
type Orizzonte = NonNullable<Sito["horizon"]>

/* The tavola's drawing (Impostazioni.dc.html 680-700): seen from above, the rim is 0 deg, the centre
   the zenith, north up and east right. */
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
// [T] the API's cap on the file name (api/sites.py, _FILE_NAME)
const NOME_MAX = 120

// Horizon altitude at an azimuth in whole degrees, wrapped to 0-359; 0 where unknown.
const altezzaA = (o: Orizzonte, az: number) => o.profile_deg[((az % 360) + 360) % 360] ?? 0

// "N points read today / yesterday / on day" under the horizon card's title.
function sottotitolo(o: Orizzonte): string {
  const n = numero(o.points)
  if (o.imported_day === "today") return t("sites.horizon.read.today", { n })
  if (o.imported_day === "yesterday") return t("sites.horizon.read.yesterday", { n })
  return t("sites.horizon.read", { n, giorno: giorno(o.imported_at) })
}

/** **Orizzonte** in Il sito (tavola 51-58): the file and its points, or none, or the file that does
 *  not read; Importa file, or Sostituisci and Togli. */
export function RigaOrizzonte({ sito }: { sito: Sito }) {
  const scrivi = useScriviSito(sito.is_default)
  const cache = useQueryClient()
  const file = useRef<HTMLInputElement>(null)
  const [illeggibile, setIlleggibile] = useState(false)
  const o = sito.horizon
  const dopo = async (data: unknown) => {
    if (data) await cache.invalidateQueries({ queryKey: ["projects"] })
  }
  const importa = async (e: ChangeEvent<HTMLInputElement>) => {
    const scelto = e.target.files?.[0]
    e.target.value = "" // the same file can be chosen again
    if (!scelto) return
    const fatto = await scrivi(
      () =>
        api.PUT("/api/v1/sites/{site_id}/horizon", {
          params: { path: { site_id: sito.id }, query: { name: scelto.name.slice(0, NOME_MAX) } },
          body: scelto as unknown as string,
          bodySerializer: (b: unknown) => b as BodyInit,
          headers: { "Content-Type": "text/plain" },
        }),
      [413, 422],
    )
    setIlleggibile(fatto.status === 413 || fatto.status === 422)
    await dopo(fatto.data)
  }
  const togli = gesto(async () => {
    setIlleggibile(false)
    const fatto = await scrivi(() =>
      api.DELETE("/api/v1/sites/{site_id}/horizon", { params: { path: { site_id: sito.id } } }),
    )
    await dopo(fatto.data)
  })
  const apri = gesto(() => file.current?.click())
  const secondaria = {
    fontWeight: 500,
    background: "transparent",
    color: "var(--testo)",
    boxShadow: "inset 0 0 0 1.5px var(--linea)",
  }
  const azioni = o
    ? [
        { l: t("action.replace"), on: apri, stile: secondaria },
        { l: t("action.remove"), on: togli, stile: secondaria },
      ]
    : [
        {
          l: t("sites.horizon.import"),
          on: apri,
          stile: { fontWeight: 600, background: "var(--scelta)", color: "var(--scelta-testo)" },
        },
      ]
  return (
    <div className="al-imp__griglia-4">
      <input
        ref={file}
        className="al-imp__blocco-2"
        type="file"
        accept=".hrz,.txt,text/plain"
        aria-label={t("sites.horizon.file")}
        tabIndex={-1}
        onChange={(e) => void importa(e)}
      />
      <span className="al-imp__testo-2">{t("sites.horizon")}</span>
      <span className="al-imp__colonna-3">
        {o ? (
          <span className="al-imp__colonna-1">
            <b className="al-imp__testo-7">{o.file}</b>
            <span className="al-imp__testo-8">{sottotitolo(o)}</span>
          </span>
        ) : null}
        {!o && !illeggibile ? (
          <span className="al-imp__testo-9">{t("sites.horizon.none")}</span>
        ) : null}
        {illeggibile ? (
          <span
            className="al-imp__riga-7"
            role="alert"
            style={{ background: "var(--incerto-fondo)", color: "var(--incerto-testo)" }}
          >
            <b className="al-imp__tondo-1" aria-hidden="true">
              !
            </b>
            <span className="al-imp__testo-10">{t("sites.horizon.unreadable")}</span>
          </span>
        ) : null}
        <span className="al-imp__riga-4">
          {azioni.map((a) => (
            <a key={a.l} className="al-imp__pillola-2" href="#" onClick={a.on} style={a.stile}>
              {a.l}
            </a>
          ))}
        </span>
        <span className="al-imp__testo-11">{t("sites.horizon.what")}</span>
      </span>
    </div>
  )
}

// SVG path of the hidden sky: the rim circle and the horizon profile, filled even-odd between.
function sagoma(o: Orizzonte): string {
  const giro = `M${C} ${C - RR} A${RR} ${RR} 0 1 1 ${C} ${C + RR} A${RR} ${RR} 0 1 1 ${C} ${C - RR} Z `
  const bordo = Array.from({ length: 361 }, (_, az) => {
    const [x, y] = punto(az, altezzaA(o, az))
    return puntoDellaLinea(az > 0, x, y)
  })
  return `${giro}${bordo.join(" ")} Z`
}

/** Where the shape rises past the minimum: the thick stroke of the tavola. */
function sopra(o: Orizzonte, minimo: number): string {
  let d = ""
  let dentro = false
  for (let az = 0; az <= 360; az += 1) {
    const h = altezzaA(o, az)
    if (h <= minimo) {
      dentro = false
      continue
    }
    const [x, y] = punto(az, h)
    d += `${puntoDellaLinea(dentro, x, y)} `
    dentro = true
  }
  return d
}

/** **L'orizzonte a 360** (tavola 79-90 and 282-288): the shape, the Planner's minimum dashed, the
 *  direction under the pointer or the arrows read aloud. */
export function OrizzonteA360({ formato, sito }: { formato: Formato; sito: Sito }) {
  const tel = formato === "telefono"
  const scritto = usePreferenze().data?.values.planner_alt_deg
  const minimo = typeof scritto === "number" ? scritto : null
  const [az, setAz] = useState(90)
  const [fuoco, setFuoco] = useState(false)
  const o = sito.horizon
  const h = o ? altezzaA(o, az) : 0
  const direzione = maiuscola(verso(DIREZIONI[Math.round(az / 45) % 8] ?? "n"))
  const lettura = !o
    ? t("sites.horizon.none")
    : t(minimo !== null && h <= minimo ? "sites.horizon.reading.floor" : "sites.horizon.reading", {
        direzione,
        az: numero(az),
        h: numero(Math.round(h)),
      })
  const scegli = (e: PointerEvent<SVGSVGElement>) => {
    const r = e.currentTarget.getBoundingClientRect()
    const dx = e.clientX - (r.left + r.width / 2)
    const dy = e.clientY - (r.top + r.height / 2)
    setAz(Math.round((Math.atan2(dx, -dy) / RAD + 360) % 360))
  }
  const tasto = (e: KeyboardEvent<SVGSVGElement>) => {
    const passo = e.shiftKey ? PASSO_LUNGO : PASSO
    const verso = { ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1 }[e.key]
    if (!verso) return
    e.preventDefault()
    setAz((a) => (((a + verso * passo) % 360) + 360) % 360)
  }
  const conta = Math.max(minimo ?? 0, h)
  const [px, py] = punto(az, conta)
  const [ex, ey] = punto(az, 0)
  const etichette: [string, number][] =
    minimo === null
      ? [[`60${GRADO}`, 60]]
      : Math.abs(minimo - 60) > 8
        ? [
            [`${minimo}${GRADO}`, minimo],
            [`60${GRADO}`, 60],
          ]
        : [[`${minimo}${GRADO}`, minimo]]
  const disegno = (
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
      onFocus={() => setFuoco(true)}
      onBlur={() => setFuoco(false)}
      className="app-orizzonte"
      style={{ outline: fuoco ? "2px solid var(--testo)" : "none" }}
    >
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
      {o ? (
        <path
          key={o.imported_at}
          d={sagoma(o)}
          fillRule="evenodd"
          className="app-orizzonte__sagoma"
          fill="var(--tenue)"
          stroke="var(--testo)"
          strokeOpacity={0.55}
          strokeWidth={1}
        />
      ) : null}
      {minimo !== null ? (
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
      ) : null}
      {o && minimo !== null ? (
        <path
          d={sopra(o, minimo)}
          fill="none"
          stroke="var(--testo)"
          strokeWidth={3.5}
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      ) : null}
      {etichette.map(([l, a]) => (
        <text key={l} x={C + 5} y={C - raggio(a) - 4} fill="var(--tenue)" fontSize={11}>
          {l}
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
      />
    </svg>
  )
  const legenda = [
    o ? { n: t("sites.horizon.legend.shape"), segno: "app-orizzonte__segno-sagoma" } : null,
    minimo !== null
      ? { n: t("sites.horizon.legend.floor", { n: minimo }), segno: "app-orizzonte__segno-minimo" }
      : null,
    o ? { n: t("sites.horizon.legend.over"), segno: "app-orizzonte__segno-sopra" } : null,
  ].filter((v) => v !== null)
  const voci = legenda.map((l) => (
    <span key={l.n} className="al-imp__riga-8">
      <i className={`al-imp__blocco-6 ${l.segno}`} />
      <span>{l.n}</span>
    </span>
  ))
  if (tel) {
    return (
      <Carta
        formato={formato}
        ritardo={60}
        padding="20px 12px"
        gap={12}
        etichetta={t("sites.horizon.card")}
      >
        <span className="al-imp__blocco-27">{t("sites.horizon.card")}</span>
        <div className="al-imp__blocco-28">{disegno}</div>
        <span className="al-imp__blocco-29" aria-live="polite">
          {lettura}
        </span>
        <span className="al-imp__colonna-21">{voci}</span>
        <span className="al-imp__blocco-30">{t("sites.horizon.hint.phone")}</span>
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
      <div className="al-imp__riga-6">
        <span className="al-imp__testo-12">{t("sites.horizon.card")}</span>
        <span className="al-imp__testo-5">{t("sites.horizon.card.sub")}</span>
      </div>
      <div className="al-imp__griglia-5">
        <div className="al-imp__blocco-5">{disegno}</div>
        <div className="al-imp__colonna-4">
          <span className="al-imp__testo-13" aria-live="polite">
            {lettura}
          </span>
          <span className="al-imp__colonna-5">{voci}</span>
          <span className="al-imp__testo-11">{t("sites.horizon.hint")}</span>
        </div>
      </div>
    </Carta>
  )
}
