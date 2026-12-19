import { useQueryClient } from "@tanstack/react-query"
import { useEffect, useState } from "react"

import { Avviso } from "./componenti/Avviso"
import { gesto } from "./componenti/gesto"
import type { Formato } from "./componenti/Tema"
import { CampoAvvio, Comando, Gruppo } from "./PrimoAvvioCornice"
import { api } from "./api/client"
import { codiceDi } from "./api/motivo"
import type { PlaceOut as Posto } from "./api/tipi"
import { type Chiave, coordinate, t } from "./i18n"
import { CLASSI, type ClasseDiCielo, casaDi, useCampiDelSito, useCercaPosto } from "./sito"

/** Two places are the same place by name and point: by name alone "Verona" would light both. */
const chiave = (p: Posto) => `${p.name}-${p.latitude}-${p.longitude}`

/**
 * The site step's state, held by the shell: the first site is the home one (without it no night
 * is born), and a failed write keeps the user on the step. Saved, the form stays as the board
 * keeps it: going back, Salva sito with nothing changed moves on, a change edits the same site.
 * A first run reopened before its stamp starts from the home site the database holds (#124).
 */
export function useSitoDelPasso(onSaved: () => void) {
  const campi = useCampiDelSito()
  const cache = useQueryClient()
  // `nome`: the API refused the name (409 `site_name_taken`), it did answer
  const [rotto, setRotto] = useState<false | "rete" | "nome">(false)
  const [salvando, setSalvando] = useState(false)
  const [salvato, setSalvato] = useState<{ id: number; firma: string } | null>(null)
  const [ripreso, setRipreso] = useState<number | null>(null)

  useEffect(() => {
    let vivo = true
    void api.GET("/api/v1/sites").then(
      ({ data }) => {
        const casa = data ? casaDi(data.items) : undefined
        if (!vivo || !casa) return
        campi.riprendi(casa)
        setRipreso(casa.id)
      },
      () => undefined,
    )
    return () => {
      vivo = false
    }
    // once on entry, like the steps
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])
  // signed after the fields took the site, so an unchanged Salva sito writes nothing
  useEffect(() => {
    if (ripreso !== null) setSalvato({ id: ripreso, firma: JSON.stringify(campi.corpo()) })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ripreso])

  const salva = async () => {
    if (!campi.valido || salvando) return
    const corpo = campi.corpo()
    const firma = JSON.stringify(corpo)
    if (salvato?.firma === firma) {
      onSaved()
      return
    }
    setSalvando(true)
    // a request that never reaches the service rejects instead of returning `error`
    const scrivi = salvato
      ? api.PATCH("/api/v1/sites/{site_id}", {
          params: { path: { site_id: salvato.id } },
          body: corpo,
        })
      : api.POST("/api/v1/sites", { body: { ...corpo, is_default: true } })
    const esito = await scrivi.then(
      ({ data, error }) => {
        if (data && !error) return data.id
        const codice = codiceDi(error)
        return codice === "site_name_taken" ? ("nome" as const) : ("rete" as const)
      },
      () => "rete" as const,
    )
    setSalvando(false)
    const id = typeof esito === "number" ? esito : null
    setRotto(id === null ? (esito as "rete" | "nome") : false)
    if (id === null) return
    setSalvato({ id, firma })
    // the Tema step next: Automatico needs this site (`theme_site`)
    void cache.invalidateQueries({ queryKey: ["settings"] })
    onSaved()
  }
  // leaving the step drops a failed write: back on it, nothing was retried yet
  const dimentica = () => setRotto(false)
  return { campi, rotto, salvando, salva, dimentica, presente: salvato !== null }
}

// The site step's state held by the shell: fields, failed write, saving, save and forget.
type Sito = ReturnType<typeof useSitoDelPasso>

/** Search by name. Without network `GET /places` answers an empty list on purpose (sito.md), and
 *  a fault is not "no place": it says so, with the way to the coordinates inside. */
function CercaPerNome({ formato, onScegli }: { formato: Formato; onScegli: (p: Posto) => void }) {
  const [scelto, setScelto] = useState<string>()
  const { q, setQ, stato, trovati, cerca } = useCercaPosto(() => setScelto(undefined))
  return (
    <Gruppo nome={t("wizard.site.searchGroup")}>
      <form
        onSubmit={(e) => {
          e.preventDefault()
          void cerca()
        }}
      >
        <CampoAvvio
          id="pa-q"
          etichetta={t("site.searchLabel")}
          valore={q}
          onScrivi={setQ}
          dopo={
            <Comando
              testo={t("site.search")}
              verso="tenue"
              spento={!q.trim()}
              occupato={stato === "cerco" ? t("state.searching") : undefined}
              onClick={() => void cerca()}
            />
          }
        />
      </form>
      {trovati && trovati.length > 0 && (
        <div className="al-colonna al-spazio-3">
          <span className="al-testo al-testo--piccolo al-testo--tenue">{t("site.found")}</span>
          <ul className="al-comune__colonna-6">
            {trovati.map((p) => {
              const sel = scelto === chiave(p)
              return (
                <li
                  key={chiave(p)}
                  className="al-avvio__riga-8 al-interno"
                  aria-current={sel ? "true" : undefined}
                  data-scelto={String(sel)}
                >
                  <span className="al-avvio__colonna-14">
                    <span className="al-testo al-testo--testo al-testo--forte">{p.name}</span>
                    <span className="al-testo al-testo--piccolo al-testo--tenue">
                      {coordinate(p.latitude, p.longitude)}
                    </span>
                  </span>
                  {sel ? (
                    <span className="al-avvio__riga-9 al-testo al-testo--testo al-testo--forte al-testo--pieno">
                      {`✓ ${t("site.chosen")}` /* glifo-ok: segno della tavola */}
                    </span>
                  ) : (
                    <Comando
                      testo={t("action.select")}
                      verso="rovescio"
                      etichetta={t("site.chooseOne", { nome: p.name })}
                      onClick={() => {
                        setScelto(chiave(p))
                        onScegli(p)
                      }}
                    />
                  )}
                </li>
              )
            })}
          </ul>
        </div>
      )}
      {trovati && trovati.length === 0 && (
        <Avviso
          tipo="blocco"
          formato={formato}
          segno="?"
          titolo={t("wizard.site.none.title")}
          testo={t("wizard.site.none.text")}
        />
      )}
      {stato === "rotto" && (
        <Avviso
          tipo="riga"
          formato={formato}
          segno="!"
          titolo={t("state.searchFailed")}
          testo={t("site.searchFailed")}
          azione={t("site.writeByHand")}
          onAzione={() => document.getElementById("pa-lat")?.focus()}
        />
      )}
    </Gruppo>
  )
}

/** Bortle from 1 to 9 (tavola `bortle`, `bL`): nine radios, the chosen one again clears it.
 *  One tab stop, the arrows move inside the scale and never wrap: a turn would jump from city
 *  centre to full dark with one key, and left on 1 would clear the choice in silence. */
function SceltaBortle({ sito }: { sito: Sito }) {
  const { cielo, setCielo } = sito.campi
  const freccia = (n: ClasseDiCielo, key: string, el: HTMLElement) => {
    const passo =
      key === "ArrowRight" || key === "ArrowDown"
        ? 1
        : key === "ArrowLeft" || key === "ArrowUp"
          ? -1
          : 0
    const dopo = CLASSI.find((c) => c === n + passo)
    if (!passo || dopo === undefined) return false
    setCielo(dopo)
    const vicino = passo > 0 ? el.nextElementSibling : el.previousElementSibling
    if (vicino instanceof HTMLElement) vicino.focus()
    return true
  }
  return (
    <div className="al-avvio__colonna-15 al-separato">
      <span className="al-testo al-testo--testo al-testo--forte" id="pa-b">
        {t("sky.scale")}
      </span>
      <div
        className="al-comune__centro-5 al-avvio__bortle-scala"
        role="radiogroup"
        aria-labelledby="pa-b"
      >
        {CLASSI.map((n) => {
          const sel = cielo === n
          return (
            <a
              key={n}
              className="al-avvio__centro-5 al-interno al-testo al-testo--medio al-testo--forte al-testo--pieno"
              href="#"
              role="radio"
              aria-checked={sel ? "true" : "false"}
              aria-label={t("sky.chosen", { n, cielo: t(`sky.${n}` as Chiave) })}
              tabIndex={sel || (cielo === undefined && n === 1) ? 0 : -1}
              onClick={gesto(() => setCielo(sel ? undefined : n))}
              onKeyDown={(e) => {
                if (freccia(n, e.key, e.currentTarget)) e.preventDefault()
              }}
            >
              {n}
            </a>
          )
        })}
      </div>
      <div
        className="al-riga al-riga--estesa al-tra al-spazio-4 al-testo al-testo--nota al-testo--tenue"
        aria-hidden="true"
      >
        <span>{t("sky.low")}</span>
        <span>{t("sky.high")}</span>
      </div>
      <div className="al-avvio__colonna-17 al-interno" aria-live="polite">
        <span className="al-testo al-testo--testo al-avvio__bortle" data-scelto={String(!!cielo)}>
          {cielo
            ? t("sky.chosen", { n: cielo, cielo: t(`sky.${cielo}` as Chiave) })
            : t("sky.noneChosen")}
        </span>
        {cielo && (
          <span className="al-testo al-testo--testo al-testo--tenue">
            {t(`sky.${cielo}.what` as Chiave)}
          </span>
        )}
      </div>
      <span className="al-testo al-testo--piccolo al-testo--tenue">{t("wizard.name.hint")}</span>
    </div>
  )
}

/**
 * The site step (tavola v82 `Primo avvio`, `V.sito`): search by name, coordinates written by hand
 * (also without network), Bortle, and Salva sito under the fields. A field's reason shows once
 * the field is left: an empty field is not wrong yet.
 */
export function WizardSite({ sito, formato }: { sito: Sito; formato: Formato }) {
  const { campi } = sito
  const [lasciati, setLasciati] = useState<Record<string, boolean>>({})
  const lascia = (k: string) => () => setLasciati((s) => (s[k] ? s : { ...s, [k]: true }))
  return (
    <div className="al-colonna al-spazio-6 al-riducibile">
      <CercaPerNome
        formato={formato}
        onScegli={(p) => {
          campi.prendiDa(p)
          setLasciati({})
        }}
      />
      <Gruppo nome={t("site.coords")} nota={t("wizard.site.manualWhy")} separato>
        <CampoAvvio
          id="pa-sn"
          etichetta={t("site.name")}
          valore={campi.nome}
          onScrivi={campi.setNome}
          onLascia={lascia("nome")}
          segnaposto={t("site.namePlaceholder")}
          errore={lasciati["nome"] && !campi.nome.trim() ? t("site.nameNeeded") : undefined}
        />
        <div className="al-avvio__centro-3">
          <CampoAvvio
            id="pa-lat"
            etichetta={t("site.lat")}
            valore={campi.lat}
            onScrivi={campi.setLat}
            onLascia={lascia("lat")}
            segnaposto={t("site.latPlaceholder")}
            errore={lasciati["lat"] ? campi.fuoriScala(campi.lat, "lat") : undefined}
          />
          <CampoAvvio
            id="pa-lon"
            etichetta={t("site.lon")}
            valore={campi.lon}
            onScrivi={campi.setLon}
            onLascia={lascia("lon")}
            segnaposto={t("site.lonPlaceholder")}
            errore={lasciati["lon"] ? campi.fuoriScala(campi.lon, "lon") : undefined}
          />
        </div>
        <span className="al-testo al-testo--piccolo al-testo--tenue">
          {t("wizard.site.coordsExample")}
        </span>
      </Gruppo>
      <SceltaBortle sito={sito} />
      <div className="al-riga al-riga--estesa">
        <Comando
          testo={t("site.save")}
          verso="pieno"
          spento={!campi.valido}
          occupato={sito.salvando ? t("state.saving") : undefined}
          onClick={() => void sito.salva()}
        />
      </div>
    </div>
  )
}
