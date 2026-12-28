import { type CSSProperties, Fragment, useState } from "react"

import {
  type Casella,
  type MisuraDelleStagioni,
  type Stagioni,
  type Statistiche,
  useStagioni,
} from "./api/statistiche"
import { Carta } from "./componenti/Carta"
import { lineaSpezzata } from "./componenti/disegno"
import { Pillola } from "./componenti/Pillola"
import { SceltaIcone } from "./componenti/SceltaIcone"
import { dueCifre, maiuscola, meseEAnno, mesiBrevi, nomeDelMese, t } from "./i18n"
import type { ConDati } from "./StatisticheAnno"
import {
  type ContenutoDelRiquadro,
  dettoDellaCasella,
  dipendeDalSetup,
  GRUPPI,
  inOre,
  PASSI,
  postiDeiMesi,
  type RigaDelRiquadro,
  type Scala,
  type SetupPerId,
  STAGIONI,
  testoDellaCasella,
  UNITA,
  valoreDellaLinea,
} from "./StatisticheDati"
import {
  Colonna,
  ConRiquadro,
  Grafico,
  InLettura,
  type Scritta,
  Tendina,
  Testa,
  VoceDellaLegenda,
  vociDi,
} from "./StatisticheGrafico"

/** Months by years, one measure at a time: as a grid or as a line per year. */
export function LeStagioni({ dati, setup }: ConDati & { setup: SetupPerId }) {
  const { chosen, choices } = dati
  const [misura, setMisura] = useState<MisuraDelleStagioni>("nights")
  const [linee, setLinee] = useState(false)
  const [scelto, setScelto] = useState<number | null>(null)
  const { site = null, rig = null } = chosen ?? {}
  const letta = useStagioni({ measure: misura, site, rig })
  const g = letta.data
  const anno = annoAcceso(dati, scelto)
  let corpo = <InLettura letta={letta} />
  if (g) corpo = linee ? <Linee g={g} anno={anno} /> : <Griglia g={g} anno={anno} />
  return (
    <Carta colonne={12} ritardo={240} padding="s-6 s-7" gap="s-5" etichetta={t("stats.seasons")}>
      <div className="al-riga al-riga--in-alto al-a-capo al-tra al-spazio-4">
        <Testa titolo={t("stats.seasons")} sotto={cosaSiVede(misura, linee, chosen, setup)} />
        <div role="group" aria-label={t("stats.seasons.what")} className="al-stat__comandi">
          <LaMisura misura={misura} su={setMisura} />
          {linee && (
            <Tendina
              etichetta={t("research.measures.year")}
              valore={String(anno)}
              voci={vociDi(choices.years)}
              su={(v) => setScelto(Number(v))}
            />
          )}
          <SceltaIcone
            etichetta={t("stats.view")}
            voci={[
              {
                l: t("stats.view.grid"),
                icona: "griglia",
                sel: !linee,
                on: () => setLinee(false),
              },
              { l: t("stats.view.lines"), icona: "linee", sel: linee, on: () => setLinee(true) },
            ]}
          />
        </div>
      </div>
      {corpo}
      {g && <LeQuattro g={g} />}
      <div className="al-stat__riga-10 al-testo al-testo--nota al-testo--tenue">
        <span>{notaDeiPixel(misura, dati)}</span>
        {!linee && <LegendaDeiPassi misura={misura} />}
      </div>
    </Carta>
  )
}

// The lit year: the one chosen here if the site has it, else the page's, else the last.
function annoAcceso({ chosen, choices }: Statistiche, scelto: number | null): number {
  const suo = choices.years.find((a) => a === scelto)
  return suo ?? chosen?.year ?? choices.years.at(-1) ?? 0
}

// The line under the title: what the cells say, and of which setup when it matters.
function cosaSiVede(
  misura: MisuraDelleStagioni,
  linee: boolean,
  chosen: Statistiche["chosen"],
  setup: SetupPerId,
): string {
  if (linee && misura === "nights") return t("stats.sub.nights.lines")
  const detto = t(`stats.sub.${misura}`)
  const suo = dipendeDalSetup(misura) ? chosen?.rig : null
  return suo == null ? detto : `${detto} · ${setup(suo).nome}` // glifo-ok: board separator
}

// Sizes of several setups together: their pixels do not compare.
function notaDeiPixel(misura: MisuraDelleStagioni, { chosen, choices }: Statistiche): string {
  const insieme = chosen?.rig == null && choices.rigs.length > 1
  return insieme && dipendeDalSetup(misura) ? t("stats.seasons.pixels") : ""
}

// The menu of the measures, in their three groups.
function LaMisura({
  misura,
  su,
}: {
  misura: MisuraDelleStagioni
  su: (m: MisuraDelleStagioni) => void
}) {
  return (
    <select
      aria-label={t("stats.seasons.measure")}
      className="al-tendina al-tendina--tondo al-stat__tendina-280"
      value={misura}
      onChange={(e) => su(e.target.value as MisuraDelleStagioni)}
    >
      {GRUPPI.map(([gruppo, misure]) => (
        <optgroup key={gruppo} label={t(`stats.group.${gruppo}`)}>
          {misure.map((m) => (
            <option key={m} value={m}>
              {t(`stats.measure.${m}`)}
            </option>
          ))}
        </optgroup>
      ))}
    </select>
  )
}

// From the worst month to the best, in the measure's own words.
function LegendaDeiPassi({ misura }: { misura: MisuraDelleStagioni }) {
  return (
    <span className="al-riga al-spazio-2">
      {t(`stats.low.${misura}`)}
      {PASSI.map((p) => (
        <i
          key={p.fondo}
          className="al-stat__blocco-15 al-angolo-1 al-sfondo"
          style={{ "--sfondo": p.fondo } as CSSProperties}
        />
      ))}
      {t(`stats.high.${misura}`)}
    </span>
  )
}

// A row of the grid: a year, or the means.
interface RigaDellaGriglia {
  nome: string
  caselle: readonly Casella[]
  anno: number | null
}

// The years with their months, and the means where there is more than one year.
function righeDellaGriglia(g: Stagioni): RigaDellaGriglia[] {
  const anni = g.years.map((r) => ({ nome: String(r.year), caselle: r.months, anno: r.year }))
  if (anni.length < 2) return anni
  return [...anni, { nome: t("stats.seasons.mean"), caselle: g.means, anno: null }]
}

// The grid: a row per year, the chosen one lit.
function Griglia({ g, anno }: { g: Stagioni; anno: number }) {
  const righe = righeDellaGriglia(g)
  const detto = (voce: string): ContenutoDelRiquadro | null => {
    const [r = 0, m = 0] = voce.split(".").map(Number)
    const riga = righe[r]
    const casella = riga?.caselle[m]
    if (!riga || !casella) return null
    const titolo =
      riga.anno === null
        ? t("stats.seasons.mean.of", { mese: nomeDelMese(m + 1) })
        : meseEAnno(`${riga.anno}-${dueCifre(m + 1)}`)
    return dettoDellaCasella(g.measure, casella, titolo, g.seeing_since)
  }
  return (
    <ConRiquadro classe="al-stat__colonna-10" riga={12} detto={detto}>
      {(accesa) => (
        <div
          className="al-stat__griglia-2 al-testo al-testo--piccolo"
          role="group"
          tabIndex={0}
          aria-label={t("stats.seasons.table")}
        >
          <span />
          {mesiBrevi().map((m) => (
            <span
              key={m}
              className="al-stat__blocco-14 al-testo--centro al-testo al-testo--nota al-testo--tenue"
            >
              {m}
            </span>
          ))}
          {righe.map((r, i) => (
            <Fragment key={r.nome}>
              <NomeDellaRiga r={r} scelta={r.anno === anno} />
              {r.caselle.map((c, m) => (
                <UnaCasella
                  key={m}
                  voce={`${i}.${m}`}
                  accesa={accesa === `${i}.${m}`}
                  media={r.anno === null}
                  c={c}
                  testo={testoDellaCasella(g.measure, c)}
                />
              ))}
            </Fragment>
          ))}
        </div>
      )}
    </ConRiquadro>
  )
}

// The year beside its months, or the word of the means.
function NomeDellaRiga({ r, scelta }: { r: RigaDellaGriglia; scelta: boolean }) {
  const media = r.anno === null
  const esito = media ? "spenta" : scelta ? "scelta" : "neutra"
  return (
    <span className="al-riga al-stat__anno" data-media={media ? "true" : undefined}>
      <Pillola esito={esito} dimensione="piccola" testo={r.nome} />
    </span>
  )
}

// A month; its step gives ground and text.
function UnaCasella({
  voce,
  accesa,
  media,
  c,
  testo,
}: {
  voce: string
  accesa: boolean
  media: boolean
  c: Casella
  testo: string
}) {
  const passo = c.step === null ? undefined : PASSI[c.step]
  return (
    <span
      className="al-stat__centro-10 al-angolo-3"
      data-voce={voce}
      data-media={media ? "true" : undefined}
      data-vuoto={passo ? undefined : "true"}
      data-su={accesa ? "true" : undefined}
      style={
        {
          "--stat-background": passo?.fondo,
          "--stat-color": passo?.testo,
        } as CSSProperties
      }
    >
      {testo}
    </span>
  )
}

// A line per year: the chosen one lit, the mean dashed, the others thin behind.
function Linee({ g, anno }: { g: Stagioni; anno: number }) {
  if (!g.axis)
    return (
      <span className="al-testo al-testo--testo al-testo--tenue">
        {maiuscola(t("stats.empty.no_data"))}
      </span>
    )
  const medie = g.years.length > 1 ? g.means : null
  const mesi = postiDeiMesi()
  const detto = (voce: string): ContenutoDelRiquadro => {
    const m = Number(voce)
    const righe: RigaDelRiquadro[] = [...g.years]
      .reverse()
      .map((r) => [String(r.year), valoreDellaLinea(g.measure, r.months[m])])
    if (medie) righe.push([t("stats.seasons.mean"), valoreDellaLinea(g.measure, medie[m])])
    return { titolo: maiuscola(nomeDelMese(m + 1)), righe }
  }
  const misura = t(g.measure === "nights" ? "stats.nightsOut" : `stats.measure.${g.measure}`)
  return (
    <div className="al-colonna al-spazio-3">
      <Grafico
        alto={240}
        asse={g.axis}
        unita={UNITA[g.measure] ?? ""}
        sotto={mesi}
        aria={t("stats.seasons.lines.aria", { misura, anno })}
        scritte={(s) => nomeInFondo(g, anno, s)}
        detto={detto}
      >
        {(s, accesa) => (
          <>
            {g.years
              .filter((r) => r.year !== anno)
              .map((r) => (
                <path
                  key={r.year}
                  className="al-disegna al-tratto--tenue"
                  d={linea(g.measure, r.months, s)}
                  fill="none"
                  strokeWidth="1.25"
                  strokeLinejoin="round"
                  opacity="0.45"
                />
              ))}
            {medie && (
              <path
                className="al-disegna al-tratto--testo"
                d={linea(g.measure, medie, s)}
                fill="none"
                strokeWidth="1.5"
                strokeDasharray="5 4"
              />
            )}
            <LAnnoScelto g={g} anno={anno} s={s} accesa={accesa} />
            {mesi.map((m, i) => (
              <Colonna key={m.l} s={s} voce={String(i)} x={m.x} larga={1 / 12} />
            ))}
          </>
        )}
      </Grafico>
      <span className="al-stat__riga-15 al-testo al-testo--nota al-testo--tenue">
        <VoceDellaLegenda nome={String(anno)} colore="var(--accento)" />
        {medie && (
          <>
            <VoceDellaLegenda nome={t("stats.seasons.mean")} colore="var(--testo)" tratteggio />
            <VoceDellaLegenda nome={t("stats.seasons.others")} colore="var(--tenue)" />
          </>
        )}
      </span>
    </div>
  )
}

// The months of a row on the drawing; the hours are drawn in hours.
const sulDisegno = (misura: MisuraDelleStagioni, caselle: readonly Casella[], s: Scala) =>
  postiDeiMesi().map(({ x }, i) => {
    const v = caselle[i]?.value ?? null
    return { x: s.x(x), v: v !== null && misura === "hours" ? inOre(v) : v }
  })

// A row as a path; an empty month breaks it.
const linea = (misura: MisuraDelleStagioni, caselle: readonly Casella[], s: Scala): string =>
  lineaSpezzata(sulDisegno(misura, caselle, s), s.y)

// The chosen year written at the end of its line.
function nomeInFondo(g: Stagioni, anno: number, s: Scala): Scritta[] {
  const suo = g.years.find((r) => r.year === anno)?.months ?? []
  const fine = sulDisegno(g.measure, suo, s)
    .filter((p) => p.v !== null)
    .at(-1)
  if (!fine || fine.v === null) return []
  return [{ x: fine.x + 8, y: s.y(fine.v), l: String(anno), tf: "0,-50%", forte: true }]
}

// The chosen year: its line and a point per month, larger under the pointer.
function LAnnoScelto({
  g,
  anno,
  s,
  accesa,
}: {
  g: Stagioni
  anno: number
  s: Scala
  accesa: string | null
}) {
  const suo = g.years.find((r) => r.year === anno)?.months ?? []
  return (
    <>
      <path
        className="al-disegna al-tratto--accento"
        d={linea(g.measure, suo, s)}
        fill="none"
        strokeWidth="2.5"
        strokeLinejoin="round"
      />
      {sulDisegno(g.measure, suo, s).map(
        ({ x, v }, i) =>
          v !== null && (
            <circle
              key={x}
              className="al-stat__tratto-17 al-riempi--accento"
              cx={x}
              cy={s.y(v)}
              r={accesa === String(i) ? 5 : 3.5}
              strokeWidth="1.5"
            />
          ),
      )}
    </>
  )
}

// The four seasons under the months.
function LeQuattro({ g }: { g: Stagioni }) {
  const mesi = mesiBrevi()
  const detto = (voce: string): ContenutoDelRiquadro | null => {
    const [casella, stagione] = [g.seasons[Number(voce)], STAGIONI[Number(voce)]]
    if (!casella || !stagione) return null
    const nome = t(`stats.season.${stagione.chiave}`)
    const titolo = casella.years === null ? nome : t("stats.seasons.perYear", { stagione: nome })
    return dettoDellaCasella(g.measure, casella, titolo, g.seeing_since)
  }
  return (
    <ConRiquadro classe="al-comune__blocco-4" detto={detto}>
      {() => (
        <div
          className="al-comune__centro-5 al-stat__stagioni"
          role="group"
          tabIndex={0}
          aria-label={t("stats.seasons")}
        >
          {STAGIONI.map(({ chiave, mesi: suoi }, i) => {
            const casella = g.seasons[i]
            return (
              <span
                key={chiave}
                className="al-stat__riga-24 al-angolo-3 al-sfondo"
                data-voce={String(i)}
                style={{ "--sfondo": "var(--carta-2)" } as CSSProperties}
              >
                <span className="al-imp-file">
                  <span className="al-testo al-testo--testo al-testo--forte">
                    {t(`stats.season.${chiave}`)}
                  </span>
                  <span className="al-stat__testo-21 al-testo al-testo--nota">
                    {suoi.map((m) => mesi[m - 1]).join(" · ") /* glifo-ok: board separator */}
                  </span>
                </span>
                <b className="al-testo al-testo--medio al-testo--forte al-testo--di-fila">
                  {casella ? testoDellaCasella(g.measure, casella) : ""}
                </b>
              </span>
            )
          })}
        </div>
      )}
    </ConRiquadro>
  )
}
