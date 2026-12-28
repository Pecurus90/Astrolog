import {
  type CSSProperties,
  type KeyboardEvent,
  type ReactNode,
  type SyntheticEvent,
  useRef,
  useState,
} from "react"

import type { Asse } from "./api/statistiche"
import { useLarghezza } from "./colonna"
import { NonDisponibile } from "./componenti/Avviso"
import { Scheletro } from "./componenti/Scheletro"
import { maiuscola, numero, t } from "./i18n"
import {
  type ContenutoDelRiquadro,
  type PostoDelRiquadro,
  postoSu,
  type Scala,
  scala,
  voceDopo,
} from "./StatisticheDati"

/**
 * A drawing whose voices (`data-voce`) open one short box: under the pointer, at a tap, or with
 * the arrows from the element in focus. `riga`: how many voices up and down move; `colonna`: how
 * many left and right do. The children know the open voice, to light it.
 */
export function ConRiquadro({
  classe,
  detto,
  riga = 1,
  colonna = 1,
  children,
}: {
  classe: string
  detto: (voce: string) => ContenutoDelRiquadro | null
  riga?: number
  colonna?: number
  children: (accesa: string | null) => ReactNode
}) {
  const [posto, setPosto] = useState<PostoDelRiquadro | null>(null)
  const contenitore = useRef<HTMLDivElement>(null)
  const chiudi = () => setPosto(null)

  const apri = (el: Element | null | undefined) => {
    const voce = el?.getAttribute("data-voce")
    if (!el || !voce || !contenitore.current) return
    const cima = Number(el.getAttribute("data-cima") ?? 0)
    const dentro = contenitore.current.getBoundingClientRect()
    setPosto(postoSu(voce, el.getBoundingClientRect(), dentro, cima))
  }
  const sotto = (e: SyntheticEvent) => apri((e.target as Element).closest("[data-voce]"))
  const tasto = (e: KeyboardEvent<HTMLDivElement>) => {
    if (e.key === "Escape") chiudi()
    const voci = [...e.currentTarget.querySelectorAll("[data-voce]")]
    const ora = voci.findIndex((v) => v.getAttribute("data-voce") === posto?.voce)
    const meta = voceDopo(e.key, ora, voci.length, { riga, colonna })
    if (meta === null) return
    e.preventDefault()
    apri(voci[meta])
  }
  const contenuto = posto && detto(posto.voce)
  return (
    <div
      ref={contenitore}
      className={`${classe}`}
      onMouseOver={sotto}
      onClick={sotto}
      onMouseLeave={chiudi}
      onKeyDown={tasto}
      onBlur={chiudi}
      onScrollCapture={chiudi}
    >
      {children(posto?.voce ?? null)}
      {posto && contenuto && <Riquadro posto={posto} contenuto={contenuto} />}
    </div>
  )
}

// The box: its title, and a line per label and value, or a sentence.
function Riquadro({
  posto,
  contenuto,
}: {
  posto: PostoDelRiquadro
  contenuto: ContenutoDelRiquadro
}) {
  return (
    <span
      role="tooltip"
      className="al-riquadro al-stat__blocco-18"
      style={
        {
          "--stat-left": `${posto.x}px`,
          "--stat-top": `${posto.y}px`,
          "--stat-transform": posto.sotto
            ? "translate(-50%,var(--z-10))"
            : "translate(-50%,calc(-100% - var(--z-10)))",
        } as CSSProperties
      }
    >
      <b className="al-riquadro__titolo">{contenuto.titolo}</b>
      {contenuto.righe.map(([etichetta, valore]) => (
        <span key={etichetta} className="al-riquadro__riga">
          <span
            className="al-opacita"
            style={{ "--opacita": valore ? "0.72" : "1" } as CSSProperties}
          >
            {etichetta}
          </span>
          <span className="al-riquadro__valore">{valore}</span>
        </span>
      ))}
    </span>
  )
}

/** Something written on a drawing, at a point of it. */
export interface Scritta {
  x: number
  y: number
  l: string
  /** Which side of the point it stays on. */
  tf: string
  forte?: boolean
}

// [T] the board's width before the card is measured
const LARGA = 620

/**
 * A chart on the backend's axis: grid, values on the left, marks below, and the drawing on a scale
 * of its real width. Without `detto` it is a picture; with it, its voices open the box.
 */
export function Grafico({
  alto,
  asse,
  unita = "",
  sotto,
  aria,
  detto,
  scritte = () => [],
  children,
}: {
  alto: number
  asse: Asse
  /** Written after each value of the axis. */
  unita?: string
  /** The marks below, at their part 0-1 of the width. */
  sotto: readonly { x: number; l: string }[]
  aria: string
  detto?: (voce: string) => ContenutoDelRiquadro | null
  scritte?: (s: Scala) => Scritta[]
  children: (s: Scala, accesa: string | null) => ReactNode
}) {
  const [larga = LARGA, misura] = useLarghezza()
  const s = scala(larga, alto, asse)
  const etichette: Scritta[] = [
    ...asse.ticks.map((v) => ({
      x: s.sinistra - 6,
      y: s.y(v),
      l: `${numero(v)}${unita}`,
      tf: "-100%,-50%",
    })),
    ...sotto.map((m) => ({ x: s.x(m.x), y: s.base + 7, l: m.l, tf: "-50%,0" })),
    ...scritte(s),
  ]
  const disegno = (accesa: string | null) => (
    <>
      <svg
        className="al-stat__grafico-2"
        width={larga}
        height={alto}
        aria-label={aria}
        {...(detto ? { role: "group", tabIndex: 0 } : { role: "img" })}
      >
        {asse.ticks.map((v) => (
          <line
            key={v}
            className="al-comune__tratto-1"
            x1={s.sinistra}
            x2={s.destra}
            y1={s.y(v)}
            y2={s.y(v)}
          />
        ))}
        {children(s, accesa)}
      </svg>
      {etichette.map((e) => (
        <Etichetta key={`${e.l}.${e.x}.${e.y}`} e={e} />
      ))}
    </>
  )
  return (
    <div ref={misura} className="al-riducibile">
      {detto ? (
        <ConRiquadro classe="al-comune__blocco-4" detto={detto}>
          {disegno}
        </ConRiquadro>
      ) : (
        <div className="al-comune__blocco-4">{disegno(null)}</div>
      )}
    </div>
  )
}

// A word on a drawing.
function Etichetta({ e }: { e: Scritta }) {
  return (
    <span
      className={`al-stat__strato-1 al-testo al-testo--nota al-testo--compatto al-stat__blocco-25 al-colore ${e.forte ? "al-testo--forte" : ""}`}
      aria-hidden="true"
      style={
        {
          "--stat-left": `${e.x}px`,
          "--stat-top": `${e.y}px`,
          "--stat-transform": `translate(${e.tf})`,
          "--colore": e.forte ? "var(--testo)" : "var(--tenue)",
        } as CSSProperties
      }
    >
      {e.l}
    </span>
  )
}

/** A strip of a chart that opens the box, as high as the drawing. */
export function Colonna({
  s,
  voce,
  x,
  larga,
}: {
  s: Scala
  voce: string
  x: number
  larga: number
}) {
  return (
    <rect
      data-voce={voce}
      x={s.x(x - larga / 2)}
      y={s.cima}
      width={s.x(larga) - s.x(0)}
      height={s.base - s.cima}
      fill="transparent"
    />
  )
}

/** A sign of the legend: its line, its name. */
export function VoceDellaLegenda({
  nome,
  colore,
  tratteggio = false,
}: {
  nome: string
  colore: string
  tratteggio?: boolean
}) {
  return (
    <span className="al-riga al-spazio-2">
      <i
        className="al-legenda__linea"
        data-tratto={tratteggio ? "dashed" : "solid"}
        style={{ "--legenda-colore": colore } as CSSProperties}
      />
      {nome}
    </span>
  )
}

/** A card's title with its line below. */
export function Testa({ titolo, sotto }: { titolo: string; sotto: string }) {
  return (
    <span className="al-colonna al-spazio-1">
      <h2 className="al-testo al-testo--titolo al-testo--forte">{titolo}</h2>
      <span className="al-testo al-testo--piccolo al-testo--tenue">{sotto}</span>
    </span>
  )
}

/** A card's own reading, while it comes or when it fails. */
export function InLettura({ letta }: { letta: { isError: boolean; refetch: () => unknown } }) {
  return letta.isError ? (
    <NonDisponibile
      tipo="blocco"
      formato="desktop"
      titolo={t("stats.failed")}
      riprova={() => void letta.refetch()}
    />
  ) : (
    <Scheletro testo={t("stats.loading")} />
  )
}

/** In place of a drawing: the chosen setup has no night in the period. */
export function NessunaRipresa() {
  return (
    <span className="al-testo al-testo--testo al-testo--tenue">
      {maiuscola(t("stats.empty.not_out"))}
    </span>
  )
}

/** Notes under a card's drawing, one per line. */
export function Note({ classe, note }: { classe: string; note: readonly string[] }) {
  if (note.length === 0) return null
  return (
    <div className={`${classe}`}>
      {note.map((n) => (
        <span key={n} className="al-comune__testo-14">
          {n}
        </span>
      ))}
    </div>
  )
}

/** One value of a menu, and its words. */
export interface VoceDellaTendina {
  v: string
  l: string
}

/** Numbers as a menu's values. */
export const vociDi = (numeri: readonly number[]): VoceDellaTendina[] =>
  numeri.map((n) => ({ v: String(n), l: String(n) }))

/** A bare choice of a card or of the head: a rounded menu. */
export function Tendina({
  etichetta,
  classe = "al-fisso",
  valore,
  voci,
  su,
}: {
  etichetta: string
  classe?: string
  valore: string
  voci: readonly VoceDellaTendina[]
  su: (v: string) => void
}) {
  return (
    <select
      aria-label={etichetta}
      className={`al-tendina al-tendina--tondo ${classe}`}
      value={valore}
      onChange={(e) => su(e.target.value)}
    >
      {voci.map((o) => (
        <option key={o.v} value={o.v}>
          {o.l}
        </option>
      ))}
    </select>
  )
}
