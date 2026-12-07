import type { CSSProperties } from "react"

import type { components } from "./api/schema"
import { PillolaScelta } from "./componenti/PillolaScelta"
import type { Formato } from "./componenti/Tema"
import { COSTELLAZIONI, inOrdineDiNome } from "./costellazioni"
import { type Chiave, gradi, numero, oreEMinuti, t } from "./i18n"
import {
  CAMPI_ALTRI,
  type CampoAltro,
  CRITERI_DI_PARTENZA,
  type Criteri,
  DIREZIONI,
  altriScritti,
  nomeDelCatalogo,
} from "./PlannerDati"

type TypeGroup = components["schemas"]["TypeGroup"]
type Order = components["schemas"]["Order"]

// [D tavola v84 Planner:879] half an hour to eight, by half hours
const DURATA_MIN = 30
const DURATA_MAX = 480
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
const CATALOGHI = ["messier", "ngc", "ic", "sh2", "other"] as const
const ORDINI: readonly [Order, Chiave][] = [
  ["hours", "planner.criteria.order.hours"],
  ["altitude", "planner.criteria.order.altitude"],
  ["catalogue", "planner.criteria.order.catalogue"],
  ["size", "planner.criteria.order.size"],
  ["magnitude", "planner.criteria.order.magnitude"],
  ["surface_brightness", "planner.criteria.order.surface"],
  ["highest_at", "planner.criteria.order.highest"],
]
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

const COLONNA: CSSProperties = { display: "flex", flexDirection: "column", gap: 8 }
const NOTA: CSSProperties = { fontSize: 12, color: "var(--tenue)", textWrap: "pretty" }

function scambia<T>(elenco: readonly T[], v: T): T[] {
  return elenco.includes(v) ? elenco.filter((x) => x !== v) : [...elenco, v]
}

/**
 * **Criteri** of Migliori di stanotte (tavola v84 CieloCriteri): what the user chooses goes to
 * `GET /planner/list` as it is; the count and the list come back from there.
 */
export function CieloCriteri({
  criteri: c,
  cambia,
  altezze,
  altezzaImp,
  durataImp,
  totale,
  archivioVuoto,
  altriAperti,
  onAltri,
  formato,
  onChiudi,
  onMostra,
}: {
  criteri: Criteri
  cambia: (c: Criteri) => void
  altezze: readonly number[]
  altezzaImp: number
  durataImp: number
  totale: number | null
  archivioVuoto: boolean
  altriAperti: boolean
  onAltri: () => void
  formato: Formato
  onChiudi?: (() => void) | undefined
  onMostra?: (() => void) | undefined
}) {
  const metti = (x: Partial<Criteri>) => cambia({ ...c, ...x })
  const alt = c.alt ?? altezzaImp
  const dur = c.dur ?? durataImp
  const piuBassa = [...altezze].reverse().find((a) => a < alt)
  const piuAlta = altezze.find((a) => a > alt)
  const passi = [
    {
      l: t("planner.criteria.altitude"),
      v: gradi(alt),
      meno: piuBassa === undefined ? undefined : () => metti({ alt: piuBassa }),
      piu: piuAlta === undefined ? undefined : () => metti({ alt: piuAlta }),
      menoL: t("planner.criteria.altitude.less"),
      piuL: t("planner.criteria.altitude.more"),
    },
    {
      l: t("planner.criteria.duration"),
      v: oreEMinuti(dur * 60),
      meno: dur > DURATA_MIN ? () => metti({ dur: dur - DURATA_PASSO }) : undefined,
      piu: dur < DURATA_MAX ? () => metti({ dur: dur + DURATA_PASSO }) : undefined,
      menoL: t("planner.criteria.duration.less"),
      piuL: t("planner.criteria.duration.more"),
    },
  ]
  const n = altriScritti(c)
  const cambiati = JSON.stringify(c) !== JSON.stringify(CRITERI_DI_PARTENZA)
  const piccola = { misura: "piccola", fondo: "carta", formato } as const

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 14, minWidth: 0 }}>
      <div style={{ display: "flex", alignItems: "flex-start", gap: 12 }}>
        <div style={{ display: "flex", flexDirection: "column", gap: 2, flex: 1, minWidth: 0 }}>
          <b style={{ fontSize: 15, fontWeight: 600 }}>{t("planner.criteria.title")}</b>
          <span style={NOTA}>{t("planner.criteria.sub")}</span>
        </div>
        {onChiudi && (
          <button
            type="button"
            className="al-bottone al-bottone--icona al-bottone--tenue"
            onClick={onChiudi}
            aria-label={t("planner.criteria.close")}
          >
            {"\u00d7"}
          </button>
        )}
      </div>
      <div style={{ display: "flex", flexDirection: "column", gap: 2 }}>
        {passi.map((x) => (
          <div
            key={x.l}
            style={{
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              gap: 12,
              minHeight: 44,
            }}
          >
            <span style={{ fontSize: 14 }}>{x.l}</span>
            <span style={{ display: "flex", alignItems: "center", gap: 4 }}>
              <button
                type="button"
                className="al-bottone al-bottone--tenue al-bottone--icona al-bottone--piccolo"
                onClick={x.meno}
                disabled={!x.meno}
                aria-label={x.menoL}
              >
                {"\u2212"}
              </button>
              <b
                style={{
                  minWidth: 66,
                  textAlign: "center",
                  fontWeight: 500,
                  fontVariantNumeric: "tabular-nums",
                }}
              >
                {x.v}
              </b>
              <button
                type="button"
                className="al-bottone al-bottone--tenue al-bottone--icona al-bottone--piccolo"
                onClick={x.piu}
                disabled={!x.piu}
                aria-label={x.piuL}
              >
                +
              </button>
            </span>
          </div>
        ))}
      </div>
      <div style={COLONNA}>
        <span style={NOTA}>{t("planner.criteria.moon")}</span>
        <PillolaScelta
          forma="segmentato"
          {...piccola}
          etichetta={t("planner.criteria.moon")}
          opzioni={(["broad", "oiii", "narrow", "none"] as const).map((k) => ({
            l: t(`planner.criteria.moon.${k}`),
            sel: c.luna === k,
            on: () => metti({ luna: k }),
          }))}
        />
      </div>
      <div style={COLONNA}>
        <span style={NOTA}>{t("planner.criteria.direction")}</span>
        <PillolaScelta
          forma="spunta"
          {...piccola}
          multipla
          etichetta={t("planner.criteria.direction.label")}
          opzioni={DIREZIONI.map((d) => ({
            l: t(`planner.dir.${d}` as Chiave),
            sel: c.dir.includes(d),
            on: () => metti({ dir: scambia(c.dir, d) }),
          }))}
        />
      </div>
      <div style={COLONNA}>
        <span style={NOTA}>{t("planner.criteria.kind")}</span>
        <PillolaScelta
          forma="spunta"
          {...piccola}
          multipla
          etichetta={t("planner.criteria.kind")}
          opzioni={TIPI.map(([k, colore]) => ({
            l: t(`planner.kind.${k}` as Chiave),
            colore,
            sel: c.tipi.includes(k),
            on: () => metti({ tipi: scambia(c.tipi, k) }),
          }))}
        />
      </div>
      <div style={COLONNA}>
        <span style={NOTA}>{t("planner.criteria.catalogue")}</span>
        <PillolaScelta
          forma="spunta"
          {...piccola}
          multipla
          etichetta={t("planner.criteria.catalogue")}
          opzioni={CATALOGHI.map((k) => ({
            l: nomeDelCatalogo(k),
            sel: c.cats.includes(k),
            on: () => metti({ cats: scambia(c.cats, k) }),
          }))}
        />
      </div>
      {archivioVuoto ? (
        <span style={NOTA}>{t("planner.criteria.archive.empty")}</span>
      ) : (
        <div style={COLONNA}>
          <span style={NOTA}>{t("planner.criteria.archive")}</span>
          <PillolaScelta
            forma="segmentato"
            {...piccola}
            etichetta={t("planner.criteria.archive")}
            opzioni={(["all", "never", "shot"] as const).map((k) => ({
              l: t(`planner.criteria.archive.${k}`),
              sel: c.arch === k,
              on: () => metti({ arch: k }),
            }))}
          />
        </div>
      )}
      <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
        <button
          type="button"
          onClick={onAltri}
          aria-expanded={altriAperti}
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            gap: 10,
            minHeight: 44,
            padding: 0,
            border: 0,
            background: "transparent",
            color: "inherit",
            cursor: "pointer",
            fontSize: 14,
            fontWeight: 600,
          }}
        >
          <span>
            {n ? t("planner.criteria.others.n", { n: numero(n) }) : t("planner.criteria.others")}
          </span>
          <span aria-hidden="true">{altriAperti ? "\u25b4" : "\u25be"}</span>
        </button>
        {altriAperti && (
          <div
            style={{
              display: "grid",
              gridTemplateColumns: "minmax(0,1fr) minmax(0,1fr)",
              gap: 10,
            }}
          >
            {CAMPI_ALTRI.map((k) => {
              const [chiave, segnaposto] = ETICHETTE_ALTRI[k]
              return (
                <label
                  key={k}
                  style={{ display: "flex", flexDirection: "column", gap: 5, ...NOTA, minWidth: 0 }}
                >
                  {t(chiave)}
                  <input
                    inputMode="decimal"
                    value={c.altri[k]}
                    placeholder={segnaposto ?? t("planner.criteria.all")}
                    onChange={(e) => metti({ altri: { ...c.altri, [k]: e.target.value } })}
                    className="al-campo al-campo--numero al-campo--piccolo"
                    style={{ width: "100%", textAlign: "left", padding: "0 12px" }}
                  />
                </label>
              )
            })}
            <label
              style={{
                gridColumn: "1 / -1",
                display: "flex",
                flexDirection: "column",
                gap: 5,
                ...NOTA,
              }}
            >
              {t("planner.criteria.constellation")}
              <select
                className="al-tendina"
                value={c.cost}
                onChange={(e) => metti({ cost: e.target.value })}
                style={{ width: "100%" }}
              >
                <option value="">{t("planner.criteria.constellation.all")}</option>
                {inOrdineDiNome(Object.keys(COSTELLAZIONI)).map((k) => (
                  <option key={k} value={k}>
                    {COSTELLAZIONI[k]}
                  </option>
                ))}
              </select>
            </label>
          </div>
        )}
      </div>
      <div style={COLONNA}>
        <span style={NOTA}>{t("planner.criteria.order")}</span>
        <PillolaScelta
          forma="pillole"
          {...piccola}
          etichetta={t("planner.criteria.order")}
          opzioni={ORDINI.map(([k, chiave]) => ({
            l: t(chiave),
            sel: c.ord === k,
            on: () => metti({ ord: k }),
          }))}
        />
      </div>
      <div
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: 12,
          flexWrap: "wrap",
          paddingTop: 10,
          borderTop: "1px solid var(--linea)",
        }}
      >
        <b style={{ fontSize: 13, fontWeight: 600 }}>
          {totale === null
            ? ""
            : totale === 1
              ? t("planner.criteria.count.one")
              : t("planner.criteria.count", { n: numero(totale) })}
        </b>
        <span style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
          {cambiati && (
            <button
              type="button"
              className="al-bottone al-bottone--testo al-bottone--piccolo"
              onClick={() => cambia(CRITERI_DI_PARTENZA)}
            >
              {t("planner.criteria.reset")}
            </button>
          )}
          {onMostra && (
            <button
              type="button"
              className="al-bottone al-bottone--pieno al-bottone--piccolo"
              onClick={onMostra}
            >
              {t("planner.criteria.show")}
            </button>
          )}
        </span>
      </div>
    </div>
  )
}
