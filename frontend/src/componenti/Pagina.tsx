import type { ReactNode } from "react"

import { type Formato, Tema } from "./Tema"

/**
 * A ported page inside the frame: the sheet's tokens (`Tema`) and the format for its
 * `[data-formato]` rules. No box of its own: the cards sit in the frame's column.
 */
export function Pagina({ formato, children }: { formato: Formato; children: ReactNode }) {
  return (
    <Tema>
      <div className="al-riquadro__riga" data-formato={formato}>
        {children}
      </div>
    </Tema>
  )
}
