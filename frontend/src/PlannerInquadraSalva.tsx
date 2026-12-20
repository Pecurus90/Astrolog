import { type CSSProperties, useEffect, useRef, useState } from "react"
import { Link, useNavigate } from "react-router"

import type { PlannerCreate } from "./api/planner"
import {
  type Esito,
  type Salvataggio,
  useAnnullaSalvataggio,
  useSalvaProgetto,
} from "./api/salvataggio"
import { Finestra } from "./componenti/Finestra"
import { IconaATratto } from "./componenti/IconaATratto"
import { oreEMinuti, t } from "./i18n"
import type { Stagione } from "./PlannerInquadraColonna"

// [T] tavola v84 971: the toast stays four and a half seconds
const TOAST_MS = 4500

// A save that went through: the project's id, whether it updated one, what it was before.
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

/** What `useSalva` needs from Inquadra: Crea's proposal, the season, what Salva would send. */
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

// the save-project button's words and state: new, saved, update, save anyway, or disabled why
function bottoneDi(p: PlannerCreate | undefined, salvato: Salvato | null): Bottone {
  const motivo = p?.reason ?? null
  const nuovo = {
    l: t("planner.save.new"),
    breve: t("action.save"),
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
    const l = t("action.saveAnyway")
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
    // [T] Progetti stati "appena creato": a project just made opens with the accent ring
    if (salvato) void vai(`/progetti?p=${salvato.id}${salvato.aggiornato ? "" : "&nuovo=1"}`)
    else manda(false)
  }

  const dopo = {
    no_site: t("planner.save.toast.noSite"),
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
              ? t("state.unreachable")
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
        <span className="al-testo al-testo--testo">
          {t("planner.save.ask.text", {
            cambi: cambi.length ? cambi.join(t("unit.and")) : t("planner.save.ask.framing"),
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
            {t("action.saveAnyway")}
          </button>
        </div>
      </Finestra>
    )

  return { bottone, salvato: salvato !== null, attesa, clic, avviso, finestra }
}

/** Salva's state as the desktop column and the phone sheet share it: button, click, toast. */
export type Salva = ReturnType<typeof useSalva>

/** The button's icon: the bookmark, the check once saved. */
export function IconaSalva({ salvato, lato = 17 }: { salvato: boolean; lato?: number }) {
  const d = salvato ? "M5 12.5l4.5 4.5L19 7.5" : "M6 3h12v18l-6-4-6 4z"
  return <IconaATratto d={d} lato={lato} spessore={2} />
}

/**
 * The foot of the plan (tavola v139 Planner 220-224, 236-239): the note on the setup's project,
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
    <div className="al-pannello al-pannello--in-colonna al-plan__colonna-34">
      {avviso && (
        <span role="note" className="al-testo al-testo--nota al-testo--pieno">
          {avviso}
        </span>
      )}
      {inCorso && (
        <Link
          to={`/progetti?p=${inCorso.id}`}
          className="al-plan__salva-riga al-testo al-testo--nota al-testo--tenue"
        >
          <span aria-hidden="true" className="al-barra al-flessibile">
            <i
              className="al-barra__pieno al-plan__blocco-31"
              style={{ "--plan-width": `${inCorso.pct}%` } as CSSProperties}
            />
          </span>
          <span className="al-testo--di-fila al-testo--pieno">
            {inCorso.l}
            {" \u{2197}"}
          </span>
        </Link>
      )}
      <span className="al-riga al-spazio-4">
        <span className="al-flessibile al-riducibile al-testo al-testo--piccolo al-testo--tenue">
          {riassunto}
        </span>
        <button
          type="button"
          className="al-bottone al-bottone--pieno al-fisso"
          aria-disabled={b.no || s.attesa || undefined}
          aria-label={b.aria}
          onClick={s.clic}
        >
          <IconaSalva salvato={s.salvato} />
          {b.l}
        </button>
      </span>
      {s.avviso && (
        <div
          aria-live="polite"
          data-toast=""
          role="status"
          className="al-plan__strato-47 al-ombra-2 al-tinta--testo al-entra al-interno"
        >
          <span className="al-flessibile al-testo al-testo--testo">{s.avviso.testo}</span>
          <button
            type="button"
            className="al-bottone al-bottone--testo al-testo al-testo--forte"
            onClick={s.avviso.on}
          >
            {s.avviso.az}
          </button>
        </div>
      )}
      {s.finestra}
    </div>
  )
}
