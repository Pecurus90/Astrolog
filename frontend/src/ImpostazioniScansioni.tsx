import { useQuery } from "@tanstack/react-query"
import { type CSSProperties, useState } from "react"

import { api } from "./api/client"
import type { components } from "./api/schema"
import { MENTRE_GIRA_MS } from "./api/rilettura"
import { Avviso, NonDisponibile } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { PER_VOLTA } from "./dati"
import { useFormato } from "./componenti/formato"
import { gesto } from "./componenti/gesto"
import { type Esito, Pillola } from "./componenti/Pillola"
import { DueCarteInAttesa } from "./ImpostazioniComune"
import { durata, numero, orario, t, maiuscola, minuscola } from "./i18n"
import { giornoDetto, useGesto, useStato } from "./Scansiona"

// One past scan as the user made it, however many folders it read: a row of the scans list.
type Scansione = components["schemas"]["ScanOut"]

// Pill colour and sign of a scan by outcome: completed, stopped, blocked, running.
const PILLOLE: Record<Scansione["outcome"], { esito: Esito; segno: string }> = {
  completed: { esito: 0, segno: "✓" /* glifo-ok: segno della tavola */ },
  stopped: { esito: 1, segno: "!" /* glifo-ok: segno della tavola */ },
  blocked: { esito: 2, segno: "✕" /* glifo-ok: segno della tavola */ },
  running: { esito: "neutra", segno: "" },
}

/** The sections' frame (tavola `SezioneServizi`): the sheet's `al-imp-sezione`, desktop and phone. */
export function Sezione({ children }: { children: React.ReactNode }) {
  return <div className="al-imp-sezione">{children}</div>
}

/** A card's head in the services' cards (SezioneServizi v139): big title, its line under, extras right. */
export function Testa({
  titolo,
  sotto,
  children,
}: {
  titolo: string
  sotto?: string | undefined
  children?: React.ReactNode
}) {
  return (
    <div className="al-riga al-riga--in-alto al-a-capo al-tra al-spazio-4">
      <span className="al-colonna al-spazio-1 al-riducibile">
        <b className="al-testo al-testo--grande al-testo--forte">{titolo}</b>
        {sotto && <span className="al-testo al-testo--piccolo al-testo--tenue">{sotto}</span>}
      </span>
      {children}
    </div>
  )
}

/**
 * **Scansioni** (tavola Impostazioni v82, `SezioneServizi`): the scans as the user made them
 * (`GET /scans`), newest first. While one runs the list follows it.
 */
export function Scansioni() {
  const formato = useFormato()
  const [quante, setQuante] = useState(PER_VOLTA)
  const scansioni = useQuery({
    queryKey: ["scans", quante],
    queryFn: async () => {
      // pages of `PER_VOLTA` until `quante`, under the route's maximum
      const items: Scansione[] = []
      for (;;) {
        const { data, error } = await api.GET("/api/v1/scans", {
          params: {
            query: { limit: Math.min(PER_VOLTA, quante - items.length), offset: items.length },
          },
        })
        if (error) throw new Error(t("settings.scans.failed"))
        items.push(...data.items)
        if (data.items.length === 0 || items.length >= Math.min(quante, data.total)) {
          return { items, total: data.total }
        }
      }
    },
    refetchInterval: (q) =>
      q.state.data?.items[0]?.outcome === "running" ? MENTRE_GIRA_MS : false,
  })
  const voci = scansioni.data?.items ?? []
  return (
    <Sezione>
      <p className="al-testo al-testo--testo al-testo--tenue">{t("settings.scans.intro")}</p>
      {scansioni.isPending && <DueCarteInAttesa formato={formato} h="220px" />}
      {scansioni.isError && (
        <NonDisponibile
          tipo="blocco"
          formato={formato}
          titolo={t("settings.scans.failed")}
          riprova={() => void scansioni.refetch()}
        />
      )}
      {scansioni.isSuccess && voci.length === 0 && (
        <Avviso
          tipo="blocco"
          formato={formato}
          segno="?"
          titolo={t("settings.scans.none")}
          testo={t("settings.scans.none.how")}
        />
      )}
      {voci.map((s) => (
        <CartaScansione key={s.id} s={s} />
      ))}
      {(scansioni.data?.total ?? 0) > voci.length && (
        <div className="al-imp-gesti">
          <a
            href="#"
            role="button"
            onClick={gesto(() => setQuante((n) => n + PER_VOLTA))}
            className="al-bottone al-bottone--contorno"
          >
            {t("settings.scans.more")}
          </a>
        </div>
      )}
    </Sezione>
  )
}

// When a scan started, as day and time, or "now" while it runs.
function quando(s: Scansione): string {
  if (s.outcome === "running") return t("settings.scans.now")
  return t("settings.scans.when", {
    giorno: giornoDetto(s.started_at, s.started_day ?? undefined),
    ora: orario(s.started_at),
  })
}

// Outcome of a scan in words, with its percentage while it runs.
function esitoDetto(s: Scansione): string {
  if (s.outcome === "running" && s.progress) {
    return t("settings.scans.running.pct", { pct: numero(s.progress.pct) })
  }
  return s.outcome === "running" ? minuscola(t("scan.working")) : t(`settings.scans.${s.outcome}`)
}

// Card of one past scan: when, how long, outcome pill, folders, frames entered and left out, why.
function CartaScansione({ s }: { s: Scansione }) {
  const titolo = quando(s)
  const lungo = durata(s.duration_s)
  const pillola = PILLOLE[s.outcome]
  const formato = useFormato()
  return (
    // with the outcome: two scans in the same minute are still two regions with their own name
    <Carta formato={formato} gap="s-4" etichetta={`${titolo} \u00b7 ${esitoDetto(s)}`}>
      <Testa titolo={titolo} sotto={lungo}>
        <Pillola
          esito={pillola.esito}
          segno={pillola.segno}
          testo={esitoDetto(s)}
          dimensione="piccola"
          fondo="carta"
        />
      </Testa>
      {s.progress && (
        <span
          role="progressbar"
          aria-label={esitoDetto(s)}
          aria-valuenow={s.progress.pct}
          aria-valuemin={0}
          aria-valuemax={100}
          className="al-barra al-barra--spessa"
        >
          <span
            className="al-barra__pieno"
            style={{ "--barra-parte": `${s.progress.pct}%` } as CSSProperties}
          />
        </span>
      )}
      <Riga etichetta={maiuscola(t("ui.word.folders"))} colonna>
        {s.folders.map((c) => (
          <span key={c} className="al-imp-percorso">
            {c}
          </span>
        ))}
      </Riga>
      <Riga etichetta={t("settings.scans.entered")}>
        <b>
          {s.progress
            ? t("settings.scans.entered.read", {
                letti: numero(s.progress.read),
                su: numero(s.progress.total),
              })
            : t("unit.frames", { n: numero(s.new) })}
        </b>
      </Riga>
      {(s.left_out.length > 0 || s.dirs_left_out.length > 0) && (
        <Riga etichetta={t("settings.scans.leftOut")} colonna>
          {s.left_out.map((f) => (
            <span key={f.reason}>
              {t(f.reason === "duplicates" ? "scan.duplicates" : `settings.scans.out.${f.reason}`, {
                n: numero(f.count),
              })}
            </span>
          ))}
          {s.dirs_left_out.map((d) => (
            <span key={`${d.why}-${d.path}`} className="al-imp-percorso">
              {t(`settings.scans.dir.${d.why}`, { percorso: d.path })}
            </span>
          ))}
        </Riga>
      )}
      {s.gone > 0 && (
        <Riga etichetta={t("settings.scans.gone")}>
          {t("settings.scans.gone.files", { n: numero(s.gone) })}
        </Riga>
      )}
      {s.unread > 0 && <NonLeggibili s={s} />}
      {s.reason && (
        <Riga etichetta={t("settings.scans.reason")}>
          {t(`settings.scans.why.${s.reason}`, { cartella: s.reason_folder ?? "" })}
        </Riga>
      )}
      <Gesti s={s} />
    </Carta>
  )
}

// Labelled line of a scan card, its value inline or stacked in a column.
function Riga({
  etichetta,
  colonna = false,
  children,
}: {
  etichetta: string
  colonna?: boolean
  children: React.ReactNode
}) {
  return (
    <div className="al-imp-riga al-separato al-testo al-testo--testo">
      <span className="al-testo--tenue">{etichetta}</span>
      <span className={colonna ? "al-imp-valore al-imp-valore--colonna" : "al-imp-valore"}>
        {children}
      </span>
    </div>
  )
}

/** The first five unread files come with the scan; "Mostra tutti" asks the rest. */
function NonLeggibili({ s }: { s: Scansione }) {
  const [tutti, setTutti] = useState(false)
  const elenco = useQuery({
    queryKey: ["scans", "unread", s.id],
    enabled: tutti,
    queryFn: async () => {
      // pages of the route's maximum until the total: they can be thousands
      const voci: Scansione["unread_files"] = []
      for (;;) {
        const { data, error } = await api.GET("/api/v1/scans/{scan_id}/unread", {
          params: { path: { scan_id: s.id }, query: { limit: 1000, offset: voci.length } },
        })
        if (error) throw new Error(t("settings.scans.unread.failed"))
        voci.push(...data.items)
        if (data.items.length === 0 || voci.length >= data.total) return voci
      }
    },
  })
  const file = tutti && elenco.data ? elenco.data : s.unread_files
  const altri = s.unread_kept && s.unread > s.unread_files.length && !elenco.data
  return (
    <Riga etichetta={t("settings.scans.unread", { n: numero(s.unread) })} colonna>
      {file.map((f, i) => (
        // the path is relative to its folder: two folders can repeat it
        <span key={i} className="al-imp-file">
          <span className="al-imp-percorso">{f.file}</span>
          <span className="al-testo al-testo--piccolo al-testo--tenue">
            {t(`settings.scans.file.${f.reason}`)}
          </span>
        </span>
      ))}
      {!s.unread_kept && (
        <span className="al-testo al-testo--piccolo al-testo--tenue">
          {t("settings.scans.unread.gone")}
        </span>
      )}
      {elenco.isError && (
        <span className="al-testo al-testo--piccolo al-testo--tenue">{elenco.error.message}</span>
      )}
      {altri && (
        <a
          href="#"
          role="button"
          aria-disabled={elenco.isFetching ? "true" : undefined}
          onClick={gesto(() => setTutti(true))}
          className="al-bottone al-bottone--testo al-bottone--a-filo"
        >
          {t("planner.list.all", { n: numero(s.unread) })}
        </a>
      )}
    </Riga>
  )
}

/** Interrompi while it runs, Riprova on the newest blocked one: the gear menu's gestures. */
function Gesti({ s }: { s: Scansione }) {
  const azione = useGesto()
  const stato = useStato().data
  if (s.outcome !== "running" && !s.can_retry) return null
  const ferma = s.outcome === "running"
  return (
    <div className="al-imp-gesti">
      {azione.error && (
        <span className="al-testo al-testo--piccolo al-testo--tenue">{azione.error.message}</span>
      )}
      <a
        href="#"
        role="button"
        aria-disabled={azione.isPending || (!ferma && !stato) ? "true" : undefined}
        onClick={gesto(() => {
          if (azione.isPending) return
          if (ferma) azione.mutate("stop")
          else if (stato) azione.mutate(stato.action)
        })}
        className={ferma ? "al-bottone al-bottone--contorno" : "al-bottone al-bottone--pieno"}
      >
        {t(ferma ? "scan.stop" : "action.retry")}
      </a>
    </div>
  )
}
