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
} from "./i18n"
import { altezzaDelMese } from "./PlannerDati"

// [T] tavola v84 397-418: a section of the phone's sheet, a line under it
const SEZIONE: CSSProperties = {
  display: "flex",
  flexDirection: "column",
  gap: 6,
  borderBottom: "1px solid var(--linea)",
}

const CARTA: CSSProperties = {
  flex: "none",
  background: "var(--carta)",
  borderRadius: 24,
  display: "flex",
  flexDirection: "column",
  gap: 6,
}

/** **Progetto** (tavola v84 222-223): the name, as in Progetti, and the setups with frames. */
export function CartaDelProgetto({
  nome,
  onNome,
  due,
  foglio = false,
}: {
  /** Inside the phone's sheet (tavola v84 397-398): a line under it, no card. */
  foglio?: boolean
  nome: string
  onNome: (n: string) => void
  /** "{id} ha frame con 2 setup...": the note and its "Passa a" buttons; null with one. */
  due: { l: string; alt: { l: string; on: () => void }[] } | null
}) {
  return (
    <section
      aria-label={t("planner.plan.name")}
      style={
        foglio ? { ...SEZIONE, padding: "14px 0 12px" } : { ...CARTA, padding: "12px 18px 14px" }
      }
    >
      <label style={{ display: "flex", flexDirection: "column", gap: 6 }}>
        <span
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "baseline",
            gap: 10,
          }}
        >
          <b style={{ fontSize: 15, fontWeight: 600 }}>{t("planner.plan.name")}</b>
          <span style={{ fontSize: 12, color: "var(--tenue)" }}>{t("planner.plan.name.sub")}</span>
        </span>
        <input
          className="al-campo"
          type="text"
          value={nome}
          onChange={(e) => onNome(e.target.value)}
          style={{
            width: "100%",
            minHeight: foglio ? 44 : 40,
            boxSizing: "border-box",
            padding: "0 14px",
            fontSize: foglio ? 16 : 15,
          }}
        />
      </label>
      {due && (
        <span
          role="note"
          style={{
            display: "flex",
            flexDirection: "column",
            gap: 8,
            paddingTop: 4,
            fontSize: 12,
            lineHeight: 1.4,
            textWrap: "pretty",
          }}
        >
          <span>
            {"\u{25cf} "}
            {due.l}
          </span>
          <span style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
            {due.alt.map((x) => (
              <button
                key={x.l}
                type="button"
                onClick={x.on}
                className="al-bottone al-bottone--tenue al-bottone--piccolo"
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

export type Stagione = "noSite" | "never" | "good" | "waiting"

/** Where the object's season stands: the pill of Mesi buoni, Salva's toast and summary. */
export function stagioneDi(oggetto: PlannerObject): Stagione {
  const mesi = oggetto.months
  if (oggetto.state === "no_site" || mesi.length !== 12) return "noSite"
  if (!mesi.some((m) => m.good)) return "never"
  return oggetto.back_month !== null && oggetto.window_until === null ? "waiting" : "good"
}

/** The season's pill: good, waiting until a month, never, no site. */
export function pillolaDellaStagione(oggetto: PlannerObject): { esito: Esito; testo: string } {
  const back = oggetto.back_month
  return {
    noSite: { esito: "mancante" as const, testo: t("planner.season.noSite") },
    never: { esito: "non adatta" as const, testo: t("planner.season.never") },
    good: { esito: "buona" as const, testo: t("planner.season.good") },
    waiting: {
      esito: "incerta" as const,
      testo: t("planner.season.waiting", { mese: back ? nomeDelMese(back) : "" }),
    },
  }[stagioneDi(oggetto)]
}

/** The good months in short (tavola v84 1052-1058 `breve`): "Ott - feb", "Mai", "Senza sito". */
export function stagioneBreve(oggetto: PlannerObject): string {
  const stato = stagioneDi(oggetto)
  if (stato === "noSite") return t("planner.season.noSite.short")
  if (stato === "never") return t("planner.season.never.short")
  const f = oggetto.best_from
  const a = oggetto.best_to
  const b = mesiBrevi()
  if (f === null || a === null) return t("planner.season.all")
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
  const stato = stagioneDi(oggetto)
  const back = oggetto.back_month
  const pillola = pillolaDellaStagione(oggetto)
  const f = oggetto.best_from
  const a = oggetto.best_to
  const lungo =
    stato === "noSite"
      ? t("planner.season.noSite.long")
      : stato === "never"
        ? nessuna
          ? t("planner.season.below", { sito, alt })
          : t("planner.season.none", { ore: numero(oreMese) })
        : f === null || a === null
          ? t("planner.season.all")
          : f === a
            ? maiuscola(nomeDelMese(f))
            : t("planner.season.span", { da: maiuscola(nomeDelMese(f)), a: nomeDelMese(a) })
  const migliore = meseMigliore !== null ? mesi[meseMigliore - 1] : undefined
  const unaNotte =
    migliore && meseMigliore !== null
      ? {
          l: t("planner.season.night", { mese: nomeDelMese(meseMigliore) }),
          v: t("planner.season.night.v", { ore: oreEMinuti(migliore.visible_s) }),
        }
      : null
  const altroSito = {
    l: t("planner.season.otherSite"),
    v: t("planner.season.otherSite.v"),
  }
  const sub =
    stato === "noSite"
      ? t("planner.season.sub.noSite")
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
    stato === "noSite"
      ? [{ l: t("planner.season.site"), v: t("planner.season.otherSite.v") }]
      : stato === "never"
        ? [...(nessuna || !unaNotte ? [] : [unaNotte]), altroSito]
        : unaNotte
          ? [unaNotte]
          : []
  const nota = {
    noSite: t("planner.season.note.noSite"),
    never: t("planner.season.note.never"),
    good: t("planner.season.note.good"),
    waiting: t("planner.season.note.waiting", { mese: back ? nomeDelMese(back) : "" }),
  }[stato]
  const iniziali = mesiIniziali()
  const brevi = mesiBrevi()
  const qui = oggetto.night ? Number(oggetto.night.slice(5, 7)) : null
  const acceso = (i: number) => stato !== "noSite" && (mesi[i]?.good ?? false)
  const aria =
    stato === "noSite"
      ? t("planner.season.aria.noSite")
      : t("planner.season.aria", {
          mesi: mesi
            .map((m, i) =>
              t("planner.season.aria.month", {
                mese: brevi[i] ?? "",
                ore: m.visible_s > 0 ? oreEMinuti(m.visible_s) : t("planner.season.aria.nothing"),
              }),
            )
            .join(", "),
        })

  return (
    <section
      aria-label={t("planner.season.title")}
      style={
        foglio ? { ...SEZIONE, gap: 10, padding: "16px 0" } : { ...CARTA, padding: "14px 18px" }
      }
    >
      <span
        style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10 }}
      >
        <b style={{ fontSize: foglio ? 16 : 15, fontWeight: 600 }}>{t("planner.season.title")}</b>
        {foglio ? (
          <span style={{ fontSize: 12, color: "var(--tenue)" }}>
            {t("planner.season.from", { sito })}
          </span>
        ) : (
          <Pillola esito={pillola.esito} testo={pillola.testo} dimensione="piccola" />
        )}
      </span>
      <span style={{ display: "flex", flexDirection: "column", gap: 2 }}>
        <b
          style={{
            fontSize: foglio ? 26 : 24,
            fontWeight: 300,
            lineHeight: 1.1,
            textWrap: "pretty",
          }}
        >
          {lungo}
        </b>
        <span style={{ fontSize: foglio ? 13 : 12, color: "var(--tenue)", textWrap: "pretty" }}>
          {sub}
        </span>
      </span>
      <div
        role="img"
        aria-label={aria}
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(12,minmax(0,1fr))",
          gap: 4,
          alignItems: "end",
          height: foglio ? 64 : 44,
        }}
      >
        {Array.from({ length: 12 }, (_, i) => (
          <i
            key={i}
            style={{
              display: "block",
              height: stato === "noSite" ? "4%" : altezzaDelMese(mesi[i]?.visible_s ?? 0, 4),
              borderRadius: 4,
              background: acceso(i) ? "var(--accento)" : "var(--traccia)",
              boxShadow: qui === i + 1 ? "0 0 0 2px var(--testo)" : "none",
            }}
          />
        ))}
      </div>
      <div
        aria-hidden="true"
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(12,minmax(0,1fr))",
          gap: 4,
          fontSize: 10,
          textAlign: "center",
        }}
      >
        {iniziali.map((l, i) => (
          <span
            key={i}
            style={{
              color: acceso(i) || qui === i + 1 ? "var(--testo)" : "var(--tenue)",
              fontWeight: acceso(i) ? 700 : 400,
              display: "flex",
              flexDirection: "column",
              alignItems: "center",
              lineHeight: 1.2,
            }}
          >
            {l}
            <b style={{ minHeight: 12, fontWeight: 600 }}>{acceso(i) ? "\u{2713}" : ""}</b>
          </span>
        ))}
      </div>
      {righe.map((r) => (
        <span
          key={r.l}
          style={{
            display: "flex",
            justifyContent: "space-between",
            gap: 12,
            fontSize: foglio ? 14 : 13,
          }}
        >
          <span style={{ flex: "none", color: "var(--tenue)" }}>{r.l}</span>
          <span style={{ textAlign: "right", textWrap: "pretty" }}>{r.v}</span>
        </span>
      ))}
      <span style={{ fontSize: foglio ? 12 : 11, color: "var(--tenue)" }}>{nota}</span>
    </section>
  )
}
