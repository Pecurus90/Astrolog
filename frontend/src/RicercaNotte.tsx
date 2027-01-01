import { type CSSProperties, type KeyboardEvent, useRef, useState } from "react"

import type { AzioneRicerca, PianoRicerca, Serie } from "./api/ricerca"
import { Avviso } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { gesto } from "./componenti/gesto"
import { Icona } from "./componenti/Icona"
import { Pillola } from "./componenti/Pillola"
import { type Chiave, numero, numeroNelCampo, oraDelSito, oreEMinuti, t } from "./i18n"
import { type Asse, curvaDelBlocco, quota, RIFIUTO } from "./PianoDellaNotteDati"
import { TempiMancanti, TestaDellaLinea } from "./PianoDellaNotteLinea"
import { RiquadroDelBlocco } from "./PianoDellaNotteRiquadro"
import { TracciaDellaNotte } from "./PianoDellaNotteTraccia"
import {
  datiDaScrivere,
  etichettaDellaSerie,
  type Famiglia,
  FAMIGLIE,
  fileDeiCorti,
  frameDellaSerie,
  type Libero,
  massimoDellaPosa,
  nomeDi,
  oraDellEvento,
  filtriNelRapporto,
  origineDellaPosa,
  RIFIUTO_RICERCA,
  rigaDellaSerie,
  rigaDellaCampagnaMessa,
  rigaDellaVisita,
  rigaDelMobile,
  SCALA_ALTEZZA,
  TINTA_DELL_EVENTO,
  TINTA_LIBERI,
} from "./RicercaDati"
import { BloccoLibero } from "./RicercaInMoto"
import { numeroScritto } from "./scritto"

/**
 * "La notte" of the Ricerca (board 24/12): each series at its predicted hour, with the star's
 * altitude and the minimum dashed; a click opens its line, the exposure for the night and Togli.
 * A block has a lock: nothing drags it.
 */
export function RicercaNotte({
  piano,
  fai,
  occupato,
  setup,
  famiglie,
  rifiuto,
}: {
  piano: PianoRicerca
  fai: (d: AzioneRicerca) => void
  occupato: boolean
  setup: string
  /** The families ticked: Rifai and Completa place only these. */
  famiglie: Famiglia[]
  /** The code of the last refused action, null when none was. */
  rifiuto: string | null
}) {
  const [scelto, setScelto] = useState<string | null>(null)
  const traccia = useRef<HTMLDivElement>(null)
  const liberi = [
    ...piano.supernova_blocks,
    ...piano.campaign_blocks,
    ...piano.visit_blocks,
    ...piano.moving_blocks,
  ]
  // the board opens on a block: the first series, else the first object, until another is chosen
  const tutti = [...piano.blocks, ...liberi]
  const aperto = tutti.find((b) => b.id === scelto) ?? tutti[0]
  const file = piano.axis ? fileDeiCorti(liberi, piano.axis) : null
  const larga = () => traccia.current?.getBoundingClientRect().width ?? 1
  const kinds = famiglie.flatMap((f) => [...FAMIGLIE[f].kinds])
  return (
    <Carta formato="desktop" gap="s-4" etichetta={t("plan.timeline.label")}>
      <TestaDellaLinea
        piano={piano}
        gesti={(action) => fai({ action, kinds })}
        occupato={occupato}
        setup={setup}
        come={t(liberi.length ? "research.timeline.howMoving" : "research.timeline.how")}
      />
      {piano.axis ? (
        <TracciaDellaNotte piano={piano} asse={piano.axis} strisce={false} rif={traccia}>
          {piano.blocks.map((b) => (
            <BloccoDellaSerie
              key={b.id}
              b={b}
              asse={piano.axis as Asse}
              scelto={b.id === aperto?.id}
              scegli={() => setScelto(b.id)}
              togli={() => fai({ action: "remove", block_id: b.id })}
            />
          ))}
          {liberi.map((b) => (
            <BloccoLibero
              key={b.id}
              b={b}
              asse={piano.axis as Asse}
              fila={file?.get(b.id)}
              larga={larga}
              scelto={b.id === aperto?.id}
              scegli={() => setScelto(b.id)}
              fai={fai}
            />
          ))}
          {tutti.length === 0 && (
            <span className="al-piano__strato-20 al-testo al-testo--testo al-testo--tenue">
              {t("research.empty")}
            </span>
          )}
        </TracciaDellaNotte>
      ) : (
        <span className="al-testo al-testo--testo al-testo--tenue">{t("plan.noDark")}</span>
      )}
      <LegendaDellaRicerca piano={piano} />
      <TempiMancanti piano={piano} setup={setup} />
      <AvvisiDelPiano
        piano={piano}
        rifiuto={rifiuto === null ? null : paroleDelRifiuto(rifiuto, aperto)}
      />
      {aperto && <EditorDelBlocco key={aperto.id} b={aperto} fai={fai} />}
    </Carta>
  )
}

// Each count of what left the plan by itself: the words for one, and for more.
const TOLTI = {
  dropped: ["research.dropped.one", "research.dropped"],
  moving_dropped: ["research.moving.dropped.one", "research.moving.dropped"],
  visits_dropped: ["research.visit.dropped.one", "research.visit.dropped"],
  campaigns_dropped: ["research.campaign.dropped.one", "research.campaign.dropped"],
  supernovae_dropped: ["research.supernova.dropped.one", "research.supernova.dropped"],
} as const satisfies Partial<Record<keyof PianoRicerca, readonly [Chiave, Chiave]>>

// What each kind lacks: it says why its blocks left, better than the count.
const MANCA = {
  moving_dropped: "moving_gap",
  visits_dropped: "visit_gap",
  campaigns_dropped: "campaign_gap",
  supernovae_dropped: "supernova_gap",
} as const satisfies Partial<Record<keyof typeof TOLTI, keyof PianoRicerca>>

// What the setup lacks, what left the plan by itself, and why the last action was refused.
function AvvisiDelPiano({ piano, rifiuto }: { piano: PianoRicerca; rifiuto: string | null }) {
  const righe = (Object.keys(TOLTI) as (keyof typeof TOLTI)[])
    .filter((k) => piano[k] > 0 && (k === "dropped" || piano[MANCA[k]] === null))
    .map((k) => t(TOLTI[k][piano[k] === 1 ? 0 : 1], { n: numero(piano[k]) }))
  const manca = datiDaScrivere(piano)
  if (manca !== null) righe.unshift(manca)
  if (rifiuto !== null) righe.push(rifiuto)
  return righe.map((r) => <Avviso key={r} tipo="riga" segno="!" titolo={r} />)
}

// Why a block cannot stand at the hour it was dragged to, by what it is.
function fuoriOrario(b: Serie | Libero): Chiave {
  if (b.kind === "variabile" && b.peak) return "research.visit.notPeak"
  return ["variabile", "campagna", "supernova"].includes(b.kind)
    ? "research.visit.notUp"
    : "research.refused.notUp"
}

// Why the last action was refused; a block that may be dragged has an exposure limit
// of its own.
function paroleDelRifiuto(codice: string, b: Serie | Libero | undefined): string {
  if (codice === "bad_exposure" && b && "exposure_most_s" in b)
    return t("research.moving.exposure", { nome: nomeDi(b), s: numero(b.exposure_most_s) })
  if (codice === "not_up" && b) return t(fuoriOrario(b))
  return t(RIFIUTO_RICERCA[codice] ?? RIFIUTO[codice] ?? "plan.refused")
}

// A series on the track: name and lock, its minimum, the altitude curve with the dashed minimum.
// Enter opens it, Canc takes it out.
function BloccoDellaSerie({
  b,
  asse,
  scelto,
  scegli,
  togli,
}: {
  b: Serie
  asse: Asse
  scelto: boolean
  scegli: () => void
  togli: () => void
}) {
  const colore = TINTA_DELL_EVENTO[b.kind]
  const minimo = quota(b.minimum, { start: b.start, end: b.end }).toFixed(1)
  const tasto = (e: KeyboardEvent) => {
    if (e.key === "Delete" || e.key === "Backspace") {
      e.preventDefault()
      togli()
    } else if (e.key === "Enter" || e.key === " ") {
      e.preventDefault()
      scegli()
    }
  }
  return (
    <RiquadroDelBlocco
      da={b.start}
      a={b.end}
      asse={asse}
      colore={colore}
      scelto={scelto}
      aria-label={etichettaDellaSerie(b)}
      data-presa="fermo"
      onClick={scegli}
      onKeyDown={tasto}
    >
      <svg
        className="al-piano__grafico-2"
        aria-hidden="true"
        viewBox="0 0 100 100"
        preserveAspectRatio="none"
      >
        <path
          className="al-curva"
          d={curvaDelBlocco(b, SCALA_ALTEZZA)}
          style={{ "--curva-colore": colore } as CSSProperties}
        />
        <path
          d={`M${minimo} 48V100`}
          fill="none"
          stroke={colore}
          strokeWidth="1.5"
          strokeDasharray="4 4"
          vectorEffect="non-scaling-stroke"
        />
      </svg>
      <div className="al-piano__colonna-16">
        <span className="al-piano__riga-36">
          <b className="al-piano__blocco-19 al-testo al-testo--testo al-testo--forte al-testo--una-riga">
            {b.name}
          </b>
          <Icona nome="lucchetto" piccola />
        </span>
        <span className="al-testo al-testo--nota al-testo--una-riga">{oraDellEvento(b)}</span>
      </div>
    </RiquadroDelBlocco>
  )
}

// The lines of the track: altitude and minimum of a series, altitude of who moves, the Moon.
function LegendaDellaRicerca({ piano }: { piano: PianoRicerca }) {
  const tipi = new Set(piano.moving_blocks.map((b) => b.kind))
  const transiti = piano.blocks.some((b) => b.kind === "transito")
  const minimi = piano.blocks.some((b) => b.kind === "minimo")
  // an empty plan keeps the board's lines
  const visite = piano.visit_blocks.length > 0
  const campagne = piano.campaign_blocks.length > 0
  const supernove = piano.supernova_blocks.length > 0
  const serie = minimi || (tipi.size === 0 && !transiti && !visite && !campagne && !supernove)
  const { minimo, transito } = TINTA_DELL_EVENTO
  const voci: { se: boolean; l: Chiave; colore: string; tratto?: "dashed" }[] = [
    { se: serie || transiti, l: "research.legend.altitude", colore: serie ? minimo : transito },
    { se: serie, l: "research.legend.minimum", colore: minimo, tratto: "dashed" },
    { se: transiti, l: "research.legend.transit", colore: transito, tratto: "dashed" },
    { se: campagne, l: "research.legend.campaign", colore: TINTA_LIBERI.campagna },
    { se: supernove, l: "research.legend.supernova", colore: TINTA_LIBERI.supernova },
    { se: visite, l: "research.legend.variable", colore: TINTA_LIBERI.variabile },
    { se: tipi.has("neo"), l: "research.moving.neo", colore: TINTA_LIBERI.neo },
    { se: tipi.has("cometa"), l: "research.moving.comet", colore: TINTA_LIBERI.cometa },
    { se: Boolean(piano.moon), l: "ui.word.moon", colore: "var(--tenue)" },
  ]
  const presenti = voci.filter((v) => v.se)
  return (
    <div className="al-legenda">
      {presenti.map((v) => (
        <span key={v.l} className="al-legenda__voce">
          <i
            className="al-legenda__linea"
            data-tratto={v.tratto}
            aria-hidden="true"
            style={{ "--legenda-colore": v.colore } as CSSProperties}
          />
          {t(v.l)}
        </span>
      ))}
    </div>
  )
}

// The line of the chosen block, by what it is.
function rigaDelBlocco(b: Serie | Libero): string {
  if (b.kind === "variabile") return rigaDellaVisita(b)
  if (b.kind === "campagna" || b.kind === "supernova") return rigaDellaCampagnaMessa(b)
  return "title" in b ? rigaDelMobile(b) : rigaDellaSerie(b)
}

// The chosen block: its line, the exposure for the night, the frames, Togli dal piano.
function EditorDelBlocco({ b, fai }: { b: Serie | Libero; fai: (d: AzioneRicerca) => void }) {
  const libero = "exposure_most_s" in b
  const [scritto, setScritto] = useState<string | null>(null)
  const salva = () => {
    if (scritto === null) return
    const n = numeroScritto(scritto)
    // emptied: back to the computed one; not a number: the field shows the plan's again
    if (scritto.trim() === "" || (n !== undefined && n !== b.exposure_s))
      fai({ action: "exposure", block_id: b.id, exposure_s: n ?? null })
    setScritto(null)
  }
  return (
    <div className="al-colonna al-spazio-4 al-separato">
      <div className="al-riga al-a-capo al-tra al-spazio-4">
        <span className="al-colonna al-spazio-1">
          <b className="al-testo al-testo--medio al-testo--forte">{libero ? nomeDi(b) : b.name}</b>
          <span className="al-testo al-testo--piccolo al-testo--tenue">{rigaDelBlocco(b)}</span>
        </span>
        <a
          href="#"
          onClick={gesto(() => fai({ action: "remove", block_id: b.id }))}
          className="al-bottone al-bottone--testo"
        >
          {t("plan.remove")}
        </a>
      </div>
      <div className="al-riga al-a-capo al-spazio-4">
        <label className="al-riga al-spazio-2 al-testo al-testo--testo">
          {t("research.exposure")}{" "}
          <input
            value={scritto ?? numeroNelCampo(b.exposure_s)}
            onChange={(e) => setScritto(e.target.value.slice(0, 6))}
            onBlur={salva}
            onKeyDown={(e) => {
              if (e.key === "Enter") e.currentTarget.blur()
            }}
            inputMode="decimal"
            aria-label={t("research.exposure.aria", { nome: b.name })}
            className="al-campo al-campo--numero"
          />{" "}
          {t("settings.night.unit.s")}
        </label>
        <span className="al-testo al-testo--testo">{frameDellaSerie(b)}</span>
      </div>
      <span className="al-testo al-testo--nota al-testo--tenue">{origineDellaPosa(b)}</span>
      <span className="al-testo al-testo--nota al-testo--tenue">{filtriNelRapporto(b)}</span>
      {libero && (
        <span className="al-testo al-testo--nota al-testo--tenue">{massimoDellaPosa(b)}</span>
      )}
    </div>
  )
}

/** "8 h 35 pianificate su 11 h 35 di buio", how N.I.N.A. reads it, when the plugin asked. */
export function RicercaPerNina({ piano }: { piano: PianoRicerca }) {
  const tot = piano.totals
  return (
    <Carta formato="desktop" gap="s-3" etichetta={t("research.nina.label")}>
      <span className="al-riga al-riga--base al-spazio-3">
        <span className="al-testo al-testo--numero-grande">
          {tot.planned_s ? oreEMinuti(tot.planned_s) : t("plan.totals.none")}
        </span>
        {tot.planned_s > 0 && (
          <span className="al-testo al-testo--piccolo al-testo--tenue">
            {t("research.total", { buio: oreEMinuti(tot.dark_s) })}
          </span>
        )}
      </span>
      <div className="al-riga al-a-capo al-tra al-spazio-3">
        <span className="al-testo al-testo--piccolo al-testo--tenue">{t("research.nina")}</span>
        {piano.requested_at && (
          <Pillola
            esito="buona"
            testo={t("plan.asked", { ora: oraDelSito(piano.requested_at) })}
            dimensione="piccola"
          />
        )}
      </div>
      {piano.changed_after_request && (
        <span className="al-piano__cambiato" aria-live="polite">
          <b aria-hidden="true">!</b> {t("plan.changed")}
        </span>
      )}
    </Carta>
  )
}
