import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import { api } from "./api/client"
import type { components } from "./api/schema"
import { Avviso, NonDisponibile } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { useFormato } from "./componenti/formato"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { useScriviImpostazioni } from "./ImpostazioniGenerale"
import { Sezione, Testa } from "./ImpostazioniScansioni"
import { CartaTelefoni, nomeDelBrowser } from "./ImpostazioniTelefoni"
import { suTelefono } from "./abbinamento"
import { type Chiave, giorno, t } from "./i18n"
import { type Possibilita, iscrivi, iscrizione, possibilita } from "./notificheDelBrowser"
import { usePreferenze } from "./preferenze"

// Answer of `/notifications`: the key to subscribe with and the devices.
type Elenco = components["schemas"]["NotificationsOut"]
// A browser that receives them.
type Dispositivo = components["schemas"]["PushDevice"]
// How a try went for a device.
type Prova = components["schemas"]["Tried"]

// Query key of the section.
const NOTIFICHE = ["notifications"] as const
// Query key of this browser's own subscription.
const QUI = ["notifications", "here"] as const

// Why this browser cannot receive them, in words.
const PERCHE_NO: Record<Exclude<Possibilita, "si">, Chiave> = {
  insicuro: "settings.notifications.insecure",
  "da-aggiungere": "settings.notifications.iphone",
  assente: "settings.notifications.absent",
  negato: "settings.notifications.denied",
}
// How the try went, beside the device; one that is gone has no row left.
const ESITI: Record<Exclude<Prova["outcome"], "gone">, Chiave> = {
  sent: "settings.notifications.try.sent",
  refused: "settings.notifications.try.refused",
  unreachable: "settings.notifications.try.unreachable",
}

/** Turns on this browser, takes a device off, sends the try. */
function useScriviNotifiche(chiave: string | undefined) {
  const cache = useQueryClient()
  const dopo = { onSettled: () => cache.invalidateQueries({ queryKey: NOTIFICHE }) }
  const accendi = useMutation({
    mutationFn: async () => {
      const iscritto = await iscrivi(chiave ?? "").catch(() => {
        throw new Error(t("settings.notifications.failed.subscribe"))
      })
      if (iscritto === null) return // the user said no: the card says it
      const { error, response } = await api.POST("/api/v1/notifications/devices", {
        body: iscritto,
      })
      if (error)
        throw new Error(
          t(response.status === 422 ? "settings.notifications.unknown" : "settings.saveFailed"),
        )
    },
    ...dopo,
  })
  const togli = useMutation({
    mutationFn: async ({ id, qui }: { id: number; qui: boolean }) => {
      const { error } = await api.DELETE("/api/v1/notifications/devices/{device_id}", {
        params: { path: { device_id: id } },
      })
      if (error) throw new Error(t("settings.saveFailed"))
      if (qui) await (await iscrizione())?.unsubscribe()
    },
    ...dopo,
  })
  const prova = useMutation({
    mutationFn: async () => {
      const { data, error } = await api.POST("/api/v1/notifications/test")
      if (error) throw new Error(t("settings.notifications.try.failed"))
      return data.tried
    },
    ...dopo,
  })
  return { accendi, togli, prova }
}

/**
 * Impostazioni > **Notifiche** (notifiche.md par. 3): this browser, the devices that receive
 * them, and a try, since no browser says whether the system then shows them.
 */
export function Notifiche() {
  const formato = useFormato()
  const letto = useQuery({
    queryKey: NOTIFICHE,
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/notifications")
      if (error) throw new Error(t("settings.notifications.unavailable"))
      return data
    },
  })
  const qui = useQuery({
    queryKey: QUI,
    queryFn: async () => (await iscrizione())?.endpoint ?? null,
  })
  const scrivi = useScriviNotifiche(letto.data?.public_key)
  if (letto.isError)
    return (
      <NonDisponibile
        tipo="blocco"
        formato={formato}
        titolo={t("settings.notifications.unavailable")}
        riprova={() => void letto.refetch()}
      />
    )
  if (!letto.data || qui.isPending) return null
  const mio = letto.data.devices.find((d) => qui.data?.endsWith(d.endpoint_end))
  return (
    <Sezione>
      <QuestoDispositivo mio={mio} scrivi={scrivi} />
      <Dispositivi n={letto.data} mio={mio} scrivi={scrivi} />
      {!suTelefono() && (
        <>
          <CartaTelefoni />
          <Avvisi />
        </>
      )}
    </Sezione>
  )
}

// A switch: the setting that holds it, its name and what it tells.
type Interruttore = { impostazione: string; nome: Chiave; cosa: Chiave }

// Every switch there is an alert for, by the page it speaks of.
const INTERRUTTORI: readonly { sezione: Chiave; voci: readonly Interruttore[] }[] = [
  {
    sezione: "settings.notifications.nina",
    voci: [
      {
        impostazione: "notify_nina",
        nome: "settings.notifications.nina.name",
        cosa: "settings.notifications.nina.what",
      },
    ],
  },
  {
    sezione: "nav.archive",
    voci: [
      {
        impostazione: "notify_scan",
        nome: "settings.notifications.scan",
        cosa: "settings.notifications.scan.what",
      },
      {
        impostazione: "notify_scan_failed",
        nome: "settings.notifications.scan_failed",
        cosa: "settings.notifications.scan_failed.what",
      },
      {
        impostazione: "notify_lost",
        nome: "settings.notifications.lost",
        cosa: "settings.notifications.lost.what",
      },
    ],
  },
  {
    sezione: "nav.weather",
    voci: [
      {
        impostazione: "notify_night",
        nome: "settings.notifications.night",
        cosa: "settings.notifications.night.what",
      },
    ],
  },
  {
    sezione: "nav.projects",
    voci: [
      {
        impostazione: "notify_goal",
        nome: "settings.notifications.goal",
        cosa: "settings.notifications.goal.what",
      },
      {
        impostazione: "notify_season",
        nome: "settings.notifications.season",
        cosa: "settings.notifications.season.what",
      },
    ],
  },
  {
    sezione: "nav.research",
    voci: [
      {
        impostazione: "notify_tonight",
        nome: "settings.notifications.tonight",
        cosa: "settings.notifications.tonight.what",
      },
      {
        impostazione: "notify_neo",
        nome: "settings.notifications.neo",
        cosa: "settings.notifications.neo.what",
      },
      {
        impostazione: "notify_comet",
        nome: "settings.notifications.comet",
        cosa: "settings.notifications.comet.what",
      },
      {
        impostazione: "notify_supernova",
        nome: "settings.notifications.supernova",
        cosa: "settings.notifications.supernova.what",
      },
      {
        impostazione: "notify_campaign",
        nome: "settings.notifications.campaign",
        cosa: "settings.notifications.campaign.what",
      },
      {
        impostazione: "notify_followed",
        nome: "settings.notifications.followed",
        cosa: "settings.notifications.followed.what",
      },
      {
        impostazione: "notify_measures",
        nome: "settings.notifications.measures",
        cosa: "settings.notifications.measures.what",
      },
      {
        impostazione: "notify_mpec",
        nome: "settings.notifications.mpec",
        cosa: "settings.notifications.mpec.what",
      },
    ],
  },
  {
    sezione: "settings.notifications.system",
    voci: [
      {
        impostazione: "notify_backup",
        nome: "settings.notifications.backup",
        cosa: "settings.notifications.backup.what",
      },
      {
        impostazione: "notify_key",
        nome: "settings.notifications.key",
        cosa: "settings.notifications.key.what",
      },
      {
        impostazione: "notify_disk",
        nome: "settings.notifications.disk",
        cosa: "settings.notifications.disk.what",
      },
    ],
  },
]

/** What the devices are told, a switch each; it counts for all of them. */
function Avvisi() {
  const formato = useFormato()
  const valori = usePreferenze().data?.values
  const nome = t("settings.notifications.what")
  if (!valori) return null
  return (
    <Carta formato={formato} gap="s-4" etichetta={nome}>
      <Testa titolo={nome} />
      {INTERRUTTORI.map(({ sezione, voci }) => (
        <section key={sezione} aria-label={t(sezione)} className="al-colonna al-spazio-3">
          <span className="al-testo al-testo--testo al-testo--tenue">{t(sezione)}</span>
          {voci.map((i) => (
            <RigaAvviso key={i.impostazione} i={i} acceso={valori[i.impostazione] !== 0} />
          ))}
        </section>
      ))}
    </Carta>
  )
}

/** One alert: its switch, and what it tells. */
function RigaAvviso({ i, acceso }: { i: Interruttore; acceso: boolean }) {
  const formato = useFormato()
  const scrivi = useScriviImpostazioni()
  return (
    <div className="al-colonna al-spazio-2">
      <PillolaScelta
        forma="interruttore"
        formato={formato}
        opzioni={[
          {
            l: t(i.nome),
            sel: acceso,
            no: scrivi.isPending,
            on: () => scrivi.mutate({ [i.impostazione]: acceso ? 0 : 1 }),
          },
        ]}
      />
      <span className="al-testo al-testo--piccolo al-testo--tenue">{t(i.cosa)}</span>
    </div>
  )
}

// What the two cards of the devices write with.
type Scrivi = ReturnType<typeof useScriviNotifiche>

/** This browser: on, off, or why it cannot. */
function QuestoDispositivo({ mio, scrivi }: { mio: Dispositivo | undefined; scrivi: Scrivi }) {
  const formato = useFormato()
  const puo = possibilita()
  const { accendi, togli } = scrivi
  const nome = t("settings.notifications.here")
  return (
    <Carta formato={formato} gap="s-4" etichetta={nome}>
      <Testa titolo={nome}>
        {puo === "si" && (
          <button
            type="button"
            className={mio ? "al-bottone al-bottone--testo" : "al-bottone al-bottone--pieno"}
            disabled={accendi.isPending || togli.isPending}
            onClick={() => (mio ? togli.mutate({ id: mio.id, qui: true }) : accendi.mutate())}
          >
            {t(mio ? "settings.notifications.off" : "settings.notifications.on")}
          </button>
        )}
      </Testa>
      <p className="al-testo al-testo--testo">
        {puo !== "si"
          ? t(PERCHE_NO[puo])
          : t(mio ? "settings.notifications.here.on" : "settings.notifications.here.off")}
      </p>
      {accendi.error && (
        <Avviso tipo="riga" formato={formato} segno="!" titolo={accendi.error.message} />
      )}
      <p className="al-testo al-testo--piccolo al-testo--tenue">
        {t("settings.notifications.running")}
      </p>
    </Carta>
  )
}

/** Every device, how the last try went for each, and where to look when nothing shows. */
function Dispositivi(p: { n: Elenco; mio: Dispositivo | undefined; scrivi: Scrivi }) {
  const formato = useFormato()
  const { togli, prova } = p.scrivi
  const nome = t("settings.notifications.devices")
  const errore = togli.error ?? prova.error
  return (
    <Carta formato={formato} gap="s-4" etichetta={nome}>
      <Testa titolo={nome}>
        {p.n.devices.length > 0 && (
          <button
            type="button"
            className="al-bottone al-bottone--contorno"
            disabled={prova.isPending}
            onClick={() => prova.mutate()}
          >
            {t(prova.isPending ? "settings.notifications.try.going" : "settings.notifications.try")}
          </button>
        )}
      </Testa>
      {errore && <Avviso tipo="riga" formato={formato} segno="!" titolo={errore.message} />}
      {p.n.devices.length === 0 && (
        <p className="al-testo al-testo--testo">{t("settings.notifications.none")}</p>
      )}
      {p.n.devices.map((d) => (
        <RigaDispositivo
          key={d.id}
          d={d}
          qui={d.id === p.mio?.id}
          esito={prova.data?.find((x) => x.id === d.id)?.outcome}
          onTogli={() => togli.mutate({ id: d.id, qui: d.id === p.mio?.id })}
        />
      ))}
      {prova.data && <DopoLaProva prove={prova.data} />}
    </Carta>
  )
}

/** Under the devices after a try: who was gone, and where to look when nothing shows. */
function DopoLaProva({ prove }: { prove: readonly Prova[] }) {
  const formato = useFormato()
  const persi = prove.filter((x) => x.outcome === "gone").length
  return (
    <>
      {persi > 0 && (
        <Avviso
          tipo="riga"
          formato={formato}
          segno="!"
          titolo={t("settings.notifications.try.gone", { n: persi })}
        />
      )}
      {prove.some((x) => x.outcome === "sent") && (
        <p className="al-testo al-testo--piccolo al-testo--tenue">
          {t("settings.notifications.try.where")}
        </p>
      )}
    </>
  )
}

/** A device: its browser and system, since when, how the try went, and Togli. */
function RigaDispositivo(p: {
  d: Dispositivo
  qui: boolean
  esito: Prova["outcome"] | undefined
  onTogli: () => void
}) {
  const nome = nomeDelBrowser(p.d)
  const da = t("settings.notifications.since", { d: giorno(p.d.added_at) })
  return (
    <div className="al-imp-riga al-separato al-testo al-testo--testo al-imp__nina-blocco-1">
      <span className="al-testo--tenue">{nome}</span>
      <span className="al-imp-valore al-imp__nina-blocco-1">
        <span className="al-colonna al-riducibile">
          <span>{p.qui ? t("settings.notifications.here") : da}</span>
          {p.qui && <span className="al-testo al-testo--piccolo al-testo--tenue">{da}</span>}
          {p.esito && p.esito !== "gone" && (
            <span className="al-testo al-testo--piccolo" aria-live="polite">
              {t(ESITI[p.esito])}
            </span>
          )}
        </span>
        <span className="al-riga al-riga--estesa al-spazio-2 al-a-destra">
          <button
            type="button"
            className="al-bottone al-bottone--testo"
            aria-label={t("settings.notifications.remove.aria", { n: nome })}
            onClick={p.onTogli}
          >
            {t("settings.notifications.remove")}
          </button>
        </span>
      </span>
    </div>
  )
}
