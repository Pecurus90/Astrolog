import { useState } from "react"

import { Avviso } from "./componenti/Avviso"
import { useFormato } from "./componenti/formato"
import { CampoAvvio } from "./PrimoAvvioCornice"
import { protetta } from "./porta"
import { type Chiave, numero, t } from "./i18n"

// The refusals that need no number, by the backend's code.
const MOTIVI: Record<string, Chiave> = {
  busy: "login.busy",
  login_closed: "login.shut",
  wrong_login: "login.wrong",
  wrong_password: "settings.access.wrong",
  password_short: "settings.access.short",
  password_long: "settings.access.long",
  password_common: "settings.access.common",
}

/** Why a write with a password was refused, in words; null: a reason of nobody's here. */
export function motivoAccesso(errore: { detail?: unknown }): string | null {
  const d = errore.detail as { code?: string; wait_s?: number } | undefined
  if (d?.code === "too_many_tries")
    return t("login.wait", { n: numero(Math.ceil((d.wait_s ?? 0) / 60)) })
  const detto = MOTIVI[d?.code ?? ""]
  return detto ? t(detto) : null
}

/** A password: hidden, shown on request, given by the browser's own keeper when it has one
 *  (NIST SP 800-63B-4 3.1.1.2: show, paste and managers allowed). */
export function CampoPassword(p: {
  id: string
  etichetta: string
  valore: string
  onScrivi: (v: string) => void
  nuova?: boolean
  errore?: string | undefined
  aiuto?: string
}) {
  const [vista, setVista] = useState(false)
  return (
    <CampoAvvio
      id={p.id}
      tipo={vista ? "text" : "password"}
      completa={p.nuova ? "new-password" : "current-password"}
      etichetta={p.etichetta}
      valore={p.valore}
      onScrivi={p.onScrivi}
      errore={p.errore}
      aiuto={p.aiuto}
      dopo={
        <button
          type="button"
          className="al-bottone al-bottone--testo"
          aria-pressed={vista}
          onClick={() => setVista(!vista)}
        >
          {t(vista ? "login.hide" : "login.show")}
        </button>
      }
    />
  )
}

/** The address does not hide what is typed: said, never a refusal. */
export function AvvisoHttp() {
  const formato = useFormato()
  if (protetta()) return null
  return (
    <Avviso formato={formato} segno="?" titolo={t("login.http")} testo={t("login.http.text")} />
  )
}
