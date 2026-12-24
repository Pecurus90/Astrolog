import type { components } from "./api/schema"
import {
  type Chiave,
  dateLette,
  nessunaDurata,
  notte,
  numero,
  oreEMinuti,
  oreOSenzaDurata,
  t,
  maiuscola,
} from "./i18n"
import { SEZIONI } from "./Impostazioni"
import { type Pagina } from "./pagine"

// Answer of `GET /search`: objects, nights, gear and sites matching the text, and hints.
type Trovati = components["schemas"]["SearchResult"]
// A piece or filter you own found by the search; unknown hours arrive null, never zero.
type Pezzo = components["schemas"]["FoundPiece"]
// Why these nights matched: the dates read, the one object shot, or several objects.
type Perche = components["schemas"]["NightsWhy"]

// A project the search found, with its group and hours as Progetti shows them.
type Progetto = components["schemas"]["FoundProject"]

/** Una voce gia' pronta: cosa dice e quale pagina apre; un oggetto apre la sua finestra e porta
 *  anche al Planner. */
export type Voce = {
  a: string
  nome: string
  accanto: string | null
  dice: string
  oggetto?: { chiave: string; nome: string }
  planner?: string
}
/** A group of results (objects, nights, gear, ...): title, icon, why, its first entries, total. */
export type Gruppo = { titolo: Chiave; segno: string; perche: string; voci: Voce[]; totale: number }

// [T] Cerca.dc.html:62 the group icons, names in the delivery's sprite
export const SEGNI = {
  oggetti: "oggetto",
  notti: "notte",
  attrezzatura: "attrezzatura",
  progetti: "progetti",
  siti: "posizione",
  pagine: "pagine",
  impostazioni: "impostazioni",
} as const

// [T] Cerca.dc.html:121 five per group, then "5 di N"
const PER_GRUPPO = 5

/** Le voci delle Impostazioni che si cercano (tavola, `IMPV`), solo dove l'app ha la sezione. */
const IMPOSTAZIONI: readonly { nome: Chiave; parole?: Chiave; sezione: string }[] = [
  { nome: "settings.general.name", sezione: "/impostazioni/generale" },
  { nome: "theme.label", parole: "search.set.theme.w", sezione: "/impostazioni/generale" },
  { nome: "search.set.coords", sezione: "/impostazioni/siti" },
  { nome: "sky.label", parole: "search.set.bortle.w", sezione: "/impostazioni/siti" },
  { nome: "search.set.default", sezione: "/impostazioni/siti" },
  { nome: "sites.horizon", sezione: "/impostazioni/siti" },
  { nome: "ui.word.folders", parole: "search.set.folders.w", sezione: "/impostazioni/cartelle" },
  { nome: "frame.scan.group", sezione: "/impostazioni/scansioni" },
  { nome: "settings.weather.opens", sezione: "/impostazioni/meteo" },
  {
    nome: "meteoblue.label",
    parole: "ui.word.seeing",
    sezione: "/impostazioni/servizi",
  },
  {
    nome: "solver.label",
    parole: "search.set.astap.w",
    sezione: "/impostazioni/astap",
  },
  { nome: "search.set.moon", parole: "search.set.moon.w", sezione: "/impostazioni/luna" },
  {
    nome: "search.set.planner",
    parole: "search.set.planner.w",
    sezione: "/impostazioni/planner",
  },
  { nome: "search.set.night", parole: "search.set.night.w", sezione: "/impostazioni/nina" },
  {
    nome: "settings.services",
    parole: "search.set.services.w",
    sezione: "/impostazioni/servizi",
  },
  { nome: "settings.backup", sezione: "/impostazioni/backup" },
  { nome: "nav.research", sezione: "/impostazioni/generale" },
  { nome: "settings.credits", sezione: "/impostazioni/crediti" },
]

/** Senza accenti, minuscolo, solo lettere, cifre e `/`: "NGC 7000" e "ngc7000" si equivalgono. */
function piega(s: string): string {
  return s
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[^a-z0-9/]/g, "")
}

/** Come nella tavola (`prende`): il nome intero o una sua parola comincia col testo scritto.
 *  Pagine e voci delle Impostazioni si cercano qui perche' i loro nomi stanno solo nei testi. */
function prende(scritto: string, campi: readonly string[]): boolean {
  const q = piega(scritto)
  return (
    q !== "" &&
    campi.some(
      (c) =>
        piega(c).startsWith(q) ||
        c.split(/[\s\-\u00b7,]+/).some((w) => w !== "" && piega(w).startsWith(q)),
    )
  )
}

// a search results group: title, icon, first rows up to the cap, and the total found
function gruppo(
  titolo: Chiave,
  segno: string,
  tutte: Voce[],
  totale = tutte.length,
  perche = "",
): Gruppo {
  return { titolo, segno, perche, voci: tutte.slice(0, PER_GRUPPO), totale }
}

/** I gruppi con voci, nell'ordine della tavola; `aperte` le pagine che hanno una voce. */
export function gruppiDi(
  trovati: Trovati | undefined,
  scritto: string,
  aperte: readonly Pagina[],
): Gruppo[] {
  const pagine = aperte
    .filter((p) => prende(scritto, [t(p.chiave)]))
    .map((p) => ({
      a: p.a,
      nome: t(p.chiave),
      accanto: null,
      dice: "",
    }))
  const sezioni = new Map(
    SEZIONI.filter((s) => s.elemento).map((s) => [s.a, maiuscola(t(s.chiave))]),
  )
  const impostazioni = IMPOSTAZIONI.filter(
    (v) =>
      sezioni.has(v.sezione) && prende(scritto, [t(v.nome), ...(v.parole ? [t(v.parole)] : [])]),
  ).map((v) => ({
    a: v.sezione,
    nome: maiuscola(t(v.nome)),
    accanto: sezioni.get(v.sezione) ?? null,
    dice: "",
  }))
  const gruppi = trovati ? gruppiDellArchivio(trovati) : []
  gruppi.push(gruppo("nav.settings", SEGNI.impostazioni, impostazioni))
  gruppi.push(gruppo("search.group.pages", SEGNI.pagine, pagine))
  return gruppi.filter((g) => g.voci.length > 0)
}

// search groups from the archive's answer: objects, nights, gear, projects, sites
function gruppiDellArchivio(trovati: Trovati): Gruppo[] {
  const { objects, nights, gear, sites, projects } = trovati
  return [
    gruppo(
      "ui.word.objects",
      SEGNI.oggetti,
      objects.items.map((o) => ({
        // outside the frame, no window: the Archive narrowed to it
        a: `/archivio?key=${encodeURIComponent(o.key)}`,
        oggetto: { chiave: o.key, nome: o.name ?? o.key },
        nome: o.name ?? o.key,
        accanto: o.common_name,
        ...(o.slug === null ? {} : { planner: `/planner?sel=${encodeURIComponent(o.slug)}` }),
        dice:
          o.panels === null
            ? quanto(o.frames, o.integration_s, o.untimed)
            : `${quanto(o.frames, o.integration_s, o.untimed)} \u00b7 ${t("ui.word.mosaicPanels", { n: numero(o.panels) })}`,
      })),
      objects.total,
    ),
    gruppo(
      "nav.nights",
      SEGNI.notti,
      nights.items.map((n) => ({
        a: `/notti?notte=${n.id}`,
        nome: notte(n.night_date),
        accanto: n.site,
        dice: quanto(n.frames, n.integration_s, n.untimed),
      })),
      nights.total,
      percheDi(nights.why),
    ),
    gruppo(
      "nav.gear",
      SEGNI.attrezzatura,
      gear.items.map((p) => ({
        a: `/attrezzatura?pezzo=${p.kind === "filter" ? "filtro" : "strumento"}-${p.id}`,
        nome: p.name,
        accanto: t(`kind.${p.kind}`),
        ...usoDi(p),
      })),
      gear.total,
    ),
    gruppo(
      "nav.projects",
      SEGNI.progetti,
      projects.items.map((p) => ({
        a: `/progetti?p=${p.id}`,
        nome: p.title,
        accanto: p.title === p.object_name ? p.common_name : p.object_name,
        dice: statoDelProgetto(p),
      })),
      projects.total,
    ),
    gruppo(
      "ui.word.sites",
      SEGNI.siti,
      sites.items.map((s) => ({
        a: `/impostazioni/siti?sito=${s.id}`,
        nome: s.name,
        accanto: null,
        dice: t("unit.nights", { n: numero(s.nights) }),
      })),
      sites.total,
    ),
  ]
}

/** Perche' quelle notti: le date lette, l'oggetto ripreso, o piu' oggetti. Lo decide il backend. */
function percheDi(perche: Perche | null): string {
  if (perche === null) return ""
  if (perche.by === "dates") return dateLette(perche.dates)
  if (perche.by === "object" && perche.object !== null)
    return t("ui.word.with", { nome: perche.object })
  return t("search.why.objects")
}

/** Quante voci il gruppo mostra su quante ne ha: "2 di 7", o il numero solo se le mostra tutte. */
export function contoDi(g: Gruppo): string {
  return g.voci.length < g.totale
    ? t("unit.ofTotal", { n: numero(g.voci.length), tot: numero(g.totale) })
    : numero(g.totale)
}

/** Frame e ore coi minuti come la tavola (`3 h 24`, `< 6 min`); "senza durata" se nessuno la dice.
 *  Con frame in parte senza durata, dopo le ore anche quanti. */
function quanto(frame: number, secondi: number, senza: number | null): string {
  const n = t("unit.frames", { n: numero(frame) })
  if (nessunaDurata(secondi, senza ?? 0)) return t("unit.untimed.frames", { frame: n })
  const ore = t("unit.timed", { frame: n, ore: oreEMinuti(secondi) })
  return senza ? t("unit.untimed.after", { testo: ore, n: numero(senza) }) : ore
}

/** Il gruppo del progetto, poi le ore fatte (come Progetti) su quelle dell'obiettivo
 *  ("in corso - 14 h 20 di 20 h"); senza obiettivo, il gruppo solo. */
function statoDelProgetto(p: Progetto): string {
  const gruppo = t(p.group === "running" ? "ui.word.inProgress" : `ui.word.${p.group}`)
  if (p.goal_s === null) return gruppo
  const fatte = oreOSenzaDurata(p.done_s, p.untimed)
  return t("search.project.goal", { gruppo, fatte, di: oreEMinuti(p.goal_s) })
}

/** Le ore di uno strumento, o perche' non ci sono: il perche' lo decide il backend. */
function usoDi(pezzo: Pezzo): { dice: string } {
  if (!pezzo.counted) return { dice: t("gear.counting") }
  if (pezzo.no_hours !== null || pezzo.frames === null || pezzo.integration_s === null) {
    return { dice: t(pezzo.no_hours === "no_rig" ? "state.noRig.masculine" : "gear.noHours") }
  }
  return { dice: quanto(pezzo.frames, pezzo.integration_s, pezzo.untimed) }
}
