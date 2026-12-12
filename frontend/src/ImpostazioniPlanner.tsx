import { useQueryClient } from "@tanstack/react-query"
import { useState, type ReactNode } from "react"

import { Carta } from "./componenti/Carta"
import { useFormato } from "./componenti/formato"
import { gesto } from "./componenti/gesto"
import { Tema, type Formato } from "./componenti/Tema"
import { useScriviImpostazioni } from "./ImpostazioniGenerale"
import { altezza } from "./ImpostazioniLuna"
import type { Range } from "./api/tipi"
import { type Chiave, numero, numeroNelCampo, t } from "./i18n"
import { usePreferenze } from "./preferenze"

// A saved setting as `GET /settings` sends it; missing or null when never written.
type Valore = string | number | null | undefined
// Saves some settings at once (`PATCH /settings`); projects, tonight, planner, weather and
// selection then read again.
type Scrivi = (values: Record<string, number | string>) => void

/**
 * A threshold of the board's `SG`: hours are stored in minutes, so `scala` 60. `passo` is the
 * stored multiple the backend wants (`config.STEPS`).
 */
type Soglia = { k: string; l: Chiave; fonte: Chiave; u: Chiave; scala: 1 | 60; passo?: number }

// Planner thresholds in Settings: altitude, time above it, good months, new project's hours, subs.
const SOGLIE: readonly Soglia[] = [
  {
    k: "planner_alt_deg",
    l: "settings.planner.alt",
    fonte: "settings.planner.alt.source",
    u: "unit.deg",
    scala: 1,
  },
  {
    k: "planner_min_min",
    l: "settings.planner.min",
    fonte: "settings.planner.none",
    u: "settings.planner.hours",
    scala: 60,
  },
  {
    k: "planner_season_pct",
    l: "settings.planner.season",
    fonte: "settings.planner.season.source",
    u: "settings.planner.pct",
    scala: 1,
  },
  {
    k: "planner_month_min",
    l: "settings.planner.month",
    fonte: "settings.planner.none",
    u: "settings.planner.hours",
    scala: 60,
  },
  {
    k: "planner_new_min",
    l: "settings.planner.new",
    fonte: "settings.planner.none",
    u: "settings.planner.hours",
    scala: 60,
    passo: 30, // Crea splits in half hours
  },
  {
    k: "planner_broad_s",
    l: "settings.planner.new.broad",
    fonte: "settings.planner.new.frame.source",
    u: "settings.planner.seconds",
    scala: 1,
  },
  {
    k: "planner_narrow_s",
    l: "settings.planner.new.narrow",
    fonte: "settings.planner.new.frame.source",
    u: "settings.planner.seconds",
    scala: 1,
  },
]

// The board's `luna.bersaglio` rows, one per `vocab.filters.MoonBand`.
const BANDE: readonly { b: string; l: Chiave; fonte: Chiave }[] = [
  { b: "broad", l: "settings.planner.moon.broad", fonte: "settings.planner.moon.broad.source" },
  { b: "oiii", l: "settings.planner.moon.oiii", fonte: "settings.planner.moon.oiii.source" },
  { b: "narrow", l: "settings.planner.moon.narrow", fonte: "settings.planner.moon.narrow.source" },
]

// Setting of the twilight allowed for narrowband in the Planner's night.
const TWILIGHT = "planner_twilight"
// Label key of each twilight choice: astronomical or nautical.
const NOMI_CREPUSCOLO: Record<string, Chiave> = {
  astronomical: "settings.planner.twilight.astronomical",
  nautical: "settings.planner.twilight.nautical",
}

/** What was typed, rounded to the stored step (1,33 h is 80 min); NaN outside the range. */
function letto(scritto: string, scala: number, m: Range, passo = 1): number {
  const s = scritto.trim().replace(",", ".")
  const n = s === "" ? Number.NaN : Math.round((Number(s) * scala) / passo) * passo
  return n >= m.min && n <= m.max ? n : Number.NaN
}

// A stored value as written in its field, in the field's unit (minutes shown as hours).
const nelCampo = (v: Valore, scala: number) => (v == null ? "" : numeroNelCampo(Number(v) / scala))

/** "Un numero da 0,25 a 12." in the field's unit. */
const fuori = (m: Range, scala: number) =>
  t("settings.planner.range", { min: numero(m.min / scala), max: numero(m.max / scala) })

/**
 * **Planner** (tavola Impostazioni v82, 191-203 and 400-412): the thresholds of good months and
 * next nights, the Moon per filter band, the narrowband twilight. Ranges, factory values and
 * choices come from the backend (`config.KEYS`); a change rewrites the projects there.
 */
export function Planner() {
  const formato = useFormato()
  const preferenze = usePreferenze().data
  const cache = useQueryClient()
  const scrivi = useScriviImpostazioni(() => {
    for (const k of ["projects", "tonight", "planner", "weather", "selection"])
      void cache.invalidateQueries({ queryKey: [k] })
  })
  if (!preferenze) return null
  const { values, factory, ranges } = preferenze
  const misura = (k: string): Range => ranges[k] ?? { min: 0, max: 0 }
  const tel = formato === "telefono"
  const manda: Scrivi = (v) => scrivi.mutate(v)
  return (
    <Tema>
      <div className={tel ? "al-imp__colonna-18" : "al-imp__griglia-2"}>
        <CartaSoglie
          formato={formato}
          values={values}
          factory={factory}
          misura={misura}
          manda={manda}
        />
        <CartaLuna
          formato={formato}
          values={values}
          factory={factory}
          misura={misura}
          manda={manda}
          sopra={altezza(Number(values.moon_above_deg))}
        />
        <CartaNotte
          formato={formato}
          scelto={String(values[TWILIGHT])}
          partenza={String(factory[TWILIGHT])}
          scelte={(preferenze.choices[TWILIGHT] ?? []).map(String)}
          manda={manda}
        />
      </div>
    </Tema>
  )
}

// What every Planner settings card gets: values, factory values, ranges, and the save.
type Dati = {
  formato: Formato
  values: Record<string, Valore>
  factory: Record<string, string | number>
  misura: (k: string) => Range
  manda: Scrivi
}

// Title of a Planner settings card, its subtitle beside it on desktop only.
function Testa({ tel, tit, sub }: { tel: boolean; tit: string; sub?: string }) {
  if (tel) return <span className="al-imp__testo-28">{tit}</span>
  return (
    <span className="al-imp__riga-9">
      <span className="al-imp__testo-3">{tit}</span>
      {sub && <span className="al-imp__testo-5">{sub}</span>}
    </span>
  )
}

// Error under a Planner settings field, announced; nothing when there is none.
function Errore({ tel, testo }: { tel: boolean; testo: string }) {
  if (!testo) return null
  return (
    <span className={tel ? "al-imp__testo-30" : "al-imp__testo-20"} aria-live="polite">
      {`✕ ${testo}` /* glifo-ok: segno della tavola */}
    </span>
  )
}

// Planner thresholds card: a field per threshold with default and source, and a reset.
function CartaSoglie({ formato, values, factory, misura, manda }: Dati) {
  const tel = formato === "telefono"
  const [scritti, setScritti] = useState<Record<string, string>>(() =>
    Object.fromEntries(SOGLIE.map((s) => [s.k, nelCampo(values[s.k], s.scala)])),
  )
  const righe = SOGLIE.map((s) => {
    const m = misura(s.k)
    const n = letto(scritti[s.k] ?? "", s.scala, m, s.passo)
    const err = Number.isNaN(n) ? fuori(m, s.scala) : ""
    const p0 = Number(factory[s.k])
    return { s, n, err, p0, cambiato: !err && n !== p0 }
  })
  const salva = (s: Soglia, n: number) => {
    if (Number.isNaN(n)) return
    // a rounded step shows what leaves: 10,3 h stays 10,5
    if (s.passo) setScritti((v) => ({ ...v, [s.k]: nelCampo(n, s.scala) }))
    if (n !== Number(values[s.k])) manda({ [s.k]: n })
  }
  const diverse = SOGLIE.filter((s) => Number(values[s.k]) !== Number(factory[s.k]))
  const rimetti = () => {
    setScritti(Object.fromEntries(SOGLIE.map((s) => [s.k, nelCampo(factory[s.k], s.scala)])))
    manda(Object.fromEntries(SOGLIE.map((s) => [s.k, Number(factory[s.k])])))
  }
  const bottone = diverse.length > 0 && (
    <a
      href="#"
      onClick={gesto(rimetti)}
      className={
        tel
          ? "al-bottone al-bottone--contorno al-bottone--blocco al-imp__testo-31"
          : "al-bottone al-bottone--contorno"
      }
    >
      {t("settings.planner.reset")}
    </a>
  )
  return (
    <Carta
      formato={formato}
      colonne={12}
      ritardo={0}
      padding={tel ? "20px" : "24px 28px"}
      gap={0}
      etichetta={t("settings.planner")}
    >
      <Testa tel={tel} tit={t("settings.planner")} sub={t("settings.planner.sub")} />
      {righe.map(({ s, n, err, p0, cambiato }) => {
        const unita = t(s.u, { n: "" }).trim()
        const fonte = t("settings.planner.start", {
          v: t(s.u, { n: numero(p0 / s.scala) }),
          fonte: t(s.fonte),
        })
        const campo = (
          <span className={tel ? "al-imp__riga-42" : "al-imp__riga-12"}>
            <input
              type="text"
              inputMode="decimal"
              value={scritti[s.k] ?? ""}
              onChange={(e) => setScritti({ ...scritti, [s.k]: e.target.value.slice(0, 6) })}
              onBlur={() => salva(s, n)}
              onKeyDown={(e) => {
                if (e.key === "Enter") e.currentTarget.blur() // blur saves, once
              }}
              placeholder={nelCampo(p0, s.scala)}
              aria-label={t(s.l)}
              aria-invalid={err ? "true" : "false"}
              className={
                tel
                  ? "al-campo al-campo--numero al-imp__blocco-19"
                  : "al-campo al-campo--numero al-campo--piccolo al-imp__blocco-19"
              }
            />
            <span className={tel ? "al-imp__testo-5" : "al-imp__testo-2"}>{unita}</span>
            {!tel && cambiato && (
              <span className="al-imp__testo-22">{t("settings.planner.changed")}</span>
            )}
          </span>
        )
        return tel ? (
          <div key={s.k} className="al-imp__riga-41">
            <span className="al-imp__colonna-27">
              <span className="al-imp__testo-17">{t(s.l)}</span>
              <span className="al-imp__testo-8">{fonte}</span>
              <Errore tel testo={err} />
            </span>
            {campo}
          </div>
        ) : (
          <div key={s.k} className="al-imp__griglia-9">
            <span className="al-imp__testo-2">{t(s.l)}</span>
            <span className="al-imp__colonna-13">
              {campo}
              <Errore tel={false} testo={err} />
            </span>
            <span className="al-imp__testo-5">{fonte}</span>
          </div>
        )
      })}
      {tel ? (
        bottone
      ) : (
        <span className="al-imp__riga-21">
          <span>{t("settings.planner.readers")}</span>
          {bottone}
        </span>
      )}
    </Carta>
  )
}

/** A card of the board's `plCarte`: rows label, control, source; a note at the foot. */
function CartaRighe({
  formato,
  tit,
  sub,
  nota,
  children,
}: {
  formato: Formato
  tit: string
  sub: string
  nota?: string
  children: ReactNode
}) {
  const tel = formato === "telefono"
  return (
    <Carta
      formato={formato}
      colonne={12}
      ritardo={0}
      padding={tel ? "20px" : "24px 28px"}
      gap={0}
      etichetta={tit}
    >
      <span className="al-imp__riga-22">
        <span className={tel ? "al-imp__testo-27" : "al-imp__testo-3"}>{tit}</span>
        <span className="al-imp__testo-5">{sub}</span>
      </span>
      {children}
      {nota && <span className="al-imp__blocco-21">{nota}</span>}
    </Carta>
  )
}

// Line of a Planner settings card: label, control, then its default or note.
function Riga({ l, s, children }: { l: string; s: string; children: ReactNode }) {
  return (
    <div className="al-imp__riga-15">
      <span className="al-imp__blocco-16">{l}</span>
      <span className="al-imp__colonna-12">{children}</span>
      <span className="al-imp__blocco-17">{s}</span>
    </div>
  )
}

// Moon per object card: per filter band, distance at full Moon and days to halve it.
function CartaLuna({ formato, values, factory, misura, manda, sopra }: Dati & { sopra: string }) {
  const tel = formato === "telefono"
  const chiavi = BANDE.flatMap(({ b }) => [`moon_${b}_deg`, `moon_${b}_days`])
  const [scritti, setScritti] = useState<Record<string, string>>(() =>
    Object.fromEntries(chiavi.map((k) => [k, nelCampo(values[k], 1)])),
  )
  const salva = (k: string) => {
    const n = letto(scritti[k] ?? "", 1, misura(k))
    if (!Number.isNaN(n) && n !== Number(values[k])) manda({ [k]: n })
  }
  return (
    <CartaRighe
      formato={formato}
      tit={t("settings.planner.moon")}
      sub={t("settings.planner.moon.sub")}
      nota={t("settings.planner.moon.note", { sopra })}
    >
      {BANDE.map(({ b, l, fonte }) => {
        const kd = `moon_${b}_deg`
        const kg = `moon_${b}_days`
        const bad = (k: string) => Number.isNaN(letto(scritti[k] ?? "", 1, misura(k)))
        // the first wrong field speaks, as the board writes one message per row
        const sbagliata = [kd, kg].find(bad)
        const campo = (k: string, aria: Chiave, u: Chiave, pre?: Chiave) => (
          <span className="al-imp__riga-12">
            {pre && <span className="al-imp__testo-2">{t(pre)}</span>}
            <input
              type="text"
              inputMode="numeric"
              value={scritti[k] ?? ""}
              onChange={(e) => setScritti({ ...scritti, [k]: e.target.value.slice(0, 5) })}
              onBlur={() => salva(k)}
              onKeyDown={(e) => {
                if (e.key === "Enter") e.currentTarget.blur() // blur saves, once
              }}
              placeholder={nelCampo(factory[k], 1)}
              aria-label={t(aria, { riga: t(l) })}
              aria-invalid={bad(k) ? "true" : "false"}
              className={
                tel ? "al-campo al-imp__blocco-19" : "al-campo al-campo--piccolo al-imp__blocco-19"
              }
            />
            <span className="al-imp__testo-2">{t(u)}</span>
          </span>
        )
        return (
          <Riga
            key={b}
            l={t(l)}
            s={t("settings.planner.moon.start", {
              deg: numero(Number(factory[kd])),
              giorni: numero(Number(factory[kg])),
              fonte: t(fonte),
            })}
          >
            <span className="al-imp__riga-16">
              {campo(kd, "settings.planner.moon.aria.deg", "settings.planner.moon.full")}
              {campo(
                kg,
                "settings.planner.moon.aria.days",
                "settings.planner.moon.days",
                "settings.planner.moon.half",
              )}
            </span>
            {sbagliata && <Errore tel={false} testo={fuori(misura(sbagliata), 1)} />}
          </Riga>
        )
      })}
    </CartaRighe>
  )
}

// Night of the plan card: twilight fixed for broadband, chosen for narrowband.
function CartaNotte({
  formato,
  scelto,
  partenza,
  scelte,
  manda,
}: {
  formato: Formato
  scelto: string
  partenza: string
  scelte: readonly string[]
  manda: Scrivi
}) {
  const tel = formato === "telefono"
  const nome = (k: string) => t(NOMI_CREPUSCOLO[k] ?? "settings.planner.twilight.astronomical")
  const etichetta = t("settings.planner.twilight.narrow")
  return (
    <CartaRighe
      formato={formato}
      tit={t("settings.planner.night")}
      sub={t("settings.planner.night.sub")}
    >
      <Riga l={t("settings.planner.twilight.broad")} s={t("settings.planner.twilight.fixed")}>
        <span className="al-imp__testo-19">{t("settings.planner.twilight.astronomical")}</span>
      </Riga>
      <Riga l={etichetta} s={t("settings.planner.twilight.start", { v: nome(partenza) })}>
        <span className="al-imp__riga-17" role="radiogroup" aria-label={etichetta}>
          {scelte.map((k) => (
            <a
              key={k}
              className={
                (tel ? "al-imp__riga-40 al-imp__anello" : "al-imp__riga-18 al-imp__anello") +
                (scelto === k ? " al-imp__anello--scelto" : "")
              }
              href="#"
              role="radio"
              aria-checked={scelto === k ? "true" : "false"}
              onClick={gesto(() => {
                if (k !== scelto) manda({ [TWILIGHT]: k })
              })}
            >
              {nome(k)}
            </a>
          ))}
        </span>
      </Riga>
    </CartaRighe>
  )
}
