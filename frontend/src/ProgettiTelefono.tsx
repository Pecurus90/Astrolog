import { type ReactNode, useState } from "react"
import { useNavigate } from "react-router"

import { Avviso } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { gesto } from "./componenti/gesto"
import { Pagina as Cornice } from "./componenti/Pagina"
import { type CartaScheletro, Scheletro } from "./componenti/Scheletro"
import { CartaPrimaLettura } from "./CartaPrimaLettura"
import { usePaginaDeiProgetti } from "./ProgettiAzioni"
import { ApriIlPlanner, ErroreDeiProgetti } from "./ProgettiPezzi"
import { ProgettiSchedaTelefono } from "./ProgettiSchedaTelefono"
import {
  GRUPPI,
  type Gruppo,
  NOME_GRUPPO,
  ORDINI,
  type Ordine,
  type Riga,
  VUOTO_GRUPPO,
  anelloDi,
  nomeDi,
  riempimento,
  sottoDi,
  sottotitoloDeiProgetti,
  statoDi,
} from "./ProgettiDati"
import { tintaDi } from "./MisureDati"
import { numero, oreOSenzaDurata, t } from "./i18n"

// [T] Progetti.dc.html `L` (302): the phone's measures
const GAP = "12px"
// Phone empty-card padding (v76)
const PAD_V = "28px 20px"
// loading skeleton of the Projects page on the phone: the list
const SCHELETRO: CartaScheletro[] = [
  {
    h: "420px",
    blocchi: [
      { riga: [{ h: "14px", w: "100px" }, t("state.loading")], tra: true },
      { h: "64px", r: "18px" },
      { h: "64px", r: "18px" },
      { flex: "1" },
    ],
  },
]

/**
 * **Progetti** on the phone (board v82, until step 48 redraws it): the list in tabs, the card of
 * the chosen one in its place with the arrow back.
 */
export function ProgettiTelefono() {
  const vai = useNavigate()
  const pg = usePaginaDeiProgetti(true)
  const { elenco, progetti, scelto } = pg
  const [linguetta, setLinguetta] = useState<Gruppo | null>(null)
  const gruppo: Gruppo = linguetta ?? scelto?.group ?? "running"
  const domanda = pg.domanda > 0 && (
    <CartaPrimaLettura dove="progetti" asked={pg.domanda} formato="telefono" />
  )

  let corpo: ReactNode = null
  if (elenco.isPending) {
    corpo = (
      <Scheletro
        formato="telefono"
        carte={SCHELETRO}
        testo={t("state.loading")}
        griglia="minmax(0,1fr)"
        gap={GAP}
      />
    )
  } else if (!elenco.data) {
    corpo = <ErroreDeiProgetti formato="telefono" onRiprova={() => void elenco.refetch()} />
  } else if (progetti.length === 0) {
    corpo = (
      <>
        {domanda}
        <Carta
          formato="telefono"
          padding={PAD_V}
          gap={14}
          allinea="flex-start"
          etichetta={t("projects.empty.label")}
        >
          <span className="al-prog__tondo-1" aria-hidden="true">
            {"◉" /* glifo-ok: segno della tavola */}
          </span>
          <span className="al-prog__testo-3">{t("projects.empty")}</span>
          <ApriIlPlanner />
        </Carta>
      </>
    )
  }

  const tutte = pg.righeDel(gruppo)
  const elencoDeiGruppi = (
    <Carta formato="telefono" padding="16px" gap={18} etichetta={t("projects.list")}>
      <div className="al-prog__colonna-2">
        <div className="al-prog__riga-2">
          <input
            value={pg.cerca}
            onChange={(e) => pg.setCerca(e.target.value)}
            placeholder={t("projects.search")}
            aria-label={t("projects.search")}
            type="search"
            className="al-campo al-campo--tondo al-prog__blocco-2"
          />
          <TendinaOrdine valore={pg.ordine} onCambia={pg.setOrdine} />
        </div>
        <div
          role="tablist"
          aria-label={t("projects.groups")}
          className="al-scelta al-scelta--segmentato al-scelta--sottili"
        >
          {GRUPPI.map((g) => (
            <a
              key={g}
              href="#"
              role="tab"
              aria-selected={g === gruppo ? "true" : "false"}
              onClick={gesto(() => setLinguetta(g))}
              className="al-scelta__voce"
            >
              {t(NOME_GRUPPO[g])}
              <span className="al-prog__testo-4">
                {numero(progetti.filter((p) => p.group === g).length)}
              </span>
            </a>
          ))}
        </div>
      </div>
      {domanda}
      {pg.senzaCasa && (
        <Avviso
          tipo="riga"
          formato="telefono"
          segno="!"
          titolo={t("state.noSite")}
          testo={t("projects.noSite.why")}
          azione={t("action.addSite")}
          onAzione={() => void vai("/impostazioni/siti")}
        />
      )}
      {pg.nessuno && (
        <span className="al-prog__blocco-5">{t("search.nothing", { q: pg.cerca.trim() })}</span>
      )}
      <div className="al-prog__colonna-3">
        {tutte.map((p) => (
          <RigaProgettoTelefono key={p.id} p={p} onScegli={() => pg.scegli(p.id)} />
        ))}
        {tutte.length === 0 && (
          <span className="al-prog__blocco-9">
            {pg.cerca.trim() ? t("projects.search.noneHere") : t(VUOTO_GRUPPO[gruppo])}
          </span>
        )}
      </div>
    </Carta>
  )

  return (
    <Cornice formato="telefono">
      <div className="al-prog__colonna-1" style={{ gap: GAP }}>
        {scelto === null && elenco.data && progetti.length > 0 && (
          <div className="al-prog__riga-1">
            <span className="al-prog__testo-2">{sottotitoloDeiProgetti(progetti)}</span>
          </div>
        )}
        {corpo}
        {corpo === null && (
          <div className="al-prog__centro-1" style={{ gridTemplateColumns: "minmax(0,1fr)" }}>
            {scelto === null ? (
              elencoDeiGruppi
            ) : (
              <ProgettiSchedaTelefono
                key={scelto.id}
                riga={scelto}
                tutti={progetti}
                onIndietro={() => pg.scegli(null)}
                senzaCasa={pg.senzaCasa}
              />
            )}
          </div>
        )}
      </div>
    </Cornice>
  )
}

// dropdown choosing the project list's order
function TendinaOrdine({ valore, onCambia }: { valore: Ordine; onCambia: (v: Ordine) => void }) {
  return (
    <select
      value={valore}
      onChange={(e) => onCambia(e.target.value as Ordine)}
      aria-label={t("projects.order")}
      className="al-tendina al-tendina--tondo"
      // [T] Progetti.dc.html:31, inline in the board
      style={{
        flex: "0 1 auto",
        maxWidth: "136px",
        minWidth: 0,
        textOverflow: "ellipsis",
        minHeight: "44px",
        boxSizing: "border-box",
        fontFamily: "var(--carattere)",
      }}
    >
      {ORDINI.map(([v, k]) => (
        <option key={v} value={v}>
          {t(k)}
        </option>
      ))}
    </select>
  )
}

// [T] Progetti.dc.html:42, inline in the board: a long name ends in dots
const CORTO = { whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" } as const

/** A list row on the phone (`riga`, 202-209): ring, name, rig, the filters' bar, state; hours. */
function RigaProgettoTelefono({ p, onScegli }: { p: Riga; onScegli: () => void }) {
  const tondo = p.done_pct === null || p.goal_reached
  return (
    <a className="al-prog__griglia-1" href="#" onClick={gesto(onScegli)}>
      <span className="al-prog__tondo-3" style={{ background: riempimento(p) }}>
        <span
          className="al-prog__tondo-4"
          style={{ background: "var(--carta)", fontSize: tondo ? "15px" : "11px" }}
        >
          {anelloDi(p)}
        </span>
      </span>
      <span className="al-prog__colonna-4" style={{ gap: "3px" }}>
        <b className="al-prog__testo-8" style={CORTO}>
          {nomeDi(p)}
        </b>
        <span className="al-prog__testo-9" style={CORTO}>
          {p.rig_title ?? ""}
        </span>
        {p.bar.length > 0 && p.done_s > 0 && (
          // pieces weigh their hours, the missing hours an empty piece: no sum here
          <span className="al-dash__riga-20" aria-hidden="true" style={{ margin: "3px 0 1px" }}>
            {p.bar.map((b) => (
              <span
                key={b.filter_key}
                style={{ flex: b.done_s, background: tintaDi(b.passband ?? undefined).fondo }}
              />
            ))}
            {(p.missing_s ?? 0) > 0 && (
              <span style={{ flex: p.missing_s ?? 0, background: "transparent" }} />
            )}
          </span>
        )}
        <span
          className="al-prog__blocco-7"
          style={{ color: p.group === "stalled" ? "var(--avviso)" : "var(--tenue)" }}
        >
          {statoDi(p)}
        </span>
      </span>
      <span className="al-prog__colonna-5">
        <b className="al-prog__testo-10">{oreOSenzaDurata(p.done_s, p.untimed)}</b>
        <span
          className="al-prog__testo-11"
          style={{ color: p.over_s > 0 ? "var(--testo)" : "var(--tenue)" }}
        >
          {sottoDi(p)}
        </span>
      </span>
    </a>
  )
}
