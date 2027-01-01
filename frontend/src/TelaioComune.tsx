import type { MouseEvent } from "react"

import { t } from "./i18n"
import { paginaDi } from "./pagine"

/**
 * Cio' che il telaio del desktop e del telefono condividono: cosa e' aperto, il titolo. I pezzi
 * del telefono che anche il Planner usa stanno in `TelaioTelefono` (passo 48).
 */

/** Cio' che il telaio apre, uno alla volta. */
export type Aperto = "altro" | "pian" | "imp" | "todo" | "notte" | "cerca"

/** Il telaio condiviso fra desktop e telefono: cosa e' aperto, come si apre, a chi torna il fuoco. */
export type Comandi = {
  aperto: Aperto | null
  tocca: (quale: Aperto) => (e: MouseEvent) => void
  segna: (quale: Aperto) => (e: HTMLElement | null) => void
  chiudiCerca: (riportaIlFuoco: boolean) => void
  apri: (quale: Aperto | null) => void
}

/** Il titolo della pagina aperta. */
export function titoloDi(pathname: string): string {
  const qui = paginaDi(pathname)
  if (!qui) return t("nav.unknown")
  return t(qui.chiave)
}
