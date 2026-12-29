import { type CSSProperties, useState } from "react"

import type { Corpo, CorpoDalSito, DatiDelCorpo } from "./api/solare"
import { bandeDi } from "./CieloFasce"
import { Carta } from "./componenti/Carta"
import { lineaSpezzata } from "./componenti/disegno"
import { ESITO, PAROLA, SEGNO } from "./componenti/esito"
import {
  AsseDelGrafico,
  CursoreDelGrafico,
  FondoDelGrafico,
  LineaDelGrafico,
  PuntoDelGrafico,
  SvgDelGrafico,
  passoDaiTasti,
  passoSottoIlDito,
} from "./componenti/Grafico"
import { Icona } from "./componenti/Icona"
import { Pillola } from "./componenti/Pillola"
import {
  type Chiave,
  decimali,
  giornoENumero,
  giornoIso,
  giornoMeseAnno,
  gradi,
  numero,
  oraDelSito,
  t,
} from "./i18n"
import { ZENIT_DEG } from "./disegnoDellaLuna"
import { asseDellaNotte, oreDellAsse } from "./PlannerDati"
import {
  angolo,
  fraseDelMomento,
  nomeDelCorpo,
  quando,
  sottoIlGiorno,
  spostato,
} from "./PlannerSolareDati"
import { GIORNO_MS, ORA_MS } from "./tempo"

// what chose the best moment, when it is not a missing forecast
const FONTE: Partial<Record<CorpoDalSito["seeing_state"], Chiave>> = {
  known: "solar.best.source.known",
  no_key: "solar.best.source.no_key",
}
// [T] PlannerSolare2 `yC`: 0 to 90 degrees on a 200-high box
const Y = (g: number) => 195 - (g / ZENIT_DEG) * 185
// the altitudes written beside the curve
const ASSE = [ZENIT_DEG, ZENIT_DEG / 2, 0]
// under the horizon the curve is not drawn
const SOTTO = (g: number) => g < 0

/** The seeing at the body's altitude, with the Meteo's word and sign. */
function PillolaDelSeeing({
  seeing,
  breve = false,
}: {
  seeing: NonNullable<CorpoDalSito["days"][number]["best"]>["seeing"]
  breve?: boolean
}) {
  if (!seeing) return null
  const e = ESITO[seeing.level]
  const valore = t("solar.unit.arcsec", { n: decimali(seeing.arcsec, 1) })
  return (
    <Pillola
      esito={(["buona", "incerta", "no"] as const)[e]}
      segno={SEGNO[e]}
      dimensione="piccola"
      acapo
      testo={breve ? valore : t("solar.best.seeing", { s: valore, parola: t(PAROLA[e]) })}
    />
  )
}

/** An upright line of the curve: now, or dashed the best moment; nothing outside the chart. */
function Tratto({ x, c }: { x: number | null; c?: string }) {
  if (x === null || x < 0 || x > 1000) return null
  return (
    <line
      x1={x}
      x2={x}
      y1={0}
      y2={200}
      stroke={c ?? "var(--testo)"}
      strokeWidth={c ? 2 : 1.5}
      strokeDasharray={c && "3 3"}
      vectorEffect="non-scaling-stroke"
    />
  )
}

/** What the curve says where one points: hour, altitude, seeing. */
function Nuvoletta({
  corpo,
  p,
  x,
  punta,
}: {
  corpo: Corpo
  p: CorpoDalSito["curve"][number]
  x: number
  punta: boolean
}) {
  return (
    <div
      role="tooltip"
      className="al-riquadro al-riquadro--lista al-nuvoletta-grafico"
      data-lato={x > 60 ? "sinistra" : "destra"}
      style={{ "--nuvoletta-x": `${x}%` } as CSSProperties}
    >
      <b className="al-nuvoletta-grafico-ora">{t("unit.at", { ora: oraDelSito(p.at) })}</b>
      <span>
        {nomeDelCorpo(corpo)} {p.altitude_deg < 0 ? t("solar.under") : gradi(p.altitude_deg)}
      </span>
      {p.seeing_arcsec !== null && (
        <span>
          {t("solar.curve.seeing", {
            s: t("solar.unit.arcsec", { n: decimali(p.seeing_arcsec, 1) }),
          })}
        </span>
      )}
      {punta && <span className="al-testo--tenue">{t("solar.curve.click")}</span>}
    </div>
  )
}

/** The altitude through the night or the day: twilights, the lowest usable, the good stretch
 *  thicker, now, the best moment, the Red Spot's passages; a click takes the hour there. */
function CurvaDelCorpo({
  corpo,
  qui,
  at,
  onOra,
}: {
  corpo: Corpo
  qui: CorpoDalSito
  at: string
  onOra: (at: string) => void
}) {
  const [sopra, setSopra] = useState<number | null>(null)
  const punti = qui.curve
  const { x } = asseDellaNotte(punti, 1000)
  const linea = (utili: boolean) =>
    lineaSpezzata(
      punti.map((p) => ({ x: x(p.at), v: utili && !p.usable ? -1 : p.altitude_deg })),
      Y,
      SOTTO,
    )
  const ora = x(at)
  const vicino = punti.findIndex((p) => x(p.at) >= ora)
  const i = sopra ?? (vicino < 0 ? 0 : vicino)
  const p = punti[i]
  if (!p) return null
  const px = x(p.at) / 10
  const colore = corpo === "sun" ? "var(--sole)" : "var(--accento)"
  const meglio = qui.best && x(qui.best.moment.at)
  return (
    <div className="al-colonna al-spazio-2">
      <div className="al-c-planner-solare__curva">
        <AsseDelGrafico etichette={ASSE.map(gradi)} />
        <div
          role="slider"
          tabIndex={0}
          aria-label={t("solar.curve", { corpo: nomeDelCorpo(corpo) })}
          aria-valuemin={0}
          aria-valuemax={punti.length - 1}
          aria-valuenow={i}
          aria-valuetext={`${oraDelSito(p.at)}, ${gradi(p.altitude_deg)}`}
          className="al-c-planner-solare__curva-area"
          onMouseMove={(e) =>
            setSopra(passoSottoIlDito(e, punti.length, (n) => x(punti[n]?.at ?? "") / 1000))
          }
          onMouseLeave={() => setSopra(null)}
          onClick={() => onOra(p.at)}
          onKeyDown={(e) => {
            if (e.key === "Enter") onOra(p.at)
            const n = passoDaiTasti(e.key, e.shiftKey, i, punti.length)
            if (n === null) return
            e.preventDefault()
            setSopra(n)
          }}
        >
          <SvgDelGrafico>
            <FondoDelGrafico bande={bandeDi(qui.bands, x)} />
            <path
              d={punti
                .map((q, n) => `${n ? "L" : "M"}${x(q.at).toFixed(1)} ${Y(q.floor_deg).toFixed(1)}`)
                .join("")}
              fill="none"
              stroke="var(--testo)"
              strokeOpacity={0.6}
              strokeDasharray="6 4"
              vectorEffect="non-scaling-stroke"
            />
            <LineaDelGrafico d={linea(false)} c={colore} principale={false} />
            <LineaDelGrafico d={linea(true)} c={colore} alone />
            <Tratto x={ora} />
            <Tratto x={meglio} c={colore} />
          </SvgDelGrafico>
          {qui.red_spot.map((s) => (
            <button
              key={s.at}
              type="button"
              className="al-c-planner-solare__macchia al-peso-700 al-tinta--testo"
              aria-label={t("solar.spot.go", { ora: oraDelSito(s.at) })}
              style={
                // [C Sky & Telescope: fifty minutes either side of the meridian]
                {
                  "--macchia-x": `${x(s.at) / 10}%`,
                  "--macchia-l": `${(x(spostato(s.at, (100 / 60) * ORA_MS)) - x(s.at)) / 10}%`,
                } as CSSProperties
              }
              onClick={(e) => {
                e.stopPropagation()
                onOra(s.at)
              }}
            >
              {oraDelSito(s.at)}
            </button>
          ))}
          <CursoreDelGrafico x={px} />
          {p.altitude_deg >= 0 && <PuntoDelGrafico x={px} y={Y(p.altitude_deg) / 2} c={colore} />}
          <Nuvoletta corpo={corpo} p={p} x={px} punta={sopra !== null} />
        </div>
      </div>
      <div className="al-c-planner-solare__ore al-tinta--tenue">
        <div className="al-plan__blocco-14 al-flessibile">
          {oreDellAsse(punti, 3).map((o) => (
            <span
              key={o.x}
              className="al-comune__strato-3"
              style={{ "--piano-l": o.x } as CSSProperties}
            >
              {o.l}
            </span>
          ))}
        </div>
      </div>
    </div>
  )
}

/** The days ahead: each night's best hour, altitude and seeing; a click goes there. */
function Prossime({
  titolo,
  qui,
  at,
  onOra,
}: {
  titolo: string
  qui: CorpoDalSito
  at: string
  onOra: (at: string) => void
}) {
  const giro = (verso: 1 | -1) => (
    <button
      type="button"
      className="al-bottone al-bottone--tenue al-bottone--icona"
      onClick={() => onOra(spostato(at, verso * GIORNO_MS))}
      aria-label={t(verso > 0 ? "solar.day.after" : "solar.day.before")}
    >
      <Icona nome={verso > 0 ? "destra" : "sinistra"} />
    </button>
  )
  return (
    <div className="al-colonna al-spazio-2" role="group" aria-label={titolo}>
      <span className="al-riga al-tra al-spazio-3">
        <span className="al-testo al-testo--nota al-testo--tenue">{titolo}</span>
        <span className="al-riga al-spazio-2">
          {giro(-1)}
          {giro(1)}
        </span>
      </span>
      {qui.days.map((g, i) => (
        <button
          key={g.date}
          type="button"
          className={
            i === 0
              ? "al-tessera al-tessera--piccola al-tessera--riga al-tessera--scelta"
              : "al-tessera al-tessera--piccola al-tessera--riga"
          }
          aria-pressed={i === 0}
          aria-disabled={g.best === null || undefined}
          onClick={() => g.best && onOra(g.best.at)}
        >
          <span className="al-tessera__nome al-testo--di-fila">{giornoENumero(g.date, true)}</span>
          <b className="al-tessera__valore">{g.best ? oraDelSito(g.best.at) : t("ui.word.dash")}</b>
          <span className="al-tessera__sotto">
            {sottoIlGiorno(g, i === 0 && qui.curve.some((p) => p.usable))}
          </span>
          {g.best && <PillolaDelSeeing seeing={g.best.seeing} breve />}
        </button>
      ))}
    </div>
  )
}

/** What chose the best moment. */
const fonteDelMomento = (q: CorpoDalSito): Chiave =>
  q.best?.low ? "solar.best.source.low" : (FONTE[q.seeing_state] ?? "solar.best.source.no_forecast")

/** The best moment of the next day: its hour, its seeing, the stretch around it. */
function Migliore({
  dati,
  qui,
  onOra,
}: {
  dati: DatiDelCorpo
  qui: CorpoDalSito
  onOra: (at: string) => void
}) {
  const { best } = qui
  return (
    <>
      <span className="al-riga al-riga--base al-tra al-spazio-3">
        <b className="al-testo al-testo--testo al-testo--forte">
          {t(best ? "solar.best" : "solar.best.none")}
        </b>
        <span className="al-testo al-testo--nota al-testo--tenue">
          {best && t(fonteDelMomento(qui))}
        </span>
      </span>
      {best && (
        <span className="al-c-planner-solare__riga-40">
          <b className="al-fisso al-testo al-testo--numero-enorme">{oraDelSito(best.moment.at)}</b>
          <button
            type="button"
            className="al-bottone al-bottone--tenue al-c-planner-solare__blocco-22"
            onClick={() => onOra(best.moment.at)}
          >
            {t("solar.best.go")}
          </button>
        </span>
      )}
      {best && (best.low || best.moment.seeing) && (
        <span className="al-riga al-spazio-2">
          {best.low && (
            <Pillola
              esito="incerta"
              dimensione="piccola"
              testo={t("solar.best.low.pill", { min: gradi(dati.min_altitude_deg) })}
            />
          )}
          <PillolaDelSeeing seeing={best.moment.seeing} />
        </span>
      )}
      <span className="al-testo al-testo--piccolo al-testo--tenue">
        {fraseDelMomento(qui, dati, Date.now())}
      </span>
    </>
  )
}

/** The next opposition, or greatest elongation, and what the body is like then. */
function Stagione({ s, onOra }: { s: DatiDelCorpo["season"]; onOra: (at: string) => void }) {
  if (!s) return null
  return (
    <span className="al-c-planner-solare__riga-55 al-separato">
      <span className="al-c-planner-solare__colonna-27">
        <span className="al-testo al-testo--nota al-testo--tenue">
          {t(`solar.season.${s.kind}`)}
        </span>
        <b className="al-testo al-testo--testo al-testo--forte">
          {giornoMeseAnno(giornoIso(s.at))}
        </b>
        <span className="al-testo al-testo--nota al-testo--tenue">
          {s.kind === "opposition"
            ? angolo(s.diameter_arcsec)
            : t(s.elongation_deg > 0 ? "solar.season.evening" : "solar.season.morning", {
                g: gradi(Math.abs(s.elongation_deg)),
                d: angolo(s.diameter_arcsec),
                p: numero(Math.round(s.lit_pct)),
              })}
        </span>
      </span>
      <button
        type="button"
        className="al-bottone al-bottone--tenue al-fisso"
        onClick={() => onOra(s.at)}
      >
        {t("solar.season.go")}
      </button>
    </span>
  )
}

/**
 * **Quando** (tavola v139 PlannerSolare2 45-55): the best moment of the next day and its stretch,
 * the altitude's curve, the hour one looks at, the days ahead, the next opposition or elongation.
 */
export function CartaDelQuando({
  corpo,
  dati,
  qui,
  adesso,
  onOra,
}: {
  corpo: Corpo
  dati: DatiDelCorpo
  qui: CorpoDalSito
  /** The page follows the clock. */
  adesso: boolean
  /** An instant to look at; null: back to the clock. */
  onOra: (at: string | null) => void
}) {
  const at = dati.at ?? ""
  const q = quando(at)
  const passo = (ore: 1 | -1) => (
    <button
      type="button"
      className="al-bottone al-bottone--tenue"
      onClick={() => onOra(spostato(at, ore * ORA_MS))}
      aria-label={t(ore > 0 ? "solar.hour.after" : "solar.hour.before")}
    >
      {t(ore > 0 ? "solar.hour.plus" : "solar.hour.minus")}
    </button>
  )
  return (
    <Carta etichetta={t("solar.when")} padding="s-5" gap="s-4">
      <Migliore dati={dati} qui={qui} onOra={onOra} />
      <CurvaDelCorpo corpo={corpo} qui={qui} at={at} onOra={onOra} />
      <div className="al-c-planner-solare__colonna-24 al-separato">
        <span className="al-c-planner-solare__riga-52">
          <span className="al-c-planner-solare__colonna-25">
            <b className="al-testo al-testo--testo al-testo--forte">{q.giorno}</b>
            <span className="al-testo al-testo--nota al-testo--tenue">
              {adesso ? t("solar.now.at", { ora: q.ora }) : q.ora}
            </span>
            <span className="al-testo al-testo--nota al-testo--tenue">{dati.site}</span>
          </span>
          <span className="al-riga al-riga--estesa al-spazio-2 al-fisso al-a-destra">
            {passo(-1)}
            {passo(1)}
            <button
              type="button"
              className="al-bottone al-bottone--contorno"
              onClick={() => onOra(null)}
            >
              {t("solar.now")}
            </button>
          </span>
        </span>
      </div>
      <Prossime
        titolo={t(corpo === "sun" ? "solar.days.sun" : "ui.nights.next")}
        qui={qui}
        at={at}
        onOra={onOra}
      />
      <Stagione s={dati.season} onOra={onOra} />
    </Carta>
  )
}
