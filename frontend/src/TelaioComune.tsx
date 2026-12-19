import type { CSSProperties, MouseEvent } from "react"
import { Link } from "react-router"

import { RiquadroDellaScansione, type StatoScansione, statoDi, useStato } from "./Scansiona"
import { IconaATratto } from "./componenti/IconaATratto"
import { Tema } from "./componenti/Tema"
import { numero, t } from "./i18n"
import { ALTRO_TELEFONO, paginaDi, pagineDi } from "./pagine"

/**
 * Cio' che il telaio del desktop e del telefono condividono (cosa e' aperto, il titolo), e i pezzi
 * del telefono che anche il Planner usa: col foglio vecchio, finche' il telefono non si rifa'
 * (passo 48; la consegna v139 non ha piu' il telefono).
 */

/** Cio' che il telaio apre, uno alla volta. */
export type Aperto = "altro" | "imp" | "todo" | "notte" | "cerca"

/** Il telaio condiviso fra desktop e telefono: cosa e' aperto, come si apre, a chi torna il fuoco. */
export type Comandi = {
  aperto: Aperto | null
  tocca: (quale: Aperto) => (e: MouseEvent) => void
  segna: (quale: Aperto) => (e: HTMLElement | null) => void
  chiudiCerca: (riportaIlFuoco: boolean) => void
  apri: (quale: Aperto | null) => void
}

// SVG path of the search magnifier icon
export const LENTE = "M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM20 20l-4-4"

/** Un'icona a tratto del telefono o del suo menu (`menu`). */
export function Tratto({
  d,
  lato,
  spessore = 1.6,
  menu = false,
}: {
  d: string
  lato: number
  spessore?: number
  menu?: boolean
}) {
  return (
    <IconaATratto
      className={menu ? "al-c-menu__grafico-1" : "al-c-telaio__grafico-1"}
      d={d}
      lato={lato}
      spessore={spessore}
    />
  )
}

/** Il conto di Da confermare del telefono, col battito e l'alone (`alPulse`, `alHalo`). */
export function Conto({ n }: { n: number }) {
  const alone = {
    position: "absolute",
    inset: 0,
    borderRadius: 999,
    "--h": "var(--da-confermare-fondo)",
    animation: "alHalo 1.6s ease-out infinite",
  }
  return (
    <span style={{ position: "relative", display: "inline-grid", placeItems: "center" }}>
      <span style={alone as CSSProperties} />
      <span
        style={{
          position: "relative",
          background: "var(--da-confermare-fondo)",
          color: "var(--da-confermare-testo)",
          borderRadius: 999,
          padding: "1px 8px",
          fontWeight: 600,
          fontSize: 13,
          animation: "alPulse 1.6s ease-in-out infinite",
        }}
      >
        {numero(n)}
      </span>
    </span>
  )
}

/** Il segno della scansione sulla scheda Altro del telefono: l'anello che gira, o "!" ambra. */
export function SegnoDellaScheda({ stato }: { stato: StatoScansione }) {
  if (stato === "ferma") return null
  const giro = stato === "in corso"
  return (
    <span aria-hidden="true" data-segno-scheda={giro ? "giro" : "avviso"}>
      {giro ? null : "!"}
    </span>
  )
}

// [T] the phone menu's icons (Menu.dc.html v76 `IC`), by address
const ICONE: Record<string, string> = {
  "/piano-della-notte": "M4 7h7M14 7h6M4 12h11M18 12h2M4 17h3M10 17h10",
  "/planner": "M12 3l2.6 5.6 6 .7-4.5 4.1 1.2 6L12 16.4l-5.3 3 1.2-6-4.5-4.1 6-.7z",
  "/selezione-dei-frame": "M4 5h16v14H4zM4 15l4-4 3 3 4-5 5 6M8 9h.01",
  "/attrezzatura": "M3 14l12-6 2 4-12 6zM15 8l3-1.5 2 4-3 1.5M9 16l-2 5M11 15l2 6",
  "/progetti": "M12 3v3M12 18v3M3 12h3M18 12h3M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8z",
  "/statistiche": "M5 20v-9M12 20V5M19 20v-7M3 20h18",
  "/impostazioni": "M4 7h10M18 7h2M4 17h4M12 17h8M16 5v4M10 15v4",
}

/** Il menu Altro del telefono (tavola `Menu` v76): la scansione in testa quando c'e', poi le
 *  pagine fuori dalla bolla; `posto` dice dove sta (app.css): sopra la bolla o sopra il cielo. */
export function MenuTelefono({ posto = "bolla" }: { posto?: "bolla" | "cielo" }) {
  const acceso = statoDi(useStato().data) !== "ferma"
  return (
    <div
      className="al-c-menu__colonna-1 app-telaio"
      data-menu="1"
      role="menu"
      aria-label={t("frame.more.menu")}
      data-posto={posto}
    >
      {acceso && (
        // the scan's card is the desktop's, on the delivery's sheet
        <Tema foglio="nuovo">
          <RiquadroDellaScansione />
        </Tema>
      )}
      {pagineDi(ALTRO_TELEFONO).map((p) => (
        <Link className="al-c-menu__riga-6" to={p.a} role="menuitem" key={p.a}>
          <Tratto lato={20} menu d={ICONE[p.a] ?? ""} />
          <span className="al-c-menu__testo-5">{t(p.chiave)}</span>
        </Link>
      ))}
    </div>
  )
}

/** Il titolo della pagina aperta; sul telefono i nomi lunghi si accorciano come nella tavola. */
export function titoloDi(pathname: string, telefono: boolean): string {
  const qui = paginaDi(pathname)
  if (!qui) return t("nav.unknown")
  return telefono && qui.a === "/selezione-dei-frame" ? t("frame.title.selection") : t(qui.chiave)
}
