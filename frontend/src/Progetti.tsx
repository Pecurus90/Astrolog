import { type ReactNode, useState } from "react"
import { useNavigate, useSearchParams } from "react-router"

import { Avviso } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { useFormato } from "./componenti/formato"
import { gesto } from "./componenti/gesto"
import { Pagina as Cornice } from "./componenti/Pagina"
import { type CartaScheletro, Scheletro } from "./componenti/Scheletro"
import type { Formato } from "./componenti/Tema"
import { CartaPrimaLettura } from "./CartaPrimaLettura"
import { ProgettiScheda } from "./ProgettiScheda"
import {
  GRUPPI,
  type Gruppo,
  type Ordine,
  type Riga,
  anelloDi,
  nomeDi,
  ordina,
  riempimento,
  sottoDi,
  statoDi,
  trova,
} from "./ProgettiDati"
import { tintaDi } from "./MisureDati"
import { useProgetti } from "./api/progetti"
import { type Chiave, numero, oreOSenzaDurata, t } from "./i18n"

// [T] Progetti.dc.html `L` (302-303): the page measures per format
const MISURE: Record<Formato, { gap: string; colonne: string; padL: string; padV: string }> = {
  desktop: {
    gap: "16px",
    colonne: "minmax(0,5fr) minmax(0,7fr)",
    padL: "20px 16px",
    padV: "36px 32px",
  },
  telefono: { gap: "12px", colonne: "minmax(0,1fr)", padL: "16px", padV: "28px 20px" },
}
// [T] Progetti.dc.html `gruppi` (216): a closed group shows three rows
const RIGHE_CHIUSE = 3

// loading skeleton of the Projects page: list and detail on desktop, list on phone
const SCHELETRO: Record<Formato, CartaScheletro[]> = {
  desktop: [
    {
      col: "1",
      h: "520px",
      blocchi: [
        { h: "40px", r: "999px" },
        { h: "14px", w: "120px" },
        { h: "64px", r: "18px" },
        { h: "64px", r: "18px" },
        { h: "64px", r: "18px" },
        { flex: "1" },
      ],
    },
    {
      col: "2",
      h: "520px",
      blocchi: [
        { riga: [{ h: "30px", w: "220px" }, t("projects.loading")], tra: true },
        { h: "170px", w: "170px", r: "999px" },
        { flex: "1" },
      ],
    },
  ],
  telefono: [
    {
      h: "420px",
      blocchi: [
        { riga: [{ h: "14px", w: "100px" }, t("projects.loading")], tra: true },
        { h: "64px", r: "18px" },
        { h: "64px", r: "18px" },
        { flex: "1" },
      ],
    },
  ],
}

// title of each project group: running, waiting, stalled, finished
const NOME_GRUPPO: Record<Gruppo, Chiave> = {
  running: "projects.group.running",
  waiting: "projects.group.waiting",
  stalled: "projects.group.stalled",
  finished: "projects.group.finished",
}
// note under each project group's title
const NOTA_GRUPPO: Record<Gruppo, Chiave> = {
  running: "projects.group.running.note",
  waiting: "projects.group.waiting.note",
  stalled: "projects.group.stalled.note",
  finished: "projects.group.finished.note",
}
// text of a project group with no projects
const VUOTO_GRUPPO: Record<Gruppo, Chiave> = {
  running: "projects.group.running.empty",
  waiting: "projects.group.waiting.empty",
  stalled: "projects.group.stalled.empty",
  finished: "projects.group.finished.empty",
}

/**
 * **Progetti** (board v82): every project in its group, from the good months the backend wrote;
 * the card of the chosen one beside it on the desktop, in its place on the phone.
 *
 * - **Nothing is counted here**: percentages, bars, groups, nights and medians come ready.
 * - **The chosen project is in the address** (`?p=`): the Dashboard's rows open it.
 */
export function Progetti() {
  const formato = useFormato()
  const tel = formato === "telefono"
  const m = MISURE[formato]
  const vai = useNavigate()
  const [indirizzo, setIndirizzo] = useSearchParams()
  const elenco = useProgetti()
  const [cerca, setCerca] = useState("")
  const [ordine, setOrdine] = useState<Ordine>("data")
  const [linguetta, setLinguetta] = useState<Gruppo | null>(null)
  const [aperti, setAperti] = useState<Partial<Record<Gruppo, boolean>>>({})

  const progetti = elenco.data?.projects ?? []
  // [T] Progetti.dc.html 37: la domanda della prima scansione in cima all'elenco, una volta
  const offerte = elenco.data?.offers
  const domanda = offerte && offerte.asked > 0 && !offerte.later && (
    <CartaPrimaLettura dove="progetti" asked={offerte.asked} formato={formato} />
  )
  const chiesto = Number(indirizzo.get("p")) || null
  // the desktop opens on the first project; the phone on the list
  const scelto = progetti.find((p) => p.id === chiesto) ?? (tel ? null : (progetti[0] ?? null))
  const scegli = (id: number | null) => {
    setIndirizzo(id === null ? {} : { p: String(id) }, { replace: true })
    if (tel) window.scrollTo?.({ top: 0 })
  }
  const gruppo: Gruppo = linguetta ?? scelto?.group ?? "running"

  let corpo: ReactNode = null
  if (elenco.isPending) {
    corpo = (
      <Scheletro
        formato={formato}
        carte={SCHELETRO[formato]}
        testo={t("projects.loading")}
        griglia={m.colonne}
        gap={m.gap}
      />
    )
  } else if (!elenco.data) {
    corpo = (
      <Avviso
        tipo="pagina"
        formato={formato}
        segno="!"
        titolo={t("projects.failed")}
        testo={t("projects.failed.why")}
        azione={t("projects.retry")}
        onAzione={() => void elenco.refetch()}
      />
    )
  } else if (progetti.length === 0) {
    corpo = (
      <>
        {domanda}
        <Carta
          formato={formato}
          padding={m.padV}
          gap={14}
          allinea="flex-start"
          etichetta={t("projects.empty.label")}
        >
          <span className="al-prog__tondo-1" aria-hidden="true">
            {"◉" /* glifo-ok: segno della tavola */}
          </span>
          <span className="al-prog__testo-3">{t("projects.empty")}</span>
          <a
            href="/planner"
            onClick={gesto(() => void vai("/planner"))}
            className="al-bottone al-bottone--pieno al-bottone--blocco al-bottone--a-sinistra"
          >
            {t("projects.empty.how")}
          </a>
        </Carta>
      </>
    )
  }

  const corso = progetti.filter((p) => p.group === "running").length
  const sottotitolo =
    progetti.length === 1
      ? t("projects.sub.one", { corso: numero(corso) })
      : t("projects.sub", { n: numero(progetti.length), corso: numero(corso) })
  const nessuno = cerca.trim() && !progetti.some((p) => trova(p, cerca))

  const elencoDeiGruppi = (
    <Carta formato={formato} padding={m.padL} gap={18} etichetta={t("projects.list")}>
      <div className="al-prog__colonna-2">
        {tel ? (
          <>
            <div className="al-prog__riga-2">
              <CampoCerca valore={cerca} onCambia={setCerca} tel />
              <TendinaOrdine valore={ordine} onCambia={setOrdine} />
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
          </>
        ) : (
          <>
            <CampoCerca valore={cerca} onCambia={setCerca} tel={false} />
            <TendinaOrdine valore={ordine} onCambia={setOrdine} />
          </>
        )}
      </div>
      {domanda}
      {elenco.data?.home_site === null && (
        <Avviso
          tipo="riga"
          formato={formato}
          segno="!"
          titolo={t("projects.noSite")}
          testo={t("projects.noSite.why")}
          azione={t("projects.noSite.how")}
          onAzione={() => void vai("/impostazioni/siti")}
        />
      )}
      {nessuno && (
        <span className="al-prog__blocco-5">{t("projects.search.none", { q: cerca.trim() })}</span>
      )}
      {GRUPPI.filter((g) => !tel || g === gruppo).map((g) => {
        const tutte = ordina(
          progetti.filter((p) => p.group === g && trova(p, cerca)),
          ordine,
        )
        const sempre = g === "running" || tel || !!cerca.trim() || tutte.length <= RIGHE_CHIUSE
        const aperto = sempre || !!aperti[g]
        const viste = aperto
          ? tutte
          : [
              ...tutte.slice(0, RIGHE_CHIUSE),
              ...tutte.slice(RIGHE_CHIUSE).filter((p) => p.id === scelto?.id),
            ]
        return (
          <div key={g} className="al-prog__colonna-3">
            {!tel && (
              <span className="al-prog__riga-4">
                <b className="al-prog__testo-6">{
                  `${t(NOME_GRUPPO[g]).toUpperCase()} · ${numero(tutte.length)}` /* glifo-ok: segno della tavola */
                }</b>
                <span className="al-prog__testo-7">{t(NOTA_GRUPPO[g])}</span>
              </span>
            )}
            {viste.map((p) => (
              <RigaProgetto
                key={p.id}
                p={p}
                scelto={p.id === scelto?.id}
                tel={tel}
                onScegli={() => scegli(p.id)}
              />
            ))}
            {!sempre && (
              <a
                href="#"
                onClick={gesto(() => setAperti({ ...aperti, [g]: !aperto }))}
                aria-expanded={aperto ? "true" : "false"}
                className="al-bottone al-bottone--contorno al-bottone--piccolo al-bottone--blocco al-bottone--a-sinistra al-prog__blocco-8"
              >
                {aperto ? t("projects.less") : t("projects.more", { n: numero(tutte.length) })}
              </a>
            )}
            {tutte.length === 0 && (
              <span className="al-prog__blocco-9">
                {cerca.trim() ? t("projects.search.noneHere") : t(VUOTO_GRUPPO[g])}
              </span>
            )}
          </div>
        )
      })}
    </Carta>
  )

  return (
    <Cornice formato={formato}>
      <div className="al-prog__colonna-1" style={{ gap: m.gap }}>
        {(!tel || scelto === null) && elenco.data && progetti.length > 0 && (
          <div className="al-prog__riga-1">
            <span className="al-prog__testo-2">{sottotitolo}</span>
          </div>
        )}
        {corpo}
        {corpo === null && (
          <div className="al-prog__centro-1" style={{ gridTemplateColumns: m.colonne }}>
            {(!tel || scelto === null) && elencoDeiGruppi}
            {scelto !== null && (
              <ProgettiScheda
                key={scelto.id}
                riga={scelto}
                tutti={progetti}
                formato={formato}
                onIndietro={() => scegli(null)}
                onVia={() => scegli(null)}
                senzaCasa={elenco.data?.home_site === null}
              />
            )}
          </div>
        )}
      </div>
    </Cornice>
  )
}

// search field that filters the project list
function CampoCerca({
  valore,
  onCambia,
  tel,
}: {
  valore: string
  onCambia: (v: string) => void
  tel: boolean
}) {
  return (
    <input
      value={valore}
      onChange={(e) => onCambia(e.target.value)}
      placeholder={t("projects.search")}
      aria-label={t("projects.search")}
      type="search"
      className={
        tel
          ? "al-campo al-campo--tondo al-prog__blocco-2"
          : "al-campo al-campo--tondo al-campo--piccolo al-prog__testo-5"
      }
    />
  )
}

// project list orders: by date, by what is missing, by name
const ORDINI: [Ordine, Chiave][] = [
  ["data", "projects.order.date"],
  ["manca", "projects.order.missing"],
  ["nome", "projects.order.name"],
]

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

/** A list row (`riga`, 202-209): ring, name, rig, the filters' bar, state; hours on the right. */
function RigaProgetto({
  p,
  scelto,
  tel,
  onScegli,
}: {
  p: Riga
  scelto: boolean
  tel: boolean
  onScegli: () => void
}) {
  const tondo = p.done_pct === null || p.goal_reached
  return (
    <a
      className="al-prog__griglia-1"
      href="#"
      onClick={gesto(onScegli)}
      aria-current={scelto ? "true" : undefined}
      style={{
        background: scelto ? "var(--carta-2)" : "transparent",
        boxShadow: `inset 0 0 0 1.5px ${scelto && !tel ? "var(--accento)" : "transparent"}`,
      }}
    >
      <span className="al-prog__tondo-3" style={{ background: riempimento(p) }}>
        <span
          className="al-prog__tondo-4"
          style={{
            background: scelto ? "var(--carta-2)" : "var(--carta)",
            fontSize: tondo ? "15px" : "11px",
          }}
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
