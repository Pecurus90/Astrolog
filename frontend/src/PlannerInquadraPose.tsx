import { type CSSProperties, useState } from "react"

import type { PlannerCreate } from "./api/planner"
import type { components } from "./api/schema"
import { nomeDellaBanda, BANDE } from "./bande"
import { pallinoDi } from "./MisureDati"
import { nomeDelMese, numero, oreEMinuti, t } from "./i18n"
import { Scelta } from "./PlannerInquadraSetup"
import { Posa, RigaNina, Stelle } from "./PlannerInquadraStelle"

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
  onStelle,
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
  onStelle: (on: boolean, righe: RigaChiesta[] | null) => void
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
      <span className="al-plan__riga-43">
        <b className="al-plan__testo-4" style={{ fontSize: foglio ? 16 : 15 }}>
          {t("planner.crea.title")}
        </b>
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
            <span className="al-plan__riga-44">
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
              <span className="al-plan__colonna-30">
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
                <span className="al-plan__testo-61">{sottoDi(r, pannelli)}</span>
              </span>
            </span>
            <Posa
              valore={r.exposure_s}
              aria={t("planner.crea.exposure.aria", { f: nome })}
              onPosa={(s) => cambia(i, { ...riga, exposure_s: s })}
              foglio={foglio}
            />
            <span className="al-plan__riga-46">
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
            <RigaNina r={r} riga={riga} nome={nome} foglio={foglio} onRiga={(x) => cambia(i, x)} />
            {conFatte && r.done_pct !== null && (
              <span aria-hidden="true" className="al-plan__testo-63">
                <i
                  className="al-plan__testo-64"
                  style={{ width: `${r.done_pct}%`, background: pallinoDi(r.passband).background }}
                />
              </span>
            )}
          </div>
        )
      })}
      <Stelle
        p={p}
        righe={p.star_filters.map((r) => richiestaDi(r, prova))}
        foglio={foglio}
        onStelle={onStelle}
      />
      <span className="al-plan__testo-65">{partenza}</span>
      <div className="al-plan__colonna-33">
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
          <span className="al-plan__riga-42">
            {p.addable.map((f) => (
              <button
                key={f.name}
                type="button"
                className="al-bottone al-bottone--scelta al-bottone--tenue al-plan__riga-50"
                onClick={() => {
                  // no gain, offset, binning: Crea starts the row from Impostazioni > N.I.N.A.
                  onRighe([...righe, { filter: f.name, goal_s: AGGIUNTO_S, exposure_s: null }])
                  setAggiungi(false)
                }}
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
              <span className="al-plan__testo-1">{t("planner.crea.add.none")}</span>
            )}
          </span>
        )}
      </div>
      <span className="al-plan__riga-51">
        <b className="al-plan__testo-66">{totaleV}</b>
        <span className="al-plan__testo-7">{totaleSub}</span>
      </span>
      <span className="al-plan__riga-52">
        <span className="al-plan__colonna-22">
          <span className="al-plan__testo-52">{t("planner.crea.priority")}</span>
          <span className="al-plan__testo-53">{t("planner.crea.priority.sub")}</span>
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
