import {
  type KeyboardEvent,
  type MouseEvent,
  type ReactNode,
  type RefObject,
  useEffect,
  useRef,
} from "react"

import { t } from "../i18n"
import { Icona } from "./Icona"
import { type Formato, useTema } from "./Tema"

// A dialog panel's width: narrow, medium, wide, or the whole screen.
export type Larghezza = "stretta" | "media" | "larga" | "schermo"

// [T] Finestra v139 `vcls`: the veil of each width
const VELI: Record<Larghezza, string> = {
  stretta: "al-finestra",
  media: "al-finestra",
  larga: "al-finestra al-finestra--larga",
  schermo: "al-finestra al-finestra--schermo",
}
// [T] Finestra v139 `pcls`: a raised panel, the full screen bare
const PANNELLI: Record<Larghezza, string> = {
  stretta: "al-pannello al-pannello--sopra al-finestra__pannello al-finestra__pannello--stretta",
  media: "al-pannello al-pannello--sopra al-finestra__pannello",
  larga: "al-pannello al-pannello--sopra al-finestra__pannello al-finestra__pannello--larga",
  schermo: "al-finestra__pannello al-finestra__pannello--schermo",
}

// CSS selector of the controls a keyboard can reach inside a window.
const DENTRO =
  "a[href],button:not([disabled]),input:not([disabled]),select,textarea,[tabindex]:not([tabindex='-1'])"

/** Tab turns among the window's controls and never slips behind the veil. */
export function trattieni(e: KeyboardEvent<HTMLDivElement>): void {
  if (e.key !== "Tab") return
  // inert parts and tabindex -1 controls take no Tab: they are not the edges
  const voci = [...e.currentTarget.querySelectorAll<HTMLElement>(DENTRO)].filter(
    (x) => x.tabIndex >= 0 && !x.closest("[inert]"),
  )
  const primo = voci[0]
  const ultimo = voci[voci.length - 1]
  if (!primo || !ultimo) {
    e.preventDefault()
    return
  }
  const qui = document.activeElement
  if (e.shiftKey && (qui === primo || qui === e.currentTarget)) {
    e.preventDefault()
    ultimo.focus()
  } else if (!e.shiftKey && qui === ultimo) {
    e.preventDefault()
    primo.focus()
  }
}

/** A window's panel: the focus goes in on opening and back on closing; Esc closes it. */
export function useApertura(onChiudi: () => void): RefObject<HTMLDivElement | null> {
  const pannello = useRef<HTMLDivElement>(null)
  // a new onChiudi each render must not pull the focus back to the panel
  const chiusura = useRef(onChiudi)
  useEffect(() => {
    chiusura.current = onChiudi
  }, [onChiudi])

  useEffect(() => {
    const prima = document.activeElement
    pannello.current?.focus({ preventScroll: true })
    const esc = (e: globalThis.KeyboardEvent) => {
      if (e.key === "Escape") chiusura.current()
    }
    document.addEventListener("keydown", esc)
    return () => {
      document.removeEventListener("keydown", esc)
      if (prima instanceof HTMLElement) prima.focus()
    }
  }, [])
  return pannello
}

/** A window's two gestures: go back (outlined) and the confirmation, filled or red if it destroys. */
export function GestiDellaFinestra({
  indietro = t("action.cancel"),
  onIndietro,
  conferma,
  onConferma,
  pericolo = false,
}: {
  indietro?: string
  onIndietro: () => void
  conferma: string
  onConferma: () => void
  pericolo?: boolean
}) {
  return (
    <div className="al-finestra__gesti">
      <button type="button" onClick={onIndietro} className="al-bottone al-bottone--contorno">
        {indietro}
      </button>
      <button
        type="button"
        onClick={onConferma}
        className={pericolo ? "al-bottone al-bottone--pericolo" : "al-bottone al-bottone--pieno"}
      >
        {conferma}
      </button>
    </div>
  )
}

/**
 * A window above the page (v139 `Finestra`): title, x, body, actions in `al-finestra__gesti`. Esc,
 * the x or a click on the veil close it; the focus goes in on opening, turns inside, and goes
 * back where it was on closing. On the phone it is a sheet from the bottom, by the sheet alone.
 */
export function Finestra({
  titolo,
  segno,
  sottotitolo,
  larghezza = "media",
  posizione = "fissa",
  testa = true,
  formato = "desktop",
  onChiudi,
  children,
}: {
  /** The window's name; without a head it is still the dialog's name for who listens. */
  titolo: string
  segno?: "!"
  sottotitolo?: string
  larghezza?: Larghezza
  posizione?: "fissa" | "dentro"
  /** False: no title nor x, the page brings its own head. */
  testa?: boolean
  formato?: Formato
  onChiudi: () => void
  children: ReactNode
}) {
  const { modo, accento } = useTema()
  const pannello = useApertura(onChiudi)

  const chiudi = (e: MouseEvent) => {
    e.preventDefault()
    onChiudi()
  }
  const fuori = (e: MouseEvent) => {
    if (e.target === e.currentTarget) onChiudi()
  }
  return (
    <div
      className="al-riquadro__riga"
      data-modo={modo}
      data-accento={accento}
      data-formato={formato}
    >
      <div
        className={`${VELI[larghezza]}${posizione === "dentro" ? " al-finestra--dentro" : ""}`}
        onClick={fuori}
      >
        <div
          ref={pannello}
          role="dialog"
          aria-modal="true"
          aria-label={titolo}
          tabIndex={-1}
          onKeyDown={trattieni}
          className={`${PANNELLI[larghezza]}`}
        >
          {testa && (
            <>
              <span aria-hidden="true" className="al-finestra__maniglia" />
              <div className="al-finestra__testa">
                {segno && (
                  <span aria-hidden="true" className="al-segno al-segno--avviso">
                    {segno}
                  </span>
                )}
                <span className="al-colonna al-spazio-1 al-riducibile al-flessibile">
                  <span className="al-testo al-testo--titolo al-testo--forte">{titolo}</span>
                  {sottotitolo && (
                    <span className="al-testo al-testo--piccolo al-testo--tenue">
                      {sottotitolo}
                    </span>
                  )}
                </span>
                <a
                  href="#"
                  onClick={chiudi}
                  aria-label={t("action.close")}
                  className="al-bottone al-bottone--tenue al-bottone--icona al-fisso"
                >
                  <Icona nome="croce" />
                </a>
              </div>
            </>
          )}
          {children}
        </div>
      </div>
    </div>
  )
}
