import type { CSSProperties } from "react"
import { Link } from "react-router"

import { Anello } from "./componenti/Anello"
import { Avviso } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { type MeseDelGrafico, Mesi } from "./componenti/Mesi"
import type { Formato } from "./componenti/Tema"
import { nomeDelFiltro } from "./FiltriUsati"
import { mesiBrevi, mesiIniziali, numero, oreEMinuti, oreOSenzaDurata, t, unDecimale } from "./i18n"
import { spicchi, tinte } from "./anelloDeiFiltri"
import { tintaDi } from "./MisureDati"
import {
  altezza,
  type Anno,
  AnnoCheNonRispondeTelefono,
  AnnoTelefono,
  FILO,
  type Mese,
  nomeDellaRiga,
  type Riga,
  scarto,
  tortaDegliAltri,
  useAnno,
} from "./AnnoTelefono"

/** The months as the common chart takes them: heights from the API, last year when known. */
function mesiDi(anno: Anno): MeseDelGrafico[] {
  const nomi = mesiBrevi()
  const iniziali = mesiIniziali()
  return anno.months.map((m: Mese, i) => ({
    l: nomi[i] ?? "",
    c: iniziali[i] ?? "",
    h: m.future ? "40%" : altezza(m.integration_s, m.bar),
    prima: anno.previous_known ? altezza(m.previous_s, m.previous_bar) : undefined,
    stato: m.future ? "futuro" : m.current ? "corrente" : "passato",
    tag:
      m.current && anno.integration_s > 0 ? oreOSenzaDurata(m.integration_s, m.untimed) : undefined,
  }))
}

/** A row's dot: its filter's ink; "altri N filtri" a pie of each one's first colour (v81). */
function pallino(r: Riga): { colore: string; vuoto: boolean } {
  if (r.kind !== "others") {
    const banda = r.passbands[0] ?? "UNKNOWN"
    return { colore: tinte(banda)[0] ?? "var(--tenue)", vuoto: tintaDi(banda).vuoto === true }
  }
  return { colore: tortaDegliAltri(r), vuoto: false }
}

/** The year on desktop (board v139, 121-145): "Il 2026, fino a oggi" and "Filtri del 2026". */
function Desktop({ anno }: { anno: Anno }) {
  const a = String(anno.year)
  const prima = String(anno.previous_year)
  const primo = anno.filters[0]
  return (
    <>
      <Carta
        colonne={8}
        etichetta={t("dashboard.year.title", { anno: a })}
        ritardo={360}
        padding="s-6 s-7"
        griglia="var(--z-260) minmax(0,1fr)"
        gap="s-7"
      >
        <div className="al-colonna al-spazio-4">
          <span className="al-testo al-testo--titolo al-testo--forte">
            {t("dashboard.year.title", { anno: a })}
          </span>
          <span className="al-colonna">
            <span className="al-testo al-testo--numero-enorme">
              {oreOSenzaDurata(anno.integration_s, anno.untimed)}
            </span>
            <span className="al-testo al-testo--tenue">
              {t("dashboard.year.inNights", { n: numero(anno.nights) })}
            </span>
          </span>
          <div className="al-dash__griglia-12">
            <span className="al-dash__riquadro-1 al-interno">
              <b className="al-testo al-testo--grande al-testo--forte">
                {anno.per_night_s === null ? "\u2014" : oreEMinuti(anno.per_night_s)}
              </b>
              <br />
              <span className="al-testo al-testo--nota al-testo--tenue">
                {t("dashboard.year.perNight")}
              </span>
            </span>
            <span className="al-dash__riquadro-1 al-interno">
              <b className="al-testo al-testo--grande al-testo--forte">
                {unDecimale(anno.per_month)}
              </b>
              <br />
              <span className="al-testo al-testo--nota al-testo--tenue">
                {t("dashboard.year.perMonth")}
              </span>
            </span>
          </div>
          <Link
            className="al-bottone al-bottone--tenue al-bottone--icona al-dash__blocco-11"
            to="/statistiche"
            aria-label={t("dashboard.year.open")}
            title={t("nav.stats")}
          >
            {"\u2197"}
          </Link>
        </div>
        <div className="al-colonna al-spazio-3">
          <Mesi
            mesi={mesiDi(anno)}
            aria={t(anno.previous_known ? "dashboard.year.bars" : "dashboard.year.bars.alone", {
              anno: a,
            })}
            legenda={
              anno.previous_known
                ? {
                    anno: a,
                    annoPrima: prima,
                    confronto: t("dashboard.year.vs", {
                      ore: oreEMinuti(anno.integration_s),
                      prima: oreEMinuti(anno.previous_same_period_s),
                      anno: prima,
                    }),
                    diff: scarto(anno.vs_previous_s),
                  }
                : undefined
            }
          />
        </div>
      </Carta>
      <Carta
        colonne={4}
        etichetta={t("dashboard.year.filters.title", { anno: a })}
        ritardo={420}
        padding="s-6"
        gap="s-5"
        giustifica="space-between"
      >
        <span className="al-testo al-testo--titolo al-testo--forte">
          {t("dashboard.year.filters.title", { anno: a })}
        </span>
        {primo ? (
          <>
            <div className="al-dash__griglia-14">
              <Anello
                misura="grande"
                segmenti={spicchi(anno.filters, FILO)}
                testo={`${numero(primo.share_pct)}%`}
                sotto={t("dashboard.year.filters.in", { filtro: nomeDelFiltro(primo.name) })}
              />
              <div className="al-colonna al-spazio-3">
                {anno.rows.map((r) => {
                  const p = pallino(r)
                  return (
                    <span
                      key={`${r.kind}${r.name}`}
                      className="al-dash__griglia-15 al-testo al-testo--testo"
                    >
                      <i
                        className="al-legenda__pallino"
                        aria-hidden="true"
                        data-vuoto={p.vuoto ? "true" : undefined}
                        style={{ "--legenda-colore": p.colore } as CSSProperties}
                      />
                      <span>
                        <b className="al-testo al-testo--forte">{nomeDellaRiga(r)}</b>{" "}
                        <span className="al-testo al-testo--nota al-testo--tenue">
                          {oreEMinuti(r.integration_s)}
                        </span>
                      </span>
                      <b className="al-testo al-testo--forte">{`${numero(r.share_pct)}%`}</b>
                    </span>
                  )
                })}
              </div>
            </div>
            <span className="al-testo al-testo--nota al-testo--tenue">
              {t("dashboard.year.filters.caption", { ore: oreEMinuti(anno.integration_s) })}
            </span>
          </>
        ) : (
          <span className="al-testo al-testo--tenue">{t("dashboard.year.none", { anno: a })}</span>
        )}
      </Carta>
    </>
  )
}

/**
 * The Dashboard's year (board v139): "Il 2026, fino a oggi" with a bar per month beside last
 * year's, and "Filtri del 2026" with the ring; one card on the phone (`AnnoTelefono`). All from
 * the API.
 */
export function AnnoDellaDashboard({ formato, anno }: { formato: Formato; anno: string }) {
  const lettura = useAnno()
  const tel = formato === "telefono"
  if (lettura.isPending) return null
  if (!lettura.data) {
    const riprova = () => void lettura.refetch()
    if (tel) return <AnnoCheNonRispondeTelefono anno={anno} riprova={riprova} />
    // [T] Dashboard.dc.html 121-124: the year does not come, the notice in its card
    return (
      <Carta
        colonne={12}
        etichetta={t("dashboard.year.title", { anno })}
        ritardo={360}
        padding="s-6 s-7"
        gap="s-5"
      >
        <span className="al-testo al-testo--titolo al-testo--forte">
          {t("dashboard.year.title", { anno })}
        </span>
        <Avviso
          tipo="riga"
          segno="!"
          titolo={t("dashboard.year.failed", { anno })}
          azione={t("action.retry")}
          onAzione={riprova}
        />
      </Carta>
    )
  }
  return tel ? <AnnoTelefono anno={lettura.data} /> : <Desktop anno={lettura.data} />
}
