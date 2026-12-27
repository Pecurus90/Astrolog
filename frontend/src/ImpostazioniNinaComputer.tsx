import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { useState } from "react"

import { api } from "./api/client"
import type { components } from "./api/schema"
import { Avviso, NonDisponibile } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { Copia } from "./componenti/Copia"
import { useFormato } from "./componenti/formato"
import { Testa } from "./ImpostazioniScansioni"
import { type Chiave, fa, giorno, t } from "./i18n"

// Answer of `/settings/nina/computers`: the plugin's address and every computer with N.I.N.A.
type Collegamento = components["schemas"]["NinaLink"]
// One computer with N.I.N.A.
type Computer = components["schemas"]["NinaComputer"]
// A key just made, whole this once.
type ChiaveNuova = components["schemas"]["ComputerKey"]

// Query key of the computers with the plugin.
const COMPUTER = ["settings", "nina", "computers"] as const
// The longest name the backend takes.
const NOME_MAX = 60
// How many characters of a key tell it apart, as the backend's `key_end`.
const FINE = 4

/** What a write does after: the card reads again, a new key is shown whole. */
function useScriviComputer(onChiave: (c: ChiaveNuova) => void) {
  const cache = useQueryClient()
  const dopo = { onSettled: () => cache.invalidateQueries({ queryKey: COMPUTER }) }
  const aggiungi = useMutation({
    mutationFn: async (name: string) => {
      const { data, error, response } = await api.POST("/api/v1/settings/nina/computers", {
        body: { name },
      })
      if (error)
        throw new Error(
          t(response.status === 409 ? "settings.nina.pc.taken" : "settings.saveFailed"),
        )
      return data
    },
    onSuccess: onChiave,
    ...dopo,
  })
  const rinnova = useMutation({
    mutationFn: async (computer_id: number) => {
      const { data, error } = await api.POST("/api/v1/settings/nina/computers/{computer_id}/key", {
        params: { path: { computer_id } },
      })
      if (error) throw new Error(t("settings.saveFailed"))
      return data
    },
    onSuccess: onChiave,
    ...dopo,
  })
  const accendi = useMutation({
    mutationFn: async ({ id, on }: { id: number; on: boolean }) => {
      const { error } = await api.PATCH("/api/v1/settings/nina/computers/{computer_id}", {
        params: { path: { computer_id: id } },
        body: { on },
      })
      if (error) throw new Error(t("settings.saveFailed"))
    },
    ...dopo,
  })
  return { aggiungi, rinnova, accendi }
}

/**
 * "Computer col plugin" (tavola v99 `SezioneServizi`): where the plugin calls, and one key for
 * each computer with N.I.N.A., whole only when made.
 */
export function CartaComputer() {
  const formato = useFormato()
  const [nuova, setNuova] = useState<ChiaveNuova | null>(null)
  const [aggiunge, setAggiunge] = useState(false)
  const scrivi = useScriviComputer((c) => {
    setNuova(c)
    setAggiunge(false)
  })
  const letto = useQuery({
    queryKey: COMPUTER,
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/settings/nina/computers")
      if (error) throw new Error(t("settings.nina.pc.failed"))
      return data
    },
  })
  const errore = scrivi.aggiungi.error ?? scrivi.rinnova.error ?? scrivi.accendi.error
  const dati = letto.data
  return (
    <Carta formato={formato} gap="s-4" etichetta={t("settings.nina.pc")}>
      <Testa titolo={t("settings.nina.pc")}>
        {dati && !aggiunge && (
          <button
            type="button"
            className="al-bottone al-bottone--contorno"
            onClick={() => {
              setAggiunge(true)
              setNuova(null)
              scrivi.aggiungi.reset()
            }}
          >
            {t("settings.nina.pc.add")}
          </button>
        )}
      </Testa>
      {letto.isError && (
        <NonDisponibile
          tipo="blocco"
          formato={formato}
          titolo={t("settings.nina.pc.failed")}
          riprova={() => void letto.refetch()}
        />
      )}
      {aggiunge && (
        <NomeNuovo
          occupato={scrivi.aggiungi.isPending}
          onNome={(nome) => scrivi.aggiungi.mutate(nome)}
          onAnnulla={() => {
            setAggiunge(false)
            scrivi.aggiungi.reset()
          }}
        />
      )}
      {errore && <Avviso tipo="riga" formato={formato} segno="!" titolo={errore.message} />}
      {nuova && <ChiaveIntera c={nuova} onFatto={() => setNuova(null)} />}
      {dati && (
        <Righe
          c={dati}
          onRinnova={(id) => scrivi.rinnova.mutate(id)}
          onAccendi={(id, on) => scrivi.accendi.mutate({ id, on })}
        />
      )}
    </Carta>
  )
}

/** The address, a row for each computer, and the note on the key. */
function Righe(p: {
  c: Collegamento
  onRinnova: (id: number) => void
  onAccendi: (id: number, on: boolean) => void
}) {
  return (
    <>
      <Indirizzi c={p.c} />
      {p.c.computers.map((c) => (
        <RigaComputer
          key={c.id}
          c={c}
          onRinnova={() => p.onRinnova(c.id)}
          onAccendi={(on) => p.onAccendi(c.id, on)}
        />
      ))}
      <p className="al-testo al-testo--piccolo al-testo--tenue">
        {t(p.c.needs_key ? "settings.nina.pc.note" : "settings.nina.pc.note.nas")}
      </p>
    </>
  )
}

// Label of an address by the network it is reached from.
const RETI: Record<components["schemas"]["Network"], Chiave> = {
  home: "settings.nina.pc.address",
  other: "settings.nina.pc.address.other",
  tailscale: "settings.nina.pc.address.tailscale",
  here: "settings.nina.pc.address.here",
}

/** Where the plugin calls; on the NAS the address this page is open at. */
function Indirizzi({ c }: { c: Collegamento }) {
  const tutti = c.addresses.length
    ? c.addresses
    : [{ url: window.location.origin, network: "home" as const }]
  return tutti.map((a) => (
    <div
      key={a.url}
      className="al-imp-riga al-separato al-testo al-testo--testo al-imp__nina-blocco-1"
    >
      <span className="al-testo--tenue">{t(RETI[a.network])}</span>
      <span className="al-imp-valore">
        <code className="al-imp-chiave">{a.url}</code>
        <Copia testo={a.url} aria={t("settings.nina.pc.address.copy", { a: a.url })} />
      </span>
    </div>
  ))
}

/** The new computer's name; the key comes with it. */
function NomeNuovo(p: {
  occupato: boolean
  onNome: (nome: string) => void
  onAnnulla: () => void
}) {
  const [nome, setNome] = useState("")
  const pronto = nome.trim() !== "" && !p.occupato
  return (
    <form
      className="al-riga al-a-capo al-spazio-3"
      onSubmit={(e) => {
        e.preventDefault()
        if (pronto) p.onNome(nome.trim())
      }}
    >
      <input
        className="al-campo al-flessibile"
        aria-label={t("settings.nina.pc.name")}
        placeholder={t("settings.nina.pc.name.hint")}
        maxLength={NOME_MAX}
        autoComplete="off"
        autoFocus
        value={nome}
        onChange={(e) => setNome(e.target.value)}
      />
      <button type="submit" className="al-bottone al-bottone--pieno" disabled={!pronto}>
        {t("settings.nina.pc.create")}
      </button>
      <button type="button" className="al-bottone al-bottone--testo" onClick={p.onAnnulla}>
        {t("action.cancel")}
      </button>
    </form>
  )
}

/** The key, whole this once. */
function ChiaveIntera({ c, onFatto }: { c: ChiaveNuova; onFatto: () => void }) {
  return (
    <div className="al-tessera al-tessera--fissa al-spazio-3" aria-live="polite">
      <b className="al-testo al-testo--testo al-testo--forte">
        {t("settings.nina.pc.key.of", { n: c.name })}
      </b>
      <span className="al-riga al-a-capo al-spazio-3">
        <code className="al-imp-chiave">{c.key}</code>
        <Copia testo={c.key} aria={t("settings.nina.pc.key.copy", { n: c.name })} />
      </span>
      <span className="al-testo al-testo--piccolo al-testo--tenue">
        {t("settings.nina.pc.key.once", { fine: c.key.slice(-FINE) })}
      </span>
      <span className="al-riga">
        <button type="button" className="al-bottone al-bottone--testo" onClick={onFatto}>
          {t("settings.nina.pc.key.done")}
        </button>
      </span>
    </div>
  )
}

/** A computer: when it was heard, what it plans, its key's end; a new key and off ask first. */
function RigaComputer({
  c,
  onRinnova,
  onAccendi,
}: {
  c: Computer
  onRinnova: () => void
  onAccendi: (on: boolean) => void
}) {
  const [chiede, setChiede] = useState<"nuova" | "spegni" | null>(null)
  const spento = c.off_at !== null
  const sentito = spento
    ? t("settings.nina.pc.off.since", { d: giorno(c.off_at as string) })
    : c.heard_at === null
      ? t("settings.nina.pc.never")
      : t("settings.nina.pc.heard", { q: fa(c.heard_at) })
  const uso =
    c.setup === null
      ? t("settings.nina.pc.unused")
      : [c.setup, c.site].filter(Boolean).join(" \u{00b7} ")
  const fai = () => {
    if (chiede === "nuova") onRinnova()
    else onAccendi(false)
    setChiede(null)
  }
  return (
    <>
      <div
        className="al-imp-riga al-separato al-testo al-testo--testo al-imp__nina-blocco-1"
        data-spento={spento}
      >
        <span className="al-testo--tenue">{c.name}</span>
        <span className="al-imp-valore al-imp__nina-blocco-1">
          <span className="al-colonna al-riducibile">
            <span>{sentito}</span>
            <span className="al-testo al-testo--piccolo al-testo--tenue">
              {uso} {"\u{00b7}"} {t("settings.nina.pc.key")}{" "}
              <span className="al-imp-chiave">{`\u{2026}${c.key_end}`}</span>
              {spento && t("settings.nina.pc.key.dead")}
            </span>
          </span>
          <span className="al-riga al-riga--estesa al-spazio-2 al-a-destra">
            <button
              type="button"
              className="al-bottone al-bottone--contorno"
              aria-label={t("settings.nina.pc.renew.aria", { n: c.name })}
              onClick={() => setChiede("nuova")}
            >
              {t("settings.nina.pc.renew")}
            </button>
            <button
              type="button"
              className="al-bottone al-bottone--testo"
              aria-label={t(spento ? "settings.nina.pc.on.aria" : "settings.nina.pc.off.aria", {
                n: c.name,
              })}
              onClick={() => (spento ? onAccendi(true) : setChiede("spegni"))}
            >
              {t(spento ? "settings.nina.pc.on" : "settings.nina.pc.off")}
            </button>
          </span>
        </span>
      </div>
      {chiede && (
        <span className="al-tessera al-tessera--incerta al-tessera--fissa al-spazio-3 al-testo al-testo--piccolo">
          <span>
            {t(chiede === "nuova" ? "settings.nina.pc.renew.ask" : "settings.nina.pc.off.ask", {
              n: c.name,
            })}
          </span>
          <span className="al-riga al-a-capo al-spazio-3">
            <button type="button" className="al-bottone al-bottone--pieno" onClick={fai}>
              {t(chiede === "nuova" ? "settings.nina.pc.renew.do" : "settings.nina.pc.off")}
            </button>
            <button
              type="button"
              className="al-bottone al-bottone--testo"
              onClick={() => setChiede(null)}
            >
              {t("action.cancel")}
            </button>
          </span>
        </span>
      )}
    </>
  )
}
