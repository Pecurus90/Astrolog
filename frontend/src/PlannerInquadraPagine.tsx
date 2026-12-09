import { type CSSProperties, useEffect, useRef, useState } from "react"
import { Link } from "react-router"

import { Menu } from "./Menu"
import { SegnoDellaScansione, nomeConScansione, statoDi, useStato } from "./Scansiona"
import { Tratto } from "./TelaioComune"
import { ICONE, nomeDellaScheda, schedeDelTelefono } from "./TelaioTelefono"
import { t } from "./i18n"
import { paginaDi } from "./pagine"

const SICURO_BASSO = "env(safe-area-inset-bottom, 0px)"
// first framing on this browser: the help shows once (tavola v84 577 `astrolog-planner-gesti`)
const GESTI_VISTI = "astrolog.planner.gesti"

/**
 * The app's pages over the sky (tavola v84 385-387, 1142-1145): the bubble is the Planner, a tap
 * opens the tabs of the phone's bubble (`schedeDelTelefono`), Altro opens its menu over the sky.
 */
export function PillolaDellePagine({
  aperta,
  visibile,
  altro,
  onAperta,
  onAltro,
}: {
  aperta: boolean
  visibile: boolean
  altro: boolean
  onAperta: (a: boolean) => void
  onAltro: () => void
}) {
  const stato = statoDi(useStato().data)
  const { schede, corrente } = schedeDelTelefono(paginaDi("/planner"))
  return (
    <nav
      aria-label={t("frame.tabs.label")}
      inert={!visibile}
      className="al-plan__strato-70"
      style={{
        bottom: `calc(14px + ${SICURO_BASSO})`,
        width: aperta ? "calc(100% - 24px)" : 64,
        opacity: visibile ? 1 : 0,
        pointerEvents: visibile ? "auto" : "none",
      }}
    >
      {schede.map((a) => {
        const su = a === corrente
        // the Planner stays among the open tabs: a second tap folds them (tavola v84 1144)
        const via = !aperta && !su
        const nome = nomeDellaScheda(a)
        const stile: CSSProperties = {
          flex: "1 1 0",
          maxWidth: via ? 0 : 90,
          minWidth: 0,
          opacity: via ? 0 : 1,
          height: 54,
          borderRadius: 27,
          background: "transparent",
          // [T] tavola v84 1145: the Planner in the sky's accent, the others white
          color: su ? "var(--cielo-accento)" : "var(--bianco)",
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
          gap: 3,
          padding: via ? 0 : "0 4px",
          overflow: "hidden",
          textDecoration: "none",
          position: "relative",
          transition: "max-width .5s var(--curva-entrata), opacity .3s, background .3s",
        }
        const dentro = (
          <>
            <Tratto d={ICONE[a] ?? ""} lato={22} spessore={1.8} />
            <span
              className="al-plan__testo-86"
              style={{ maxHeight: aperta ? 12 : 0, opacity: aperta ? 1 : 0 }}
            >
              {nome}
            </span>
            {a === "altro" && <SegnoDellaScansione stato={stato} dove="scheda" />}
          </>
        )
        const nascosta = via ? { "aria-hidden": true, tabIndex: -1 } : {}
        if (su)
          return (
            <button
              key={a}
              type="button"
              className="al-tocco"
              style={{
                ...stile,
                background: aperta ? "rgba(255,255,255,.16)" : "transparent",
              }}
              onClick={() => onAperta(!aperta)}
              aria-current="page"
              aria-expanded={aperta}
              aria-label={t(aperta ? "planner.tabs.hide" : "frame.tabs.show", { pagina: nome })}
            >
              {dentro}
            </button>
          )
        if (a === "altro")
          return (
            <button
              key={a}
              type="button"
              className="al-tocco"
              style={stile}
              onClick={onAltro}
              aria-label={nomeConScansione(nome, stato)}
              aria-haspopup="menu"
              aria-expanded={altro}
              {...nascosta}
            >
              {dentro}
            </button>
          )
        return (
          <Link key={a} to={a} style={stile} aria-label={nome} {...nascosta}>
            {dentro}
          </Link>
        )
      })}
    </nav>
  )
}

/** The Altro menu over the sky (tavola v84 456): over the bubble, with the veil; Esc closes it. */
export function AltroSulCielo({ onChiudi }: { onChiudi: () => void }) {
  const dove = useRef<HTMLDivElement>(null)
  useEffect(() => {
    // closed, the focus goes back to the Altro tab that opened it
    const prima = document.activeElement as HTMLElement | null
    dove.current?.querySelector<HTMLElement>("[role=menuitem]")?.focus()
    return () => prima?.focus()
  }, [])
  return (
    <>
      <div aria-hidden="true" onClick={onChiudi} className="al-plan__strato-42" />
      <div
        ref={dove}
        onKeyDown={(e) => {
          if (e.key !== "Escape") return
          e.stopPropagation()
          onChiudi()
        }}
        className="al-plan__strato-76"
        style={{ bottom: `calc(100px + ${SICURO_BASSO})` }}
      >
        <Menu tipo="altro telefono" posto={{ boxShadow: "0 24px 60px rgba(0,0,0,.5)" }} />
      </div>
    </>
  )
}

function giaVisto(): boolean {
  try {
    return localStorage.getItem(GESTI_VISTI) === "1"
  } catch {
    return false
  }
}

/** Whether the help is still due and how to dismiss it for good on this browser. */
export function useAiuto(): { dovuto: boolean; via: () => void } {
  const [dovuto, setDovuto] = useState(() => !giaVisto())
  return {
    dovuto,
    via: () => {
      try {
        localStorage.setItem(GESTI_VISTI, "1")
      } catch {
        // a private window does not remember: the help goes until the page closes
      }
      setDovuto(false)
    },
  }
}

/** "Come si inquadra" (tavola v84 458-462), the first time on the phone: only gestures the app has. */
export function AiutoDeiGesti({ onVia }: { onVia: () => void }) {
  const ok = useRef<HTMLButtonElement>(null)
  // after the sky's own focus on opening (its effect runs after this one)
  useEffect(() => queueMicrotask(() => ok.current?.focus()), [])
  return (
    <div role="dialog" aria-label={t("planner.help.title")} className="al-plan__strato-78">
      <b className="al-plan__testo-48">{t("planner.help.title")}</b>
      <span className="al-plan__colonna-51">
        <span>{t("planner.help.fit")}</span>
        <span>{t("planner.help.handle")}</span>
        <span>{t("planner.help.ruler")}</span>
      </span>
      <button
        ref={ok}
        type="button"
        onClick={onVia}
        className="al-bottone al-bottone--pieno al-plan__blocco-37"
      >
        {t("planner.help.ok")}
      </button>
    </div>
  )
}
