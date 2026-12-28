import { type CSSProperties, useEffect, useRef } from "react"

import type { Statistiche } from "./api/statistiche"
import { useLarghezza } from "./colonna"
import { colonna } from "./componenti/CalendarioNotti"
import { Carta } from "./componenti/Carta"
import { giornoDellaSettimana, mesiBrevi, numero, t } from "./i18n"
import type { ConDati } from "./StatisticheAnno"
import {
  dettoDellaNotte,
  latoDelQuadretto,
  ORE_DEL_CALENDARIO,
  settimanaDelMese,
} from "./StatisticheDati"
import { ConRiquadro, Tendina, Testa, vociDi } from "./StatisticheGrafico"

/** The calendar of a year: a square per night, darker with more hours, ringed when it was good
 *  and you did not go out. `su`: another year, asked where every year shows. */
export function CalendarioDellAnno({ dati, su }: ConDati & { su: (anno: string) => void }) {
  const [larga, misura] = useLarghezza()
  const c = dati.calendar
  if (!c) return null
  const uscite = t("stats.calendar.out", { n: numero(c.nights) })
  const perse = t("stats.calendar.missed", { n: numero(c.missed) })
  const sotto = `${c.year} · ${uscite} · ${perse}` // glifo-ok: board separator
  const perData = new Map(c.days.map((g) => [g.date, g]))
  return (
    <Carta colonne={12} ritardo={80} padding="s-6 s-7" gap="s-5" etichetta={t("nights.calendar")}>
      <div className="al-riga al-a-capo al-tra al-spazio-4">
        <Testa titolo={t("nights.calendar")} sotto={sotto} />
        {dati.chosen?.year === null && (
          <Tendina
            etichetta={t("stats.calendar.year")}
            valore={String(c.year)}
            voci={vociDi(dati.choices.years)}
            su={su}
          />
        )}
      </div>
      <div ref={misura}>
        <ConRiquadro
          classe="al-arch__foto-cella"
          colonna={7}
          detto={(v) => {
            const notte = perData.get(v)
            return notte ? dettoDellaNotte(notte) : null
          }}
        >
          {(accesa) => (
            <Quadretti
              c={c}
              larga={larga}
              accesa={accesa}
              aria={`${t("nights.calendar")}, ${c.year}: ${uscite}, ${perse}`}
            />
          )}
        </ConRiquadro>
      </div>
      <div className="al-stat__riga-10 al-testo al-testo--nota al-testo--tenue">
        <span>{t("stats.calendar.aerosol")}</span>
        <LegendaDelCalendario />
      </div>
    </Carta>
  )
}

// The four steps of the hours, and the ring of a good night gone by.
function LegendaDelCalendario() {
  return (
    <span className="al-stat__riga-11">
      <span className="al-riga al-spazio-2">
        {t("stats.low.hours")}
        {ORE_DEL_CALENDARIO.map((colore) => (
          <i
            key={colore}
            className="al-stat__blocco-9 al-angolo-1 al-sfondo"
            style={{ "--sfondo": colore } as CSSProperties}
          />
        ))}
        {t("stats.high.hours")}
      </span>
      <span className="al-riga al-spazio-2">
        <i className="al-stat__riquadro-1 al-fondo--carta-2 al-angolo-1" />
        {t("stats.calendar.lost")}
      </span>
    </span>
  )
}

// The board's word for each kind of night, what the sheet dresses
const TIPO = {
  out: "uscita",
  missed: "persa",
  other_setup: "vuota",
  elsewhere: "vuota",
  quiet: "vuota",
  future: "futuro",
} as const

// A year of nights, as the backend sends it.
type Calendario = NonNullable<Statistiche["calendar"]>

// The weeks in columns from Monday; a calendar longer than its card opens on its end.
function Quadretti({
  c,
  larga,
  accesa,
  aria,
}: {
  c: Calendario
  larga: number | undefined
  accesa: string | null
  aria: string
}) {
  const scorre = useRef<HTMLDivElement>(null)
  const pronta = larga !== undefined
  useEffect(() => {
    if (scorre.current && pronta) scorre.current.scrollLeft = scorre.current.scrollWidth
  }, [pronta])
  const vuoti = colonna(c.year, 0, 1)
  const settimane = Math.ceil((vuoti + c.days.length) / 7)
  const lato = `${latoDelQuadretto(larga ?? 0, settimane)}px`
  return (
    <div className="al-stat__blocco-6" ref={scorre}>
      <div className="al-stat__griglia-1">
        <span />
        <div
          className="al-stat__centro-4 al-testo al-testo--nota al-testo--tenue al-stat__blocco-1"
          aria-hidden="true"
          style={
            { "--stat-grid-template-columns": `repeat(${settimane},${lato})` } as CSSProperties
          }
        >
          {mesiBrevi().map((m, i) => (
            <span
              key={m}
              className="al-stat__blocco-7 al-stat__blocco-5"
              style={
                {
                  "--stat-grid-column": `${settimanaDelMese(c.year, i + 1)} / span 4`,
                } as CSSProperties
              }
            >
              {m}
            </span>
          ))}
        </div>
        <GiorniAccanto lato={lato} />
        <div
          className="al-stat__centro-6 al-stat__blocco-16"
          role="group"
          tabIndex={0}
          aria-label={aria}
          style={
            {
              "--stat-grid-template-rows": `repeat(7,${lato})`,
              "--stat-grid-auto-columns": lato,
            } as CSSProperties
          }
        >
          {Array.from({ length: vuoti }, (_, i) => (
            <span key={i} />
          ))}
          {c.days.map((g) => (
            <Quadretto key={g.date} g={g} accesa={accesa === g.date} />
          ))}
        </div>
      </div>
    </div>
  )
}

// A night; the ones to come say nothing.
function Quadretto({ g, accesa }: { g: Calendario["days"][number]; accesa: boolean }) {
  const parla = g.kind !== "future"
  return (
    <span
      className="al-stat__blocco-8 al-angolo-1"
      data-tipo={TIPO[g.kind]}
      data-voce={parla ? g.date : undefined}
      data-rov={parla ? "1" : undefined}
      data-su={accesa ? "true" : undefined}
      style={{ "--stat-background": ORE_DEL_CALENDARIO[g.step ?? 0] } as CSSProperties}
    />
  )
}

// Monday, Wednesday, Friday and Sunday beside the squares.
function GiorniAccanto({ lato }: { lato: string }) {
  return (
    <div
      className="al-stat__centro-5 al-testo al-testo--nota al-testo--tenue al-testo--compatto al-stat__blocco-10"
      aria-hidden="true"
      style={{ "--stat-grid-template-rows": `repeat(7,${lato})` } as CSSProperties}
    >
      {/* 1 January 2024 was a Monday */}
      {[1, 2, 3, 4, 5, 6, 7].map((g) => (
        <span key={g} className="al-riga">
          {g % 2 ? giornoDellaSettimana(`2024-01-0${g}`, true) : ""}
        </span>
      ))}
    </div>
  )
}
