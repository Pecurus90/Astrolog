/**
 * Le carte delle Notti sul desktop (tavola v139, `Notti.dc.html` 35-95): la notte protagonista,
 * l'elenco a confronto, tutto l'archivio. Formattano e basta.
 */
import type { CSSProperties } from "react"
import { Link } from "react-router"

import { nomeDelFiltro } from "./FiltriUsati"
import { BarraFiltri } from "./componenti/BarraFiltri"
import { Carta } from "./componenti/Carta"
import { gesto } from "./componenti/gesto"
import { Icona } from "./componenti/Icona"
import { Luna } from "./componenti/Luna"
import { type Dimensione, Pillola } from "./componenti/Pillola"
import { Ripresa } from "./componenti/Ripresa"
import { RigaElenco } from "./componenti/RigaElenco"
import {
  type Chiave,
  maiuscola,
  meseEAnno,
  nessunaDurata,
  numero,
  oreEMinuti,
  oreOSenzaDurata,
  t,
  meseIso,
  minuscola,
} from "./i18n"
import {
  type Elenco,
  type Cielo,
  type Notte,
  letturaDellaNotte,
  filtri,
  fonteDelSito,
  giornoBreve,
  oggettiInFila,
  segnoDi,
  sommaDelMese,
  testaDelCielo,
  titoloDi,
} from "./NottiDati"

/** La pillola del cielo di una notte, la stessa su ogni carta e riga. */
export function PillolaDelCielo({
  c,
  fondo,
  dimensione,
}: {
  c: Cielo
  fondo: "carta2" | "carta"
  dimensione: Dimensione
}) {
  return (
    <Pillola
      esito={c.esito === -1 ? "mancante" : c.esito}
      testo={c.pillola}
      segno={segnoDi(c.esito)}
      fondo={fondo}
      dimensione={dimensione}
    />
  )
}

/** La notte protagonista: titolo, sito, ore, cielo, Luna, oggetti e filtri. */
export function Protagonista({
  notte,
  sola,
  onApri,
}: {
  notte: Notte
  sola: boolean
  /** La freccia di Tutto della notte: la finestra col riepilogo. */
  onApri: () => void
}) {
  const { c, r, l, o, num } = letturaDellaNotte(notte)
  const fonte = fonteDelSito(notte)
  const piene = c.tacche?.piene ?? 0
  return (
    <Carta
      formato="desktop"
      etichetta={maiuscola(t("ui.word.theNight"))}
      tono="protagonista"
      colonne={sola ? 12 : 8}
      ritardo={0}
      padding="var(--s-7)"
      gap="var(--s-6)"
    >
      <div className="al-riga al-tra al-spazio-5">
        <span className="al-riga al-a-capo al-spazio-3 al-riducibile">
          <b className="al-testo al-testo--titolo al-testo--forte">{titoloDi(notte)}</b>
          {/* v79: the source out of the pill, beside it, wraps instead of cutting */}
          <span className="al-notti__sito">
            <Pillola
              esito="base"
              classe="al-notti__riga-5"
              titolo={`${notte.site} \u00B7 ${fonte}`}
            >
              <Icona nome="posizione" />
              <span className="al-notti__sito-nome al-puntini">{notte.site}</span>
            </Pillola>
            <span className="al-notti__sito-fonte al-testo al-testo--nota al-testo--tenue">
              {fonte}
            </span>
          </span>
        </span>
        <a
          className="al-bottone al-bottone--tenue al-bottone--icona"
          href="#"
          onClick={gesto(onApri)}
          aria-haspopup="dialog"
          aria-label={t("window.night")}
          title={t("window.night")}
        >
          <Icona nome="su-destra" />
        </a>
      </div>
      <div className="al-riga al-riga--in-basso al-a-capo al-spazio-5">
        <span className="al-testo al-testo--numero-enorme al-testo--di-fila" data-an="big">
          {num.grande}
        </span>
        <span className="al-comune__colonna-15">
          <span className="al-testo al-testo--medio">{num.parola}</span>
          <span className="al-testo al-testo--piccolo al-testo--tenue">{num.sotto}</span>
        </span>
      </div>
      <div className="al-notti__riga-7 al-interno">
        <PillolaDelCielo c={c} fondo="carta" dimensione="piccola" />
        <span className="al-notti__colonna-2">
          <b className="al-testo al-testo--testo al-testo--forte">{c.titolo}</b>
          <span className="al-testo al-testo--piccolo al-testo--tenue">{c.sotto}</span>
          {r && (
            <span className="al-notti__riga-8">
              <Ripresa tipo={r.tipo} testo={r.testo} />
            </span>
          )}
        </span>
        {c.tacche && c.esito !== -1 && (
          <span className="al-colonna al-spazio-2 al-riducibile">
            <span className="al-barrette al-barrette--piena al-notti__barrette" aria-hidden="true">
              {Array.from({ length: c.tacche.tutte }, (_, i) => (
                <span
                  key={i}
                  className={
                    i >= piene
                      ? "al-barrette__ora al-barrette__ora--vuota"
                      : c.esito === 0
                        ? "al-barrette__ora al-barrette__ora--buona"
                        : c.esito === 1
                          ? "al-barrette__ora al-barrette__ora--incerta"
                          : "al-barrette__ora al-barrette__ora--non-adatta"
                  }
                />
              ))}
            </span>
          </span>
        )}
        {c.modificaSito && (
          <Link to="/impostazioni/siti" className="al-bottone al-bottone--pieno">
            {t("action.editSite")}
          </Link>
        )}
        {l && (
          <span className="al-notti__riga-10">
            <Luna percento={l.pct} lato={l.lato} misura={32} titolo={l.titolo} testo={l.testo} />
          </span>
        )}
      </div>
      <div className="al-notti__griglia-3 al-separato">
        <div className="al-conf__fin">
          <span className="al-testo al-testo--piccolo al-testo--tenue">{t("ui.word.objects")}</span>
          {o.primi.map((x) => (
            <span key={x.nome} className="al-notti__griglia-4">
              <b className="al-testo al-testo--testo al-testo--forte al-testo--una-riga">
                {x.nome}
              </b>
              <span className="al-barra al-barra--spessa">
                <span
                  className="al-barra__pieno"
                  data-an="barra"
                  style={{ "--barra-parte": x.larghezza } as CSSProperties}
                />
              </span>
              <span className="al-notti__testo-7 al-testo al-testo--testo">{x.ore}</span>
            </span>
          ))}
          {o.altri && <span className="al-testo al-testo--piccolo al-testo--tenue">{o.altri}</span>}
        </div>
        <div className="al-conf__fin">
          <span className="al-testo al-testo--piccolo al-testo--tenue">{t("ui.word.filters")}</span>
          <BarraFiltri filtri={filtri(notte)} anima righe />
        </div>
      </div>
    </Carta>
  )
}

/** Una riga di *A confronto*. */
function Riga({
  notte,
  scelta,
  onScegli,
}: {
  notte: Notte
  scelta: boolean
  onScegli: () => void
}) {
  const { c, r, l } = letturaDellaNotte(notte)
  const tempo = oreOSenzaDurata(notte.integration_s, notte.untimed)
  const [dow = "", giorno = ""] = giornoBreve(notte).split(" ")
  return (
    <RigaElenco
      titolo={titoloDi(notte)}
      classe="al-notti__griglia-6"
      an="riga"
      attiva={scelta}
      etichetta={t("nights.row", {
        giorno: titoloDi(notte),
        sito: notte.site,
        ore: tempo,
        cielo: c.letto ? `${c.pillola}, ${c.letto}` : c.pillola,
      })}
      onScegli={onScegli}
    >
      <span className="al-colonna al-spazio-1">
        <span className="al-testo al-testo--titolo-grande">{giorno}</span>
        <span className="al-testo al-testo--nota al-testo--tenue">{dow}</span>
      </span>
      <span className="al-colonna al-spazio-1 al-riducibile">
        <b className="al-testo al-testo--testo al-testo--forte al-testo--una-riga">{notte.site}</b>
        <span className="al-testo al-testo--piccolo al-testo--tenue al-testo--una-riga">
          {oggettiInFila(notte)}
        </span>
      </span>
      <span className="al-colonna al-spazio-1">
        <span className="al-testo al-testo--medio al-testo--di-fila">{tempo}</span>
        <span className="al-testo al-testo--nota al-testo--tenue al-testo--di-fila">
          {t("unit.frames", { n: numero(notte.frames) })}
        </span>
      </span>
      <span className="al-notti__colonna-7">
        <BarraFiltri
          filtri={filtri(notte)}
          testo={filtri(notte)
            .map((f) => nomeDelFiltro(f.nome))
            .join(" \u00B7 ")}
        />
      </span>
      <span className="al-colonna al-colonna--a-sinistra al-spazio-2 al-riducibile">
        <PillolaDelCielo c={c} fondo={scelta ? "carta" : "carta2"} dimensione="minima" />
        <span className="al-testo al-testo--nota al-testo--tenue al-testo--di-fila">{c.corto}</span>
        {r && <Ripresa tipo={r.tipo} testo={r.testo} />}
      </span>
      <span className="al-riga al-spazio-2 al-testo al-testo--nota al-testo--tenue">
        {l && <Luna percento={l.pct} lato={l.lato} misura={24} />}
        {l ? `${numero(l.pct)}%` : ""}
      </span>
    </RigaElenco>
  )
}

// column headers of the nights comparison list
const COLONNE: Chiave[] = [
  "ui.word.day",
  "nights.list.where",
  "ui.word.integration",
  "ui.word.filters",
  "ui.word.sky",
  "ui.word.moon",
]

/** *A confronto*: le notti per mese, 20 alla volta. */
export function AConfronto({
  notti,
  mesi,
  colonne,
  sotto,
  conta,
  scelta,
  onScegli,
  altre,
}: {
  notti: Notte[]
  mesi: Elenco["months"]
  colonne: number
  /** The line beside the title: only with criteria on. */
  sotto: string | null
  conta: string
  scelta: number | undefined
  onScegli: (id: number) => void
  altre: Altre
}) {
  const perMese = new Map<string, Notte[]>()
  for (const n of notti) {
    const m = meseIso(n.night_date)
    perMese.set(m, [...(perMese.get(m) ?? []), n])
  }
  return (
    <Carta
      formato="desktop"
      etichetta={t("nights.list")}
      colonne={colonne}
      ritardo={180}
      padding="var(--s-6) var(--s-6) var(--s-6)"
      gap="var(--s-5)"
    >
      <div className="al-notti__riga-15">
        <span className="al-testo al-testo--titolo al-testo--forte">{t("nights.list")}</span>
        {sotto && <span className="al-testo al-testo--piccolo al-testo--tenue">{sotto}</span>}
      </div>
      <div
        className="al-notti__griglia-5 al-testo al-testo--nota al-testo--tenue"
        aria-hidden="true"
      >
        {COLONNE.map((k) => (
          <span key={k}>{k === "ui.word.sky" ? testaDelCielo(notti) : t(k)}</span>
        ))}
      </div>
      {[...perMese].map(([mese, righe]) => {
        const somma = mesi.find((m) => m.month === mese)
        return (
          <div key={mese} className="al-colonna al-spazio-1">
            <span className="al-notti__riga-16 al-separato al-testo al-testo--piccolo al-testo--tenue">
              <b className="al-testo al-testo--forte al-testo--pieno">
                {maiuscola(meseEAnno(mese))}
              </b>
              <span>
                {somma ? sommaDelMese(somma.nights, somma.integration_s, somma.untimed) : ""}
              </span>
            </span>
            {righe.map((n) => (
              <Riga key={n.id} notte={n} scelta={n.id === scelta} onScegli={() => onScegli(n.id)} />
            ))}
          </div>
        )
      })}
      {notti.length === 0 && (
        <span className="al-notti__colonna-9 al-separato al-separato--riga">
          <b className="al-pannello__titolo">{t("nights.list.empty")}</b>
        </span>
      )}
      <Piede conta={conta} altre={altre} />
    </Carta>
  )
}

/** What *A confronto* asks to load more: words, state and the gesture. */
type Altre = {
  testo: string
  spento: boolean
  occupato: boolean
  errore: boolean
  onAltre: () => void
} | null

// the foot of the comparison: load more, how many shown, and a load that failed
function Piede({ conta, altre }: { conta: string; altre: Altre }) {
  return (
    <>
      <div className="al-notti__riga-18 al-separato">
        {altre && (
          <a
            href="#"
            onClick={gesto(altre.spento ? undefined : altre.onAltre)}
            aria-disabled={altre.spento ? "true" : "false"}
            aria-busy={altre.occupato ? "true" : "false"}
            className="al-bottone al-bottone--tenue al-notti__testo-15"
          >
            {altre.testo}
          </a>
        )}
        <span className="al-notti__testo-16 al-testo al-testo--piccolo al-testo--tenue">
          {conta}
        </span>
      </div>
      {altre?.errore && (
        <span className="al-riga al-spazio-3 al-testo al-testo--testo" role="alert">
          <Pillola forma="segno" esito={2} segno="!" fondo="carta2" />
          <span>{t("nights.more.failed")}</span>
        </span>
      )}
    </>
  )
}

/** Frames outside every night for one reason (to review, no site, no date): count and link. */
export interface VoceFuori {
  chiave: "review" | "site" | "date"
  n: number
  a: string
}

/** Label and explanation of each kind of frames outside any night. */
export const FUORI: Record<VoceFuori["chiave"], { l: Chiave; sub: Chiave }> = {
  review: { l: "nav.review", sub: "nights.out.review.why" },
  site: { l: "nights.out.site", sub: "nights.out.site.why" },
  date: { l: "nights.out.date", sub: "nights.out.date.why" },
}

/** The archive's totals in a line: objects, frames, hours and frames without time. */
export function partiDellArchivio(tot: NonNullable<Elenco["totals"]>): string {
  return [
    t("unit.objects", { n: numero(tot.objects) }),
    t("unit.frames", { n: numero(tot.frames) }),
    // ore e minuti come ovunque, non le ore tonde della tavola (Marco, #141)
    ...(nessunaDurata(tot.integration_s, tot.untimed) ? [] : [oreEMinuti(tot.integration_s)]),
    ...(tot.untimed
      ? [t("unit.untimed.frames", { frame: t("unit.frames", { n: numero(tot.untimed) }) })]
      : []),
  ].join(" \u00B7 ")
}

/** What a voice outside every night says to who listens: count, what and why. */
export function voceDetta(f: VoceFuori): string {
  const testi = FUORI[f.chiave]
  return t("nights.out.label", {
    n: numero(f.n),
    voce: minuscola(t(testi.l)),
    perche: t(testi.sub),
  })
}

/** What the whole archive's card reads: the totals, the frames left out. */
export interface ArchivioDelleNotti {
  tot: NonNullable<Elenco["totals"]>
  fuori: VoceFuori[]
}

/** *Tutto l'archivio*: i totali e le voci fuori da ogni notte. */
export function TuttoLArchivio({ tot, fuori }: ArchivioDelleNotti) {
  const parti = partiDellArchivio(tot)
  return (
    <Carta
      formato="desktop"
      etichetta={maiuscola(t("nights.archive.small"))}
      colonne={12}
      ritardo={240}
      padding="var(--s-6) var(--s-7)"
      gap="var(--s-6)"
      allinea="center"
      griglia="auto auto minmax(0,1fr)"
    >
      <span className="al-colonna al-spazio-2">
        <span className="al-testo al-testo--piccolo al-testo--tenue">
          {t("nights.archive.small")}
        </span>
        <span className="al-riga al-riga--base al-spazio-3">
          <span className="al-testo al-testo--numero-enorme">{numero(tot.nights)}</span>
          <span className="al-testo al-testo--medio">{minuscola(t("nav.nights"))}</span>
        </span>
      </span>
      <span className="al-notti__blocco-8 al-testo al-testo--testo">{parti}</span>
      {fuori.length > 0 && (
        <div className="al-notti__colonna-11 al-separato">
          <span className="al-testo al-testo--piccolo al-testo--tenue">{t("nights.out")}</span>
          <div className="al-comune__griglia-4">
            {fuori.map((f) => {
              const testi = FUORI[f.chiave]
              return (
                <Link
                  key={f.chiave}
                  className="al-notti__riga-20 al-interno al-riga al-spazio-3"
                  to={f.a}
                  aria-label={voceDetta(f)}
                >
                  <span className="al-colonna al-spazio-1 al-flessibile al-riducibile">
                    <span className="al-testo al-testo--testo">{minuscola(t(testi.l))}</span>
                    <span className="al-testo al-testo--piccolo al-testo--tenue">
                      {t(testi.sub)}
                    </span>
                  </span>
                  <b className="al-testo al-testo--medio al-testo--forte">{numero(f.n)}</b>
                  <Icona nome="su-destra" classe="al-fisso" />
                </Link>
              )
            })}
          </div>
        </div>
      )}
    </Carta>
  )
}
