import { type FocusEvent, type KeyboardEvent, type ReactNode, useEffect, useState } from "react"

import { useAggiungi, useCercaNome, useCercaOnline } from "./api/planner"
import { type QualeLista, titoloDellaLista } from "./CieloLista"
import { Icona } from "./componenti/Icona"
import { Pillola } from "./componenti/Pillola"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { RigaElenco } from "./componenti/RigaElenco"
import { type Chiave, cielo, numero, t } from "./i18n"
import { tipoECostellazione } from "./PlannerDati"
import { chiaveDelCorpo, corpiPerNome, nomeDelCorpo } from "./PlannerSolareDati"
import { tipoDi } from "./RigaDellArchivio"

// [D tavola v84 Planner:749] six results on the phone; the desktop's seven are the route's default
const RISULTATI_TELEFONO = 6
// [T] typing pause before Sesame is asked: one question per word, not per letter
const PAUSA_ONLINE_MS = 600
// [T] Planner v139 `chiudiDopo`: the results close this long after the field loses the focus
const CHIUDI_DOPO_MS = 160
// display name of each online database Sesame answers from
const FONTI: Record<string, string> = { simbad: "SIMBAD", ned: "NED", vizier: "VizieR" }
// DOM id of the results, named by the field's `aria-controls`
const RISULTATI = "planner-risultati"

// the value once it has stayed unchanged for ms milliseconds (debounce)
function useDopo<T>(valore: T, ms: number): T {
  const [fermo, setFermo] = useState(valore)
  useEffect(() => {
    const id = setTimeout(() => setFermo(valore), ms)
    return () => clearTimeout(id)
  }, [valore, ms])
  return fermo
}

// A list shortcut in the open search: which list, its count when known, whether it is shown.
export type ScorciatoiaLista = { k: QualeLista; n: number | null; sel: boolean }

/**
 * The search over the sky (tavola v139 Planner 38-46): names of the catalogue and of the added
 * objects, then Sesame online when the catalogue has none; with the field empty, the lists.
 */
export function PlannerCerca({
  q,
  onQ,
  aperta,
  onAperta,
  telefono,
  liste,
  onLista,
  criteriOn,
  bottoneCriteri,
  onScegli,
  onChiudi,
}: {
  q: string
  onQ: (q: string) => void
  aperta: boolean
  onAperta: (a: boolean) => void
  telefono: boolean
  liste: ScorciatoiaLista[]
  onLista: (k: QualeLista) => void
  criteriOn: boolean
  /** The Criteri button beside the field (desktop). */
  bottoneCriteri?: ReactNode
  onScegli: (key: string) => void
  onChiudi?: () => void
}) {
  const [attiva, setAttiva] = useState(0)
  const nomi = useCercaNome(q, telefono ? RISULTATI_TELEFONO : undefined)
  // the bodies of the Solar system first: they are not in the catalogue
  const voci = [
    ...(telefono ? [] : corpiPerNome(q)).map((c) => ({
      key: chiaveDelCorpo(c),
      titolo: nomeDelCorpo(c),
      nome: null,
      info: t("ui.word.solarSystem"),
    })),
    ...(q.trim() ? (nomi.data?.rows ?? []) : []).map((r) => ({
      key: r.key,
      titolo: r.name,
      nome: r.common_name,
      info: tipoECostellazione(r),
    })),
  ]
  const fermo = useDopo(q, PAUSA_ONLINE_MS)
  const senza = q.trim() !== "" && nomi.isSuccess && !nomi.isPlaceholderData && voci.length === 0
  const online = useCercaOnline(fermo, senza && fermo === q)
  const aggiungi = useAggiungi()
  const qui = Math.min(attiva, Math.max(0, voci.length - 1))

  const vola = async () => {
    const r = online.data
    if (!r?.answer) return
    const key = r.key ?? (await aggiungi.mutateAsync(q.trim()))
    onScegli(key)
  }
  const tasti = (e: KeyboardEvent<HTMLInputElement>) => {
    const v = voci[qui]
    if (e.key === "Enter" && v) {
      e.preventDefault()
      onScegli(v.key)
    } else if (e.key === "ArrowDown") {
      e.preventDefault()
      setAttiva(Math.min(voci.length - 1, qui + 1))
    } else if (e.key === "ArrowUp") {
      e.preventDefault()
      setAttiva(Math.max(0, qui - 1))
    } else if (e.key === "Escape") {
      onQ("")
      onAperta(false)
    }
  }
  // the panels under the field keep it open: a click there is not leaving the search
  const lascia = (e: FocusEvent<HTMLInputElement>) => {
    const verso = e.relatedTarget
    if (verso instanceof Element && verso.closest("[data-cerca]")) return
    setTimeout(() => onAperta(false), CHIUDI_DOPO_MS)
  }

  const risposta = online.data
  const mostraRisultati = (aperta || telefono) && q.trim() !== ""
  const scorciatoie = (aperta || telefono) && q.trim() === "" && !criteriOn
  const fonte = risposta?.answer?.source
  const tipo = risposta?.answer ? tipoDi(risposta.answer) : null

  const campo = (
    <input
      value={q}
      onChange={(e) => {
        onQ(e.target.value)
        setAttiva(0)
        onAperta(true)
      }}
      onKeyDown={tasti}
      onFocus={() => onAperta(true)}
      onBlur={lascia}
      placeholder={t(telefono ? "planner.search.placeholder.phone" : "planner.search.placeholder")}
      aria-label={t("planner.search")}
      aria-autocomplete="list"
      aria-controls={RISULTATI}
      aria-activedescendant={mostraRisultati && voci.length > 0 ? `${RISULTATI}-${qui}` : undefined}
      autoFocus={telefono}
      className="al-campo al-campo--tondo al-flessibile al-riducibile"
    />
  )

  return (
    <>
      {telefono ? (
        <label className="al-plan__riga-92">
          <Icona nome="lente" />
          {campo}
          {onChiudi && (
            <button
              type="button"
              className="al-bottone al-bottone--tenue al-bottone--icona"
              onClick={onChiudi}
              aria-label={t("planner.search.close")}
            >
              {"\u00d7"}
            </button>
          )}
        </label>
      ) : (
        <div className="al-riga al-spazio-3">
          {campo}
          {q && (
            <button
              type="button"
              className="al-bottone al-bottone--tenue al-bottone--icona"
              onClick={() => onQ("")}
              aria-label={t("planner.search.clear")}
            >
              {"\u00d7"}
            </button>
          )}
          {bottoneCriteri}
        </div>
      )}
      {mostraRisultati && (voci.length > 0 || senza) && (
        <div className="al-pannello al-pannello--sopra al-plan__colonna-2 al-entra" data-cerca>
          {voci.length > 0 && (
            <div id={RISULTATI} role="listbox" aria-label={t("planner.search.results")}>
              {voci.map((r, i) => (
                <RigaElenco
                  key={r.key}
                  id={`${RISULTATI}-${i}`}
                  ruolo="option"
                  attiva={i === qui}
                  titolo={r.titolo}
                  nome={r.nome}
                  info={r.info}
                  onScegli={() => onScegli(r.key)}
                />
              ))}
            </div>
          )}
          {senza && fermo === q && online.isPending && (
            <span className="al-plan__testo-9 al-testo al-testo--piccolo al-testo--tenue">
              {t("planner.search.none")}
            </span>
          )}
          {senza && fermo === q && !online.isPending && (
            <div className="al-pannello al-pannello--in-colonna">
              {risposta?.status === "found" && risposta.answer ? (
                <>
                  <span className="al-testo al-testo--nota al-testo--tenue">
                    {t("planner.search.online")}
                  </span>
                  <span className="al-riga al-a-capo al-spazio-3">
                    <b className="al-testo al-testo--forte">{risposta.answer.name ?? q.trim()}</b>
                    {fonte && (
                      <Pillola
                        esito="neutra"
                        dimensione="piccola"
                        testo={t("planner.search.online.source", { fonte: FONTI[fonte] ?? fonte })}
                      />
                    )}
                  </span>
                  <span className="al-testo al-testo--nota al-testo--tenue">
                    {[
                      tipo ? t(tipo as Chiave) : "",
                      risposta.answer.ra_deg !== null && risposta.answer.dec_deg !== null
                        ? cielo(risposta.answer.ra_deg, risposta.answer.dec_deg)
                        : "",
                    ]
                      .filter(Boolean)
                      .join(" \u00b7 ")}
                  </span>
                  <button
                    type="button"
                    className="al-bottone al-bottone--pieno al-plan__blocco-4"
                    onClick={() => void vola()}
                    disabled={aggiungi.isPending}
                  >
                    {t("planner.fly")}
                  </button>
                </>
              ) : (
                <span className="al-testo al-testo--nota al-testo--tenue">
                  {t(
                    risposta?.status === "not_found"
                      ? "planner.search.online.none"
                      : "planner.search.online.offline",
                  )}
                </span>
              )}
            </div>
          )}
        </div>
      )}
      {scorciatoie && (
        <div className="al-pannello al-pannello--sopra al-plan__colonna-4 al-entra" data-cerca>
          <span className="al-testo al-testo--nota al-testo--tenue">
            {t("planner.search.lists")}
          </span>
          <PillolaScelta
            ruolo="radio"
            etichetta={t("planner.search.lists")}
            formato={telefono ? "telefono" : "desktop"}
            opzioni={liste.map((x) => ({
              l: titoloDellaLista(x.k),
              c: x.n === null ? "" : numero(x.n),
              sel: x.sel,
              on: () => onLista(x.k),
            }))}
          />
        </div>
      )}
    </>
  )
}
