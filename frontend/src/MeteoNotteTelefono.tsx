import { ScalaDelleOre } from "./CieloFasce"
import { Carta } from "./componenti/Carta"
import { SEGNO, TINTA } from "./componenti/esito"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { Ripresa } from "./componenti/Ripresa"
import type { Formato } from "./componenti/Tema"
import { t, maiuscola } from "./i18n"
import type { Sguardo } from "./Meteo"
import { MeteoCielo, oreSotto } from "./MeteoCielo"
import { dice, eGiorno, type Periodo } from "./MeteoPeriodo"
import {
  contoDelleAccese,
  legendaDi,
  type NotteDaDire,
  obiettiviDi,
  opzioniDellaScala,
  spenta,
  testaDellaNotte,
} from "./MeteoNotte"
import type { WeatherOut as Meteo } from "./api/tipi"

// the cloud layers' swatch: the protagonist's ink at the chart's opacity
const strato = (pct: number) => `color-mix(in srgb, var(--prot-testo) ${pct}%, transparent)`

// the v76 swatch of each legend sign: its fill and its ring
const CAMPIONE: Record<string, { c: string; b: string }> = {
  basse: { c: strato(28), b: strato(90) },
  medie: { c: strato(17), b: strato(60) },
  alte: { c: strato(10), b: strato(45) },
  giudizio: { c: "var(--buono-testo)", b: "var(--prot-tenue)" },
  soglia: { c: "transparent", b: "var(--prot-tenue)" },
}

// the v76 pill of the verdict: its ground, ink and sign
function pillolaTelefono(p: ReturnType<typeof testaDellaNotte>["pillola"]) {
  if (!p) return null
  if (typeof p.esito !== "number")
    return { bg: "var(--carta-2)", fg: "var(--testo)", testo: `? ${p.testo}` }
  const e = p.esito as 0 | 1 | 2
  return { bg: TINTA[e].fondo, fg: TINTA[e].testo, testo: `${SEGNO[e]} ${p.testo}` }
}

/** The night's card on the phone (v76, until step 48): the same data as the desktop's. */
export function LaNotteTelefono({
  detto,
  notte: n,
  prima,
  formato,
  sguardo: g,
  obiettivo,
  scegliObiettivo,
}: NotteDaDire) {
  const p = testaDellaNotte(n, prima)
  const interattivo = !n.trend && p.grafico
  const accese = g.accese.filter((a) => spenta(a, n, detto) === null)
  return (
    <Carta
      formato={formato}
      etichetta={eGiorno(n) ? t("meteo.day.card") : maiuscola(t("ui.word.theNight"))}
      tono="protagonista"
      ritardo={60}
      padding="20px 16px"
      gap="14"
    >
      <PillolaScelta
        forma="segmentato"
        classe="al-scelta--sottili"
        fondo="protagonista"
        allinea="inizio"
        etichetta={t("meteo.objective")}
        formato={formato}
        misura="piccola"
        opzioni={obiettiviDi(obiettivo, scegliObiettivo)}
      />
      <TestaTelefono p={p} />
      {p.grafico && (
        <div className="al-meteo__colonna-16">
          {interattivo && <span className="al-meteo__testo-6">{t("meteo.chart.hint.touch")}</span>}
          <MeteoCielo
            notte={n}
            accese={accese}
            ora={g.ora}
            scegliOra={g.scegliOra}
            telefono
            aria={dice(n, "meteo.chart.aria", { valore: p.valore, top: p.top })}
          />
          <div className="al-meteo__riga-26">
            <ScalaDelleOre tacchi={oreSotto(n, true)} />
          </div>
        </div>
      )}
      {interattivo && (
        <ScalaTelefono detto={detto} notte={n} formato={formato} sguardo={g} accese={accese} />
      )}
    </Carta>
  )
}

/** The phone's head: what is said, the big value with its pill, the shooting, the line under. */
function TestaTelefono({ p }: { p: ReturnType<typeof testaDellaNotte> }) {
  const pill = pillolaTelefono(p.pillola)
  const fs = p.grande ? "48px" : "32px"
  return (
    <div className="al-meteo__colonna-11">
      <span className="al-meteo__testo-24">{p.top}</span>
      <span className="al-meteo__riga-24">
        <span className="al-meteo__testo-25" style={{ fontSize: fs }}>
          {p.valore}
        </span>
        {pill && (
          <span className="al-meteo__pillola-3" style={{ background: pill.bg, color: pill.fg }}>
            {pill.testo}
          </span>
        )}
      </span>
      {p.ripresa && (
        <span className="al-meteo__riga-25">
          <Ripresa tipo={p.ripresa.tipo} testo={p.ripresa.testo} forma="riga" />
        </span>
      )}
      <span className="al-meteo__testo-26">{p.sotto}</span>
    </div>
  )
}

/** The phone's legend and the measures to switch on over the chart. */
function ScalaTelefono({
  detto,
  notte: n,
  formato,
  sguardo: g,
  accese,
}: {
  detto: Meteo
  notte: Periodo
  formato: Formato
  sguardo: Sguardo
  accese: ReturnType<Sguardo["accese"]["filter"]>
}) {
  return (
    <div className="al-meteo__colonna-17">
      <div className="al-meteo__riga-27">
        {legendaDi(n, accese).map((l) => {
          const k = CAMPIONE[l.s] ?? { c: l.k ?? "", b: l.k ?? "" }
          return (
            <span key={l.n} className="al-meteo__riga-28">
              <i
                className="al-meteo__blocco-13"
                style={{ background: k.c, boxShadow: `inset 0 0 0 1px ${k.b}` }}
              />
              <b className="al-meteo__testo-7">{l.n}</b>
            </span>
          )
        })}
      </div>
      <span className="al-meteo__testo-27">
        {maiuscola(t("meteo.card.tag"))}{" "}
        <span className="al-meteo__testo-10">{contoDelleAccese(accese)}</span>
      </span>
      <span className="al-meteo__riga-29">
        <PillolaScelta
          forma="spunta"
          fondo="protagonista"
          scorre
          etichetta={maiuscola(t("meteo.card.tag"))}
          formato={formato}
          opzioni={opzioniDellaScala(n, detto, g, accese)}
        />
      </span>
    </div>
  )
}
