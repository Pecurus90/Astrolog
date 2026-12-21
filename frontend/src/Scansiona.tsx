import {
  queryOptions,
  useMutation,
  useMutationState,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query"
import { type CSSProperties, Fragment, useEffect, useRef } from "react"
import { Link, useNavigate } from "react-router"

import { api } from "./api/client"
import { MENTRE_GIRA_MS } from "./api/rilettura"
import { FRESCHI_MS } from "./dati"
import { Avviso } from "./componenti/Avviso"
import { useFormato } from "./componenti/formato"
import type { components } from "./api/schema"
import { motivo } from "./api/motivo"
import { gesto } from "./componenti/gesto"
import { RigaElenco } from "./componenti/RigaElenco"
import { type Chiave, giorno, numero, orario, oreEMinuti, t, maiuscola, minuscola } from "./i18n"

/**
 * La scansione nel telaio v76: il segno sull'ingranaggio (e su Altro del telefono), il riquadro
 * nel menu dell'ingranaggio e nel menu Altro del telefono, la riga dell'ultima scansione a riposo,
 * e i suoi avvisi in testa al corpo.
 *
 * - **Il verbo lo decide il backend**: `action` (`start` / `stop` / `resume`) e' cio' che il
 *   bottone manda; la parola dipende dallo stato (bloccata dice Riprova).
 * - **Sta nel telaio e non in una pagina** perche' il lavoro sopravvive alla pagina.
 * - **Il ritmo lo dichiara il contratto della spina**: ogni 1.5 s mentre gira, ogni 60 s da
 *   fermo, niente a scheda nascosta.
 * - **Quando il lavoro finisce, cio' che l'app mostra e' vecchio**: si rilegge.
 */

// mutation key of the scan start, stop and resume commands
const GESTO = ["scan-gesto"]

// The scan button's verb as the API decides it: start, stop or resume.
type Azione = Stato["action"]
// Answer of `GET /pipeline/status`: worker, scan running, frames waiting, the button's verb.
type Stato = components["schemas"]["PipelineStatus"]

/** Lo stato della scansione come lo disegna la tavola (`scansione` del Telaio). */
export type StatoScansione = "ferma" | "in corso" | "interrotta" | "bloccata"

/** Perche' una cartella e' stata saltata. Chiusa: un motivo nuovo qui non compilerebbe. */
const SALTI: Record<components["schemas"]["FolderSkipped"]["reason"], Chiave> = {
  root_unreachable: "scan.skipped.unreachable",
  scan_running: "scan.skipped.running",
}

/** I rifiuti che si riparano nelle Cartelle: solo questi portano li' con *Dettagli*. */
const DI_CARTELLE: ReadonlySet<Chiave> = new Set([
  "scan.error.no_folders",
  "scan.error.no_readable_folders",
])

/** Un rifiuto del gesto, con la chiave della sua frase: serve a sapere dove porta *Dettagli*. */
class Rifiuto extends Error {
  // keeps the phrase's key beside its translated message
  constructor(readonly chiave: Chiave) {
    super(t(chiave))
  }
}

/** I rifiuti che il backend puo' mandare a questo gesto, con la loro frase. */
const RIFIUTI: Record<string, Chiave> = {
  no_folders: "scan.error.no_folders",
  no_readable_folders: "scan.error.no_readable_folders",
  worker_busy: "scan.error.worker_busy",
}

/** Le fasi nelle parole di chi guarda. Aperta: una fase nuova si scrive com'e', un degrado onesto. */
const FASI: Record<string, Chiave> = {
  scan: "scan.stage.scan",
  normalize: "scan.stage.normalize",
  solve: "ui.stage.solve",
  identify: "ui.stage.identify",
  group: "scan.stage.group",
}

/** Lo stato del lavoro di sottofondo: il telaio e la Dashboard leggono questo. */
export function useStato() {
  return useQuery(STATO)
}

// the App asks it beside the settings, before the shell mounts
export const STATO = queryOptions({
  queryKey: ["pipeline"],
  queryFn: async () => {
    const { data, error } = await api.GET("/api/v1/pipeline/status")
    if (error) throw new Error(t("scan.failed"))
    return data
  },
  refetchInterval: (q) => (q.state.data?.worker.state === "running" ? MENTRE_GIRA_MS : FRESCHI_MS),
  refetchIntervalInBackground: false,
})

// sends a scan command (start, stop, resume) and rereads the pipeline status after
export function useGesto() {
  const cache = useQueryClient()
  return useMutation({
    mutationKey: GESTO,
    mutationFn: async (azione: Azione) => {
      const { data, error } =
        azione === "stop"
          ? await api.POST("/api/v1/pipeline/stop")
          : azione === "resume"
            ? await api.POST("/api/v1/pipeline/run")
            : await api.POST("/api/v1/scan")
      if (error) throw new Rifiuto(motivo(error, RIFIUTI, "scan.failed"))
      return data
    },
    // Il primo giro subito dopo il gesto: aspettare il prossimo battito farebbe sembrare che
    // il pulsante non abbia fatto niente.
    onSettled: () => void cache.invalidateQueries({ queryKey: ["pipeline"] }),
  })
}

/** Lo stato della tavola dai campi del backend: bloccata prima di tutto, poi il verbo. */
export function statoDi(dati: Stato | undefined): StatoScansione {
  if (dati?.worker.state === "error") return "bloccata"
  if (dati?.action === "stop") return "in corso"
  if (dati?.action === "resume") return "interrotta"
  return "ferma"
}

/** La percentuale del lavoro in corso, quella del backend (`pct`); `null` a riposo o senza. */
export function percentualeDi(dati: Stato | undefined): number | null {
  if (statoDi(dati) !== "in corso") return null
  return dati?.worker.stages.find((s) => s.name === dati.worker.stage)?.pct ?? null
}

/** Come si dice lo stato accanto a un nome ("Impostazioni, scansione in corso"); a riposo niente. */
const PAROLE_ARIA: Record<StatoScansione, Chiave | null> = {
  ferma: null,
  "in corso": "frame.scan.running.aria",
  interrotta: "frame.scan.stopped.aria",
  bloccata: "frame.scan.blocked.aria",
}

/** Il nome di un bottone che porta il segno della scansione. */
export function nomeConScansione(nome: string, stato: StatoScansione): string {
  const parola = PAROLE_ARIA[stato]
  return parola ? t("frame.with", { nome, stato: t(parola) }) : nome
}

/** Il timbro di fine corsa cambia una volta per corsa: quando cambia, cio' che le pagine
 *  mostrano va riletto. Lo monta il telaio, che c'e' su ogni pagina. */
export function useFineDelLavoro() {
  const cache = useQueryClient()
  const stato = useStato()
  const finita = stato.data?.worker.ended_at ?? null
  // the stamp read at opening is no news: the pages read after it already
  const vista = useRef<string | null | undefined>(undefined)
  useEffect(() => {
    if (!stato.isSuccess) return
    const prima = vista.current
    vista.current = finita
    if (prima === undefined || finita === null || finita === prima) return
    for (const chiave of ["review", "scans", "nights", "year", "folders"]) {
      void cache.invalidateQueries({ queryKey: [chiave] })
    }
  }, [finita, cache, stato.isSuccess])
}

/** Il segno della scansione sull'ingranaggio (Telaio v139 `segno`): l'anello che gira mentre
 *  lavora, "!" ambra interrotta o bloccata. */
export function SegnoDellaScansione({ stato }: { stato: StatoScansione }) {
  if (stato === "ferma") return null
  if (stato === "in corso") return <span aria-hidden="true" className="al-c-telaio__segno-giro" />
  return (
    <span aria-hidden="true" className="al-c-telaio__segno-avviso al-peso-700">
      !
    </span>
  )
}

// A scan's end day said in words by the site's clock: today, yesterday, or null for the date.
type Relativo = components["schemas"]["LastScanOut"]["ended_day"]

/** Oggi o ieri come li dice l'API (fuso del sito), se no la data. */
export function giornoDetto(istante: string, relativo: Relativo | undefined): string {
  if (relativo === "today") return t("frame.scan.today")
  if (relativo === "yesterday") return t("frame.scan.yesterday")
  return giorno(istante)
}

/** La riga sotto *Scansiona* a riposo: quando, quanti file nuovi, e se qualcuno non si e' letto. */
function rigaUltima(ultima: components["schemas"]["LastScanOut"]): string {
  const quando = {
    giorno: giornoDetto(ultima.ended_at, ultima.ended_day),
    ora: orario(ultima.ended_at),
  }
  const nuovi =
    ultima.new === 0 ? t("frame.scan.new.none") : t("frame.scan.new", { n: numero(ultima.new) })
  return ultima.not_read === 0
    ? t("frame.scan.last.ok", { ...quando, nuovi })
    : t("frame.scan.last.unread", {
        ...quando,
        nuovi,
        nonLetti: t("frame.scan.unread", { n: numero(ultima.not_read) }),
      })
}

/** *Scansiona* a riposo, voce del menu dell'ingranaggio con l'ultima scansione (Menu v139). */
export function VoceScansiona() {
  const stato = useStato()
  const azione = useGesto()
  const ultima = stato.data?.last_scan ?? null
  return (
    <RigaElenco
      ruolo="menuitem"
      icona="rotatore"
      titolo={t("scan.start")}
      info={ultima ? rigaUltima(ultima) : undefined}
      occupata={azione.isPending}
      onScegli={() => !azione.isPending && azione.mutate(stato.data?.action ?? "start")}
    />
  )
}

/** I numeri della scansione: file letti su quanti, e il tempo che resta quando c'e'. */
function letti(dati: Stato): { fatti: string; su: string } | null {
  const evento = dati.scan?.last_event
  return evento ? { fatti: numero(evento.current), su: numero(evento.total) } : null
}

// the sign of a stopped or blocked scan: the receipt's, not the text's (Menu v139 `SC`)
const SEGNO = "!"

/** Cio' che il riquadro dice in ogni stato acceso: titolo, fase, riga, la parola del bottone. */
export function detto(dati: Stato, stato: Exclude<StatoScansione, "ferma">) {
  const corrente = dati.worker.stages.find((s) => s.name === dati.worker.stage)
  const conti = letti(dati)
  const finita = dati.worker.ended_at
  const quando = finita
    ? t("settings.scans.when", {
        giorno: giornoDetto(finita, dati.worker.ended_day),
        ora: orario(finita),
      })
    : ""
  const fase = corrente
    ? FASI[corrente.name]
      ? t(FASI[corrente.name] as Chiave)
      : corrente.name
    : t("scan.working")
  // where it stopped, then when: Menu v139 `SC.*.fase`
  const dove = [corrente ? fase : null, quando]
    .filter(Boolean)
    .join(` ${String.fromCharCode(0xb7)} `)
  if (stato === "bloccata") {
    // Il worker va in errore anche per solve/identify/db: la cartella si incolpa solo se la lettura e' caduta.
    const perche = dati.scan?.state === "error" ? t("scan.lostFolder") : t("scan.blocked.why")
    const riga = [perche, conti ? t("frame.scan.blocked.read", conti) : null]
    return {
      titolo: `${SEGNO} ${maiuscola(t("frame.scan.blocked.aria"))}`,
      fase: dove,
      riga: riga.filter(Boolean).join(" "),
      bottone: t("action.retry"),
      pct: null,
    }
  }
  if (stato === "interrotta") {
    const riga = [
      conti ? t("frame.scan.stopped.read", conti) : null,
      t("frame.scan.stopped.resume"),
    ]
    return {
      titolo: `${SEGNO} ${maiuscola(t("frame.scan.stopped.aria"))}`,
      fase: dove,
      riga: riga.filter(Boolean).join(" "),
      bottone: t("scan.resume"),
      pct: corrente?.pct ?? null,
    }
  }
  const resta = dati.scan?.remaining_s
  let riga = ""
  if (conti) {
    const fatti = t("dashboard.start.scan.files", conti)
    riga = resta ? t("frame.scan.left", { letti: fatti, tempo: oreEMinuti(resta) }) : fatti
  } else if (corrente?.current != null && corrente.total != null) {
    riga = t("scan.progress", { fatti: numero(corrente.current), su: numero(corrente.total) })
  }
  return {
    titolo: maiuscola(t("frame.scan.running.aria")),
    fase,
    riga,
    bottone: t("scan.stop"),
    pct: corrente?.pct ?? null,
  }
}

// A stage's place in the run as the board draws it: done, running, stopped here, to come.
type Posto = "fatto" | "ora" | "ferma" | "dopo"

// [T] Menu.dc.html `fasi`: the sign and the word of each place in the chain
const SEGNI: Record<Posto, { segno: string; parola: Chiave }> = {
  fatto: { segno: "✓", parola: "ui.word.done" }, // glifo-ok: segno della tavola
  ora: { segno: "", parola: "scan.working" },
  ferma: { segno: "!", parola: "frame.scan.stage.stopped" },
  dopo: { segno: "", parola: "ui.word.todo" },
}

// A stage record's state as its place in the chain.
const POSTI: Record<Stato["worker"]["stages"][number]["state"], Posto> = {
  completed: "fatto",
  completed_with_errors: "fatto",
  running: "ora",
  stopped: "ferma",
  error: "ferma",
  not_run: "dopo",
}

/** La catena delle fasi della corsa (Menu v139, Issue #20): ogni fase del lavoro, in ordine,
 *  col suo segno e la sua parola; la fase dove si e' fermata lo dice. */
function CatenaDelleFasi({ fasi }: { fasi: Stato["worker"]["stages"] }) {
  if (!fasi.length) return null
  return (
    // role none: ARIA allows no list inside a menu (axe aria-required-children); the words stay read
    <ol className="al-elenco al-colonna al-spazio-2" role="none">
      {fasi.map((f) => {
        const posto = POSTI[f.state]
        const parola =
          posto === "ora" && f.pct != null
            ? t("frame.scan.stage.nowPct", { pct: f.pct })
            : minuscola(t(SEGNI[posto].parola))
        return (
          <li
            role="none"
            key={f.name}
            className={
              posto === "dopo"
                ? "al-riga al-spazio-3 al-testo al-testo--nota al-testo--tenue"
                : "al-riga al-spazio-3 al-testo al-testo--nota"
            }
            data-stato={posto}
          >
            <span
              className={
                posto === "fatto"
                  ? "al-segno al-segno--buona"
                  : posto === "ferma"
                    ? "al-segno al-segno--avviso"
                    : posto === "ora"
                      ? "al-segno al-segno--neutra al-segno--anello"
                      : "al-segno al-segno--neutra"
              }
              aria-hidden="true"
            >
              {SEGNI[posto].segno}
            </span>
            <span className="al-flessibile al-riducibile">
              {FASI[f.name] ? t(FASI[f.name] as Chiave) : f.name}
            </span>
            <span className="al-testo--tenue">{parola}</span>
          </li>
        )
      })}
    </ol>
  )
}

/** Il riquadro della scansione accesa, in testa al menu dell'ingranaggio (e del telefono):
 *  titolo, fase, catena delle fasi, barra, quanto ha letto, il gesto, e da bloccata *Dettagli*. */
export function RiquadroDellaScansione() {
  const dati = useStato().data
  const azione = useGesto()
  const stato = statoDi(dati)
  if (!dati || stato === "ferma") return null
  const d = detto(dati, stato)
  return (
    <div
      className="al-tessera al-tessera--a-sinistra al-tessera--fissa al-c-menu__colonna-2"
      role="group"
      aria-label={t("frame.scan.group")}
    >
      <span className="al-riga al-riga--base al-a-capo al-tra al-spazio-3">
        <b className="al-testo al-testo--testo al-testo--forte">{d.titolo}</b>
        <span className="al-testo al-testo--nota al-testo--tenue">{d.fase}</span>
      </span>
      <CatenaDelleFasi fasi={dati.worker.stages} />
      {/* not a progressbar: ARIA allows none inside a menu; the line below says the numbers */}
      {d.pct !== null && (
        <span className="al-barra" aria-hidden="true">
          <span
            className="al-barra__pieno"
            style={{ "--barra-parte": `${d.pct}%` } as CSSProperties}
          />
        </span>
      )}
      {d.riga && <span className="al-testo al-testo--nota al-testo--tenue">{d.riga}</span>}
      <span className="al-riga al-a-capo al-spazio-3">
        <a
          className="al-bottone al-bottone--tenue"
          href="#"
          role="menuitem"
          aria-disabled={azione.isPending || undefined}
          onClick={gesto(() => !azione.isPending && azione.mutate(dati.action))}
        >
          {d.bottone}
        </a>
        {stato === "bloccata" && (
          <Link
            className="al-bottone al-bottone--testo"
            to="/impostazioni/scansioni"
            role="menuitem"
          >
            {t("scan.blocked.see")}
          </Link>
        )}
      </span>
    </div>
  )
}

// whether a scan command's answer carries the skipped folders
function conSaltate(dati: unknown): dati is { skipped: components["schemas"]["FolderSkipped"][] } {
  return typeof dati === "object" && dati !== null && "skipped" in dati
}

/** Cio' che la scansione non ha potuto fare, come riga di stato in testa alla pagina: un rifiuto,
 *  una cartella caduta mentre la si leggeva, le cartelle saltate. Ognuno porta dove si ripara. */
export function AvvisiDellaScansione() {
  const stato = useStato()
  const gesti = useMutationState({
    filters: { mutationKey: GESTO },
    select: (m) => ({ errore: m.state.error, dati: m.state.data }),
  })
  const ultimo = gesti.at(-1)
  // "avvia tutte" e Riprendi che rilegge rispondono con le saltate; fermare con una lista vuota
  const dati = ultimo?.dati
  const saltate = conSaltate(dati) ? dati.skipped : []
  const errore = ultimo?.errore
  const formato = useFormato()
  const vai = useNavigate()
  // the delivery's row notice (v82 `componenti/Avviso` tipo riga): "!" and "Dettagli" where it mends
  const riga = (testo: string, dove?: string) => (
    <Avviso
      tipo="riga"
      formato={formato}
      titolo={testo}
      {...(dove ? { azione: t("scan.blocked.see"), onAzione: () => void vai(dove) } : {})}
    />
  )
  return (
    <>
      {errore &&
        riga(
          errore.message,
          errore instanceof Rifiuto && DI_CARTELLE.has(errore.chiave)
            ? "/impostazioni/cartelle"
            : undefined,
        )}
      {/* Una cartella caduta MENTRE la si leggeva non sta fra le saltate: senza questa riga
          l'utente leggerebbe "fatto" con una cartella non letta. */}
      {stato.data?.scan?.state === "error" && riga(t("scan.lostFolder"), "/impostazioni/scansioni")}
      {saltate.map((c) => (
        <Fragment key={c.folder_id}>
          {riga(t(SALTI[c.reason], { cartella: c.root_path }), "/impostazioni/cartelle")}
        </Fragment>
      ))}
    </>
  )
}
