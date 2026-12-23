import { useQueryClient } from "@tanstack/react-query"
import { type ChangeEvent, useRef, useState } from "react"

import { gesto } from "./componenti/gesto"
import { api } from "./api/client"
import { useSiti } from "./api/siti"
import { useScriviSito } from "./ImpostazioniSiti"
import type { SiteOut as Sito } from "./api/tipi"
import { type Chiave, giorno, numero, numeroNelCampo, t } from "./i18n"
import { numeroScritto } from "./scritto"

// [T] the API's cap on the file name (api/site_horizon.py, _FILE_NAME)
const NOME_MAX = 120
// Statuses an import answers when the file is the trouble: too large, or it does not read.
const RIFIUTI = [413, 422]

// What every route of the horizon answers: the site as it now is.
type Risposta = { data?: Sito; error?: unknown; response: Response }

/** A write of the site's horizon: its projects' hours and the night's plan follow, so their pages
 *  read again. */
export function useScriviOrizzonte(sito: Sito) {
  const scrivi = useScriviSito(sito.is_default)
  const cache = useQueryClient()
  return async (fa: () => Promise<Risposta>, attese?: readonly number[]) => {
    const fatto = await scrivi(fa, attese)
    if (fatto.data) {
      void cache.invalidateQueries({ queryKey: ["night-plan"] })
      await cache.invalidateQueries({ queryKey: ["projects"] })
    }
    return fatto
  }
}

// "today / yesterday / on day" of an import, after how much it read.
function importato(f: { imported_day?: string | null; imported_at: string }): string {
  if (f.imported_day === "today") return t("sites.horizon.today")
  if (f.imported_day === "yesterday") return t("sites.horizon.yesterday")
  return t("sites.horizon.on", { giorno: giorno(f.imported_at) })
}

/** One source of the horizon (tavola v139 53-64): its file and what it read, or the file that does
 *  not read; Importa, or Sostituisci and Togli; the format under them. */
function Fonte({
  sito,
  rotta,
  parole,
  letto,
  primo,
}: {
  sito: Sito
  rotta: "/api/v1/sites/{site_id}/horizon" | "/api/v1/sites/{site_id}/horizon/points"
  parole: "file" | "points"
  letto: { nome: string; sotto: string } | null
  /** The full button: the first thing to do here. */
  primo: boolean
}) {
  const scrivi = useScriviOrizzonte(sito)
  const file = useRef<HTMLInputElement>(null)
  const [illeggibile, setIlleggibile] = useState(false)
  const percorso = { path: { site_id: sito.id } }
  const importa = async (e: ChangeEvent<HTMLInputElement>) => {
    const scelto = e.target.files?.[0]
    e.target.value = "" // the same file can be chosen again
    if (!scelto) return
    const fatto = await scrivi(
      () =>
        api.PUT(rotta, {
          params: { ...percorso, query: { name: scelto.name.slice(0, NOME_MAX) } },
          body: scelto as unknown as string,
          bodySerializer: (b: unknown) => b as BodyInit,
          headers: { "Content-Type": "text/plain" },
        }),
      RIFIUTI,
    )
    setIlleggibile(RIFIUTI.includes(fatto.status))
  }
  const togli = gesto(async () => {
    setIlleggibile(false)
    await scrivi(() => api.DELETE(rotta, { params: percorso }))
  })
  const apri = gesto(() => file.current?.click())
  const di = (k: string) => t(`sites.horizon.${parole}.${k}` as Chiave)
  const azioni = letto
    ? [
        { l: di("replace"), on: apri, pieno: false },
        { l: di("remove"), on: togli, pieno: false },
      ]
    : [{ l: di("import"), on: apri, pieno: primo }]
  return (
    <>
      <input
        ref={file}
        className="al-solo-voce"
        type="file"
        accept={parole === "file" ? ".hrz,.txt,text/plain" : ".csv,.txt,.tsv,text/csv,text/plain"}
        aria-label={di("aria")}
        tabIndex={-1}
        onChange={(e) => void importa(e)}
      />
      {letto && (
        <span className="al-colonna al-spazio-1">
          <b className="al-testo al-testo--forte">{letto.nome}</b>
          <span className="al-testo al-testo--nota al-testo--tenue">{letto.sotto}</span>
        </span>
      )}
      {illeggibile && (
        <span
          className="al-imp__riga-7 al-tinta--incerto-testo al-fondo--incerto-fondo"
          role="alert"
        >
          <b className="al-segno al-segno--avviso" aria-hidden="true">
            !
          </b>
          <span className="al-comune__testo-14">{di("unreadable")}</span>
        </span>
      )}
      <span className="al-riga al-riga--estesa al-a-capo al-spazio-3">
        {azioni.map((a) => (
          <a
            key={a.l}
            className={a.pieno ? "al-bottone al-bottone--pieno" : "al-bottone al-bottone--contorno"}
            href="#"
            onClick={a.on}
          >
            {a.l}
          </a>
        ))}
      </span>
      <span className="al-testo al-testo--nota al-testo--tenue">{di("what")}</span>
    </>
  )
}

/** **Margine dai bordi** (tavola v139 65): degrees above the low edge and under the high one,
 *  written on leaving the field. */
function Margine({ sito }: { sito: Sito }) {
  const scrivi = useScriviOrizzonte(sito)
  const range = useSiti().data?.margin_range
  const [v, setV] = useState(numeroNelCampo(sito.horizon_margin_deg))
  const n = numeroScritto(v)
  const ok = v.trim() !== "" && n !== undefined && (!range || (n >= range.min && n <= range.max))
  const salva = () => {
    if (!ok || n === sito.horizon_margin_deg) return
    void scrivi(() =>
      api.PUT("/api/v1/sites/{site_id}/horizon/margin", {
        params: { path: { site_id: sito.id } },
        body: { margin_deg: n },
      }),
    )
  }
  return (
    <span className="al-imp__oz-margine al-separato">
      <label className="al-riga al-spazio-3">
        <span className="al-testo al-testo--testo al-testo--tenue">
          {t("sites.horizon.margin")}
        </span>
        <input
          type="text"
          inputMode="decimal"
          value={v}
          onChange={(e) => setV(e.target.value.replace(/[^0-9.,]/g, "").slice(0, 4))}
          onBlur={salva}
          onKeyDown={(e) => e.key === "Enter" && salva()}
          aria-label={t("sites.horizon.margin.aria")}
          aria-invalid={ok ? "false" : "true"}
          className="al-campo al-campo--numero al-imp__blocco-19"
        />
        <span className="al-testo al-testo--testo al-testo--tenue">{"\u00b0"}</span>
      </label>
      {!ok && range && (
        <span className="al-imp__testo-20 al-tinta--male al-peso-600" aria-live="polite">
          {
            `✕ ${t("settings.moon.range", { min: numero(range.min), max: numero(range.max) })}` /* glifo-ok: segno della tavola */
          }
        </span>
      )}
      <span className="al-testo al-testo--nota al-testo--tenue">
        {t("sites.horizon.margin.start")}
      </span>
    </span>
  )
}

// "2 punti del bordo basso, 3 del bordo alto".
function perBordo(punti: readonly { edge: "low" | "high" }[]): string {
  const alti = punti.filter((p) => p.edge === "high").length
  return t("sites.horizon.points.count", { b: numero(punti.length - alti), a: numero(alti) })
}

/** The horizon of a site: its two sources, and per whole degree of azimuth the edges they make. */
export type Orizzonte = NonNullable<Sito["horizon"]>

// The N.I.N.A. file as its row shows it; null without one.
const letto = (f: Orizzonte["file"]) =>
  f && {
    nome: f.name,
    sotto: `${t("sites.horizon.file.lines", { n: numero(f.points) })} \u00b7 ${importato(f)}`,
  }

// The table of points as its row shows it; null without one.
const letta = (f: Orizzonte["table"]) =>
  f && { nome: f.name, sotto: `${perBordo(f.points)} \u00b7 ${importato(f)}` }

// How the two sources stand together, in one line.
const Nota = ({ chiave }: { chiave: Chiave }) => (
  <span className="al-testo al-testo--piccolo">{t(chiave)}</span>
)

/** **Orizzonte** in Il sito (tavola v139 51-66): the N.I.N.A. file, the points of the two edges,
 *  how they join, and the margin. */
export function RigaOrizzonte({ sito }: { sito: Sito }) {
  const { file = null, table = null } = sito.horizon ?? {}
  return (
    <div className="al-imp__griglia-4 al-separato">
      <span className="al-testo al-testo--testo al-testo--tenue">{t("sites.horizon")}</span>
      <span className="al-colonna al-spazio-4 al-riducibile">
        {!sito.horizon && (
          <span className="al-testo al-testo--testo">{t("sites.horizon.none")}</span>
        )}
        <Fonte
          sito={sito}
          rotta="/api/v1/sites/{site_id}/horizon"
          parole="file"
          letto={letto(file)}
          primo
        />
        {file && !table && <Nota chiave="sites.horizon.fileOnly" />}
        <span className="al-imp__oz-punti al-separato">
          <b className="al-testo al-testo--forte">{t("sites.horizon.points")}</b>
          <Fonte
            sito={sito}
            rotta="/api/v1/sites/{site_id}/horizon/points"
            parole="points"
            letto={letta(table)}
            primo={!file}
          />
          {file && table && <Nota chiave="sites.horizon.joined" />}
        </span>
        <Margine key={sito.horizon_margin_deg} sito={sito} />
      </span>
    </div>
  )
}
