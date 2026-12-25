import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { useState } from "react"

import { api } from "./api/client"
import type { components } from "./api/schema"
import { NonDisponibile } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { useFormato } from "./componenti/formato"
import { gesto } from "./componenti/gesto"
import { Pillola } from "./componenti/Pillola"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { DueCarteInAttesa } from "./ImpostazioniComune"
import { type Chiave, giorno, numero, orario, t } from "./i18n"
import { useScriviImpostazioni } from "./ImpostazioniGenerale"
import { Sezione, Testa } from "./ImpostazioniScansioni"
import { usePreferenze } from "./preferenze"

// How saving a service key went, for either service: ok, removed, refused, or a trouble.
type Esito =
  components["schemas"]["SkyKeyOut"]["status"] | components["schemas"]["MeteoblueKeyOut"]["status"]

// Where the keys are asked: addresses, not texts to translate (tavola `SezioneServizi`).
export const METEOBLUE = "https://www.meteoblue.com/it/weather-api"
// page where the light pollution map key is asked
const CIELO = "https://www.lightpollutionmap.info/"

// page where the AAVSO campaigns' key is asked
const CAMPAGNE = "https://targettool.aavso.org/TargetTool/api"

// Sign before the outcome of a service key check: accepted, refused, or a trouble.
const SEGNI: Record<Esito, string> = {
  ok: "\u2713",
  removed: "",
  refused: "\u2715",
  limited: "!",
  unreachable: "!",
  bad_answer: "!",
  spent_today: "!",
}

// An external service's card: its texts, where to get the key, how to send it, what rereads.
type Servizio = {
  nome: Chiave
  serve: Chiave
  senza: Chiave
  dove: string
  /** The settings key that carries the hint (`GET /settings`, never the key). */
  valore: "meteoblue_key" | "sky_service_key" | "campaigns_key"
  manda: (chiave: string) => Promise<Esito>
  /** What else reads the key and must read it again. */
  dopo: string[][]
}

// External services with a key: the weather's, the sites', the Ricerca's.
const SERVIZI: Servizio[] = [
  {
    nome: "settings.services.meteoblue",
    serve: "settings.services.meteoblue.what",
    senza: "settings.services.meteoblue.without",
    dove: METEOBLUE,
    valore: "meteoblue_key",
    manda: async (key) => {
      const { data, error } = await api.PUT("/api/v1/weather/meteoblue-key", { body: { key } })
      if (error) throw new Error(t("settings.services.sendFailed"))
      return data.status
    },
    dopo: [["weather"]],
  },
  {
    nome: "settings.services.sky",
    serve: "settings.services.sky.what",
    senza: "settings.services.sky.without",
    dove: CIELO,
    valore: "sky_service_key",
    manda: async (key) => {
      const { data, error } = await api.PUT("/api/v1/services/sky-key", { body: { key } })
      if (error) throw new Error(t("settings.services.sendFailed"))
      return data.status
    },
    dopo: [["sites"]],
  },
  {
    nome: "settings.services.aavso",
    serve: "settings.services.aavso.what",
    senza: "settings.services.aavso.without",
    dove: CAMPAGNE,
    valore: "campaigns_key",
    manda: async (key) => {
      const { data, error } = await api.PUT("/api/v1/research/campaigns-key", { body: { key } })
      if (error) throw new Error(t("settings.services.sendFailed"))
      return data.status
    },
    dopo: [["research"], ["plan"]],
  },
]

/**
 * **Servizi** (tavola Impostazioni v82, `SezioneServizi`): the services' keys in one place. A key
 * is tried before it is saved; only its end comes out. "Ultimo tentativo" and TNS stay out
 * (lista fissa 14/11): the row is simulated, and no page reads that key yet.
 */
export function Servizi() {
  const formato = useFormato()
  const preferenze = usePreferenze()
  return (
    <Sezione>
      {formato === "telefono" && (
        <p className="al-testo al-testo--testo al-testo--tenue">{t("settings.services.intro")}</p>
      )}
      {preferenze.isPending && <DueCarteInAttesa formato={formato} h="180px" />}
      {preferenze.isError && (
        <NonDisponibile
          tipo="blocco"
          formato={formato}
          titolo={t("settings.services.failed")}
          riprova={() => void preferenze.refetch()}
        />
      )}
      {preferenze.data &&
        SERVIZI.map((s) => (
          <CartaServizio
            key={s.valore}
            s={s}
            fine={(preferenze.data.values[s.valore] as string | null | undefined) ?? null}
          />
        ))}
      {preferenze.data && <CartaOrbite />}
    </Sezione>
  )
}

// A backend instant as "1 dic 2026, 03:10", in the viewer's zone.
const quando = (istante: string) => `${giorno(istante)}, ${orario(istante)}`

/**
 * **Orbite di comete e asteroidi** (tavola v139 `SezioneServizi`, passo 41.4): the `orbits_auto`
 * switch, the last download as `GET /orbits` wrote it, and Scarica ora (`POST /orbits/refresh`).
 */
function CartaOrbite() {
  const formato = useFormato()
  const cache = useQueryClient()
  const orbite = useQuery({
    queryKey: ["orbits"],
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/orbits")
      if (error) throw new Error(t("settings.orbits.unavailable"))
      return data
    },
  })
  const scrivi = useScriviImpostazioni(() => void cache.invalidateQueries({ queryKey: ["orbits"] }))
  const nome = t("settings.orbits")
  if (orbite.isError)
    return (
      <NonDisponibile
        tipo="blocco"
        formato={formato}
        titolo={t("settings.orbits.unavailable")}
        riprova={() => void orbite.refetch()}
      />
    )
  const o = orbite.data
  if (!o) return null
  return (
    <Carta formato={formato} gap="s-4" etichetta={nome}>
      <Testa titolo={nome}>
        <PillolaScelta
          forma="interruttore"
          formato={formato}
          opzioni={[
            {
              l: t(o.enabled ? "settings.orbits.on" : "settings.orbits.off"),
              sel: o.enabled,
              no: scrivi.isPending,
              titolo: nome,
              on: () => scrivi.mutate({ orbits_auto: o.enabled ? 0 : 1 }),
            },
          ]}
        />
      </Testa>
      {o.enabled ? (
        <OrbiteAccese o={o} />
      ) : (
        <p className="al-testo al-testo--piccolo al-testo--tenue">{t("settings.orbits.offNote")}</p>
      )}
      <p className="al-testo al-testo--piccolo al-testo--tenue">{o.source}</p>
    </Carta>
  )
}

// The orbits' state as `GET /orbits` answers it.
type Orbite = components["schemas"]["OrbitsOut"]

// What follows the pill of the last download: when, and the counts or since when the old stay.
function dopoLaPillola(o: Orbite): string {
  const prova = quando(o.attempted_at ?? "")
  if (o.status === "ok")
    return t("settings.orbits.counts", {
      quando: prova,
      comete: numero(o.comets),
      asteroidi: numero(o.asteroids),
    })
  if (!o.succeeded_at) return prova
  return t("settings.orbits.kept", { quando: prova, giorno: giorno(o.succeeded_at) })
}

// The row's label, pill outcome and word, by how the last download went (null: never).
const RIGA_ORBITE = {
  mai: { l: "settings.orbits.state", esito: "neutra", p: "settings.orbits.never" },
  ok: { l: "settings.orbits.last", esito: 0, p: "settings.orbits.ok" },
  no: { l: "settings.orbits.last", esito: 2, p: "settings.orbits.failed" },
} as const

// The Stato or Ultimo row with its pill, then the next download or the next try.
function UltimoScaricamento({ o }: { o: Orbite }) {
  const mai = o.status === null
  const ok = o.status === "ok"
  const r = RIGA_ORBITE[mai ? "mai" : ok ? "ok" : "no"]
  return (
    <>
      <div className="al-imp-riga al-separato al-testo al-testo--testo">
        <span className="al-testo--tenue">{t(r.l)}</span>
        <span className="al-imp-valore al-c-sezione-servizi__a-capo">
          <Pillola esito={r.esito} testo={t(r.p)} dimensione="piccola" />
          {!mai && (
            <span className="al-testo al-testo--piccolo al-testo--tenue">{dopoLaPillola(o)}</span>
          )}
        </span>
      </div>
      {!mai && o.next_at && (
        <p className="al-testo al-testo--piccolo al-testo--tenue">
          {t(ok ? "settings.orbits.next" : "settings.orbits.retry", { quando: quando(o.next_at) })}
        </p>
      )}
    </>
  )
}

// Switched on: the Stato or Ultimo row, the next download, and Scarica ora.
function OrbiteAccese({ o }: { o: Orbite }) {
  const cache = useQueryClient()
  const scarica = useMutation({
    mutationFn: async () => {
      const { error } = await api.POST("/api/v1/orbits/refresh")
      if (error) throw new Error(t("settings.orbits.sendFailed"))
    },
    onSuccess: () => cache.invalidateQueries({ queryKey: ["orbits"] }),
  })
  return (
    <>
      <UltimoScaricamento o={o} />
      <div>
        <a
          href="#"
          role="button"
          aria-disabled={scarica.isPending ? "true" : undefined}
          onClick={gesto(() => !scarica.isPending && scarica.mutate())}
          className="al-bottone al-bottone--contorno"
        >
          {t("settings.orbits.now")}
        </a>
      </div>
      {scarica.error && (
        <p className="al-testo al-testo--piccolo al-testo--tenue" aria-live="polite">
          {`${SEGNI.refused} ${scarica.error.message}`}
        </p>
      )}
    </>
  )
}

// Card of one service key: what it gives, where to get it, the key's end, change, remove, check.
function CartaServizio({ s, fine }: { s: Servizio; fine: string | null }) {
  const formato = useFormato()
  const cache = useQueryClient()
  const nome = t(s.nome)
  const [chiave, setChiave] = useState("")
  const [cambia, setCambia] = useState(false)
  const invia = useMutation({
    mutationFn: s.manda,
    onSuccess: async (esito) => {
      if (esito === "ok" || esito === "removed" || esito === "limited") {
        setChiave("")
        setCambia(false)
      }
      await cache.invalidateQueries({ queryKey: ["settings"] })
      for (const k of s.dopo) await cache.invalidateQueries({ queryKey: k })
    },
  })
  const campo = !fine || cambia
  const esito = invia.data
  return (
    <Carta formato={formato} gap="s-4" etichetta={nome}>
      <Testa titolo={nome} sotto={t(s.serve)}>
        <a
          href={s.dove}
          target="_blank"
          rel="noopener noreferrer"
          className="al-bottone al-bottone--testo"
        >
          {t("settings.services.where")}
        </a>
      </Testa>
      <div className="al-imp-riga al-separato al-testo al-testo--testo">
        <span className="al-testo--tenue">{t("settings.services.key")}</span>
        <span className="al-imp-valore">
          {fine && !cambia && (
            <>
              <span className="al-imp-chiave">{fine}</span>
              <a
                href="#"
                role="button"
                onClick={gesto(() => setCambia(true))}
                className="al-bottone al-bottone--contorno"
              >
                {t("action.change")}
              </a>
              <a
                href="#"
                role="button"
                aria-disabled={invia.isPending ? "true" : undefined}
                onClick={gesto(() => !invia.isPending && invia.mutate(""))}
                className="al-bottone al-bottone--testo"
              >
                {t("action.remove")}
              </a>
            </>
          )}
          {campo && (
            <>
              <input
                className="al-campo al-flessibile"
                aria-label={t("settings.services.aria", { servizio: nome })}
                placeholder={t("settings.services.paste")}
                autoComplete="off"
                spellCheck={false}
                value={chiave}
                onChange={(e) => setChiave(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && chiave.trim() && !invia.isPending) invia.mutate(chiave)
                }}
              />
              <a
                href="#"
                role="button"
                aria-disabled={invia.isPending || !chiave.trim() ? "true" : undefined}
                onClick={gesto(() => chiave.trim() && !invia.isPending && invia.mutate(chiave))}
                className="al-bottone al-bottone--pieno"
              >
                {t("action.check")}
              </a>
              {cambia && (
                <a
                  href="#"
                  role="button"
                  onClick={gesto(() => {
                    setCambia(false)
                    setChiave("")
                  })}
                  className="al-bottone al-bottone--testo"
                >
                  {t("action.cancel")}
                </a>
              )}
            </>
          )}
        </span>
      </div>
      {esito && (
        <p className="al-testo al-testo--piccolo al-testo--tenue" aria-live="polite">
          {[
            SEGNI[esito],
            esito === "limited"
              ? t("meteoblue.limited")
              : t(`settings.services.${esito}`, { servizio: nome }),
          ]
            .filter(Boolean)
            .join(" ")}
        </p>
      )}
      {invia.error && (
        <p className="al-testo al-testo--piccolo al-testo--tenue" aria-live="polite">
          {`${SEGNI.refused} ${invia.error.message}`}
        </p>
      )}
      {!fine && <p className="al-testo al-testo--piccolo al-testo--tenue">{t(s.senza)}</p>}
    </Carta>
  )
}
