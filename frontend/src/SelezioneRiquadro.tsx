/**
 * **Il frame** della Selezione (tavola v139, `al-conf__fin`): quale frame, i suoi passi avanti e
 * indietro, Scarta e Tieni, il suo stato col perche' e le misure col giudizio di ogni riga. Senza
 * l'anteprima del frame (ADR 0051, `SelezioneAnteprima`) o il perche' non c'e'.
 */
import { useEffect, useRef, useState } from "react"

import { Pillola } from "./componenti/Pillola"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { gesto } from "./componenti/gesto"
import type { Ingrandimento } from "./componenti/VistaFrame"
import {
  EsitoDelFrame,
  Nota,
  Quadro,
  SchermoIntero,
  usePrecarica,
  vistaDi,
} from "./SelezioneAnteprima"
import { type Chiave, decimali, giornoDelMese, numero, oraDelSito, t, maiuscola } from "./i18n"
import {
  type FrameG,
  type Gruppo,
  PILLOLA_GIUDIZIO,
  type Regola,
  type Stato,
  CLASSE_STATO,
  SEGNO_STATO,
  giudizioDi,
  motiviCheScartano,
  nomeMisura,
  statoDi,
  valore,
} from "./SelezioneDati"

// blink speeds in seconds per frame, cycled by the speed button
const VELOCITA = [0.1, 0.3, 0.5, 1, 2] as const // [D tavola v82: blink 0,1 \u00b7 0,3 \u00b7 0,5 \u00b7 1 \u00b7 2 s]

/** Il sottotitolo dello stato (tavola, `ST`): perche' e' cosi'. */
function sottoDi(
  f: FrameG,
  k: Stato,
  regole: Regola[],
  arcsec: boolean,
  cartella: string | null,
): string {
  const scia = (f.values.trails ?? 0) > 0
  const scieAccese = regole.find((r) => r.measure === "trails")?.enabled ?? false
  if (k === "aside") return cartella ?? ""
  if (k === "discardByHand") return scia ? t("selection.state.trail") : ""
  if (k === "keptByHand") {
    const m = motiviCheScartano(f, arcsec)
    return m.length ? t("selection.state.wouldDiscard", { motivi: m.join(" \u00b7 ") }) : ""
  }
  if (k === "notMeasured") return t("selection.state.measuring")
  if (k === "discard") return motiviCheScartano(f, arcsec).join(" \u00b7 ")
  return scia && !scieAccese ? t("selection.state.trailOff") : ""
}

// play/stop blink through the frames, with a button cycling the speed
function Gioca({ avanti }: { avanti: () => boolean }) {
  const [va, setVa] = useState(false)
  const [vel, setVel] = useState<number>(0.5)
  const passo = useRef(avanti)
  passo.current = avanti
  useEffect(() => {
    if (!va) return undefined
    const id = window.setInterval(() => {
      if (!passo.current()) setVa(false)
    }, vel * 1000)
    return () => window.clearInterval(id)
  }, [va, vel])
  const scritta = `${decimali(vel, vel < 1 ? 1 : 0)} s`
  const aria = t("selection.frame.speed", { v: scritta })
  return (
    <>
      <button
        type="button"
        className="al-bottone al-sel__tondo-6 al-testo al-testo--medio al-testo--pieno"
        onClick={() => setVa(!va)}
        aria-pressed={va ? "true" : "false"}
        aria-label={t(va ? "selection.frame.stop" : "selection.frame.play")}
        title={t(va ? "selection.frame.stop" : "selection.frame.play")}
      >
        {va ? "\u275a\u275a" : "\u25b6"}
      </button>
      <a
        href="#"
        onClick={gesto(() =>
          setVel(
            VELOCITA[(VELOCITA.indexOf(vel as (typeof VELOCITA)[number]) + 1) % VELOCITA.length] ??
              0.5,
          ),
        )}
        aria-label={aria}
        title={aria}
        className="al-tendina al-sel2__riga-1"
      >
        {scritta}
        <span className="al-testo al-testo--nota al-testo--tenue" aria-hidden="true">
          {"\u21bb"}
        </span>
      </a>
    </>
  )
}

// one frame of the selection: preview with stretch and blink, state, rule verdicts, keep/discard
export function IlFrame({
  f,
  dopo,
  i,
  n,
  gruppo,
  regole,
  formula,
  cartella,
  tel,
  vai,
  scarta,
  tieni,
  alleSoglie,
  riporta,
  giro,
}: {
  f: FrameG
  /** Il frame dopo: la sua foto si legge prima, per il blink. */
  dopo: FrameG | undefined
  /** Quando i frame sono stati letti: a ogni lettura le foto si richiedono (304 se uguali). */
  giro: number
  /** La posizione fra i frame a schermo, da zero. */
  i: number
  n: number
  gruppo: Gruppo
  regole: Regola[]
  /** La formula accesa del gruppo; null se spenta o assente. */
  formula: boolean
  /** In "scartate", la cartella dove sta. */
  cartella: string | null
  tel: boolean
  /** Un frame avanti o indietro; false quando non ce n'e'. */
  vai: (d: number) => boolean
  scarta: () => void
  tieni: () => void
  alleSoglie: () => void
  riporta: () => void
}) {
  const [zoom, setZoom] = useState<Ingrandimento>("intero")
  const [uguale, setUguale] = useState(true)
  const [schermo, setSchermo] = useState(false)
  const k = statoDi(f)
  const filtro = gruppo.filter_name ?? t("filters.none")
  const giu = k === "discard" || k === "discardByHand"
  const su = k === "kept" || k === "keptByHand"
  const ko = giu ? "selection.state.discard" : "selection.frame.discard"
  const ok: Chiave =
    k === "discard"
      ? "selection.frame.keepAnyway"
      : su
        ? "selection.state.kept"
        : "selection.frame.keep"
  const extra: { l: Chiave; on: () => void } | null = tel
    ? null
    : k === "aside"
      ? { l: "selection.frame.returnOne", on: riporta }
      : k === "keptByHand"
        ? { l: "selection.frame.toRules", on: alleSoglie }
        : null
  const sub = [
    f.night ? giornoDelMese(f.night) : "",
    f.start ? oraDelSito(f.start) : "",
    `${gruppo.object_name} ${filtro}`,
    gruppo.exposure_s === null ? "" : `${numero(gruppo.exposure_s)} s`,
    gruppo.gain === null ? "" : t("selection.combo.gain", { g: String(gruppo.gain) }),
    gruppo.setup_name ?? "",
  ].filter(Boolean)
  const parola = sottoDi(f, k, regole, gruppo.arcsec, cartella)
  const formulaVera = f.verdicts.some((v) => v.rule === "formula")
  const formato = tel ? "telefono" : "desktop"
  const p = f.preview
  // the 3 x 3 sheet and the centre exist on the frame's own stretch only (ADR 0051, Marco 1/12)
  const scegliZoom = (z: Ingrandimento) => {
    setZoom(z)
    if (z !== "intero") setUguale(false)
  }
  const scegliUguale = (u: boolean) => {
    setUguale(u)
    if (u) setZoom("intero")
  }
  usePrecarica(dopo?.id ?? null, vistaDi(zoom, uguale), dopo?.preview ?? null, giro)
  const nota =
    p.state === "later"
      ? t("selection.frame.noImage")
      : p.state === "none"
        ? t("selection.frame.none", {
            motivo: t(`selection.frame.none.${p.reason ?? "unreadable"}` as Chiave),
          })
        : uguale && zoom === "intero" && p.same !== "ready"
          ? t("selection.frame.sameLater")
          : null
  return (
    <div className="al-conf__fin" role="region" aria-label={t("shot.section")}>
      <div className="al-riga al-tra al-spazio-3">
        <button
          type="button"
          onClick={() => vai(-1)}
          aria-label={t("shot.prev")}
          className="al-bottone al-bottone--tenue al-bottone--icona"
        >
          {"\u2039"}
        </button>
        <span className="al-testo al-testo--piccolo al-testo--tenue">
          {t("selection.frame.position", { i: numero(i + 1), n: numero(n), filtro })}
        </span>
        <button
          type="button"
          onClick={() => vai(1)}
          aria-label={t("shot.next")}
          className="al-bottone al-bottone--tenue al-bottone--icona"
        >
          {"\u203a"}
        </button>
      </div>
      {nota ? (
        <Nota testo={nota} />
      ) : (
        <Quadro
          id={f.id}
          nome={f.name ?? ""}
          p={p}
          giro={giro}
          zoom={zoom}
          setZoom={scegliZoom}
          uguale={uguale}
          vai={vai}
          schermo={() => setSchermo(true)}
        />
      )}
      <div className="al-riga al-centra al-spazio-4">
        {!tel && (
          <EsitoDelFrame
            ko={{
              p: giu,
              l: maiuscola(t(ko)),
              on: () => k !== "aside" && k !== "discardByHand" && scarta(),
            }}
            ok={{ p: su, l: maiuscola(t(ok)), on: () => k !== "aside" && k !== "kept" && tieni() }}
          />
        )}
        <Gioca avanti={() => vai(1)} />
      </div>
      {extra && (
        <button
          type="button"
          onClick={extra.on}
          className="al-bottone al-bottone--testo al-sel__blocco-10"
        >
          {t(extra.l)}
        </button>
      )}
      {p.state === "ready" && (
        <>
          <PillolaScelta
            classe="al-scelta--sottili"
            forma="segmentato"
            ruolo="radio"
            misura="piccola"
            allinea="inizio"
            etichetta={t("selection.stretch")}
            formato={formato}
            opzioni={[
              { l: t("selection.stretch.same"), sel: uguale, on: () => scegliUguale(true) },
              { l: t("selection.stretch.own"), sel: !uguale, on: () => scegliUguale(false) },
            ]}
          />
          <span className="al-sel__testo-19 al-testo al-testo--nota al-testo--tenue">
            {t(uguale ? "selection.stretch.same.note" : "selection.stretch.own.note")}
          </span>
        </>
      )}
      {schermo && (
        <SchermoIntero
          id={f.id}
          nome={f.name ?? ""}
          sotto={`${sub.join(" \u00b7 ")} \u00b7 ${t(`selection.state.${k}` as Chiave)}`}
          pos={t("selection.frame.position", { i: numero(i + 1), n: numero(n), filtro })}
          p={p}
          nota={nota}
          giro={giro}
          zoom={zoom}
          setZoom={scegliZoom}
          uguale={uguale}
          tel={tel}
          formato={formato}
          vai={vai}
          scarta={() => k !== "aside" && k !== "discardByHand" && scarta()}
          tieni={() => k !== "aside" && k !== "kept" && tieni()}
          ko={{ p: giu, l: maiuscola(t(ko)) }}
          ok={{ p: su, l: maiuscola(t(ok)) }}
          chiudi={() => setSchermo(false)}
        />
      )}
      <div className="al-colonna al-spazio-1 al-riducibile">
        <b className="al-testo al-testo--testo al-testo--forte">{f.name ?? ""}</b>
        <span className="al-testo al-testo--nota al-testo--tenue">{sub.join(" \u00b7 ")}</span>
      </div>
      <span className="al-riga al-riga--in-alto al-spazio-3 al-testo al-testo--testo al-testo--forte">
        <span aria-hidden="true" className={`al-segno ${CLASSE_STATO[k]}`}>
          {SEGNO_STATO[k]}
        </span>
        <span className="al-sel__colonna-14">
          <span>{t(`selection.state.${k}` as Chiave)}</span>
          {parola && <span className="al-testo al-testo--nota al-testo--tenue">{parola}</span>}
        </span>
      </span>
      <div className="al-sel__griglia-2 al-testo al-testo--piccolo">
        {regole.map((r) => {
          const v = f.values[r.measure]
          const g = giudizioDi(f, r)
          const p = g ? PILLOLA_GIUDIZIO[g] : null
          return (
            <Riga
              key={r.measure}
              nome={nomeMisura(r.measure)}
              v={v === undefined ? "\u2014" : valore(r.measure, v, gruppo.arcsec)}
              es={p?.es ?? "spenta"}
              s={p?.s ?? ""}
              testo={p ? t(p.t) : ""}
            />
          )
        })}
        {formula && (
          <Riga
            nome={t("selection.formula")}
            v={
              f.state === "not_measured"
                ? "\u2014"
                : t(formulaVera ? "selection.formula.true" : "selection.formula.false")
            }
            es={f.state === "not_measured" ? "spenta" : formulaVera ? "no" : "buona"}
            s={f.state === "not_measured" ? "" : formulaVera ? "\u2715" : "\u2713"}
            testo={
              f.state === "not_measured"
                ? ""
                : t(formulaVera ? "selection.verdict.out" : "selection.verdict.in")
            }
          />
        )}
      </div>
    </div>
  )
}

// a frame's measure row: name, value and the rule's verdict pill
function Riga({
  nome,
  v,
  es,
  s,
  testo,
}: {
  nome: string
  v: string
  es: "buona" | "avviso" | "no" | "spenta"
  s: string
  testo: string
}) {
  return (
    <>
      <span>{nome}</span>
      <b className="al-sel__testo-22 al-testo al-testo--forte">{v}</b>
      <Pillola esito={es} segno={s} testo={testo} classe="al-sel__pillola-1" />
    </>
  )
}

/** Sul telefono, al posto dei gesti: le righe accese e quanti scartano (tavola, `TS`). */
export function SoglieApplicate({ regole, arcsec }: { regole: Regola[]; arcsec: boolean }) {
  return (
    <div className="al-colonna al-spazio-2 al-separato">
      <b className="al-testo al-testo--testo al-testo--forte">{t("selection.applied")}</b>
      {regole
        .filter((r) => r.enabled)
        .map((r) => (
          <span key={r.measure} className="al-riga al-tra al-spazio-3 al-testo al-testo--piccolo">
            <span>{`${nomeMisura(r.measure)} ${r.comparison.replace(">=", "\u2265").replace("<=", "\u2264")} ${r.bound === null ? "" : valore(r.measure, r.bound, arcsec)}`}</span>
            <b className="al-testo al-testo--forte">
              {r.silent
                ? t("selection.rules.count.silent")
                : t("selection.rules.count", { n: numero(r.discards) })}
            </b>
          </span>
        ))}
      <span className="al-testo al-testo--nota al-testo--tenue">
        {t("selection.applied.fromComputer")}
      </span>
    </div>
  )
}
