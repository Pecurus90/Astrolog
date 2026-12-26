import type { CSSProperties, ReactNode } from "react"

import type { Attivita, Calendario, Pagine, Precisione, Protagonista } from "./api/registro"
import { mesiIniziali, notte, numero, t } from "./i18n"
import { Bersaglio } from "./RicercaBersaglio"
import { DisegnoDellaCurva } from "./RicercaCurva"
import { secondi } from "./RicercaOggettiDati"
import { DisegnoDellOrbita } from "./RicercaOrbita"
import { Classifica } from "./RicercaPosto"
import { nomeDellaBarra, numeriDellaCopertina, storiaDi } from "./RicercaReportDati"
import { Barra, BarrePerTipo, cosaDice, nomeDellaFascia } from "./RicercaStatistiche"

/** The four numbers of the cover. */
export function Numeri({ r }: { r: Parameters<typeof numeriDellaCopertina>[0] }) {
  return (
    <div className="al-ric__numeri">
      {numeriDellaCopertina(r).map(({ k, n, l }) => (
        <span key={k} className="al-colonna al-spazio-1">
          <b className="al-testo al-testo--numero-enorme al-colore">{numero(n)}</b>
          <span className="al-testo al-testo--testo al-testo--tenue">{l}</span>
        </span>
      ))}
    </div>
  )
}

// A drawing with its small title over it.
function Riquadro({ titolo, children }: { titolo: string; children: ReactNode }) {
  return (
    <div className="al-colonna al-spazio-2 al-ric__intero">
      <h4 className="al-ric__blocco-t al-testo al-testo--nota al-testo--forte al-testo--tenue">
        {titolo}
      </h4>
      {children}
    </div>
  )
}

/** When it was worked: a bar a month beside the year before, the calendar of the nights, the kinds. */
export function Lavoro({ a }: { a: Attivita }) {
  const prima = a.bars.some((b) => b.before > 0)
  return (
    <>
      <Riquadro titolo={t("research.report.bars")}>
        <Barre a={a} />
        {prima && (
          <span className="al-testo al-testo--nota al-testo--tenue">
            {t("research.report.bars.before")}
          </span>
        )}
      </Riquadro>
      {a.calendars.map((c) => (
        <Riquadro key={c.year} titolo={t("research.report.calendar", { anno: String(c.year) })}>
          <Notti c={c} />
        </Riquadro>
      ))}
      <Riquadro titolo={t("research.stats.byKind")}>
        <BarrePerTipo tipi={a.kinds} />
      </Riquadro>
    </>
  )
}

// The bars' width, height and foot, in the drawing's own units.
const [BW, BH, PIEDE] = [620, 170, 20]

// Up to how many bars each has its number: with more they would touch, and only the highest has it.
const NUMERATE = 31

// A bar a night, a month or a year; the dashed one is the same nights a year before.
function Barre({ a }: { a: Attivita }) {
  const conNumero = (b: Attivita["bars"][number]) =>
    b.count > 0 && (a.bars.length <= NUMERATE || b.share === 1)
  const alta = (parte: number) => parte * (BH - PIEDE - 18)
  return (
    <svg
      viewBox={`0 0 ${BW} ${BH}`}
      width="100%"
      role="img"
      aria-label={t("research.report.bars.aria", { n: numero(a.bars.length) })}
    >
      {a.bars.map((b, i) => {
        // a night at the edge has its name begin or end there: in the middle it would be cut
        const nome =
          b.day !== null && i === 0
            ? ({ x: 0, textAnchor: "start" } as const)
            : b.day !== null && i === a.bars.length - 1
              ? ({ x: BW, textAnchor: "end" } as const)
              : ({ x: (b.x + b.width / 2) * BW } as const)
        const passo = b.width * BW
        const x = b.x * BW + passo * 0.15
        const y = (parte: number) => BH - PIEDE - alta(parte)
        return (
          <g key={`${b.year}.${b.month}.${b.day}`}>
            <rect
              x={x}
              y={y(b.share)}
              width={passo * 0.7}
              height={alta(b.share)}
              rx={3}
              fill="var(--accento)"
            />
            {b.before > 0 && (
              <rect
                x={x}
                y={y(b.share_before)}
                width={passo * 0.7}
                height={alta(b.share_before)}
                rx={3}
                fill="none"
                stroke="var(--tenue)"
                strokeDasharray="3 3"
              />
            )}
            <g className="al-testo al-testo--nota" textAnchor="middle">
              {conNumero(b) && (
                <text x={x + passo * 0.35} y={y(b.top) - 5} fill="var(--testo)">
                  {numero(b.count)}
                </text>
              )}
              <text {...nome} y={BH - 5} fill="var(--tenue)">
                {nomeDellaBarra(b)}
              </text>
            </g>
          </g>
        )
      })}
    </svg>
  )
}

// The side of a night on the calendar with its margin, and the months' row over them.
const [CASA, CIMA] = [11.5, 16]
// How strong each level's ink is; the first is paper.
const FORZA = [0, 0.3, 0.5, 0.75, 1]

// The nights of a year, a column a week: the darker, the more was measured.
function Notti({ c }: { c: Calendario }) {
  const nomi = mesiIniziali()
  const primi = c.nights.filter((n) => n.night.endsWith("-01"))
  return (
    <svg
      viewBox={`0 0 ${54 * CASA} ${CIMA + 7 * CASA}`}
      width="100%"
      role="img"
      aria-label={t("research.report.calendar.aria", {
        anno: String(c.year),
        n: numero(c.nights.filter((n) => n.count > 0).length),
      })}
    >
      <g className="al-testo al-testo--nota" fill="var(--tenue)">
        {primi.map((n) => (
          <text key={n.night} x={n.column * CASA} y={11}>
            {nomi[Number(n.night.slice(5, 7)) - 1]}
          </text>
        ))}
      </g>
      {c.nights.map((n) => (
        <rect
          key={n.night}
          x={n.column * CASA}
          y={CIMA + n.row * CASA}
          width={CASA - 2}
          height={CASA - 2}
          rx={2}
          fill={n.level > 0 ? "var(--accento)" : "var(--linea)"}
          opacity={n.level > 0 ? FORZA[n.level] : 0.5}
        />
      ))}
    </svg>
  )
}

/** An object worth a page: its drawing, and its story in words. */
export function Primo({ p, colore }: { p: Protagonista; colore: string }) {
  const curva = p.curves[0]
  return (
    <div className="al-ric__primo al-ric__intero">
      {p.orbit?.view ? (
        <DisegnoDellOrbita o={p.orbit} nome={p.name} />
      ) : (
        curva && <DisegnoDellaCurva curva={curva} />
      )}
      <div className="al-colonna al-spazio-3">
        <h4
          className="al-testo al-testo--medio al-testo--forte al-colore"
          style={{ "--colore": colore } as CSSProperties}
        >
          {p.name}
        </h4>
        {storiaDi(p).map((riga) => (
          <span key={riga} className="al-testo al-testo--testo">
            {riga}
          </span>
        ))}
      </div>
    </div>
  )
}

/** How sure the places are: the target, and by magnitude and altitude. */
export function QuantoPrecisi({ p }: { p: Precisione }) {
  return (
    <div className="al-ric__primo al-ric__intero">
      <Bersaglio punti={p.dots} lato={p.shown_arcsec} />
      <div className="al-colonna al-spazio-4">
        {p.summary && (
          <span className="al-testo al-testo--medio">
            {t("research.report.precision", {
              scarto: secondi(p.summary.rms),
              n: numero(p.summary.count),
            })}
          </span>
        )}
        {p.bands.map((d) => (
          <Riquadro key={d.factor} titolo={t(`research.stats.factor.${d.factor}`)}>
            {d.bands.map((b) => (
              <Barra
                key={`${b.low}`}
                nome={nomeDellaFascia(d, b)}
                valore={secondi(b.rms)}
                parte={b.share}
              />
            ))}
            <span className="al-testo al-testo--piccolo">{cosaDice(d)}</span>
          </Riquadro>
        ))}
      </div>
    </div>
  )
}

/** Where the stations stand in the country and in the world. */
export function Posto({ p }: { p: Pagine["standing"] }) {
  const parti = [
    { k: "research.report.country", righe: p.country },
    { k: "research.report.world", righe: p.world },
  ] as const
  return (
    <>
      <div className="al-ric__affiancati">
        {parti.map(
          ({ k, righe }) =>
            righe.length > 0 && (
              <Riquadro key={k} titolo={t(k)}>
                <Classifica righe={righe} />
              </Riquadro>
            ),
        )}
      </div>
      {p.updated_at && (
        <span className="al-testo al-testo--nota al-testo--tenue">
          {t("research.report.standing.source", {
            anno: String(p.year),
            giorno: notte(p.updated_at.slice(0, 10)),
          })}
        </span>
      )}
    </>
  )
}
