import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { type ReactNode, useState } from "react"
import { BrowserRouter, Link, Route, Routes, useLocation } from "react-router"

import { api } from "./api/client"
import { chiaveDelTelefono, tieniLaChiave } from "./abbinamento"
import { Avviso } from "./componenti/Avviso"
import { Tema, VesteSalvata, vesteDa } from "./componenti/Tema"
import { caricaLingua, t, usaLingua } from "./i18n"
import { LINGUA_SORGENTE } from "./i18n/lingue"
import { Notifiche } from "./ImpostazioniNotifiche"
import { possibilita } from "./notificheDelBrowser"
import { AvvioInAttesa, AvvioNonRisponde, CampoAvvio, Comando, Fondo } from "./PrimoAvvioCornice"
import { TorreDesktop } from "./Torre"

// Where the notifications' section is, the same address as in the whole app.
const NOTIFICHE = "/impostazioni/notifiche"
// Query key of what the phone dresses with.
const CASA = ["phones", "home"] as const

/** The call was refused because the key opens nothing: never paired, or turned off. */
class NonAbbinato extends Error {}

/**
 * AstroLog on a **paired phone** (ADR 0056), served from the https address of a desktop: the
 * control tower and the notifications, nothing else. Without a key it asks for the code. On the
 * NAS a phone opens the whole app instead. `onTutto`: with a password set, the way to the rest.
 */
export function AppAbbinata({ onTutto }: { onTutto?: () => void }) {
  const cache = useQueryClient()
  const casa = useQuery({
    queryKey: CASA,
    queryFn: async () => {
      if (chiaveDelTelefono() === null) throw new NonAbbinato()
      const { data, error, response } = await api.GET("/api/v1/phones/home")
      if (response.status === 401) throw new NonAbbinato("off")
      if (error) throw new Error(t("state.unreachable"))
      const lingua = await caricaLingua(data.language)
      return { ...data, lingua }
    },
    retry: false,
    staleTime: Infinity,
  })
  const lingua = usaLingua(casa.data?.lingua ?? LINGUA_SORGENTE)
  let corpo: ReactNode
  if (casa.data) corpo = <LePagine onTutto={onTutto} />
  else if (casa.isPending) corpo = <AvvioInAttesa />
  else if (casa.error instanceof NonAbbinato)
    corpo = (
      <Abbina
        spento={casa.error.message === "off"}
        onTutto={onTutto}
        onAbbinato={() => void cache.resetQueries({ queryKey: CASA })}
      />
    )
  else corpo = <AvvioNonRisponde onRiprova={() => void casa.refetch()} />
  return (
    <VesteSalvata veste={vesteDa("scuro", casa.data?.theme_accent)}>
      <BrowserRouter key={lingua}>
        <Tema foglio="nuovo">{corpo}</Tema>
      </BrowserRouter>
    </VesteSalvata>
  )
}

/** To the page that asks for name and password; nothing where none is set. */
function Tutto({ onTutto }: { onTutto: (() => void) | undefined }) {
  if (!onTutto) return null
  return (
    <button type="button" className="al-bottone al-bottone--testo" onClick={onTutto}>
      {t("login.whole")}
    </button>
  )
}

/** The two pages and the way from one to the other. */
function LePagine({ onTutto }: { onTutto: (() => void) | undefined }) {
  const notifiche = useLocation().pathname === NOTIFICHE
  return (
    <Fondo formato="telefono">
      <div className="al-avvio__contenitore al-colonna al-spazio-5">
        <nav className="al-riga al-a-capo al-spazio-3" aria-label={t("phone.nav")}>
          <Voce a="/" qui={!notifiche} nome={t("nav.tower")} />
          <Voce a={NOTIFICHE} qui={notifiche} nome={t("settings.notifications")} />
          <Tutto onTutto={onTutto} />
        </nav>
        <main>
          <Routes>
            <Route path={NOTIFICHE} element={<Notifiche />} />
            <Route path="*" element={<TorreDesktop />} />
          </Routes>
        </main>
      </div>
    </Fondo>
  )
}

/** A page's button in the bar: full on the page that is open. */
function Voce({ a, qui, nome }: { a: string; qui: boolean; nome: string }) {
  return (
    <Link
      to={a}
      className={qui ? "al-bottone al-bottone--pieno" : "al-bottone al-bottone--contorno"}
      aria-current={qui ? "page" : undefined}
    >
      {nome}
    </Link>
  )
}

/** The code shown on the computer, typed once. On an iPhone's tab first the Home screen: the app
 *  there keeps its own key, and only it receives notifications. */
function Abbina({
  spento,
  onAbbinato,
  onTutto,
}: {
  spento: boolean
  onAbbinato: () => void
  onTutto: (() => void) | undefined
}) {
  const [codice, setCodice] = useState("")
  const manda = useMutation({
    mutationFn: async (code: string) => {
      const { data, error, response } = await api.POST("/api/v1/phones/pair", { body: { code } })
      if (error)
        throw new Error(t(response.status === 403 ? "phone.pair.wrong" : "state.unreachable"))
      return data.key
    },
    onSuccess: (chiave) => {
      tieniLaChiave(chiave)
      onAbbinato()
    },
  })
  const prima = possibilita() === "da-aggiungere"
  return (
    <Fondo formato="telefono">
      <main className="al-avvio__contenitore al-colonna al-spazio-5">
        <h1 className="al-titolo-pagina">{t("phone.pair")}</h1>
        {spento && <Avviso tipo="riga" segno="!" titolo={t("phone.pair.off")} />}
        {prima ? (
          <p className="al-testo al-testo--testo">{t("phone.pair.home")}</p>
        ) : (
          <form
            className="al-colonna al-spazio-4"
            onSubmit={(e) => {
              e.preventDefault()
              if (codice.trim()) manda.mutate(codice)
            }}
          >
            <p className="al-testo al-testo--testo">{t("phone.pair.how")}</p>
            <CampoAvvio
              id="codice"
              etichetta={t("phone.pair.code")}
              valore={codice}
              onScrivi={setCodice}
              errore={manda.error?.message}
              dopo={
                <Comando
                  testo={t("phone.pair.do")}
                  verso="pieno"
                  spento={!codice.trim()}
                  occupato={manda.isPending ? t("phone.pair.going") : undefined}
                  onClick={() => manda.mutate(codice)}
                />
              }
            />
          </form>
        )}
        <Tutto onTutto={onTutto} />
      </main>
    </Fondo>
  )
}
