import { useQuery } from "@tanstack/react-query"
import {
  type KeyboardEvent,
  type MouseEvent,
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
} from "react"
import { Link, useNavigate } from "react-router"

import { useApriOggetto } from "./apriOggetto"
import { api } from "./api/client"
import { ATTESA_DELLA_PAROLA_MS } from "./api/rilettura"
import { useFormato } from "./componenti/formato"
import { Icona } from "./componenti/Icona"
import type { RigaDelModulo } from "./componenti/Modulo"
import { Pillola } from "./componenti/Pillola"
import { RigaElenco } from "./componenti/RigaElenco"
import { type Chiave, numero, t, maiuscola, minuscola } from "./i18n"
import { pagineAccese } from "./pagine"
import { usePreferenze } from "./preferenze"
import { type Voce, SEGNI, contoDi, gruppiDi } from "./ricercaVoci"
import { percentualeDi, statoDi, useStato } from "./Scansiona"

// DOM id of the search results list, prefix of each result's id
const MENU = "cerca-lista"

/** L'aiuto del campo vuoto: cosa si cerca, con un esempio; attrezzatura, sito e progetto dal tuo
 *  archivio. */
const AIUTO: readonly {
  nome: Chiave
  esempio?: Chiave
  segno: string
  dato?: "gear" | "site" | "project"
}[] = [
  { nome: "ui.word.objects", esempio: "search.help.objects.e", segno: SEGNI.oggetti },
  { nome: "nav.nights", esempio: "search.help.nights.e", segno: SEGNI.notti },
  { nome: "nav.projects", segno: SEGNI.progetti, dato: "project" },
  { nome: "nav.gear", segno: SEGNI.attrezzatura, dato: "gear" },
  { nome: "ui.word.sites", segno: SEGNI.siti, dato: "site" },
  { nome: "nav.settings", esempio: "search.help.settings.e", segno: SEGNI.impostazioni },
  { nome: "search.group.pages", esempio: "nav.weather", segno: SEGNI.pagine },
]

/** Muove un elemento come la tavola (`an`): niente col movimento ridotto o senza `animate`. */
function muovi(el: Element | null | undefined, kf: Keyframe[], o: KeyframeAnimationOptions): Animation | null {
  if (!el || typeof el.animate !== "function" || window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) return null
  return el.animate(kf, { duration: 260, easing: "cubic-bezier(.2,.7,.2,1)", fill: "backwards", ...o })
}

// [T] Cerca.dc.html:43-46 how the window comes in and goes out, phone page or desktop window
const ENTRA_TEL = "translateY(var(--s-6))"
// desktop window coming in
const ENTRA_DESK = "translateY(calc(-1 * var(--s-3))) scale(.98)"
// desktop window going out
const ESCE_DESK = "translateY(calc(-1 * var(--z-6))) scale(.98)"

/**
 * Cerca (tavola `componenti/Cerca` v139; contratto in `docs/domini/navigazione.md`): sul desktop
 * una finestra al centro sopra un velo, sul telefono una pagina intera con Annulla.
 *
 * - **L'indirizzo di una voce nasce qui**: la rotta dice chi e', le pagine stanno nel frontend.
 * - **Il fuoco resta nel campo**: le frecce spostano `aria-activedescendant`.
 * - **Chi chiude con Esc, Annulla o il velo ritrova il fuoco sul bottone; chi apre una voce no**.
 */
export function Ricerca({ onChiudi }: { onChiudi: (riportaIlFuoco: boolean) => void }) {
  const vai = useNavigate()
  const apriOggetto = useApriOggetto()
  const tel = useFormato() === "telefono"
  const [testo, setTesto] = useState("")
  const [chiesto, setChiesto] = useState("")
  const [scelta, setScelta] = useState(0)
  const campo = useRef<HTMLInputElement>(null)
  const velo = useRef<HTMLDivElement>(null)
  const pannello = useRef<HTMLDivElement>(null)
  const esce = useRef(false)
  const lavoro = useStato().data

  useEffect(() => {
    const dopo = setTimeout(() => setChiesto(testo.trim()), ATTESA_DELLA_PAROLA_MS)
    return () => clearTimeout(dopo)
  }, [testo])

  // anche il campo vuoto chiede: l'aiuto prende gli esempi e "archivio vuoto" dalla rotta
  const risposta = useQuery({
    queryKey: ["search", chiesto],
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/search", { params: { query: { q: chiesto } } })
      if (error) throw new Error(t("state.unreachable"))
      return data
    },
  })
  useEffect(() => setScelta(0), [risposta.data])

  useLayoutEffect(() => {
    campo.current?.focus({ preventScroll: true })
    if (tel) muovi(pannello.current, [{ opacity: 0, transform: ENTRA_TEL }, { opacity: 1, transform: "none" }], { duration: 280 })
    else {
      muovi(velo.current, [{ opacity: 0 }, { opacity: 1 }], { duration: 200 })
      muovi(pannello.current, [{ opacity: 0, transform: ENTRA_DESK }, { opacity: 1, transform: "none" }], { duration: 240 })
    }
  }, [tel])

  function chiudi(riportaIlFuoco: boolean) {
    if (esce.current) return
    esce.current = true
    const via = tel ? ENTRA_TEL : ESCE_DESK
    const a = muovi(pannello.current, [{ opacity: 1, transform: "none" }, { opacity: 0, transform: via }], { duration: 160, easing: "ease-in", fill: "forwards" })
    if (!a) return onChiudi(riportaIlFuoco)
    if (!tel) muovi(velo.current, [{ opacity: 1 }, { opacity: 0 }], { duration: 160, fill: "forwards" })
    a.onfinish = () => onChiudi(riportaIlFuoco)
  }
  function apri(voce: Voce) {
    onChiudi(false)
    if (voce.oggetto && apriOggetto) apriOggetto(voce.oggetto.chiave, voce.oggetto.nome)
    else void vai(voce.a)
  }

  const scritto = testo.trim() !== ""
  // La risposta vale solo per il testo che l'ha chiesta: nel ritardo dopo una lettera il menu di
  // prima non si mostra, o Invio aprirebbe la voce di un'altra ricerca.
  const cerco = scritto && (chiesto !== testo.trim() || risposta.isFetching)
  // v60: mentre cerca o se AstroLog non risponde, niente righe
  const ferma = cerco || risposta.isError
  const pagine = pagineAccese(usePreferenze().data?.values)
  const gruppi = scritto && !ferma ? gruppiDi(risposta.data, chiesto, pagine) : []
  const voci = gruppi.flatMap((g) => g.voci)
  const sel = Math.min(scelta, Math.max(0, voci.length - 1))
  const niente = scritto && !ferma && voci.length === 0
  const nota = notaDi(risposta.isError, cerco, risposta.data?.archive_empty === true, lavoro)

  useEffect(() => {
    pannello.current?.querySelectorAll("[data-an=riga]").forEach((e, i) => {
      muovi(e, [{ opacity: 0, transform: "translateY(var(--z-6))" }, { opacity: 1, transform: "none" }], { duration: 220, delay: Math.min(i, 10) * 25 })
    })
  }, [chiesto, ferma])

  function scegli(n: number) {
    setScelta(n)
    document.getElementById(`${MENU}-${n}`)?.scrollIntoView?.({ block: "nearest" })
  }
  function tasti(e: KeyboardEvent<HTMLInputElement>) {
    if (e.key === "Escape") {
      // qui si ferma: il telaio non deve chiudere anche altro con lo stesso tasto
      e.stopPropagation()
      e.preventDefault()
      chiudi(true)
    } else if ((e.key === "ArrowDown" || e.key === "ArrowUp") && voci.length > 0) {
      e.preventDefault()
      scegli((sel + (e.key === "ArrowDown" ? 1 : -1) + voci.length) % voci.length)
    } else if (e.key === "Enter") {
      e.preventDefault()
      const voce = voci[sel]
      if (voce) apri(voce)
    }
  }
  // finestra modale: Tab gira fra cio' che sta dentro; voci e Planner no (tabindex -1)
  function giro(e: KeyboardEvent<HTMLDivElement>) {
    if (e.key !== "Tab") return
    const dentro = [...e.currentTarget.querySelectorAll<HTMLElement>("input, a[href]:not([tabindex='-1']), button")]
    const qui = dentro.indexOf(document.activeElement as HTMLElement)
    e.preventDefault()
    dentro[(qui + (e.shiftKey ? -1 : 1) + dentro.length) % dentro.length]?.focus()
  }
  function fuori(e: MouseEvent<HTMLDivElement>) {
    if (e.target === e.currentTarget) chiudi(true)
  }

  let posto = 0
  return (
    <div
      className="al-c-cerca al-carattere al-tinta--testo"
      ref={velo}
      data-menu="1"
      data-formato={tel ? "telefono" : "desktop"}
      onMouseDown={fuori}
    >
      <div
        className="al-pannello al-c-cerca__pannello"
        ref={pannello}
        role="dialog"
        aria-modal="true"
        aria-label={t("search.open")}
        onKeyDown={giro}
      >
        <div className="al-pannello__testa al-c-cerca__testa">
          <Icona nome="lente" classe="al-testo--tenue" />
          <input
            className="al-campo al-flessibile"
            ref={campo}
            value={testo}
            onChange={(e) => setTesto(e.target.value)}
            onKeyDown={tasti}
            role="combobox"
            aria-expanded={voci.length > 0}
            aria-controls={MENU}
            aria-activedescendant={voci.length > 0 && !tel ? `${MENU}-${sel}` : undefined}
            aria-autocomplete="list"
            aria-label={t("search.label")}
            placeholder={t(tel ? "search.open" : "search.label")}
          />
          {tel ? (
            <a
              className="al-bottone al-bottone--testo"
              href="#"
              onClick={(e) => {
                e.preventDefault()
                chiudi(true)
              }}
            >
              {t("action.cancel")}
            </a>
          ) : (
            <Pillola esito="contorno" testo={t("search.key.esc")} dimensione="piccola" />
          )}
        </div>
        <div className="al-colonna al-c-cerca__lista" id={MENU} role="listbox" aria-label={t("search.found")} aria-busy={cerco}>
          {nota && (
            <p className="al-riga al-spazio-3 al-c-cerca__voce al-testo al-testo--piccolo" aria-live="polite">
              <span className={nota.avviso ? "al-segno al-segno--avviso" : "al-segno al-segno--neutra"} aria-hidden="true">
                {nota.segno}
              </span>
              <span>{nota.testo}</span>
            </p>
          )}
          {!scritto && (
            <div className="al-colonna al-spazio-3 al-c-cerca__voce">
              <span className="al-testo al-testo--piccolo al-testo--tenue">{t("search.help")}</span>
              {AIUTO.map((a) => {
                const esempio = a.dato ? risposta.data?.examples[a.dato] : a.esempio && t(a.esempio)
                return (
                  <span
                    className="al-riga al-spazio-3 al-testo al-testo--testo"
                    key={a.nome}
                    title={esempio ? `${maiuscola(t(a.nome))} \u00b7 ${esempio}` : maiuscola(t(a.nome))}
                  >
                    <span className="al-segno al-segno--neutra" aria-hidden="true">
                      <Icona nome={a.segno} />
                    </span>
                    {/* v79: one line with the dots, all of it in the title */}
                    <span className="al-testo--una-riga">
                      <b className="al-testo al-testo--forte">{maiuscola(t(a.nome))}</b>
                      {esempio && <span className="al-testo--tenue">{` \u00b7 ${esempio}`}</span>}
                    </span>
                  </span>
                )
              })}
            </div>
          )}
          {niente && (
            <div className="al-colonna al-spazio-2 al-c-cerca__voce" aria-live="polite">
              <span className="al-pannello__titolo">{t("search.none", { q: chiesto })}</span>
              <span className="al-testo al-testo--testo al-testo--tenue">{t("search.nothing.why")}</span>
            </div>
          )}
          {gruppi.map((g) => (
            <div className="al-colonna" role="group" aria-label={`${minuscola(t(g.titolo))}, ${contoDi(g)}`} key={g.titolo}>
              <div className="al-testo al-testo--nota al-testo--tenue al-c-cerca__gruppo" aria-hidden="true">
                {[minuscola(t(g.titolo)), g.perche].filter(Boolean).join(" ")} {`\u00b7 ${contoDi(g)}`}
              </div>
              {g.voci.map((v) => {
                const qui = posto++
                const su = !tel && qui === sel
                return (
                  // role=none: in a listbox the group holds options, not layout boxes (axe)
                  <div className="al-riga al-spazio-1" role="none" data-an="riga" key={`${v.a} ${v.nome}`}>
                    <span className="al-flessibile al-c-cerca__riga" role="none">
                      <RigaElenco
                        id={`${MENU}-${qui}`}
                        ruolo="option"
                        attiva={su}
                        icona={g.segno}
                        titolo={v.nome}
                        nome={v.accanto}
                        info={v.dice || undefined}
                        pillola={su && <Pillola esito="contorno" testo={t("search.key.enter")} dimensione="piccola" />}
                        onScegli={() => apri(v)}
                        onPassa={() => !tel && qui !== sel && setScelta(qui)}
                      />
                    </span>
                    {v.planner && (
                      <Link
                        className="al-bottone al-bottone--testo al-bottone--blocco al-bottone--a-sinistra"
                        to={v.planner}
                        // a listbox holds no links (axe): a shortcut for the mouse, the keyboard
                        // reaches the Planner from the object window
                        aria-hidden="true"
                        tabIndex={-1}
                        title={t("search.planner.aria", { nome: v.nome })}
                        onClick={() => onChiudi(false)}
                      >
                        {t("search.planner")}
                      </Link>
                    )}
                  </div>
                )
              })}
            </div>
          ))}
        </div>
        {!tel && (
          <div className="al-riga al-spazio-5 al-separato al-separato--riga al-testo al-testo--nota al-testo--tenue al-c-cerca__piede" aria-hidden="true">
            <span>{t("search.keys.choose")}</span>
            <span>{t("search.keys.open")}</span>
            <span>{t("search.keys.close")}</span>
          </div>
        )}
      </div>
    </div>
  )
}

/** La riga in testa ai trovati (tavola, `nota`): una sola, la piu' urgente. */
function notaDi(fallita: boolean, cerco: boolean, vuoto: boolean, lavoro: Parameters<typeof statoDi>[0]): RigaDelModulo | null {
  if (fallita) return { segno: "!", testo: t("state.unreachable"), avviso: true }
  if (cerco) return { segno: "\u2026", testo: t("search.searching") }
  if (vuoto) return { segno: "?", testo: t("search.note.empty") }
  if (statoDi(lavoro) !== "in corso") return null
  const pct = percentualeDi(lavoro)
  return { segno: "\u2026", testo: pct === null ? t("search.note.scan.nopct") : t("search.note.scan", { pct: numero(pct) }) }
}
