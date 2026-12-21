import type { components } from "./api/schema"
import { costellazione } from "./costellazioni"
import { type Chiave, nessunaDurata, numero, oreEMinuti, t, maiuscola } from "./i18n"
import { tipoDi } from "./RigaDellArchivio"

// One page of `GET /archive`: the rows that pass the criteria, `total` counting them all.
export type Elenco = components["schemas"]["ArchiveList"]
// An archive row: an object or a confirmed mosaic, with its frames, hours, filters, productions.
export type Riga = components["schemas"]["ArchiveObject"]
// A criterion the archive bar narrows by, with its counted options.
export type Criterio = components["schemas"]["ArchiveCriterion"]
// Which criterion: year, type, constellation, filter, form, site, optics, camera, ...
export type ChiaveCriterio = Criterio["key"]
// One option of a criterion, counted with the other choices on.
export type Voce = Criterio["options"][number]
// The whole archive whatever the bar asks: the page's head.
export type Intero = components["schemas"]["ArchiveWhole"]
// Light frames no object and no mosaic took, shown as one extra card.
export type Fuori = components["schemas"]["ArchiveUnresolved"]

// Il punto in mezzo che separa i pezzi di una riga (tavola).
export const PUNTO = ` ${String.fromCharCode(0xb7)} `

// I criteri nell'ordine della tavola (Archivio.dc.html 133): anche l'indirizzo li scrive cosi'.
export const CRITERI: readonly ChiaveCriterio[] = [
  "year",
  "type",
  "constellation",
  "filter",
  "form",
  "site",
  "optics",
  "camera",
  "catalog",
  "project",
]

// Archive sort orders: by name, by hours of integration, most recent first.
export const ORDINI = ["name", "hours", "recent"] as const
// The archive's chosen sort order.
export type Ordine = (typeof ORDINI)[number]

// Text key of each archive sort order's name.
const ORDINE: Record<Ordine, Chiave> = {
  name: "ui.order.name",
  hours: "archive.sort.hours",
  recent: "archive.sort.recent",
}
// Text key of the summary beside the search without criteria (shown of total), per sort order.
const SINTESI: Record<Ordine, Chiave> = {
  name: "archive.summary.name",
  hours: "archive.summary.hours",
  recent: "archive.summary.recent",
}

// Name of an archive sort order, in the user's language.
export const parolaOrdine = (o: Ordine): string => t(ORDINE[o])

/** Il nome di un criterio, come titolo del suo gruppo. */
export const nomeCriterio = (k: ChiaveCriterio): string => maiuscola(t(NOME_CRITERIO[k]))

// each criterion's name: a word other pages say too lives in the shared words
const NOME_CRITERIO: Record<ChiaveCriterio, Chiave> = {
  year: "archive.criteria.year",
  type: "ui.word.type",
  constellation: "ui.word.constellation",
  filter: "ui.word.filters",
  form: "ui.word.productions",
  site: "ui.word.site",
  optics: "kind.optics",
  camera: "kind.camera",
  catalog: "ui.word.catalogue",
  project: "ui.word.project",
}
// an option's word, for the values the archive sends that a shared word already says
const PAROLA_VOCE: Record<string, Chiave> = {
  "family.galaxy": "archive.type.galaxy",
  "family.nebula": "archive.type.nebula",
  "family.star": "archive.type.star",
  "family.other": "ui.word.other",
  "family.unknown": "state.unavailable.word",
  "form.mosaic": "ui.word.mosaic",
  "project.none": "ui.word.noProjects",
}

/** La parola di una voce: famiglia e forma si traducono, i nomi degli strumenti arrivano col dato. */
export function nomeVoce(k: ChiaveCriterio, v: Voce): string {
  if (k === "constellation") return costellazione(v.value)
  if (k === "type")
    return t(PAROLA_VOCE[`family.${v.value}`] ?? (`archive.family.${v.value}` as Chiave))
  if (k === "form")
    return t(PAROLA_VOCE[`form.${v.value}`] ?? (`archive.form.${v.value}` as Chiave))
  if (k === "project")
    return t(PAROLA_VOCE[`project.${v.value}`] ?? (`archive.project.${v.value}` as Chiave))
  return v.label ?? v.value
}

/** La testa: "240 oggetti, di cui 3 mosaici" e "486 ore, 18 430 frame, 212 notti". */
export function testa(i: Intero): { n: string; parola: string; sotto: string } {
  const mosaici =
    i.mosaics === 0
      ? ""
      : i.mosaics === 1
        ? t("archive.head.mosaics.one")
        : t("archive.head.mosaics", { n: numero(i.mosaics) })
  const parti = [
    nessunaDurata(i.integration_s, i.untimed) ? null : oreEMinuti(i.integration_s),
    t(i.frames === 1 ? "unit.frames.one" : "unit.frames", { n: numero(i.frames) }),
    // zero notti con dei frame vuol dire che i frame non la sanno (nessun sito): non si scrive
    i.nights > 0
      ? t(i.nights === 1 ? "unit.nights.one" : "unit.nights", {
          n: numero(i.nights),
        })
      : null,
  ]
  return {
    n: numero(i.rows),
    parola: t(i.rows === 1 ? "ui.word.object" : "ui.word.objects") + mosaici,
    sotto: parti.filter(Boolean).join(PUNTO),
  }
}

/** Accanto alla ricerca: quanti con i criteri, o quanti ne vedi su quanti e in che ordine. */
export function sintesi(e: Elenco, viste: number, attivi: number, ordine: Ordine): string {
  if (attivi > 0) {
    return t(e.total === 1 ? "archive.summary.found.one" : "archive.summary.found", {
      n: numero(e.total),
    })
  }
  return t(SINTESI[ordine], { n: numero(viste), tot: numero(e.total) })
}

/** "Mostra N oggetti" del telefono, sotto i criteri. */
export function mostra(totale: number): string {
  if (totale === 0) return maiuscola(t("ui.word.noObjects"))
  return t(totale === 1 ? "archive.show.one" : "archive.show", { n: numero(totale) })
}

// A card's or list row's texts already worded: name, subtitle, hours, frames, badges, filters.
export interface Pezzi {
  nome: string
  comune: string
  sub: string
  ore: string
  fr: string
  tag: string
  prod: string
  filT: string
  aria: string
}

/** Cio' che carta ed elenco dicono di una riga, gia' in parole (tavola, `carte`, 166-170). */
export function pezzi(r: Riga): Pezzi {
  const nome = r.name ?? r.key
  const mosaico = r.panels !== null
  const comune =
    r.common_name ?? (mosaico ? t("archive.mosaic.of", { n: numero(r.panels ?? 0) }) : "")
  const tipo = tipoDi(r)
  const sub = [
    tipo ? t(tipo) : t("archive.unknown.type"),
    r.constellation ? costellazione(r.constellation) : t("archive.unknown.constellation"),
  ].join(PUNTO)
  const conTempo = !nessunaDurata(r.integration_s, r.untimed)
  const frame = t(r.frames === 1 ? "unit.frames.one" : "unit.frames", { n: numero(r.frames) })
  const ore = conTempo ? oreEMinuti(r.integration_s) : frame
  const senza = t("unit.untimed", { n: numero(r.untimed) })
  const fr = conTempo
    ? [frame, r.untimed > 0 ? senza : ""].filter(Boolean).join(PUNTO)
    : t("state.untimed")
  const n = r.productions.length
  const tag = mosaico
    ? t("archive.mosaic.badge", { n: numero(r.panels ?? 0) })
    : n > 1
      ? t("unit.productions", { n: numero(n) })
      : ""
  const prod = mosaico
    ? t("archive.list.mosaic", { n: numero(r.panels ?? 0) })
    : n > 1
      ? t("unit.productions", { n: numero(n) })
      : t("archive.list.one")
  const filT = r.filters.length
    ? r.filters.map((f) => f.name).join(PUNTO)
    : t("archive.unknown.filters")
  const aria = t("archive.card.aria", {
    nome: [nome, comune].filter(Boolean).join(", "),
    ore: conTempo ? ore : t("state.untimed"),
  })
  return { nome, comune, sub, ore, fr, tag, prod, filT, aria }
}

/** La carta dei frame senza oggetto: "Non risolti" senza ASTAP, se no "Senza oggetti
 *  identificati" (tavola, stato "nessun oggetto identificato"). */
export function pezziFuori(f: Fuori): Pezzi {
  const senzaAstap = f.solver_missing
  const nome = maiuscola(t(senzaAstap ? "archive.unresolved.tag" : "archive.unnamed.tag"))
  const frame = t(f.frames === 1 ? "unit.frames.one" : "unit.frames", { n: numero(f.frames) })
  const conTempo = !nessunaDurata(f.integration_s, f.untimed)
  return {
    nome,
    comune: t(senzaAstap ? "archive.unresolved.why" : "archive.unnamed.why"),
    // la tavola dice gruppi e pannelli, che l'API non conta: la riga resta vuota
    sub: "",
    ore: conTempo ? oreEMinuti(f.integration_s) : frame,
    fr: conTempo ? frame : t("state.untimed"),
    tag: t(senzaAstap ? "archive.unresolved.tag" : "archive.unnamed.tag"),
    prod: String.fromCharCode(0x2014),
    filT: f.filters.length
      ? f.filters.map((x) => x.name).join(PUNTO)
      : t("archive.unknown.filters"),
    aria: t("archive.outside.aria", { nome, frame }),
  }
}
