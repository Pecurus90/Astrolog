import { useState } from "react"

import type { RigaDiario } from "./api/torre"
import { Eventi } from "./componenti/Eventi"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { t } from "./i18n"
import { righeDiario } from "./TorreDati"

/** A night's diary, the latest on top, of every setup or of one: the control tower's and the saved
 *  night's. The card around it is the page's. */
export function RigheDelDiario({
  righe,
  nomi,
}: {
  righe: readonly RigaDiario[]
  /** The setups' names. */
  nomi: ReadonlyMap<number, string>
}) {
  const [solo, setSolo] = useState<number | null>(null)
  const scelto = solo !== null && nomi.has(solo) ? solo : null
  const mostrate = righeDiario(
    righe.filter((e) => scelto === null || e.setup_id === scelto),
    nomi,
  )
  const voci: [number | null, string][] = [[null, t("tower.diary.all")], ...nomi]
  return (
    <>
      {nomi.size > 1 && (
        <PillolaScelta
          forma="segmentato"
          ruolo="radio"
          allinea="inizio"
          etichetta={t("tower.diary.whose")}
          opzioni={voci.map(([id, l]) => ({ l, sel: id === scelto, on: () => setSolo(id) }))}
        />
      )}
      {mostrate.length > 0 ? (
        <Eventi righe={mostrate} />
      ) : (
        <span className="al-testo al-testo--piccolo al-testo--tenue">{t("tower.diary.empty")}</span>
      )}
    </>
  )
}
