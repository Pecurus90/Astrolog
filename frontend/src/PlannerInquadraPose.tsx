import { type CSSProperties, useState } from "react"

import type { PlannerCreate } from "./api/planner"
import type { components } from "./api/schema"
import { nomeDellaBanda, BANDE } from "./bande"
import { pallinoDi } from "./MisureDati"
import { nomeDelMese, numero, oreEMinuti, t } from "./i18n"
import { Scelta } from "./PlannerInquadraSetup"

export type RigaChiesta = components["schemas"]["FilterRowIn"]
export type Schema = components["schemas"]["Scheme"]
export type Priorita = components["schemas"]["ProjectCreate"]["priority"]
type Riga = components["schemas"]["CreateRow"]

// [T] tavola v84 921, 936: the step of + and - and the least goal of a row, half an hour
const MEZZORA = 1800
// [T] tavola v84 939: a filter added by hand starts at one hour
const AGGIUNTO_S = 3600

export const SCHEMI = {
  sho: "planner.scheme.sho",
  hoo: "planner.scheme.hoo",
  lrgb: "planner.scheme.lrgb",
  multiband: "planner.scheme.multiband",
  no_filter: "planner.scheme.noFilter",
} as const satisfies Record<Schema, string>
const PRIORITA: Priorita[] = ["high", "medium", "low"]

/** A row as Crea takes it back: Gear's name, or the trial setup's passband. */
export function richiestaDi(r: Riga, prova: boolean): RigaChiesta {
  return {
    filter: prova ? r.passband : r.filter_name,
    goal_s: r.goal_s,
    exposure_s: r.exposure_s,
    gain: r.gain,
    offset: r.offset,
    binning: r.binning,
  }
}

/** A row's name: Gear's; the trial setup's passband as the tavola writes it (tema.js `FD`). */
function nomeDi(r: { filter_name: string | null; passband: string }, prova: boolean): string {
  if (!prova && r.filter_name) return r.filter_name
  const b = r.passband
  if (b === "NONE" || r.filter_name === null) return t("planner.crea.none")
  if (b === "DUO_HAOIII") return "H\u{03b1} + OIII" // glifo-ok: tavola tema.js FD
  const banda = BANDE.find((x) => x === b)
  return banda ? nomeDellaBanda(banda) : b
}

const LINEA: CSSProperties = { borderTop: "1px solid var(--linea)" }
const TENUE: CSSProperties = { fontSize: 12, color: "var(--tenue)" }
const PICCOLO = " al-bottone--piccolo"

/** The line under a row's name (tavola v84 929-930): hours done, what is left, the frames. */
function sottoDi(r: Riga, pannelli: number): string {
  const frame =
    pannelli > 1
      ? t("planner.crea.frames.panels", { n: numero(r.frames_left ?? 0), p: numero(pannelli) })
      : t("planner.crea.frames", { n: numero(r.frames_left ?? 0) })
  if (r.done_s > 0) {
    const resto =
      r.goal_s === null
        ? t("planner.crea.noGoal")
        : r.reached
          ? t("planner.crea.reached")
          : t("planner.crea.left", { ore: oreEMinuti(r.left_s ?? 0), frame })
    return t("planner.crea.done", { ore: oreEMinuti(r.done_s), resto })
  }
  // a scheme's filter beside the frames of others: no hours yet, no goal yet
  if (r.goal_s === null) return t("planner.crea.noGoal")
  return r.added_by_hand ? t("planner.crea.byHand", { frame }) : frame
}

/**
 * The exposures card (tavola v84 232-241, 916-993): scheme, rows with exposure and goal, added filters, total
 * and priority, all from Crea (`POST .../create`). A gesture sends the rows back; Crea answers.
 */
export function CartaDellePose({
  proposta,
  prova,
  sito,
  setup,
  priorita,
  onSchema,
  onRighe,
  onPriorita,
  foglio = false,
}: {
  /** Inside the phone's sheet (tavola v84 419-428): no card, 44 px targets. */
  foglio?: boolean
  proposta: PlannerCreate
  prova: boolean
  sito: string
  setup: string
  priorita: Priorita
  onSchema: (s: Schema) => void
  onRighe: (r: RigaChiesta[]) => void
  onPriorita: (p: Priorita) => void
}) {
  const [aggiungi, setAggiungi] = useState(false)
  const p = proposta
  const pannelli = p.panels
  const righe = p.filters.map((r) => richiestaDi(r, prova))
  const cambia = (i: number, nuova: RigaChiesta | null) =>
    onRighe(
      nuova === null ? righe.filter((_, j) => j !== i) : righe.map((r, j) => (j === i ? nuova : r)),
    )

  const offerti = p.schemes.filter((s) => s.offered)
  const schemi = (offerti.length ? offerti : p.schemes).map((s) => ({
    l: t(SCHEMI[s.scheme]),
    sel: s.scheme === p.scheme,
    on: () => onSchema(s.scheme),
  }))

  const fatte = p.done_s > 0
  const progetto = p.project_id !== null
  const posa = t("planner.crea.start.exposures", {
    l: numero(p.start.broad_s),
    s: numero(p.start.narrow_s),
  })
  const partenza =
    fatte && !progetto
      ? t("planner.crea.start.found", { setup })
      : progetto
        ? (fatte ? t("planner.crea.start.goal") : t("planner.crea.start.left")) + posa
        : t("planner.crea.start.new", {
            ore: oreEMinuti(p.start.hours_min * 60),
            l: numero(p.start.broad_s),
            s: numero(p.start.narrow_s),
          })

  const senzaObiettivo = fatte && p.total_s === null
  const totaleV = senzaObiettivo ? "\u{2014}" : oreEMinuti(fatte ? p.left_s : (p.total_s ?? 0))
  const daFare = fatte ? p.left_s : (p.total_s ?? 0)
  const mese = p.best_month !== null ? nomeDelMese(p.best_month) : ""
  const totaleSub = [
    senzaObiettivo
      ? t("planner.crea.total.toWrite", { ore: oreEMinuti(p.done_s) })
      : fatte
        ? t("planner.crea.total.toDo", {
            ob: oreEMinuti(p.total_s ?? 0),
            fatte: oreEMinuti(p.done_s),
          })
        : "",
    pannelli > 1 ? t("planner.crea.total.panels", { n: numero(pannelli) }) : "",
    p.sky === "unknown"
      ? t("planner.crea.total.noSite")
      : p.sky === "not_rising"
        ? t("planner.crea.total.notRising", { sito })
        : daFare <= 0 || p.nights === null
          ? ""
          : p.nights <= 1
            ? t("planner.crea.total.night", { mese })
            : t("planner.crea.total.nights", { n: numero(p.nights), mese }),
  ]
    .filter(Boolean)
    .join(" \u{00b7} ")

  return (
    <section
      aria-label={t("planner.crea.title")}
      style={
        foglio
          ? { display: "flex", flexDirection: "column", gap: 6, padding: "16px 0 8px" }
          : {
              flex: 1,
              minHeight: 0,
              overflow: "auto",
              scrollbarWidth: "thin",
              background: "var(--carta)",
              borderRadius: 24,
              padding: "14px 18px",
              display: "flex",
              flexDirection: "column",
              gap: 4,
            }
      }
    >
      <span
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          gap: 8,
          flexWrap: "wrap",
          paddingBottom: 6,
        }}
      >
        <b style={{ fontSize: foglio ? 16 : 15, fontWeight: 600 }}>{t("planner.crea.title")}</b>
        <Scelta voci={schemi} aria={t("planner.crea.schemes.aria")} />
      </span>
      {p.filters.map((r, i) => {
        const nome = nomeDi(r, prova)
        const riga = righe[i]
        if (!riga) return null
        const conFatte = r.done_s > 0
        const goal = r.goal_s
        // [T] tavola v84 935-936: minus to the hours done clears the goal, plus from none starts
        // above them
        const meno = () => {
          if (goal === null) return
          const giu = goal - MEZZORA
          if (conFatte) cambia(i, { ...riga, goal_s: giu * pannelli < r.done_s ? null : giu })
          else cambia(i, goal <= MEZZORA ? null : { ...riga, goal_s: giu })
        }
        const piu = () => {
          const su =
            goal === null
              ? Math.ceil(r.done_s / pannelli / MEZZORA) * MEZZORA + MEZZORA
              : goal + MEZZORA
          cambia(i, { ...riga, goal_s: su })
        }
        const menoNo = goal === null
        const menoL =
          goal === null
            ? t("planner.crea.noGoal.less")
            : conFatte
              ? (goal - MEZZORA) * pannelli < r.done_s
                ? t("planner.crea.removeGoal", { f: nome })
                : t("planner.crea.less", { f: nome })
              : goal <= MEZZORA
                ? t("planner.crea.remove", { f: nome })
                : t("planner.crea.less", { f: nome })
        const piuL =
          conFatte && goal === null
            ? t("planner.crea.writeGoal", { f: nome })
            : t("planner.crea.more", { f: nome })
        return (
          <div
            key={r.filter_key}
            style={{
              ...LINEA,
              display: "grid",
              gridTemplateColumns: "minmax(0,1fr) auto auto",
              gap: 8,
              alignItems: "center",
              minHeight: foglio ? 56 : 46,
            }}
          >
            <span style={{ display: "flex", alignItems: "center", gap: 9, minWidth: 0 }}>
              <i
                aria-hidden="true"
                style={{
                  flex: "none",
                  width: 11,
                  height: 11,
                  borderRadius: "50%",
                  boxSizing: "border-box",
                  ...pallinoDi(r.passband),
                }}
              />
              <span style={{ display: "flex", flexDirection: "column", minWidth: 0 }}>
                <b
                  style={{
                    fontSize: foglio ? 15 : 14,
                    fontWeight: 600,
                    whiteSpace: "nowrap",
                    overflow: "hidden",
                    textOverflow: "ellipsis",
                  }}
                >
                  {nome}
                </b>
                <span style={{ ...TENUE, fontSize: 11, textWrap: "pretty", lineHeight: 1.3 }}>
                  {sottoDi(r, pannelli)}
                </span>
              </span>
            </span>
            <Posa
              valore={r.exposure_s}
              aria={t("planner.crea.exposure.aria", { f: nome })}
              onPosa={(s) => cambia(i, { ...riga, exposure_s: s })}
              foglio={foglio}
            />
            <span style={{ display: "flex", alignItems: "center" }}>
              <button
                type="button"
                className={
                  "al-bottone al-bottone--tenue al-bottone--icona" + (foglio ? "" : PICCOLO)
                }
                onClick={menoNo ? undefined : meno}
                aria-disabled={menoNo || undefined}
                aria-label={menoL}
              >
                {!conFatte && goal !== null && goal <= MEZZORA ? "\u{00d7}" : "\u{2212}"}
              </button>
              <b
                style={{
                  minWidth: foglio ? 58 : 54,
                  textAlign: "center",
                  fontSize: foglio ? 15 : 14,
                  fontWeight: 500,
                  fontVariantNumeric: "tabular-nums",
                }}
              >
                {goal === null ? "\u{2014}" : oreEMinuti(goal)}
              </b>
              <button
                type="button"
                className={
                  "al-bottone al-bottone--tenue al-bottone--icona" + (foglio ? "" : PICCOLO)
                }
                onClick={piu}
                aria-label={piuL}
              >
                +
              </button>
            </span>
            {conFatte && r.done_pct !== null && (
              <span
                aria-hidden="true"
                style={{
                  gridColumn: "1 / -1",
                  height: 4,
                  margin: "-4px 0 8px 20px",
                  borderRadius: 999,
                  background: "var(--linea)",
                  overflow: "hidden",
                }}
              >
                <i
                  style={{
                    display: "block",
                    height: "100%",
                    width: `${r.done_pct}%`,
                    background: pallinoDi(r.passband).background,
                  }}
                />
              </span>
            )}
          </div>
        )
      })}
      <span style={{ ...TENUE, textWrap: "pretty", padding: "2px 0 8px" }}>{partenza}</span>
      <div style={{ ...LINEA, display: "flex", flexDirection: "column", gap: 8, padding: "8px 0" }}>
        <button
          type="button"
          onClick={() => setAggiungi(!aggiungi)}
          aria-expanded={aggiungi}
          className={"al-bottone al-bottone--tenue" + (foglio ? "" : PICCOLO)}
          style={{ alignSelf: "flex-start" }}
        >
          {aggiungi ? t("planner.crea.add.close") : t("planner.crea.add")}
        </button>
        {aggiungi && (
          <span style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
            {p.addable.map((f) => (
              <button
                key={f.name}
                type="button"
                className="al-bottone al-bottone--scelta al-bottone--tenue"
                onClick={() => {
                  onRighe([...righe, { filter: f.name, goal_s: AGGIUNTO_S, exposure_s: null }])
                  setAggiungi(false)
                }}
                style={{ display: "flex", alignItems: "center", gap: 7 }}
              >
                <i
                  aria-hidden="true"
                  style={{
                    width: 9,
                    height: 9,
                    borderRadius: "50%",
                    boxSizing: "border-box",
                    ...pallinoDi(f.passband),
                  }}
                />
                {nomeDi({ filter_name: f.name, passband: f.passband }, prova)}
              </button>
            ))}
            {p.addable.length === 0 && (
              <span style={{ fontSize: 13, color: "var(--tenue)" }}>
                {t("planner.crea.add.none")}
              </span>
            )}
          </span>
        )}
      </div>
      <span
        style={{
          ...LINEA,
          display: "flex",
          alignItems: "baseline",
          gap: 8,
          flexWrap: "wrap",
          padding: "8px 0",
        }}
      >
        <b style={{ fontSize: 28, fontWeight: 300, lineHeight: 1 }}>{totaleV}</b>
        <span style={TENUE}>{totaleSub}</span>
      </span>
      <span
        style={{
          ...LINEA,
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: 8,
          paddingTop: 8,
        }}
      >
        <span style={{ display: "flex", flexDirection: "column" }}>
          <span style={{ fontSize: 14 }}>{t("planner.crea.priority")}</span>
          <span style={{ ...TENUE, fontSize: 11 }}>{t("planner.crea.priority.sub")}</span>
        </span>
        <Scelta
          aria={t("planner.crea.priority")}
          voci={PRIORITA.map((x) => ({
            l: t(`planner.crea.priority.${x}`),
            sel: x === priorita,
            on: () => onPriorita(x),
          }))}
        />
      </span>
    </section>
  )
}

/** The exposure in seconds: written freely, sent when it is a number above 0. */
function Posa({
  valore,
  aria,
  onPosa,
  foglio,
}: {
  valore: number
  aria: string
  onPosa: (s: number) => void
  foglio: boolean
}) {
  const [scritto, setScritto] = useState<string | null>(null)
  const manda = () => {
    const n = Number((scritto ?? "").replace(",", "."))
    if (scritto !== null && n > 0 && n !== valore) onPosa(n)
    setScritto(null)
  }
  return (
    <label
      style={{ display: "flex", alignItems: "center", gap: 4, ...TENUE }}
      title={t("planner.crea.exposure.title")}
    >
      <input
        className="al-campo"
        type="text"
        inputMode="numeric"
        value={scritto ?? numero(valore)}
        onChange={(e) => setScritto(e.target.value.replace(/[^0-9,.]/g, ""))}
        onBlur={manda}
        onKeyDown={(e) => {
          if (e.key === "Enter") manda()
        }}
        aria-label={aria}
        style={{
          width: foglio ? 56 : 52,
          minHeight: foglio ? 44 : 36,
          padding: "0 8px",
          boxSizing: "border-box",
          fontSize: foglio ? 16 : 14,
          textAlign: "right",
        }}
      />
      {t("planner.crea.s")}
    </label>
  )
}
