import { Link } from "react-router"

import type { Statistiche } from "./api/statistiche"
import { Avviso } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { lineaSpezzata } from "./componenti/disegno"
import { decimali, maiuscola, mesiIniziali, nomeDelMese, numero, t } from "./i18n"
import type { ConDati } from "./StatisticheAnno"
import { type ContenutoDelRiquadro, periodo, type Scala } from "./StatisticheDati"
import { Colonna, ConRiquadro, Grafico, Testa, VoceDellaLegenda } from "./StatisticheGrafico"

// The site sky, as the backend sends it.
type Cielo = NonNullable<Statistiche["sky"]>
// An axis of sky brightness.
type AsseDelCielo = NonNullable<Cielo["months_axis"]>

// Height of the two small charts, px [D tavola v139, Statistiche:422]
const ALTO_DEL_CIELO = 140

// A sky brightness as the page writes it.
const sqm = (v: number | null): string => (v === null ? t("ui.word.dash") : decimali(v, 2))

/** The site's sky: its median, month by month and hour by hour, and the Bortle it says. */
export function CieloDelSito({ dati }: ConDati) {
  const { sky, bortle } = dati
  if (!sky) return null
  return (
    <Carta colonne={4} ritardo={200} padding="s-6 s-7" gap="s-5" etichetta={t("stats.sky")}>
      <Testa titolo={t("stats.sky")} sotto={t("stats.sky.sub", { quando: periodo(dati).quando })} />
      {sky.months_axis ? (
        <>
          <span className="al-riga al-riga--base al-a-capo al-spazio-3">
            <span className="al-testo al-testo--numero-enorme">{sqm(sky.dark)}</span>
            <span className="al-testo al-testo--piccolo al-testo--tenue">
              {t("stats.sky.unit")}
            </span>
          </span>
          <CieloPerMese sky={sky} asse={sky.months_axis} />
          {sky.hours_axis && <CieloPerOra sky={sky} asse={sky.hours_axis} />}
        </>
      ) : (
        <Avviso
          segno="?"
          titolo={t(dati.measured ? "stats.sky.none" : "stats.unmeasured")}
          testo={t("stats.sky.none.why")}
        />
      )}
      {bortle && <IlBortle b={bortle} />}
    </Carta>
  )
}

// The two lines of the months: with the Moon behind, without it in front
const SERIE = [
  { chiave: "moon", colore: "var(--luna-linea)", tratti: "5 4" },
  { chiave: "dark", colore: "var(--accento)", tratti: undefined },
] as const

// The middle of a month on the axis.
const inMezzo = (mese: number): number => (mese - 0.5) / 12

// The sky month by month.
function CieloPerMese({ sky, asse }: { sky: Cielo; asse: AsseDelCielo }) {
  const detto = (voce: string): ContenutoDelRiquadro | null => {
    const m = sky.months[Number(voce) - 1]
    if (!m) return null
    return {
      titolo: maiuscola(nomeDelMese(m.month)),
      righe: [
        [t("stats.sky.dark"), sqm(m.dark)],
        [t("stats.sky.moon"), sqm(m.moon)],
        [t("stats.nights"), numero(m.nights)],
      ],
    }
  }
  return (
    <>
      <div className="al-stat__riga-21 al-testo al-testo--nota al-testo--tenue">
        <VoceDellaLegenda nome={t("stats.sky.dark")} colore="var(--accento)" />
        <VoceDellaLegenda nome={t("stats.sky.moon")} colore="var(--luna-linea)" tratteggio />
      </div>
      <Grafico
        alto={ALTO_DEL_CIELO}
        asse={asse}
        sotto={mesiIniziali().map((l, i) => ({ x: inMezzo(i + 1), l }))}
        aria={t("stats.sky.months")}
        detto={detto}
      >
        {(s) => (
          <>
            {SERIE.map((serie) => (
              <LineaDelCielo key={serie.chiave} sky={sky} s={s} serie={serie} />
            ))}
            {sky.months
              .filter((m) => m.nights > 0)
              .map((m) => (
                <Colonna
                  key={m.month}
                  s={s}
                  voce={String(m.month)}
                  x={inMezzo(m.month)}
                  larga={1 / 12}
                />
              ))}
          </>
        )}
      </Grafico>
    </>
  )
}

// One of the two lines, with its points; a month without nights breaks it.
function LineaDelCielo({
  sky,
  s,
  serie: { chiave, colore, tratti },
}: {
  sky: Cielo
  s: Scala
  serie: (typeof SERIE)[number]
}) {
  const punti = sky.months.map((m) => ({ x: s.x(inMezzo(m.month)), v: m[chiave] }))
  return (
    <g>
      <path
        className="al-disegna"
        d={lineaSpezzata(punti, s.y)}
        fill="none"
        stroke={colore}
        strokeWidth="1.75"
        strokeDasharray={tratti}
      />
      {punti.map(
        ({ x, v }) => v !== null && <circle key={x} cx={x} cy={s.y(v)} r="3" fill={colore} />,
      )}
    </g>
  )
}

// The moonless sky along the night.
function CieloPerOra({ sky, asse }: { sky: Cielo; asse: AsseDelCielo }) {
  const quante = sky.hours.length
  const ore = sky.hours.map((h, i) => ({
    ...h,
    x: (i + 0.5) / quante,
    l: String(h.hour).padStart(2, "0"),
  }))
  const detto = (voce: string): ContenutoDelRiquadro | null => {
    const h = ore[Number(voce)]
    if (!h) return null
    return {
      titolo: t("stats.sky.hour", { ora: h.l }),
      righe: [
        [t("stats.measure.sqm"), sqm(h.dark)],
        [t("stats.nights"), numero(h.nights)],
      ],
    }
  }
  return (
    <>
      <span className="al-testo al-testo--piccolo al-testo--tenue">{t("stats.sky.hourly")}</span>
      <Grafico
        alto={ALTO_DEL_CIELO}
        asse={asse}
        sotto={ore}
        aria={t("stats.sky.hourly")}
        detto={detto}
      >
        {(s) => (
          <>
            <path
              className="al-disegna al-tratto--accento"
              d={lineaSpezzata(
                ore.map((h) => ({ x: s.x(h.x), v: h.dark })),
                s.y,
              )}
              fill="none"
              strokeWidth="1.75"
            />
            {ore.map((h, i) => (
              <g key={h.hour}>
                <circle className="al-riempi--accento" cx={s.x(h.x)} cy={s.y(h.dark)} r="3" />
                <Colonna s={s} voce={String(i)} x={h.x} larga={1 / quante} />
              </g>
            ))}
          </>
        )}
      </Grafico>
    </>
  )
}

// The rule of the measured Bortle, in the box of the "i".
const comeSiMisura = (): ContenutoDelRiquadro => ({
  titolo: t("stats.sky.how"),
  righe: [
    [t("stats.sky.how.period"), t("stats.sky.how.period.v")],
    [t("stats.sky.how.months"), t("stats.sky.how.months.v")],
    [t("stats.frames"), t("stats.sky.how.frames.v")],
    [t("ui.word.sun"), t("stats.sky.how.sun.v")],
    [t("ui.word.moon"), t("stats.sky.how.moon.v")],
    [t("stats.sky.how.object"), t("stats.sky.how.object.v")],
    [t("stats.sky.how.count"), t("stats.sky.how.count.v")],
  ],
})

// The class the frames say, how it is measured, and the way to use it.
function IlBortle({ b }: { b: NonNullable<Statistiche["bortle"]> }) {
  const detti = {
    notti: t("unit.nights", { n: numero(b.nights) }),
    mesi: t("stats.sky.months.n", { n: numero(b.months) }),
  }
  return (
    <div className="al-stat__colonna-8 al-separato">
      <ConRiquadro classe="al-stat__riga-22" detto={comeSiMisura}>
        {() => (
          <>
            <b className="al-testo al-testo--testo al-testo--forte">
              {b.bortle === null
                ? t("sites.months.few", detti)
                : t("stats.sky.bortle", { ...detti, n: b.bortle })}
            </b>
            <button
              type="button"
              className="al-bottone al-bottone--tenue al-bottone--icona"
              aria-label={t("stats.sky.how.open")}
              data-voce="bortle"
            >
              {"i"}
            </button>
          </>
        )}
      </ConRiquadro>
      {b.propose && (
        <Link className="al-testo al-testo--piccolo al-testo--forte" to="/impostazioni/siti">
          {`? ${t("stats.sky.propose", { n: String(b.bortle) })} ↗` /* glifo-ok: board arrow */}
        </Link>
      )}
    </div>
  )
}
