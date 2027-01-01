/**
 * **Selezione dei frame** (tavola v82, `Selezione dei frame.dc.html`; contratto `selezione.md`):
 * prima dello stacking si guardano i frame delle notti scelte, le soglie segnano, l'utente decide,
 * poi li sposta in "scartate". Sul telefono si guarda e basta. Stati, conti e soglie sono
 * dell'API; la pagina sceglie cosa mostrare e manda i gesti.
 */
import { useQueryClient } from "@tanstack/react-query"
import { type ReactNode, useEffect, useState } from "react"
import { Link, useNavigate, useSearchParams } from "react-router"

import { api } from "./api/client"
import type { components } from "./api/schema"
import { Avviso, NonDisponibile } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { Pagina } from "./componenti/Pagina"
import { Pillola } from "./componenti/Pillola"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { Scheletro } from "./componenti/Scheletro"
import { useFormato } from "./componenti/formato"
import { SceltaIcone } from "./componenti/SceltaIcone"
import { type Formato, Tema } from "./componenti/Tema"
import { numero, peso, t, maiuscola } from "./i18n"
import { tintaDi } from "./MisureDati"
import { idDi } from "./scritto"
import { type Bozza, type ErroreFormula, Soglie } from "./SelezioneSoglie"
import {
  ALTRE_MISURE,
  CHIAVE,
  cifre,
  type FrameG,
  type Piano,
  MISURE,
  PILLOLA_GIUDIZIO,
  ProgettoAssente,
  SEGNO,
  daScartare,
  giudizioDi,
  nomeLinguetta,
  nomeMisura,
  sceltaDi,
  statoDi,
  useDettaglio,
  useGrafico,
  useVista,
  valore,
  type Vista,
} from "./SelezioneDati"
import {
  Avvisi,
  Barra,
  BarraSelezione,
  ChiediElimina,
  ChiediSposta,
  DaScartare,
  InScartate,
  useGestiFile,
} from "./SelezioneFile"
import { type Giudizio, Grafico, type Usa } from "./SelezioneGrafico"
import { IlFrame, SoglieApplicate } from "./SelezioneRiquadro"
import { LaScelta, type Mese, type Partenza, type Parti, meseDi } from "./SelezioneScelta"

// A frame chosen by hand: discard, keep, or null to give it back to the rows.
type Scelta = components["schemas"]["ChoiceIn"]["choice"]
// One undoable gesture for Annulla: each frame it touched with the choice it had before.
type Passo = { id: number; prima: Scelta }[]

// how many manual keep/discard steps Undo remembers
const STORIA = 30 // [D tavola v82: \u00abAnnulla\u00bb, gli ultimi 30 gesti]
// measures that need to know where the frame was taken
const DAL_SITO = new Set(["altitude", "moon_altitude", "moon_separation", "moon_illumination"])
// measures a selection threshold can be set on from the chart
const REGOLE = new Set([
  "fwhm",
  "stars",
  "snr",
  "background",
  "eccentricity",
  "altitude",
  "signal_weight",
  "trails",
  "sky_rate",
  "moon_altitude",
  "moon_separation",
  "moon_illumination",
])

/** Scelte a mano, una richiesta per frame; ritorna lo stato di prima per Annulla. */
async function scrivi(ids: { id: number; scelta: Scelta }[]): Promise<boolean> {
  for (const x of ids) {
    const { error } = await api.PUT("/api/v1/selection/frames/{frame_id}/choice", {
      params: { path: { frame_id: x.id } },
      body: { choice: x.scelta },
    })
    if (error) return false
  }
  return true
}

/** Tieni (tavola, `tieni`): a mano se le soglie lo scarterebbero, se no torna alle soglie. */
function perTenere(f: FrameG): Scelta {
  if (f.state === "discard") return "keep"
  return f.verdicts.some((v) => !v.at_limit) ? "keep" : null
}

// page notice when there are no nights to select frames from, linking to folder settings
function Vuoto({ formato }: { formato: Formato }) {
  const vai = useNavigate()
  return (
    <Avviso
      tipo="pagina"
      formato={formato}
      segno="?"
      titolo={t("selection.empty")}
      azione={t("selection.empty.how")}
      onAzione={() => void vai("/impostazioni/cartelle")}
    />
  )
}

// frame selection page head (board v139): title and settings link; the phone keeps its v76 line
function Testa({ tel }: { tel: boolean }) {
  if (tel)
    return (
      <span className="al-testo al-testo--piccolo al-testo--tenue">
        {t("selection.lead.phone")}
      </span>
    )
  return (
    <div className="al-sel__riga-1">
      <div className="al-colonna al-spazio-2 al-riducibile">
        <h1 className="al-titolo-pagina">{t("nav.selection")}</h1>
      </div>
      <Link
        to="/impostazioni/selezione"
        className="al-bottone al-bottone--tenue al-bottone--icona"
        aria-label={t("selection.settings")}
        title={t("selection.settings.title")}
      >
        {"\u2197"}
      </Link>
    </div>
  )
}

// where the frames come from and their view: board v139 starts from a project in progress; a
// night or a project asked by link starts there. The nights' view lists the projects too.
function useFonte() {
  const [indirizzo] = useSearchParams()
  const [notti, setNotti] = useState<string[]>(() => indirizzo.getAll("notte"))
  const [parti, setParti] = useState<Parti>(() => (indirizzo.has("notte") ? "notte" : "progetto"))
  const [progetto, setProgetto] = useState<number | null>(() => idDi(indirizzo.get("progetto")))
  const base = useVista({ notti: parti === "notte" ? notti : [], progetto: null })
  const progetti = base.data?.projects ?? []
  const scelto = parti === "progetto" ? (progetto ?? progetti[0]?.id ?? null) : null
  const delProgetto = useVista({ notti: [], progetto: scelto }, scelto !== null)
  // a project asked that is not there: the first in progress, as the board, else the nights
  const assente = delProgetto.error instanceof ProgettoAssente && progetto !== null
  useEffect(() => {
    if (!assente || !base.data) return
    setProgetto(null)
    if (!base.data.projects.length) setParti("notte")
  }, [assente, base.data])
  const partenza: Partenza = { parti, setParti, progetti, scelto, scegli: setProgetto }
  return { vista: scelto === null ? base : delProgetto, partenza, setNotti }
}

// frame selection page: the chosen nights' or project's frames, loading, failure or empty notice
export function Selezione() {
  const formato = useFormato()
  const { vista, partenza, setNotti } = useFonte()
  const v = vista.data

  let corpo: ReactNode
  if (vista.isPending)
    corpo = (
      <Scheletro
        formato={formato}
        carte={[{ h: "420px" }, { h: "96px" }, { h: "520px" }]}
        griglia="repeat(1,minmax(0,1fr))"
      />
    )
  else if (!v)
    corpo = (
      <NonDisponibile
        formato={formato}
        titolo={t("selection.failed")}
        riprova={() => void vista.refetch()}
      />
    )
  else if (!v.nights.length) corpo = <Vuoto formato={formato} />
  else if (partenza.parti === "progetto" && partenza.scelto === null)
    corpo = <LaScelta vista={null} partenza={partenza} calendario={null} formato={formato} />
  else corpo = <Piena vista={v} partenza={partenza} setNotti={setNotti} formato={formato} />
  return (
    <Pagina formato={formato}>
      <Tema foglio="nuovo">
        <div className="al-sel__colonna-1">
          <Testa tel={formato === "telefono"} />
          {corpo}
        </div>
      </Tema>
    </Pagina>
  )
}

// frame selection with data: night calendar, measure chart, thresholds, frame preview and files
function Piena({
  vista,
  partenza,
  setNotti,
  formato,
}: {
  vista: Vista
  partenza: Partenza
  setNotti: (n: string[]) => void
  formato: Formato
}) {
  const tel = formato === "telefono"
  const cache = useQueryClient()
  const rileggi = () => cache.invalidateQueries({ queryKey: CHIAVE })
  const [mese, setMese] = useState<Mese | null>(null)
  const ultima = vista.chosen.at(-1)
  const meseV =
    mese ?? (ultima ? meseDi(ultima) : meseDi(vista.nights.at(-1)?.date ?? "2026-01-01"))
  const tocca = (data: string) => {
    const c = vista.chosen.includes(data)
      ? vista.chosen.filter((x) => x !== data)
      : [...vista.chosen, data]
    if (c.length) setNotti(c)
  }
  const [tab, setTab] = useState<string | null>(null)
  const linguetta = vista.tabs.find((x) => x.key === tab) ?? vista.tabs[0] ?? null
  const fonte =
    partenza.parti === "progetto"
      ? { notti: [], progetto: partenza.scelto }
      : { notti: vista.chosen, progetto: null }
  const grafico = useGrafico(fonte, linguetta?.key ?? null)
  const g = grafico.data
  const [misura, setMisura] = useState("fwhm")
  const [misuraB, setMisuraB] = useState<string | null>(null)
  const [linee, setLinee] = useState(false)
  const [perValore, setPerValore] = useState(false)
  const [dubbi, setDubbi] = useState(true)
  const [cur, setCur] = useState<number | null>(null)
  const [sel, setSel] = useState<Set<number>>(new Set())
  const [storia, setStoria] = useState<Passo[]>([])
  const [finestra, setFinestra] = useState<"sposta" | { piano: Piano; cambiato: boolean } | null>(
    null,
  )
  const [errore, setErrore] = useState<(ErroreFormula & { key: string }) | null>(null)
  const [setup, setSetup] = useState<string | null>(null)

  const tutti = g?.frames ?? []
  const nomi = new Map(tutti.map((f) => [f.id, f.name ?? ""]))
  const cartelle = new Map(
    [...vista.discard.folders, ...vista.aside.folders].flatMap((d) =>
      d.frame_ids.map((id) => [id, d.path ?? ""] as const),
    ),
  )
  const gesti = useGestiFile(
    (id) => cartelle.get(id) ?? "",
    (id) => nomi.get(id) ?? "",
  )
  const gruppi = new Map((g?.groups ?? []).map((x) => [x.key, x]))
  const arcsec = (f: FrameG) => gruppi.get(f.group)?.arcsec ?? true

  let frames =
    tel && dubbi
      ? tutti.filter((f) => daScartare(statoDi(f)) || f.verdicts.some((x) => x.at_limit))
      : tutti
  if (perValore) {
    const con = frames.filter((f) => f.values[misura] !== undefined)
    const senza = frames.filter((f) => f.values[misura] === undefined)
    frames = [...con]
      .sort((a, b) => (a.values[misura] ?? 0) - (b.values[misura] ?? 0))
      .concat(senza)
  }
  const curF =
    frames.find((f) => f.id === cur) ?? frames.find((f) => daScartare(statoDi(f))) ?? frames[0]
  const iCur = curF ? frames.indexOf(curF) : -1
  const gCur = curF ? gruppi.get(curF.group) : undefined
  const setups = [...new Map((g?.groups ?? []).map((x) => [x.setup_name ?? "", x])).keys()]
  const skP =
    setup !== null && setups.includes(setup) ? setup : (gCur?.setup_name ?? setups[0] ?? "")
  const gP =
    gCur && (gCur.setup_name ?? "") === skP
      ? gCur
      : (g?.groups ?? []).find((x) => (x.setup_name ?? "") === skP)
  const dettaglio = useDettaglio(gP?.key ?? null).data
  const solo = g && g.groups.length === 1 ? g.groups[0] : undefined
  const regola = solo?.rules.find((r) => r.measure === misura)
  const soglia = regola && regola.enabled && regola.bound !== null ? regola.bound : null

  const scelte = async (ids: { id: number; scelta: Scelta }[]) => {
    const prima = ids.map((x) => ({
      id: x.id,
      prima: sceltaDi(tutti.find((f) => f.id === x.id) as FrameG),
    }))
    if (!(await scrivi(ids))) gesti.setMessaggio({ segno: "!", titolo: t("state.scanBusy") })
    else setStoria((s) => [...s, prima].slice(-STORIA))
    await rileggi()
  }
  const qui = (ids: number[]) => tutti.filter((f) => ids.includes(f.id) && !f.in_scartate)
  const scarta = (ids: number[]) =>
    void scelte(qui(ids).map((f) => ({ id: f.id, scelta: "discard" as Scelta })))
  const tieni = (ids: number[]) =>
    void scelte(
      qui(ids)
        .filter((f) => f.state !== "kept")
        .map((f) => ({ id: f.id, scelta: perTenere(f) })),
    )
  const alleSoglie = (ids: number[]) =>
    void scelte(qui(ids).map((f) => ({ id: f.id, scelta: null })))
  const annulla = storia.length
    ? () => {
        const ultimo = storia.at(-1) ?? []
        setStoria(storia.slice(0, -1))
        void scrivi(ultimo.map((x) => ({ id: x.id, scelta: x.prima }))).then(rileggi)
      }
    : null

  const manda = async (key: string, b: Bozza) => {
    if (b.expression) {
      // si legge prima, senza scrivere: una formula a meta' non e' un errore della rete
      const letta = await api.GET("/api/v1/selection/expression", {
        params: { query: { text: b.expression.text } },
      })
      if (letta.data?.problem) {
        setErrore({ key, problem: letta.data.problem, word: letta.data.word })
        return
      }
    }
    const { error } = await api.PUT("/api/v1/selection/group/draft", {
      params: { query: { key } },
      body: b,
    })
    type Rifiuto = { code?: string } & Partial<ErroreFormula>
    const d = (error as { detail?: Rifiuto } | undefined)?.detail
    if (d?.code === "expression") {
      if (d.problem) setErrore({ key, problem: d.problem, word: d.word ?? "" })
    } else if (error) gesti.setMessaggio({ segno: "!", titolo: t("state.scanBusy") })
    else if (b.expression) setErrore(null)
    await rileggi()
  }
  const applica = async (key: string) => {
    const { error } = await api.POST("/api/v1/selection/group/apply", {
      params: { query: { key } },
    })
    if (error) gesti.setMessaggio({ segno: "!", titolo: t("state.scanBusy") })
    await rileggi()
  }

  const giudizio = (f: FrameG, m: string): Giudizio | null => {
    const r = gruppi.get(f.group)?.rules.find((x) => x.measure === m)
    const z = r ? giudizioDi(f, r) : null
    if (!r || !z || z === "spenta") return null
    const p = PILLOLA_GIUDIZIO[z]
    const sv = r.bound === null ? "" : `${SEGNO[r.comparison]} ${valore(m, r.bound, arcsec(f))}`
    return {
      es: p.es as Giudizio["es"],
      s: p.s,
      t: t("selection.verdict.bound", { giudizio: t(p.t), soglia: sv }),
    }
  }
  const usa = (f: FrameG, val: number): Usa | null => {
    const gr = gruppi.get(f.group)
    const r = gr?.rules.find((x) => x.measure === misura)
    if (!gr || !r || !REGOLE.has(misura) || tel) return null
    const v = Number(val.toFixed(cifre(misura, val)))
    const l = `${nomeMisura(misura)} ${SEGNO[r.comparison]} ${valore(misura, v, gr.arcsec)}`
    const filtro = gr.filter_name ?? t("filters.none")
    return {
      l,
      aria: t("selection.use.aria", { soglia: l, setup: gr.setup_name ?? "", filtro }),
      dove: `${gr.setup_name ?? ""} \u00b7 ${filtro}`,
      inUso: r.enabled && r.kind === "value" && r.amount === v,
      on: () =>
        void manda(gr.key, {
          // solo le righe gia' in bozza e questa (tavola, `upd`)
          rules: [
            ...gr.rules
              .filter((x) => x.origin === "draft" && x.measure !== misura)
              .map((x) => ({
                measure: x.measure,
                enabled: x.enabled,
                kind: x.kind,
                comparison: x.comparison,
                amount: x.amount,
              })),
            {
              measure: r.measure,
              enabled: true,
              kind: "value" as const,
              comparison: r.comparison,
              amount: v,
            },
          ],
          expression: null,
        }),
    }
  }

  const senzaSoglia =
    !REGOLE.has(misura) || soglia !== null
      ? ""
      : solo
        ? t("selection.chart.noRule")
        : t("selection.chart.manyObjects")
  const tace =
    regola?.enabled && regola.kind === "relative" && regola.silent === "few_frames"
      ? t("selection.chart.silent", { n: numero(solo?.measured ?? 0) })
      : ""
  const aiuto = [t(tel ? "selection.chart.help.phone" : "selection.chart.help"), senzaSoglia, tace]
    .filter(Boolean)
    .join(" ")
  const misurati = frames.filter((f) => f.values[misura] !== undefined)
  const vuoto = !linguetta
    ? t("selection.summary.none")
    : misurati.length
      ? ""
      : frames.length && frames.every((f) => f.state === "not_measured")
        ? t("selection.chart.unmeasured")
        : misura === "sky_brightness"
          ? t("selection.chart.noSky")
          : DAL_SITO.has(misura)
            ? t("selection.chart.noSite")
            : t("selection.chart.noneMeasured")
  const selIds = tutti.filter((f) => sel.has(f.id))
  const selAlt = selIds.filter((f) => !f.in_scartate).map((f) => f.id)
  const selMan = selIds
    .filter((f) => f.state === "kept_by_hand" || f.state === "discard_by_hand")
    .map((f) => f.id)
  const selSc = selIds.filter((f) => f.in_scartate).map((f) => f.id)
  const vai = (d: number) => {
    const f = frames[iCur + d]
    if (f) setCur(f.id)
    return f !== undefined && iCur + d < frames.length - 1
  }

  return (
    <>
      <LaScelta
        vista={vista}
        partenza={partenza}
        calendario={{ mese: meseV, setMese, tocca }}
        formato={formato}
      />
      <DaScartare
        vista={vista}
        tel={tel}
        annulla={annulla}
        avanza={gesti.avanza}
        sposta={() => setFinestra("sposta")}
        formato={formato}
      />
      <Carta
        formato={formato}
        padding="var(--sel-carta-pad)"
        gap="s-5"
        etichetta={t("chart.title")}
      >
        <div className="al-comune__riga-66">
          <h2 className="al-testo al-testo--titolo al-testo--forte al-testo--di-fila">
            {t(tel ? "selection.chart.phone" : "chart.title")}
          </h2>
          {tel && (
            <PillolaScelta
              classe="al-scelta--sottili"
              forma="segmentato"
              ruolo="radio"
              misura="piccola"
              etichetta={t("selection.chart.which")}
              formato={formato}
              opzioni={[
                { l: t("selection.chart.doubtful"), sel: dubbi, on: () => setDubbi(true) },
                { l: maiuscola(t("ui.word.all")), sel: !dubbi, on: () => setDubbi(false) },
              ]}
            />
          )}
        </div>
        {!tel && (
          <div className="al-comune__riga-9">
            <PillolaScelta
              classe="al-scelta--sottili"
              forma="segmentato"
              ruolo="radio"
              misura="piccola"
              etichetta={t("ui.word.measure")}
              formato={formato}
              opzioni={MISURE.map((m) => ({
                l: t(m.nome),
                sel: m.k === misura,
                on: () => setMisura(m.k),
              }))}
            />
            <label className="al-riga al-spazio-3 al-testo al-testo--piccolo al-testo--tenue">
              {t("ui.word.otherMeasures")}
              <select
                className="al-tendina"
                value={ALTRE_MISURE.some((m) => m.k === misura) ? misura : ""}
                onChange={(e) => setMisura(e.target.value || "fwhm")}
              >
                <option value="">{"\u2014"}</option>
                {ALTRE_MISURE.map((m) => (
                  <option key={m.k} value={m.k}>
                    {t(m.nome)}
                  </option>
                ))}
              </select>
            </label>
            <label className="al-riga al-spazio-3 al-testo al-testo--piccolo al-testo--tenue">
              {t("selection.measure.compare")}
              <select
                className="al-tendina"
                value={misuraB ?? ""}
                onChange={(e) => setMisuraB(e.target.value || null)}
              >
                <option value="">{t("ui.word.noneF")}</option>
                {[...MISURE, ...ALTRE_MISURE]
                  .filter((m) => m.k !== misura)
                  .map((m) => (
                    <option key={m.k} value={m.k}>
                      {t(m.nome)}
                    </option>
                  ))}
              </select>
            </label>
          </div>
        )}
        <div className="al-sel__riga-11">
          <span className="al-testo al-testo--piccolo al-testo--tenue">
            {maiuscola(t("kind.filter"))}
          </span>
          <PillolaScelta
            ruolo="radio"
            classe="al-sel__filtri al-scelta--sottili"
            etichetta={maiuscola(t("kind.filter"))}
            formato={formato}
            opzioni={vista.tabs.map((x) => ({
              l: nomeLinguetta(x),
              c: t("unit.frames", { n: numero(x.frames) }),
              tinta: tintaDi(x.passband ?? undefined),
              sel: x.key === linguetta?.key,
              on: () => {
                setTab(x.key)
                setCur(null)
                setSel(new Set())
              },
            }))}
          />
          {!tel && (
            <span className="al-testo al-testo--nota al-testo--tenue">
              {t("selection.filter.note")}
            </span>
          )}
          {!tel && (
            <div className="al-comune__riga-62 al-riga al-spazio-3 al-a-destra">
              <SceltaIcone
                etichetta={t("ui.word.view")}
                voci={[
                  {
                    l: t("chart.view.barre"),
                    icona: "barre",
                    sel: !linee,
                    on: () => setLinee(false),
                  },
                  {
                    l: t("chart.view.linee"),
                    icona: "linee",
                    sel: linee,
                    on: () => setLinee(true),
                  },
                ]}
              />
              <select
                value={perValore ? "val" : "ora"}
                onChange={(e) => setPerValore(e.target.value === "val")}
                aria-label={t("ui.word.order")}
                className="al-tendina al-tendina--tondo al-sel__tendina"
              >
                <option value="ora">{maiuscola(t("chart.order.time"))}</option>
                <option value="val">{maiuscola(t("chart.order.value"))}</option>
              </select>
            </div>
          )}
        </div>
        {vuoto && (
          <span className="al-sel__riga-12 al-testo al-testo--testo al-testo--tenue">
            <Pillola forma="segno" esito="mancante" fondo="carta2" />
            {vuoto}
          </span>
        )}
        {!vuoto && (
          <div className="al-sel__centro-3">
            {curF && gCur && (
              <IlFrame
                f={curF}
                dopo={frames[iCur + 1]}
                giro={grafico.dataUpdatedAt}
                i={iCur}
                n={frames.length}
                gruppo={gCur}
                regole={gCur.rules}
                formula={
                  gCur.key === dettaglio?.group.key
                    ? (dettaglio.expression?.enabled ?? false)
                    : false
                }
                cartella={curF.in_scartate ? (cartelle.get(curF.id) ?? "") : null}
                tel={tel}
                vai={vai}
                scarta={() => scarta([curF.id])}
                tieni={() => tieni([curF.id])}
                alleSoglie={() => alleSoglie([curF.id])}
                riporta={() => void gesti.riporta([curF.id], 1)}
              />
            )}
            {tel && gCur && <SoglieApplicate regole={gCur.rules} arcsec={gCur.arcsec} />}
            {!tel && (
              <Grafico
                frames={frames}
                arcsec={arcsec}
                misura={misura}
                misuraB={misuraB}
                linee={linee}
                perValore={perValore}
                tel={tel}
                soglia={soglia}
                cur={curF?.id ?? null}
                scelto={cur !== null}
                sel={sel}
                setCur={setCur}
                setSel={setSel}
                scarta={scarta}
                tieni={tieni}
                usa={usa}
                giudizio={giudizio}
                aiuto={aiuto}
              >
                {dettaglio && gP && (
                  <Soglie
                    dettaglio={dettaglio}
                    totale={t("selection.rules.total", {
                      filtro: linguetta ? nomeLinguetta(linguetta) : "",
                      n: numero(dettaglio.group.discard_by_rules),
                    })}
                    setup={
                      setups.length > 1
                        ? {
                            voci: setups.map((s) => ({ k: s, l: s })),
                            scelto: skP,
                            scegli: setSetup,
                          }
                        : null
                    }
                    errore={errore?.key === gP.key ? errore : null}
                    manda={(b) => void manda(gP.key, b)}
                    applica={() => void applica(gP.key)}
                    formato={formato}
                  />
                )}
              </Grafico>
            )}
          </div>
        )}
      </Carta>
      <Avvisi messaggio={gesti.messaggio} formato={formato} />
      {gesti.avanza && <Barra avanza={gesti.avanza} />}
      {vista.aside.frames > 0 && (
        <InScartate
          vista={vista}
          tel={tel}
          riporta={(ids, n) => void gesti.riporta(ids, n)}
          elimina={() =>
            void gesti
              .piano(vista.aside.frame_ids)
              .then((p) => p && setFinestra({ piano: p, cambiato: false }))
          }
          formato={formato}
        />
      )}
      {gesti.eliminati.n > 0 && (
        <span className="al-testo al-testo--piccolo al-testo--tenue">
          {t("selection.deleted.session", {
            n: numero(gesti.eliminati.n),
            peso: peso(gesti.eliminati.byte),
          })}
        </span>
      )}
      {!tel && sel.size > 0 && (
        <BarraSelezione
          n={selIds.length}
          azioni={[
            ...(selAlt.length
              ? [
                  {
                    l: t("selection.frame.discard"),
                    on: () => {
                      scarta(selAlt)
                      setSel(new Set())
                    },
                    pieno: true,
                  },
                  {
                    l: t("selection.frame.keep"),
                    on: () => {
                      tieni(selAlt)
                      setSel(new Set())
                    },
                  },
                ]
              : []),
            ...(selMan.length
              ? [
                  {
                    l: t("selection.frame.toRules"),
                    on: () => {
                      alleSoglie(selMan)
                      setSel(new Set())
                    },
                  },
                ]
              : []),
            ...(selSc.length
              ? [
                  {
                    l: t("selection.aside.return"),
                    on: () => {
                      void gesti.riporta(selSc, 1)
                      setSel(new Set())
                    },
                  },
                ]
              : []),
          ]}
          togli={() => setSel(new Set())}
        />
      )}
      {finestra === "sposta" && (
        <ChiediSposta
          vista={vista}
          chiudi={() => setFinestra(null)}
          ok={() => {
            setFinestra(null)
            void gesti.sposta(vista.discard.frame_ids, vista.discard.folders.length)
          }}
          formato={formato}
        />
      )}
      {finestra && finestra !== "sposta" && (
        <ChiediElimina
          piano={finestra.piano}
          cambiato={finestra.cambiato}
          chiudi={() => setFinestra(null)}
          ok={() => {
            const p = finestra.piano
            setFinestra(null)
            void gesti
              .elimina(p)
              .then((nuovo) => nuovo && setFinestra({ piano: nuovo, cambiato: true }))
          }}
          formato={formato}
        />
      )}
    </>
  )
}
