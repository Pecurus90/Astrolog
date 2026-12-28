import type { ReactElement } from "react"

import { Impostazioni, SEZIONI } from "./Impostazioni"
import type { Chiave } from "./i18n"
import { type Pigra, pigra } from "./pigra"

// Each page downloads when opened. Impostazioni stays: search reads its sections.
const Archivio = pigra(() => import("./Archivio"), "Archivio")
// Gear page, loaded on first open
const Attrezzatura = pigra(() => import("./Attrezzatura"), "Attrezzatura")
// "Da confermare" review page, loaded on first open
const Confermare = pigra(() => import("./Confermare"), "Confermare")
// home dashboard page, loaded on first open
const Dashboard = pigra(() => import("./Dashboard"), "Dashboard")
// weather page, loaded on first open
const Meteo = pigra(() => import("./Meteo"), "Meteo")
// Nights page, loaded on first open
const Notti = pigra(() => import("./Notti"), "Notti")
// Planner page, loaded on first open
const Planner = pigra(() => import("./Planner"), "Planner")
// Night plan page, loaded on first open
const PianoDellaNotte = pigra(() => import("./PianoDellaNotte"), "PianoDellaNotte")
// Ricerca section, loaded on first open
const PaginaRicerca = pigra(() => import("./PaginaRicerca"), "PaginaRicerca")
// Projects page, loaded on first open
const Progetti = pigra(() => import("./Progetti"), "Progetti")
// frame selection page, loaded on first open
const Selezione = pigra(() => import("./Selezione"), "Selezione")
// statistics page, loaded on first open
const Statistiche = pigra(() => import("./Statistiche"), "Statistiche")
// control tower page, loaded on first open
const Torre = pigra(() => import("./Torre"), "Torre")

/**
 * Le pagine dell'app in un posto solo: il telaio le legge da qui, e le rotte pure. Due elenchi
 * che possono divergere sono il modo in cui una voce porta a una pagina che non c'e'.
 *
 * - **L'ordine e' quello del menu del 24/12** (`docs/domini/navigazione.md`): Dashboard, il menu
 *   Pianifica, le altre pillole, il menu Altro, poi le due che hanno un posto loro (Da confermare e
 *   l'ingranaggio).
 * - **Ogni voce si vede, anche senza pagina** (Marco, 7/10/2026): una voce senza `elemento` apre
 *   la pagina "in arrivo", che lo dice, invece di sparire.
 */

/** Una sezione dentro una pagina: ha il suo indirizzo, come una pagina. Senza elemento non
 *  esiste: non e' una rotta e la navigazione a sezioni non la mostra. */
export type Sezione = {
  a: string
  chiave: Chiave
  /** The line under the name: beside the title, and in the phone's index. */
  sotto?: Chiave
  elemento?: ReactElement
  /** What the section adds to the desktop's title row (Siti: the pills of the sites). */
  testa?: ReactElement
}

/** Dove sta la voce sul desktop: fra le pillole, nel menu Pianifica o Altro, o in un posto suo (la
 *  pillola Da confermare, l'ingranaggio). */
type Posto = "pillole" | "pianifica" | "altro" | "suo"

/** A page of the app's menu: address, name, place on desktop and phone, element, sections. */
export type Pagina = {
  a: string
  chiave: Chiave
  posto: Posto
  /** La riga sotto il nome nei menu del desktop. */
  sotto?: Chiave
  /** The setting that switches the page's entry off (0); its address keeps working. */
  interruttore?: string
  /** Manca finche' la pagina non esiste: la voce apre "in arrivo". */
  elemento?: ReactElement
  /** Le sezioni che hanno un indirizzo loro. La **prima aperta** e' anche cio' che si vede
   *  aprendo l'indirizzo della pagina. */
  sezioni?: readonly Sezione[]
}

// every app page in shell order, with address, nav place and sections; shell and routes read it
export const PAGINE: readonly Pagina[] = [
  { a: "/", chiave: "nav.home", posto: "pillole", elemento: <Dashboard /> },
  {
    a: "/piano-della-notte",
    chiave: "nav.plan",
    posto: "pianifica",
    sotto: "nav.plan.sub",
    elemento: <PianoDellaNotte />,
  },
  { a: "/planner", chiave: "nav.planner", posto: "pianifica", sotto: "nav.planner.sub", elemento: <Planner /> },
  { a: "/ricerca", chiave: "nav.research", posto: "pillole", interruttore: "research_on", elemento: <PaginaRicerca /> },
  { a: "/progetti", chiave: "nav.projects", posto: "pillole", elemento: <Progetti /> },
  { a: "/notti", chiave: "nav.nights", posto: "pillole", elemento: <Notti /> },
  { a: "/meteo", chiave: "nav.weather", posto: "pillole", elemento: <Meteo /> },
  { a: "/archivio", chiave: "nav.archive", posto: "altro", sotto: "nav.archive.sub", elemento: <Archivio /> },
  { a: "/statistiche", chiave: "nav.stats", posto: "altro", sotto: "nav.stats.sub", elemento: <Statistiche /> },
  { a: "/selezione-dei-frame", chiave: "nav.selection", posto: "altro", sotto: "nav.selection.sub", elemento: <Selezione /> },
  {
    a: "/attrezzatura",
    chiave: "nav.gear",
    posto: "altro",
    sotto: "nav.gear.sub",
    elemento: <Attrezzatura />,
  },
  { a: "/da-confermare", chiave: "nav.review", posto: "suo", elemento: <Confermare /> },
  // the round mark in the head opens it, when a computer has the plugin (navigazione.md)
  { a: "/torre-di-controllo", chiave: "nav.tower", posto: "suo", elemento: <Torre /> },
  // Impostazioni e' una pagina con dentro le sue sezioni, ognuna col suo indirizzo
  // (`/impostazioni/cartelle`); sul desktop la apre l'ingranaggio.
  { a: "/impostazioni", chiave: "nav.settings", posto: "suo", elemento: <Impostazioni />, sezioni: SEZIONI },
]

/** The phone bubble's tabs, in its order (Telaio v76); the rest is in its Altro menu. */
export const SCHEDE_TELEFONO: readonly string[] = ["/", "/notti", "/archivio", "/meteo"]

/** Il menu Altro del telefono, nell'ordine della tavola (Menu v76, `altro telefono`): non e'
 *  quello del desktop, e Da confermare ha la sua icona nella testa. */
export const ALTRO_TELEFONO: readonly string[] = [
  "/progetti",
  "/statistiche",
  "/planner",
  "/piano-della-notte",
  "/selezione-dei-frame",
  "/attrezzatura",
  "/impostazioni",
]

/** Le pagine di un indirizzo dell'elenco, nell'ordine dato. */
export function pagineDi(indirizzi: readonly string[]): Pagina[] {
  return indirizzi.flatMap((a) => PAGINE.filter((p) => p.a === a))
}

/** The pages with an entry: one switched off in Impostazioni has none, except while it is open. */
export function pagineAccese(
  valori: Readonly<Record<string, unknown>> | undefined,
  aperta?: string,
): Pagina[] {
  return PAGINE.filter(
    (p) => p.interruttore === undefined || valori?.[p.interruttore] !== 0 || p.a === aperta,
  )
}

/** Scarica il file della pagina di un indirizzo, e della sua sezione, prima che si monti: l'App lo
 *  chiede mentre aspetta le impostazioni, invece che dopo. */
export function precaricaPagina(percorso: string): void {
  for (const p of PAGINE) {
    for (const voce of [p, ...sezioniAperte(p.sezioni)]) {
      if (voce.a !== percorso) continue
      const quale: unknown = voce.elemento?.type
      if (quale && typeof quale === "object" && "precarica" in quale) (quale as Pigra<never>).precarica()
    }
  }
}

/** Le sezioni di una pagina che esistono davvero, nell'ordine del contratto. */
export function sezioniAperte(sezioni: readonly Sezione[] | undefined): readonly Sezione[] {
  return (sezioni ?? []).filter((s) => s.elemento !== undefined)
}

/** La pagina a cui appartiene un indirizzo, **sezioni comprese**: la chiedono le rotte, il
 *  titolo del telefono e la voce accesa, e scritta tre volte divergerebbe. */
export function paginaDi(indirizzo: string): Pagina | undefined {
  return PAGINE.find(
    (p) => p.a === indirizzo || sezioniAperte(p.sezioni).some((s) => s.a === indirizzo),
  )
}
