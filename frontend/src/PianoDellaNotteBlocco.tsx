import {
  type CSSProperties,
  type HTMLAttributes,
  type KeyboardEvent,
  type PointerEvent,
  useState,
} from "react"

import { coloreDelFiltro } from "./componenti/BarraFiltri"
import { quote } from "./componenti/formato"
import { gesto } from "./componenti/gesto"
import { IconaATratto } from "./componenti/IconaATratto"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { numero, oraDelSito, oreEMinuti, t } from "./i18n"
import {
  type Blocco,
  coloreDelProgetto,
  conflitto,
  contoDelBlocco,
  curvaDelBlocco,
  daA,
  filtriDelBlocco,
  larghezza,
  minutiDellAsse,
  nomeDelFiltro,
  percento,
  perche,
  posto,
  quota,
  spostaIso,
  type Asse,
  type Fai,
} from "./PianoDellaNotteDati"
import { ICONA_DEEP_SKY } from "./PianoDellaNotteProposte"

// What the pointer holds: the block, its left edge, its right edge.
type Presa = "m" | "l" | "r"

/** The night's grid: drags and keys move by five minutes (piano-della-notte.md, NightSky). */
export const PASSO_MIN = 5
// [T] Piano della notte v100 `key`: Shift moves by fifteen minutes, three steps of the grid
const PASSO_LUNGO_MIN = 3 * PASSO_MIN
// [T] v100 `largo` 9% crushed a 1 h 35 block on the 1440 desktop; 12% of the 760 px track holds
// icon, wrapped name and duration. Narrower blocks show icon and name
const LARGO_PCT = 12
// [T] Piano della notte v100 `mark`: a block of two hours or more says "transita" before the hour
const TRANSITA_S = 2 * 3600

// The block's span after a drag of `m` minutes, by the handle held.
function spanDopo(b: Blocco, presa: Presa, m: number): { start: string; end: string } {
  return {
    start: presa === "r" ? b.start : spostaIso(b.start, m),
    end: presa === "l" ? b.end : spostaIso(b.end, m),
  }
}

/**
 * A block on the timeline (board v100 `blocchi`): its place from the sheet's `--piano-l` and
 * `--piano-w`, the altitude curve, the flip zone, the transit, the why and the first conflict.
 * Dragged it moves, by its edges it stretches; keys move it, Canc takes it out.
 */
export function BloccoDelPiano({
  b,
  asse,
  larga,
  scelto,
  scegli,
  fai,
}: {
  b: Blocco
  asse: Asse
  /** The track's width in pixels, read when the drag starts. */
  larga: () => number
  scelto: boolean
  scegli: () => void
  fai: Fai
}) {
  const [drag, setDrag] = useState<{ presa: Presa; m: number } | null>(null)
  const span = drag ? spanDopo(b, drag.presa, drag.m) : b
  const w = larghezza(span.start, span.end, asse)
  const inizia = (e: PointerEvent, presa: Presa) => {
    if (e.button !== 0) return
    e.stopPropagation()
    const x0 = e.clientX
    const perPx = minutiDellAsse(asse) / larga()
    let m = 0
    setDrag({ presa, m })
    const muovi = (ev: globalThis.PointerEvent) => {
      m = Math.round(((ev.clientX - x0) * perPx) / PASSO_MIN) * PASSO_MIN
      setDrag({ presa, m })
    }
    const lascia = () => {
      window.removeEventListener("pointermove", muovi)
      window.removeEventListener("pointerup", lascia)
      setDrag(null)
      if (m === 0) {
        if (presa === "m") scegli()
        return
      }
      fai({ action: "put", block_id: b.id, ...spanDopo(b, presa, m) })
    }
    window.addEventListener("pointermove", muovi)
    window.addEventListener("pointerup", lascia)
  }
  const tasto = (e: KeyboardEvent) => {
    if (e.key === "ArrowLeft" || e.key === "ArrowRight") {
      e.preventDefault()
      const m = (e.key === "ArrowLeft" ? -1 : 1) * (e.shiftKey ? PASSO_LUNGO_MIN : PASSO_MIN)
      fai({ action: "put", block_id: b.id, ...spanDopo(b, "m", m) })
    } else if (e.key === "Delete" || e.key === "Backspace") {
      e.preventDefault()
      fai({ action: "remove", block_id: b.id })
    } else if (e.key === "Enter" || e.key === " ") {
      e.preventDefault()
      scegli()
    }
  }
  const conf = b.conflicts.map(conflitto)
  const perch = b.why.map(perche).join(" \u00b7 ")
  const filtri = filtriDelBlocco(b)
  const ore = daA(span.start, span.end)
  const colore = coloreDelProgetto(b.colour)
  return (
    <div
      className="al-piano__strato-13 al-interno"
      role="button"
      tabIndex={0}
      title={[b.name, ore, filtri, perch].filter(Boolean).join(" \u00b7 ")}
      aria-label={[`${b.name}, ${ore}, ${filtri}`, ...conf].join(". ")}
      aria-pressed={scelto}
      data-conflitto={conf.length > 0}
      data-attuale={drag !== null}
      onPointerDown={(e) => inizia(e, "m")}
      onKeyDown={tasto}
      style={
        {
          "--piano-l": percento(quota(span.start, asse)),
          "--piano-w": percento(w),
          "--piano-colore": colore,
        } as CSSProperties
      }
    >
      <DentroDelBlocco b={b} colore={colore} />
      <div className="al-piano__colonna-16">
        <span className="al-piano__riga-36">
          <span className="al-colore" style={{ "--colore": colore } as CSSProperties}>
            <IconaATratto d={ICONA_DEEP_SKY} lato={12} spessore={2} className="al-fisso" />
          </span>
          <b className="al-piano__blocco-19 al-testo al-testo--testo al-testo--forte">{b.name}</b>
          {w >= LARGO_PCT && (
            <span className="al-testo al-testo--nota al-testo--tenue al-testo--di-fila">
              {oreEMinuti(b.count.length_s)}
            </span>
          )}
        </span>
        {w >= LARGO_PCT && (
          <span className="al-testo al-testo--nota al-testo--una-riga">{filtri}</span>
        )}
        {perch && b.by_hand === false && w >= LARGO_PCT && (
          <span className="al-piano__blocco-21 al-testo al-testo--micro al-testo--tenue">
            {perch}
          </span>
        )}
        {conf[0] && (
          <span className="al-piano__riga-37">
            <span aria-hidden="true">{"\u2715"}</span>
            <span>{conf.length > 1 ? `${conf[0]} +${numero(conf.length - 1)}` : conf[0]}</span>
          </span>
        )}
        <BarraDelBlocco b={b} />
      </div>
      <span
        className="al-piano__strato-17"
        aria-hidden="true"
        onPointerDown={(e) => inizia(e, "l")}
      />
      <span
        className="al-piano__strato-18"
        aria-hidden="true"
        onPointerDown={(e) => inizia(e, "r")}
      />
    </div>
  )
}

/**
 * A board layer placed from `da` to `a` on a span (`su`): the sheet's `--piano-l` and `--piano-w`;
 * `sfondo`, `top` and `colore` are the tint, the inset and the ring when the layer takes them.
 */
export function Strato({
  da,
  a,
  su,
  sfondo,
  top,
  colore,
  ...resto
}: {
  da: string
  a: string
  su: Asse
  sfondo?: string
  top?: string
  colore?: string
} & Omit<HTMLAttributes<HTMLSpanElement>, "style">) {
  const p = posto(da, a, su)
  return (
    <span
      {...resto}
      style={
        {
          "--piano-l": p.l,
          "--piano-w": p.w,
          "--piano-sfondo": sfondo,
          "--piano-top": top,
          "--piano-bottom": top,
          "--piano-colore": colore,
        } as CSSProperties
      }
    />
  )
}

// Inside a block: the altitude curve (svg), the pause before the meridian, the flip zone, the
// transit's dashed line with its hour (board v100 `pausa`, `flip`, `tr`).
function DentroDelBlocco({ b, colore }: { b: Blocco; colore: string }) {
  const su = { start: b.start, end: b.end }
  return (
    <>
      <svg
        className="al-piano__grafico-2"
        aria-hidden="true"
        viewBox="0 0 100 100"
        preserveAspectRatio="none"
      >
        <path
          d={curvaDelBlocco(b)}
          fill="none"
          stroke={colore}
          strokeWidth="1.5"
          vectorEffect="non-scaling-stroke"
          opacity=".85"
        />
      </svg>
      {b.flip && b.transit && <ZonaDelFlip flip={b.flip} su={su} />}
      {b.transit && <Transito b={b} tr={b.transit} su={su} colore={colore} />}
    </>
  )
}

// The pause before the meridian, grey, and the flip zone, dashed, after the transit.
function ZonaDelFlip({ flip, su }: { flip: NonNullable<Blocco["flip"]>; su: Asse }) {
  return (
    <>
      {flip.start < flip.transit && (
        <Strato
          className="al-piano__strato-4"
          data-k="pausa"
          title={t("plan.legend.pause")}
          aria-hidden="true"
          da={flip.start}
          a={flip.transit}
          su={su}
        />
      )}
      <Strato
        className="al-piano__strato-15"
        title={t("plan.flip", { ore: daA(flip.transit, flip.end) })}
        aria-hidden="true"
        da={flip.transit}
        a={flip.end}
        su={su}
      />
    </>
  )
}

// The transit's dashed line in the project's tint, with its hour on the roomier side.
function Transito({ b, tr, su, colore }: { b: Blocco; tr: string; su: Asse; colore: string }) {
  const destra = quota(tr, su) > 50
  return (
    <Strato
      className="al-piano__strato-4"
      data-k="transito"
      aria-hidden="true"
      da={tr}
      a={tr}
      su={su}
      colore={colore}
    >
      <span
        className="al-piano__strato-16 al-testo al-testo--micro al-testo--pieno"
        style={
          {
            "--piano-l": destra ? "auto" : "0",
            "--piano-r": destra ? "0" : "auto",
          } as CSSProperties
        }
      >
        {b.count.length_s >= TRANSITA_S
          ? t("plan.transit", { ora: oraDelSito(tr) })
          : oraDelSito(tr)}
      </span>
    </Strato>
  )
}

// The block's filters as the board's bar: each its share of the block, in its tint.
function BarraDelBlocco({ b }: { b: Blocco }) {
  const righe = b.count.rows
  if (righe.length === 0) return null
  const parti = quote(righe.map((r) => r.length_s))
  return (
    <span className="al-piano__riga-38">
      {righe.map((r, i) => {
        const c = coloreDelFiltro(r.passband ?? undefined)
        return (
          <span
            key={`${r.filter ?? ""}${i}`}
            className="al-comune__blocco-7"
            data-vuoto={c.vuoto}
            style={{ "--piano-w": parti[i], "--piano-sfondo": c.c } as CSSProperties}
          />
        )
      })}
    </span>
  )
}

// A filter's frames per round in the block: key, name, the value.
type Giro = { k: string; l: string; v: number }

// Each filter's frames per round in the block, from its first band that shoots it.
function giriDi(b: Blocco): Giro[] {
  const visti = new Map<string, Giro>()
  for (const fascia of b.bands)
    for (const r of fascia.rows)
      if (!visti.has(r.filter_key))
        visti.set(r.filter_key, {
          k: r.filter_key,
          l: nomeDelFiltro(r.filter),
          v: r.per_round,
        })
  return [...visti.values()]
}

/** The chosen block opened (board v100 `ed`): its hours, the count, frames per round, Togli. */
export function EditorDelBlocco({
  b,
  fai,
  chiudi,
  minimo,
  massimo,
}: {
  b: Blocco
  fai: Fai
  chiudi: () => void
  /** Where the - and the + stop: the API's `rounds_min` and `rounds_max` (board v100 `giri`). */
  minimo: number
  massimo: number
}) {
  const giri = giriDi(b)
  const giro = (k: string, v: number) =>
    fai({ action: "rounds", block_id: b.id, filter_key: k, frames: v })
  return (
    <div className="al-piano__colonna-19 al-interno">
      <span className="al-riga al-a-capo al-tra al-spazio-3">
        <span className="al-riga al-riga--base al-a-capo al-spazio-3">
          <b className="al-testo al-testo--medio al-testo--forte">{b.name}</b>
          <span className="al-testo al-testo--piccolo al-testo--tenue al-testo--di-fila">
            {daA(b.start, b.end)}
            {" \u00b7 "}
            {oreEMinuti(b.count.length_s)}
          </span>
        </span>
        <span className="al-riga al-riga--estesa al-spazio-3">
          <a
            href="#"
            onClick={gesto(() => {
              fai({ action: "remove", block_id: b.id })
              chiudi()
            })}
            className="al-bottone al-bottone--contorno al-bottone--piccolo al-bottone--blocco al-bottone--a-sinistra"
          >
            {t("plan.remove")}
          </a>
          <a
            href="#"
            onClick={gesto(chiudi)}
            className="al-bottone al-bottone--contorno al-bottone--piccolo al-bottone--blocco al-bottone--a-sinistra"
          >
            {t("action.close")}
          </a>
        </span>
      </span>
      <span className="al-testo al-testo--piccolo">{contoDelBlocco(b)}</span>
      {giri.length > 1 && (
        <div className="al-piano__giro al-separato" role="group" aria-label={t("plan.rounds")}>
          <span className="al-testo al-testo--nota al-testo--tenue">{t("plan.rounds")}</span>
          <span className="al-piano__giro-filtri">
            {giri.map((g) => (
              <span key={g.k} className="al-piano__giro-filtro al-testo al-testo--testo">
                <b>{g.l}</b>
                <PillolaScelta
                  forma="contatore"
                  etichetta={g.l}
                  opzioni={[
                    {
                      l: numero(g.v),
                      meno: g.v > minimo ? () => giro(g.k, g.v - 1) : undefined,
                      piu: g.v < massimo ? () => giro(g.k, g.v + 1) : undefined,
                      menoL: t("plan.rounds.less", { f: g.l }),
                      piuL: t("plan.rounds.more", { f: g.l }),
                    },
                  ]}
                />
              </span>
            ))}
          </span>
          <span className="al-testo al-testo--nota al-testo--tenue">
            {t(b.rounds_changed ? "plan.rounds.changed" : "plan.rounds.note")}
          </span>
        </div>
      )}
      <span className="al-testo al-testo--nota al-testo--tenue">{t("plan.editor.help")}</span>
    </div>
  )
}
