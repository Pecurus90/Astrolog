import type { CSSProperties, ReactNode } from "react"

import type { PlannerFrame, SensorOut, SetupFrame } from "./api/planner"
import type { components } from "./api/schema"
import { trattieni } from "./componenti/Finestra"
import { Pillola, type Esito } from "./componenti/Pillola"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { type Chiave, alPiu, decimali, numero, oreEMinuti, t } from "./i18n"
import { campoScritto } from "./PlannerDati"

type Fit = SetupFrame["fit"]
type Use = components["schemas"]["Use"]

// [D tavola v84 Planner:957-958] panels a side, as project_panels.MOSAIC_MAX
export const MOSAICO_MAX = 6
// [C N.I.N.A. Framing Assistant: overlapPercentage = 0.2] and the tavola's other two (959)
const SOVRAPPOSIZIONI = [10, 20, 30]
// [T] Planner v84 952: the reducers and Barlows offered
export const FATTORI = [0.8, 1, 1.5, 2]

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
      testo={t(`planner.frame.${breve ? "fitShort" : "fit"}.${fit}` as Chiave)}
    />
  )
}

/** Field, scale and focal ratio, as the setup's card (ADR 0021). */
export function rigaDelCampo(s: SetupFrame): string {
  return t("planner.setup.field", {
    campo: campoScritto(s.width_deg, s.height_deg),
    scala: t("planner.setup.scale", { s: decimali(s.scale_arcsec_px, 2) }),
    f: s.focal_ratio === null ? "" : t("planner.setup.ratio", { n: alPiu(s.focal_ratio, 1) }),
  }).replace(/ \u{00b7} $/u, "")
}

/** The sampling word as Meteo says it, and the advice of planner.md "I consigli". */
export function campionamento(s: SetupFrame): string {
  const c = s.sampling.seeing_class
  if (c === null) return ""
  const parola = t(
    c === "severe_under" ? "meteo.sampling.under" : (`meteo.sampling.${c}` as Chiave),
  )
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

const VELO: CSSProperties = {
  position: "absolute",
  inset: 0,
  zIndex: 20,
  background: "rgba(0,0,0,.22)",
}
const RIQUADRO: CSSProperties = {
  position: "absolute",
  zIndex: 21,
  boxSizing: "border-box",
  background: "var(--carta)",
  color: "var(--testo)",
  boxShadow: "0 24px 60px rgba(0,0,0,.5)",
  display: "flex",
  flexDirection: "column",
  animation: "alFadeUp .2s ease-out both",
}
const TENUE: CSSProperties = { fontSize: 12, color: "var(--tenue)" }

/** A choice among few (the tavola's `pillC`), as the shared radio pills. */
export function Scelta({
  voci,
  aria,
  flex,
}: {
  voci: { l: string; sel: boolean; on: () => void }[]
  aria: string
  flex?: boolean
}) {
  return (
    <PillolaScelta
      ruolo="radio"
      etichetta={aria}
      classe={flex ? "al-scelta--riempie" : ""}
      opzioni={voci}
    />
  )
}

/** The veil and the box of a popover: a click on the veil closes, Esc too, Tab stays inside. */
export function Riquadro({
  onChiudi,
  stile,
  ruolo,
  aria,
  children,
}: {
  onChiudi: () => void
  stile: CSSProperties
  ruolo: "listbox" | "dialog"
  aria: string
  children: ReactNode
}) {
  return (
    <>
      <div aria-hidden="true" onClick={onChiudi} style={VELO} />
      <div
        role={ruolo === "listbox" ? "listbox" : "dialog"}
        aria-label={aria}
        onKeyDown={(e) => {
          if (e.key === "Escape") {
            e.stopPropagation()
            onChiudi()
          } else trattieni(e)
        }}
        style={{ ...RIQUADRO, ...stile }}
      >
        {children}
      </div>
    </>
  )
}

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

/** **Setup** popover (tavola v84 196-201): each rig with its field, fit and sampling. */
export function SceltaDelSetup({
  righe,
  carico,
  seeing,
  confronto,
  onSetup,
  onProva,
  prova,
  onChiudi,
  posto,
}: {
  /** Where the box goes when not the desktop's place (the phone). */
  posto?: CSSProperties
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
    <Riquadro
      onChiudi={onChiudi}
      ruolo="listbox"
      aria={t("planner.setup.list")}
      stile={{ top: 112, left: 16, width: 380, padding: 6, borderRadius: 22, gap: 2, ...posto }}
    >
      {righe.map((c) => (
        <button
          key={c.id}
          type="button"
          className="al-bottone al-bottone--riga"
          role="option"
          aria-selected={c.sel}
          aria-disabled={c.senzaCampo || undefined}
          onClick={() => !c.senzaCampo && onSetup(c.id)}
          style={{
            display: "grid",
            gridTemplateColumns: "minmax(0,1fr) auto",
            gap: "2px 10px",
            alignItems: "center",
            background: c.sel ? "var(--accento-14)" : "transparent",
            color: "var(--testo)",
          }}
        >
          <b
            style={{
              fontSize: 14,
              fontWeight: 600,
              minWidth: 0,
              overflow: "hidden",
              textOverflow: "ellipsis",
              whiteSpace: "nowrap",
            }}
          >
            {c.nome}
          </b>
          {c.campo ? <PillolaDelCampo fit={c.campo.fit} breve /> : <span />}
          <span style={{ ...TENUE, gridColumn: "1 / -1", fontVariantNumeric: "tabular-nums" }}>
            {c.senzaCampo
              ? t("planner.setup.noField")
              : c.campo
                ? rigaDelCampo(c.campo)
                : carico
                  ? t("planner.setup.loading")
                  : "\u{2014}"}
          </span>
          {c.campo && campionamento(c.campo) && (
            <span style={{ ...TENUE, gridColumn: "1 / -1", textWrap: "pretty" }}>
              {campionamento(c.campo)}
            </span>
          )}
          {c.progetto && (
            <span style={{ gridColumn: "1 / -1", fontSize: 12, textWrap: "pretty" }}>
              {"\u{25cf} "}
              {c.progetto}
            </span>
          )}
          {c.frame && (
            <span style={{ gridColumn: "1 / -1", fontSize: 12, textWrap: "pretty" }}>
              {"\u{25ce} "}
              {c.frame}
            </span>
          )}
        </button>
      ))}
      {seeing && (
        <span style={{ padding: "2px 10px 6px", fontSize: 11, color: "var(--tenue)" }}>
          {seeing}
        </span>
      )}
      {confronto && (
        <>
          <span
            aria-hidden="true"
            style={{ height: 1, margin: "4px 10px", background: "var(--linea)" }}
          />
          <div
            style={{ display: "flex", flexDirection: "column", gap: 6, padding: "6px 12px 8px" }}
          >
            <span style={TENUE}>{t("planner.setup.compare")}</span>
            <span style={{ display: "flex", flexWrap: "wrap" }}>
              <Scelta voci={confronto} aria={t("planner.setup.compare.aria")} />
            </span>
          </div>
        </>
      )}
      <span
        aria-hidden="true"
        style={{ height: 1, margin: "4px 10px", background: "var(--linea)" }}
      />
      <button
        type="button"
        className="al-bottone al-bottone--riga"
        onClick={onProva}
        style={{
          display: "flex",
          flexDirection: "column",
          alignItems: "flex-start",
          gap: 2,
          background: prova ? "var(--accento-14)" : "transparent",
          color: "var(--testo)",
        }}
      >
        <b style={{ fontSize: 14, fontWeight: 600 }}>{t("planner.setup.trial")}</b>
        <span style={TENUE}>{t("planner.setup.trial.sub")}</span>
      </button>
    </Riquadro>
  )
}

export interface Prova {
  focale: string
  fattore: number
  sensore: string | null
  camera: "mono" | "color"
}

/** **Setup virtuale** (tavola v84 202-212): focal, reducer, sensor, camera; never saved. */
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
  posto,
}: {
  /** Where the box goes when not the desktop's place (the phone). */
  posto?: CSSProperties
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
    <Riquadro
      onChiudi={onChiudi}
      ruolo="dialog"
      aria={t("planner.trial.title")}
      stile={{ top: 112, left: 16, width: 420, padding: 16, borderRadius: 24, gap: 12, ...posto }}
    >
      <span
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "baseline",
          gap: 10,
        }}
      >
        <b style={{ fontSize: 17, fontWeight: 600 }}>{t("planner.trial.title")}</b>
        <span style={TENUE}>{t("planner.trial.sub")}</span>
      </span>
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "minmax(0,1fr) minmax(0,1.5fr)",
          gap: 10,
          alignItems: "end",
        }}
      >
        <label style={{ ...TENUE, display: "flex", flexDirection: "column", gap: 4 }}>
          {t("planner.trial.focal")}
          <input
            className="al-campo"
            type="text"
            inputMode="numeric"
            value={prova.focale}
            onChange={(e) => onProva({ ...prova, focale: e.target.value.replace(/[^0-9]/g, "") })}
            style={{ width: "100%", padding: "0 12px", boxSizing: "border-box" }}
          />
        </label>
        <span style={{ ...TENUE, display: "flex", flexDirection: "column", gap: 4 }}>
          {t("planner.trial.factor")}
          <Scelta
            flex
            aria={t("planner.trial.factor")}
            voci={FATTORI.map((x) => ({
              l: t("planner.trial.factor.v", { x: alPiu(x, 1) }),
              sel: prova.fattore === x,
              on: () => onProva({ ...prova, fattore: x }),
            }))}
          />
        </span>
      </div>
      <label style={{ ...TENUE, display: "flex", flexDirection: "column", gap: 4 }}>
        {t("planner.trial.sensor")}
        <select
          className="al-tendina"
          value={prova.sensore ?? ""}
          onChange={(e) => onProva({ ...prova, sensore: e.target.value })}
          style={{ width: "100%" }}
        >
          {gruppi.map((g) => (
            <optgroup key={g.use} label={t(`planner.use.${g.use}` as Chiave)}>
              {g.sensors.map((s) => (
                <option key={`${g.use}-${s.id}`} value={s.id}>
                  {t("planner.trial.sensor.v", { nome: s.name, px: alPiu(s.pixel_um, 2) })}
                </option>
              ))}
            </optgroup>
          ))}
        </select>
      </label>
      {vuoto && <span style={TENUE}>{t("planner.trial.sensors.none")}</span>}
      <Scelta
        flex
        aria={t("planner.trial.camera")}
        voci={(["mono", "color"] as const).map((k) => ({
          l: t(k === "mono" ? "planner.trial.mono" : "planner.trial.color"),
          sel: prova.camera === k,
          on: () => onProva({ ...prova, camera: k }),
        }))}
      />
      <span
        style={{
          padding: "10px 12px",
          borderRadius: 14,
          background: "var(--carta-2)",
          fontSize: 13,
          fontVariantNumeric: "tabular-nums",
        }}
      >
        {campo
          ? t("planner.trial.field", {
              campo: campoScritto(campo.width_deg, campo.height_deg),
              scala: t("planner.setup.scale", { s: decimali(campo.scale_arcsec_px, 2) }),
            })
          : t("planner.trial.field.none")}
      </span>
      <span style={{ display: "flex", gap: 8 }}>
        <button
          type="button"
          className="al-bottone al-bottone--pieno"
          onClick={() => onUsa?.()}
          aria-disabled={onUsa === null || undefined}
          style={{ flex: 1 }}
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

/** **Mosaico** (tavola v84 213-219): columns, rows, overlap; the whole field and the fit. */
export function SceltaDelMosaico({
  cols,
  rows,
  sovrapposizione,
  campo,
  onMosaico,
  onChiudi,
  posto,
}: {
  /** Where the box goes when not the desktop's place (the phone). */
  posto?: CSSProperties
  cols: number
  rows: number
  sovrapposizione: number
  campo: SetupFrame | null
  onMosaico: (m: { cols: number; rows: number; ov: number }) => void
  onChiudi: () => void
}) {
  const m = t("planner.frame.mosaic.grid", { c: numero(cols), r: numero(rows) })
  const passo = (l: string, v: number, meno: Chiave, piu: Chiave, cambia: (n: number) => void) => (
    <span
      style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 10 }}
    >
      <span style={{ fontSize: 15 }}>{l}</span>
      <span style={{ display: "flex", alignItems: "center", gap: 4 }}>
        <button
          type="button"
          className="al-bottone al-bottone--tenue al-bottone--icona"
          aria-label={t(meno)}
          aria-disabled={v <= 1 || undefined}
          onClick={() => v > 1 && cambia(v - 1)}
        >
          {"\u{2212}"}
        </button>
        <b style={{ minWidth: 44, textAlign: "center", fontSize: 22, fontWeight: 400 }}>
          {numero(v)}
        </b>
        <button
          type="button"
          className="al-bottone al-bottone--tenue al-bottone--icona"
          aria-label={t(piu)}
          aria-disabled={v >= MOSAICO_MAX || undefined}
          onClick={() => v < MOSAICO_MAX && cambia(v + 1)}
        >
          +
        </button>
      </span>
    </span>
  )
  return (
    <Riquadro
      onChiudi={onChiudi}
      ruolo="dialog"
      aria={t("planner.frame.mosaic")}
      stile={{
        left: "50%",
        bottom: 92,
        transform: "translateX(-50%)",
        width: 400,
        maxWidth: "calc(100% - 32px)",
        padding: "16px 18px",
        borderRadius: 24,
        gap: 10,
        ...posto,
      }}
    >
      <span
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "baseline",
          gap: 10,
        }}
      >
        <b style={{ fontSize: 17, fontWeight: 600 }}>{t("planner.frame.mosaic")}</b>
        <span style={{ fontSize: 13, color: "var(--tenue)", fontVariantNumeric: "tabular-nums" }}>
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
        <span
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            gap: 10,
          }}
        >
          <span style={{ display: "flex", flexDirection: "column" }}>
            <span style={{ fontSize: 14 }}>{t("planner.frame.mosaic.overlap")}</span>
            <span style={{ fontSize: 11, color: "var(--tenue)" }}>
              {t("planner.frame.mosaic.overlap.sub")}
            </span>
          </span>
          <Scelta
            aria={t("planner.frame.mosaic.overlap")}
            voci={SOVRAPPOSIZIONI.map((o) => ({
              l: `${numero(o)}%`,
              sel: sovrapposizione === o,
              on: () => onMosaico({ cols, rows, ov: o }),
            }))}
          />
        </span>
      )}
      <span
        style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 10 }}
      >
        {campo ? <PillolaDelCampo fit={campo.fit} /> : <span />}
        <button type="button" className="al-bottone al-bottone--pieno" onClick={onChiudi}>
          {t("planner.frame.mosaic.done")}
        </button>
      </span>
    </Riquadro>
  )
}

/** "i tuoi frame: 9 h 10, 412 frame". */
export function frameDelSetup(oreFatte: number, frame: number): string {
  return t("planner.setup.frames", { ore: oreEMinuti(oreFatte), n: numero(frame) })
}
