import { Suspense, useCallback, useState } from "react"
import { Link, useLocation } from "react-router"

import { ImpostazioniBackup } from "./Backup"
import { Avviso } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { useFormato } from "./componenti/formato"
import { Pagina } from "./componenti/Pagina"
import { RigaElenco } from "./componenti/RigaElenco"
import { NOMI_MODO } from "./componenti/SceltaTema"
import { Tema, sceltaDa } from "./componenti/Tema"
import { useSiti } from "./api/siti"
import { Generale, SalvataggioFallito } from "./ImpostazioniGenerale"
import { Scansioni } from "./ImpostazioniScansioni"
import { Servizi } from "./ImpostazioniServizi"
import { numero, t, maiuscola, minuscola } from "./i18n"
import { type Sezione, sezioniAperte } from "./pagine"
import { pigra } from "./pigra"
import { usePreferenze } from "./preferenze"

// Downloaded when opened; Generale, Scansioni, Servizi and Backup stay, the frame imports them.
const Cartelle = pigra(() => import("./ImpostazioniCartelle"), "Cartelle")
// Moon settings section, loaded when opened.
const Luna = pigra(() => import("./ImpostazioniLuna"), "Luna")
// Planner settings section, loaded when opened.
const Planner = pigra(() => import("./ImpostazioniPlanner"), "Planner")
// N.I.N.A. settings section, loaded when opened.
const Nina = pigra(() => import("./ImpostazioniNina"), "Nina")
// Notifications settings section, loaded when opened.
const Notifiche = pigra(() => import("./ImpostazioniNotifiche"), "Notifiche")
// Access settings section, loaded when opened.
const Accesso = pigra(() => import("./ImpostazioniAccesso"), "Accesso")
// Weather settings section, loaded when opened.
const Meteo = pigra(() => import("./ImpostazioniMeteo"), "Meteo")
// Plate solver settings section, loaded when opened.
const Riconoscitore = pigra(() => import("./ImpostazioniRiconoscitore"), "Riconoscitore")
// Frame selection settings section, loaded when opened.
const SelezioneDeiFrame = pigra(() => import("./ImpostazioniSelezione"), "SelezioneDeiFrame")
// Credits section, loaded when opened.
const Crediti = pigra(() => import("./ImpostazioniCrediti"), "Crediti")
// Sites settings section, loaded when opened.
const Siti = pigra(() => import("./ImpostazioniSiti"), "Siti")
// Site pills and "Add site" of the Sites section, loaded when opened.
const PilloleSiti = pigra(() => import("./ImpostazioniSiti"), "PilloleSiti")

/**
 * **Impostazioni** (tavola v82): one section at a time, under tabs on the desktop and from an
 * index on the phone.
 *
 * - **Every section has its own address** (`/impostazioni/<key>`, the board's keys): back
 *   works and the link can be sent. A section without `elemento` does not exist.
 * - **The page's address** opens Generale on the desktop, the index on the phone.
 */
export const SEZIONI: readonly Sezione[] = [
  {
    a: "/impostazioni/generale",
    chiave: "settings.general",
    sotto: "settings.general.sub",
    elemento: (
      <Tema>
        <Generale />
      </Tema>
    ),
  },
  {
    a: "/impostazioni/siti",
    chiave: "ui.word.sites",
    sotto: "settings.site.sub",
    elemento: <Siti />,
    testa: <PilloleSiti />,
  },
  {
    a: "/impostazioni/cartelle",
    chiave: "settings.folders",
    sotto: "settings.folders.sub",
    elemento: <Cartelle />,
  },
  {
    a: "/impostazioni/meteo",
    chiave: "nav.weather",
    sotto: "settings.weather.sub",
    elemento: <Meteo />,
  },
  {
    a: "/impostazioni/astap",
    chiave: "settings.solver",
    sotto: "ui.stage.identify",
    elemento: <Riconoscitore />,
  },
  {
    a: "/impostazioni/luna",
    chiave: "ui.word.moon",
    sotto: "settings.moon.sub",
    elemento: <Luna />,
  },
  {
    a: "/impostazioni/planner",
    chiave: "nav.planner",
    sotto: "settings.planner.index",
    elemento: <Planner />,
  },
  {
    a: "/impostazioni/selezione",
    chiave: "nav.selection",
    sotto: "settings.selection.sub",
    elemento: <SelezioneDeiFrame />,
  },
  {
    a: "/impostazioni/nina",
    chiave: "settings.nina",
    sotto: "settings.nina.sub",
    elemento: <Nina />,
  },
  {
    a: "/impostazioni/notifiche",
    chiave: "settings.notifications",
    sotto: "settings.notifications.sub",
    elemento: <Notifiche />,
  },
  {
    a: "/impostazioni/accesso",
    chiave: "settings.access",
    sotto: "settings.access.sub",
    elemento: <Accesso />,
  },
  {
    a: "/impostazioni/servizi",
    chiave: "settings.services",
    sotto: "settings.services.sub",
    elemento: <Servizi />,
  },
  {
    a: "/impostazioni/scansioni",
    chiave: "settings.readings",
    sotto: "settings.readings.sub",
    elemento: <Scansioni />,
  },
  {
    a: "/impostazioni/backup",
    chiave: "settings.backup",
    sotto: "settings.backup.sub",
    elemento: <ImpostazioniBackup />,
  },
  {
    a: "/impostazioni/crediti",
    chiave: "settings.credits",
    sotto: "settings.credits.sub",
    elemento: <Crediti />,
  },
]

// Settings page: one section at a time, tabs on desktop, an index of sections on phone.
export function Impostazioni() {
  const formato = useFormato()
  const tel = formato === "telefono"
  const dove = useLocation()
  const aperte = sezioniAperte(SEZIONI)
  const trovata = aperte.find((s) => s.a === dove.pathname)
  const qui = trovata ?? aperte[0]
  // a failed write: its retry, for the page's notice
  const [riprova, setRiprova] = useState<(() => void) | null>(null)
  // null: a write went through, and the notice of an older one is no longer true
  const fallito = useCallback((f: (() => void) | null) => setRiprova(() => f), [])
  if (!qui) return null
  const indice = tel && trovata === undefined

  const avviso = riprova && (
    <Avviso
      tipo="riga"
      formato={formato}
      segno="!"
      titolo={t("settings.saveFailed")}
      azione={t("action.retry")}
      onAzione={() => {
        setRiprova(null)
        riprova()
      }}
    />
  )
  // [T] v139 1-20: one sheet, the new one, on both forms (phone: v76 rules until step 48)
  return (
    <Pagina formato={formato}>
      <Tema foglio="nuovo">
        <SalvataggioFallito.Provider value={fallito}>
          {tel ? (
            <div className="al-colonna al-spazio-4">
              {avviso}
              {indice ? (
                <Indice sezioni={aperte} search={dove.search} />
              ) : (
                <>
                  <Link
                    className="al-bottone al-bottone--testo al-bottone--a-filo al-bottone--a-sinistra"
                    to={{ pathname: "/impostazioni", search: dove.search }}
                  >
                    {`\u2190 ${t("nav.settings")}`}
                  </Link>
                  <span className="al-colonna al-spazio-1">
                    <span className="al-testo al-testo--titolo-grande al-testo--forte">
                      {maiuscola(t(qui.chiave))}
                    </span>
                    {qui.sotto && (
                      <span className="al-testo al-testo--piccolo al-testo--tenue">
                        {minuscola(t(qui.sotto))}
                      </span>
                    )}
                  </span>
                  <Suspense>{qui.elemento}</Suspense>
                </>
              )}
            </div>
          ) : (
            <div className="al-comune__griglia-3">
              {avviso && <div className="al-imp__tutta">{avviso}</div>}
              <div className="al-imp__riga-1">
                <span className="al-riga al-riga--base al-spazio-4">
                  <span className="al-testo al-testo--titolo-grande al-testo--forte al-solo-voce">
                    {t("nav.settings")}
                  </span>
                </span>
                <Suspense>{qui.testa}</Suspense>
              </div>
              <div
                role="tablist"
                aria-label={t("review.index")}
                className="al-scelta al-scelta--sottili al-imp__blocco-3"
              >
                {aperte.map((s) => (
                  <Link
                    key={s.a}
                    to={{ pathname: s.a, search: dove.search }}
                    role="tab"
                    aria-selected={s.a === qui.a ? "true" : "false"}
                    className="al-scelta__voce"
                  >
                    {maiuscola(t(s.chiave))}
                  </Link>
                ))}
              </div>
              <Suspense>{qui.elemento}</Suspense>
            </div>
          )}
        </SalvataggioFallito.Provider>
      </Tema>
    </Pagina>
  )
}

/** The phone's first screen: every section with its line, Generale and Siti with what they hold
 *  (tavola `RIAS`). */
function Indice({ sezioni, search }: { sezioni: readonly Sezione[]; search: string }) {
  const riassunti = useRiassunti()
  return (
    <Carta formato="telefono" etichetta={t("review.index")}>
      <div className="al-colonna" role="list">
        {sezioni.map((s) => (
          <div key={s.a} role="listitem">
            <RigaElenco
              a={`${s.a}${search}`}
              titolo={maiuscola(t(s.chiave))}
              info={riassunti[s.a] ?? (s.sotto ? minuscola(t(s.sotto)) : "")}
            />
          </div>
        ))}
      </div>
    </Carta>
  )
}

// One-line summary per settings section for the phone index: name and theme, sites and home.
function useRiassunti(): Record<string, string> {
  const valori = usePreferenze().data?.values
  const siti = useSiti().data?.items
  const fuori: Record<string, string> = {}
  if (valori) {
    const modo = t(
      NOMI_MODO[sceltaDa(valori.theme_mode, valori.theme_accent).modo],
    ).toLocaleLowerCase()
    const nome = String(valori.user_name ?? "").trim()
    fuori["/impostazioni/generale"] = nome
      ? t("settings.index.general", { nome, modo })
      : t("settings.index.general.noname", { modo })
  }
  if (siti && siti.length > 0) {
    const casa = siti.find((s) => s.is_default)
    const n = numero(siti.length)
    fuori["/impostazioni/siti"] = casa
      ? t("settings.index.sites", { n, sito: casa.name })
      : t("settings.index.sites.nohome", { n })
  }
  return fuori
}
