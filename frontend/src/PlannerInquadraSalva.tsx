import { type CSSProperties, type ReactNode, useEffect, useRef, useState } from "react"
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

export interface DatiSalva {
  proposta: PlannerCreate | undefined
  stagione: Stagione
  /** The month the season comes back, written. */
  mese: string
  /** What Salva sends; null while Crea has no answer. Saved stays while this does not change. */
  salvataggio: Salvataggio | null
  /** What moved, for "Prima di salvare": the rotation, the mosaic, as written texts. */
  cambi: string[]
}

/** Words of the button: full, short (phone sheet, tavola v84 974-977), aria; `no` disabled. */
interface Bottone {
  l: string
  breve: string
  aria: string
  no: boolean
}

function bottoneDi(p: PlannerCreate | undefined, salvato: Salvato | null): Bottone {
  const motivo = p?.reason ?? null
  const nuovo = {
    l: t("planner.save.new"),
    breve: t("planner.save.new.short"),
    aria: t("planner.save.new"),
  }
  if (!p) return { ...nuovo, no: true }
  if (motivo === "trial") {
    const l = t("planner.save.cannot")
    return { l, breve: l, aria: t("planner.save.trial.aria"), no: true }
  }
  if (motivo === "no_hours") return { ...nuovo, aria: t("planner.save.noHours.aria"), no: true }
  if (motivo === "no_goal") return { ...nuovo, aria: t("planner.save.noGoal.aria"), no: true }
  if (salvato)
    return salvato.aggiornato
      ? {
          l: t("planner.save.updated"),
          breve: t("planner.save.updated.short"),
          aria: t("planner.save.saved.aria"),
          no: false,
        }
      : {
          l: t("planner.save.saved"),
          breve: t("planner.save.saved.short"),
          aria: t("planner.save.saved.aria"),
          no: false,
        }
  if (p.project_id != null)
    return {
      l: t("planner.save.update"),
      breve: t("planner.save.update.short"),
      aria: t("planner.save.update"),
      no: false,
    }
  if (p.sky === "not_rising") {
    const l = t("planner.save.anyway")
    return { l, breve: l, aria: t("planner.save.anyway.aria"), no: false }
  }
  return { ...nuovo, no: false }
}

/** Salva's state (tavola v84 966-993): the button's words, the click, the toast with Annulla,
 *  "Prima di salvare". One per page: the phone has two buttons on it. */
export function useSalva({ proposta, stagione, mese, salvataggio, cambi }: DatiSalva) {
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

  const bottone = bottoneDi(proposta, salvato)
  const attesa = salva.isPending
  const clic = () => {
    if (bottone.no || attesa) return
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
  const avviso =
    errore || nonAnnullato || (toast && salvato)
      ? {
          testo: errore
            ? t("planner.save.failed")
            : nonAnnullato
              ? t("planner.failed")
              : t(salvato?.aggiornato ? "planner.save.toast.updated" : "planner.save.toast.saved", {
                  stato: dopo,
                }),
          az: errore || nonAnnullato ? t("action.retry") : t("planner.save.undo"),
          on: () => {
            const esito = salvato ?? (nonAnnullato ? fatto.esito : null)
            if (errore) manda(false)
            else if (esito) {
              window.clearTimeout(tempo.current)
              setToast(false)
              annulla.mutate(esito, { onSuccess: () => setFatto(null) })
            }
          },
        }
      : null

  const finestra =
    chiedi === null ? null : (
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
    )

  return { bottone, salvato: salvato !== null, attesa, clic, avviso, finestra }
}

export type Salva = ReturnType<typeof useSalva>

/** The button's icon: the bookmark, the check once saved. */
export function IconaSalva({ salvato, lato = 17 }: { salvato: boolean; lato?: number }) {
  return (
    <svg
      width={lato}
      height={lato}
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
  )
}

/** The toast with Annulla or Riprova (tavola v84 246, phone 457): not an Avviso, announced. */
export function AvvisoDelSalva({ s, stile }: { s: Salva; stile: CSSProperties }): ReactNode {
  const a = s.avviso
  if (!a) return null
  return (
    <div
      aria-live="polite"
      data-toast=""
      style={{
        boxSizing: "border-box",
        display: "flex",
        alignItems: "center",
        gap: 10,
        padding: "0 6px 0 16px",
        color: "var(--testo)",
        animation: "alFadeUp .2s ease-out both",
        ...stile,
      }}
    >
      <span style={{ flex: 1, fontSize: 14 }}>{a.testo}</span>
      <button
        type="button"
        className="al-bottone al-bottone--testo al-bottone--piccolo"
        style={{ fontWeight: 600 }}
        onClick={a.on}
      >
        {a.az}
      </button>
    </div>
  )
}

/** The running project's bar, linked to Progetti (tavola v84 244, phone 394). */
export function BarraInCorso({
  inCorso,
  stile,
}: {
  inCorso: { pct: number; l: string; id: number }
  stile?: CSSProperties
}) {
  return (
    <Link
      to={`/progetti?p=${inCorso.id}`}
      style={{
        display: "flex",
        alignItems: "center",
        gap: 10,
        minHeight: 24,
        fontSize: 12,
        color: "var(--tenue)",
        ...stile,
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
  )
}

/**
 * The foot of the plan (tavola v84 243-246, 966-993, 263-265): the note on the setup's project,
 * the running project's bar, the summary, Salva, its toast with Annulla, "Prima di salvare".
 */
export function CartaDelSalva({
  avviso,
  inCorso,
  riassunto,
  ...dati
}: DatiSalva & {
  avviso: string | null
  /** The running project of this setup: its bar and words, the link to Progetti. */
  inCorso: { pct: number; l: string; id: number } | null
  riassunto: string
}) {
  const s = useSalva(dati)
  const b = s.bottone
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
      {inCorso && <BarraInCorso inCorso={inCorso} />}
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
          aria-disabled={b.no || s.attesa || undefined}
          aria-label={b.aria}
          onClick={s.clic}
          style={{ flex: "none", gap: 8 }}
        >
          <IconaSalva salvato={s.salvato} />
          {b.l}
        </button>
      </span>
      <AvvisoDelSalva
        s={s}
        stile={{
          position: "absolute",
          left: 0,
          right: 0,
          bottom: "calc(100% + 10px)",
          minHeight: 50,
          borderRadius: 18,
          background: "var(--carta-2)",
          boxShadow: "0 16px 40px rgba(0,0,0,.45)",
        }}
      />
      {s.finestra}
    </div>
  )
}
