import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import { api } from "./api/client"
import type { components } from "./api/schema"
import { Avviso, NonDisponibile } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { Copia } from "./componenti/Copia"
import { useFormato } from "./componenti/formato"
import { Testa } from "./ImpostazioniScansioni"
import { fa, giorno, orario, t } from "./i18n"

// Answer of `/settings/phones`: whether pairing is needed here, and the phones.
type Telefoni = components["schemas"]["PhonesOut"]
// A paired phone.
type Telefono = components["schemas"]["Phone"]

// Query key of the paired phones.
const TELEFONI = ["settings", "phones"] as const
// How often the open card reads them: with a code on screen the phone appears by itself.
const OGNI_MS = 3_000

/** A browser's name as the lists write it: "Safari su iPhone", or what of it is known. */
export function nomeDelBrowser(d: { browser: string | null; system: string | null }): string {
  if (d.browser && d.system)
    return t("settings.notifications.device", { b: d.browser, s: d.system })
  return d.browser ?? d.system ?? t("settings.notifications.device.unknown")
}

/**
 * Impostazioni > Notifiche, **Telefoni** (ADR 0056): the code that pairs one, and the paired ones,
 * each turned off by itself. On the NAS there is nothing to pair.
 */
export function CartaTelefoni() {
  const formato = useFormato()
  const cache = useQueryClient()
  const codice = useMutation({
    mutationFn: async () => {
      const { data, error } = await api.POST("/api/v1/settings/phones/code")
      if (error) throw new Error(t("settings.saveFailed"))
      return data
    },
  })
  const letto = useQuery({
    queryKey: TELEFONI,
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/settings/phones")
      if (error) throw new Error(t("settings.phones.unavailable"))
      return data
    },
    refetchInterval: codice.data ? OGNI_MS : false,
  })
  const togli = useMutation({
    mutationFn: async (phone_id: number) => {
      const { error } = await api.DELETE("/api/v1/settings/phones/{phone_id}", {
        params: { path: { phone_id } },
      })
      if (error) throw new Error(t("settings.saveFailed"))
    },
    // its notifications go with it
    onSettled: () =>
      Promise.all([
        cache.invalidateQueries({ queryKey: TELEFONI }),
        cache.invalidateQueries({ queryKey: ["notifications"] }),
      ]),
  })
  const nome = t("settings.phones")
  if (letto.isError)
    return (
      <NonDisponibile
        tipo="blocco"
        formato={formato}
        titolo={t("settings.phones.unavailable")}
        riprova={() => void letto.refetch()}
      />
    )
  if (!letto.data) return null
  const errore = codice.error ?? togli.error
  return (
    <Carta formato={formato} gap="s-4" etichetta={nome}>
      <Testa titolo={nome}>
        {letto.data.pairs && (
          <button
            type="button"
            className="al-bottone al-bottone--contorno"
            disabled={codice.isPending}
            onClick={() => codice.mutate()}
          >
            {t(codice.data ? "settings.phones.again" : "settings.phones.pair")}
          </button>
        )}
      </Testa>
      {errore && <Avviso tipo="riga" formato={formato} segno="!" titolo={errore.message} />}
      <p className="al-testo al-testo--testo">
        {t(letto.data.pairs ? "settings.phones.how" : "settings.phones.nas")}
      </p>
      <IlComando porta={letto.data.proxy_port} />
      {codice.data && <IlCodice c={codice.data} />}
      <Righe telefoni={letto.data.phones} onTogli={(id) => togli.mutate(id)} />
    </Carta>
  )
}

/** The code to type on the phone, large, and until when it is good. */
function IlCodice({ c }: { c: components["schemas"]["PairingCode"] }) {
  return (
    <div className="al-tessera al-tessera--fissa al-spazio-3" aria-live="polite">
      <b className="al-testo al-testo--titolo-grande al-testo--forte">{c.code}</b>
      <span className="al-testo al-testo--piccolo al-testo--tenue">
        {t("settings.phones.code", { ora: orario(c.expires_at) })}
      </span>
    </div>
  )
}

/** What gives AstroLog its https address, ready to copy; nothing where there is no port for it. */
function IlComando({ porta }: { porta: number | null }) {
  if (porta === null) return null
  const comando = `tailscale serve --bg ${porta}`
  return (
    <div className="al-imp-riga al-separato al-testo al-testo--testo al-imp__nina-blocco-1">
      <span className="al-testo--tenue">{t("settings.phones.command")}</span>
      <span className="al-imp-valore">
        <code className="al-imp-chiave">{comando}</code>
        <Copia testo={comando} aria={t("settings.phones.command.copy")} />
      </span>
    </div>
  )
}

/** A row for each phone: its name, since when, when it was heard, and Togli. */
function Righe(p: { telefoni: Telefoni["phones"]; onTogli: (id: number) => void }) {
  return p.telefoni.map((x: Telefono) => {
    const nome = nomeDelBrowser(x)
    return (
      <RigaCollegato
        key={x.id}
        nome={nome}
        sentito={
          x.heard_at === null
            ? t("settings.phones.never")
            : t("settings.nina.pc.heard", { q: fa(x.heard_at) })
        }
        da={t("settings.phones.since", { d: giorno(x.added_at) })}
        togli={t("settings.notifications.remove")}
        aria={t("settings.phones.remove.aria", { n: nome })}
        onTogli={() => p.onTogli(x.id)}
      />
    )
  })
}

/** A device with a way in of its own: its name, when it was heard, since when, and the way out. */
export function RigaCollegato(p: {
  nome: string
  sentito: string
  da: string
  togli: string
  aria: string | undefined
  onTogli: () => void
}) {
  return (
    <div className="al-imp-riga al-separato al-testo al-testo--testo al-imp__nina-blocco-1">
      <span className="al-testo--tenue">{p.nome}</span>
      <span className="al-imp-valore al-imp__nina-blocco-1">
        <span className="al-colonna al-riducibile">
          <span>{p.sentito}</span>
          <span className="al-testo al-testo--piccolo al-testo--tenue">{p.da}</span>
        </span>
        <span className="al-riga al-riga--estesa al-spazio-2 al-a-destra">
          <button
            type="button"
            className="al-bottone al-bottone--testo"
            aria-label={p.aria}
            onClick={p.onTogli}
          >
            {p.togli}
          </button>
        </span>
      </span>
    </div>
  )
}
