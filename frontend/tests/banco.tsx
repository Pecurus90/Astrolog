/**
 * Il banco delle prove che disegnano una pagina: risposte finte dell'API, e la pagina montata.
 *
 * Sta qui e non dentro un file di prova perche' lo usano in due -- la prova della pagina e
 * quella di accessibilita' -- e scriverlo due volte sarebbe lo stesso pezzo in due case.
 * Non e' un `*.test.tsx`, quindi vitest non lo raccoglie come suite.
 *
 * I due vincoli non ovvi, imparati tutti e due vedendo il banco rosso per la ragione sbagliata:
 *
 * - **Il client cattura `fetch` quando nasce**, e nasce all'import di `api/client`. Stubbare il
 *   globale dopo non cambia niente: qui si stubba PRIMA e si importa la pagina dopo, coi moduli
 *   azzerati.
 * - **jsdom non porta ne' `fetch` ne' `Request`**: restano quelli di Node, e quello di Node
 *   rifiuta un indirizzo relativo mentre quello del browser lo risolve sulla pagina. Il client
 *   ha `baseUrl: "/"` apposta, quindi il banco rimette il comportamento del browser invece di
 *   piegare il codice per farsi dire di si'. Provato togliendolo: senza, tutte e due le prove
 *   tornano rosse con "Failed to parse URL from /api/v1/review".
 */
import { QueryClientProvider } from "@tanstack/react-query"
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react"
import axe from "axe-core"
import { beforeAll, vi } from "vitest"

import type { components } from "../src/api/schema"
import type { GearList, SiteOut } from "../src/api/tipi"
import { FRESCHI_MS, nuoviDati } from "../src/dati"
import { pagineArrivate } from "./pagine-pronte"

// Cold transform of the App graph is file setup, not the first test's time (Issue #89).
// Only under jsdom: the App reads `document` at import.
beforeAll(async () => {
  if (typeof document !== "undefined") await import("../src/App")
})

export const SALUTE = {
  status: "ok",
  api_version: "0.1.0",
  schema_tables: 22,
  data_root: null,
  catalog_entries: 22080,
  catalog_version: "20260825-6ac5806f",
}

/** La risposta di `/api/v1/settings`, col timbro del primo avvio o senza.
 *
 * Sta qui perche' la chiedono **tutte** le prove che disegnano la pagina: l'app la interroga
 * sempre, prima di decidere se mostrare il primo avvio o se stessa. Scriverla in ogni file
 * sarebbe lo stesso pezzo in tre case -- e un banco che non la prevede fa cadere le prove per
 * la ragione sbagliata. */
// The planner's keys at their factory values (`config.KEYS`): minutes, degrees, days.
const PLANNER = {
  planner_alt_deg: 30,
  planner_min_min: 60,
  planner_season_pct: 67,
  planner_month_min: 180,
  planner_new_min: 600,
  planner_broad_s: 120,
  planner_narrow_s: 300,
  planner_margin_pct: 25,
  planner_twilight: "astronomical",
  moon_broad_deg: 120,
  moon_broad_days: 10,
  moon_oiii_deg: 90,
  moon_oiii_days: 10,
  moon_narrow_deg: 60,
  moon_narrow_days: 7,
  nina_dither_every: 1,
}

export function impostazioni(fatto: boolean, manca?: readonly string[]) {
  return {
    values: {
      user_name: null,
      language: "it",
      onboarding_done_at: fatto ? "2026-09-14T12:00:00Z" : null,
      sky_service_key: null,
      astap_path: null,
      meteoblue_key: null,
      weather_model: "best_match",
      moon_good_pct: 25,
      moon_limit_pct: 65,
      moon_above_deg: 0,
      ...PLANNER,
      theme_mode: "scuro",
      theme_accent: "ambra",
    },
    factory: { moon_good_pct: 25, moon_limit_pct: 65, moon_above_deg: 0, ...PLANNER },
    wizard_done: fatto,
    // Cosa manca si puo' dire, perche' e' la risposta che **una scrittura** restituisce: chi
    // scrive il percorso del solver guarda li' per sapere se ha indovinato.
    missing: manca ?? (fatto ? [] : ["no_active_site"]),
    ranges: {
      moon_good_pct: { min: 0, max: 100 },
      moon_limit_pct: { min: 0, max: 100 },
      planner_alt_deg: { min: 0, max: 90 },
      planner_min_min: { min: 15, max: 720 },
      planner_season_pct: { min: 10, max: 100 },
      planner_month_min: { min: 0, max: 720 },
      planner_new_min: { min: 30, max: 6000 },
      planner_broad_s: { min: 1, max: 1800 },
      planner_narrow_s: { min: 1, max: 1800 },
      planner_margin_pct: { min: 0, max: 100 },
      moon_broad_deg: { min: 0, max: 180 },
      moon_broad_days: { min: 1, max: 15 },
      moon_oiii_deg: { min: 0, max: 180 },
      moon_oiii_days: { min: 1, max: 15 },
      moon_narrow_deg: { min: 0, max: 180 },
      moon_narrow_days: { min: 1, max: 15 },
      nina_dither_every: { min: 1, max: 100 },
    },
    choices: {
      moon_above_deg: [-5, 0, 5, 10],
      language: ["it", "en"],
      planner_twilight: ["astronomical", "nautical"],
    },
    // col timbro c'e' il sito predefinito (`missing` vuoto); Automatico non scelto, niente ora
    theme_now: null,
    theme_site: fatto && !(manca ?? []).includes("no_active_site") ? "Vicenza" : null,
  }
}

const ORIGINE = "http://localhost:3000"
const RequestVero = globalThis.Request

const richieste: string[] = []
const scritte: { url: string; metodo: string; corpo: unknown }[] = []

/** Le **scritture** che la pagina ha fatto: indirizzo, metodo e corpo.
 *
 * `chiamate()` non basta a provare che un campo sia stato salvato: la stessa rotta si legge e si
 * scrive, quindi un test che guarda solo l'indirizzo e' verde anche se la pagina non ha scritto
 * niente. Il corpo si legge da una **copia** della richiesta, perche' il corpo vero lo consuma
 * chi la manda. */
export function scritture() {
  return [...scritte]
}

/** Le rotte che la pagina ha davvero chiesto, in ordine.
 *
 * Serve a distinguere "il risultato si vede" da "il dato e' stato letto": un test che guarda
 * solo cio' che compare a schermo puo' essere verde anche quando l'app ignora del tutto la
 * risposta -- succede ogni volta che il ramo giusto e quello sbagliato mostrano la stessa cosa. */
export function chiamate() {
  return [...richieste]
}

/** Cosa il cielo ha trovato in un gruppo, quando al test non interessa: niente, e niente da guardare. */
export const SENZA_SOGGETTI = { found: [], not_found: 0, not_yet: 0 }

/** Quali campi chiede la scheda di ogni genere: nell'app li manda il backend con la pagina
 *  dell'attrezzatura. Ci sono **tutti e otto** i generi, anche quelli che nessuna prova possiede:
 *  e' esattamente cio' che serve per scriverne il primo. Sta nel banco perche' la guardano in due
 *  -- la prova dell'Attrezzatura e quella di accessibilita' -- e scritta due volte, il giorno che
 *  il backend sposta un campo, una delle due resterebbe a dire un'altra cosa. */
export const SCHEDE: GearList["cards"] = {
  optics: ["brand", "model", "aperture_mm", "focal_mm", "weight_kg", "notes"],
  camera: ["brand", "model", "sensor", "width_px", "height_px", "pixel_size_um", "camera_type", "adc_bits", "cooled", "cooling_c", "thickness_mm", "weight_kg", "notes"],
  mount: ["brand", "model", "payload_kg", "weight_kg", "notes"],
  reducer: ["brand", "model", "reducer_factor", "weight_kg", "notes"],
  filter_wheel: ["brand", "model", "slots", "weight_kg", "notes"],
  guide_scope: ["brand", "model", "weight_kg", "notes"],
  guide_camera: ["brand", "model", "weight_kg", "notes"],
  focuser: ["brand", "model", "weight_kg", "notes"],
}

/** Una **lettura** com'e' fatta davvero, tipata dallo schema: un campo che il backend aggiunge o
 *  cambia fa rosso qui invece di passare inosservato. I numeri sono zero e ogni prova accende
 *  quelli che le servono. Sta nel banco perche' la guardano in due -- la prova della sezione e
 *  quella di accessibilita' -- e scritta due volte sarebbe lo stesso pezzo in due case. */
export const SCANSIONE: components["schemas"]["ScanOut"] = {
  id: 3,
  started_at: "2026-09-20T21:00:00.000Z",
  started_day: null,
  duration_s: 134,
  outcome: "completed",
  reason: null,
  reason_folder: null,
  folders: ["D:\\Astro\\2025"],
  new: 0,
  left_out: [],
  dirs_left_out: [],
  unread: 0,
  unread_files: [],
  unread_kept: true,
  progress: null,
  can_retry: false,
}

/** Le rotte che il banco conosce. Una rotta non prevista **fallisce** come una rete caduta (il client
 *  la fa diventare un 503 `unreachable`): un banco che risponde a tutto direbbe di si' a tutto. */
let mappaCorrente: Record<string, Voce> = {}
/** Una risposta del banco. `attesa` la trattiene finche' la promessa non si risolve: il server
 *  vero ci mette qualche millisecondo, e cio' che la pagina fa **nel frattempo** si vede solo cosi'. */
export type Voce = { stato: number; corpo: unknown; attesa?: Promise<unknown> }

/** Cambia cio' che il banco risponde **senza rimontare la pagina**: serve a provare il dopo di
 *  una scrittura (timbro scritto -> le impostazioni ora dicono un'altra cosa). Non si puo' fare
 *  richiamando `rispondi`, perche' il client ha gia' catturato il `fetch` di allora. */
export function cambia(mappa: Record<string, Voce>) {
  mappaCorrente = mappa
}

/** The bench's answers now: to change one route and keep the others (`cambia({...adesso(), x})`). */
export const adesso = (): Record<string, Voce> => ({ ...mappaCorrente })

/** Il solo elemento del selettore dentro `dentro`; manca = la prova cade col suo nome. */
export const una = (dentro: Element, selettore: string): HTMLElement => {
  const el = dentro.querySelector<HTMLElement>(selettore)
  if (!el) throw new Error(`manca ${selettore}`)
  return el
}

/** Lo stato del lavoro quando non sta girando niente: la barra in alto lo chiede su ogni pagina
 *  dell'app, quindi le prove che la disegnano lo dichiarano. Sta qui perche' e' lo stesso pezzo
 *  in cinque file -- ma **non** si inietta da solo in ogni mappa: il banco rifiuta cio' che non
 *  e' dichiarato, ed e' cosi' che una prova si accorge se il primo avvio si mette a interrogare
 *  la spina prima del timbro. Chi prova il pulsante lo sovrascrive. */

export const FERMO = {
  worker: { state: "idle", stage: null, started_at: null, ended_at: null, stages: [] },
  scan: null,
  pending: {},
  action: "start",
}

export const SPINA = { "/api/v1/pipeline/status": { stato: 200, corpo: FERMO } }

/** Un sito predefinito come lo manda `GET /api/v1/sites`, tipato dallo schema. */
export const SITO_DI_CASA: SiteOut = {
  id: 1,
  name: "Vicenza",
  latitude: 45.5455,
  longitude: 11.5354,
  coords_source: "declared",
  elevation_m: 39,
  elevation_source: "declared",
  timezone: "Europe/Rome",
  utc_offset_minutes: 60,
  sky_sqm: 20.8,
  sky_source: "measured",
  sky_nights: null,
  measured: {
    status: "too_few",
    nights: 0,
    months: 0,
    sqm: null,
    bortle: null,
    first_night: null,
    last_night: null,
    propose: false,
    month_marks: [],
  },
  bortle: 5,
  is_default: true,
  nights: 0,
  unknown: [],
  horizon: null,
}

/** Il cielo di stanotte **senza sito**: lo stato quieto del piede della barra, che vive nello
 *  scheletro e quindi parla in ogni pagina. Si sparge come `SPINA`, e per la stessa ragione:
 *  **non** si inietta da solo, cosi' una prova puo' ancora accorgersi se `/tonight` viene chiesta
 *  dove non doveva -- per esempio dentro il primo avvio, dove il piede non e' montato. */
export const STANOTTE = {
  "/api/v1/tonight": { stato: 200, corpo: { night: null, site: null, moon: null, sky_bands: [], dark_s: null, weather: null, chart: null, planets: [], moonless_dark: [], moon_in_dark: null, shooting: [] } },
  // Stanotte chiede i siti per la scelta; uno solo non apre la scelta, quindi non smentisce il
  // "senza sito" di sopra.
  "/api/v1/sites": { stato: 200, corpo: { items: [SITO_DI_CASA], total: 1, limit: 50, offset: 0 } },
}

/** Il database del primo avvio: nessun sito. Va dopo `STANOTTE`; il passo del sito riprende quello
 *  che c'e' (#124), quindi un sito qui vorrebbe dire primo avvio riaperto. */
export const SENZA_SITI = {
  "GET /api/v1/sites": { stato: 200, corpo: { items: [], total: 0, limit: 100, offset: 0 } },
}

/** Cio' che la Dashboard chiede appena dopo il primo avvio: il sito e una cartella ci sono, la
 *  previsione e le notti non ancora. Si sparge come `STANOTTE`, nelle prove che aprono l'app sulla
 *  sua prima pagina. (Senza sito la Dashboard mostra solo i passi per cominciare.) */
export const CASA = {
  "/api/v1/folders": { stato: 200, corpo: { items: [], total: 1, limit: 50, offset: 0 } },
  "/api/v1/weather": { stato: 200, corpo: { site: "Casa", missing: null, model: "best_match", models: [], fetched_at: null, last_request: null, full_nights: 3, retry_s: 900, seeing: { key: false, source: null, meteoblue: null }, sources: [], scales: [], nights: [] } },
  "/api/v1/nights": { stato: 200, corpo: { items: [], total: 0, limit: 1, offset: 0, totals: { nights: 0, frames: 0, integration_s: 0, untimed: 0 }, waiting: [], still_reading: 0, reading_done_pct: null } },
}

export function rispondi(mappa: Record<string, Voce>) {
  mappaCorrente = mappa
  vi.stubGlobal(
    "Request",
    class extends RequestVero {
      constructor(input: RequestInfo | URL, init?: RequestInit) {
        super(typeof input === "string" && input.startsWith("/") ? ORIGINE + input : input, init)
      }
    },
  )
  vi.stubGlobal("fetch", (input: RequestInfo | URL) => {
    const url = typeof input === "string" ? input : (input as Request).url
    richieste.push(url)
    if (typeof input !== "string" && "method" in input && input.method !== "GET") {
      const metodo = input.method
      void input
        .clone()
        .json()
        .then(
          (corpo: unknown) => scritte.push({ url, metodo, corpo }),
          () => scritte.push({ url, metodo, corpo: null }),
        )
    }
    // Una rotta si puo' dichiarare col metodo davanti ("PATCH /api/v1/settings"): senza, la
    // stessa rotta non puo' rispondere BENE in lettura e MALE in scrittura -- e quella e' la
    // forma di meta' delle regole, perche' l'app legge le impostazioni per decidere cosa
    // mostrare e le scrive quando l'utente risponde. Le voci col metodo vanno dichiarate prima.
    const metodo = typeof input === "string" ? "GET" : (input as Request).method
    const voci = Object.entries(mappaCorrente)
    // Le voci col metodo vincono SEMPRE, in qualunque ordine siano dichiarate: farle dipendere
    // dalla posizione significa che aggiungere una riga altrove cambia in silenzio cosa risponde
    // il banco -- ed e' gia' successo, con un PATCH che riceveva il 200 della GET.
    const scelta =
      voci.find(([r]) => r.includes(" ") && metodo === r.slice(0, r.indexOf(" ")) && url.includes(r.slice(r.indexOf(" ") + 1))) ??
      voci.find(([r]) => !r.includes(" ") && url.includes(r))
    const voce = scelta?.[1]
    if (!voce) return Promise.reject(new Error(`rotta non prevista dal banco: ${url}`))
    return Promise.resolve(voce.attesa).then(
      () =>
        new Response(JSON.stringify(voce.corpo), {
          status: voce.stato,
          headers: { "Content-Type": "application/json" },
        }),
    )
  })
}

/** La pagina montata, coi moduli azzerati: `api/client` nasce adesso e cattura il `fetch` del
 *  banco invece di quello vero. */
export async function disegna() {
  vi.resetModules()
  const { App } = await import("../src/App")
  await pagineArrivate()
  // `retry: false`: senza, la prova sull'errore aspetterebbe i tentativi di react-query, e il
  // rosso arriverebbe come un timeout invece che come l'asserzione che e' fallita davvero.
  const dati = nuoviDati({ retry: false })
  return render(
    <QueryClientProvider client={dati}>
      <App />
    </QueryClientProvider>,
  )
}

/** Cambia pagina come un collegamento dell'app: l'indirizzo nuovo, e il router che lo rilegge. Sul
 *  desktop *Da confermare* apre il suo pannello, non la pagina: chi prova la pagina ci va cosi'. */
export function vai(percorso: string) {
  window.history.pushState({}, "", percorso)
  fireEvent.popState(window)
}

/** Apre le Impostazioni dall'ingranaggio, come chi usa l'app: il menu, poi *Tutte le impostazioni*. */
export async function apriImpostazioni() {
  fireEvent.click(await screen.findByRole("link", { name: /^impostazioni( · .*)?$/i }))
  fireEvent.click(await screen.findByRole("menuitem", { name: /^tutte le impostazioni/i }))
}

/** Apre l'app, va su *Da confermare* e torna la sezione chiesta.
 *
 * Sta qui perche' ogni sezione della pagina fara' gli stessi due passi: scriverli in ogni file di
 * prova sarebbe lo stesso pezzo in undici case. */
export async function vaiASezione(nome: RegExp) {
  await disegna()
  vai("/da-confermare")
  // Una sezione con tutte le risposte e' chiusa in una riga: la si riapre, come fa chi la usa.
  await waitFor(() => {
    if (!document.querySelector(".al-conf__colonna-11")) throw new Error("la pagina non c'e' ancora")
  })
  const chiusa = [...document.querySelectorAll<HTMLElement>(".al-conf__riga-9")].find((c) =>
    nome.test(c.querySelector(".al-conf__blocco-7")?.textContent ?? ""),
  )
  if (chiusa) fireEvent.click(within(chiusa).getByRole("button"))
  return screen.findByRole("region", { name: nome })
}

/** Le domande di una sezione, aperte (`article`) e chiuse (la riga), in ordine di documento. */
export function domande(sezione: HTMLElement): HTMLElement[] {
  return [...sezione.querySelectorAll<HTMLElement>(".al-conf__colonna-16, .al-conf__centro-2")]
}

/** La domanda aperta su cui si sta rispondendo.
 *
 * Si cerca **dentro la domanda** e non in tutta la sezione: un nome compare legittimamente due
 * volte -- il filtro gia' a posto che si chiama come un modello, il candidato che si chiama come
 * l'oggetto -- e una prova che pesca in giro cade su una pagina sana. */
export function riga(sezione: HTMLElement, nome: string): HTMLElement {
  // Una domanda sola e' aperta in tutta la pagina: se quella cercata e' chiusa la si apre col suo
  // gesto, come fa chi usa la pagina, e si torna la scheda coi controlli.
  const cerca = () => domande(sezione).find((v) => v.textContent?.startsWith(nome))
  const trovata = cerca()
  if (!trovata) throw new Error(`nessuna domanda che comincia con "${nome}"`)
  if (trovata.tagName === "ARTICLE") return trovata
  fireEvent.click(within(trovata).getByRole("button"))
  const aperta = cerca()
  if (aperta?.tagName !== "ARTICLE") throw new Error(`la domanda "${nome}" non si e' aperta`)
  return aperta
}

const inizio = (nome: string) => new RegExp(`^${nome.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}`)

/** La voce di una scelta a risposta (`PillolaScelta forma="risposta"`) il cui nome comincia cosi'.
 *  Il nome accessibile e' la parola piu' la riga sotto, quindi si guarda come comincia. */
export function scelta(dentro: HTMLElement, nome: string | RegExp): HTMLElement {
  const cercato = { name: typeof nome === "string" ? inizio(nome) : nome }
  // una scelta sola e' un radio; dove se ne scelgono piu' (le bande) e' una casella
  const [radio] = within(dentro).queryAllByRole("radio", cercato)
  return radio ?? within(dentro).getByRole("checkbox", cercato)
}

/** La voce e' scelta. */
export const scelto = (voce: HTMLElement): boolean => voce.getAttribute("aria-checked") === "true"

/** La voce e' spenta: si vede, non risponde. */
export const spento = (voce: HTMLElement): boolean => voce.getAttribute("aria-disabled") === "true"

/** Le voci di una o piu' scelte a risposta: la parola, la riga sotto (se c'e'), se e' scelta. */
export function voci(dentro: HTMLElement): string[] {
  const tutte = [...within(dentro).queryAllByRole("radio"), ...within(dentro).queryAllByRole("checkbox")]
  // nell'ordine del documento, radio e caselle insieme
  tutte.sort((a, b) => (a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING ? -1 : 1))
  return tutte
    .map((r) => {
      const sotto = r.querySelector(".al-scelta__riga")?.textContent
      const parola = r.querySelector(".al-scelta__testi > span")?.textContent ?? ""
      return `${scelto(r) ? "[x] " : ""}${parola}${sotto ? ` / ${sotto}` : ""}`
    })
}

/** Le prove di una domanda aperta: `parola=dato`, le righe del dato separate da ` | `. */
export function prove(domanda: HTMLElement): string[] {
  return [...domanda.querySelectorAll("dl.al-conf__centro-3 > dt")].map((dt) => {
    const dd = dt.nextElementSibling as HTMLElement
    return `${dt.textContent}=${[...dd.children].map((r) => r.textContent).join(" | ")}`
  })
}

/** La parola di una pillola di stato, senza il segno che la apre (tavola v139 `PL`). */
export const parolaDi = (pillola: Element | null): string | null =>
  pillola?.textContent?.replace(/^[\u25CB\u25CF\u2713\u25D0] /, "") ?? null

/** Le parti di una domanda aperta: `capo: stato`, o il capo solo se la parte non ha stato. */
export function parti(domanda: HTMLElement): string[] {
  return [...domanda.querySelectorAll(".al-conf__fin")].map((p) => {
    const stato = parolaDi(p.querySelector(".al-conf__riga-13 .al-pillola"))
    const capo = p.querySelector(".al-conf__riga-13 > .al-testo--forte")?.textContent
    return stato ? `${capo}: ${stato}` : `${capo}`
  })
}

/** Lo stato di una domanda, aperta o chiusa: la parola della sua pillola. */
export const statoDellaDomanda = (domanda: Element): string | null => parolaDi(domanda.querySelector(".al-pillola"))

type Schema = components["schemas"]
/** Una fabbrica di dati di prova: il dato vuoto dello schema, e la prova accende cio' che le serve. */
const fatta =
  <T,>(vuoto: T) =>
  (parti: Partial<T> = {}): T => ({ ...vuoto, ...parti })

/** La pagina di *Da confermare* come la manda `GET /api/v1/review`, tipata dallo schema: un campo
 *  che il backend aggiunge fa rosso qui, non una sezione che cade su `undefined`. */
export const daConfermare = fatta<Schema["ReviewOut"]>({
  projects: [],
  projects_later: false,
  lookalikes: [],
  filters: [],
  rig_choices: [],
  objects: [],
  settled_objects: 0,
  unclear: [],
  gear: [],
  filter_choices: [],
  optics_choices: [],
  typeless: [],
  undated: [],
  mosaics: [],
  empty: null,
  to_confirm: 0,
  sections: [],
})

export const doppione = fatta<Schema["LookalikeOut"]>({
  id: 1,
  kind: "camera",
  name: "",
  frames: 0,
  into_id: 2,
  into_name: "",
  into_frames: 0,
  width_px: null,
  height_px: null,
  pixel_um: null,
})

export const filtroIgnoto = fatta<Schema["FilterOut"]>({
  id: 1,
  name: "",
  brand: null,
  model: null,
  passband: "UNKNOWN",
  is_none: false,
  bands: [],
  frames: 0,
  subjects: [],
  rigs: [],
})

export const schedaAttrezzatura = fatta<Schema["GearSignature"]>({
  key: "",
  camera: null,
  telescope: null,
  width_px: null,
  height_px: null,
  pixel_um: null,
  frames: 0,
  asks_camera: false,
  asks_optics: false,
  asks_filter: false,
  optics: null,
  focal_mm: null,
  focal_suggested: null,
  answer: null,
  complete: false,
  subjects: SENZA_SOGGETTI,
})

export const schedaOggetto = fatta<Schema["ObjectCard"]>({
  key: "",
  name: null,
  slug: null,
  common_name: null,
  method: null,
  confidence: null,
  searched: true,
  nights: [],
  rigs: [],
  group: null,
  frames: 0,
  integration_s: 0,
  untimed: 0,
  candidates: [],
  answer: null,
  online: { can_ask: false, answer: null },
})

export const cartellaSenzaTipo = fatta<Schema["TypelessFolder"]>({
  key: "",
  frames: 0,
  nights: [],
  integration_s: 0,
  untimed: 0,
  answer: null,
})

export const postoIgnoto = fatta<Schema["UnclearCoordinates"]>({
  key: "",
  latitude: 0,
  longitude: 0,
  distance_km: null,
  frames: 0,
  nights: [],
  site: null,
  candidates: [],
  subjects: SENZA_SOGGETTI,
})

export const cartellaSenzaData = fatta<Schema["UndatedFolder"]>({
  key: "",
  frames: 0,
  integration_s: 0,
  untimed: 0,
  site: null,
  file_nights: [],
  rig_nights: [],
  subjects: [],
  rigs: [],
  answer: null,
})

export const mosaicoProposto = fatta<Schema["MosaicCandidate"]>({
  key: "",
  ra_deg: 0,
  dec_deg: 0,
  object: "",
  panels: 2,
  frames: 0,
  integration_s: 0,
  untimed: 0,
  nights: [],
  answer: null,
  answer_name: null,
  names: [],
  proposed: "",
  rig: null,
})

/** Cio' che a schermo **non passa dal suo mattone**: i controlli scritti a mano e i pezzi di un
 * campo lasciati senza involucro.
 *
 * Sta nel banco perche' lo guardano due superfici -- il primo avvio e *Da confermare* -- e scritto
 * due volte sarebbe il doppione che i mattoni esistono per togliere.
 *
 * **Si parte dagli elementi, non dalle classi.** Cercare gli orfani fra chi porta gia'
 * `.as-campo-modulo__input` vedrebbe solo chi il mattone lo usa a meta': un `<label>` con un `<input>`
 * nudi -- che e' esattamente cio' che questa fetta ha tolto da sette campi -- non ha nessuna di
 * quelle classi, non sarebbe fra i trovati, e la prova tornerebbe verde sulla regressione che
 * deve impedire.
 *
 * - **Un controllo senza la sua classe** (`.as-campo-modulo__input`,
 *   `.as-bottone`) non ha ne' l'altezza dei mattoni ne' gli stati: si vede subito a schermo, ma
 *   nessuna prova cadrebbe.
 * - **Un campo senza `.as-campo-modulo`** non e' una griglia: l'etichetta e il controllo diventano due
 *   elementi affiancati, e lo stesso campo si dispone in due modi nella stessa pagina.
 *
 * Torna i **nomi** di cio' che ha trovato, non quanti sono: un elenco vuoto atteso si legge, un
 * numero no. */
export function fuoriDaiMattoni() {
  // Un gruppo di scelte e' ancora `input[type=radio]` dentro un `fieldset`, e nel foglio **non
  // esiste** una classe per un radio: il design lo vuole segmentato, che e' un cambio di
  // controllo e arriva col porting della pagina. Finche' e' cosi', un radio e la parola che lo
  // accompagna non sono qualcosa che qualcuno ha dimenticato di vestire.
  const spunta = (e: Element | null) =>
    e instanceof HTMLInputElement && (e.type === "radio" || e.type === "checkbox")
  const daScelta = (e: Element) =>
    spunta(e) ||
    // la parola della scelta, che la contenga o che la nomini: `<label>` con dentro il controllo,
    // oppure accanto a lui con `htmlFor`
    e.querySelector("input[type=radio], input[type=checkbox]") !== null ||
    (e instanceof HTMLLabelElement && spunta(document.getElementById(e.htmlFor)))
  const nudi = [...document.querySelectorAll("input, textarea, select, button, label")].filter(
    (e) =>
      !daScelta(e) &&
      ![
        "as-campo-modulo__input",
        "as-bottone",
        "as-campo-modulo__etichetta",
        // Le voci di un segmentato -- le due viste dell'Archivio, i tre ordini: sono **una** scelta
        // fra poche, non tre azioni, e il foglio le veste da se' (bordo condiviso, quella accesa
        // piena). Vestirle da `as-bottone` darebbe tre pulsanti attaccati.
        "as-segmentato__voce",
        // La tendina del foglio v31 (`Tendina`): una pillola che apre un menu, col suo mattone.
        "as-tendina",
        // La x accanto a una tendina scelta, e quella del periodo a giorni: stesso mattone (`Togli`).
        "as-tendina__togli",
      ].some((c) => e.classList.contains(c)) &&
      // a ported page wears the v58 sheet: its classes (`al-campo`, `al-avvio__testo-11`) dress it
      ![...e.classList].some((c) => c.startsWith("al-")) &&
      // Il campo di ricerca del foglio (`CampoDiRicerca`): il pozzo e' il `<label>`, e l'input
      // dentro non ha classe sua -- lo veste il pozzo.
      e.closest("label.as-campo-cerca") === null &&
      // Le due date del periodo a giorni (`.as-dal-al`): stessa forma, le veste la loro etichetta.
      e.closest("label.as-dal-al__campo") === null,
  )
  const pezzi = document.querySelectorAll(".as-campo-modulo__etichetta, .as-campo-modulo__input")
  const orfani = [...pezzi].filter((e) => e.closest(".as-campo-modulo") === null)
  return [...nudi, ...orfani].map((e) => e.getAttribute("id") ?? e.textContent)
}

/** Quanti controlli ci sono da guardare. `fuoriDaiMattoni` torna vuoto anche su una pagina che di
 * campi e bottoni non ne ha nessuno: senza questo conto, una prova che non ha trovato la sua
 * schermata sarebbe verde per il motivo sbagliato. */
export function quantiControlli() {
  // the v58 sheet's commands and choices are `<a role="button">`, `<a role="radio">`
  return document.querySelectorAll("input, textarea, select, button, label, a[role=button], a[role=radio]")
    .length
}

/** I nomi delle tappe del binario del primo avvio, senza il segno ne' la parola per chi ascolta.
 *
 * Il `<li>` di una tappa contiene tre cose -- il segno (`aria-hidden`, una spunta o un numero), il
 * nome, e per la tappa fatta o corrente una parola che il segno non puo' dire a chi ascolta.
 * Leggere `textContent` le prenderebbe tutte e tre, e le prove che chiamano questa funzione
 * guardano **come si chiamano i passi**: quello sta nel suo pezzo. */
export function nomiDeiPassi() {
  return [...document.querySelectorAll(".al-avvio__riga-1 .al-avvio__nome")].map((n) =>
    (n.textContent ?? "").trim(),
  )
}

/** Tornare sulla scheda dopo che i dati sono invecchiati (`FRESCHI_MS`): react-query 5 rilegge le
 *  domande vecchie su visibilitychange. L'orologio va avanti, i timer restano veri. */
export function tornaSullaScheda() {
  const ora = Date.now() + FRESCHI_MS + 1
  vi.spyOn(Date, "now").mockReturnValue(ora)
  window.dispatchEvent(new Event("visibilitychange"))
}

export function pulisci() {
  cleanup()
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
  richieste.length = 0
  scritte.length = 0
  mappaCorrente = {}
  // E l'indirizzo torna alla radice: le pagine sono indirizzi, quindi una prova che naviga
  // lascerebbe la prova dopo su un'altra pagina -- che e' un rosso difficile da spiegare.
  window.history.pushState({}, "", "/")
}

/** Le violazioni che axe trova in un pezzo di pagina, in forma leggibile: quando cade, il rosso
 *  dice **cosa** e' rotto invece di un conteggio da andare a interpretare. Sta qui perche' la
 *  guardia di accessibilita' vive in due file -- le pagine che si leggono e quelle dove si
 *  risponde -- e due copie di questa direbbero la stessa cosa in due modi. */
export async function violazioni(nodo: Element) {
  const esito = await axe.run(nodo, { resultTypes: ["violations"] })
  return esito.violations.map((v) => `${v.id}: ${v.help}`)
}
