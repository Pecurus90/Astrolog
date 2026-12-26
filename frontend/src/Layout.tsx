import { type ReactNode, useCallback, useEffect, useRef, useState } from "react"
import { Link, useLocation } from "react-router"

import { CornicePiena } from "./cornicePiena"
import { FinestraDellOggetto } from "./FinestraDellOggetto"
import { useScriviModo } from "./ImpostazioniGenerale"
import { Menu } from "./Menu"
import { PannelloDaConfermare } from "./PannelloDaConfermare"
import { Ricerca } from "./Ricerca"
import {
  AvvisiDellaScansione,
  SegnoDellaScansione,
  nomeConScansione,
  statoDi,
  useFineDelLavoro,
  useStato,
} from "./Scansiona"
import { PannelloStanotte, usePastiglia } from "./Stanotte"
import { type Aperto, type Comandi, titoloDi } from "./TelaioComune"
import { CORPO_TELEFONO, COLONNA_TELEFONO, CodaTelefono, TestaTelefono } from "./TelaioTelefono"
import { useRevisione } from "./api/revisione"
import { useTestaDellaTorre } from "./api/torre"
import { useFormato } from "./componenti/formato"
import { gesto } from "./componenti/gesto"
import { Icona } from "./componenti/Icona"
import { Pillola } from "./componenti/Pillola"
import { Tema, useTema } from "./componenti/Tema"
import { numero, t, maiuscola } from "./i18n"
import { type Pagina, pagineAccese, paginaDi } from "./pagine"
import { usePreferenze } from "./preferenze"

/**
 * Il telaio (tavola `Telaio` v139; contratto in `docs/domini/navigazione.md`): sul desktop la
 * testa con le pillole, Altro, Stanotte, Da confermare, Cerca e l'ingranaggio, sul foglio della
 * consegna; sul telefono la testa e la bolla di vetro (`TestaTelefono`, `CodaTelefono`), v76 col
 * foglio vecchio fino al passo 48. Il corpo e' uno, qui, per le due forme.
 *
 * - **Qui non si calcola niente**: il conto e le sezioni da confermare arrivano da `GET /review`,
 *   la scansione da `GET /pipeline/status`, Stanotte da `GET /tonight`.
 * - **Un menu aperto alla volta** (`aperto`), come nella tavola: Esc lo chiude e riporta il
 *   fuoco a chi l'ha aperto, il clic fuori lo chiude, le frecce girano fra le voci, Ctrl K apre Cerca.
 * - **Il tema salvato veste tutto il telaio** (`Tema`); il corpo del telefono porta la copia
 *   vecchia fino al passo 48.
 */

/** "Vai al contenuto" (WCAG 2.4.1): hidden until focused, then a full button (2.4.7). The
 *  sheet has no focus-revealed class: the focus swaps the delivery's classes. Desktop only. */
function SaltaAlContenuto({ tel }: { tel: boolean }) {
  const [fuoco, setFuoco] = useState(false)
  if (tel) return null
  return (
    <a
      className={fuoco ? "al-bottone al-bottone--pieno" : "al-solo-voce"}
      href="#contenuto"
      onFocus={() => setFuoco(true)}
      onBlur={() => setFuoco(false)}
    >
      {t("frame.skip")}
    </a>
  )
}

// The control tower's address, opened from its round mark alone.
const TORRE = "/torre-di-controllo"

// [T] Telaio.dc.html: Ctrl K (Cmd K on a Mac) is the key the Cerca button declares
const SUL_MAC = typeof navigator !== "undefined" && /Mac|iPhone|iPad/.test(navigator.platform)

/** Lo stato dei menu del telaio e i tasti della tavola (`componentDidMount`): Esc, frecce, Ctrl K,
 *  clic fuori, e il fuoco sulla prima voce di un menu appena aperto. */
function useComandi(): Comandi {
  const dove = useLocation()
  const [aperto, setAperto] = useState<Aperto | null>(null)
  const apritori = useRef<Partial<Record<Aperto, HTMLElement | null>>>({})
  // cambiare pagina chiude: la voce scelta e' gia' la risposta
  useEffect(() => setAperto(null), [dove.pathname])

  const torna = useCallback((quale: Aperto) => apritori.current[quale]?.focus(), [])
  useEffect(() => {
    function giu(e: globalThis.MouseEvent) {
      if (e.target instanceof Element && e.target.closest("[data-menu]")) return
      setAperto(null)
    }
    function tasto(e: KeyboardEvent) {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault()
        setAperto("cerca")
        return
      }
      // la ricerca tiene i suoi tasti: Esc la chiude da se', le frecce scelgono fra i trovati
      if (aperto === null || aperto === "cerca") return
      if (e.key === "Escape") {
        setAperto(null)
        torna(aperto)
      } else if (e.key === "ArrowDown" || e.key === "ArrowUp") {
        const voci = [
          ...document.querySelectorAll<HTMLElement>(
            ".al-c-menu__colonna-1[role=menu] [role=menuitem]",
          ),
        ]
        if (voci.length === 0) return
        const qui = voci.indexOf(document.activeElement as HTMLElement)
        const dopo =
          e.key === "ArrowDown" ? (qui + 1) % voci.length : (qui - 1 + voci.length) % voci.length
        voci[dopo]?.focus()
        e.preventDefault()
      }
    }
    document.addEventListener("mousedown", giu)
    document.addEventListener("keydown", tasto)
    return () => {
      document.removeEventListener("mousedown", giu)
      document.removeEventListener("keydown", tasto)
    }
  }, [aperto, torna])
  // un menu appena aperto porta il fuoco alla sua prima voce
  useEffect(() => {
    if (aperto !== "altro" && aperto !== "pian" && aperto !== "imp") return
    document
      .querySelector<HTMLElement>(".al-c-menu__colonna-1[role=menu] [role=menuitem]")
      ?.focus({ preventScroll: true })
  }, [aperto])

  return {
    aperto,
    tocca: (quale) =>
      gesto(() => {
        const chiude = aperto === quale
        setAperto(chiude ? null : quale)
        if (chiude) torna(quale)
      }),
    segna: (quale) => (e) => {
      apritori.current[quale] = e
    },
    chiudiCerca: (riportaIlFuoco) => {
      setAperto(null)
      if (riportaIlFuoco) torna("cerca")
    },
    apri: setAperto,
  }
}

// App frame around every page: skip link, theme, desktop or phone head, main, phone tail.
// [T] Telaio.dc.html: the desktop's frame on the page's grey, full height
const CORNICE = { "data-cornice": "si", "data-sfondo": "pagina", "data-alto": "si" }
// [T] Telaio 104-110, Planner 969 `pienoD`: the Inquadratura fills the window, no margins
const PIENO = { "data-pieno": "si", "data-sfondo": "telaio", "data-alto": "si" }

/** The app's frame around every page: desktop head (v139) or phone head and bubble (v76). */
export function Layout({ children }: { children: ReactNode }) {
  const formato = useFormato()
  const comandi = useComandi()
  useFineDelLavoro()
  const dove = useLocation()
  const tel = formato === "telefono"
  // a page that fills the window asks for it (the Planner's Inquadratura, once its object is here)
  const [piena, setPiena] = useState(false)
  // one tree for both forms, main in the same place: crossing 700 px keeps the page (Issue #61)
  return (
    // object window outside the frame: its Esc closes it alone
    <FinestraDellOggetto>
      {/* v78: no min-width (with the scrollbar it scrolled 15 px), side margins in the sheet */}
      {/* phone frame on the old copy (step 48), desktop on the delivery's; a sheet on both,
          so crossing 700 px keeps one tree and main does not remount (Issue #61) */}
      <Tema foglio={tel ? "vecchio" : "nuovo"}>
        <div
          className={tel ? "al-riquadro__riga" : "al-c-telaio__blocco-2"}
          {...(tel ? {} : piena ? PIENO : CORNICE)}
        >
          <div
            className={
              tel
                ? COLONNA_TELEFONO
                : "al-c-telaio__colonna-1 al-carattere al-testo al-testo--testo al-testo--pieno"
            }
            data-formato={tel ? "telefono" : undefined}
          >
            <SaltaAlContenuto tel={tel} />
            {tel ? <TestaTelefono comandi={comandi} /> : <TestaDesktop comandi={comandi} />}
            {/* desktop: the page's cards stack in the frame's column, as on the board */}
            <main
              className={tel ? CORPO_TELEFONO : "al-colonna al-spazio-5 al-riducibile"}
              id="contenuto"
              tabIndex={-1}
            >
              <h1 className="al-solo-voce">{titoloDi(dove.pathname, tel)}</h1>
              <AvvisiDellaScansione />
              <CornicePiena.Provider value={setPiena}>{children}</CornicePiena.Provider>
            </main>
            {tel && <CodaTelefono comandi={comandi} />}
          </div>
        </div>
      </Tema>
    </FinestraDellOggetto>
  )
}

/** La testa del desktop, sopra il corpo nella colonna del telaio (Telaio.dc.html v139 17-38). */
function TestaDesktop({ comandi }: { comandi: Comandi }) {
  const dove = useLocation()
  const qui = paginaDi(dove.pathname)
  const revisione = useRevisione().data
  const quante = revisione?.to_confirm ?? 0
  const scansione = statoDi(useStato().data)
  const torre = useTestaDellaTorre().data
  const { aperto, tocca, segna } = comandi
  const nomeImp = nomeConScansione(t("nav.settings"), scansione)
  const pagine = pagineAccese(usePreferenze().data?.values, qui?.a)
  const [casa, ...pillole] = pagine.filter((p) => p.posto === "pillole")
  return (
    <header className="al-c-telaio__riga-1">
      <div className="al-c-telaio__testa">
        <div
          className="al-riga al-spazio-3 al-testo al-testo--titolo al-testo--forte"
          role="img"
          aria-label={t("app.title")}
        >
          <span className="al-c-telaio__tondo-1" aria-hidden="true">
            <span className="al-c-telaio__tondo-2" />
          </span>
          <span aria-hidden="true">AstroLog</span>
        </div>
        <nav
          className="al-scelta al-scelta--segmentato al-c-telaio__riga-3"
          aria-label={t("frame.nav.label")}
        >
          {casa && <PillolaDellaPagina p={casa} qui={qui} />}
          <VoceColMenu tipo="pianifica" quale="pian" qui={qui} comandi={comandi} />
          {pillole.map((p) => (
            <PillolaDellaPagina key={p.a} p={p} qui={qui} />
          ))}
          <VoceColMenu tipo="altro" quale="altro" qui={qui} comandi={comandi} />
        </nav>
        <div className="al-c-telaio__riga-6">
          {torre?.connected && <TondoDellaTorre lavorano={torre.working} qui={qui} />}
          <span className="al-c-telaio__notte-ancora" data-menu="1">
            <Pastiglia comandi={comandi} />
            {aperto === "notte" && <PannelloStanotte />}
          </span>
          {qui?.a !== "/da-confermare" && (
            <span className="al-comune__blocco-8" data-menu="1">
              <a
                className="al-bottone al-bottone--tenue"
                href="#"
                onClick={tocca("todo")}
                ref={segna("todo")}
                aria-haspopup="dialog"
                aria-expanded={aperto === "todo"}
                // narrow head shows only the sign: the name stays in the label
                aria-label={
                  quante > 0
                    ? t("dashboard.redo.toConfirm", { n: numero(quante) })
                    : t("nav.review")
                }
              >
                <Icona nome="cerchio-spunta" classe="al-c-telaio__todo-segno" />
                <span className="al-c-telaio__todo-t">{t("nav.review")}</span>
                {quante > 0 && (
                  <Pillola esito="incerta" segno="" dimensione="piccola" testo={numero(quante)} />
                )}
              </a>
              {aperto === "todo" && (
                <PannelloDaConfermare quante={quante} sezioni={revisione?.sections ?? []} />
              )}
            </span>
          )}
          <a
            className="al-bottone al-bottone--tenue al-c-telaio__riga-9"
            href="#"
            data-menu="1"
            onClick={tocca("cerca")}
            // open: the field keeps the focus, or its blur would close it before the click toggles
            onMouseDown={(e) => aperto === "cerca" && e.preventDefault()}
            ref={segna("cerca")}
            aria-haspopup="dialog"
            aria-expanded={aperto === "cerca"}
            title={t("frame.search.title", {
              cerca: t("search.open"),
              tasto: t(SUL_MAC ? "search.key.shortcut.mac" : "search.key.shortcut"),
            })}
            aria-label={t("search.label")}
          >
            <Icona nome="lente" />
            {!torre?.connected && <span className="al-c-telaio__cerca-t">{t("search.open")}</span>}
          </a>
          {aperto === "cerca" && (
            <Tema foglio="nuovo">
              <Ricerca onChiudi={comandi.chiudiCerca} />
            </Tema>
          )}
          <TondoDelModo />
          <span className="al-c-telaio__riga-10" data-menu="1">
            <a
              className="al-bottone al-bottone--tenue al-bottone--icona al-c-telaio__tondo-4"
              href="#"
              onClick={tocca("imp")}
              ref={segna("imp")}
              aria-haspopup="menu"
              aria-expanded={aperto === "imp"}
              title={nomeImp}
              aria-label={nomeImp}
            >
              <Icona nome="impostazioni" />
              <SegnoDellaScansione stato={scansione} />
            </a>
            {aperto === "imp" && <Menu tipo="impostazioni" />}
          </span>
        </div>
      </div>
    </header>
  )
}

/** The control tower's round mark (Telaio 24/12): there while a computer has the plugin, its ring
 *  turning while a setup shoots; beside it Cerca is the lens alone. */
function TondoDellaTorre({ lavorano, qui }: { lavorano: number; qui: Pagina | undefined }) {
  const nome = t("tower.head", {
    stato: lavorano > 0 ? t("tower.working", { n: numero(lavorano) }) : t("tower.working.none"),
  })
  return (
    <Link
      className="al-bottone al-bottone--tenue al-bottone--icona al-c-telaio__tondo-4"
      to={TORRE}
      title={nome}
      aria-label={nome}
      aria-current={qui?.a === TORRE ? "page" : undefined}
    >
      <Icona nome="torre" />
      {lavorano > 0 && <span aria-hidden="true" className="al-c-telaio__segno-giro" />}
    </Link>
  )
}

/** A page's pill in the head; the open page's is lit. */
function PillolaDellaPagina({ p, qui }: { p: Pagina; qui: Pagina | undefined }) {
  return (
    <Link className="al-scelta__voce" to={p.a} aria-current={p.a === qui?.a ? "page" : undefined}>
      {t(p.chiave)}
    </Link>
  )
}

/** Pianifica and Altro (Telaio 24/12): a pill that opens its menu of pages, lit when one of them
 *  is the open page. */
function VoceColMenu({
  tipo,
  quale,
  qui,
  comandi,
}: {
  tipo: "pianifica" | "altro"
  quale: Aperto
  qui: Pagina | undefined
  comandi: Comandi
}) {
  const aperta = comandi.aperto === quale
  return (
    <span className="al-comune__riga-34" data-menu="1">
      <a
        className="al-scelta__voce"
        href="#"
        onClick={comandi.tocca(quale)}
        ref={comandi.segna(quale)}
        aria-haspopup="menu"
        aria-expanded={aperta}
        aria-current={qui?.posto === tipo ? "page" : undefined}
      >
        {t(tipo === "altro" ? "frame.more" : "frame.plan")}
        <Icona nome={aperta ? "su" : "giu"} piccola />
      </a>
      {aperta && <Menu tipo={tipo} />}
    </span>
  )
}

/** Il tondo del modo (Telaio v139 33): salva il modo opposto a quello indossato, che con
 *  Automatico smette di seguire il sito; un salvataggio fallito lo dice nel nome del tondo. */
function TondoDelModo() {
  const scuro = useTema().modo === "scuro"
  const modo = useScriviModo()
  const verso = t(scuro ? "frame.mode.toLight" : "frame.mode.toDark")
  const nome = modo.fallito
    ? t("frame.mode.failed", { modo: verso, errore: t("state.notSaved") })
    : verso
  return (
    <a
      className="al-bottone al-bottone--tenue al-bottone--icona"
      href="#"
      onClick={gesto(() => modo.salva(scuro ? "chiaro" : "scuro"))}
      title={nome}
      aria-label={nome}
      aria-disabled={modo.occupato || undefined}
    >
      <Icona nome={scuro ? "sole" : "notte"} />
    </a>
  )
}

/** La pastiglia di Stanotte (Telaio v139 25): il sito, che apre il pannello; senza sito porta
 *  ad aggiungerlo. */
function Pastiglia({ comandi }: { comandi: Comandi }) {
  const pastiglia = usePastiglia()
  const dentro = (
    <>
      <span className="al-testo--nota al-testo--forte al-c-telaio__stanotte-t">
        {pastiglia.senzaSito ? "" : maiuscola(t("ui.word.tonight"))}
      </span>
      {/* v78: long site with the dots, whole name in the title */}
      <span className="al-c-telaio__stanotte-sito al-puntini" title={pastiglia.etichetta}>
        {pastiglia.etichetta}
      </span>
      <span className="al-c-telaio__stanotte-giu" aria-hidden="true">
        {pastiglia.sito ? "\u{25be}" : ""}
      </span>
    </>
  )
  if (pastiglia.senzaSito)
    return (
      <Link
        className="al-bottone al-bottone--tenue al-c-telaio__riga-7"
        to="/impostazioni/siti"
        aria-label={pastiglia.aria}
      >
        {dentro}
      </Link>
    )
  return (
    <a
      className="al-bottone al-bottone--tenue al-c-telaio__riga-7"
      href="#"
      onClick={comandi.tocca("notte")}
      ref={comandi.segna("notte")}
      aria-haspopup="dialog"
      aria-expanded={comandi.aperto === "notte"}
      aria-label={pastiglia.aria}
    >
      {dentro}
    </a>
  )
}
