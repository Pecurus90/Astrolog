import { type GraficiTorre, useGraficiTorre } from "./api/torre"
import { NonDisponibile } from "./componenti/Avviso"
import { lineaSpezzata } from "./componenti/disegno"
import { gradi, oraDelSito, t } from "./i18n"
import { Scritta, VoceDiLegenda } from "./RicercaCurva"
import {
  type QualeGrafico,
  type Serie,
  serieDi,
  vesteDelGrafico,
  voceDellaSerie,
} from "./TorreDati"

// [T] the drawing's box: its words stay near their size in a card half the page or a third
const W = 440
// Its height, the hours under the base line.
const H = 150
// The base line, over the hours.
const BASE = H - 14
// The room of the scale's top word.
const CIMA = 4

// a point's place: x and y arrive from 0 to 1
const px = (x: number) => x * W
// The same from the top.
const py = (y: number) => CIMA + y * (BASE - CIMA)

/** A vertical mark with its word: the flip, now. */
function Segno({
  x,
  tinta,
  tratti,
  y,
  children,
}: {
  x: number
  tinta: string
  tratti?: string
  y: number
  children: string
}) {
  const alMargine = x > W * 0.8
  return (
    <>
      <line
        x1={x}
        x2={x}
        y1={0}
        y2={BASE}
        stroke={tinta}
        strokeWidth={1.5}
        strokeDasharray={tratti}
        vectorEffect="non-scaling-stroke"
      />
      <Scritta x={alMargine ? x - 3 : x + 3} y={y} dove={alMargine ? "end" : "start"} tinta={tinta}>
        {children}
      </Scritta>
    </>
  )
}

/** The line of a chart; the altitude's stretch already shot is drawn over it, darker. */
function Linea({
  serie,
  quale,
  tutti,
}: {
  serie: Serie
  quale: QualeGrafico
  tutti: GraficiTorre
}) {
  const punti = serie.g.points.map((p) => ({ x: px(p.x), v: p.y }))
  const { shot_from: da, shot_to: a } = tutti
  const traccia = (d: string, tinta: string, spessore: number) => (
    <path
      d={d}
      fill="none"
      stroke={tinta}
      strokeWidth={spessore}
      vectorEffect="non-scaling-stroke"
    />
  )
  if (quale === "altitude")
    return (
      <>
        {traccia(lineaSpezzata(punti, py), "var(--tenue)", 1.25)}
        {da !== null &&
          a !== null &&
          traccia(
            lineaSpezzata(
              punti.filter((p) => p.x >= px(da) && p.x <= px(a)),
              py,
            ),
            "var(--testo)",
            2.5,
          )}
      </>
    )
  return (
    <>
      {traccia(lineaSpezzata(punti, py), serie.nome ? serie.tinta : "var(--tenue)", 1)}
      {serie.g.points.map((p, i) =>
        p.y === null ? null : (
          <circle key={i} cx={px(p.x)} cy={py(p.y)} r={1.8} fill={serie.tinta} />
        ),
      )}
    </>
  )
}

/** One chart of a card (board `grafico`): the night's hours, the scale, the line, the marks. */
function Disegno({
  serie,
  quale,
  tutti,
  titolo,
  scritta,
}: {
  serie: readonly Serie[]
  quale: QualeGrafico
  tutti: GraficiTorre
  titolo: string
  scritta: (v: number) => string
}) {
  const altezza = quale === "altitude"
  const scala = serie[0]?.g
  return (
    <svg
      viewBox={`0 0 ${W} ${H}`}
      width="100%"
      role="img"
      aria-label={titolo}
      className="al-torre__grafico"
    >
      <line
        x1={0}
        x2={W}
        y1={BASE}
        y2={BASE}
        stroke="var(--linea)"
        vectorEffect="non-scaling-stroke"
      />
      {tutti.hours.map((h) => (
        <Scritta key={h.at} x={px(h.x)} y={H - 2} dove="middle">
          {oraDelSito(h.at).slice(0, 2)}
        </Scritta>
      ))}
      {altezza && tutti.limit_y !== null && (
        <>
          <line
            x1={0}
            x2={W}
            y1={py(tutti.limit_y)}
            y2={py(tutti.limit_y)}
            stroke="var(--tenue)"
            strokeDasharray="4 4"
            vectorEffect="non-scaling-stroke"
          />
          <Scritta x={W - 2} y={py(tutti.limit_y) - 3} dove="end">
            {t("tower.chart.limit", { gradi: gradi(tutti.limit_deg ?? 0) })}
          </Scritta>
        </>
      )}
      {serie.map((s) => (
        <Linea key={s.nome ?? quale} serie={s} quale={quale} tutti={tutti} />
      ))}
      <Scritta x={2} y={9}>
        {scala && scritta(scala.top)}
      </Scritta>
      <Scritta x={2} y={BASE - 4}>
        {scala && scritta(scala.bottom)}
      </Scritta>
      {altezza && tutti.flip_x !== null && (
        <Segno x={px(tutti.flip_x)} tinta="var(--tenue)" tratti="2 3" y={BASE - 4}>
          {t("tower.chart.flip")}
        </Segno>
      )}
      {tutti.now_x !== null && (
        <Segno x={px(tutti.now_x)} tinta="var(--accento)" y={9}>
          {t("tower.chart.now")}
        </Segno>
      )}
    </svg>
  )
}

/** The chart opened inside a card, under its measures: one at a time. */
export function GraficoDellaScheda({
  setup,
  quale,
  oggetto,
  onChiudi,
}: {
  setup: number
  quale: QualeGrafico
  oggetto: string | null
  onChiudi: () => void
}) {
  const letti = useGraficiTorre(setup)
  const { titolo, scritta } = vesteDelGrafico(quale, oggetto)
  const serie = letti.data ? serieDi(letti.data, quale) : []
  const voci = serie.map((s) => ({ tinta: s.tinta, voce: voceDellaSerie(s, scritta) }))
  return (
    <div className="al-torre__colonna-5 al-interno" role="region" aria-label={titolo}>
      <span className="al-riga al-riga--base al-spazio-3">
        <b className="al-flessibile al-testo al-testo--testo al-testo--forte">{titolo}</b>
        <button
          type="button"
          className="al-bottone al-bottone--tenue al-bottone--icona"
          onClick={onChiudi}
          aria-label={t("tower.chart.close")}
        >
          {"\u00d7"}
        </button>
      </span>
      {letti.isError ? (
        <NonDisponibile
          tipo="blocco"
          formato="desktop"
          titolo={t("tower.chart.failed")}
          riprova={() => void letti.refetch()}
        />
      ) : letti.data && serie.length > 0 ? (
        <Disegno serie={serie} quale={quale} tutti={letti.data} titolo={titolo} scritta={scritta} />
      ) : (
        <span className="al-testo al-testo--piccolo al-testo--tenue" aria-live="polite">
          {letti.isPending ? t("state.loading") : t("tower.chart.nothing")}
        </span>
      )}
      <span className="al-legenda al-legenda--piccola">
        {voci.map(
          ({ tinta, voce }) =>
            voce && (
              <VoceDiLegenda key={tinta} colore={tinta}>
                {voce}
              </VoceDiLegenda>
            ),
        )}
      </span>
    </div>
  )
}
