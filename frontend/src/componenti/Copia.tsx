import { useEffect, useRef, useState } from "react"

import { t } from "../i18n"

// [T] Planner v84 1132: "Copiato" with its check for 2 s
const COPIATO_MS = 2000

/** "Copia" (tavola v84 151): writes a text to the clipboard. Without a clipboard (http page, as a
 *  NAS over Tailscale) no button: it would do nothing. */
export function Copia({ testo, aria }: { testo: string; aria: string }) {
  const [fatto, setFatto] = useState(false)
  const timer = useRef<number | undefined>(undefined)
  useEffect(() => () => window.clearTimeout(timer.current), [])
  const appunti = typeof navigator === "undefined" ? undefined : navigator.clipboard
  if (!appunti) return null
  const copia = () => {
    void appunti.writeText(testo).then(
      () => {
        setFatto(true)
        window.clearTimeout(timer.current)
        timer.current = window.setTimeout(() => setFatto(false), COPIATO_MS)
      },
      () => setFatto(false),
    )
  }
  return (
    <button
      type="button"
      onClick={copia}
      className="al-bottone al-bottone--tenue al-bottone--copia"
      aria-label={aria}
      title={aria}
    >
      {fatto ? t("action.copy.done") : t("action.copy")}
    </button>
  )
}
