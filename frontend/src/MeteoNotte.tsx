import type { CSSProperties } from "react"

import { chiaveDelleFasce, ScalaDelleOre } from "./CieloFasce"
import { Carta } from "./componenti/Carta"

import { Pillola } from "./componenti/Pillola"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { Ripresa } from "./componenti/Ripresa"
import { type Chiave, numero, t, maiuscola, minuscola } from "./i18n"
import type { Sguardo } from "./Meteo"
import { type Accesa, MeteoCielo, oreSotto, SOLE, UMIDITA } from "./MeteoCielo"
import {
  type CartaDellaNotte,
  nomeDellaMisura,
  type Protagonista,
  capiDellaFinestra,
  protagonista,
} from "./MeteoDati"
import { chiaveDelGiorno, protagonistaDelGiorno } from "./MeteoGiorno"
import { LaNotteTelefono } from "./MeteoNotteTelefono"
import { dataDi, dice, eGiorno, type Periodo } from "./MeteoPeriodo"
import type { WeatherOut as Meteo } from "./api/tipi"

// The Weather page's target switch: the nights for the deep sky, or the days for the Sun.
export type Obiettivo = "deep" | "sole"

/** The measures the scale switches on, in the board's order (`SC`). */
const SCALA: { a: Accesa; l: Chiave }[] = [
  { a: "humidity", l: "meteo.scale.humidity" },
  { a: "condensation", l: "weather.measure.condensation" },
  { a: "rain", l: "weather.measure.rain" },
  { a: "wind", l: "weather.measure.wind" },
  { a: "seeing", l: "ui.word.seeing" },
  { a: "jet", l: "weather.measure.jet" },
  { a: "aerosol", l: "weather.measure.aerosol" },
  { a: "visibility", l: "weather.measure.visibility" },
]

/** Why a measure cannot go on the chart, or `null`: the reasons the board gives. */
export function spenta(a: Accesa, n: Periodo, detto: Meteo): string | null {
  if (a === "humidity") return null
  const m = n.measures.find((x) => x.code === a)
  if (a === "seeing" && (!m || m.known_hours === 0)) {
    if (!detto.seeing.key || detto.seeing.meteoblue === "refused")
      return t("ui.weather.chiave.title")
    if (detto.seeing.meteoblue === null) return t("meteo.scale.seeing.soon")
  }
  if (!m || m.known_hours === 0) {
    const nuvole = n.measures.find((x) => x.code === "cloud")?.level === "nogo"
    return nuvole && (a === "seeing" || a === "aerosol")
      ? t("meteo.scale.clouds")
      : dice(n, "meteo.scale.missing")
  }
  return null
}

/** The card's head: the night's big number, or the day's for the Sun. */
export const testaDellaNotte = (n: Periodo, prima: boolean): Protagonista =>
  eGiorno(n) ? protagonistaDelGiorno(n) : protagonista(n, prima)

/** The key under the chart: the night's bands with its dark, or the day's with its Sun. */
function chiaveDi(n: Periodo): { n: string; o: number }[] {
  if (eGiorno(n)) return chiaveDelGiorno(n)
  const buio = capiDellaFinestra(n, true)
  return chiaveDelleFasce(
    n.sky_bands ?? [],
    buio ? t("meteo.band.dark", { buio }) : t("ui.word.dark"),
  )
}

/** The two targets, as the switch's options. */
export const obiettiviDi = (obiettivo: Obiettivo, scegli: (o: Obiettivo) => void) =>
  (["deep", "sole"] as const).map((o) => ({
    l: maiuscola(t(o === "deep" ? "ui.word.deepSky" : "ui.word.sun")),
    sel: o === obiettivo,
    on: () => scegli(o),
  }))

/** The ticks that switch measures on, a measure never sent left out (board `X.na`). */
export function opzioniDellaScala(n: Periodo, detto: Meteo, g: Sguardo, accese: Accesa[]) {
  return SCALA.filter((s) => spenta(s.a, n, detto) !== dice(n, "meteo.scale.missing")).map((s) => {
    const perche = spenta(s.a, n, detto)
    const sel = accese.includes(s.a)
    return {
      l: minuscola(t(s.l)),
      sel,
      no: perche !== null,
      titolo: perche ?? t(s.a === "humidity" ? "meteo.scale.left" : "meteo.scale.right"),
      ...(sel ? { colore: s.a === "humidity" ? UMIDITA : "var(--barretta)" } : {}),
      on: () => g.accendi(s.a),
    }
  })
}

/** "2 accese" beside the scale's title. */
export const contoDelleAccese = (accese: Accesa[]): string =>
  accese.length
    ? t(accese.length === 1 ? "meteo.scale.on.one" : "meteo.scale.on", {
        n: numero(accese.length),
      })
    : ""

/** A legend's entry: its name, the sheet's sign (`data-segno`), its colour and the note. */
export type VoceDellaLegenda = { n: string; s: string; k?: string; note: string }

/** What is on the chart (board `legend`): the three layers, the Transparency, the measures on,
 *  the dew threshold's dashed line. */
export function legendaDi(n: Periodo, accese: Accesa[]): VoceDellaLegenda[] {
  return [
    { n: t("weather.measure.cloud_low"), s: "basse", note: "" },
    { n: t("meteo.chart.mid"), s: "medie", note: "" },
    { n: t("meteo.chart.high"), s: "alte", note: "" },
    ...(eGiorno(n) ? [{ n: maiuscola(t("ui.word.sun")), s: "corpo", k: SOLE, note: "" }] : []),
    { n: t("dashboard.chart.transparency"), s: "pieno", k: "var(--prot-barra)", note: "" },
    ...accese.map((a) =>
      a === "humidity"
        ? { n: t("meteo.scale.humidity"), s: "pieno", k: UMIDITA, note: "" }
        : { n: nomeDellaMisura(a), s: "giudizio", note: t("meteo.legend.right") },
    ),
    ...(accese.includes("condensation")
      ? [{ n: t("meteo.chart.dewThreshold"), s: "soglia", note: t("meteo.legend.dew") }]
      : []),
  ]
}

/** The night's card reads also the objective, and whether it takes the whole row. */
export interface NotteDaDire extends CartaDellaNotte {
  obiettivo: Obiettivo
  scegliObiettivo: (o: Obiettivo) => void
  /** The Sun never sets, or never rises: the card takes the whole row. */
  intera: boolean
}

/** The night's card (board v139 `La notte`): the objective, the big number, the sky and its
 *  scale. The phone keeps its v76 card (`LaNotteTelefono`) until step 48. */
export function LaNotte(props: NotteDaDire) {
  if (props.formato === "telefono") return <LaNotteTelefono {...props} />
  const { detto, notte: n, prima, sguardo: g, obiettivo, scegliObiettivo, intera } = props
  const p = testaDellaNotte(n, prima)
  const senzaMouse =
    typeof window.matchMedia === "function" && window.matchMedia("(hover: none)").matches
  const interattivo = !n.trend && p.grafico
  const accese = g.accese.filter((a) => spenta(a, n, detto) === null)
  // [T] Meteo.dc.html 36-49
  return (
    <Carta
      etichetta={eGiorno(n) ? t("meteo.day.card") : maiuscola(t("ui.word.theNight"))}
      tono="protagonista"
      colonne={intera ? 12 : 8}
      ritardo={60}
      padding="s-7"
      gap="s-5"
    >
      <PillolaScelta
        forma="segmentato"
        classe="al-scelta--sottili"
        fondo="protagonista"
        allinea="inizio"
        etichetta={t("meteo.objective")}
        opzioni={obiettiviDi(obiettivo, scegliObiettivo)}
      />
      <div className="al-colonna al-spazio-2 al-riducibile">
        <span className="al-meteo__testo-3 al-tinta--prot-tenue">{p.top}</span>
        <span className="al-meteo__riga-3">
          <span className="al-testo al-testo--leggero al-testo--compatto al-testo--numero-enorme">
            <span key={`${dataDi(n)}${obiettivo}`} className="al-valore-entra">
              {p.valore}
            </span>
          </span>
          {p.pillola && (
            <Pillola
              esito={p.pillola.esito}
              testo={p.pillola.testo}
              classe="al-testo al-testo--testo al-testo--forte"
            />
          )}
        </span>
        {p.ripresa && (
          <span className="al-comune__riga-36">
            <Ripresa tipo={p.ripresa.tipo} testo={p.ripresa.testo} forma="riga" />
          </span>
        )}
        <span className="al-meteo__testo-5 al-tinta--prot-tenue">{p.sotto}</span>
      </div>
      {p.grafico && (
        <div className="al-colonna al-spazio-3">
          {interattivo && (
            <span className="al-meteo__testo-6 al-tinta--prot-tenue">
              {senzaMouse ? t("meteo.chart.hint.touch") : dice(n, "meteo.chart.hint")}
            </span>
          )}
          <MeteoCielo
            notte={n}
            accese={accese}
            ora={g.ora}
            scegliOra={g.scegliOra}
            telefono={false}
            aria={dice(n, "meteo.chart.aria", { valore: p.valore, top: p.top })}
          />
          <div className="al-meteo__riga-5 al-tinta--prot-tenue">
            <ScalaDelleOre tacchi={oreSotto(n, false)} />
          </div>
          <div className="al-comune__riga-37">
            {chiaveDi(n).map((k) => (
              <span key={k.n} className="al-riga al-spazio-2">
                <i
                  className="al-comune__blocco-9 al-sfondo"
                  style={
                    {
                      "--sfondo": `color-mix(in srgb, var(--banda-colore) calc(var(--banda-${k.o}) * 100%), transparent)`,
                    } as CSSProperties
                  }
                />
                {k.n}
              </span>
            ))}
          </div>
        </div>
      )}
      {interattivo && (
        <div className="al-meteo__colonna-4">
          <div className="al-legenda">
            {legendaDi(n, accese).map((l) => (
              <span key={l.n} className="al-legenda__voce">
                <i
                  className="al-meteo__blocco-3"
                  data-segno={l.s}
                  style={{ "--legenda-colore": l.k } as CSSProperties}
                />
                <b className="al-testo al-testo--forte">{l.n}</b>
                {l.note && <span className="al-comune__testo-41">{l.note}</span>}
              </span>
            ))}
          </div>
          <div className="al-riga al-a-capo al-spazio-4">
            <span className="al-meteo__testo-9 al-tinta--prot-tenue">
              {maiuscola(t("meteo.card.tag"))}{" "}
              <span className="al-testo al-testo--nota">{contoDelleAccese(accese)}</span>
            </span>
            <PillolaScelta
              forma="spunta"
              fondo="protagonista"
              etichetta={maiuscola(t("meteo.card.tag"))}
              opzioni={opzioniDellaScala(n, detto, g, accese)}
            />
          </div>
        </div>
      )}
    </Carta>
  )
}
