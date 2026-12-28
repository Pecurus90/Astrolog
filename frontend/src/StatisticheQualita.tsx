import { useState } from "react"

import {
  type Capacita as DatiCapacita,
  type Domanda,
  type Statistiche,
  useCapacita,
} from "./api/statistiche"
import { Avviso } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { puntoDellaLinea } from "./componenti/disegno"
import { numero, t } from "./i18n"
import type { ConDati } from "./StatisticheAnno"
import {
  dettoDelPunto,
  mediane,
  type MisuraDeiFrame,
  MISURE_DEI_FRAME,
  periodo,
  postiDelTempo,
  type Scala,
  type SetupPerId,
  vuotiDietro,
} from "./StatisticheDati"
import { Grafico, InLettura, Note, Tendina, Testa } from "./StatisticheGrafico"

/** Two setups laid one over the other: the full one and the hollow one. */
type Coppia = readonly [pieno: number, vuoto: number]

/** The quality night by night; before any frame is measured, that it is not there yet. */
export function Capacita(p: ConDati & { domanda: Domanda; setup: SetupPerId }) {
  if (p.dati.measured) return <CapacitaMisurata {...p} />
  return (
    <Carta colonne={8} ritardo={160} padding="s-6 s-7" gap="s-5" etichetta={t("stats.quality")}>
      <Testa titolo={t("stats.quality")} sotto={t("stats.quality.sub")} />
      <Avviso segno="?" titolo={t("stats.unmeasured")} testo={t("stats.unmeasured.why")} />
    </Carta>
  )
}

// A year over another, or a setup over another.
function CapacitaMisurata({
  dati,
  domanda,
  setup,
}: ConDati & { domanda: Domanda; setup: SetupPerId }) {
  const [misura, setMisura] = useState<MisuraDeiFrame>("fwhm")
  const [conSetup, setConSetup] = useState(false)
  const [scelti, setScelti] = useState<Coppia | null>(null)
  const { calendar_year: _, ...resto } = domanda
  const [first = null, second = null] = scelti ?? []
  const letta = useCapacita({ ...resto, measure: misura, by_setup: conSetup, first, second })
  const q = letta.data
  const coppia = q ? coppiaDi(q) : null
  return (
    <Carta colonne={8} ritardo={160} padding="s-6 s-7" gap="s-5" etichetta={t("stats.quality")}>
      <Testa titolo={t("stats.quality")} sotto={cosaSiConfronta(dati, coppia)} />
      <div
        role="group"
        aria-label={t("stats.quality.what")}
        className="al-stat__comandi al-stat__comandi--a-capo"
      >
        <Tendina
          etichetta={t("ui.word.theMeasures")}
          classe="al-stat__tendina-larga"
          valore={misura}
          voci={MISURE_DEI_FRAME.map((m) => ({ v: m, l: nomeAlloZenit(m) }))}
          su={(v) => setMisura(v as MisuraDeiFrame)}
        />
        {q && q.rigs.length > 1 && <ConCosa conSetup={conSetup} su={setConSetup} />}
      </div>
      {q && coppia && <DueSetup coppia={coppia} rigs={q.rigs} setup={setup} su={setScelti} />}
      {q ? (
        <Punti dati={dati} q={q} misura={misura} setup={setup} coppia={coppia} />
      ) : (
        <InLettura letta={letta} />
      )}
    </Carta>
  )
}

// What to lay over: another year, or another setup.
function ConCosa({ conSetup, su }: { conSetup: boolean; su: (conSetup: boolean) => void }) {
  return (
    <Tendina
      etichetta={t("stats.compare")}
      valore={conSetup ? "setup" : "anni"}
      voci={[
        { v: "anni", l: t("stats.quality.byYear") },
        { v: "setup", l: t("stats.quality.byRig") },
      ]}
      su={(v) => su(v === "setup")}
    />
  )
}

// The two setups the backend compared, if it did.
function coppiaDi({ pair: [pieno, vuoto] }: DatiCapacita): Coppia | null {
  return pieno === undefined || vuoto === undefined ? null : [pieno, vuoto]
}

// A measure in the menu: sizes are brought to the zenith.
function nomeAlloZenit(m: MisuraDeiFrame): string {
  const misura = t(`stats.measure.${m}`)
  return m === "eccentricity" ? misura : t("stats.quality.zenith", { misura })
}

// The line under the title: what lies over what.
function cosaSiConfronta(dati: Statistiche, coppia: Coppia | null): string {
  const { chosen } = dati
  if (coppia) return t("stats.quality.sub.rigs", { quando: periodo(dati).quando })
  if (chosen?.year == null || chosen.compare === null) return t("stats.quality.sub")
  return t("stats.quality.sub.over", { anno: chosen.year, altro: chosen.compare })
}

// The two menus of the setups; each leaves out the other's.
function DueSetup({
  coppia,
  rigs,
  setup,
  su,
}: {
  coppia: Coppia
  rigs: readonly number[]
  setup: SetupPerId
  su: (c: Coppia) => void
}) {
  const [pieno, vuoto] = coppia
  const voci = (altro: number) =>
    rigs.filter((r) => r !== altro).map((r) => ({ v: String(r), l: setup(r).nome }))
  return (
    <div className="al-comune__riga-62">
      <Tendina
        etichetta={t("stats.quality.first")}
        classe="al-stat__blocco-12"
        valore={String(pieno)}
        voci={voci(vuoto)}
        su={(v) => su([Number(v), vuoto])}
      />
      <Tendina
        etichetta={t("stats.quality.second")}
        classe="al-stat__blocco-12"
        valore={String(vuoto)}
        voci={voci(pieno)}
        su={(v) => su([pieno, Number(v)])}
      />
    </div>
  )
}

// What a full and a hollow point are, and the frames left out.
function noteDellaCapacita(
  q: DatiCapacita,
  chosen: Statistiche["chosen"],
  setup: SetupPerId,
  coppia: Coppia | null,
): string[] {
  const note = []
  if (coppia)
    note.push(
      t("stats.quality.marks", { uno: setup(coppia[0]).nome, altro: setup(coppia[1]).nome }),
    )
  else if (chosen?.year != null && chosen.compare !== null)
    note.push(t("stats.quality.marks", { uno: chosen.year, altro: chosen.compare }))
  if (q.no_airmass > 0) note.push(t("stats.quality.noAirmass", { n: numero(q.no_airmass) }))
  return note
}

// The chart with its legend and the notes under it.
function Punti({
  dati,
  q,
  misura,
  setup,
  coppia,
}: ConDati & {
  q: DatiCapacita
  misura: MisuraDeiFrame
  setup: SetupPerId
  coppia: Coppia | null
}) {
  const { chosen, choices } = dati
  const { scritto } = periodo(dati)
  if (!q.axis)
    return (
      <span className="al-testo al-testo--testo al-testo--tenue">{t("stats.quality.none")}</span>
    )
  const punti = new Map(q.points.map((p) => [`${p.date}.${p.rig}`, p]))
  return (
    <>
      <div className="al-stat__riga-18 al-testo al-testo--piccolo">
        {q.legend.map((l) => {
          const { nome, colore, forma } = setup(l.rig)
          return (
            <span key={l.rig} className="al-comune__riga-12">
              <svg className="al-fisso" width="14" height="14" aria-hidden="true">
                <path d={forma(7, 7, 4.5)} fill={colore} />
              </svg>
              <span className="al-colonna">
                <span>{nome}</span>
                <span className="al-testo al-testo--nota al-testo--tenue">
                  {mediane(misura, l, scritto, String(chosen?.compare))}
                </span>
              </span>
            </span>
          )
        })}
      </div>
      <Grafico
        alto={300}
        asse={q.axis}
        unita={misura === "eccentricity" ? "" : "″" /* glifo-ok: arcseconds */}
        sotto={postiDelTempo(dati)}
        aria={`${t(`stats.measure.${misura}`)}, ${t("stats.quality.sub")}, ${scritto}`}
        detto={(voce) => {
          const p = punti.get(voce)
          if (!p) return null
          return dettoDelPunto(misura, p, choices.rigs.length > 1 ? setup(p.rig).nome : null)
        }}
      >
        {(s) => <Notti q={q} s={s} setup={setup} />}
      </Grafico>
      <Note
        classe="al-colonna al-spazio-1 al-testo al-testo--nota al-testo--tenue"
        note={noteDellaCapacita(q, chosen, setup, coppia)}
      />
    </>
  )
}

// The nights: their quartiles, the moving medians, the points; the hollow ones behind.
function Notti({ q, s, setup }: { q: DatiCapacita; s: Scala; setup: SetupPerId }) {
  const punti = vuotiDietro(q.points)
  return (
    <>
      {punti.map(
        (p) =>
          p.q1 !== null &&
          p.q3 !== null && (
            <line
              key={`${p.date}.${p.rig}`}
              x1={s.x(p.x)}
              x2={s.x(p.x)}
              y1={s.y(p.q1)}
              y2={s.y(p.q3)}
              stroke={setup(p.rig).colore}
              strokeWidth="2.5"
              strokeLinecap="round"
              opacity={p.second ? 0.3 : 0.45}
            />
          ),
      )}
      {q.lines.map((l) => (
        <path
          key={`${l.rig}.${l.second}.${l.points[0]?.x}`}
          className="al-disegna"
          d={l.points.map((p, i) => puntoDellaLinea(i > 0, s.x(p.x), s.y(p.value))).join("")}
          fill="none"
          stroke={setup(l.rig).colore}
          strokeWidth="1.75"
          strokeDasharray={l.second ? "5 4" : undefined}
          strokeLinejoin="round"
        />
      ))}
      {punti.map((p) => {
        const { colore, forma } = setup(p.rig)
        const [x, y] = [s.x(p.x), s.y(p.median)]
        return (
          <g key={`${p.date}.${p.rig}`}>
            <path
              d={forma(x, y, 3.2)}
              fill={p.second ? "var(--carta)" : colore}
              stroke={colore}
              strokeWidth="1.5"
            />
            <circle data-voce={`${p.date}.${p.rig}`} cx={x} cy={y} r="8" fill="transparent" />
          </g>
        )
      })}
    </>
  )
}
