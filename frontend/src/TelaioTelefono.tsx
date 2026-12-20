import { type CSSProperties, useEffect, useState } from "react"
import { Link, useLocation } from "react-router"

import { Ricerca } from "./Ricerca"
import {
  RiquadroDellaScansione,
  type StatoScansione,
  nomeConScansione,
  statoDi,
  useStato,
} from "./Scansiona"
import { PannelloStanotte, usePastiglia } from "./Stanotte"
import { type Comandi, titoloDi } from "./TelaioComune"
import { useRevisione } from "./api/revisione"
import { gesto } from "./componenti/gesto"
import { IconaATratto } from "./componenti/IconaATratto"
import { Tema } from "./componenti/Tema"
import { numero, t } from "./i18n"
import { ALTRO_TELEFONO, PAGINE, type Pagina, paginaDi, pagineDi } from "./pagine"

/**
 * Il telaio del telefono (Telaio v76, righe 42-68): la testa col titolo e il sito che apre
 * Stanotte, Da confermare e Cerca; sotto il corpo (che tiene `Layout`) il menu Altro e la bolla
 * di vetro in basso.
 *
 * - **La bolla chiusa e' la pagina**: toccata si allarga sulle cinque schede (Dashboard, Notti,
 *   Archivio, Meteo, Altro); una pagina fuori dalle cinque e' la sesta. Mentre si scorre si chiude.
 * - **Niente vetro accanto alla bolla** (Marco, v50: `CON=[]`), niente modo chiaro nel menu Altro
 *   (arriva col passo Tema).
 */

// The phone's column, on the old sheet until step 48; Layout writes the desktop's beside it
// in one tree, so crossing 700 px keeps the page.
export const COLONNA_TELEFONO = "al-c-telaio__colonna-2"
// The phone's body: the old sheet's third row of the frame, and the app's `telaio` container.
export const CORPO_TELEFONO = "al-c-telaio__colonna-3 app-corpo"

// [T] Telaio.dc.html `NV`: the tab icons, by address
export const ICONE: Record<string, string> = {
  "/": "M4 4h7v9H4zM13 4h7v5h-7zM13 11h7v9h-7zM4 15h7v5H4z",
  "/notti": "M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z",
  "/archivio": "M4 5h16v4H4zM5 9v10h14V9M10 13h4",
  "/meteo": "M7 18h10a4 4 0 0 0 .5-7.97A6 6 0 0 0 6 11a3.5 3.5 0 0 0 1 7z",
  altro: "M5 12h.01M12 12h.01M19 12h.01",
  "/progetti": "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8z",
  "/statistiche": "M5 20V11M12 20V5M19 20v-6",
  "/piano-della-notte": "M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5zM14 3h5M16.5 3v4",
  "/selezione-dei-frame": "M4 5h16l-6 8v6l-4-2v-4z",
  "/planner": "M12 3l2.5 6.5L21 12l-6.5 2.5L12 21l-2.5-6.5L3 12l6.5-2.5z",
  "/attrezzatura": "M4 15l11-6 2 4-11 6zM9 17l-2 4M11 16l2 5",
  "/da-confermare": "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM8 12l3 3 5-6",
  "/impostazioni":
    "M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6zM12 2v3M12 19v3M4.2 4.2l2.1 2.1M17.7 17.7l2.1 2.1M2 12h3M19 12h3M4.2 19.8l2.1-2.1M17.7 6.3l2.1-2.1",
}

// [T] Telaio.dc.html: the bubble sits 28 px over the bottom, 64 px tall, glass over the page
const POSTO_BOLLA: CSSProperties = {
  position: "sticky",
  bottom: 0,
  zIndex: 5,
  marginTop: "auto",
  height: 0,
  pointerEvents: "none",
}
// frosted-glass backdrop filter of the phone's tab bubble
const VETRO = "blur(18px) saturate(1.6)"

/** The bubble's tabs for a page: the five, and a page outside them first (the sixth). The
 *  Planner's framing on the phone draws the same tabs over the sky. */
export function schedeDelTelefono(qui: Pagina | undefined): {
  schede: string[]
  corrente: string
  fuori: boolean
} {
  const cinque = [...PAGINE.filter((p) => p.telefono).map((p) => p.a), "altro"]
  const fuori = qui !== undefined && !qui.telefono
  const corrente = qui?.a ?? "altro"
  return { schede: fuori ? [corrente, ...cinque] : cinque, corrente, fuori }
}

/** A tab's name: the page's, or Altro. */
export function nomeDellaScheda(a: string): string {
  return a === "altro" ? t("frame.more") : t(paginaDi(a)?.chiave ?? "nav.unknown")
}

/** La bolla di vetro: la pagina, e toccata le cinque schede (Telaio.dc.html:148-177). */
function Bolla({ comandi }: { comandi: Comandi }) {
  const dove = useLocation()
  const qui = paginaDi(dove.pathname)
  const stato = statoDi(useStato().data)
  const [aperta, setAperta] = useState(false)
  useEffect(() => setAperta(false), [dove.pathname])
  // scorrendo si chiude: resta la bolla, che non copre la pagina
  useEffect(() => {
    const chiudi = () => setAperta(false)
    window.addEventListener("scroll", chiudi, true)
    return () => window.removeEventListener("scroll", chiudi, true)
  }, [])

  const { schede, corrente, fuori } = schedeDelTelefono(qui)

  return (
    <div style={POSTO_BOLLA}>
      <nav
        aria-label={t("frame.tabs.label")}
        style={{
          position: "absolute",
          left: "12px",
          bottom: "28px",
          height: "64px",
          width: aperta ? "calc(100% - 24px)" : "64px",
          boxSizing: "border-box",
          padding: "5px",
          borderRadius: "32px",
          display: "flex",
          justifyContent: "center",
          overflow: "hidden",
          pointerEvents: "auto",
          background: "color-mix(in srgb, var(--carta) 90%, transparent)",
          backdropFilter: VETRO,
          WebkitBackdropFilter: VETRO,
          boxShadow: "inset 0 0 0 1px var(--linea), 0 12px 30px rgba(0,0,0,.28)",
          transition: "width .5s var(--curva-entrata)",
        }}
      >
        {schede.map((a) => {
          const su = a === corrente
          const via = (!aperta && !su) || (fuori && a === corrente && aperta)
          const altro = a === "altro"
          const stile: CSSProperties = {
            flex: "1 1 0",
            maxWidth: via ? "0px" : "90px",
            minWidth: 0,
            opacity: via ? 0 : 1,
            height: "54px",
            borderRadius: "27px",
            background:
              aperta && !via && (su || (fuori && altro)) ? "var(--carta-2)" : "transparent",
            color: su || (fuori && aperta && altro) ? "var(--accento)" : "var(--testo)",
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            justifyContent: "center",
            gap: "3px",
            padding: via ? "0" : "0 4px",
            overflow: "hidden",
            textDecoration: "none",
            position: "relative",
            transition: "max-width .5s var(--curva-entrata), opacity .3s, background .3s",
          }
          const dentro = (
            <>
              <Tratto d={ICONE[a] ?? ""} lato={22} spessore={2.1} />
              <span
                style={{
                  fontSize: "10px",
                  lineHeight: 1,
                  whiteSpace: "nowrap",
                  maxHeight: aperta ? "12px" : "0px",
                  opacity: aperta ? 1 : 0,
                  transition: "opacity .2s, max-height .3s",
                }}
              >
                {nomeDellaScheda(a)}
              </span>
              {altro && <SegnoDellaScheda stato={stato} />}
            </>
          )
          const nascosta = via ? { "aria-hidden": true, tabIndex: -1 } : {}
          if (su && !via) {
            return (
              <a
                key={a}
                href="#"
                style={stile}
                onClick={gesto(() => {
                  setAperta(!aperta)
                  comandi.apri(null)
                })}
                aria-label={
                  aperta ? nomeDellaScheda(a) : t("frame.tabs.show", { pagina: nomeDellaScheda(a) })
                }
                aria-current={a === qui?.a ? "page" : undefined}
                aria-expanded={aperta ? undefined : false}
              >
                {dentro}
              </a>
            )
          }
          if (altro) {
            return (
              <a
                key={a}
                href="#"
                style={stile}
                data-menu="1"
                onClick={comandi.tocca("altro")}
                ref={comandi.segna("altro")}
                aria-label={nomeConScansione(nomeDellaScheda(a), stato)}
                aria-haspopup="menu"
                aria-expanded={comandi.aperto === "altro"}
                {...nascosta}
              >
                {dentro}
              </a>
            )
          }
          return (
            <Link key={a} to={a} style={stile} aria-label={nomeDellaScheda(a)} {...nascosta}>
              {dentro}
            </Link>
          )
        })}
      </nav>
    </div>
  )
}

/** Il telefono sopra il corpo: testa, Cerca e Stanotte sotto la testa. Il corpo e' del telaio
 *  (`Layout`), nello stesso posto del desktop: cambiare forma non rimonta la pagina (Issue #61). */
export function TestaTelefono({ comandi }: { comandi: Comandi }) {
  const dove = useLocation()
  const qui = paginaDi(dove.pathname)
  const quante = useRevisione().data?.to_confirm ?? 0
  const pastiglia = usePastiglia()
  const { aperto, tocca, segna } = comandi
  const titolo = titoloDi(dove.pathname, true)
  const dice = (
    <>
      <b
        style={{
          fontSize: 17,
          fontWeight: 600,
          lineHeight: 1.1,
          color: "var(--testo)",
          whiteSpace: "nowrap",
          overflow: "hidden",
          textOverflow: "ellipsis",
          maxWidth: "100%",
        }}
      >
        {titolo}
      </b>
      {/* v78: long site with the dots, the arrow apart */}
      <span
        title={pastiglia.sito ?? undefined}
        style={{
          display: "flex",
          gap: 4,
          maxWidth: "100%",
          fontSize: 12,
          lineHeight: 1.2,
          color: "var(--tenue)",
          whiteSpace: "nowrap",
        }}
      >
        <span style={{ minWidth: 0, overflow: "hidden", textOverflow: "ellipsis" }}>
          {pastiglia.etichetta}
        </span>
        {pastiglia.sito && (
          <span style={{ flex: "none" }} aria-hidden="true">
            {"\u25be"}
          </span>
        )}
      </span>
    </>
  )
  const aria = t("frame.with", { nome: titolo, stato: pastiglia.aria })
  return (
    <>
      <Tema>
        <header className="al-c-telaio__riga-11 app-telaio">
          <span className="al-c-telaio__tondo-5" role="img" aria-label={t("app.title")}>
            <span className="al-c-telaio__tondo-6" />
          </span>
          {pastiglia.senzaSito ? (
            <Link className="al-c-telaio__riga-12" to="/impostazioni/siti" aria-label={aria}>
              {dice}
            </Link>
          ) : (
            <a
              className="al-c-telaio__riga-12"
              href="#"
              onClick={tocca("notte")}
              ref={segna("notte")}
              data-menu="1"
              aria-haspopup="dialog"
              aria-expanded={aperto === "notte"}
              aria-label={aria}
            >
              {dice}
            </a>
          )}
          <span className="al-c-telaio__blocco-6" />
          {qui?.a !== "/da-confermare" && (
            <Link
              className="al-c-telaio__riga-13"
              to="/da-confermare"
              aria-label={
                quante > 0 ? t("dashboard.redo.toConfirm", { n: numero(quante) }) : t("nav.review")
              }
            >
              <Tratto d={ICONE["/da-confermare"] ?? ""} lato={18} />
              {quante > 0 && <Conto n={quante} />}
            </Link>
          )}
          <a
            className="al-c-telaio__tondo-7"
            href="#"
            data-menu="1"
            onClick={tocca("cerca")}
            onMouseDown={(e) => aperto === "cerca" && e.preventDefault()}
            ref={segna("cerca")}
            aria-haspopup="dialog"
            aria-expanded={aperto === "cerca"}
            aria-label={t("search.open")}
          >
            <Tratto d={LENTE} lato={20} />
          </a>
        </header>
      </Tema>
      {aperto === "cerca" && (
        <Tema foglio="nuovo">
          <Ricerca onChiudi={comandi.chiudiCerca} />
        </Tema>
      )}
      {aperto === "notte" && (
        // the desktop's panel, on the delivery's sheet, under the phone's head
        <Tema foglio="nuovo">
          <PannelloStanotte />
        </Tema>
      )}
    </>
  )
}

/** Il telefono sotto il corpo: menu Altro e bolla di vetro. */
export function CodaTelefono({ comandi }: { comandi: Comandi }) {
  return (
    <>
      {comandi.aperto === "altro" && (
        <Tema>
          <MenuTelefono />
        </Tema>
      )}
      <Tema>
        <Bolla comandi={comandi} />
      </Tema>
    </>
  )
}

// SVG path of the search magnifier icon
const LENTE = "M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM20 20l-4-4"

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
function Conto({ n }: { n: number }) {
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
const ICONE_MENU: Record<string, string> = {
  "/piano-della-notte": "M4 7h7M14 7h6M4 12h11M18 12h2M4 17h3M10 17h10",
  "/planner": "M12 3l2.6 5.6 6 .7-4.5 4.1 1.2 6L12 16.4l-5.3 3 1.2-6-4.5-4.1 6-.7z",
  "/selezione-dei-frame": "M4 5h16v14H4zM4 15l4-4 3 3 4-5 5 6M8 9h.01",
  "/attrezzatura": "M3 14l12-6 2 4-12 6zM15 8l3-1.5 2 4-3 1.5M9 16l-2 5M11 15l2 6",
  "/progetti": "M12 3v3M12 18v3M3 12h3M18 12h3M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8z",
  "/statistiche": "M5 20v-9M12 20V5M19 20v-7M3 20h18",
  "/impostazioni": "M4 7h10M18 7h2M4 17h4M12 17h8M16 5v4M10 15v4",
}

/** Il menu Altro del telefono (tavola `Menu` v76): la scansione in testa quando c'e', poi le
 *  pagine fuori dalla bolla; `posto` dice dove sta (vecchio/telefono.css): sopra la bolla o sopra il cielo. */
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
          <Tratto lato={20} menu d={ICONE_MENU[p.a] ?? ""} />
          <span className="al-c-menu__testo-5">{t(p.chiave)}</span>
        </Link>
      ))}
    </div>
  )
}
