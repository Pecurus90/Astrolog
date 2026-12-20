import { useQuery } from "@tanstack/react-query"
import type { CSSProperties, ReactNode } from "react"
import { Link } from "react-router"

import { api } from "./api/client"
import type { components } from "./api/schema"
import { Avviso } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { TRATTEGGIO, VIA } from "./componenti/disegno"
import { nomeDelFiltro } from "./FiltriUsati"
import { mesiBrevi, mesiIniziali, numero, oreEMinuti, oreOSenzaDurata, t, unDecimale } from "./i18n"
import { anello, tinte } from "./anelloDeiFiltri"
import { pallinoDi } from "./MisureDati"

/**
 * The Dashboard's year on the phone (board v76) until step 48: one card with the total, the
 * months, the filters. The desktop is `Anno`, on board v139.
 */

// The year's totals from /api/v1/year, already counted, that the Dashboard's year section draws.
export type Anno = components["schemas"]["YearOut"]
// One month's bar: its hours, the same month a year before, both bar heights.
export type Mese = Anno["months"][number]
// One filter row beside the ring: at most six, `others` and `no_filter` last.
export type Riga = Anno["rows"][number]

// board inline style of the phone's "Nessuna posa"
const VUOTO_TELEFONO: CSSProperties = { borderTop: "1px solid var(--linea)", paddingTop: 14 }

// Query of this year's totals (/api/v1/year): integration, months, filter shares.
export function useAnno() {
  return useQuery({
    queryKey: ["year"],
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/year")
      if (error) throw new Error("year")
      return data
    },
  })
}

/** La differenza col segno della tavola, meno tipografico o piu': "+4 h". */
export function scarto(s: number): string {
  if (s === 0) return t("dashboard.year.zero")
  return `${s < 0 ? "\u2212" : "+"}${oreEMinuti(Math.abs(s))}`
}

/** L'altezza di una barra fra il 14 e l'86% della colonna; un mese senza ore non ha barra
 *  (tavola v80, stato J "zeri"). */
export function altezza(s: number, quota: number): string {
  return s === 0 ? "0%" : `${14 + quota * 72}%`
}

/** Una barra del mese (tavola `months`): altezza dall'API. */
function barra(m: Mese) {
  return {
    h: m.future ? "40%" : altezza(m.integration_s, m.bar),
    gh: altezza(m.previous_s, m.previous_bar),
    bg: m.future ? TRATTEGGIO : m.current ? "var(--giorno-su)" : "var(--barra-mese)",
    ring: m.future ? "var(--barretta-spenta)" : "transparent",
  }
}

// [T] Dashboard `filterRing`: the paper thread between two slices, in percent
export const FILO = 0.6

/** "Altri N filtri": a pie of each one's first colour, equal slices (board v81). */
export function tortaDegliAltri(r: Riga): string {
  const n = r.passbands.length
  const fette = r.passbands.map(
    (b, i) => `${tinte(b)[0]} ${(i / n) * 100}% ${((i + 1) / n) * 100}%`,
  )
  return `conic-gradient(${fette.join(", ")})`
}

/** Il pallino di una riga; "altri N filtri" e' una torta del primo colore di ognuno (tavola v81). */
function pallinoDellaRiga(r: Riga): CSSProperties {
  if (r.kind !== "others") return pallinoDi(r.passbands[0] ?? "UNKNOWN")
  return { background: tortaDegliAltri(r), border: 0 }
}

// Label of a filter-share row: the filter's name, or "others" with how many they are.
export function nomeDellaRiga(r: Riga): string {
  return r.kind === "others"
    ? t("dashboard.year.filters.others", { n: numero(r.count) })
    : nomeDelFiltro(r.name)
}

// Round arrow link from the year card to the Statistics page.
function Statistiche() {
  return (
    <Link
      className="al-dash__tondo-3"
      to="/statistiche"
      aria-label={t("dashboard.year.open")}
      title={t("nav.stats")}
    >
      {"\u2197"}
    </Link>
  )
}

// Bars of integration month by month, with last year's bar behind when it is known.
function Mesi({ anno, telefono }: { anno: Anno; telefono: boolean }) {
  const nomi = mesiBrevi()
  const iniziali = mesiIniziali()
  const detto = t(anno.previous_known ? "dashboard.year.bars" : "dashboard.year.bars.alone", {
    anno: String(anno.year),
  })
  return (
    <>
      <div
        className={telefono ? "al-dash__griglia-19" : "al-dash__griglia-13"}
        role="img"
        aria-label={detto}
      >
        {anno.months.map((m) => {
          const b = barra(m)
          const pezzi = (
            <>
              <span
                className="al-dash__pillola-9"
                data-anim="1"
                style={{
                  ...VIA,
                  height: b.h,
                  background: b.bg,
                  boxShadow: `inset 0 0 0 1px ${b.ring}`,
                }}
              />
              {anno.previous_known && (
                <span
                  className={telefono ? "al-dash__strato-3" : "al-dash__strato-2"}
                  style={{ height: b.gh }}
                />
              )}
            </>
          )
          return telefono ? (
            <div key={m.month} className="al-dash__riga-45">
              {pezzi}
            </div>
          ) : (
            <div key={m.month} className="al-dash__colonna-16">
              {m.current && anno.integration_s > 0 && (
                <span className="al-dash__strato-1">
                  {oreOSenzaDurata(m.integration_s, m.untimed)}
                </span>
              )}
              {pezzi}
            </div>
          )
        })}
      </div>
      {telefono ? (
        <div className="al-dash__griglia-20" aria-hidden="true">
          {nomi.map((n) => (
            <span key={n}>{n}</span>
          ))}
        </div>
      ) : (
        <div className="al-dash__griglia-10" aria-hidden="true">
          {nomi.map((n, i) => (
            <span key={n}>
              <span className="al-dash__mese-lungo">{n}</span>
              <span className="al-dash__mese-corto">{iniziali[i]}</span>
            </span>
          ))}
        </div>
      )}
    </>
  )
}

// Ring of the year's filter shares, the leading filter's percentage in its middle.
function Anello({ anno, telefono }: { anno: Anno; telefono: boolean }) {
  const primo = anno.filters[0]
  if (!primo) return null
  return (
    <span
      className={telefono ? "al-dash__tondo-15" : "al-dash__tondo-10"}
      data-anim="1"
      style={{ ...VIA, background: anello(anno.filters, FILO) }}
    >
      <span className={telefono ? "al-dash__tondo-16" : "al-dash__tondo-11"}>
        <span className={telefono ? "al-dash__testo-41" : "al-dash__testo-26"}>
          {`${numero(primo.share_pct)}%`}
        </span>
        <span className={telefono ? "al-dash__testo-17" : "al-dash__testo-13"}>
          {t("dashboard.year.filters.in", { filtro: nomeDelFiltro(primo.name) })}
        </span>
      </span>
    </span>
  )
}

// Year card on phone: total integration, nights and averages, month bars, filter shares.
export function AnnoTelefono({ anno }: { anno: Anno }) {
  const a = String(anno.year)
  const sotto = [
    t("unit.nights", { n: numero(anno.nights) }),
    anno.per_night_s === null
      ? t("dashboard.year.tel.noAverage")
      : t("dashboard.year.tel.perNight", { ore: oreEMinuti(anno.per_night_s) }),
    t("dashboard.year.tel.perMonth", { n: unDecimale(anno.per_month) }),
  ].join(" \u00b7 ")
  return (
    <CartaTelefono anno={a} sotto={sotto}>
      <span className="al-dash__testo-43">{oreOSenzaDurata(anno.integration_s, anno.untimed)}</span>
      <Mesi anno={anno} telefono />
      {anno.previous_known && (
        <span className="al-dash__testo-13">
          {t("dashboard.year.tel.vs", {
            anno: String(anno.previous_year),
            scarto: scarto(anno.vs_previous_s),
          })}
        </span>
      )}
      {anno.filters.length > 0 ? (
        <div className="al-dash__griglia-21">
          <Anello anno={anno} telefono />
          <div className="al-dash__colonna-30">
            {anno.rows.map((r) => (
              <span key={`${r.kind}${r.name}`} className="al-dash__griglia-22">
                <i className="al-dash__tondo-17" style={pallinoDellaRiga(r)} />
                <b className="al-dash__testo-7">{nomeDellaRiga(r)}</b>
                <span>{`${numero(r.share_pct)}%`}</span>
              </span>
            ))}
          </div>
        </div>
      ) : (
        <span className="al-dash__testo-18" style={VUOTO_TELEFONO}>
          {t("dashboard.year.none", { anno: a })}
        </span>
      )}
    </CartaTelefono>
  )
}

/** La carta "Il 2026" del telefono: titolo, riga sotto se c'e', e Statistiche (tavola 249-250). */
function CartaTelefono({
  anno,
  sotto,
  children,
}: {
  anno: string
  sotto?: string
  children: ReactNode
}) {
  return (
    <Carta
      formato="telefono"
      etichetta={t("dashboard.year.short", { anno })}
      ritardo={360}
      padding="20px"
      gap="14"
    >
      <div className="al-dash__riga-25" style={{ alignItems: "center" }}>
        <span style={{ display: "flex", flexDirection: "column", gap: 2, minWidth: 0 }}>
          <span className="al-dash__testo-29">{t("dashboard.year.short", { anno })}</span>
          {sotto && <span className="al-dash__testo-13">{sotto}</span>}
        </span>
        <Statistiche />
      </div>
      {children}
    </Carta>
  )
}

/** The year that did not come, on the phone: the notice inside the card. */
export function AnnoCheNonRispondeTelefono({
  anno,
  riprova,
}: {
  anno: string
  riprova: () => void
}) {
  return (
    <CartaTelefono anno={anno}>
      <Avviso
        tipo="riga"
        formato="telefono"
        segno="!"
        titolo={t("dashboard.year.failed", { anno })}
        azione={t("action.retry")}
        onAzione={riprova}
      />
    </CartaTelefono>
  )
}
