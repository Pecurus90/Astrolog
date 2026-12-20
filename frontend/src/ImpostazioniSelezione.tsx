import { useQuery, useQueryClient } from "@tanstack/react-query"
import { useContext, useState } from "react"

import { Avviso, NonDisponibile } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { useFormato } from "./componenti/formato"
import { Pillola } from "./componenti/Pillola"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { Scheletro } from "./componenti/Scheletro"
import { Tema, type Formato } from "./componenti/Tema"
import { useTestoInAttesa } from "./componenti/testoInAttesa"
import { api } from "./api/client"
import type { components } from "./api/schema"
import type { RuleIn as RigaIn } from "./api/tipi"
import { nomeDelFiltro } from "./FiltriUsati"
import { SalvataggioFallito } from "./ImpostazioniGenerale"
import { type Chiave, numero, numeroNelCampo, t } from "./i18n"
import { tintaDi } from "./MisureDati"
import { CHIAVE, CONFRONTI, SEGNO, confrontiDi, nomeMisura, unitaDi, valore } from "./SelezioneDati"
import { Accensione } from "./SelezioneSoglie"

// A setup in `GET /selection/starts`: key, name, filters, whether a start was saved.
type Setup = components["schemas"]["StartSetupOut"]
// A setup and filter's start rows and formula (`GET /selection/starts/rows`).
type Righe = components["schemas"]["StartRowsOut"]
// One start row on one measure, beside the app's own start.
type Riga = components["schemas"]["StartRuleOut"]

// Query key of the frame selection's starting rules, per setup and filter.
const PARTENZE = [...CHIAVE, "starts"] as const

// La fonte accanto a ogni partenza (tavola `SELM`, v75); la dispersione e' Qn (ADR 0039).
const FONTI: Record<string, Chiave> = {
  eccentricity: "settings.selection.src.eccentricity",
  background: "settings.selection.src.background",
  signal_weight: "settings.selection.src.signal_weight",
  trails: "settings.selection.src.trails",
  sky_rate: "settings.selection.src.sky_rate",
  altitude: "settings.selection.src.altitude",
  moon_altitude: "settings.selection.src.moon_altitude",
  moon_separation: "settings.selection.src.moon_separation",
  moon_illumination: "settings.selection.src.moon_illumination",
}

// "How they work" notes of the frame selection rules, each with its sign.
const COME: [string, Chiave][] = [
  ["\u2715", "settings.selection.how.mark"],
  ["\u2713", "settings.selection.how.hand"],
  ["\u2013", "settings.selection.how.group"],
  ["\u2194", "settings.selection.how.relative"],
  ["!", "settings.selection.how.limit"],
  ["=", "settings.selection.how.here"],
  ["\u0192", "settings.selection.how.formula"],
  ["?", "settings.selection.how.unmeasured"],
]

// Query of the setups and filters that have frame selection starting rules.
function usePartenze() {
  return useQuery({
    queryKey: PARTENZE,
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/selection/starts")
      if (error) throw new Error(t("settings.selection.failed"))
      return data
    },
  })
}

// Query of the starting rules of one setup and filter; the old ones stay while the new load.
function useRighe(rig: string, filtro: string) {
  return useQuery({
    queryKey: [...PARTENZE, "rows", rig, filtro],
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/selection/starts/rows", {
        params: { query: { rig, filter: filtro } },
      })
      if (error) throw new Error(t("settings.selection.failed"))
      return data
    },
    placeholderData: (prima) => prima,
  })
}

/**
 * **Selezione dei frame** (tavola Impostazioni v82, 151-172 and 360-381): the starts of the
 * thresholds per setup and filter, and the formula per setup. Each change is saved at once and
 * every group that follows the start is judged again by the backend; the page changes one group.
 */
export function SelezioneDeiFrame() {
  const formato = useFormato()
  const tel = formato === "telefono"
  const partenze = usePartenze()
  let corpo
  if (partenze.isPending) {
    corpo = (
      <div className="al-imp__tutta">
        <Scheletro
          formato={formato}
          testo={t("state.loading")}
          griglia={tel ? "minmax(0,1fr)" : "repeat(12,minmax(0,1fr))"}
          carte={[
            {
              ...(tel ? {} : { col: "span 8" }),
              h: "760px",
              blocchi: [{ h: "24px", w: "200px" }, { flex: "1" }],
            },
            {
              ...(tel ? {} : { col: "span 4" }),
              h: "420px",
              blocchi: [{ h: "20px", w: "140px" }, { flex: "1" }],
            },
          ]}
          gap={tel ? "12px" : "16px"}
        />
      </div>
    )
  } else if (partenze.isError) {
    corpo = (
      <NonDisponibile
        formato={formato}
        titolo={t("settings.selection.failed")}
        riprova={() => void partenze.refetch()}
      />
    )
  } else if (partenze.data.setups.length === 0) {
    corpo = (
      <Avviso tipo="pagina" formato={formato} segno="?" titolo={t("settings.selection.empty")} />
    )
  } else {
    corpo = <Partenze setups={partenze.data.setups} formato={formato} />
  }
  // the skeleton draws its own grid: inside the page's it would sit in one column
  return (
    <Tema>
      {partenze.isPending ? (
        corpo
      ) : (
        <div className={tel ? "al-colonna al-spazio-4" : "al-imp__griglia-2"}>{corpo}</div>
      )}
    </Tema>
  )
}

// Starting rules card, opened on the chosen setup and filter (the first ones by default).
function Partenze({ setups, formato }: { setups: Setup[]; formato: Formato }) {
  const [sk, setSk] = useState<string | null>(null)
  const [fk, setFk] = useState<string | null>(null)
  const setup = setups.find((s) => s.key === sk) ?? setups[0]
  const filtro = setup?.filters.find((f) => f.key === fk) ?? setup?.filters[0]
  if (!setup || !filtro) return null
  return (
    <Scheda
      setups={setups}
      setup={setup}
      filtro={filtro}
      scegliSetup={(k) => {
        setSk(k)
        setFk(null)
      }}
      scegliFiltro={setFk}
      formato={formato}
    />
  )
}

// Frame selection card of one setup and filter: setup and filter choice, a row per rule, formula.
function Scheda({
  setups,
  setup,
  filtro,
  scegliSetup,
  scegliFiltro,
  formato,
}: {
  setups: Setup[]
  setup: Setup
  filtro: Setup["filters"][number]
  scegliSetup: (k: string) => void
  scegliFiltro: (k: string) => void
  formato: Formato
}) {
  const tel = formato === "telefono"
  const righe = useRighe(setup.key, filtro.key)
  const [giro, setGiro] = useState(0)
  const cache = useQueryClient()
  const fallito = useContext(SalvataggioFallito)
  const nomeFiltro = filtro.name === null ? t("filters.none") : nomeDelFiltro(filtro.name)

  /** Una scrittura: la risposta prende il posto delle righe, la pagina della Selezione rilegge. */
  const scritto = (data: Righe | undefined, error: unknown, riprova: () => void): boolean => {
    if (error || !data) {
      fallito(riprova)
      return false
    }
    fallito(null)
    cache.setQueryData([...PARTENZE, "rows", setup.key, filtro.key], data)
    void cache.invalidateQueries({ queryKey: CHIAVE })
    return true
  }
  const salvaRiga = async (r: RigaIn): Promise<boolean> => {
    const { data, error, response } = await api.PUT("/api/v1/selection/starts/rule", {
      params: { query: { rig: setup.key, filter: filtro.key } },
      body: r,
    })
    if (response.status === 422) return false
    return scritto(data, error, () => void salvaRiga(r))
  }
  const salvaFormula = async (text: string, enabled: boolean) => {
    const { data, error } = await api.PUT("/api/v1/selection/starts/expression", {
      params: { query: { rig: setup.key, filter: filtro.key } },
      body: { text, enabled },
    })
    scritto(data, error, () => void salvaFormula(text, enabled))
  }
  const rimetti = async () => {
    const { data, error } = await api.DELETE("/api/v1/selection/starts", {
      params: { query: { rig: setup.key } },
    })
    if (error || !data) {
      fallito(() => void rimetti())
      return
    }
    fallito(null)
    cache.setQueryData(PARTENZE, data)
    void cache.invalidateQueries({ queryKey: CHIAVE })
    setGiro(giro + 1) // what was typed and never saved goes too, as the board's Rimetti
  }

  const dati = righe.data
  const k = dati?.rules.find((r) => r.measure === "fwhm")?.start.amount ?? null
  const carta = tel ? { padding: "20px" } : { colonne: 8, padding: "24px 28px" }
  const cartaCome = tel ? { padding: "20px" } : { colonne: 4, padding: "24px 28px" }
  return (
    <>
      <Carta formato={formato} ritardo={0} gap={0} etichetta={t("settings.selection")} {...carta}>
        <span className="al-imp__riga-9">
          <span className="al-testo al-testo--titolo al-testo--forte">
            {t("settings.selection")}
          </span>
          <span className="al-testo al-testo--piccolo al-testo--tenue">
            {t("settings.selection.sub")}
          </span>
        </span>
        <div className="al-imp__sel-testa">
          <select
            value={setup.key}
            onChange={(e) => scegliSetup(e.target.value)}
            aria-label={t("settings.selection.setup")}
            className="al-tendina al-tendina--tondo al-imp__sel-tendina"
          >
            {setups.map((s) => (
              <option key={s.key} value={s.key}>
                {s.name ?? s.key}
              </option>
            ))}
          </select>
          <PillolaScelta
            ruolo="radio"
            classe="al-scelta--sottili"
            etichetta={t("settings.selection.filter")}
            formato={formato}
            opzioni={setup.filters.map((f) => ({
              l: f.name === null ? t("filters.none") : nomeDelFiltro(f.name),
              sel: f.key === filtro.key,
              tinta: tintaDi(f.passband ?? undefined),
              on: () => scegliFiltro(f.key),
            }))}
          />
        </div>
        <span className="al-imp__sel-sotto">
          {t("settings.selection.under", { setup: setup.name ?? setup.key, filtro: nomeFiltro })}
        </span>
        {dati?.rules.map((r) => (
          <RigaPartenza
            key={`${setup.key}|${filtro.key}|${r.measure}|${giro}`}
            r={r}
            arcsec={filtro.arcsec}
            kRel={k}
            salva={salvaRiga}
            formato={formato}
          />
        ))}
        {dati && (
          <Formula
            key={`${setup.key}|${giro}`}
            scritta={dati.expression}
            salva={(text, enabled) => void salvaFormula(text, enabled)}
            formato={formato}
          />
        )}
        <span className="al-imp__riga-21 al-separato al-testo al-testo--testo">
          <span>{t("settings.selection.note")}</span>
          {setup.changed && (
            <button
              type="button"
              onClick={() => void rimetti()}
              className="al-bottone al-bottone--contorno"
            >
              {t("settings.planner.reset")}
            </button>
          )}
        </span>
      </Carta>
      <Carta
        formato={formato}
        ritardo={0}
        gap={12}
        etichetta={t("settings.selection.how")}
        {...cartaCome}
      >
        <span className="al-testo al-testo--titolo al-testo--forte">
          {t("settings.selection.how")}
        </span>
        {COME.map(([s, c]) => (
          <span key={c} className="al-imp__sel-come">
            <Pillola forma="segno" esito="mancante" segno={s} fondo="carta2" />
            <span>{t(c, { k: k === null ? "" : numero(k) })}</span>
          </span>
        ))}
      </Carta>
    </>
  )
}

/** "partenza > 2,5 rispetto al gruppo, Rousseeuw & Croux 1993" (tavola `fonte`). */
function fonte(r: Riga, arcsec: boolean): string {
  const s = r.start
  const segno = SEGNO[s.comparison]
  const soglia =
    s.kind === "relative"
      ? `${segno} ${numero(s.amount)} ${t(perGruppo(r.measure))}`
      : `${segno} ${valore(r.measure, s.amount, arcsec)}`
  return t("settings.selection.start", {
    soglia,
    spenta: s.enabled ? "" : t("settings.selection.start.off"),
    fonte: t(FONTI[r.measure] ?? "settings.selection.src.qn"),
  })
}

// Words of a relative rule: relative to the setup for eccentricity, to the group otherwise.
const perGruppo = (m: string): Chiave =>
  m === "eccentricity" ? "settings.selection.kind.setup" : "settings.selection.kind.group"

// Row of a starting rule: on/off, comparison, threshold, value or relative, default and source.
function RigaPartenza({
  r,
  arcsec,
  kRel,
  salva,
  formato,
}: {
  r: Riga
  arcsec: boolean
  /** The app's k, for the altitude row turned "rispetto al gruppo". */
  kRel: number | null
  salva: (r: RigaIn) => Promise<boolean>
  formato: Formato
}) {
  const [scritto, setScritto] = useState<string | undefined>(undefined)
  const [rifiutata, setRifiutata] = useState(false)
  const nome = nomeMisura(r.measure)
  const ora: RigaIn = {
    measure: r.measure,
    enabled: r.enabled,
    kind: r.kind,
    comparison: r.comparison,
    amount: r.amount,
  }
  const manda = (cambia: Partial<RigaIn>) => void salva({ ...ora, ...cambia })
  const testo = scritto ?? numeroNelCampo(r.amount)
  const cattivo =
    rifiutata ||
    (scritto !== undefined &&
      scritto.trim() !== "" &&
      Number.isNaN(Number(scritto.replace(",", "."))))
  const u = unitaDi(r.measure, arcsec)
  // the board's four in every row (same width, same column); the ones the row refuses are off
  const ammessi = new Set(confrontiDi(r.measure).map(([c]) => c))
  return (
    <div className={r.enabled ? "al-imp__sel-riga" : "al-imp__sel-riga al-imp__sel-riga--spenta"}>
      <Accensione
        nome={nome}
        acceso={r.enabled}
        cambia={() => manda({ enabled: !r.enabled })}
        formato={formato}
      />
      <span className="al-imp__sel-campi">
        <select
          value={r.comparison}
          onChange={(e) => manda({ comparison: e.target.value as RigaIn["comparison"] })}
          aria-label={t("settings.selection.cmp", { misura: nome })}
          className="al-tendina al-imp__sel-op"
        >
          {CONFRONTI.map(([c, w]) => (
            <option key={c} value={c} disabled={!ammessi.has(c)}>
              {`${SEGNO[c]} ${t(w)}`}
            </option>
          ))}
        </select>
        <input
          type="text"
          inputMode="decimal"
          value={testo}
          onChange={(e) => {
            setRifiutata(false)
            setScritto(e.target.value)
          }}
          onBlur={() => {
            if (scritto === undefined) return
            const v = Number(scritto.replace(",", "."))
            if (scritto.trim() === "" || Number.isNaN(v)) return
            void salva({ ...ora, amount: v }).then((ok) => {
              if (ok) setScritto(undefined)
              else setRifiutata(true)
            })
          }}
          aria-label={t("settings.selection.value", { misura: nome })}
          aria-invalid={cattivo ? "true" : "false"}
          className="al-campo al-campo--numero al-imp__sel-numero"
        />
        <select
          value={r.kind}
          onChange={(e) => {
            setScritto(undefined)
            const kind = e.target.value as RigaIn["kind"]
            const k = kind === "relative" && r.measure === "altitude" ? kRel : null
            manda({ kind, amount: k ?? r.amount })
          }}
          aria-label={t("settings.selection.kind", { misura: nome })}
          className="al-tendina al-imp__sel-tipo"
        >
          <option value="relative">{t(perGruppo(r.measure))}</option>
          <option value="value">
            {u ? t("settings.selection.kind.valueIn", { u }) : t("settings.selection.kind.value")}
          </option>
        </select>
        {r.changed && (
          <span className="al-testo al-testo--nota al-testo--forte">
            {t("settings.planner.changed")}
          </span>
        )}
      </span>
      <span className="al-colonna al-spazio-2 al-testo al-testo--piccolo al-testo--tenue al-riducibile">
        {fonte(r, arcsec)}
        {cattivo && (
          <span className="al-imp__testo-20 al-tinta--male al-peso-600" aria-live="assertive">
            {`\u2715 ${t("selection.rules.notNumber")}`}
          </span>
        )}
      </span>
    </div>
  )
}

// Selection formula field with its switch: checked while typing, saved only when it reads.
function Formula({
  scritta,
  salva,
  formato,
}: {
  scritta: Righe["expression"]
  salva: (text: string, enabled: boolean) => void
  formato: Formato
}) {
  const [errore, setErrore] = useState<{ problem: string; word: string } | null>(null)
  const acceso = scritta?.enabled ?? false
  // si legge prima, senza scrivere: una formula a meta' non si salva
  const prova = async (s: string, enabled: boolean) => {
    if (s.trim() === "" && !enabled) {
      setErrore(null)
      salva(s, enabled)
      return
    }
    const letta = await api.GET("/api/v1/selection/expression", {
      params: { query: { text: s } },
    })
    if (letta.data?.problem) {
      setErrore({ problem: letta.data.problem, word: letta.data.word })
      return
    }
    setErrore(null)
    salva(s, enabled)
  }
  const { testo, cambia } = useTestoInAttesa(scritta?.text ?? "", (s) => void prova(s, acceso))
  return (
    <div className={acceso ? "al-imp__sel-riga" : "al-imp__sel-riga al-imp__sel-riga--spenta"}>
      <Accensione
        nome={t("selection.formula")}
        misura={t("selection.formula.switch")}
        acceso={acceso}
        cambia={() => void prova(testo, !acceso)}
        formato={formato}
      />
      <span className="al-imp__sel-campi">
        <input
          type="text"
          value={testo}
          onChange={(e) => cambia(e.target.value)}
          aria-label={t("selection.formula")}
          aria-invalid={errore ? "true" : "false"}
          spellCheck={false}
          placeholder={t("selection.formula.placeholder")}
          className="al-campo al-imp__sel-formula"
        />
      </span>
      <span className="al-colonna al-spazio-2 al-testo al-testo--piccolo al-testo--tenue al-riducibile">
        {t("settings.selection.formula.source")}
        {errore && (
          <span className="al-imp__testo-20 al-tinta--male al-peso-600" aria-live="assertive">
            {`\u2715 ${t(`selection.formula.err.${errore.problem}` as Chiave, { parola: errore.word })}`}
          </span>
        )}
      </span>
    </div>
  )
}
