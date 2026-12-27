import { useMutation, useQuery } from "@tanstack/react-query"
import { type ReactNode, Suspense, useState } from "react"
import { BrowserRouter } from "react-router"

import { chiaveDelTelefono, suTelefono } from "./abbinamento"
import { api } from "./api/client"
import { App } from "./App"
import { AvvisoHttp, CampoPassword, motivoAccesso } from "./CampiAccesso"
import { Carta } from "./componenti/Carta"
import { useFormato } from "./componenti/formato"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { Tema, VesteSalvata, vesteDa } from "./componenti/Tema"
import { caricaLingua, t, usaLingua } from "./i18n"
import { LINGUA_SORGENTE } from "./i18n/lingue"
import { ripetiIscrizione } from "./notificheDelBrowser"
import { pigra } from "./pigra"
import { apriTutto, porta } from "./porta"
import { AvvioInAttesa, AvvioNonRisponde, CampoAvvio, Fondo } from "./PrimoAvvioCornice"

// The paired phone's two pages, out of the download of who asks for the password.
const AppAbbinata = pigra(() => import("./AppAbbinata"), "AppAbbinata")

/** Whether this device is in, and what the page dresses with; no password set, no question. */
function useLogin() {
  return useQuery({
    queryKey: ["login"],
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/login")
      if (error) throw new Error(t("state.unreachable"))
      // the page came from a link elsewhere, without the cookie: this call has it
      if (data.entered) apriTutto()
      return { ...data, lingua: await caricaLingua(data.language) }
    },
    enabled: porta() === "login",
    retry: false,
    staleTime: Infinity,
  })
}

/**
 * AstroLog from another device (ADR 0058): name and password, then the whole app. A phone already
 * paired keeps its two pages, and from there may ask for the rest.
 */
export function Ingresso() {
  const [dentro, setDentro] = useState(false)
  const [telefono, setTelefono] = useState(() => chiaveDelTelefono() !== null)
  const letto = useLogin()
  const lingua = usaLingua(letto.data?.lingua ?? LINGUA_SORGENTE)
  if (dentro || letto.data?.entered) return <App />
  if (telefono)
    return (
      <Suspense>
        <AppAbbinata onTutto={() => setTelefono(false)} />
      </Suspense>
    )
  const entrato = () => {
    apriTutto()
    setDentro(true)
  }
  return (
    <VesteSalvata veste={vesteDa("scuro", letto.data?.theme_accent)}>
      <BrowserRouter key={lingua}>
        <Tema foglio="nuovo">
          {letto.data ? (
            <Accedi
              onDentro={entrato}
              onTelefono={suTelefono() ? () => setTelefono(true) : undefined}
            />
          ) : (
            <PrimaDiChiedere caduto={letto.isError} onRiprova={() => void letto.refetch()} />
          )}
        </Tema>
      </BrowserRouter>
    </VesteSalvata>
  )
}

/** No form yet: nothing to ask, no answer, or still waiting for one. */
function PrimaDiChiedere(p: { caduto: boolean; onRiprova: () => void }) {
  if (porta() === "closed") return <Chiuso />
  return p.caduto ? <AvvioNonRisponde onRiprova={p.onRiprova} /> : <AvvioInAttesa />
}

/** The page of who is out: one card, in the first start's frame. */
function Cornice({ children }: { children: ReactNode }) {
  const formato = useFormato()
  return (
    <Fondo formato={formato}>
      <main className="al-avvio__contenitore">
        <div className="al-riga al-centra">
          <div className="al-finestra__pannello--stretta al-flessibile al-riducibile">
            <Carta formato={formato} etichetta="AstroLog">
              {children}
            </Carta>
          </div>
        </div>
      </main>
    </Fondo>
  )
}

/** No password is set: where to set it. */
function Chiuso() {
  return (
    <Cornice>
      <h1 className="al-testo al-testo--grande al-testo--forte">{t("login.closed")}</h1>
      <p className="al-testo al-testo--testo">{t("login.closed.text")}</p>
    </Cornice>
  )
}

/** Name and password, once for each device that stays. */
function Accedi(p: { onDentro: () => void; onTelefono: (() => void) | undefined }) {
  const [utente, setUtente] = useState("")
  const [password, setPassword] = useState("")
  const [resta, setResta] = useState(true)
  const entra = useMutation({
    mutationFn: async () => {
      const { error } = await api.POST("/api/v1/login", {
        body: { user: utente, password, stays: resta },
      })
      if (error) throw new Error(motivoAccesso(error) ?? t("state.unreachable"))
      // its notifications go with the new entrance; without them it is in all the same
      await ripetiIscrizione().catch(() => undefined)
    },
    onSuccess: p.onDentro,
  })
  const pronto = utente.trim() !== "" && password !== "" && !entra.isPending
  return (
    <Cornice>
      <form
        className="al-colonna al-spazio-5"
        onSubmit={(e) => {
          e.preventDefault()
          if (pronto) entra.mutate()
        }}
      >
        <h1 className="al-titolo-pagina">AstroLog</h1>
        <AvvisoHttp />
        <CampoAvvio
          id="utente"
          completa="username"
          etichetta={t("login.user")}
          valore={utente}
          onScrivi={setUtente}
        />
        <CampoPassword
          id="password"
          etichetta={t("login.password")}
          valore={password}
          onScrivi={setPassword}
          errore={entra.error?.message}
        />
        <PillolaScelta
          forma="interruttore"
          opzioni={[
            { l: t("login.stay"), sel: resta, titolo: t("login.stay"), on: () => setResta(!resta) },
          ]}
        />
        <p className="al-testo al-testo--piccolo al-testo--tenue">
          {t(resta ? "login.stay.text" : "login.stay.off")}
        </p>
        <button
          type="submit"
          className="al-bottone al-bottone--pieno al-bottone--blocco"
          disabled={!pronto}
        >
          {t(entra.isPending ? "login.going" : "login.do")}
        </button>
        {p.onTelefono && (
          <button
            type="button"
            className="al-bottone al-bottone--testo al-bottone--blocco"
            onClick={p.onTelefono}
          >
            {t("login.phone")}
          </button>
        )}
      </form>
    </Cornice>
  )
}
