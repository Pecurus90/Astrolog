import type { CSSProperties } from "react"

import type { PlannerObject } from "./api/planner"
import { Pillola, type Esito } from "./componenti/Pillola"
import {
  gradi,
  maiuscola,
  mesiBrevi,
  mesiIniziali,
  nomeDelMese,
  numero,
  oreEMinuti,
  t,
  numeroDelMese,
} from "./i18n"
import { altezzaDelMese } from "./PlannerDati"

/** **Progetto** (tavola v139 Planner 191-192): the name, as in Progetti, and the setups with
 *  frames. */
export function CartaDelProgetto({
  nome,
  onNome,
  due,
}: {
  nome: string
  onNome: (n: string) => void
  /** "{id} ha frame con 2 setup...": the note and its "Passa a" buttons; null with one. */
  due: { l: string; alt: { l: string; on: () => void }[] } | null
}) {
  return (
    <section aria-label={t("planner.plan.name")} className="al-pannello al-pannello--in-colonna">
      <label className="al-colonna al-spazio-2">
        <span className="al-riga al-riga--base al-tra al-spazio-3">
          <b className="al-testo al-testo--testo al-testo--forte">{t("planner.plan.name")}</b>
          <span className="al-testo al-testo--nota al-testo--tenue">
            {t("planner.plan.name.sub")}
          </span>
        </span>
        <input
          className="al-campo al-campo--piena"
          type="text"
          value={nome}
          onChange={(e) => onNome(e.target.value)}
        />
      </label>
      {due && (
        <span role="note" className="al-plan__colonna-25 al-testo al-testo--nota al-testo--pieno">
          <span>
            {"\u{25cf} "}
            {due.l}
          </span>
          <span className="al-riga al-riga--estesa al-a-capo al-spazio-2">
            {due.alt.map((x) => (
              <button
                key={x.l}
                type="button"
                onClick={x.on}
                className="al-bottone al-bottone--tenue"
              >
                {x.l}
              </button>
            ))}
          </span>
        </span>
      )}
    </section>
  )
}

/** Where the object's season stands, as the backend wrote it (#141). */
export type Stagione = PlannerObject["season"]

/** The season's pill: good, waiting until a month, never, no site. */
export function pillolaDellaStagione(oggetto: PlannerObject): { esito: Esito; testo: string } {
  const back = oggetto.back_month
  return {
    no_site: { esito: "mancante" as const, testo: t("state.noSite.word") },
    pending: { esito: "mancante" as const, testo: t("planner.season.pending.word") },
    never: { esito: "non adatta" as const, testo: t("planner.season.never") },
    good: { esito: "buona" as const, testo: t("planner.season.good") },
    waiting: {
      esito: "incerta" as const,
      testo: t("planner.season.waiting", { mese: back ? nomeDelMese(back) : "" }),
    },
  }[oggetto.season]
}

/** The good months in short (tavola v84 1052-1058 `breve`): "Ott - feb", "Mai", "Senza sito". */
export function stagioneBreve(oggetto: PlannerObject): string {
  const stato = oggetto.season
  if (stato === "no_site" || stato === "pending")
    return maiuscola(pillolaDellaStagione(oggetto).testo)
  if (stato === "never") return maiuscola(t("planner.card.never"))
  const f = oggetto.best_from
  const a = oggetto.best_to
  const b = mesiBrevi()
  if (f === null || a === null) return t("planner.year.all")
  if (f === a) return maiuscola(b[f - 1] ?? "")
  return t("planner.season.span", { da: maiuscola(b[f - 1] ?? ""), a: b[a - 1] ?? "" })
}

/** **Mesi buoni** (tavola v84 224-231, 1047-1064) from the card's months, season and best month. */
export function CartaDeiMesi({
  oggetto,
  sito,
  oreMese,
  meseMigliore,
  foglio = false,
}: {
  /** Inside the phone's sheet (tavola v84 411-418): the site where the pill was, the pill is
   *  in the sheet's head; no card. */
  foglio?: boolean
  oggetto: PlannerObject
  sito: string
  oreMese: number
  /** Crea's best month (`best_month`), 1-12; null: none or not read yet. */
  meseMigliore: number | null
}) {
  const mesi = oggetto.months
  const alt = gradi(oggetto.altitude_deg ?? 0)
  const nessuna = mesi.every((m) => m.visible_s === 0)
  const stato = oggetto.season
  const back = oggetto.back_month
  const pillola = pillolaDellaStagione(oggetto)
  const f = oggetto.best_from
  const a = oggetto.best_to
  const lungo =
    stato === "no_site" || stato === "pending"
      ? maiuscola(pillola.testo)
      : stato === "never"
        ? nessuna
          ? t("planner.season.below", { sito, alt })
          : t("planner.season.none", { ore: numero(oreMese) })
        : f === null || a === null
          ? t("planner.year.all")
          : f === a
            ? maiuscola(nomeDelMese(f))
            : t("planner.season.span", { da: maiuscola(nomeDelMese(f)), a: nomeDelMese(a) })
  const migliore = meseMigliore !== null ? mesi[meseMigliore - 1] : undefined
  const unaNotte =
    migliore && meseMigliore !== null
      ? {
          l: maiuscola(t("planner.crea.total.night", { mese: nomeDelMese(meseMigliore) })),
          v: t("planner.season.night.v", { ore: oreEMinuti(migliore.visible_s) }),
        }
      : null
  const altroSito = {
    l: t("planner.season.otherSite"),
    v: t("planner.season.otherSite.v"),
  }
  const sub =
    stato === "no_site"
      ? t("planner.season.sub.noSite")
      : stato === "pending"
        ? t("planner.season.pending.why")
        : stato === "never"
          ? nessuna
            ? t("planner.season.sub.below", { alt })
            : migliore && meseMigliore !== null
              ? t("planner.season.sub.none", {
                  ore: oreEMinuti(migliore.visible_s),
                  mese: nomeDelMese(meseMigliore),
                  n: numero(oreMese),
                })
              : t("planner.season.sub", { alt })
          : t("planner.season.sub", { alt })
  const righe =
    stato === "no_site"
      ? [{ l: maiuscola(t("ui.word.site")), v: t("planner.season.otherSite.v") }]
      : stato === "never"
        ? [...(nessuna || !unaNotte ? [] : [unaNotte]), altroSito]
        : unaNotte
          ? [unaNotte]
          : []
  const nota = {
    no_site: t("planner.season.note.noSite"),
    pending: null, // the line above says it all
    never: t("planner.season.note.never"),
    good: t("planner.season.note.good"),
    waiting: t("planner.season.note.waiting", { mese: back ? nomeDelMese(back) : "" }),
  }[stato]
  const iniziali = mesiIniziali()
  const brevi = mesiBrevi()
  const qui = oggetto.night ? numeroDelMese(oggetto.night) : null
  const acceso = (i: number) => mesi[i]?.good ?? false // no months without a site or while pending
  // [T] Planner v139 881 `st`: good month and this month, as the sheet's data-stato words
  const statoDelMese = (i: number) =>
    [acceso(i) && "buono", qui === i + 1 && "ora"].filter(Boolean).join(" ") || undefined
  const aria =
    stato === "no_site"
      ? t("planner.season.aria.noSite")
      : stato === "pending"
        ? maiuscola(t("planner.season.pending"))
        : t("planner.season.aria", {
            mesi: mesi
              .map((m, i) =>
                t("planner.season.aria.month", {
                  mese: brevi[i] ?? "",
                  ore: m.visible_s > 0 ? oreEMinuti(m.visible_s) : t("ui.word.noneF"),
                }),
              )
              .join(", "),
          })

  return (
    <section aria-label={t("planner.season.title")} className="al-pannello al-pannello--in-colonna">
      <span className="al-riga al-tra al-spazio-3">
        <b className="al-testo al-testo--testo al-testo--forte">{t("planner.season.title")}</b>
        {foglio ? (
          <span className="al-testo al-testo--nota al-testo--tenue">
            {t("planner.season.from", { sito })}
          </span>
        ) : (
          <Pillola esito={pillola.esito} testo={pillola.testo} dimensione="piccola" />
        )}
      </span>
      <span className="al-colonna al-spazio-1">
        <b className="al-testo al-testo--titolo al-testo--leggero al-testo--compatto">{lungo}</b>
        <span className="al-testo al-testo--nota al-testo--tenue">{sub}</span>
      </span>
      <div role="img" aria-label={aria} className="al-plan__griglia-5">
        {Array.from({ length: 12 }, (_, i) => (
          <i
            key={i}
            className="al-plan__testo-56 al-angolo-1 al-plan__blocco-1"
            data-stato={statoDelMese(i)}
            style={
              {
                "--plan-height":
                  stato === "no_site" ? "4%" : altezzaDelMese(mesi[i]?.visible_s ?? 0, 4),
              } as CSSProperties
            }
          />
        ))}
      </div>
      <div
        aria-hidden="true"
        className="al-plan__griglia-6 al-testo--centro al-testo al-testo--nota"
      >
        {iniziali.map((l, i) => (
          <span
            key={i}
            className="al-plan__colonna-28 al-testo al-testo--tenue"
            data-stato={statoDelMese(i)}
          >
            {l}
            <b className="al-plan__testo-57 al-testo al-testo--forte">
              {acceso(i) ? "\u{2713}" : ""}
            </b>
          </span>
        ))}
      </div>
      {righe.map((r) => (
        <span
          key={r.l}
          className="al-riga al-riga--estesa al-tra al-spazio-4 al-testo al-testo--piccolo"
        >
          <span className="al-comune__grafico-1">{r.l}</span>
          <span className="al-testo al-testo--a-destra">{r.v}</span>
        </span>
      ))}
      {nota && <span className="al-testo al-testo--nota al-testo--tenue">{nota}</span>}
    </section>
  )
}
