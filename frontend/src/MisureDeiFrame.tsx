/**
 * Le misure dei frame (tavola v139, `componenti/MisureFrame.dc.html`): di una notte coi suoi
 * oggetti a gruppi, di un oggetto con le sue notti (`tipo`). Le tessere con mediane e quartili,
 * le altre misure, frame per frame, il frame scelto, i gruppi a confronto, la tabella per filtro,
 * tilt e curvatura. Il componente sceglie e scrive: i conti sono dell'API.
 */
import { type ChangeEvent, useState } from "react"

import { PillolaScelta, type OpzioneScelta } from "./componenti/PillolaScelta"
import { Carta } from "./componenti/Carta"
import { TesseraMisura } from "./componenti/TesseraMisura"
import { type Formato, Tema } from "./componenti/Tema"
import { nomeDelFiltro } from "./FiltriUsati"
import { type Chiave, numero, t, maiuscola, minuscola } from "./i18n"
import {
  ALTRE,
  DAL_SETUP,
  giudizio,
  type EsitoDelGruppo,
  type Insieme,
  type Misure,
  PILASTRO,
  type Scelta,
  TESSERE,
  type Tessera,
  type Tipo,
  curvatura,
  diversi,
  filtriDi,
  insieme,
  latoDelPilastro,
  tintaDi,
  linea,
  nomeDelGruppo,
  nomeDi,
  quartili,
  quartiliDellaCurvatura,
  scritto,
  statistica,
} from "./MisureDati"
import { FramePerFrame } from "./FramePerFrame"
import { lettoDalBrowser, scrittoNelBrowser } from "./memoriaDelBrowser"
import { AConfronto, IlFrame, PerFiltro } from "./MisureSezioni"
import { TiltCurvatura } from "./TiltCurvatura"

// browser storage key of the last "other measure" picked
const RICORDA = "astrolog.misure.altra"

// the "other measure" remembered in the browser, if any
const letta = (): string | null => lettoDalBrowser(RICORDA)
// remembers the picked "other measure" in the browser
const ricorda = (v: string | null): void => scrittoNelBrowser(RICORDA, v)

// "Misure dei frame" panel: measure tiles by group and filter, comparison and frame-by-frame chart
export function MisureDeiFrame({
  misure,
  formato,
  tipo = "notte",
  esiti,
  selezione,
}: {
  misure: Misure
  formato: Formato
  tipo?: Tipo
  /** L'esito di ogni gruppo accanto alla sua riga in *A confronto*: le notti dell'oggetto. */
  esiti?: ReadonlyMap<string, EsitoDelGruppo>
  /** La Selezione dei frame della notte (tavola Riepilogo `SEL`): solo nelle Notti. */
  selezione?: string
}) {
  const tel = formato === "telefono"
  const [scelta, setScelta] = useState<Scelta>({ gruppo: null, filtro: null })
  const [altra, setAltra] = useState<string | null>(letta)
  // le due tessere di partenza (tavola, MisureFrame 211)
  const [met, setMet] = useState<string[]>(() =>
    tipo === "oggetto" ? ["fwhm", "snr"] : ["fwhm", "eccentricity"],
  )
  const [cmp, setCmp] = useState<string | null>(null)
  const [sel, setSel] = useState<number | null>(null)

  const set = insieme(misure, scelta.gruppo, scelta.filtro)
  const tutti = insieme(misure, scelta.gruppo, null)
  const filtri = filtriDi(misure, scelta.gruppo)
  const misurati = statistica(set, "hfd_px")?.measured ?? 0
  const scegliFiltro = (f: string | null) => {
    setScelta({ ...scelta, filtro: f })
    setSel(null)
  }
  const opzioni: OpzioneScelta[] = [
    {
      l: t("ui.word.all"),
      c: numero(tutti?.frames ?? 0),
      sel: scelta.filtro === null,
      on: () => scegliFiltro(null),
    },
    ...filtri.map((f) => ({
      l: nomeDelFiltro(f.name),
      c: numero(insieme(misure, scelta.gruppo, f.name)?.frames ?? 0),
      sel: scelta.filtro === f.name,
      tinta: tintaDi(f.passband),
      on: () => scegliFiltro(f.name),
    })),
  ]
  const tocca = (id: string) => {
    const j = met.indexOf(id)
    const ora = met.slice()
    if (j >= 0) {
      if (ora.length > 1) ora.splice(j, 1)
    } else {
      ora.push(id)
      if (ora.length > 2) ora.shift()
    }
    setMet(ora)
  }
  const sceltaAltra = (e: ChangeEvent<HTMLSelectElement>) => {
    const v = e.target.value || null
    const ora = met.filter((k) => k !== altra)
    if (v && v !== PILASTRO) {
      ora.push(v)
      if (ora.length > 2) ora.shift()
    }
    ricorda(v)
    setAltra(v)
    setMet(ora.length ? ora : ["fwhm"])
  }
  const solo = misure.groups.find((o) => o.key === scelta.gruppo)
  const isolato = solo ? nomeDelGruppo(solo) : null
  const tessere = [
    ...TESSERE,
    ...(altra ? [{ id: altra, nome: nomeDi(altra), chiave: altra }] : []),
  ]

  return (
    <Tema foglio="nuovo">
      <div className="al-c-misure-frame__colonna-1 al-tinta--testo" data-formato={formato}>
        <Carta
          etichetta={t("ui.frameMeasures")}
          padding={tel ? 0 : "s-6 s-7"}
          gap="s-5"
          formato={formato}
        >
          <div className="al-c-misure-frame__riga-1 al-c-misure-frame__testa">
            <h2 className="al-testo al-testo--titolo al-testo--forte">{t("ui.frameMeasures")}</h2>
          </div>
          <div className="al-c-misure-frame__riga-2">
            <PillolaScelta
              ruolo="radio"
              classe="al-scelta--sottili"
              scorre={tel}
              opzioni={opzioni}
              etichetta={maiuscola(t("kind.filter"))}
              formato={formato}
            />
            <span className="al-testo al-testo--testo al-testo--tenue">
              {t("measures.of", { m: numero(misurati), n: numero(set?.frames ?? 0) })}
            </span>
            {(set?.pending ?? misure.pending) > 0 && (
              <span className="al-c-misure-frame__riga-5 al-testo al-testo--testo al-testo--tenue">
                <span className="al-in-corso--punto" aria-hidden="true" />
                {t("measures.pending")}
              </span>
            )}
            {isolato && (
              <button
                type="button"
                className="al-bottone al-c-misure-frame__riga-6 al-testo al-testo--piccolo al-testo--forte"
                onClick={() => setScelta({ ...scelta, gruppo: null })}
              >
                {t("measures.only", { n: isolato })}
              </button>
            )}
          </div>
          <div className="al-comune__centro-2 al-c-misure-frame__centro-1--tessere">
            {tessere.map((x) => (
              <UnaTessera
                key={x.id}
                tessera={x}
                set={set}
                perFiltro={statistica(set, x.chiave)?.per_filter === true}
                posto={met.indexOf(x.id)}
                tipo={tipo}
                onTocca={x.id === PILASTRO ? undefined : () => tocca(x.id)}
              />
            ))}
            <div className="al-tessera al-tessera--fissa">
              <span className="al-tessera__nome">{t("ui.word.otherMeasures")}</span>
              <select
                key={altra ?? ""}
                defaultValue={altra ?? ""}
                onChange={sceltaAltra}
                aria-label={t("ui.word.otherMeasures")}
                className="al-tendina al-tendina--tondo al-tendina--piena"
              >
                <option value="">{t(altra ? "measures.other.none" : "action.select")}</option>
                {ALTRE.map((g) => (
                  <optgroup key={g.gruppo} label={maiuscola(t(g.gruppo))}>
                    {g.voci.map((v) => (
                      <option key={v.chiave} value={v.chiave}>
                        {v.nome}
                      </option>
                    ))}
                  </optgroup>
                ))}
              </select>
            </div>
          </div>
        </Carta>
        <FramePerFrame
          misure={misure}
          scelta={scelta}
          met={met}
          sel={sel}
          onSel={setSel}
          selezione={selezione}
          formato={formato}
        />
        <IlFrame
          misure={misure}
          scelta={scelta}
          sel={sel}
          onSel={setSel}
          tipo={tipo}
          formato={formato}
        />
        <AConfronto
          misure={misure}
          scelta={scelta}
          misura={cmp !== null && met.includes(cmp) ? cmp : (met[0] ?? "fwhm")}
          scelte={met}
          onMisura={setCmp}
          tipo={tipo}
          esiti={esiti}
          formato={formato}
          onOggetto={(o) => {
            setScelta({ ...scelta, gruppo: o })
            setSel(null)
          }}
        />
        <PerFiltro
          misure={misure}
          scelta={scelta}
          altra={altra}
          onFiltro={scegliFiltro}
          formato={formato}
        />
        <TiltCurvatura misure={misure} scelta={scelta} formato={formato} />
      </div>
    </Tema>
  )
}

/** Il valore di una tessera: FWHM e HFD in secondi d'arco e pixel, senza scala solo in pixel. */
function valore(x: Tessera, set: Insieme | undefined): { v: string; chiave: string } {
  const s = statistica(set, x.chiave)
  if (x.px) {
    const px = statistica(set, x.px)
    if (s?.median == null) return { v: scritto(x.px, px?.median), chiave: x.px }
    return {
      v: `${scritto(x.chiave, s.median)} \u00B7 ${scritto(x.px, px?.median)}`,
      chiave: x.chiave,
    }
  }
  if (x.id === "curvature") return { v: curvatura(set, "median"), chiave: x.chiave }
  return { v: scritto(x.chiave, s?.median), chiave: x.chiave }
}

// a measure tile's subline: zenith FWHM, saturated stars, SQM unit, or the quartile range
function sotto(x: Tessera, set: Insieme | undefined, chiave: string): string {
  const s = statistica(set, chiave)
  const q = quartili(chiave, s)
  if (x.id === "fwhm") {
    const zenit = statistica(set, "fwhm_zenith_arcsec")?.median
    if (zenit != null) return t("measures.zenith", { v: scritto("fwhm_zenith_arcsec", zenit) })
  }
  if (x.id === "stars") {
    const sature = statistica(set, "saturated")?.median
    if (sature != null && q)
      return `${t("measures.saturated", { n: numero(Math.round(sature)) })} \u00B7 ${q}`
  }
  if (x.id === "sqm" && s?.median != null) return t("measures.sqm.unit")
  if (x.id === "curvature") return quartiliDellaCurvatura(set)
  return q
}

// Why a tile has no median: still measuring, no value, SQM not for this filter, no camera bias.
type Tace = NonNullable<NonNullable<ReturnType<typeof statistica>>["silent"]>

// la tavola dice "in questa notte": nella finestra dell'oggetto la frase resta senza il luogo
const TACE: Record<Tace, Record<Tipo, Chiave>> = {
  measuring: { notte: "measures.pending", oggetto: "measures.pending" },
  no_value: { notte: "measures.none", oggetto: "measures.none" },
  sqm_not_this_filter: { notte: "measures.sqm.notThisFilter", oggetto: "measures.sqm.noLOrColour" },
  needs_camera_bias: { notte: "measures.sqm.needsBias", oggetto: "measures.sqm.needsBias" },
}

// one clickable measure tile: name, median, subline, verdict pills and night sparkline
function UnaTessera({
  tessera: x,
  set,
  perFiltro,
  posto,
  tipo,
  onTocca,
}: {
  tessera: Tessera
  set: Insieme | undefined
  perFiltro: boolean
  posto: number
  tipo: Tipo
  onTocca: (() => void) | undefined
}) {
  const { v: v0, chiave } = valore(x, set)
  const s = statistica(set, chiave)
  const lato = x.id === PILASTRO ? latoDelPilastro(set) : null
  let v = lato?.v ?? v0
  let sub = lato?.sub ?? sotto(x, set, chiave)
  // tessera vuota: il perche' dall'API (tavola MisureFrame 236)
  if (!sub && s?.median == null && s?.silent) sub = t(TACE[s.silent][tipo])
  if (perFiltro) {
    v = minuscola(t("perfilter.title"))
    sub = t("measures.per.filter.why")
  } else if (DAL_SETUP.has(x.chiave) && set?.differs.length) {
    v = t("measures.not.comparable")
    sub = t("measures.not.comparable.why", { r: diversi(set.differs) })
  }
  const fwhmPx = statistica(set, "fwhm_px")?.verdict
  const tag = x.id === "fwhm" && fwhmPx ? t(`measures.sampling.${fwhmPx as "ideal"}`) : ""
  const pillola =
    x.id === "tilt"
      ? giudizio("tilt", s?.verdict)
      : x.id === "sqm"
        ? giudizio("sqm", s?.sky_verdict)
        : undefined
  const d = perFiltro ? "" : linea(s?.trend)
  return (
    <TesseraMisura
      nome={nomeDi(x.id)}
      valore={v}
      sotto={sub || undefined}
      pillola={pillola}
      etichetta={tag || undefined}
      curva={d || undefined}
      scelta={posto === 0 ? "prima" : posto === 1 ? "seconda" : undefined}
      onPremi={onTocca}
    />
  )
}
