import type { Statistiche } from "./api/statistiche"
import { Carta } from "./componenti/Carta"
import { giornoDelMese, maiuscola, meseEAnno, numero, oreEMinuti, t } from "./i18n"
import {
  barra,
  type ContenutoDelRiquadro,
  type Differenza,
  inOre,
  mesiDellAsse,
  nomeDellaNotte,
  noteDellAnno,
  type NumeroDellAnno,
  numeriDellAnno,
  oreIntere,
  periodo,
  postiDelTempo,
  type RigaDelRiquadro,
  type Scala,
  scalini,
  type SetupPerId,
} from "./StatisticheDati"
import {
  Grafico,
  NessunaRipresa,
  Note,
  type Scritta,
  Testa,
  VoceDellaLegenda,
} from "./StatisticheGrafico"

/** The page's cards take what the backend sent and draw it. */
export interface ConDati {
  dati: Statistiche
}

/** The year at a glance: the good nights used, and four numbers beside the compared year's. */
export function LAnnoInUnColpo({ dati }: ConDati) {
  const vista = dati.glance
  if (!vista) return null
  const { quando, accanto } = periodo(dati)
  return (
    <Carta
      tono="protagonista"
      colonne={12}
      ritardo={40}
      padding="s-6 s-7"
      gap="s-5"
      etichetta={t("stats.glance")}
    >
      <div className="al-stat__centro-2">
        <div className="al-colonna al-spazio-3 al-riducibile">
          <h2 className="al-testo al-testo--normale al-comune__testo-47">
            {t("stats.glance.used", { quando })}
          </h2>
          <LeNottiBuone vista={vista} accanto={accanto} />
        </div>
        <div className="al-comune__centro-3 al-stat__celle">
          {numeriDellAnno(vista, accanto).map((n) => (
            <Numero key={n.nome} n={n} />
          ))}
        </div>
      </div>
      <Note
        classe="al-stat__colonna-5 al-tinta--prot-tenue al-separato"
        note={noteDellAnno(vista)}
      />
    </Carta>
  )
}

// How many of the good nights you used; while no weather has come, that it is coming.
function LeNottiBuone({
  vista: { now, before },
  accanto,
}: {
  vista: NonNullable<Statistiche["glance"]>
  accanto: string
}) {
  if (now.waiting > 0 && now.seen === 0)
    return (
      <span className="al-testo al-testo--compatto al-testo--numero">
        {maiuscola(t("stats.empty.waiting"))}
      </span>
    )
  return (
    <>
      <span className="al-comune__riga-69">
        <span className="al-testo al-testo--leggero al-testo--compatto al-testo--numero-enorme">
          {numero(now.used)}
        </span>
        <span className="al-testo al-testo--leggero al-testo--di-fila al-testo--numero">
          {t("stats.glance.of", { n: numero(now.good) })}
        </span>
      </span>
      {before && (
        <span className="al-testo al-testo--testo">
          {t("stats.glance.before", {
            quando: accanto,
            sfruttate: numero(before.used),
            buone: numero(before.good),
          })}
        </span>
      )}
    </>
  )
}

// One of the four numbers, with how much more than the compared year.
function Numero({ n }: { n: NumeroDellAnno }) {
  return (
    <span className="al-stat__colonna-4 al-interno">
      <span className="al-comune__testo-30">{n.nome}</span>
      <b className="al-testo al-testo--forte al-testo--di-fila al-testo--titolo-grande">
        {n.valore}
      </b>
      {n.delta && <Quanto d={n.delta} />}
    </span>
  )
}

// The trend's little line [D tavola v139, Statistiche:306]
const FRECCIA = {
  su: "M1 10L5 6L8 8L14 2M10 2H14V6",
  giu: "M1 2L5 6L8 4L14 10M10 10H14V6",
  pari: "M1 6H14",
}

// The difference: the sign and the arrow say what the colour says.
function Quanto({ d }: { d: Differenza }) {
  return (
    <span className="al-stat__riga-6 al-testo al-testo--nota">
      <b className="al-stat__riga-7 al-testo al-testo--forte al-testo--tenue" data-delta={d.verso}>
        <svg
          className="al-stat__grafico-1"
          width="16"
          height="12"
          viewBox="0 0 16 12"
          aria-hidden="true"
        >
          <path
            d={FRECCIA[d.verso]}
            fill="none"
            stroke="currentColor"
            strokeWidth="1.75"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
        {d.detto}
      </b>
      <span className="al-comune__testo-41">{d.prima}</span>
    </span>
  )
}

// The hours along the period, as the backend sends them.
type DatiDeiVolumi = NonNullable<Statistiche["volumes"]>
// An axis of hours.
type AsseDelleOre = NonNullable<DatiDeiVolumi["axis"]>
// Height of the two charts, px [D tavola v139, Statistiche:339]
const ALTO_DEI_VOLUMI = 180

/** The hours night by night, and added up beside the compared year. */
export function Volumi({ dati, setup }: ConDati & { setup: SetupPerId }) {
  const { volumes: v, glance } = dati
  if (!v?.running_axis || !glance) return null
  return (
    <Carta colonne={12} ritardo={120} padding="s-6 s-7" gap="s-5" etichetta={t("stats.volumes")}>
      <Testa
        titolo={t(v.monthly ? "stats.volumes.all" : "stats.volumes")}
        sotto={t("stats.volumes.sub", {
          ore: oreIntere(glance.now.integration_s),
          notti: t("unit.nights", { n: numero(glance.now.nights) }),
        })}
      />
      <div className="al-stat__centro-7">
        {v.axis ? (
          <OrePerNotte dati={dati} v={v} asse={v.axis} setup={setup} />
        ) : (
          <NessunaRipresa />
        )}
        <OreSommate dati={dati} v={v} asse={v.running_axis} />
      </div>
    </Carta>
  )
}

// A bar per night, or per month when every year shows; a new setup marked on its first night.
function OrePerNotte({
  dati,
  v,
  asse,
  setup,
}: ConDati & { v: DatiDeiVolumi; asse: AsseDelleOre; setup: SetupPerId }) {
  const titolo = t(v.monthly ? "stats.sub.hours" : "stats.volumes.nightly")
  // [D tavola v139, Statistiche:343] ten px under the pointer; a month's strip ends at the next
  const [quante, dito] = v.monthly
    ? [mesiDellAsse(dati.choices.years, dati.choices.today), 0]
    : [366, 10]
  const detto = (voce: string): ContenutoDelRiquadro | null => {
    const b = v.bars.find((x) => x.at === voce)
    if (!b) return null
    const righe: RigaDelRiquadro[] = [[t("stats.hours"), oreEMinuti(b.integration_s)]]
    if (v.monthly) return { titolo: maiuscola(meseEAnno(b.at)), righe }
    if (dati.choices.rigs.length > 1)
      righe.push([t("ui.word.rig"), b.rigs.map((r) => setup(r).nome).join(", ")])
    return { titolo: nomeDellaNotte(b.at), righe }
  }
  const setupNuovi = (s: Scala): Scritta[] =>
    v.new_rigs.map((n, i) => {
      const [x, aSinistra] = [s.x(n.x), n.x > 0.5]
      return {
        x: aSinistra ? x - 5 : x + 5,
        y: s.cima + i * 14,
        l: setup(n.rig).nome,
        tf: aSinistra ? "-100%,0" : "0,0",
        forte: true,
      }
    })
  return (
    <div className="al-colonna al-spazio-3 al-riducibile">
      <span className="al-testo al-testo--piccolo al-testo--tenue">{titolo}</span>
      <Grafico
        alto={ALTO_DEI_VOLUMI}
        asse={asse}
        unita=" h"
        sotto={postiDelTempo(dati)}
        aria={`${titolo}, ${periodo(dati).scritto}`}
        scritte={setupNuovi}
        detto={detto}
      >
        {(s) => (
          <>
            {v.new_rigs.map((n) => (
              <line
                key={n.rig}
                className="al-comune__tratto-3"
                x1={s.x(n.x)}
                x2={s.x(n.x)}
                y1={s.cima}
                y2={s.base}
                strokeDasharray="2 3"
              />
            ))}
            {v.bars.map((b) => {
              const { disegno, sotto, cima } = barra(s, b.x, b.integration_s, quante, dito)
              return (
                <g key={b.at}>
                  <rect
                    className="al-stat__tratto-3 al-cresce al-riempi--accento"
                    rx="1"
                    {...disegno}
                  />
                  <rect data-voce={b.at} data-cima={cima} fill="transparent" {...sotto} />
                </g>
              )
            })}
          </>
        )}
      </Grafico>
    </div>
  )
}

// The hours added up, and where the compared year was on the same day.
function OreSommate({ dati, v, asse }: ConDati & { v: DatiDeiVolumi; asse: AsseDelleOre }) {
  const { scritto, accanto } = periodo(dati)
  const titolo = v.monthly
    ? t("stats.volumes.running.all", { anni: scritto })
    : t("stats.volumes.running")
  const giorno = giornoDelMese(dati.glance?.until ?? dati.choices.today)
  const qui = t("stats.volumes.at", { giorno, ore: oreIntere(v.running.total_s) })
  const prima =
    v.before_same_day_s === null ? "" : ` · ${accanto} ${oreIntere(v.before_same_day_s)}` // glifo-ok: board separator
  const posti = postiDelTempo(dati)
  return (
    <div className="al-colonna al-spazio-3 al-riducibile">
      <span className="al-riga al-riga--estesa al-a-capo al-tra al-spazio-3 al-testo al-testo--piccolo">
        <span className="al-testo al-testo--tenue">{titolo}</span>
        <b className="al-testo al-testo--forte">{`${qui}${prima}`}</b>
      </span>
      <Grafico
        alto={ALTO_DEI_VOLUMI}
        asse={asse}
        unita=" h"
        sotto={v.monthly ? posti : posti.filter((_, i) => i % 2 === 0)}
        aria={`${titolo}, ${scritto}`}
      >
        {(s) => <Cumulato v={v} s={s} />}
      </Grafico>
      <span className="al-stat__riga-15 al-testo al-testo--nota al-testo--tenue">
        <VoceDellaLegenda nome={scritto} colore="var(--accento)" />
        {dati.chosen?.compare != null && (
          <VoceDellaLegenda nome={String(dati.chosen.compare)} colore="var(--tenue)" tratteggio />
        )}
      </span>
    </div>
  )
}

// The two running totals, with the last day's line and its points.
function Cumulato({ v, s }: { v: DatiDeiVolumi; s: Scala }) {
  const x = s.x(v.running.until_x)
  return (
    <>
      {v.running_before && (
        <path
          className="al-disegna al-tratto--tenue"
          d={scalini(v.running_before.points, v.running_before.until_x, s)}
          fill="none"
          strokeWidth="1.5"
          strokeDasharray="5 4"
        />
      )}
      <path
        className="al-disegna al-tratto--accento"
        d={scalini(v.running.points, v.running.until_x, s)}
        fill="none"
        strokeWidth="2"
      />
      <line
        className="al-c-misure-frame__spark"
        x1={x}
        x2={x}
        y1={s.cima}
        y2={s.base}
        strokeDasharray="2 3"
      />
      {v.before_same_day_s !== null && (
        <circle
          className="al-comune__tratto-5"
          cx={x}
          cy={s.y(inOre(v.before_same_day_s))}
          r="3.5"
          strokeWidth="1.5"
        />
      )}
      <circle
        className="al-comune__tratto-4"
        cx={x}
        cy={s.y(inOre(v.running.total_s))}
        r="5"
        strokeWidth="2.5"
      />
    </>
  )
}
