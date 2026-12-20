import type { CSSProperties } from "react"

import { Tema } from "./Tema"

/**
 * The measure of many frames on one line (board v139 `Quartili`): track, band from the first to
 * the third quartile, the median's mark, a dashed threshold if any. Positions arrive in %; colours
 * and sizes stay in the sheet.
 */
export function Quartili({
  q1,
  qw,
  m,
  soglia,
  scelto = false,
  misura = "normale",
}: {
  q1: string
  qw: string
  m: string
  /** A threshold's place, dashed; none without. */
  soglia?: string
  /** The row chosen in A confronto. */
  scelto?: boolean
  misura?: "normale" | "piccola"
}) {
  const forma = misura === "piccola" ? "al-quartili al-quartili--piccolo" : "al-quartili"
  return (
    <Tema foglio="nuovo">
      <div aria-hidden="true" className={scelto ? `${forma} al-quartili--scelto` : forma}>
        <div className="al-quartili__traccia" />
        {soglia && (
          <div
            className="al-quartili__soglia"
            style={{ "--quartili-left": soglia } as CSSProperties}
          />
        )}
        <div
          className="al-quartili__banda"
          style={{ "--quartili-left": q1, "--quartili-width": qw } as CSSProperties}
        />
        <div className="al-quartili__mediana" style={{ "--quartili-left": m } as CSSProperties} />
      </div>
    </Tema>
  )
}
