import type { ReactNode } from "react"

import { Avviso } from "./Avviso"
import { useFormato } from "./formato"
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

/** A whole page that is only a notice ("?"): an address with no page, or one still to come. */
export function PaginaDAvviso({
  titolo,
  testo,
  azione,
}: {
  titolo: string
  testo: string
  /** Its way out: the button's word and where it leads. */
  azione?: { testo: string; a: string }
}) {
  const formato = useFormato()
  const uscita = azione ? { azione: azione.testo, a: azione.a } : {}
  return (
    <Pagina formato={formato}>
      <Avviso tipo="pagina" formato={formato} segno="?" titolo={titolo} testo={testo} {...uscita} />
    </Pagina>
  )
}
