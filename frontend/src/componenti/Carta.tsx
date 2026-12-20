import { type CSSProperties, type ReactNode, useEffect, useRef } from "react"

import { campata, misura } from "./formato"
import { type Formato, Tema, useFoglio } from "./Tema"

/**
 * A spacing as the sheet's steps (`s-6 s-7`, `0`): `[step]`, else `["var", value]` for the
 * card's variable; nothing is the sheet's base (board v139 `Carta`, `passi`).
 */
function passi(v: number | string | undefined): [string, string?] {
  const scritto = misura(v)
  if (scritto === undefined) return ["base"]
  const s = scritto
    .trim()
    .replace(/var\(--s-(\d)\)/g, "s-$1")
    .replace(/(^| )0px(?= |$)/g, "$10")
    .replace(/^(\S+)( \1)+$/, "$1")
  return /^(s-\d|0)( (s-\d|0))*$/.test(s) ? [s] : ["var", scritto]
}

/**
 * The bento card (board v139 `Carta`): ground, corners, grid columns, and an entrance that starts
 * when the card reaches the screen, once. Without `ritardo` there is no entrance. It carries no
 * sheet of its own: its classes are in both, so it dresses pages old and new alike.
 */
export function Carta({
  formato = "desktop",
  tono = "carta",
  colonne,
  padding,
  gap,
  griglia,
  anello,
  ritardo,
  etichetta,
  allinea,
  giustifica,
  flex,
  children,
}: {
  formato?: Formato
  tono?: "carta" | "protagonista"
  /** Columns of the page grid on desktop: a number is a span; ignored on the phone. */
  colonne?: number | string
  /** The sheet's steps (`s-6 s-7`) or any length. */
  padding?: number | string
  gap?: number | string
  /** Grid template of the card's inside; without it the inside is a column. */
  griglia?: string
  /** The 2px ring: the accent's or the line's. */
  anello?: "accento" | "linea"
  /** Entrance delay in ms. */
  ritardo?: number
  etichetta?: string
  allinea?: string
  giustifica?: string
  flex?: string
  children: ReactNode
}) {
  const carta = useRef<HTMLElement>(null)
  const entra = ritardo !== undefined

  useEffect(() => {
    const el = carta.current
    if (!el || !entra) return
    const parti = () => {
      el.dataset.vista = "si"
    }
    // printing shows every card, seen or not
    window.addEventListener("beforeprint", parti)
    if (typeof IntersectionObserver === "undefined") {
      parti()
      return () => window.removeEventListener("beforeprint", parti)
    }
    const vista = new IntersectionObserver(
      (voci) => {
        if (voci.some((v) => v.isIntersecting)) {
          parti()
          vista.disconnect()
        }
      },
      { rootMargin: "0px 0px -40px 0px" },
    )
    vista.observe(el)
    return () => {
      vista.disconnect()
      window.removeEventListener("beforeprint", parti)
    }
  }, [entra])

  const telefono = formato === "telefono"
  const colonna = telefono ? undefined : campata(colonne)
  const [pad, padVar] = passi(padding)
  const [spazio, spazioVar] = passi(gap)
  const vecchio = useFoglio() === "vecchio"
  const sezione = (
    <section
      ref={carta}
      className="al-c-carta__blocco-1"
      data-col={colonna === undefined ? undefined : String(colonne)}
      aria-label={etichetta}
      data-tono={tono}
      data-formato={telefono ? "telefono" : "desktop"}
      data-pad={pad}
      data-gap={spazio}
      data-disp={griglia ? "grid" : "flex"}
      data-allinea={allinea}
      data-giustifica={giustifica}
      data-flex={flex}
      data-anello={anello}
      data-entrata={entra ? "si" : undefined}
      style={
        {
          "--carta-ritardo": entra ? `${ritardo}ms` : undefined,
          "--carta-colonna": colonna,
          "--carta-griglia": griglia,
          "--carta-pad": padVar,
          "--carta-gap": spazioVar,
        } as CSSProperties
      }
    >
      {vecchio ? <Tema foglio="vecchio">{children}</Tema> : children}
    </section>
  )
  // on a page still on the old copy the card itself is the new sheet's, its inside the old one's
  return vecchio ? <Tema foglio="nuovo">{sezione}</Tema> : sezione
}
