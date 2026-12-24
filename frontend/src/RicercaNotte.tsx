import { type CSSProperties, type KeyboardEvent, useState } from "react"

import type { AzioneRicerca, PianoRicerca, Serie } from "./api/ricerca"
import { Avviso } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { gesto } from "./componenti/gesto"
import { Icona } from "./componenti/Icona"
import { Pillola } from "./componenti/Pillola"
import { type Chiave, numero, numeroNelCampo, oraDelSito, oreEMinuti, t } from "./i18n"
import {
  type Asse,
  curvaDelBlocco,
  larghezza,
  percento,
  quota,
  RIFIUTO,
} from "./PianoDellaNotteDati"
import { TempiMancanti, TestaDellaLinea } from "./PianoDellaNotteLinea"
import { TracciaDellaNotte } from "./PianoDellaNotteTraccia"
import { origineDellaPosa, frameDellaSerie, RIFIUTO_RICERCA, rigaDellaSerie } from "./RicercaDati"
import { numeroScritto } from "./scritto"

// [T] Ricerca 24/12 `BLU`: the eclipsing binaries' tint
const TINTA_DELLA_SERIE = "var(--tipo-ecl)"
// [T] Ricerca 24/12 `alt`: percent of the block per degree, the curve stays under the words
const SCALA_ALTEZZA = 0.7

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
  rifiuto,
}: {
  piano: PianoRicerca
  fai: (d: AzioneRicerca) => void
  occupato: boolean
  setup: string
  /** The code of the last refused action, null when none was. */
  rifiuto: string | null
}) {
  const [scelto, setScelto] = useState<string | null>(null)
  // the board opens on a series: the first one, until another is chosen
  const serie = piano.blocks.find((b) => b.id === scelto) ?? piano.blocks[0]
  return (
    <Carta formato="desktop" gap="s-4" etichetta={t("plan.timeline.label")}>
      <TestaDellaLinea
        piano={piano}
        gesti={(action) => fai({ action })}
        occupato={occupato}
        setup={setup}
        come={t("research.timeline.how")}
      />
      {piano.axis ? (
        <TracciaDellaNotte piano={piano} asse={piano.axis} strisce={false}>
          {piano.blocks.map((b) => (
            <BloccoDellaSerie
              key={b.id}
              b={b}
              asse={piano.axis as Asse}
              scelto={b.id === serie?.id}
              scegli={() => setScelto(b.id)}
              togli={() => fai({ action: "remove", block_id: b.id })}
            />
          ))}
          {piano.blocks.length === 0 && (
            <span className="al-piano__strato-20 al-testo al-testo--testo al-testo--tenue">
              {t("research.none")}
            </span>
          )}
        </TracciaDellaNotte>
      ) : (
        <span className="al-testo al-testo--testo al-testo--tenue">{t("plan.noDark")}</span>
      )}
      <LegendaDellaRicerca luna={piano.moon !== null} />
      <TempiMancanti piano={piano} setup={setup} />
      {piano.dropped > 0 && (
        <Avviso
          tipo="riga"
          segno="!"
          titolo={
            piano.dropped === 1
              ? t("research.dropped.one")
              : t("research.dropped", { n: numero(piano.dropped) })
          }
        />
      )}
      {rifiuto !== null && (
        <Avviso
          tipo="riga"
          segno="!"
          titolo={t(RIFIUTO_RICERCA[rifiuto] ?? RIFIUTO[rifiuto] ?? "plan.refused")}
        />
      )}
      {serie && <EditorDellaSerie key={serie.id} b={serie} fai={fai} />}
    </Carta>
  )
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
  const ora = oraDelSito(b.minimum)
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
    <div
      className="al-piano__strato-13 al-interno"
      role="button"
      tabIndex={0}
      aria-label={t("research.block.aria", {
        nome: b.name,
        ora,
        da: oraDelSito(b.start),
        a: oraDelSito(b.end),
      })}
      aria-pressed={scelto}
      onClick={scegli}
      onKeyDown={tasto}
      style={
        {
          "--piano-l": percento(quota(b.start, asse)),
          "--piano-w": percento(larghezza(b.start, b.end, asse)),
          "--piano-colore": TINTA_DELLA_SERIE,
        } as CSSProperties
      }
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
          style={{ "--curva-colore": TINTA_DELLA_SERIE } as CSSProperties}
        />
        <path
          d={`M${minimo} 48V100`}
          fill="none"
          stroke={TINTA_DELLA_SERIE}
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
        <span className="al-testo al-testo--nota al-testo--una-riga">
          {t("research.block.minimum", { ora })}
        </span>
      </div>
    </div>
  )
}

// The three lines of the track: the star's altitude, the predicted minimum, the Moon.
function LegendaDellaRicerca({ luna }: { luna: boolean }) {
  const voci: { l: Chiave; colore: string; tratto?: "dashed" }[] = [
    { l: "research.legend.altitude", colore: TINTA_DELLA_SERIE },
    { l: "research.legend.minimum", colore: TINTA_DELLA_SERIE, tratto: "dashed" },
    ...(luna ? [{ l: "ui.word.moon", colore: "var(--tenue)" } as const] : []),
  ]
  return (
    <div className="al-legenda">
      {voci.map((v) => (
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

// The chosen series: its line, the exposure for the night, the frames, Togli dal piano.
function EditorDellaSerie({ b, fai }: { b: Serie; fai: (d: AzioneRicerca) => void }) {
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
          <b className="al-testo al-testo--medio al-testo--forte">{b.name}</b>
          <span className="al-testo al-testo--piccolo al-testo--tenue">{rigaDellaSerie(b)}</span>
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
