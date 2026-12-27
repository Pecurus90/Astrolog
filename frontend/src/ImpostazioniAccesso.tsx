import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { useState } from "react"

import { api } from "./api/client"
import type { components } from "./api/schema"
import { AvvisoHttp, CampoPassword, motivoAccesso } from "./CampiAccesso"
import { Avviso, NonDisponibile } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { useFormato } from "./componenti/formato"
import { Sezione, Testa } from "./ImpostazioniScansioni"
import { nomeDelBrowser, RigaCollegato } from "./ImpostazioniTelefoni"
import { ripetiIscrizione } from "./notificheDelBrowser"
import { CampoAvvio } from "./PrimoAvvioCornice"
import { fa, giorno, t } from "./i18n"

// Answer of `/settings/access`: whether a password is set, and who is in.
type Stato = components["schemas"]["AccessOut"]
// A device that entered.
type Dispositivo = components["schemas"]["EnteredDevice"]

// Query key of the section.
const ACCESSO = ["settings", "access"] as const

/** The section's answer, or its refusal in words. */
async function sezione(
  risposta: Promise<{ data?: Stato; error?: { detail?: unknown } }>,
): Promise<Stato> {
  const { data, error } = await risposta
  if (data === undefined) throw new Error(motivoAccesso(error ?? {}) ?? t("settings.saveFailed"))
  return data
}

/** What the section writes: every answer is the whole section again. */
function useScriviAccesso(onFatto: () => void) {
  const cache = useQueryClient()
  const scritto = (dati: Stato) => {
    cache.setQueryData(ACCESSO, dati)
    // N.I.N.A.'s card says whether the plugin wants its key; a device out takes its notifications
    void cache.invalidateQueries({ queryKey: ["settings", "nina", "computers"] })
    void cache.invalidateQueries({ queryKey: ["notifications"] })
  }
  const conPassword = {
    onSuccess: (dati: Stato) => {
      scritto(dati)
      onFatto()
    },
  }
  const imposta = useMutation({
    mutationFn: async (body: components["schemas"]["AccessIn"]) => {
      const dati = await sezione(api.PUT("/api/v1/settings/access", { body }))
      // on the NAS this device is in from now on: its notifications go with it
      if (dati.devices.some((d) => d.is_this)) await ripetiIscrizione().catch(() => undefined)
      return dati
    },
    ...conPassword,
  })
  const spegni = useMutation({
    mutationFn: (current: string) =>
      sezione(api.POST("/api/v1/settings/access/off", { body: { current } })),
    ...conPassword,
  })
  const scollega = useMutation({
    mutationFn: (device_id: number) =>
      sezione(
        api.DELETE("/api/v1/settings/access/devices/{device_id}", {
          params: { path: { device_id } },
        }),
      ),
    onSuccess: scritto,
  })
  const scollegaTutti = useMutation({
    mutationFn: () => sezione(api.POST("/api/v1/settings/access/devices/clear")),
    onSuccess: scritto,
  })
  const esci = useMutation({
    mutationFn: async () => {
      const { error } = await api.POST("/api/v1/logout")
      if (error) throw new Error(t("settings.saveFailed"))
    },
    onSuccess: () => window.location.assign("/"),
  })
  return { imposta, spegni, scollega, scollegaTutti, esci }
}

/**
 * Impostazioni > **Accesso** (ADR 0058): the name and password that open AstroLog from another
 * device, and the devices that used them, each taken off by itself.
 */
export function Accesso() {
  const formato = useFormato()
  const letto = useQuery({
    queryKey: ACCESSO,
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/settings/access")
      if (error) throw new Error(t("settings.access.unavailable"))
      return data
    },
  })
  if (letto.isError)
    return (
      <NonDisponibile
        tipo="blocco"
        formato={formato}
        titolo={t("settings.access.unavailable")}
        riprova={() => void letto.refetch()}
      />
    )
  return letto.data ? <Carte s={letto.data} /> : null
}

/** The password's card, with the form that is open, and the devices' once one is set. */
function Carte({ s }: { s: Stato }) {
  const formato = useFormato()
  const [aperto, setAperto] = useState<"imposta" | "spegni" | null>(null)
  const chiudi = () => setAperto(null)
  const scrivi = useScriviAccesso(chiudi)
  const apri = (cosa: "imposta" | "spegni") => {
    scrivi.imposta.reset()
    scrivi.spegni.reset()
    setAperto(cosa)
  }
  return (
    <Sezione>
      <Carta formato={formato} gap="s-4" etichetta={t("settings.access.title")}>
        <Testa
          titolo={t("settings.access.title")}
          sotto={s.on ? t("settings.access.on") : undefined}
        >
          {!s.on && aperto === null && (
            <button
              type="button"
              className="al-bottone al-bottone--pieno"
              onClick={() => apri("imposta")}
            >
              {t("settings.access.set")}
            </button>
          )}
        </Testa>
        {s.on ? <Impostato s={s} onFa={apri} /> : <NonImpostato s={s} />}
        {aperto === "imposta" && <Modulo s={s} imposta={scrivi.imposta} onAnnulla={chiudi} />}
        {aperto === "spegni" && <Togli s={s} spegni={scrivi.spegni} onAnnulla={chiudi} />}
      </Carta>
      {s.on && <Dispositivi s={s} scrivi={scrivi} />}
    </Sezione>
  )
}

/** What a password opens, and what is open without. */
function NonImpostato({ s }: { s: Stato }) {
  return (
    <>
      <p className="al-testo al-testo--testo">
        {t(s.everywhere ? "settings.access.what.nas" : "settings.access.what")}
      </p>
      <p className="al-testo al-testo--piccolo al-testo--tenue">
        {t(s.everywhere ? "settings.access.before.nas" : "settings.access.before")}
      </p>
    </>
  )
}

/** The name in force and its gestures; what the plugin wants now, and a door shut by the tries. */
function Impostato({ s, onFa }: { s: Stato; onFa: (cosa: "imposta" | "spegni") => void }) {
  const formato = useFormato()
  return (
    <>
      {s.closed && (
        <Avviso
          formato={formato}
          segno="!"
          titolo={t("settings.access.shut")}
          testo={t("settings.access.shut.text")}
        />
      )}
      {s.plugin_needs_key && (
        <Avviso
          formato={formato}
          segno="?"
          titolo={t("settings.access.nina")}
          testo={t("settings.access.nina.text")}
          azione={t("ui.word.open")}
          a="/impostazioni/nina"
        />
      )}
      <div className="al-imp-riga al-separato al-testo al-testo--testo al-imp__nina-blocco-1">
        <span className="al-testo--tenue">{t("login.user")}</span>
        <span className="al-imp-valore al-imp__nina-blocco-1">
          <span className="al-riducibile">{s.user}</span>
          <span className="al-riga al-riga--estesa al-a-capo al-spazio-2 al-a-destra">
            <button
              type="button"
              className="al-bottone al-bottone--testo"
              onClick={() => onFa("imposta")}
            >
              {t("settings.access.change")}
            </button>
            <button
              type="button"
              className="al-bottone al-bottone--testo"
              aria-label={t("settings.access.off.aria")}
              onClick={() => onFa("spegni")}
            >
              {t("settings.notifications.remove")}
            </button>
          </span>
        </span>
      </div>
      {s.everywhere && (
        <p className="al-testo al-testo--piccolo al-testo--tenue">{t("settings.access.note")}</p>
      )}
    </>
  )
}

/** The gestures at a form's foot: do it, or leave it. */
function Gesti(p: { fai: string; pronto: boolean; onAnnulla: () => void }) {
  return (
    <div className="al-riga al-a-capo al-spazio-3">
      <button type="submit" className="al-bottone al-bottone--pieno" disabled={!p.pronto}>
        {p.fai}
      </button>
      <button type="button" className="al-bottone al-bottone--testo" onClick={p.onAnnulla}>
        {t("action.cancel")}
      </button>
    </div>
  )
}

/** The new name and password; the one of now where it is asked. */
function Modulo(p: {
  s: Stato
  imposta: ReturnType<typeof useScriviAccesso>["imposta"]
  onAnnulla: () => void
}) {
  const [utente, setUtente] = useState(p.s.user)
  const [password, setPassword] = useState("")
  const [attuale, setAttuale] = useState("")
  const pronto =
    utente.trim() !== "" &&
    password !== "" &&
    (attuale !== "" || !p.s.asks_current) &&
    !p.imposta.isPending
  return (
    <form
      className="al-colonna al-spazio-4"
      onSubmit={(e) => {
        e.preventDefault()
        if (pronto) p.imposta.mutate({ user: utente, password, current: attuale })
      }}
    >
      <AvvisoHttp />
      <CampoAvvio
        id="accesso-utente"
        completa="username"
        etichetta={t("login.user")}
        valore={utente}
        onScrivi={setUtente}
      />
      {p.s.asks_current && (
        <CampoPassword
          id="accesso-attuale"
          etichetta={t("settings.access.current")}
          valore={attuale}
          onScrivi={setAttuale}
        />
      )}
      <CampoPassword
        id="accesso-nuova"
        nuova
        etichetta={t(p.s.on ? "settings.access.new" : "login.password")}
        valore={password}
        onScrivi={setPassword}
        errore={p.imposta.error?.message}
        aiuto={t("settings.access.rule")}
      />
      {p.s.on && (
        <p className="al-testo al-testo--piccolo al-testo--tenue">{t("settings.access.others")}</p>
      )}
      <Gesti fai={t("action.save")} pronto={pronto} onAnnulla={p.onAnnulla} />
    </form>
  )
}

/** Taking the password off asks first: what closes, or opens, with it. */
function Togli(p: {
  s: Stato
  spegni: ReturnType<typeof useScriviAccesso>["spegni"]
  onAnnulla: () => void
}) {
  const [attuale, setAttuale] = useState("")
  const errore = p.spegni.error?.message
  const pronto = (attuale !== "" || !p.s.asks_current) && !p.spegni.isPending
  return (
    <form
      className="al-tessera al-tessera--incerta al-tessera--fissa al-spazio-3"
      onSubmit={(e) => {
        e.preventDefault()
        if (pronto) p.spegni.mutate(attuale)
      }}
    >
      <span className="al-testo al-testo--testo">
        {t(p.s.everywhere ? "settings.access.off.ask.nas" : "settings.access.off.ask")}
      </span>
      {p.s.asks_current ? (
        <CampoPassword
          id="accesso-togli"
          etichetta={t("settings.access.current")}
          valore={attuale}
          onScrivi={setAttuale}
          errore={errore}
        />
      ) : (
        errore && <Avviso tipo="riga" segno="!" titolo={errore} />
      )}
      <Gesti fai={t("settings.access.off")} pronto={pronto} onAnnulla={p.onAnnulla} />
    </form>
  )
}

/** The devices that entered, the last used first. */
function Dispositivi({ s, scrivi }: { s: Stato; scrivi: ReturnType<typeof useScriviAccesso> }) {
  const formato = useFormato()
  const errore = scrivi.scollega.error ?? scrivi.scollegaTutti.error ?? scrivi.esci.error
  const qui = s.devices.some((d) => d.is_this)
  return (
    <Carta formato={formato} gap="s-4" etichetta={t("settings.access.devices")}>
      <Testa titolo={t("settings.access.devices")}>
        {s.devices.length > (qui ? 1 : 0) && (
          <button
            type="button"
            className="al-bottone al-bottone--contorno"
            disabled={scrivi.scollegaTutti.isPending}
            onClick={() => scrivi.scollegaTutti.mutate()}
          >
            {t(qui ? "settings.access.clear.others" : "settings.access.clear")}
          </button>
        )}
      </Testa>
      {errore && <Avviso tipo="riga" formato={formato} segno="!" titolo={errore.message} />}
      {s.devices.length === 0 && (
        <p className="al-testo al-testo--testo al-testo--tenue">{t("settings.access.none")}</p>
      )}
      {s.devices.map((d) => (
        <RigaDispositivo
          key={d.id}
          d={d}
          onTogli={() => (d.is_this ? scrivi.esci.mutate() : scrivi.scollega.mutate(d.id))}
        />
      ))}
    </Carta>
  )
}

/** A device: when it was used, since when it is in, and the way out. */
function RigaDispositivo({ d, onTogli }: { d: Dispositivo; onTogli: () => void }) {
  const nome = nomeDelBrowser(d)
  return (
    <RigaCollegato
      nome={nome}
      sentito={
        d.is_this
          ? t("settings.notifications.here")
          : t("settings.access.used", { q: fa(d.used_at) })
      }
      da={t("settings.access.since", { d: giorno(d.entered_at) })}
      togli={t(d.is_this ? "settings.access.exit" : "settings.access.remove")}
      aria={d.is_this ? undefined : t("settings.access.remove.aria", { n: nome })}
      onTogli={onTogli}
    />
  )
}
