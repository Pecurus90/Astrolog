import type { ReactNode } from "react"

import { Carta } from "./componenti/Carta"
import { type CartaScheletro, Scheletro } from "./componenti/Scheletro"
import { type Formato, Tema } from "./componenti/Tema"

/** A waiting card of a settings section: `col` is its desktop span of twelve, one column on phone. */
export type CartaInAttesa = Omit<CartaScheletro, "col"> & { col?: number }

/** A settings section while its data comes: its cards' skeleton across the page's whole width. */
export function AttesaImpostazioni({
  formato,
  carte,
}: {
  formato: Formato
  carte: CartaInAttesa[]
}) {
  const tel = formato === "telefono"
  return (
    <div className="al-imp__tutta">
      <Scheletro
        formato={formato}
        griglia={tel ? "minmax(0,1fr)" : "repeat(12,minmax(0,1fr))"}
        carte={carte.map(({ col, ...carta }) =>
          tel || col === undefined ? carta : { ...carta, col: `span ${col}` },
        )}
        gap={tel ? "12px" : "16px"}
      />
    </div>
  )
}

/** A settings list while it comes: two cards `h` tall, a title on top of each. */
export function DueCarteInAttesa({ formato, h }: { formato: Formato; h: string }) {
  return (
    <Scheletro
      formato={formato}
      griglia="minmax(0,1fr)"
      carte={[0, 1].map(() => ({ h, blocchi: [{ h: "24px", w: "180px" }, { flex: "1" }] }))}
    />
  )
}

/** A settings card: the board's padding, entering at `ritardo`, its gap close on the phone. */
export function CartaImpostazioni({
  formato,
  etichetta,
  colonne,
  ritardo = 0,
  gap,
  children,
}: {
  formato: Formato
  etichetta: string
  colonne?: number
  ritardo?: number
  gap?: number
  children: ReactNode
}) {
  const tel = formato === "telefono"
  return (
    <Carta
      formato={formato}
      {...(colonne === undefined ? {} : { colonne })}
      ritardo={ritardo}
      padding={tel ? "20px" : "24px 28px"}
      gap={gap ?? (tel ? 12 : 14)}
      etichetta={etichetta}
    >
      {children}
    </Carta>
  )
}

/** Error under a settings field, the board's cross first and announced; nothing when there is none. */
export function Errore({ tel, testo }: { tel: boolean; testo: string }) {
  if (!testo) return null
  return (
    <span
      className={
        tel
          ? "al-testo al-testo--nota al-tinta--male al-peso-600"
          : "al-imp__testo-20 al-tinta--male al-peso-600"
      }
      aria-live="polite"
    >
      {`✕ ${testo}` /* glifo-ok: segno della tavola */}
    </span>
  )
}

/** A settings section's cards: two columns on desktop (`al-imp__griglia-2`), one pile on phone. */
export function GrigliaImpostazioni({
  formato,
  children,
}: {
  formato: Formato
  children: ReactNode
}) {
  return (
    <Tema>
      <div className={formato === "telefono" ? "al-colonna al-spazio-4" : "al-imp__griglia-2"}>
        {children}
      </div>
    </Tema>
  )
}
