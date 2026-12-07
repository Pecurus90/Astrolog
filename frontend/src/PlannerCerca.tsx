import { type CSSProperties, type KeyboardEvent, useEffect, useState } from "react"

import { useAggiungi, useCercaNome, useCercaOnline } from "./api/planner"
import type { QualeLista } from "./CieloLista"
import { type Chiave, cielo, numero, t } from "./i18n"
import { tipoECostellazione } from "./PlannerDati"
import { tipoDi } from "./RigaDellArchivio"

// [D tavola v84 Planner:749] seven results on the desktop, six on the phone
const RISULTATI = { desktop: 7, telefono: 6 }
// [T] typing pause before Sesame is asked: one question per word, not per letter
const PAUSA_ONLINE_MS = 600
const FONTI: Record<string, string> = { simbad: "SIMBAD", ned: "NED", vizier: "VizieR" }

const CARTA: CSSProperties = {
  background: "var(--carta)",
  color: "var(--testo)",
  borderRadius: 20,
  boxShadow: "0 24px 60px rgba(0,0,0,.5)",
  animation: "alFadeUp .18s ease-out both",
}

function useDopo<T>(valore: T, ms: number): T {
  const [fermo, setFermo] = useState(valore)
  useEffect(() => {
    const id = setTimeout(() => setFermo(valore), ms)
    return () => clearTimeout(id)
  }, [valore, ms])
  return fermo
}

export type ScorciatoiaLista = { k: QualeLista; n: number | null; sel: boolean }

/**
 * The search over the sky (tavola v84 Planner 41-52, phone 301-312): names of the catalogue and
 * of the added objects, then Sesame online when the catalogue has none.
 */
export function PlannerCerca({
  q,
  onQ,
  aperta,
  onAperta,
  telefono,
  liste,
  onLista,
  criteriOn,
  criteriCambiati,
  onCriteri,
  onScegli,
  onChiudi,
}: {
  q: string
  onQ: (q: string) => void
  aperta: boolean
  onAperta: (a: boolean) => void
  telefono: boolean
  liste: ScorciatoiaLista[]
  onLista: (k: QualeLista) => void
  criteriOn: boolean
  criteriCambiati: boolean
  onCriteri?: () => void
  onScegli: (key: string) => void
  onChiudi?: () => void
}) {
  const [attiva, setAttiva] = useState(0)
  const nomi = useCercaNome(q, RISULTATI[telefono ? "telefono" : "desktop"])
  const voci = q.trim() ? (nomi.data?.rows ?? []) : []
  const fermo = useDopo(q, PAUSA_ONLINE_MS)
  const senza = q.trim() !== "" && nomi.isSuccess && !nomi.isPlaceholderData && voci.length === 0
  const online = useCercaOnline(fermo, senza && fermo === q)
  const aggiungi = useAggiungi()
  const qui = Math.min(attiva, Math.max(0, voci.length - 1))

  const vola = async () => {
    const r = online.data
    if (!r?.answer) return
    const key = r.key ?? (await aggiungi.mutateAsync(q.trim()))
    onScegli(key)
  }
  const tasti = (e: KeyboardEvent<HTMLInputElement>) => {
    const v = voci[qui]
    if (e.key === "Enter" && v) {
      e.preventDefault()
      onScegli(v.key)
    } else if (e.key === "ArrowDown") {
      e.preventDefault()
      setAttiva(Math.min(voci.length - 1, qui + 1))
    } else if (e.key === "ArrowUp") {
      e.preventDefault()
      setAttiva(Math.max(0, qui - 1))
    } else if (e.key === "Escape") {
      onQ("")
      onAperta(false)
    }
  }

  const risposta = online.data
  const mostraRisultati = (aperta || telefono) && q.trim() !== ""
  const scorciatoie = (aperta || telefono) && q.trim() === "" && !criteriOn

  return (
    <>
      <label
        style={{
          display: "flex",
          alignItems: "center",
          gap: 10,
          height: telefono ? 48 : 44,
          padding: telefono ? "0 4px 0 16px" : "0 6px 0 16px",
          borderRadius: 999,
          ...(telefono
            ? {
                background: "var(--carta)",
                color: "var(--testo)",
                boxShadow: "0 12px 30px rgba(0,0,0,.45)",
              }
            : {
                background: "var(--cielo-velo)",
                backdropFilter: "blur(8px)",
                WebkitBackdropFilter: "blur(8px)",
                boxShadow: "inset 0 0 0 1px rgba(255,255,255,.1)",
              }),
        }}
      >
        <svg
          width="16"
          height="16"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          aria-hidden="true"
        >
          <circle cx="11" cy="11" r="7" />
          <path d="M20 20l-3.5-3.5" />
        </svg>
        <input
          value={q}
          onChange={(e) => {
            onQ(e.target.value)
            setAttiva(0)
            onAperta(true)
          }}
          onKeyDown={tasti}
          onFocus={() => onAperta(true)}
          onBlur={() => setTimeout(() => onAperta(false), 160)}
          placeholder={t(
            telefono ? "planner.search.placeholder.phone" : "planner.search.placeholder",
          )}
          aria-label={t("planner.search")}
          aria-autocomplete="list"
          autoFocus={telefono}
          style={{
            flex: 1,
            minWidth: 0,
            background: "transparent",
            border: 0,
            outline: 0,
            color: telefono ? "inherit" : "var(--cielo-testo)",
            fontSize: telefono ? 16 : 15,
          }}
        />
        {q && !telefono && (
          <button
            type="button"
            className="al-bottone al-bottone--icona al-bottone--testo"
            onClick={() => onQ("")}
            aria-label={t("planner.search.clear")}
          >
            {"\u00d7"}
          </button>
        )}
        {telefono && onChiudi && (
          <button
            type="button"
            className="al-bottone al-bottone--icona al-bottone--tenue"
            onClick={onChiudi}
            aria-label={t("planner.search.close")}
          >
            {"\u00d7"}
          </button>
        )}
        {onCriteri && (
          <button
            type="button"
            className="al-bottone al-bottone--scelta"
            onClick={onCriteri}
            aria-expanded={criteriOn}
            title={t("planner.criteria.button.title")}
            style={{
              flex: "none",
              display: "flex",
              alignItems: "center",
              gap: 6,
              fontWeight: 600,
              background:
                criteriOn || criteriCambiati ? "var(--cielo-accento)" : "rgba(255,255,255,.1)",
              color:
                criteriOn || criteriCambiati ? "var(--cielo-accento-testo)" : "var(--cielo-testo)",
            }}
          >
            <svg
              width="15"
              height="15"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              aria-hidden="true"
            >
              <path d="M4 7h10M18 7h2M4 17h4M12 17h8" />
              <circle cx="16" cy="7" r="2" />
              <circle cx="10" cy="17" r="2" />
            </svg>
            {t("planner.criteria.button")}
          </button>
        )}
      </label>
      {mostraRisultati && voci.length > 0 && (
        <div
          role="listbox"
          aria-label={t("planner.search.results")}
          style={{
            ...CARTA,
            padding: 6,
            display: "flex",
            flexDirection: "column",
            gap: 2,
            maxHeight: telefono ? "56vh" : undefined,
            overflow: "auto",
          }}
        >
          {voci.map((r, i) => (
            <button
              key={r.key}
              type="button"
              className="al-bottone al-bottone--riga"
              role="option"
              aria-selected={i === qui}
              onMouseDown={(e) => {
                e.preventDefault()
                onScegli(r.key)
              }}
              style={{
                display: "grid",
                gridTemplateColumns: "minmax(0,1fr)",
                gap: "2px 12px",
                alignItems: "baseline",
                background: i === qui ? "var(--carta-2)" : "transparent",
              }}
            >
              <span
                style={{
                  minWidth: 0,
                  overflow: "hidden",
                  textOverflow: "ellipsis",
                  whiteSpace: "nowrap",
                }}
              >
                <b style={{ fontWeight: 600 }}>{r.name}</b>
                {r.common_name && <span style={{ color: "var(--tenue)" }}> {r.common_name}</span>}
              </span>
              <span style={{ fontSize: 12, color: "var(--tenue)" }}>{tipoECostellazione(r)}</span>
            </button>
          ))}
        </div>
      )}
      {mostraRisultati && senza && fermo === q && (
        <div
          style={{
            ...CARTA,
            display: "flex",
            flexDirection: "column",
            gap: 6,
            padding: "12px 14px",
            borderRadius: 16,
          }}
        >
          {online.isPending ? (
            <span style={{ fontSize: 13, color: "var(--tenue)", textWrap: "pretty" }}>
              {t("planner.search.none")}
            </span>
          ) : risposta?.status === "found" && risposta.answer ? (
            <>
              <span style={{ fontSize: 12, color: "var(--tenue)", textWrap: "pretty" }}>
                {t("planner.search.online")}
              </span>
              <span style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                <b style={{ fontWeight: 600 }}>{risposta.answer.name ?? q.trim()}</b>
                {risposta.answer.source && (
                  <span className="al-pillola al-pillola--neutra al-pillola--piccola">
                    {t("planner.search.online.source", {
                      fonte: FONTI[risposta.answer.source] ?? risposta.answer.source,
                    })}
                  </span>
                )}
              </span>
              <span style={{ fontSize: 12, color: "var(--tenue)" }}>
                {[
                  tipoDi(risposta.answer) ? t(tipoDi(risposta.answer) as Chiave) : "",
                  risposta.answer.ra_deg !== null && risposta.answer.dec_deg !== null
                    ? cielo(risposta.answer.ra_deg, risposta.answer.dec_deg)
                    : "",
                ]
                  .filter(Boolean)
                  .join(" \u00b7 ")}
              </span>
              <button
                type="button"
                className="al-bottone al-bottone--pieno al-bottone--piccolo"
                onMouseDown={(e) => {
                  e.preventDefault()
                  void vola()
                }}
                disabled={aggiungi.isPending}
                style={{ alignSelf: "flex-start" }}
              >
                {t("planner.fly")}
              </button>
            </>
          ) : (
            <span style={{ fontSize: 12, color: "var(--tenue)", textWrap: "pretty" }}>
              {t(
                risposta?.status === "not_found"
                  ? "planner.search.online.none"
                  : "planner.search.online.offline",
              )}
            </span>
          )}
        </div>
      )}
      {scorciatoie && (
        <div
          style={{
            ...CARTA,
            padding: "12px 14px",
            display: "flex",
            flexDirection: "column",
            gap: 8,
          }}
        >
          <span style={{ fontSize: 12, color: "var(--tenue)" }}>{t("planner.search.lists")}</span>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
            {liste.map((x) => (
              <button
                key={x.k}
                type="button"
                className="al-bottone al-bottone--scelta"
                onMouseDown={(e) => {
                  e.preventDefault()
                  onLista(x.k)
                }}
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: 6,
                  fontWeight: 600,
                  background: x.sel ? "var(--scelta)" : "var(--carta-2)",
                  color: x.sel ? "var(--scelta-testo)" : "var(--testo)",
                }}
              >
                {t(`planner.list.${x.k}`)}
                <span style={{ fontWeight: 400 }}>{x.n === null ? "" : numero(x.n)}</span>
              </button>
            ))}
          </div>
        </div>
      )}
    </>
  )
}
