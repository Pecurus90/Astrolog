import type { components } from "./api/schema"
import { Filtri, type GruppoFiltri } from "./componenti/Filtri"
import type { Formato } from "./componenti/Tema"
import { COSTELLAZIONI, inOrdineDiNome } from "./costellazioni"
import { type Chiave, gradi, numero, oreEMinuti, t, maiuscola } from "./i18n"
import {
  CAMPI_ALTRI,
  type CampoAltro,
  CRITERI_DI_PARTENZA,
  type Criteri,
  DIREZIONI,
  nomeDelCatalogo,
} from "./PlannerDati"

// One of the six object kinds the Criteri narrow the Planner list by.
type TypeGroup = components["schemas"]["TypeGroup"]
// The Planner list's sort: hours first, then altitude, catalogue, size, magnitude, ...
type Order = components["schemas"]["Order"]

// [D tavola v84 Planner:879] half an hour to eight, by half hours
const DURATA_MIN = 30
// Longest session the Planner criteria allow, in minutes.
const DURATA_MAX = 480
// Step of the session length buttons, in minutes.
const DURATA_PASSO = 30

// [T] cupola.js 58-59: the six kinds of the sky and their colours on the map
const TIPI: readonly [TypeGroup, string][] = [
  ["galaxies", "#ffbe85"],
  ["nebulae", "#ff8aa0"],
  ["planetary_nebulae", "#62dccb"],
  ["supernova_remnants", "#c39cff"],
  ["open_clusters", "#94bcff"],
  ["globular_clusters", "#ffe07a"],
]
// Catalogues the Planner list can be narrowed to.
const CATALOGHI = ["messier", "ngc", "ic", "sh2", "other"] as const
// the Moon criterion's choices: the bands are the words every page says
const LUNA: Record<"broad" | "oiii" | "narrow" | "none", Chiave> = {
  broad: "band.broad",
  oiii: "band.oiii",
  narrow: "band.narrow",
  none: "planner.criteria.moon.none",
}
// the archive criterion's choices
const ARCHIVIO: Record<"all" | "never" | "shot", Chiave> = {
  all: "ui.word.all",
  never: "planner.criteria.summary.never",
  shot: "planner.criteria.summary.shot",
}
// Sort orders of the Planner list, each with its label key.
const ORDINI: readonly [Order, Chiave][] = [
  ["hours", "planner.criteria.order.hours"],
  ["altitude", "measure.name.altitude"],
  ["catalogue", "ui.word.catalogue"],
  ["size", "planner.criteria.order.size"],
  ["magnitude", "planner.criteria.order.magnitude"],
  ["surface_brightness", "planner.criteria.order.surface"],
  ["highest_at", "planner.criteria.order.highest"],
]
// Label key and placeholder of each numeric Planner criterion (magnitude, size, Dec, RA).
const ETICHETTE_ALTRI: Record<CampoAltro, [Chiave, string | null]> = {
  magnitude_max: ["planner.criteria.magnitude", null],
  surface_max: ["planner.criteria.surface", null],
  size_min: ["planner.criteria.sizeMin", "0"],
  size_max: ["planner.criteria.sizeMax", null],
  dec_min: ["planner.criteria.decMin", "\u221290"],
  dec_max: ["planner.criteria.decMax", "90"],
  ra_min: ["planner.criteria.raMin", "0"],
  ra_max: ["planner.criteria.raMax", "360"],
}

// The list with the value removed if present, added at the end if not.
function scambia<T>(elenco: readonly T[], v: T): T[] {
  return elenco.includes(v) ? elenco.filter((x) => x !== v) : [...elenco, v]
}

/** What the Criteri start from and what the list says back. */
export interface DatiDeiCriteri {
  criteri: Criteri
  cambia: (c: Criteri) => void
  altezze: readonly number[]
  altezzaImp: number
  durataImp: number
  totale: number | null
  archivioVuoto: boolean
}

/**
 * The groups of the Criteri (tavola v139 Planner 685-693, v115: the Filtri of the Archivio):
 * counters, Moon, direction, kind, catalogue, archive, the other numbers, the order.
 */
function gruppiDeiCriteri(d: DatiDeiCriteri): GruppoFiltri[] {
  const c = d.criteri
  const metti = (x: Partial<Criteri>) => d.cambia({ ...c, ...x })
  const alt = c.alt ?? d.altezzaImp
  const dur = c.dur ?? d.durataImp
  const piuBassa = [...d.altezze].reverse().find((a) => a < alt)
  const piuAlta = d.altezze.find((a) => a > alt)
  return [
    {
      l: t("planner.criteria.altitude"),
      forma: "contatore",
      opz: [
        {
          l: gradi(alt),
          meno: piuBassa === undefined ? undefined : () => metti({ alt: piuBassa }),
          piu: piuAlta === undefined ? undefined : () => metti({ alt: piuAlta }),
          menoL: t("planner.criteria.altitude.less"),
          piuL: t("planner.criteria.altitude.more"),
        },
      ],
    },
    {
      l: t("planner.criteria.duration"),
      forma: "contatore",
      opz: [
        {
          l: oreEMinuti(dur * 60),
          meno: dur > DURATA_MIN ? () => metti({ dur: dur - DURATA_PASSO }) : undefined,
          piu: dur < DURATA_MAX ? () => metti({ dur: dur + DURATA_PASSO }) : undefined,
          menoL: t("planner.criteria.duration.less"),
          piuL: t("planner.criteria.duration.more"),
        },
      ],
    },
    {
      l: t("planner.criteria.moon"),
      forma: "segmentato",
      ruolo: "radio",
      misura: "piccola",
      opz: (["broad", "oiii", "narrow", "none"] as const).map((k) => ({
        l: maiuscola(t(LUNA[k])),
        sel: c.luna === k,
        on: () => metti({ luna: k }),
      })),
    },
    {
      l: t("planner.criteria.direction"),
      forma: "spunta",
      opz: DIREZIONI.map((k) => ({
        l: t(`unit.dir.${k}` as Chiave),
        sel: c.dir.includes(k),
        on: () => metti({ dir: scambia(c.dir, k) }),
      })),
    },
    {
      l: maiuscola(t("ui.word.type")),
      forma: "spunta",
      opz: TIPI.map(([k, colore]) => ({
        l: t(`planner.kind.${k}` as Chiave),
        colore,
        sel: c.tipi.includes(k),
        on: () => metti({ tipi: scambia(c.tipi, k) }),
      })),
    },
    {
      l: maiuscola(t("ui.word.catalogue")),
      forma: "spunta",
      opz: CATALOGHI.map((k) => ({
        l: nomeDelCatalogo(k),
        sel: c.cats.includes(k),
        on: () => metti({ cats: scambia(c.cats, k) }),
      })),
    },
    d.archivioVuoto
      ? { l: t("nav.archive"), nota: t("planner.criteria.archive.empty") }
      : {
          l: t("nav.archive"),
          forma: "segmentato",
          ruolo: "radio",
          misura: "piccola",
          opz: (["all", "never", "shot"] as const).map((k) => ({
            l: maiuscola(t(ARCHIVIO[k])),
            sel: c.arch === k,
            on: () => metti({ arch: k }),
          })),
        },
    {
      l: t("planner.criteria.others"),
      campi: CAMPI_ALTRI.map((k) => {
        const [chiave, segnaposto] = ETICHETTE_ALTRI[k]
        return {
          l: t(chiave),
          v: c.altri[k],
          ph: segnaposto ?? t("planner.criteria.all"),
          on: (v: string) => metti({ altri: { ...c.altri, [k]: v } }),
        }
      }),
      tendina: {
        l: maiuscola(t("ui.word.constellation")),
        v: c.cost,
        on: (v: string) => metti({ cost: v }),
        opz: [
          { v: "", l: t("planner.criteria.constellation.all") },
          ...inOrdineDiNome(Object.keys(COSTELLAZIONI)).map((k) => ({
            v: k,
            l: COSTELLAZIONI[k] ?? k,
          })),
        ],
      },
    },
    {
      l: t("planner.criteria.order"),
      ruolo: "radio",
      misura: "piccola",
      opz: ORDINI.map(([k, chiave]) => ({
        l: maiuscola(t(chiave)),
        sel: c.ord === k,
        on: () => metti({ ord: k }),
      })),
    },
  ]
}

/** How many objects answer the Criteri tonight, as the foot says it. */
function contoDeiCriteri(totale: number | null): string {
  if (totale === null) return ""
  return totale === 1
    ? t("planner.criteria.count.one")
    : t("planner.criteria.count", { n: numero(totale) })
}

/**
 * **Criteri** of Migliori di stanotte (tavola v139 Planner 47, CieloLista 18): the Filtri with
 * their foot. What the user chooses goes to `GET /planner/list` as it is.
 */
export function CieloCriteri({
  dati,
  formato,
  onChiudi,
  onMostra,
}: {
  dati: DatiDeiCriteri
  formato: Formato
  onChiudi?: (() => void) | undefined
  onMostra?: (() => void) | undefined
}) {
  const cambiati = JSON.stringify(dati.criteri) !== JSON.stringify(CRITERI_DI_PARTENZA)
  const filtri = (
    <Filtri
      gruppi={gruppiDeiCriteri(dati)}
      colonne={1}
      piede
      conto={contoDeiCriteri(dati.totale)}
      attivi={cambiati ? 1 : 0}
      onTogli={() => dati.cambia(CRITERI_DI_PARTENZA)}
      formato={formato}
      {...(onMostra && { mostra: t("planner.criteria.show"), onMostra })}
    />
  )
  if (!onChiudi) return filtri
  return (
    <>
      <span className="al-plan__criteri-testa">
        <span className="al-colonna al-spazio-1 al-riducibile">
          <b className="al-testo al-testo--titolo al-testo--forte">
            {t("planner.criteria.button.title")}
          </b>
        </span>
        <button
          type="button"
          className="al-bottone al-bottone--tenue al-bottone--icona"
          onClick={onChiudi}
          aria-label={t("planner.criteria.close")}
        >
          {"\u00d7"}
        </button>
      </span>
      {filtri}
    </>
  )
}
