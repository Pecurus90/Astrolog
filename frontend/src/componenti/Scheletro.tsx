import type { ReactNode } from "react"

import { t } from "../i18n"
import { colonna, flessa, griglia, passo } from "./formato"
import { type Formato, Tema } from "./Tema"

/** A grey block; a circle is `{ h, w, r: "50%", flex: "none" }`. */
interface BloccoScheletro {
  h?: string
  w?: string
  r?: string
  flex?: string
}

/** Blocks side by side (`riga`), stacked (`colonna`) or on a grid (`griglia` with `figli`). */
interface GruppoScheletro {
  riga?: PezzoScheletro[]
  colonna?: PezzoScheletro[]
  figli?: PezzoScheletro[]
  griglia?: string
  gap?: string
  tra?: boolean
  attorno?: boolean
  al?: string
  flex?: string
  h?: string
}

/** A string is a real word shown while loading (a section title). */
type PezzoScheletro = string | BloccoScheletro | GruppoScheletro

/** One loading card: its grid column, height, padding and the blocks inside it. */
export interface CartaScheletro {
  col?: string
  h?: string
  pad?: string
  gap?: string
  griglia?: string
  blocchi?: PezzoScheletro[]
}

/** Cards piled in the same column. */
export interface PilaScheletro {
  col?: string
  pila: { h?: string; flex?: string; pad?: string; gap?: string; blocchi?: BloccoScheletro[] }[]
}

// Default skeleton when the page passes none: one card with a title bar and a body.
const PRIMA: CartaScheletro[] = [
  { h: "var(--z-300)", blocchi: [{ h: "var(--z-36)", w: "60%" }, { flex: "1" }] },
]

// The pieces inside a skeleton group, whether laid as a row, a column or plain children.
const figliDi = (g: GruppoScheletro): PezzoScheletro[] => g.riga ?? g.colonna ?? g.figli ?? []
// Whether a skeleton piece is a group of pieces rather than a word or a single block.
const gruppo = (p: PezzoScheletro): p is GruppoScheletro =>
  typeof p !== "string" && ("riga" in p || "colonna" in p || "figli" in p)

// [T] Scheletro v139 gives a radius only to circles ("50%"); the pages not yet moved pass the
// corners of their cards too, which keep the sheet's corner.
const tondo = (r?: string): boolean => r === "50%" || r === "999px"

// One grey skeleton block; a full radius makes it round.
function Blocco({ b }: { b: BloccoScheletro }) {
  return (
    <span
      className={
        tondo(b.r)
          ? "al-c-scheletro__blocco-3 al-fondo--carta-2 al-c-scheletro__tondo"
          : "al-c-scheletro__blocco-3 al-fondo--carta-2"
      }
      data-h={passo(b.h)}
      data-w={passo(b.w)}
      data-flex={flessa(b.flex)}
    />
  )
}

// A word shown while loading.
const Parola = ({ p }: { p: string }) => (
  <span className="al-testo al-testo--piccolo al-testo--tenue">{p}</span>
)

/** Inside a group: a word, a block, or a stack of blocks (the delivery goes no deeper). */
function Figlio({ f }: { f: PezzoScheletro }) {
  if (typeof f === "string") return <Parola p={f} />
  if (!gruppo(f)) return <Blocco b={f} />
  return (
    <div className="al-colonna al-riducibile" data-gap={passo(f.gap)} data-flex={flessa(f.flex)}>
      {figliDi(f).map((g, i) => (
        <Blocco key={i} b={typeof g === "string" || gruppo(g) ? {} : g} />
      ))}
    </div>
  )
}

// A piece of a skeleton card: a word, a block, or a row, column or grid of pieces.
function Pezzo({ x }: { x: PezzoScheletro }) {
  if (typeof x === "string") return <Parola p={x} />
  if (!gruppo(x)) return <Blocco b={x} />
  return (
    <div
      className="al-riducibile al-c-scheletro__gruppo"
      data-forma={x.colonna ? "colonna" : "riga"}
      data-griglia={griglia(x.griglia)}
      data-tra={x.tra ? "tra" : x.attorno ? "attorno" : undefined}
      data-gap={passo(x.gap)}
      data-flex={flessa(x.flex)}
      data-h={passo(x.h)}
    >
      {figliDi(x).map((f, i) => (
        <Figlio key={i} f={f} />
      ))}
    </div>
  )
}

/**
 * The loading skeleton, card by card (v139 `Scheletro`): the page passes the shape of what is
 * coming, each measure going to the nearest step of the sheet's scale. It says "Caricamento" to
 * who listens; the blocks are only seen.
 */
export function Scheletro({
  carte = PRIMA,
  griglia: grigliaData,
  gap,
  testo,
  formato = "desktop",
}: {
  carte?: (CartaScheletro | PilaScheletro)[]
  griglia?: string
  gap?: string
  /** The name for who listens; without it, the dictionary's word. */
  testo?: string
  formato?: Formato
}) {
  const telefono = formato === "telefono"
  const dentro = telefono ? "s-5" : "s-6"
  const stacco = passo(gap) ?? (telefono ? "s-4" : "s-5")
  const carta = (c: CartaScheletro | PilaScheletro, i: number): ReactNode =>
    "pila" in c ? (
      <div key={i} className="al-colonna al-riducibile" data-col={colonna(c.col)} data-gap={stacco}>
        {c.pila.map((q, j) => (
          <div
            key={j}
            className="al-c-carta__blocco-1 al-c-scheletro__colonna-2"
            data-h={passo(q.h)}
            data-flex={flessa(q.flex)}
            data-pad={passo(q.pad) ?? dentro}
            data-gap={passo(q.gap)}
          >
            {(q.blocchi ?? []).map((b, k) => (
              <Blocco key={k} b={b} />
            ))}
          </div>
        ))}
      </div>
    ) : (
      <div
        key={i}
        className="al-c-carta__blocco-1 al-c-scheletro__carta"
        data-col={colonna(c.col)}
        data-h={passo(c.h)}
        data-pad={passo(c.pad) ?? dentro}
        data-griglia={griglia(c.griglia)}
        data-gap={passo(c.gap) ?? "s-5"}
      >
        {(c.blocchi ?? []).map((x, k) => (
          <Pezzo key={k} x={x} />
        ))}
      </div>
    )
  return (
    // the delivery's sheet even inside a page not yet moved (piano 44.3.2.5)
    <Tema foglio="nuovo">
      <div
        className="al-c-scheletro__blocco-2"
        role="status"
        aria-live="polite"
        aria-label={testo || t("state.loading")}
        data-formato={telefono ? "telefono" : "desktop"}
        data-griglia={griglia(grigliaData) ?? (telefono ? undefined : "colonne-12")}
        data-gap={stacco}
      >
        {carte.map(carta)}
      </div>
    </Tema>
  )
}
