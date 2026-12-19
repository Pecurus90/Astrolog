/**
 * Le Notti sul telefono (tavola v76): la tavola v139 non ha un telefono per le Notti, quindi qui
 * resta il disegno di prima sul foglio vecchio, finche' il telefono non si rifa' (passo 48).
 */
import { Link } from "react-router"
import type { ReactNode } from "react"

import { BarraFiltri } from "./componenti/BarraFiltri"
import { Carta } from "./componenti/Carta"
import { TINTA } from "./componenti/esito"
import { gesto } from "./componenti/gesto"
import { Luna } from "./componenti/Luna"
import { Pillola } from "./componenti/Pillola"
import { Ripresa } from "./componenti/Ripresa"
import { maiuscola, meseEAnno, numero, oreOSenzaDurata, t } from "./i18n"
import { FUORI, partiDellArchivio, voceDetta, type VoceFuori } from "./NottiCarte"
import {
  type Elenco,
  type Notte,
  cielo,
  filtri,
  fonteDelSito,
  giornoBreve,
  luna,
  numeri,
  oggetti,
  ripresa,
  segnoDi,
  titoloDi,
} from "./NottiDati"

// SVG path of the map pin beside the site name
const PIN =
  "M12 21s7-6.3 7-11.5A7 7 0 0 0 5 9.5C5 14.7 12 21 12 21zM12 7.5a2 2 0 1 0 0 4 2 2 0 0 0 0-4z"

// a night's site with a pin and how it was known: from frames, home site or an answer
function Sito({ notte }: { notte: Notte }) {
  const fonte = fonteDelSito(notte)
  return (
    // v79: source out of the pill, below it, wraps instead of cutting
    <span className="al-notti__sito">
      <span className="al-notti__riga-27" title={`${notte.site} \u00B7 ${fonte}`}>
        <svg
          width={13}
          height={13}
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <path d={PIN} />
        </svg>
        <span className="al-notti__sito-nome">{notte.site}</span>
      </span>
      <span className="al-notti__sito-fonte">{fonte}</span>
    </span>
  )
}

// one tick per dark hour, filled ones for exposure hours, in the outcome's ink
function Tacche({ tutte, piene, esito }: { tutte: number; piene: number; esito: number }) {
  return (
    <span className="al-notti__riga-31" aria-hidden="true">
      {Array.from({ length: tutte }, (_, i) => (
        <span
          key={i}
          className="al-notti__pillola-1"
          style={{
            background: i < piene ? TINTA[esito as 0 | 1 | 2]?.testo : "var(--barretta-spenta)",
          }}
        />
      ))}
    </span>
  )
}

/** La notte protagonista sul telefono: titolo, sito, frecce, ore, cielo, Luna, oggetti e filtri. */
export function ProtagonistaTelefono({
  notte,
  sola,
  onPrima,
  onDopo,
  onApri,
}: {
  notte: Notte
  sola: boolean
  onPrima?: (() => void) | undefined
  onDopo?: (() => void) | undefined
  onApri: () => void
}) {
  const c = cielo(notte)
  const r = ripresa(notte)
  const l = luna(notte)
  const o = oggetti(notte)
  const num = numeri(notte)
  const freccia = (
    f: (() => void) | undefined,
    chiave: "nights.prev" | "nights.next",
    s: string,
  ) => (
    <a
      className="al-notti__tondo-1"
      href="#"
      onClick={gesto(f)}
      aria-label={t(chiave)}
      aria-disabled={f ? undefined : "true"}
      style={{ opacity: f ? 1 : 0.35 }}
    >
      {s}
    </a>
  )
  return (
    <Carta
      formato="telefono"
      etichetta={t("nights.night")}
      tono="protagonista"
      ritardo={60}
      padding="20px 16px"
      gap={16}
    >
      <div className="al-notti__riga-26">
        <span className="al-notti__colonna-7">
          <b className="al-notti__testo-24">{titoloDi(notte)}</b>
          <Sito notte={notte} />
        </span>
        {!sola && (
          <span className="al-notti__riga-28">
            {freccia(onPrima, "nights.prev", "\u2039")}
            {freccia(onDopo, "nights.next", "\u203A")}
          </span>
        )}
        <a
          className="al-notti__tondo-1"
          href="#"
          onClick={gesto(onApri)}
          aria-haspopup="dialog"
          aria-label={t("window.night")}
          title={t("window.night")}
        >
          {"\u2197"}
        </a>
      </div>
      <div className="al-notti__riga-29">
        <span className="al-notti__testo-25" data-an="big">
          {num.grande}
        </span>
        <span className="al-notti__colonna-15">
          <span className="al-notti__testo-26">{num.parola}</span>
          <span className="al-notti__testo-11">{num.sotto}</span>
        </span>
      </div>
      <div className="al-notti__colonna-16">
        <span className="al-notti__riga-30">
          <span className="al-notti__testo-11">{t("nights.sky")}</span>
          <Pillola
            esito={c.esito === -1 ? "mancante" : c.esito}
            testo={c.pillola}
            segno={segnoDi(c.esito)}
            fondo="carta"
            dimensione="piccola"
          />
        </span>
        <b className="al-notti__testo-23">{c.titolo}</b>
        <span className="al-notti__testo-27">{c.sotto}</span>
        {r && <Ripresa tipo={r.tipo} testo={r.testo} />}
        {c.tacche && (
          <>
            <Tacche tutte={c.tacche.tutte} piene={c.tacche.piene} esito={c.esito} />
            <span className="al-notti__testo-11">{t("nights.ticks")}</span>
          </>
        )}
        {c.modificaSito && (
          <Link
            to="/impostazioni/siti"
            className="al-bottone al-bottone--pieno al-bottone--blocco al-notti__testo-28"
          >
            {t("action.editSite")}
          </Link>
        )}
        {l && (
          <span className="al-notti__riga-32">
            <Luna percento={l.pct} lato={l.lato} misura={34} titolo={l.titolo} testo={l.testo} />
          </span>
        )}
      </div>
      <div className="al-notti__colonna-17">
        <span className="al-notti__testo-11">{t("nights.objects")}</span>
        {o.primi.map((x) => (
          <span key={x.nome} className="al-notti__griglia-8">
            <b className="al-notti__blocco-11">{x.nome}</b>
            <span className="al-notti__riga-11">
              <span
                className="al-notti__pillola-2"
                data-an="barra"
                style={{ width: x.larghezza }}
              />
            </span>
            <span className="al-notti__testo-29">{x.ore}</span>
          </span>
        ))}
        {o.altri && <span className="al-notti__testo-11">{o.altri}</span>}
      </div>
      <div className="al-notti__colonna-18">
        <span className="al-notti__testo-11">{t("nights.filters")}</span>
        <BarraFiltri filtri={filtri(notte)} anima righe />
      </div>
    </Carta>
  )
}

/** *Tutto l'archivio* sul telefono: i totali e le voci fuori da ogni notte. */
export function TuttoLArchivioTelefono({
  tot,
  fuori,
}: {
  tot: NonNullable<Elenco["totals"]>
  fuori: VoceFuori[]
}) {
  const parti = partiDellArchivio(tot)
  return (
    <Carta formato="telefono" etichetta={t("nights.archive")} ritardo={180} padding="20px" gap={10}>
      <span className="al-notti__testo-11">{t("nights.archive.small")}</span>
      <span className="al-notti__riga-33">
        <span className="al-notti__testo-30">{numero(tot.nights)}</span>
        <span className="al-notti__testo-26">{t("nights.archive.nights")}</span>
      </span>
      <span className="al-notti__testo-18">{parti}</span>
      {fuori.length > 0 && (
        <>
          <span className="al-notti__testo-31">{t("nights.out")}</span>
          {fuori.map((f) => {
            const testi = FUORI[f.chiave]
            const dentro = (
              <>
                <span className="al-notti__fuori-voce">
                  <span className="al-notti__testo-18">{t(testi.l)}</span>
                  <span className="al-notti__testo-2">{t(testi.sub)}</span>
                </span>
                <b className="al-notti__testo-19">{numero(f.n)}</b>
                <span className="al-notti__tondo-1" aria-hidden="true">
                  {"\u2197"}
                </span>
              </>
            )
            return (
              <Link
                key={f.chiave}
                className="al-notti__riga-34"
                to={f.a}
                aria-label={voceDetta(f)}
                style={{ display: "flex", alignItems: "center", gap: 10 }}
              >
                {dentro}
              </Link>
            )
          })}
        </>
      )}
    </Carta>
  )
}

/** La testa delle Notti sul telefono: mese e criteri che si aprono, la pista delle notti, lo stato. */
export function TestaTelefono({
  meseVisto,
  calAperto,
  onCalendario,
  criteriAperti,
  bottoneCriteri,
  pista,
  scelto,
  onScegli,
  totale,
  attivi,
  stato,
  righeAperte,
  onRighe,
  righe,
  corpoFiltri,
  cal,
}: {
  meseVisto: string | undefined
  calAperto: boolean
  onCalendario: () => void
  criteriAperti: boolean
  bottoneCriteri: ReactNode
  pista: Notte[]
  scelto: number | undefined
  onScegli: (id: number) => void
  totale: number
  attivi: number
  stato: { s: string; t: string }[]
  righeAperte: boolean
  onRighe: () => void
  righe: ReactNode
  corpoFiltri: ReactNode
  cal: ReactNode
}) {
  return (
    <div className="al-notti__colonna-12">
      <div className="al-notti__riga-22">
        <BottoneDelMese meseVisto={meseVisto} aperto={calAperto} onCalendario={onCalendario} />
        {bottoneCriteri}
      </div>
      <div
        role="tablist"
        aria-label={t("nights.strip")}
        className="al-scelta al-scelta--segmentato al-scelta--sottili"
      >
        {pista.map((n) => (
          <a
            key={n.id}
            href="#"
            role="tab"
            aria-selected={n.id === scelto ? "true" : "false"}
            aria-label={`${titoloDi(n)}, ${oreOSenzaDurata(n.integration_s, n.untimed)}, ${n.site}`}
            onClick={gesto(() => onScegli(n.id))}
            className="al-scelta__voce"
          >
            {giornoBreve(n)}
            <span className="al-notti__testo-21">
              {oreOSenzaDurata(n.integration_s, n.untimed)}
            </span>
          </a>
        ))}
      </div>
      <span className="al-notti__riga-24">
        <span>
          {attivi ? t("nights.list.chosen", { n: numero(totale) }) : t("nights.list.recent")}
        </span>
        {stato.length > 0 && <StatoTelefono stato={stato} aperte={righeAperte} onRighe={onRighe} />}
      </span>
      {righeAperte && righe}
      {(calAperto || criteriAperti || totale === 0) && (
        <Carta
          formato="telefono"
          etichetta={t("nights.month.criteria")}
          ritardo={0}
          padding="16px 0 18px"
          gap={12}
        >
          {criteriAperti && <div className="al-notti__colonna-14">{corpoFiltri}</div>}
          {totale === 0 && <NessunaTelefono />}
          {calAperto && <div className="al-notti__colonna-14">{cal}</div>}
        </Carta>
      )}
    </div>
  )
}

// the phone's status button: the one row, or how many, with the worst sign
function StatoTelefono({
  stato,
  aperte,
  onRighe,
}: {
  stato: { s: string; t: string }[]
  aperte: boolean
  onRighe: () => void
}) {
  const brutto = stato.some((r) => r.s === "!")
  return (
    <a
      className="al-notti__riga-25"
      href="#"
      role="button"
      aria-expanded={aperte ? "true" : "false"}
      onClick={gesto(onRighe)}
    >
      <b
        className="al-notti__testo-22"
        aria-hidden="true"
        style={{ color: brutto ? "var(--avviso)" : "var(--testo)" }}
      >
        {brutto ? "!" : "?"}
      </b>
      {stato.length === 1 ? stato[0]?.t : t("nights.status.many", { n: stato.length })}
      <span className="al-notti__testo-8" aria-hidden="true">
        {aperte ? "\u25B4" : "\u25BE"}
      </span>
    </a>
  )
}

// the phone's line when the criteria leave no night
function NessunaTelefono() {
  return (
    <span className="al-notti__colonna-13">
      <b className="al-notti__testo-23">{t("nights.list.empty")}</b>
      <span className="al-notti__testo-2">{t("nights.list.empty.phone")}</span>
    </span>
  )
}

// the phone's month button: the month seen, open or closed
function BottoneDelMese({
  meseVisto,
  aperto,
  onCalendario,
}: {
  meseVisto: string | undefined
  aperto: boolean
  onCalendario: () => void
}) {
  const mese = meseVisto === undefined ? undefined : maiuscola(meseEAnno(meseVisto))
  return (
    <a
      className="al-notti__riga-23"
      href="#"
      onClick={gesto(onCalendario)}
      aria-expanded={aperto ? "true" : "false"}
      aria-label={t("nights.month.phone.label")}
      style={{
        background: aperto ? "var(--accento)" : "var(--carta-2)",
        color: aperto ? "var(--scelta-testo)" : "var(--testo)",
      }}
    >
      <span className="al-notti__blocco-10">
        {mese === undefined
          ? t("nights.month.phone.label")
          : aperto
            ? mese
            : t("nights.month.phone", { mese })}
      </span>
      <span className="al-notti__testo-20" aria-hidden="true">
        {aperto ? "\u25B4" : "\u25BE"}
      </span>
    </a>
  )
}
