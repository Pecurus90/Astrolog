import { type CSSProperties, useState } from "react"

import { PUNTO } from "./ArchivioDati"
import type { PlannerCreate } from "./api/planner"
import type { components } from "./api/schema"
import type { CreateRow as Riga, FilterRowIn as RigaChiesta } from "./api/tipi"
import { nomeDellaBanda, BANDE } from "./bande"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { pallinoDi, tintaDi } from "./MisureDati"
import { nomeDelMese, numero, oreEMinuti, t, maiuscola } from "./i18n"
import { Posa, RigaNina, Stelle } from "./PlannerInquadraStelle"
import { annunciateDi, nottiNonTrovate } from "./ProgettiDati"

// A proposal's filter scheme: SHO, HOO, LRGB, multiband on colour, or no filter.
export type Schema = components["schemas"]["Scheme"]
// The priority Salva gives the new project: high, medium or low.
export type Priorita = components["schemas"]["ProjectCreate"]["priority"]

// [T] tavola v84 939: a filter added by hand starts at one hour
const AGGIUNTO_S = 3600

// text key of each filter scheme: SHO, HOO, LRGB, multiband, no filter
export const SCHEMI = {
  sho: "planner.scheme.sho",
  hoo: "planner.scheme.hoo",
  lrgb: "planner.scheme.lrgb",
  multiband: "planner.scheme.multiband",
  no_filter: "ui.word.noFilter",
} as const satisfies Record<Schema, string>
// project priorities offered when creating one, highest first
const PRIORITA: Priorita[] = ["high", "medium", "low"]

/** A row as Crea takes it back: Gear's name, or the trial setup's passband. */
function richiestaDi(r: Riga, prova: boolean): RigaChiesta {
  return {
    filter: prova ? r.passband : r.filter_name,
    goal_s: r.goal_s,
    exposure_s: r.exposure_s,
    binning: r.binning,
  }
}

/** A row's name: Gear's; the trial setup's passband as the tavola writes it (tema.js `FD`). */
function nomeDi(r: { filter_name: string | null; passband: string }, prova: boolean): string {
  if (!prova && r.filter_name) return r.filter_name
  const b = r.passband
  if (b === "NONE" || r.filter_name === null) return maiuscola(t("ui.word.noFilter"))
  if (b === "DUO_HAOIII") return "H\u{03b1} + OIII" // glifo-ok: tavola tema.js FD
  const banda = BANDE.find((x) => x === b)
  return banda ? nomeDellaBanda(banda) : b
}

/** The line under a row's name (tavola v139 Planner 741-742): hours done, announced and not found,
 *  what is missing, what is shot again with the margin and its frames. */
function sottoDi(r: Riga, pannelli: number): string {
  const frame = frameDi(r, pannelli)
  const { provvisorie, nonTrovate } = annunciateDi(r)
  if (r.done_s > 0 || provvisorie || nonTrovate) {
    const resto = [
      provvisorie && t("planner.crea.provisional", { ore: provvisorie }),
      nonTrovate && t("planner.crea.notFound", { ore: nonTrovate }),
      restoDi(r, frame),
    ]
      .filter(Boolean)
      .join(PUNTO)
    return t("planner.crea.done", { ore: oreEMinuti(r.done_s), resto })
  }
  // a scheme's filter beside the frames of others: no hours yet, no goal yet
  if (r.goal_s === null) return t("planner.crea.noGoal")
  const col = t("planner.crea.withMargin", { ore: oreEMinuti(r.to_shoot_s ?? 0), frame })
  return r.added_by_hand ? t("planner.crea.byHand", { frame: col }) : col
}

/** A row's frames to shoot: "45 frame", "45 frame su 2 pannelli". */
function frameDi(r: Riga, pannelli: number): string {
  const n = numero(r.frames_left ?? 0)
  return pannelli > 1
    ? t("planner.crea.frames.panels", { n, p: numero(pannelli) })
    : t("unit.frames", { n })
}

/** Where a begun row stands on its goal: none, reached, covered by the announced hours, or what is
 *  missing and what is shot again. */
function restoDi(r: Riga, frame: string): string {
  if (r.goal_s === null) return t("planner.crea.noGoal")
  if (r.reached) return t("planner.crea.reached")
  const ore = oreEMinuti(r.left_s ?? 0)
  return r.to_shoot_s
    ? t("planner.crea.left", { ore, riprese: oreEMinuti(r.to_shoot_s), frame })
    : t("planner.crea.left.covered", { ore })
}

/** What the total says beside the hours to shoot (tavola v139 Planner 813): the goal, the hours
 *  done and announced, the margin; empty without a goal and without hours. */
function contoDi(p: PlannerCreate): string {
  if (p.total_s === null)
    return p.done_s > 0 ? t("planner.crea.total.toWrite", { ore: oreEMinuti(p.done_s) }) : ""
  const ob = oreEMinuti(p.total_s)
  const pct = numero(p.margin_pct)
  const prov = annunciateDi(p).provvisorie
  const fatte = oreEMinuti(p.done_s)
  if (prov) return t("planner.crea.total.toDo.provisional", { ob, fatte, prov, pct })
  return p.done_s > 0
    ? t("planner.crea.total.toDo", { ob, fatte, pct })
    : t("planner.crea.total.new", { ob, pct })
}

/**
 * The exposures card (tavola v139 Planner 199-212): scheme, rows with exposure and goal, added filters, total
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
}: {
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
  // planner.md Crea: Gear's other filters, closed under "Tutti i filtri", never taken away
  const [tutti, setTutti] = useState(false)
  const p = proposta
  const pannelli = p.panels
  // [T] tavola v84 921, 936: the step of + and -, and the least goal of a row
  const passo = p.goal_step_s
  const righe = p.filters.map((r) => richiestaDi(r, prova))
  const cambia = (i: number, nuova: RigaChiesta | null) =>
    onRighe(
      nuova === null ? righe.filter((_, j) => j !== i) : righe.map((r, j) => (j === i ? nuova : r)),
    )
  const opzione = (f: PlannerCreate["addable"][number]) => ({
    l: nomeDi({ filter_name: f.name, passband: f.passband }, prova),
    tinta: tintaDi(f.passband),
    on: () => {
      // no binning: Crea starts the row from Impostazioni > N.I.N.A.
      onRighe([...righe, { filter: f.name, goal_s: AGGIUNTO_S, exposure_s: null }])
      setAggiungi(false)
      setTutti(false)
    },
  })

  const offerti = p.schemes.filter((s) => s.offered)
  const schemi = (offerti.length ? offerti : p.schemes).map((s) => ({
    l: maiuscola(t(SCHEMI[s.scheme])),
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
  const totaleV = senzaObiettivo ? "\u{2014}" : oreEMinuti(p.to_shoot_s)
  const { nonTrovate } = annunciateDi(p)
  const mese = p.best_month !== null ? nomeDelMese(p.best_month) : ""
  const totaleSub = [
    contoDi(p),
    pannelli > 1 ? t("unit.panels", { n: numero(pannelli) }) : "",
    p.sky === "unknown"
      ? t("planner.crea.total.noSite")
      : p.sky === "pending"
        ? t("planner.season.pending")
        : p.sky === "not_rising"
          ? t("planner.save.state.never", { sito })
          : p.to_shoot_s <= 0 || p.nights === null
            ? ""
            : p.nights <= 1
              ? t("planner.crea.total.night", { mese })
              : t("planner.crea.total.nights", { n: numero(p.nights), mese }),
  ]
    .filter(Boolean)
    .join(" \u{00b7} ")

  return (
    <section aria-label={t("planner.crea.title")} className="al-pannello al-pannello--in-colonna">
      <span className="al-plan__riga-43">
        <b className="al-testo al-testo--testo al-testo--forte">{t("planner.crea.title")}</b>
        <span className="al-riga al-riga--estesa al-spazio-2">
          <PillolaScelta
            ruolo="radio"
            opzioni={schemi}
            etichetta={t("planner.crea.schemes.aria")}
          />
        </span>
      </span>
      {p.filters.map((r, i) => {
        const riga = righe[i]
        if (!riga) return null
        return (
          <RigaDellaPosa
            key={r.filter_key}
            r={r}
            riga={riga}
            nome={nomeDi(r, prova)}
            passo={passo}
            pannelli={pannelli}
            onRiga={(x) => cambia(i, x)}
          />
        )
      })}
      <Stelle p={p} righe={p.star_filters.map((r) => richiestaDi(r, prova))} onStelle={onStelle} />
      <span className="al-plan__testo-65 al-testo al-testo--nota al-testo--tenue">{partenza}</span>
      <div className="al-plan__colonna-31 al-separato al-separato--riga">
        <button
          type="button"
          onClick={() => {
            setAggiungi(!aggiungi)
            setTutti(false)
          }}
          aria-expanded={aggiungi}
          className="al-bottone al-bottone--tenue al-plan__blocco-4"
        >
          {aggiungi ? t("action.close") : t("planner.crea.add")}
        </button>
        {aggiungi && (
          <span className="al-riga al-riga--estesa al-a-capo al-spazio-2">
            <PillolaScelta etichetta={t("planner.crea.add")} opzioni={p.addable.map(opzione)} />
            {p.addable.length === 0 && (
              <span className="al-testo al-testo--piccolo al-testo--tenue">
                {t("planner.crea.add.none")}
              </span>
            )}
          </span>
        )}
        {aggiungi && p.others.length > 0 && (
          <span className="al-riga al-riga--estesa al-a-capo al-spazio-2">
            <button
              type="button"
              onClick={() => setTutti(!tutti)}
              aria-expanded={tutti}
              className="al-bottone al-bottone--tenue"
            >
              {t("ui.word.allFilters")}
            </button>
            {tutti && (
              <PillolaScelta etichetta={t("ui.word.allFilters")} opzioni={p.others.map(opzione)} />
            )}
          </span>
        )}
      </div>
      <span className="al-plan__riga-51 al-separato al-separato--riga">
        <b className="al-testo al-testo--titolo-grande">{totaleV}</b>
        <span className="al-testo al-testo--nota al-testo--tenue">{totaleSub}</span>
      </span>
      {nonTrovate && (
        <span
          className="al-legenda--piccola al-comune__testo-14 al-interlinea-ampia al-tinta--incerto-testo"
          role="note"
        >
          <b aria-hidden="true">!</b>{" "}
          {t("planner.crea.notFound.why", { ore: nonTrovate, notti: nottiNonTrovate(p.not_found) })}
        </span>
      )}
      <span className="al-plan__riga-52 al-separato">
        <span className="al-colonna">
          <span className="al-testo al-testo--testo">{t("planner.crea.priority")}</span>
        </span>
        <span className="al-riga al-riga--estesa al-spazio-2">
          <PillolaScelta
            ruolo="radio"
            etichetta={t("planner.crea.priority")}
            opzioni={PRIORITA.map((x) => ({
              l: t(`planner.crea.priority.${x}`),
              sel: x === priorita,
              on: () => onPriorita(x),
            }))}
          />
        </span>
      </span>
    </section>
  )
}

// The names of a goal's minus and plus: clear the goal, write one, or a step less or more.
function nomiDelPasso(r: Riga, nome: string, passo: number, pannelli: number): [string, string] {
  const goal = r.goal_s
  const conFatte = r.done_s > 0
  const menoL =
    goal === null
      ? t("planner.crea.noGoal.less")
      : conFatte && (goal - passo) * pannelli < r.done_s
        ? t("planner.crea.removeGoal", { f: nome })
        : t("planner.crea.less", { f: nome })
  const piuL =
    conFatte && goal === null
      ? t("planner.crea.writeGoal", { f: nome })
      : t("planner.crea.more", { f: nome })
  return [menoL, piuL]
}

/** One filter's row (tavola v139 Planner 200-205): dot, name and frames, exposure, the goal as
 *  the board's counter, N.I.N.A.'s numbers and the bar of what is done. */
function RigaDellaPosa({
  r,
  riga,
  nome,
  passo,
  pannelli,
  onRiga,
}: {
  r: Riga
  riga: RigaChiesta
  nome: string
  passo: number
  pannelli: number
  /** The new row; null takes it away. */
  onRiga: (nuova: RigaChiesta | null) => void
}) {
  const conFatte = r.done_s > 0
  const goal = r.goal_s
  // [T] tavola v84 935: minus to the hours done clears the goal; minus at one step takes a new
  // row away; plus from none starts at zero, the user writes the goal (#141)
  // [T] Planner v139 203: a new row at one step loses the minus and shows x beside the counter
  const togli = !conFatte && goal !== null && goal <= passo
  const meno = () => {
    if (goal === null) return
    const giu = goal - passo
    if (conFatte) onRiga({ ...riga, goal_s: giu * pannelli < r.done_s ? null : giu })
    else onRiga({ ...riga, goal_s: giu })
  }
  const [menoL, piuL] = nomiDelPasso(r, nome, passo, pannelli)
  const colore = pallinoDi(r.passband).background
  return (
    <div className="al-plan__griglia-7 al-separato">
      <span className="al-riga al-spazio-3 al-riducibile">
        <i
          aria-hidden="true"
          className="al-plan__tondo-13 al-tondo al-sfondo"
          style={{ "--sfondo": colore } as CSSProperties}
        />
        <span className="al-colonna al-riducibile">
          <b className="al-testo al-testo--testo al-testo--forte al-testo--una-riga">{nome}</b>
          <span className="al-testo al-testo--nota al-testo--tenue">{sottoDi(r, pannelli)}</span>
        </span>
      </span>
      <Posa
        valore={r.exposure_s}
        aria={t("planner.crea.exposure.aria", { f: nome })}
        onPosa={(s) => onRiga({ ...riga, exposure_s: s })}
      />
      <span className="al-riga">
        <PillolaScelta
          forma="contatore"
          etichetta={nome}
          opzioni={[
            {
              l: goal === null ? "\u{2014}" : oreEMinuti(goal),
              meno: goal === null || togli ? undefined : meno,
              piu: () => onRiga({ ...riga, goal_s: (goal ?? 0) + passo }),
              menoL,
              piuL,
            },
          ]}
        />
        {togli && (
          <button
            type="button"
            className="al-bottone al-bottone--tenue al-bottone--icona"
            onClick={() => onRiga(null)}
            aria-label={t("planner.crea.remove", { f: nome })}
          >
            {"\u{00d7}"}
          </button>
        )}
      </span>
      <RigaNina r={r} riga={riga} nome={nome} onRiga={onRiga} />
      {conFatte && r.done_pct !== null && (
        <span aria-hidden="true" className="al-plan__testo-63 al-fondo--linea al-angolo-pillola">
          <i
            className="al-plan__testo-64 al-plan__blocco-29 al-sfondo"
            style={{ "--plan-width": `${r.done_pct}%`, "--sfondo": colore } as CSSProperties}
          />
        </span>
      )}
    </div>
  )
}
