import type { ReactNode } from "react"

import type { PlannerFrame, SensorOut, SetupFrame } from "./api/planner"
import type { components } from "./api/schema"
import { trattieni } from "./componenti/Finestra"
import { Pillola, type Esito } from "./componenti/Pillola"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { type Chiave, alPiu, decimali, numero, oreEMinuti, t, maiuscola, minuscola } from "./i18n"
import { campoScritto } from "./PlannerDati"

// How the object fits a setup's field: fits, fits rotated, out, or unknown.
type Fit = SetupFrame["fit"]
// What a sensor is made for (deep sky, planetary, solar, other): groups the trial's sensors.
type Use = components["schemas"]["Use"]

// [C N.I.N.A. Framing Assistant: overlapPercentage = 0.2] and the tavola's other two (959)
const SOVRAPPOSIZIONI = [10, 20, 30]
// [T] Planner v84 952: the reducers and Barlows offered
const FATTORI = [0.8, 1, 1.5, 2]
// each sensor group's name: the words the Planner's modes and catalogues say too
const USO: Record<Use, Chiave> = {
  deep_sky: "planner.mode.deep",
  planetary: "planner.use.planetary",
  solar: "ui.word.sun",
  other: "planner.criteria.catalogue.other",
}

// pill outcome of how the object fits the field: fits, fits rotated, out, unknown
const FIT: Record<Fit, Esito> = {
  fits: "buona",
  fits_rotated: "incerta",
  out: "incerta",
  unknown: "mancante",
}

/** The fit as a pill: word and sign, never the colour alone. */
export function PillolaDelCampo({ fit, breve = false }: { fit: Fit; breve?: boolean }) {
  return (
    <Pillola
      esito={FIT[fit]}
      dimensione="piccola"
      testo={t(
        breve && fit === "unknown"
          ? "ui.word.dash"
          : (`planner.frame.${breve ? "fitShort" : "fit"}.${fit}` as Chiave),
      )}
    />
  )
}

// The field and scale shared by a rig's field and the trial setup's: what campoEScala writes.
type Campo = { width_deg: number; height_deg: number; scale_arcsec_px: number }

/** Field and scale written, the setup's and the trial's. */
function campoEScala(c: Campo): { campo: string; scala: string } {
  return {
    campo: campoScritto(c.width_deg, c.height_deg),
    scala: t("planner.setup.scale", { s: decimali(c.scale_arcsec_px, 2) }),
  }
}

/** Field, scale and focal ratio, as the setup's card (ADR 0021). */
export function rigaDelCampo(s: SetupFrame): string {
  return t("planner.setup.field", {
    ...campoEScala(s),
    f: s.focal_ratio === null ? "" : t("gear.rig.ratio", { n: alPiu(s.focal_ratio, 1) }),
  }).replace(/ \u{00b7} $/u, "")
}

/** The sampling word as Meteo says it, and the advice of planner.md "I consigli". */
export function campionamento(s: SetupFrame): string {
  const c = s.sampling.seeing_class
  if (c === null) return ""
  const parola = t(`meteo.sampling.${c}` as Chiave)
  const p = s.sampling.pixel_max_um
  const consiglio =
    c === "over"
      ? t("planner.setup.advice.over", { s: decimali(s.sampling.bin2_scale, 2) })
      : c === "ideal"
        ? ""
        : p === null
          ? t("planner.setup.advice.under")
          : t("planner.setup.advice.under.pixel", { p: alPiu(p, 1) })
  return [parola, consiglio].filter(Boolean).join(" \u{00b7} ")
}

/** The seeing's line under the setups, one per state of the route. */
export function notaDelSeeing(campo: PlannerFrame | undefined, sito: string): string {
  if (!campo) return ""
  if (campo.seeing_state === "known" && campo.seeing_arcsec !== null)
    return t("planner.setup.seeing.known", { sito, s: alPiu(campo.seeing_arcsec, 1) })
  return t(`planner.setup.seeing.${campo.seeing_state}` as Chiave)
}

// [T] Planner v139 174-188, PlannerSolare2 31-38, PlannerEventi2 21-31: the popovers' places, under the top bar,
// Mosaico above the ruler (the phone moves them in vecchio/telefono.css until step 48)
const POSTI = {
  setup: "al-pannello al-pannello--sopra al-plan__strato-43 al-entra",
  prova: "al-pannello al-pannello--sopra al-plan__strato-44 al-entra",
  mosaico: "al-pannello al-pannello--sopra al-plan__strato-45 al-entra",
  corpo: "al-c-planner-solare__strato-24 al-fondo--carta al-ombra-3 al-tinta--testo",
  setupSolare: "al-c-planner-solare__strato-25 al-fondo--carta al-ombra-3 al-tinta--testo",
  eventi: "al-c-planner-eventi__strato-11 al-fondo--carta al-ombra-3 al-tinta--testo",
  setupEventi: "al-c-planner-eventi__strato-12 al-fondo--carta al-ombra-3 al-tinta--testo",
  mosaicoSolare: "al-c-planner-solare__strato-26 al-fondo--carta al-ombra-3 al-tinta--testo",
} as const

/** The veil and the box of a popover: a click on the veil closes, Esc too, Tab stays inside. */
export function Riquadro({
  onChiudi,
  posto,
  aria,
  children,
}: {
  onChiudi: () => void
  posto: keyof typeof POSTI
  aria: string
  children: ReactNode
}) {
  return (
    <>
      <div aria-hidden="true" onClick={onChiudi} className="al-plan__strato-42" />
      <div
        role="dialog"
        aria-label={aria}
        onKeyDown={(e) => {
          if (e.key === "Escape") {
            e.stopPropagation()
            onChiudi()
          } else trattieni(e)
        }}
        className={`${POSTI[posto]}`}
      >
        {children}
      </div>
    </>
  )
}

/** A rig in the Setup popover: its field on the object, its project and frames, if chosen. */
export interface RigaSetup {
  id: number
  nome: string
  campo: SetupFrame | null
  /** No field in Attrezzatura: 409 no_field, or none written. */
  senzaCampo: boolean
  progetto: string | null
  frame: string | null
  sel: boolean
}

// The line under a rig's name: its field or why none, the fit, sampling, project and frames.
function sottoDelSetup(c: RigaSetup, carico: boolean): string {
  const campo = c.senzaCampo
    ? t("planner.setup.noField")
    : c.campo
      ? rigaDelCampo(c.campo)
      : carico
        ? t("planner.setup.loading")
        : "\u{2014}"
  return [
    campo,
    c.campo && c.campo.fit !== "unknown"
      ? t(`planner.frame.fitShort.${c.campo.fit}` as Chiave)
      : "",
    c.campo ? campionamento(c.campo) : "",
    c.progetto ? `\u{25cf} ${c.progetto}` : "",
    c.frame ? `\u{25ce} ${c.frame}` : "",
  ]
    .filter(Boolean)
    .join(" \u{00b7} ")
}

/** **Setup** popover (tavola v139 Planner 174-178): each rig as an answer with its field, fit
 *  and sampling; the seeing; the second setup to compare; the trial setup. */
export function SceltaDelSetup({
  righe,
  carico,
  seeing,
  confronto,
  onSetup,
  onProva,
  prova,
  onChiudi,
}: {
  righe: RigaSetup[]
  carico: boolean
  seeing: string
  confronto: { l: string; sel: boolean; on: () => void }[] | null
  onSetup: (id: number) => void
  onProva: () => void
  prova: boolean
  onChiudi: () => void
}) {
  return (
    <Riquadro onChiudi={onChiudi} posto="setup" aria={t("planner.setup.list")}>
      <PillolaScelta
        forma="risposta"
        ruolo="radio"
        fondo="vuoto"
        etichetta={t("planner.setup.list")}
        opzioni={righe.map((c) => ({
          l: c.nome,
          sub: sottoDelSetup(c, carico),
          sel: c.sel,
          no: c.senzaCampo,
          on: () => onSetup(c.id),
        }))}
      />
      {seeing && (
        <span className="al-plan__testo-46 al-testo al-testo--nota al-testo--tenue">{seeing}</span>
      )}
      {confronto && (
        <>
          <span className="al-divisore" aria-hidden="true" />
          <div className="al-plan__colonna-19">
            <span className="al-testo al-testo--nota al-testo--tenue">
              {t("planner.setup.compare")}
            </span>
            <span className="al-riga al-riga--estesa al-a-capo al-spazio-2">
              <PillolaScelta
                ruolo="radio"
                etichetta={t("planner.setup.compare.aria")}
                opzioni={confronto}
              />
            </span>
          </div>
        </>
      )}
      <span className="al-divisore" aria-hidden="true" />
      <button
        type="button"
        className="al-bottone al-bottone--riga al-colonna al-colonna--a-sinistra al-spazio-1 al-testo--pieno"
        onClick={onProva}
        data-acceso={prova}
      >
        <b className="al-testo al-testo--testo al-testo--forte">{t("planner.setup.trial")}</b>
        <span className="al-testo al-testo--nota al-testo--tenue">
          {t("planner.setup.trial.sub")}
        </span>
      </button>
    </Riquadro>
  )
}

/** The trial setup as typed: focal, reducer or Barlow factor, chosen sensor, mono or colour. */
export interface Prova {
  focale: string
  fattore: number
  sensore: string | null
  camera: "mono" | "color"
}

/** The sensors we know, grouped by what they are made for. */
export function TendinaDeiSensori({
  gruppi,
  scelto,
  onScelto,
}: {
  gruppi: { use: Use; sensors: SensorOut[] }[]
  scelto: string | null
  onScelto: (id: string) => void
}) {
  return (
    <label className="al-colonna al-spazio-2 al-testo al-testo--nota al-testo--tenue">
      {t("ui.word.sensor")}
      <select
        className="al-tendina al-tendina--piena"
        value={scelto ?? ""}
        onChange={(e) => onScelto(e.target.value)}
      >
        {gruppi.map((g) => (
          <optgroup key={g.use} label={maiuscola(t(USO[g.use]))}>
            {g.sensors.map((s) => (
              <option key={`${g.use}-${s.id}`} value={s.id}>
                {t("planner.trial.sensor.v", { nome: s.name, px: alPiu(s.pixel_um, 2) })}
              </option>
            ))}
          </optgroup>
        ))}
      </select>
    </label>
  )
}

/** **Setup virtuale** (tavola v139 Planner 179-187): focal, reducer, sensor, camera; never
 *  saved. */
export function SetupVirtuale({
  prova,
  onProva,
  gruppi,
  sensoriCarico,
  campo,
  onUsa,
  tornaA,
  onTorna,
  onChiudi,
}: {
  prova: Prova
  onProva: (p: Prova) => void
  gruppi: { use: Use; sensors: SensorOut[] }[]
  sensoriCarico: boolean
  campo: SetupFrame | null
  onUsa: (() => void) | null
  tornaA: string | null
  onTorna: () => void
  onChiudi: () => void
}) {
  const vuoto = !sensoriCarico && gruppi.every((g) => g.sensors.length === 0)
  return (
    <Riquadro onChiudi={onChiudi} posto="prova" aria={t("planner.trial.title")}>
      <span className="al-riga al-riga--base al-tra al-spazio-3">
        <b className="al-testo al-testo--medio al-testo--forte">{t("planner.trial.title")}</b>
        <span className="al-testo al-testo--nota al-testo--tenue">
          {minuscola(t("planner.save.cannot"))}
        </span>
      </span>
      <div className="al-plan__griglia-4">
        <label className="al-colonna al-spazio-2 al-testo al-testo--nota al-testo--tenue">
          {t("planner.trial.focal")}
          <input
            className="al-campo al-campo--piena"
            type="text"
            inputMode="numeric"
            value={prova.focale}
            onChange={(e) => onProva({ ...prova, focale: e.target.value.replace(/[^0-9]/g, "") })}
          />
        </label>
        <span className="al-colonna al-spazio-2 al-testo al-testo--nota al-testo--tenue">
          {t("planner.trial.factor")}
          <span className="al-riga al-riga--estesa al-spazio-2">
            <PillolaScelta
              ruolo="radio"
              etichetta={t("planner.trial.factor")}
              opzioni={FATTORI.map((x) => ({
                l: t("planner.trial.factor.v", { x: alPiu(x, 1) }),
                sel: prova.fattore === x,
                on: () => onProva({ ...prova, fattore: x }),
              }))}
            />
          </span>
        </span>
      </div>
      <TendinaDeiSensori
        gruppi={gruppi}
        scelto={prova.sensore}
        onScelto={(sensore) => onProva({ ...prova, sensore })}
      />
      {vuoto && (
        <span className="al-testo al-testo--nota al-testo--tenue">
          {t("planner.trial.sensors.none")}
        </span>
      )}
      <span className="al-riga al-riga--estesa al-spazio-2">
        <PillolaScelta
          ruolo="radio"
          etichetta={maiuscola(t("kind.camera"))}
          opzioni={(["mono", "color"] as const).map((k) => ({
            l: maiuscola(t(k === "mono" ? "ui.word.mono" : "ui.word.colour")),
            sel: prova.camera === k,
            on: () => onProva({ ...prova, camera: k }),
          }))}
        />
      </span>
      <span className="al-plan__testo-49 al-interno al-testo al-testo--piccolo">
        {campo ? t("planner.trial.field", campoEScala(campo)) : t("planner.trial.field.none")}
      </span>
      <span className="al-riga al-riga--estesa al-spazio-3">
        <button
          type="button"
          className="al-bottone al-bottone--pieno al-flessibile"
          onClick={() => onUsa?.()}
          aria-disabled={onUsa === null || undefined}
        >
          {t("planner.trial.use")}
        </button>
        {tornaA !== null && (
          <button type="button" className="al-bottone al-bottone--tenue" onClick={onTorna}>
            {t("planner.trial.back", { setup: tornaA })}
          </button>
        )}
      </span>
    </Riquadro>
  )
}

/** **Mosaico** (tavola v139 Planner 188-192): columns and rows as counters, overlap, the whole
 *  field and the fit. */
export function SceltaDelMosaico({
  cols,
  rows,
  sovrapposizione,
  campo,
  massimo,
  onMosaico,
  onChiudi,
}: {
  cols: number
  rows: number
  sovrapposizione: number
  campo: SetupFrame | null
  /** Panels a side the API takes; null before the frame: "+" off. */
  massimo: number | null
  onMosaico: (m: { cols: number; rows: number; ov: number }) => void
  onChiudi: () => void
}) {
  const m = t("planner.frame.mosaic.grid", { c: numero(cols), r: numero(rows) })
  const passo = (l: string, v: number, meno: Chiave, piu: Chiave, cambia: (n: number) => void) => (
    <span className="al-riga al-tra al-spazio-3">
      <span className="al-testo al-testo--testo">{l}</span>
      <PillolaScelta
        forma="contatore"
        etichetta={l}
        opzioni={[
          {
            l: numero(v),
            meno: v > 1 ? () => cambia(v - 1) : undefined,
            piu: v < (massimo ?? v) ? () => cambia(v + 1) : undefined,
            menoL: t(meno),
            piuL: t(piu),
          },
        ]}
      />
    </span>
  )
  return (
    <Riquadro onChiudi={onChiudi} posto="mosaico" aria={maiuscola(t("ui.word.mosaic"))}>
      <span className="al-riga al-riga--base al-tra al-spazio-3">
        <b className="al-testo al-testo--medio al-testo--forte">{maiuscola(t("ui.word.mosaic"))}</b>
        <span className="al-testo al-testo--piccolo al-testo--tenue">
          {campo
            ? `${m} \u{00b7} ${campoScritto(campo.total_width_deg, campo.total_height_deg)}`
            : m}
        </span>
      </span>
      {passo(
        t("planner.frame.mosaic.cols"),
        cols,
        "planner.frame.mosaic.colLess",
        "planner.frame.mosaic.colMore",
        (n) => onMosaico({ cols: n, rows, ov: sovrapposizione }),
      )}
      {passo(
        t("planner.frame.mosaic.rows"),
        rows,
        "planner.frame.mosaic.rowLess",
        "planner.frame.mosaic.rowMore",
        (n) => onMosaico({ cols, rows: n, ov: sovrapposizione }),
      )}
      {cols * rows > 1 && (
        <span className="al-riga al-tra al-spazio-3">
          <span className="al-colonna">
            <span className="al-testo al-testo--testo">{t("planner.frame.mosaic.overlap")}</span>
          </span>
          <span className="al-riga al-riga--estesa al-spazio-2">
            <PillolaScelta
              ruolo="radio"
              etichetta={t("planner.frame.mosaic.overlap")}
              opzioni={SOVRAPPOSIZIONI.map((o) => ({
                l: `${numero(o)}%`,
                sel: sovrapposizione === o,
                on: () => onMosaico({ cols, rows, ov: o }),
              }))}
            />
          </span>
        </span>
      )}
      <span className="al-riga al-tra al-spazio-3">
        {campo ? <PillolaDelCampo fit={campo.fit} /> : <span />}
        <button type="button" className="al-bottone al-bottone--pieno" onClick={onChiudi}>
          {maiuscola(t("ui.word.done"))}
        </button>
      </span>
    </Riquadro>
  )
}

/** "i tuoi frame: 9 h 10, 412 frame". */
export function frameDelSetup(oreFatte: number, frame: number): string {
  return t("planner.setup.frames", { ore: oreEMinuti(oreFatte), n: numero(frame) })
}
