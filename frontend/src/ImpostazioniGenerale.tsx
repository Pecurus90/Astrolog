import { useIsMutating, useMutation, useQueryClient } from "@tanstack/react-query"
import { createContext, useContext, useEffect, useState } from "react"

import { CartaImpostazioni } from "./ImpostazioniComune"
import { useFormato } from "./componenti/formato"
import { gesto } from "./componenti/gesto"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { SceltaTema } from "./componenti/SceltaTema"
import { type Formato, type ModoScelto, sceltaDa } from "./componenti/Tema"
import { api } from "./api/client"
import { t } from "./i18n"
import { LINGUE, NOMI_LINGUE } from "./i18n/lingue"
import { usePreferenze } from "./preferenze"

/** "Impostazione non salvata": a failed write hands its retry to the page's notice (tavola
 *  `salvaErr`). */
export const SalvataggioFallito = createContext<(riprova: (() => void) | null) => void>(() => {})

// Key of every settings write, so a gesture can see one already in flight
const SCRITTURA = ["settings", "write"]

/** One write of the settings, shared by every card of Generale: the answer replaces the cache, a
 *  failure goes to the page's notice with its retry. */
export function useScriviImpostazioni(dopo?: () => void) {
  const dati = useQueryClient()
  const fallito = useContext(SalvataggioFallito)
  const scrivi = useMutation({
    mutationKey: SCRITTURA,
    mutationFn: async (values: Record<string, string | number | null>) => {
      const { data, error } = await api.PATCH("/api/v1/settings", { body: { values } })
      if (error) throw new Error(t("settings.saveFailed"))
      return data
    },
    onSuccess: (data) => {
      dati.setQueryData(["settings"], data)
      fallito(null)
      dopo?.()
    },
    onError: (_e, values) => fallito(() => scrivi.mutate(values)),
  })
  return scrivi
}

/** The frame's mode gestures (tondo, Modo automatico): one write at a time; a failure stays
 *  until the saved mode changes, from here or from anywhere else. */
export function useScriviModo() {
  const scrivi = useScriviImpostazioni()
  const salvato = usePreferenze().data?.values.theme_mode
  const { reset } = scrivi
  useEffect(() => reset(), [salvato, reset])
  // one write of the settings in flight anywhere: two answers cannot land out of order
  const occupato = useIsMutating({ mutationKey: SCRITTURA }) > 0
  return {
    salva: (modo: ModoScelto) => !occupato && scrivi.mutate({ theme_mode: modo }),
    occupato,
    fallito: scrivi.isError,
  }
}

/**
 * **Generale** (tavola Impostazioni v82): the user's name, the language, the theme. The name
 * lives here too, because the first start does not reopen (Marco 21/10/2026, Issue #19).
 */
export function Generale() {
  const formato = useFormato()
  const tel = formato === "telefono"
  const preferenze = usePreferenze().data
  if (!preferenze) return null
  const valori = preferenze.values
  const salvato = String(valori.user_name ?? "")
  const tema = (
    <Tema
      formato={formato}
      modo={valori.theme_mode}
      accento={valori.theme_accent}
      sito={preferenze.theme_site}
    />
  )
  return (
    <div className={tel ? "al-colonna al-spazio-4" : "al-imp__griglia-2"}>
      {tel ? (
        <>
          <Nome formato={formato} salvato={salvato} />
          <Lingua formato={formato} lingua={String(valori.language)} />
          <InterruttoreRicerca formato={formato} accesa={valori.research_on !== 0} />
          {tema}
        </>
      ) : (
        <>
          <div className="al-imp__pila">
            <Nome formato={formato} salvato={salvato} />
            <Lingua formato={formato} lingua={String(valori.language)} />
            <InterruttoreRicerca formato={formato} accesa={valori.research_on !== 0} />
          </div>
          {tema}
        </>
      )}
    </div>
  )
}

// Card of the user's name in General settings, saved when changed and not empty.
function Nome({ formato, salvato }: { formato: Formato; salvato: string }) {
  const tel = formato === "telefono"
  const [scritto, setScritto] = useState<string | null>(null)
  const [fatto, setFatto] = useState(false)
  const scrivi = useScriviImpostazioni(() => setFatto(true))
  const v = scritto ?? salvato
  const nm = v.trim()
  const cambiato = !!nm && nm !== salvato && !fatto
  const salva = gesto(() => {
    if (nm) scrivi.mutate({ user_name: nm })
  })
  const scrive = (testo: string) => {
    setScritto(testo)
    setFatto(false)
  }
  return (
    <CartaImpostazioni formato={formato} etichetta={t("settings.general.name")}>
      <span className="al-testo al-testo--titolo al-testo--forte">
        {t("settings.general.name")}
      </span>
      <span className="al-riga al-riga--estesa al-a-capo al-spazio-3">
        <input
          value={v}
          onChange={(e) => scrive(e.target.value)}
          aria-label={t("settings.general.name")}
          placeholder={t("settings.general.name.placeholder")}
          className="al-campo al-imp__blocco-4"
        />
        {(!tel || cambiato) && (
          <a
            className="al-bottone al-bottone--pieno"
            href="#"
            onClick={salva}
            aria-disabled={nm ? "false" : "true"}
          >
            {t("action.save")}
          </a>
        )}
      </span>
      {fatto && (
        <span className="al-testo al-testo--piccolo al-testo--forte">
          {t("settings.general.saved")}
        </span>
      )}
      {tel && (
        <span className="al-testo al-testo--nota al-testo--tenue">{t("wizard.name.why")}</span>
      )}
    </CartaImpostazioni>
  )
}

// Card of the app language in General settings, a choice saved at once.
function Lingua({ formato, lingua }: { formato: Formato; lingua: string }) {
  const tel = formato === "telefono"
  const scrivi = useScriviImpostazioni()
  return (
    <CartaImpostazioni formato={formato} ritardo={30} etichetta={t("settings.general.language")}>
      <span className="al-testo al-testo--titolo al-testo--forte">
        {t("settings.general.language")}
      </span>
      <span
        role="radiogroup"
        aria-label={t("settings.general.language")}
        className="al-scelta al-scelta--segmentato al-scelta--sottili"
      >
        {LINGUE.map((l) => (
          <a
            key={l}
            href="#"
            role="radio"
            aria-checked={l === lingua ? "true" : "false"}
            onClick={gesto(() => {
              if (l !== lingua) scrivi.mutate({ language: l })
            })}
            className="al-scelta__voce"
          >
            {NOMI_LINGUE[l]}
          </a>
        ))}
      </span>
      {tel && (
        <span className="al-testo al-testo--nota al-testo--tenue">
          {t("settings.general.language.why")}
        </span>
      )}
    </CartaImpostazioni>
  )
}

// Card of the Ricerca switch: off, its menu entry goes away, its data stay.
function InterruttoreRicerca({ formato, accesa }: { formato: Formato; accesa: boolean }) {
  const scrivi = useScriviImpostazioni()
  return (
    <CartaImpostazioni formato={formato} ritardo={45} etichetta={t("nav.research")}>
      <PillolaScelta
        forma="interruttore"
        formato={formato}
        opzioni={[
          {
            l: t("nav.research"),
            sel: accesa,
            on: () => scrivi.mutate({ research_on: accesa ? 0 : 1 }),
          },
        ]}
      />
      <span className="al-testo al-testo--piccolo al-testo--tenue">
        {t("settings.general.research.why")}
      </span>
    </CartaImpostazioni>
  )
}

// Card of the theme in General settings: mode and accent colour, saved at once.
function Tema({
  formato,
  modo,
  accento,
  sito,
}: {
  formato: Formato
  modo: unknown
  accento: unknown
  sito: string | null
}) {
  const tel = formato === "telefono"
  return (
    <CartaImpostazioni formato={formato} colonne={8} ritardo={60} etichetta={t("theme.label")}>
      {tel ? (
        <span className="al-testo al-testo--titolo al-testo--forte">{t("theme.label")}</span>
      ) : (
        <span className="al-riga al-riga--base al-a-capo al-tra al-spazio-4">
          <span className="al-testo al-testo--titolo al-testo--forte">{t("theme.label")}</span>
        </span>
      )}
      <SceltaTemaScritta modo={modo} accento={accento} sito={sito} formato={formato} />
    </CartaImpostazioni>
  )
}

/** The theme choice that writes itself: mode and accent saved as they are chosen (Generale, first
 *  start). */
export function SceltaTemaScritta({
  modo,
  accento,
  sito,
  formato,
}: {
  modo: unknown
  accento: unknown
  sito: string | null
  formato: Formato
}) {
  const scrivi = useScriviImpostazioni()
  return (
    <SceltaTema
      {...sceltaDa(modo, accento)}
      sito={sito}
      formato={formato}
      onModo={(m) => scrivi.mutate({ theme_mode: m })}
      onAccento={(a) => scrivi.mutate({ theme_accent: a })}
    />
  )
}
