/**
 * *Tilt e curvatura di campo* (tavola v139, `componenti/MisureFrame.dc.html` 98-115): il
 * sensore con le HFD mediane dei quattro angoli e del centro, grande per la scelta e piccolo per
 * filtro. Mediane, tilt, curvatura e giudizio dall'API; qui il disegno.
 */
import type { CSSProperties } from "react"

import { Carta } from "./componenti/Carta"
import { PallinoDelFiltro } from "./componenti/PallinoDelFiltro"
import { Pillola } from "./componenti/Pillola"
import type { Formato } from "./componenti/Tema"
import { nomeDelFiltro } from "./FiltriUsati"
import { numero, t } from "./i18n"
import {
  type Insieme,
  type Misure,
  type Scelta,
  curvatura,
  filtriDi,
  giudizio,
  insieme,
  nomeDi,
  scritto,
  statistica,
} from "./MisureDati"

// Angoli ai pixel (1,1) (W,1) (W,H) (1,H), come li scrive la pipeline; il sensore si disegna
// con la riga 1 in basso, come lo standard FITS. Posti sulla tavola 300 x 200 (336).
const ANGOLI = [
  { chiave: "hfd_corner_1_px", x: 70, y: 143, sopra: false },
  { chiave: "hfd_corner_2_px", x: 230, y: 143, sopra: false },
  { chiave: "hfd_corner_3_px", x: 230, y: 50, sopra: true },
  { chiave: "hfd_corner_4_px", x: 70, y: 50, sopra: true },
] as const

// One HFD circle on the sensor drawing: a corner or the centre, sized by its HFD, with its label.
interface Cerchio {
  x: number
  y: number
  r: number
  max: boolean
  lx: string
  ly: string
  l: string
}

// The sensor drawing of a set: five circles, tilt and curvature written, verdict, spoken label.
interface Sensore {
  punti: Cerchio[]
  tilt: string
  curvatura: string
  giudizio: string | null
  label: string
}

/** Il disegno del sensore di un insieme; null se le mediane degli angoli non ci sono. */
function sensore(set: Insieme | undefined, W: number, H: number, grande: boolean): Sensore | null {
  const centro = statistica(set, "hfd_centre_px")?.median
  const angoli = ANGOLI.map((a) => statistica(set, a.chiave)?.median)
  if (centro == null || angoli.some((v) => v == null)) return null
  const v = angoli as number[]
  const max = Math.max(...v)
  const sx = W / 300
  const sy = H / 200
  // il raggio cresce con la HFD sopra quella del centro (tavola 336): disegno, non giudizio
  const raggio = (x: number) =>
    Math.max(2, grande ? 9 + (x / centro - 1) * 70 : 4 + (x / centro - 1) * 34)
  const punto = (x: number, y: number, hfd: number, sopra: boolean, inMax: boolean): Cerchio => {
    const r = raggio(hfd)
    return {
      x: x * sx,
      y: y * sy,
      r,
      max: inMax,
      lx: `${((x / 300) * 100).toFixed(1)}%`,
      ly: `${(((y + (sopra ? r + 12 : -r - 11)) / 200) * 100).toFixed(1)}%`,
      l: scritto("hfd_px", hfd),
    }
  }
  const punti = ANGOLI.map((a, j) => punto(a.x, a.y, v[j] ?? 0, a.sopra, v[j] === max))
  punti.push(punto(150, 96, centro, true, false))
  const tilt = statistica(set, "hfd_tilt_pct")
  const curva = curvatura(set, "median")
  return {
    punti,
    tilt: scritto("hfd_tilt_pct", tilt?.median),
    curvatura: curva,
    giudizio: tilt?.verdict ?? null,
    label: t("sensor.label", {
      a: v.map((x) => scritto("hfd_px", x)).join(" / "),
      c: scritto("hfd_px", centro),
      t: scritto("hfd_tilt_pct", tilt?.median),
      k: curva,
    }),
  }
}

// sensor outline with HFD circles at centre and corners, labelled when drawn large
function Disegno({ s, W, H, grande }: { s: Sensore; W: number; H: number; grande: boolean }) {
  const cerchi = s.punti.map((c, i) => (
    <circle
      key={i}
      className={
        c.max
          ? "al-c-misure-frame__cerchio al-tratto--testo al-c-misure-frame__cerchio--max al-tratto--accento"
          : "al-c-misure-frame__cerchio al-tratto--testo"
      }
      cx={c.x.toFixed(1)}
      cy={c.y.toFixed(1)}
      r={c.r.toFixed(1)}
      fill="none"
    />
  ))
  if (!grande)
    return (
      <svg
        className="al-comune__grafico-3"
        viewBox={`0 0 ${W} ${H}`}
        width="100%"
        aria-hidden="true"
      >
        <rect
          className="al-comune__tratto-5"
          x="6"
          y="5"
          width="138"
          height="90"
          rx="4"
          strokeWidth="1"
        />
        {cerchi}
      </svg>
    )
  return (
    <div className="al-c-misure-frame__blocco-11">
      <svg
        className="al-comune__grafico-3"
        viewBox={`0 0 ${W} ${H}`}
        width="100%"
        role="img"
        aria-label={s.label}
      >
        <rect
          className="al-comune__tratto-5"
          x="20"
          y="10"
          width="260"
          height="173"
          rx="6"
          strokeWidth="1.5"
        />
        {cerchi}
      </svg>
      {s.punti.map((c, i) => (
        <span
          key={i}
          className={
            c.max
              ? "al-c-misure-frame__strato-4 al-peso-500 al-c-misure-frame__strato-4--max al-testo al-testo--forte al-c-misure-frame__blocco-17"
              : "al-c-misure-frame__strato-4 al-peso-500 al-c-misure-frame__blocco-17"
          }
          aria-hidden="true"
          style={{ "--misure-frame-left": c.lx, "--misure-frame-top": c.ly } as CSSProperties}
        >
          {c.l}
        </span>
      ))}
    </div>
  )
}

// the tilt verdict's pill on its own line, or the empty line
function Giudizio({ g }: { g: string | null }) {
  const p = giudizio("tilt", g)
  return (
    <span className="al-riga al-riga--estesa">
      {p && <Pillola esito={p.esito} testo={p.testo} dimensione="micro" fondo="carta" />}
    </span>
  )
}

/** Tilt e curvatura di campo: il sensore della scelta, grande, e uno piccolo per filtro. */
export function TiltCurvatura({
  misure,
  scelta,
  formato,
}: {
  misure: Misure
  scelta: Scelta
  formato: Formato
}) {
  const set = insieme(misure, scelta.gruppo, scelta.filtro)
  const grande = sensore(set, 300, 200, true)
  const misurati = statistica(set, "hfd_px")?.measured ?? 0
  const piccoli = filtriDi(misure, scelta.gruppo)
    .map((f) => ({ f, s: sensore(insieme(misure, scelta.gruppo, f.name), 150, 100, false) }))
    .filter((x) => x.s !== null)
  return (
    <Carta
      etichetta={t("sensor.title")}
      padding={formato === "telefono" ? 0 : "s-6 s-7"}
      gap="s-4"
      formato={formato}
    >
      <h2 className="al-testo al-testo--titolo al-testo--forte">{t("sensor.title")}</h2>
      <div className="al-c-misure-frame__centro-4">
        {grande ? (
          <div className="al-tessera al-tessera--fissa al-c-misure-frame__colonna-16">
            <span className="al-testo al-testo--piccolo al-testo--tenue">
              {`${scelta.filtro ? nomeDelFiltro(scelta.filtro) : t("ui.word.allFilters")} \u00B7 ${t("measures.of", { m: numero(misurati), n: numero(set?.frames ?? 0) })}`}
            </span>
            <Disegno s={grande} W={300} H={200} grande />
            <div className="al-comune__griglia-1">
              <div className="al-colonna al-spazio-1">
                <span className="al-testo al-testo--piccolo al-testo--tenue">{nomeDi("tilt")}</span>
                <span className="al-testo al-testo--titolo-grande">{grande.tilt}</span>
                <Giudizio g={grande.giudizio} />
              </div>
              <div className="al-colonna al-spazio-1">
                <span className="al-testo al-testo--piccolo al-testo--tenue">
                  {nomeDi("curvature")}
                </span>
                <span className="al-testo al-testo--titolo-grande">{grande.curvatura}</span>
              </div>
            </div>
          </div>
        ) : (
          <span className="al-testo al-testo--piccolo al-testo--tenue">{t("measures.none")}</span>
        )}
        <div className="al-comune__colonna-10">
          <span className="al-testo al-testo--piccolo al-testo--tenue">{t("perfilter.title")}</span>
          <div className="al-comune__centro-2 al-c-misure-frame__centro-1--filtri">
            {piccoli.map(({ f, s }) =>
              s ? (
                <div
                  key={f.name}
                  className="al-tessera al-tessera--fissa al-c-misure-frame__colonna-19"
                >
                  <span className="al-riga al-spazio-3 al-testo al-testo--piccolo al-testo--forte">
                    <PallinoDelFiltro passband={f.passband} />
                    {nomeDelFiltro(f.name)}
                  </span>
                  <Disegno s={s} W={150} H={100} grande={false} />
                  <span className="al-testo al-testo--piccolo">
                    {`${nomeDi("tilt")} ${s.tilt} \u00B7 ${nomeDi("curvature")} ${s.curvatura}`}
                  </span>
                  <Giudizio g={s.giudizio} />
                </div>
              ) : null,
            )}
          </div>
        </div>
      </div>
    </Carta>
  )
}
