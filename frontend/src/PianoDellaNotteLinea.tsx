import { type DragEvent, useRef, useState } from "react"
import { useNavigate } from "react-router"

import type { PianoPagina } from "./api/pianoDellaNotte"
import { Avviso } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { gesto } from "./componenti/gesto"
import { Pillola } from "./componenti/Pillola"
import { elencoDeiDati } from "./datiDelPiano"
import { giornoEMese, numero, t } from "./i18n"
import { BloccoDelPiano, EditorDelBlocco, Strato } from "./PianoDellaNotteBlocco"
import { PASSO_MIN } from "./PianoDellaNotteTrascina"
import {
  conflittiDelPiano,
  daA,
  minutiDellAsse,
  type Proposta,
  RIFIUTO,
  AGGIUNTA,
  RIPRESA,
  rigaDellaParte,
  spostaIso,
  titoloDellaParte,
  type Asse,
  type Fai,
} from "./PianoDellaNotteDati"
import { TRASCINATA } from "./PianoDellaNotteProposte"
import { TracciaDellaNotte } from "./PianoDellaNotteTraccia"

/**
 * "La notte" (board v100): the timeline from the app's night chart axis, with the Sun's bands,
 * the "adesso" line, the Moon dashed where it counts and the shooting strip under it, the Meteo
 * row, the dashed start, changes and closing, and the blocks; Annulla, Rifai, Completa; the
 * legend, the times to write, the conflicts, the editor.
 */
export function PianoDellaNotteLinea({
  piano,
  fai,
  occupato,
  trascinata,
  setup,
  rifiuto,
}: {
  piano: PianoPagina
  fai: Fai
  occupato: boolean
  /** The proposal being dragged from "Cosa si fa stanotte": its ghost on the track. */
  trascinata: Proposta | null
  /** The plan's setup, as the dropdown names it; empty without one. */
  setup: string
  /** The code of the last refused action, null when none was; those of "Aggiungi" are said
   * by the proposal asked. */
  rifiuto: string | null
}) {
  const [scelto, setScelto] = useState<string | null>(null)
  const blocco = piano.blocks.find((b) => b.id === scelto) ?? null
  return (
    <Carta formato="desktop" padding="s-6 s-6" gap="s-4" etichetta={t("plan.timeline.label")}>
      <TestaDellaLinea
        piano={piano}
        gesti={(action) => fai({ action })}
        occupato={occupato}
        setup={setup}
        come={t("plan.help")}
      />
      {piano.axis ? (
        <Traccia
          piano={piano}
          asse={piano.axis}
          fai={fai}
          scelto={scelto}
          scegli={setScelto}
          trascinata={trascinata}
        />
      ) : (
        <span className="al-testo al-testo--testo al-testo--tenue">{t("plan.noDark")}</span>
      )}
      <Legenda piano={piano} />
      <AvvioEChiusura piano={piano} />
      <TempiMancanti piano={piano} setup={setup} />
      <Conflitti piano={piano} scegli={setScelto} />
      {rifiuto !== null && !AGGIUNTA[rifiuto] && (
        <Avviso
          tipo="riga"
          segno="!"
          titolo={t(RIFIUTO[rifiuto] ?? "plan.refused", {
            min: numero(piano.rounds_min),
            max: numero(piano.rounds_max),
          })}
        />
      )}
      {blocco && (
        <EditorDelBlocco
          b={blocco}
          fai={fai}
          chiudi={() => setScelto(null)}
          minimo={piano.rounds_min}
          massimo={piano.rounds_max}
        />
      )}
    </Carta>
  )
}

/** Title, night, Annulla, Rifai il piano, Completa il piano, and how the plan places: the same
 *  head on the Deep sky and the Ricerca timeline. */
export function TestaDellaLinea({
  piano,
  gesti,
  occupato,
  setup,
  come,
}: {
  piano: Pick<PianoPagina, "can_compose" | "revertible" | "night">
  gesti: (azione: "revert" | "redo" | "complete") => void
  occupato: boolean
  /** The setup named in the subtitle (board v100 `notteT`); empty without one. */
  setup: string
  /** The line under the title: the rule the plan places by. */
  come: string
}) {
  const puo = piano.can_compose && !occupato
  return (
    <div className="al-colonna al-spazio-2">
      <div className="al-comune__riga-66">
        <span className="al-riga al-riga--base al-a-capo al-spazio-3 al-riducibile">
          <span className="al-testo al-testo--grande al-testo--forte">{t("plan.timeline")}</span>
          <span className="al-finestra__sottotitolo">
            {giornoEMese(piano.night)}
            {setup && ` \u{00b7} ${setup}`}
          </span>
        </span>
        <span className="al-riga al-a-capo al-spazio-3 al-a-destra">
          {piano.revertible && (
            <a
              href="#"
              onClick={gesto(() => gesti("revert"))}
              className="al-bottone al-bottone--testo al-bottone--piccolo al-bottone--blocco al-bottone--a-sinistra al-piano__blocco-13"
            >
              {t("selection.undo")}
            </a>
          )}
          <a
            href="#"
            onClick={gesto(puo ? () => gesti("redo") : undefined)}
            aria-disabled={!puo}
            className="al-bottone al-bottone--contorno al-bottone--piccolo al-bottone--blocco al-bottone--a-sinistra"
          >
            {t("plan.redo")}
          </a>
          <a
            href="#"
            onClick={gesto(puo ? () => gesti("complete") : undefined)}
            aria-disabled={!puo}
            className={`al-bottone ${puo ? "al-bottone--pieno" : "al-bottone--tenue"} al-bottone--piccolo al-bottone--blocco al-bottone--a-sinistra`}
          >
            {t("plan.complete")}
          </a>
        </span>
      </div>
      <span className="al-testo al-testo--nota al-testo--tenue">{come}</span>
    </div>
  )
}

// "Avvio 21:30 / raffreddamento" and "Chiusura 00:00 / park" under the timeline, when the plan
// has blocks (board v100: an empty plan has neither).
function AvvioEChiusura({ piano }: { piano: PianoPagina }) {
  const righe = piano.parts.filter((p) => p.kind !== "change")
  if (righe.length === 0 || piano.blocks.length === 0) return null
  return (
    <div className="al-piano__colonna-17 al-testo al-testo--piccolo">
      {righe.map((p) => (
        <span key={p.kind} className="al-riga al-spazio-3">
          <span className="al-piano__blocco-25" aria-hidden="true" />
          {rigaDellaParte(p)}
        </span>
      ))}
    </div>
  )
}

// "x 2 conflitti" and each one with its block: a click opens the block.
function Conflitti({ piano, scegli }: { piano: PianoPagina; scegli: (id: string) => void }) {
  const conflitti = conflittiDelPiano(piano.blocks)
  if (conflitti.length === 0) return null
  const n = conflitti.length
  return (
    <div className="al-piano__colonna-18" aria-live="polite">
      <b className="al-piano__testo-25">
        ✕{/* glifo-ok: segno della tavola */}{" "}
        {n === 1 ? t("plan.conflicts.one") : t("plan.conflicts.n", { n: numero(n) })}
      </b>
      {conflitti.map((c, i) => (
        <a
          key={`${c.b.id}${i}`}
          className="al-testo al-testo--piccolo"
          href="#"
          onClick={gesto(() => scegli(c.b.id))}
        >
          <b className="al-testo al-testo--forte">{c.b.name}</b>
          {" \u{00b7} "}
          {c.s}
        </a>
      ))}
    </div>
  )
}

// Where a pointer over the track falls, on the five-minute grid of the axis.
function inizioSotto(e: DragEvent, traccia: HTMLDivElement, asse: Asse): string {
  const r = traccia.getBoundingClientRect()
  const min = ((e.clientX - r.left) / (r.width || 1)) * minutiDellAsse(asse)
  return spostaIso(asse.start, Math.round(min / PASSO_MIN) * PASSO_MIN)
}

// The track with the plan's row: the dashed parts, the ghost of a dragged proposal, the blocks.
function Traccia({
  piano,
  asse,
  fai,
  scelto,
  scegli,
  trascinata,
}: {
  piano: PianoPagina
  asse: Asse
  fai: Fai
  scelto: string | null
  scegli: (id: string | null) => void
  trascinata: Proposta | null
}) {
  const traccia = useRef<HTMLDivElement>(null)
  const [fantasma, setFantasma] = useState<string | null>(null)
  const larga = () => traccia.current?.getBoundingClientRect().width ?? 1
  const sopra = (e: DragEvent) => {
    if (!e.dataTransfer.types.includes(TRASCINATA) || !traccia.current) return
    e.preventDefault()
    setFantasma(inizioSotto(e, traccia.current, asse))
  }
  const cade = (e: DragEvent) => {
    setFantasma(null)
    const id = Number(e.dataTransfer.getData(TRASCINATA))
    const p = piano.proposals.find((x) => x.project_id === id)
    if (!p || !traccia.current) return
    e.preventDefault()
    const start = inizioSotto(e, traccia.current, asse)
    fai({ action: "put", project_id: id, panel: 0, start, end: spostaIso(start, p.drop_s / 60) })
  }
  return (
    <TracciaDellaNotte
      piano={piano}
      asse={asse}
      rif={traccia}
      gesti={{ onDragOver: sopra, onDragLeave: () => setFantasma(null), onDrop: cade }}
    >
      <Parti piano={piano} asse={asse} />
      {fantasma && trascinata && (
        <Strato
          className="al-piano__strato-12"
          aria-hidden="true"
          da={fantasma}
          a={spostaIso(fantasma, trascinata.drop_s / 60)}
          su={asse}
        />
      )}
      {piano.blocks.map((b) => (
        <BloccoDelPiano
          key={b.id}
          b={b}
          asse={asse}
          larga={larga}
          scelto={scelto === b.id}
          scegli={() => scegli(scelto === b.id ? null : b.id)}
          fai={fai}
        />
      ))}
      {piano.blocks.length === 0 && (
        <span className="al-piano__strato-20 al-testo al-testo--testo al-testo--tenue">
          {t("plan.empty")}
        </span>
      )}
    </TracciaDellaNotte>
  )
}

// The dashed start, changes and closing, with their steps on hover; a change sits lower.
function Parti({ piano, asse }: { piano: PianoPagina; asse: Asse }) {
  return piano.parts
    .filter((p) => p.written)
    .map((p) => {
      const titolo = titoloDellaParte(p)
      return (
        <Strato
          key={`${p.kind}${p.start}`}
          className="al-piano__strato-11"
          role="img"
          aria-label={titolo}
          title={titolo}
          da={p.start}
          a={p.end}
          su={asse}
          top={p.kind === "change" ? "var(--z-10)" : "0"}
        />
      )
    })
}

// One line of the legend: its swatch by `data-k`, its words.
function Voce({ k, testo }: { k: string; testo: string }) {
  return (
    <span className="al-comune__riga-65">
      <span className="al-piano__blocco-24" data-k={k} aria-hidden="true" />
      {testo}
    </span>
  )
}

// Under the timeline: the dark, the Moon, the shooting strip, the dashed parts, the pause
// before the meridian (board v100 `legenda`).
function Legenda({ piano }: { piano: PianoPagina }) {
  const buio = piano.sky_bands.filter((f) => f.kind === "dark")
  const primo = buio[0]
  const ultimo = buio[buio.length - 1]
  const conta = piano.moon?.track.some((p) => p.counts) ?? false
  const tipi = (["broad", "marginal", "narrow"] as const).filter((k) =>
    piano.shooting.some((s) => s.kind === k),
  )
  const pausa = piano.blocks.some((b) => b.flip && b.transit && b.flip.start < b.transit)
  return (
    <div className="al-piano__riga-39 al-testo al-testo--nota al-testo--tenue">
      {primo && ultimo ? (
        <Voce
          k="buio"
          testo={t("plan.legend.dark", { ore: daA(primo.starts_at, ultimo.ends_at) })}
        />
      ) : (
        <Voce k="vuoto" testo={t("plan.legend.noDark")} />
      )}
      {piano.moon && <Voce k="luna" testo={t(conta ? "plan.legend.moon" : "ui.word.moon")} />}
      {tipi.map((k) => (
        <Voce key={k} k={RIPRESA[k].k} testo={t(RIPRESA[k].parola)} />
      ))}
      {/* every state, empty plan and no dark too (board v100 `leg`) */}
      <Voce
        k="parti"
        testo={t(piano.totals.flat ? "plan.legend.partsFlat" : "plan.legend.parts")}
      />
      {pausa && <Voce k="pausa" testo={t("plan.legend.pause")} />}
    </div>
  )
}

/** "Scrivi i tempi di {setup} in Impostazioni: ...": a part without its time is not drawn. */
export function TempiMancanti({
  piano,
  setup,
}: {
  piano: Pick<PianoPagina, "missing_times" | "setup_id">
  setup: string
}) {
  const vai = useNavigate()
  if (piano.missing_times.length === 0) return null
  const elenco = elencoDeiDati(piano.missing_times.map((what) => ({ what, position: null })))
  // Impostazioni > N.I.N.A., the card of this setup's night (Marco 21/12)
  const dove = `/impostazioni/nina${piano.setup_id == null ? "" : `?setup=${piano.setup_id}`}`
  return (
    <span className="al-piano__riga-41 al-testo al-testo--piccolo">
      <Pillola forma="segno" esito="mancante" />
      <span className="al-comune__testo-14">{t("plan.times.missing", { setup, elenco })}</span>
      <a
        className="al-testo al-testo--forte al-testo--di-fila"
        href={dove}
        onClick={gesto(() => void vai(dove))}
      >
        {t("plan.times.where")}
      </a>
    </span>
  )
}
