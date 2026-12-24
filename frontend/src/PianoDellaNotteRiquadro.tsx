import type { CSSProperties, HTMLAttributes } from "react"

import { type Asse, larghezza, percento, quota } from "./PianoDellaNotteDati"

/**
 * A block's box on the night's track, Deep sky and Ricerca alike: a button placed from `da` to
 * `a` with its tint; what it says and what moves it are the caller's.
 */
export function RiquadroDelBlocco({
  da,
  a,
  asse,
  colore,
  scelto,
  children,
  ...altro
}: {
  da: string
  a: string
  asse: Asse
  colore: string
  scelto: boolean
} & HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className="al-piano__strato-13 al-interno"
      role="button"
      tabIndex={0}
      aria-pressed={scelto}
      {...altro}
      style={
        {
          "--piano-l": percento(quota(da, asse)),
          "--piano-w": percento(larghezza(da, a, asse)),
          "--piano-colore": colore,
        } as CSSProperties
      }
    >
      {children}
    </div>
  )
}
