import { useEffect, useRef, useState } from "react"
import { Link, useNavigate } from "react-router"

import type { PlannerCreate } from "./api/planner"
import {
  type Esito,
  type Salvataggio,
  useAnnullaSalvataggio,
  useSalvaProgetto,
} from "./api/salvataggio"
import { Finestra } from "./componenti/Finestra"
import { oreEMinuti, t } from "./i18n"
import type { Stagione } from "./PlannerInquadraColonna"

// [T] tavola v84 971: the toast stays four and a half seconds
const TOAST_MS = 4500

type Salvato = Extract<Esito, { ok: true }>

/** What a save writes, the same for POST and PATCH: Crea's answer after the save keeps it. */
function firmaDi(s: Salvataggio | null): string {
  if (!s) return ""
  const c = "nuovo" in s ? s.nuovo : s.cambi
  // rows as a set: Crea may read them back in another order
  const righe = (r: readonly unknown[] | null | undefined) =>
    (r ?? []).map((x) => JSON.stringify(x)).sort()
  return JSON.stringify([
    c.name ?? null,
    c.framing ?? null,
    righe(c.goals),
    righe(c.stars),
    c.priority,
  ])
}

/** Where it goes: a setup for a new project, an id for one that is there. */
function doveDi(s: Salvataggio | null): string {
  return !s ? "" : "nuovo" in s ? `rig:${s.nuovo.rig_id}` : `id:${s.id}`
}

/**
 * The foot of the plan (tavola v84 243-246, 966-993, 263-265): the note on the setup's project,
 * the running project's bar, the summary, Salva, its toast with Annulla, "Prima di salvare".
 */
export function CartaDelSalva({
  proposta,
  avviso,
  inCorso,
  riassunto,
  stagione,
  mese,
  salvataggio,
  cambi,
}: {
  proposta: PlannerCreate | undefined
  avviso: string | null
  /** The running project of this setup: its bar and words, the link to Progetti. */
  inCorso: { pct: number; l: string; id: number } | null
  riassunto: string
  stagione: Stagione
  /** The month the season comes back, written. */
  mese: string
  /** What Salva sends; null while Crea has no answer. Saved stays while this does not change. */
  salvataggio: Salvataggio | null
  /** What moved, for "Prima di salvare": the rotation, the mosaic, as written texts. */
  cambi: string[]
}) {
  const vai = useNavigate()
  const salva = useSalvaProgetto()
  const annulla = useAnnullaSalvataggio()
  const [fatto, setFatto] = useState<{ esito: Salvato; firma: string; dove: string[] } | null>(null)
  const [toast, setToast] = useState(false)
  const [chiedi, setChiedi] = useState<number | null>(null)
  const tempo = useRef<number | undefined>(undefined)
  const firma = firmaDi(salvataggio)
  const dove = doveDi(salvataggio)
  // a new project comes back from Crea as this setup's: same body, its id
  const salvato = fatto && fatto.firma === firma && fatto.dove.includes(dove) ? fatto.esito : null

  useEffect(() => () => window.clearTimeout(tempo.current), [])

  const manda = (conferma: boolean) => {
    if (!salvataggio) return
    const s = "id" in salvataggio ? { ...salvataggio, conferma } : salvataggio
    setChiedi(null)
    setToast(false)
    // a new save closes a failed Annulla: its Riprova must not undo what is saved now
    annulla.reset()
    salva.mutate(s, {
      onSuccess: (e) => {
        if (e.ok) {
          setFatto({ esito: e, firma, dove: [dove, `id:${e.id}`] })
          setToast(true)
          window.clearTimeout(tempo.current)
          tempo.current = window.setTimeout(() => setToast(false), TOAST_MS)
        } else if (e.codice === "hours_would_drop") setChiedi(e.perse)
      },
    })
  }

  const p = proposta
  const motivo = p?.reason ?? null
  const aggiorna = p?.project_id != null
  const nonSale = p?.sky === "not_rising"
  const bottone = !p
    ? { l: t("planner.save.new"), aria: t("planner.save.new"), no: true }
    : motivo === "trial"
      ? { l: t("planner.save.cannot"), aria: t("planner.save.trial.aria"), no: true }
      : motivo === "no_hours"
        ? { l: t("planner.save.new"), aria: t("planner.save.noHours.aria"), no: true }
        : motivo === "no_goal"
          ? { l: t("planner.save.new"), aria: t("planner.save.noGoal.aria"), no: true }
          : salvato
            ? {
                l: salvato.aggiornato ? t("planner.save.updated") : t("planner.save.saved"),
                aria: t("planner.save.saved.aria"),
                no: false,
              }
            : aggiorna
              ? { l: t("planner.save.update"), aria: t("planner.save.update"), no: false }
              : nonSale
                ? { l: t("planner.save.anyway"), aria: t("planner.save.anyway.aria"), no: false }
                : { l: t("planner.save.new"), aria: t("planner.save.new"), no: false }
  const clic = () => {
    if (bottone.no || salva.isPending) return
    if (salvato) void vai(`/progetti?p=${salvato.id}`)
    else manda(false)
  }

  const dopo = {
    noSite: t("planner.save.toast.noSite"),
    good: salvato?.aggiornato ? t("planner.save.toast.continue") : t("planner.save.toast.start"),
    never: t("planner.save.toast.never"),
    waiting: t("planner.season.waiting", { mese }),
  }[stagione]
  const errore = salva.isError
  // Annulla failed: the project is still saved; Riprova undoes again
  const nonAnnullato = annulla.isError && fatto !== null

  return (
    <div
      style={{
        flex: "none",
        position: "relative",
        background: "var(--carta)",
        borderRadius: 24,
        padding: "12px 12px 12px 18px",
        display: "flex",
        flexDirection: "column",
        gap: 8,
      }}
    >
      {avviso && (
        <span role="note" style={{ fontSize: 12, lineHeight: 1.4, textWrap: "pretty" }}>
          {avviso}
        </span>
      )}
      {inCorso && (
        <Link
          to={`/progetti?p=${inCorso.id}`}
          style={{
            display: "flex",
            alignItems: "center",
            gap: 10,
            minHeight: 24,
            fontSize: 12,
            color: "var(--tenue)",
          }}
        >
          <span
            aria-hidden="true"
            style={{
              flex: 1,
              height: 6,
              borderRadius: 999,
              background: "var(--linea)",
              overflow: "hidden",
            }}
          >
            <i
              style={{
                display: "block",
                height: "100%",
                width: `${inCorso.pct}%`,
                background: "var(--accento)",
              }}
            />
          </span>
          <span style={{ whiteSpace: "nowrap", color: "var(--testo)" }}>
            {inCorso.l}
            {" \u{2197}"}
          </span>
        </Link>
      )}
      <span style={{ display: "flex", alignItems: "center", gap: 12 }}>
        <span
          style={{
            flex: 1,
            minWidth: 0,
            fontSize: 13,
            color: "var(--tenue)",
            lineHeight: 1.35,
            textWrap: "pretty",
          }}
        >
          {riassunto}
        </span>
        <button
          type="button"
          className="al-bottone al-bottone--pieno"
          aria-disabled={bottone.no || salva.isPending || undefined}
          aria-label={bottone.aria}
          onClick={clic}
          style={{ flex: "none", gap: 8 }}
        >
          <svg
            width="17"
            height="17"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
          >
            <path d={salvato ? "M5 12.5l4.5 4.5L19 7.5" : "M6 3h12v18l-6-4-6 4z"} />
          </svg>
          {bottone.l}
        </button>
      </span>
      {(errore || nonAnnullato || (toast && salvato)) && (
        // the tavola's toast (246) carries Annulla: not an Avviso, announced as one
        <div
          aria-live="polite"
          data-toast=""
          style={{
            position: "absolute",
            left: 0,
            right: 0,
            bottom: "calc(100% + 10px)",
            boxSizing: "border-box",
            display: "flex",
            alignItems: "center",
            gap: 10,
            minHeight: 50,
            padding: "0 6px 0 16px",
            borderRadius: 18,
            background: "var(--carta-2)",
            color: "var(--testo)",
            boxShadow: "0 16px 40px rgba(0,0,0,.45)",
            animation: "alFadeUp .2s ease-out both",
          }}
        >
          <span style={{ flex: 1, fontSize: 14 }}>
            {errore
              ? t("planner.save.failed")
              : nonAnnullato
                ? t("planner.failed")
                : t(
                    salvato?.aggiornato ? "planner.save.toast.updated" : "planner.save.toast.saved",
                    {
                      stato: dopo,
                    },
                  )}
          </span>
          <button
            type="button"
            className="al-bottone al-bottone--testo al-bottone--piccolo"
            style={{ fontWeight: 600 }}
            onClick={() => {
              const esito = salvato ?? (nonAnnullato ? fatto.esito : null)
              if (errore) manda(false)
              else if (esito) {
                window.clearTimeout(tempo.current)
                setToast(false)
                annulla.mutate(esito, { onSuccess: () => setFatto(null) })
              }
            }}
          >
            {errore || nonAnnullato ? t("action.retry") : t("planner.save.undo")}
          </button>
        </div>
      )}
      {chiedi !== null && (
        <Finestra
          titolo={t("planner.save.ask.title")}
          segno="!"
          larghezza="stretta"
          fondo="carta"
          onChiudi={() => setChiedi(null)}
        >
          <span className="al-finestra__testo">
            {t("planner.save.ask.text", {
              cambi: cambi.length
                ? cambi.join(t("planner.save.ask.and"))
                : t("planner.save.ask.framing"),
              ore: oreEMinuti(chiedi),
            })}
          </span>
          <div className="al-finestra__gesti">
            <button
              type="button"
              className="al-bottone al-bottone--contorno"
              onClick={() => setChiedi(null)}
            >
              {t("planner.save.undo")}
            </button>
            <button
              type="button"
              className="al-bottone al-bottone--pieno"
              onClick={() => manda(true)}
            >
              {t("planner.save.anyway")}
            </button>
          </div>
        </Finestra>
      )}
    </div>
  )
}
