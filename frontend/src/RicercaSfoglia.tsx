import { type ReactNode, useState } from "react"

import { PER_VOLTA } from "./dati"
import { numero, t } from "./i18n"

/** A list of Ricerca a page at a time, with where one is in it. */
export function Sfoglia<T>({
  righe,
  scelta = "",
  accanto,
  children,
}: {
  righe: readonly T[]
  /** What the list was asked with: another one starts from the first page. */
  scelta?: string
  /** What stays beside the pages, such as the export. */
  accanto?: ReactNode
  children: (visibili: readonly T[]) => ReactNode
}) {
  const [dove, setDove] = useState({ inizio: 0, scelta })
  if (dove.scelta !== scelta) setDove({ inizio: 0, scelta })
  else if (dove.inizio > 0 && dove.inizio >= righe.length) {
    // the page went away with its rows: the last there is
    const oltre = righe.length % PER_VOLTA || PER_VOLTA
    setDove({ inizio: righe.length > 0 ? righe.length - oltre : 0, scelta })
  }
  const da = dove.inizio
  const visibili = righe.slice(da, da + PER_VOLTA)
  const passo = (testo: string, verso: number, fermo: boolean) => (
    <button
      type="button"
      aria-disabled={fermo ? "true" : undefined}
      onClick={() => !fermo && setDove({ inizio: da + verso, scelta })}
      className="al-bottone al-bottone--contorno"
    >
      {testo}
    </button>
  )
  return (
    <>
      {children(visibili)}
      {(righe.length > PER_VOLTA || accanto) && (
        <div className="al-riga al-a-capo al-tra al-spazio-3">
          {righe.length > PER_VOLTA && (
            <span className="al-riga al-a-capo al-spazio-3">
              {passo(t("research.pages.back"), -PER_VOLTA, da === 0)}
              <span className="al-testo al-testo--piccolo al-testo--tenue" aria-live="polite">
                {t("research.pages.which", {
                  da: numero(da + 1),
                  a: numero(da + visibili.length),
                  n: numero(righe.length),
                })}
              </span>
              {passo(t("research.pages.on"), PER_VOLTA, da + PER_VOLTA >= righe.length)}
            </span>
          )}
          {accanto}
        </div>
      )}
    </>
  )
}
