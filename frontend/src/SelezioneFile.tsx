/**
 * I gesti sui file della Selezione (tavola v82, righe 70-77 e 196-256): la carta "Da scartare",
 * Sposta, Riporta, Elimina con le loro conferme, l'avanzamento, l'esito e la carta "In scartate".
 * Lo spostamento va a lotti, cosi' la barra avanza davvero e il lavoro continua se si cambia pagina.
 */
import { useQueryClient } from "@tanstack/react-query"
import { useState } from "react"

import { api } from "./api/client"
import { Avviso, type SegnoAvviso } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { Finestra } from "./componenti/Finestra"
import type { Formato } from "./componenti/Tema"
import { type Chiave, numero, oreEMinuti, peso, t } from "./i18n"
import { CHIAVE, type Esito, type Piano, type Vista } from "./SelezioneDati"

const LOTTO = 10 // [T] frames per request: the bar moves on a slow NAS, the rewrite runs per lot

type Azione = "moved" | "returned" | "deleted"

export interface Messaggio {
  segno: SegnoAvviso
  titolo: string
  testo?: string
  azione?: string
  onAzione?: () => void
}

export interface Avanzamento {
  fatti: number
  tot: number
}

// "1 folder" or "n folders"
const cartelle = (n: number) =>
  t(n === 1 ? "selection.folders.one" : "selection.folders.many", { n: numero(n) })

// the error code in an API refusal's detail, or empty
function codice(errore: unknown): string {
  const d = (errore as { detail?: { code?: unknown } } | null)?.detail
  return typeof d === "object" && d !== null && typeof d.code === "string" ? d.code : ""
}

/** Perche' un frame non e' andato, con la cartella o il file (tavola, `perche`). */
function perche(motivo: string, az: Azione, cartella: string, file: string): string {
  if (motivo === "exists")
    return t(az === "returned" ? "selection.why.exists.back" : "selection.why.exists")
  const noti: Record<string, Chiave> = {
    read_only: "selection.why.read_only",
    detached: "selection.why.detached",
    in_use: "selection.why.in_use",
    other_disk: "selection.why.other_disk",
    missing: "selection.why.missing",
    failed: "selection.why.failed",
  }
  return t(noti[motivo] ?? "selection.why.generic", { cartella, file })
}

/**
 * I tre gesti, coi loro esiti. `dove` e `nome` dicono la cartella e il file di un frame, per il
 * perche' di un errore.
 */
export function useGestiFile(dove: (id: number) => string, nome: (id: number) => string) {
  const cache = useQueryClient()
  const [messaggio, setMessaggio] = useState<Messaggio | null>(null)
  const [avanza, setAvanza] = useState<Avanzamento | null>(null)
  const [eliminati, setEliminati] = useState({ n: 0, byte: 0 })
  const rileggi = () => cache.invalidateQueries({ queryKey: CHIAVE })

  const occupato = (e: unknown) => {
    setMessaggio({
      segno: "!",
      titolo: t(
        codice(e) === "worker_busy" ? "selection.why.worker_busy" : "selection.why.generic",
      ),
    })
  }

  const esito = (az: Azione, ids: number[], out: Esito, nCartelle: number) => {
    const ko = out.failed
    if (ko.length) {
      const primo = ko[0]
      const why = primo ? perche(primo.reason, az, dove(primo.frame_id), nome(primo.frame_id)) : ""
      const non = t(`selection.partial.${az}.${ko.length === 1 ? "one" : "many"}` as Chiave, {
        n: numero(ko.length),
      })
      const ancora = ko.map((x) => x.frame_id)
      setMessaggio({
        segno: "!",
        titolo: t(`selection.partial.title.${az}` as Chiave, {
          fatti: numero(out.done.length),
          n: numero(ids.length),
        }),
        testo: `${non} ${why}`,
        // Elimina si riprova dalla carta: chiede di nuovo il cestino, con la sua conferma
        ...(az === "deleted"
          ? {}
          : {
              azione: t(
                ko.length === 1 ? "selection.partial.retryOne" : "selection.partial.retryMany",
                {
                  n: numero(ko.length),
                },
              ),
              onAzione: () => void file(az, ancora, nCartelle),
            }),
      })
      return
    }
    if (az === "moved") {
      setMessaggio({
        segno: "\u2713",
        titolo: t("selection.done.moved", {
          n: numero(out.done.length),
          peso: peso(out.size_bytes),
          cartelle: cartelle(nCartelle),
        }),
        testo: t("selection.done.moved.text"),
        azione: t("selection.aside.return"),
        onAzione: () => void file("returned", out.done, nCartelle),
      })
    } else if (az === "returned") {
      setMessaggio({
        segno: "\u2713",
        titolo: t("selection.done.returned", { n: numero(out.done.length) }),
        testo: t("selection.done.returned.text"),
      })
    } else {
      const testo =
        out.to_trash === 0
          ? t("selection.done.deleted.forever")
          : out.forever
            ? t("selection.done.deleted.mixed", {
                cestino: numero(out.to_trash),
                sempre: numero(out.forever),
              })
            : t("selection.done.deleted.trash")
      setMessaggio({
        segno: "\u2713",
        titolo: t("selection.done.deleted", {
          n: numero(out.done.length),
          peso: peso(out.size_bytes),
        }),
        testo,
      })
    }
  }

  /** Sposta o Riporta, a lotti. */
  const file = async (az: "moved" | "returned", ids: number[], nCartelle: number) => {
    const rotta =
      az === "moved" ? "/api/v1/selection/frames/move" : "/api/v1/selection/frames/return"
    const tutto: Esito = {
      done: [],
      failed: [],
      size_bytes: 0,
      folders: 0,
      to_trash: 0,
      forever: 0,
    }
    setMessaggio(null)
    for (let i = 0; i < ids.length; i += LOTTO) {
      if (ids.length > LOTTO && az === "moved") setAvanza({ fatti: i, tot: ids.length })
      const { data, error } = await api.POST(rotta, {
        body: { frame_ids: ids.slice(i, i + LOTTO) },
      })
      if (error || !data) {
        setAvanza(null)
        occupato(error)
        await rileggi()
        return
      }
      tutto.done.push(...data.done)
      tutto.failed.push(...data.failed)
      tutto.size_bytes += data.size_bytes
    }
    setAvanza(null)
    esito(az, ids, tutto, nCartelle)
    await rileggi()
  }

  /** Il piano per la conferma di Elimina. */
  const piano = async (ids: number[]): Promise<Piano | null> => {
    const { data, error } = await api.POST("/api/v1/selection/frames/deletion-plan", {
      body: { frame_ids: ids },
    })
    if (error || !data) {
      occupato(error)
      return null
    }
    return data
  }

  /** Elimina come la conferma ha detto; un cestino cambiato torna col piano nuovo. */
  const elimina = async (p: Piano): Promise<Piano | null> => {
    const { data, error } = await api.POST("/api/v1/selection/frames/delete", {
      body: { frame_ids: p.frames, trash: p.trash },
    })
    if (error || !data) {
      if (codice(error) === "trash_changed") {
        const d = (error as unknown as { detail: { plan: Piano } }).detail
        return d.plan
      }
      occupato(error)
      return null
    }
    setEliminati((e) => ({ n: e.n + data.done.length, byte: e.byte + data.size_bytes }))
    esito("deleted", p.frames, data, 0)
    await rileggi()
    return null
  }

  return {
    messaggio,
    setMessaggio,
    avanza,
    eliminati,
    sposta: (ids: number[], n: number) => file("moved", ids, n),
    riporta: (ids: number[], n: number) => file("returned", ids, n),
    piano,
    elimina,
  }
}

// card of frames to discard by filter and by hand, what remains, Undo and move to "scartate"
export function DaScartare({
  vista,
  tel,
  annulla,
  avanza,
  sposta,
  formato,
}: {
  vista: Vista
  tel: boolean
  annulla: (() => void) | null
  avanza: Avanzamento | null
  sposta: () => void
  formato: Formato
}) {
  const d = vista.discard
  const r = vista.remain
  const det = d.frames
    ? [
        oreEMinuti(d.seconds),
        peso(d.size_bytes),
        ...d.by_filter.map((x) => `${x.filter_name ?? t("filters.none")} ${numero(x.frames)}`),
        t("selection.discard.byHand", { n: numero(d.by_hand) }),
      ].join(" \u00b7 ")
    : t("selection.discard.none")
  const resta = [
    t("selection.remain.value", {
      n: numero(r.frames),
      ore: oreEMinuti(r.seconds),
      tot: oreEMinuti(r.total_s),
    }),
    ...(r.not_measured ? [t("selection.remain.unmeasured", { n: numero(r.not_measured) })] : []),
  ].join(" \u00b7 ")
  return (
    <Carta
      formato={formato}
      tono="protagonista"
      padding="var(--sel-esito-pad)"
      gap="12px 28px"
      griglia="var(--sel-esito-griglia)"
      etichetta={t("selection.discard")}
    >
      <span className="al-sel__riga-5">
        <b className="al-sel__testo-13">{numero(d.frames)}</b>
        <span className="al-sel__colonna-11">
          <span className="al-sel__testo-14">{t("selection.discard.label")}</span>
          <span className="al-sel__testo-15">{det}</span>
        </span>
      </span>
      <span className="al-sel__colonna-12">
        <span className="al-sel__testo-15">{t("selection.remain")}</span>
        <span className="al-sel__testo-16">{resta}</span>
      </span>
      {!tel && (
        <span className="al-sel__riga-6">
          {annulla && !avanza && (
            <button type="button" onClick={annulla} className="al-bottone al-bottone--testo">
              {t("selection.undo")}
            </button>
          )}
          <button
            type="button"
            onClick={() => d.frames && !avanza && sposta()}
            aria-disabled={d.frames && !avanza ? "false" : "true"}
            className="al-bottone al-bottone--pieno"
          >
            {avanza ? t("selection.moving") : t("selection.move", { n: numero(d.frames) })}
          </button>
        </span>
      )}
    </Carta>
  )
}

// progress bar of frames being moved, done of total
export function Barra({ avanza }: { avanza: Avanzamento }) {
  return (
    <div className="al-sel__sposta" aria-live="polite">
      <span className="al-sel__sposta-testa">
        <b>{t("selection.progress", { n: numero(avanza.tot) })}</b>
        <span>
          {t("selection.progress.count", { fatti: numero(avanza.fatti), n: numero(avanza.tot) })}
        </span>
      </span>
      <span
        className="al-sel__sposta-barra"
        role="progressbar"
        aria-valuemin={0}
        aria-valuemax={avanza.tot}
        aria-valuenow={avanza.fatti}
        aria-label={t("selection.progress.aria")}
      >
        <span
          className="al-sel__sposta-pieno"
          style={{ width: `${((avanza.fatti / avanza.tot) * 100).toFixed(1)}%` }}
        />
      </span>
      <span className="al-sel__testo-8">{t("selection.progress.note")}</span>
    </div>
  )
}

// card of frames already in "scartate" by folder: bring back, or delete from disk
export function InScartate({
  vista,
  tel,
  riporta,
  elimina,
  formato,
}: {
  vista: Vista
  tel: boolean
  riporta: (ids: number[], cartelle: number) => void
  elimina: () => void
  formato: Formato
}) {
  const a = vista.aside
  return (
    <Carta
      formato={formato}
      padding="var(--sel-carta-pad)"
      gap={14}
      etichetta={t("selection.aside")}
    >
      <div className="al-sel__riga-7">
        <span className="al-sel__riga-31">
          <h2 className="al-sel__testo-17">{t("selection.aside")}</h2>
          <span className="al-sel__testo-34">
            {t("selection.aside.sub", {
              n: numero(a.frames),
              peso: peso(a.size_bytes),
              cartelle: cartelle(a.folders.length),
            })}
          </span>
        </span>
        {!tel && (
          <div className="al-sel__riga-32">
            <button
              type="button"
              onClick={() => riporta(a.frame_ids, a.folders.length)}
              className="al-bottone al-bottone--contorno al-bottone--piccolo"
            >
              {t("selection.aside.returnAll")}
            </button>
            <button
              type="button"
              onClick={elimina}
              className="al-bottone al-bottone--pericolo al-bottone--piccolo"
            >
              {t("selection.aside.delete")}
            </button>
          </div>
        )}
      </div>
      {a.folders.map((d) => (
        <div key={d.path ?? d.frame_ids.join()} className="al-sel__riga-33">
          <span className="al-sel__colonna-18">
            <span className="al-sel__testo-35">{d.path ?? ""}</span>
            <span className="al-sel__testo-36">
              {t("selection.aside.from", {
                n: numero(d.frames),
                peso: peso(d.size_bytes),
                da: d.came_from ?? "",
              })}
            </span>
          </span>
          {!tel && (
            <button
              type="button"
              onClick={() => riporta(d.frame_ids, 1)}
              className="al-bottone al-bottone--tenue al-bottone--piccolo"
            >
              {t("selection.aside.return")}
            </button>
          )}
        </div>
      ))}
      <span className="al-sel__testo-25">{t("selection.aside.note")}</span>
    </Carta>
  )
}

// dialog confirming the move of the frames to discard into "scartate"
export function ChiediSposta({
  vista,
  ok,
  chiudi,
  formato,
}: {
  vista: Vista
  ok: () => void
  chiudi: () => void
  formato: Formato
}) {
  const d = vista.discard
  return (
    <Finestra
      titolo={t("selection.moveAsk.title", { n: numero(d.frames) })}
      sottotitolo={t("selection.moveAsk.sub", {
        n: numero(d.frames),
        peso: peso(d.size_bytes),
        cartelle: cartelle(d.folders.length),
      })}
      larghezza="media"
      formato={formato}
      onChiudi={chiudi}
    >
      <p className="al-finestra__testo al-sel__testo-41">{t("selection.moveAsk.text")}</p>
      <div className="al-sel__colonna-21">
        {d.folders.map((x) => (
          <div key={x.path ?? x.frame_ids.join()} className="al-sel__riga-41">
            <span className="al-sel__colonna-12">
              <span className="al-sel__testo-35">{x.path ?? ""}</span>
              <span className="al-sel__testo-36">{`\u2192 ${x.to ?? ""}`}</span>
            </span>
            <span className="al-sel__testo-42">
              {t("selection.moveAsk.frames", { n: numero(x.frames), peso: peso(x.size_bytes) })}
            </span>
          </div>
        ))}
      </div>
      <div className="al-finestra__gesti">
        <button type="button" onClick={chiudi} className="al-bottone al-bottone--contorno">
          {t("selection.moveAsk.cancel")}
        </button>
        <button type="button" onClick={ok} className="al-bottone al-bottone--pieno">
          {t("selection.moveAsk.ok", { n: numero(d.frames) })}
        </button>
      </div>
    </Finestra>
  )
}

// dialog confirming deletion from disk of the set-aside frames, per the backend's plan
export function ChiediElimina({
  piano,
  cambiato,
  ok,
  chiudi,
  formato,
}: {
  piano: Piano
  cambiato: boolean
  ok: () => void
  chiudi: () => void
  formato: Formato
}) {
  const n = piano.frames.length
  const senza = piano.forever
  const tutti = senza === n
  const sub = t(
    piano.folders.length === 1 ? "selection.deleteAsk.sub.one" : "selection.deleteAsk.sub.many",
    { n: numero(n), peso: peso(piano.size_bytes), c: numero(piano.folders.length) },
  )
  const testo = tutti
    ? t("selection.deleteAsk.forever")
    : senza
      ? t("selection.deleteAsk.mixed", { n: numero(senza) })
      : t("selection.deleteAsk.trash")
  const okL = tutti
    ? t("selection.deleteAsk.ok.forever")
    : senza
      ? t("selection.deleteAsk.ok.mixed", { n: numero(senza) })
      : t("selection.deleteAsk.ok.trash")
  return (
    <Finestra
      titolo={t(tutti ? "selection.deleteAsk.forever.title" : "selection.deleteAsk.trash.title", {
        n: numero(n),
      })}
      {...(tutti || senza ? { segno: "!" as const } : {})}
      sottotitolo={sub}
      larghezza="media"
      formato={formato}
      onChiudi={chiudi}
    >
      {cambiato && (
        <p className="al-sel__testo-43" aria-live="assertive">
          {t("selection.why.trash_changed")}
        </p>
      )}
      <p className="al-sel__testo-43">{testo}</p>
      <div className="al-sel__colonna-21">
        {piano.folders.map((x) => (
          <div key={x.path} className="al-sel__riga-41">
            <span className="al-sel__blocco-25">{x.path}</span>
            <span className="al-sel__testo-42">
              {t(x.trash ? "selection.deleteAsk.inTrash" : "selection.deleteAsk.noTrash", {
                n: numero(x.frames),
                peso: peso(x.size_bytes),
              })}
            </span>
          </div>
        ))}
      </div>
      <p className="al-finestra__testo al-sel__testo-41">{t("selection.deleteAsk.only")}</p>
      <div className="al-finestra__gesti">
        <button type="button" onClick={chiudi} className="al-bottone al-bottone--contorno">
          {t("selection.moveAsk.cancel")}
        </button>
        <button
          type="button"
          onClick={ok}
          className={
            tutti || senza ? "al-bottone al-bottone--pericolo" : "al-bottone al-bottone--pieno"
          }
        >
          {okL}
        </button>
      </div>
    </Finestra>
  )
}

// the frame selection's last file message as a notice block, or nothing
export function Avvisi({ messaggio, formato }: { messaggio: Messaggio | null; formato: Formato }) {
  if (!messaggio) return null
  return (
    // Avviso announces itself: a status around it would be read twice
    <>
      <Avviso
        tipo="blocco"
        formato={formato}
        segno={messaggio.segno}
        titolo={messaggio.titolo}
        {...(messaggio.testo ? { testo: messaggio.testo } : {})}
        {...(messaggio.azione && messaggio.onAzione
          ? { azione: messaggio.azione, onAzione: messaggio.onAzione }
          : {})}
      />
    </>
  )
}

// toolbar of selected frames: how many, their actions, and clear selection
export function BarraSelezione({
  n,
  azioni,
  togli,
}: {
  n: number
  azioni: { l: string; on: () => void; pieno?: boolean }[]
  togli: () => void
}) {
  return (
    <div className="al-sel__riga-34" role="toolbar" aria-label={t("selection.bar")}>
      <b className="al-sel__testo-37">
        {t(n === 1 ? "selection.bar.one" : "selection.bar.many", { n: numero(n) })}
      </b>
      {azioni.map((a) => (
        <button
          key={a.l}
          type="button"
          onClick={a.on}
          className={
            a.pieno
              ? "al-bottone al-bottone--piccolo al-sel__sb al-sel__sb--acceso"
              : "al-bottone al-bottone--piccolo al-sel__sb"
          }
        >
          {a.l}
        </button>
      ))}
      <button
        type="button"
        onClick={togli}
        aria-label={t("selection.bar.clear")}
        className="al-bottone al-bottone--piccolo al-bottone--icona"
      >
        {"\u00d7"}
      </button>
    </div>
  )
}
