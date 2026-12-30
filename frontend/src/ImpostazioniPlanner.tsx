import { useQueryClient } from "@tanstack/react-query"
import { useState, type ReactNode } from "react"

import { CartaImpostazioni, Errore } from "./ImpostazioniComune"
import { useFormato } from "./componenti/formato"
import { gesto } from "./componenti/gesto"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { Tema, type Formato } from "./componenti/Tema"
import { useScriviImpostazioni } from "./ImpostazioniGenerale"
import { altezza } from "./ImpostazioniLuna"
import type { Range } from "./api/tipi"
import { type Chiave, giornoMeseAnno, numero, numeroNelCampo, t } from "./i18n"
import { usePreferenze } from "./preferenze"

// A saved setting as `GET /settings` sends it; missing or null when never written.
type Valore = string | number | null | undefined
// Saves some settings at once (`PATCH /settings`); projects, tonight, planner, weather and
// selection then read again.
type Scrivi = (values: Record<string, number | string>) => void

/**
 * A threshold of the board's `SG`: hours are stored in minutes, so `scala` 60;
 * the Red Spot's drift in hundredths, so 100. `passo` is the
 * stored multiple the backend wants (`config.STEPS`).
 */
type Soglia = {
  k: string
  l: Chiave
  fonte: Chiave
  u: Chiave
  scala: 1 | 60 | 100
  passo?: number
}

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
    fonte: "ui.noConvention",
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
    fonte: "ui.noConvention",
    u: "settings.planner.hours",
    scala: 60,
  },
  {
    k: "planner_new_min",
    l: "settings.planner.new",
    fonte: "ui.noConvention",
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
  {
    k: "planner_margin_pct",
    l: "settings.planner.margin",
    fonte: "settings.planner.margin.source",
    u: "settings.planner.pct",
    scala: 1,
  },
  {
    k: "planner_small_pct",
    l: "settings.planner.small",
    fonte: "ui.noConvention",
    u: "settings.planner.pct",
    scala: 1,
  },
]

// The Solar system's thresholds: usable altitude, dispersion corrector, the Red Spot's place, meetings.
const SOGLIE_SOLARI: readonly Soglia[] = [
  {
    k: "planner_solar_alt_deg",
    l: "settings.planner.solar.alt",
    fonte: "settings.planner.alt.source",
    u: "unit.deg",
    scala: 1,
  },
  {
    k: "planner_adc_deg",
    l: "settings.planner.solar.adc",
    fonte: "settings.planner.solar.adc.source",
    u: "unit.deg",
    scala: 1,
  },
  {
    k: "planner_spot_deg",
    l: "settings.planner.solar.spot",
    fonte: "settings.planner.solar.spot.source",
    u: "unit.deg",
    scala: 1,
  },
  {
    k: "planner_spot_drift",
    l: "settings.planner.solar.drift",
    fonte: "settings.planner.solar.spot.source",
    u: "settings.planner.solar.drift.unit",
    scala: 100,
  },
  {
    k: "planner_meeting_deg",
    l: "settings.planner.solar.meeting",
    fonte: "ui.noConvention",
    u: "unit.deg",
    scala: 1,
  },
]
// The day the Red Spot was at that longitude.
const GIORNO_MACCHIA = "planner_spot_on"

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
  t("settings.moon.range", { min: numero(m.min / scala), max: numero(m.max / scala) })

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
      <div className={tel ? "al-colonna al-spazio-4" : "al-imp__griglia-2"}>
        <CartaSoglie
          formato={formato}
          soglie={SOGLIE}
          titolo={t("nav.planner")}
          sotto={t("settings.planner.sub")}
          letture={t("settings.planner.readers")}
          values={values}
          factory={factory}
          misura={misura}
          manda={manda}
        />
        <CartaSoglie
          formato={formato}
          soglie={SOGLIE_SOLARI}
          giorno={GIORNO_MACCHIA}
          titolo={t("ui.word.solarSystem")}
          sotto={t("settings.planner.solar.sub")}
          letture={t("settings.planner.solar.readers")}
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
  if (tel) return <span className="al-testo al-testo--titolo al-testo--forte">{tit}</span>
  return (
    <span className="al-imp__riga-9">
      <span className="al-testo al-testo--titolo al-testo--forte">{tit}</span>
      {sub && <span className="al-testo al-testo--piccolo al-testo--tenue">{sub}</span>}
    </span>
  )
}

// Planner thresholds card: a field per threshold with default and source, and a reset.
function CartaSoglie({
  formato,
  soglie,
  giorno,
  titolo,
  sotto,
  letture,
  values,
  factory,
  misura,
  manda,
}: Dati & {
  soglie: readonly Soglia[]
  /** A setting that is a day, written under the thresholds. */
  giorno?: string
  titolo: string
  sotto: string
  letture: string
}) {
  const tel = formato === "telefono"
  const [scritti, setScritti] = useState<Record<string, string>>(() =>
    Object.fromEntries(soglie.map((s) => [s.k, nelCampo(values[s.k], s.scala)])),
  )
  const righe = soglie.map((s) => {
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
  const cambiate =
    soglie.some((s) => Number(values[s.k]) !== Number(factory[s.k])) ||
    (giorno !== undefined && values[giorno] !== factory[giorno])
  const rimetti = () => {
    setScritti(Object.fromEntries(soglie.map((s) => [s.k, nelCampo(factory[s.k], s.scala)])))
    manda({
      ...Object.fromEntries(soglie.map((s) => [s.k, Number(factory[s.k])])),
      ...(giorno && { [giorno]: String(factory[giorno]) }),
    })
  }
  const bottone = cambiate && (
    <a
      href="#"
      onClick={gesto(rimetti)}
      className={
        tel
          ? "al-bottone al-bottone--contorno al-bottone--blocco"
          : "al-bottone al-bottone--contorno"
      }
    >
      {t("settings.planner.reset")}
    </a>
  )
  return (
    <CartaImpostazioni formato={formato} colonne={12} gap={0} etichetta={titolo}>
      <Testa tel={tel} tit={titolo} sub={sotto} />
      {righe.map(({ s, n, err, p0, cambiato }) => {
        const unita = t(s.u, { n: "" }).trim()
        const fonte = t("settings.planner.start", {
          v: t(s.u, { n: numero(p0 / s.scala) }),
          fonte: t(s.fonte),
        })
        const campo = (
          <span className={tel ? "al-riga al-spazio-2" : "al-riga al-spazio-3"}>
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
              className="al-campo al-campo--numero al-imp__blocco-19"
            />
            <span
              className={
                tel
                  ? "al-testo al-testo--piccolo al-testo--tenue"
                  : "al-testo al-testo--testo al-testo--tenue"
              }
            >
              {unita}
            </span>
            {!tel && cambiato && (
              <span className="al-testo al-testo--nota al-testo--forte">
                {t("settings.planner.changed")}
              </span>
            )}
          </span>
        )
        return tel ? (
          <div key={s.k} className="al-riga al-tra al-spazio-4 al-separato">
            <span className="al-colonna al-spazio-1 al-riducibile">
              <span className="al-testo al-testo--testo">{t(s.l)}</span>
              <span className="al-testo al-testo--nota al-testo--tenue">{fonte}</span>
              <Errore tel testo={err} />
            </span>
            {campo}
          </div>
        ) : (
          <div key={s.k} className="al-imp__griglia-9 al-separato al-separato--riga">
            <span className="al-testo al-testo--testo al-testo--tenue">{t(s.l)}</span>
            <span className="al-colonna al-spazio-2 al-riducibile">
              {campo}
              <Errore tel={false} testo={err} />
            </span>
            <span className="al-testo al-testo--piccolo al-testo--tenue">{fonte}</span>
          </div>
        )
      })}
      {giorno && (
        <Riga
          l={t("settings.planner.solar.spotOn")}
          s={t("settings.planner.start", {
            v: giornoMeseAnno(String(factory[giorno]), true),
            fonte: t("settings.planner.solar.spot.source"),
          })}
        >
          <input
            type="date"
            className="al-campo"
            aria-label={t("settings.planner.solar.spotOn")}
            key={String(values[giorno] ?? "")}
            defaultValue={String(values[giorno] ?? "")}
            // a year typed by hand passes through 0002: saved when one leaves
            onBlur={(e) => {
              const g = e.target.value
              if (g && g !== values[giorno]) manda({ [giorno]: g })
            }}
          />
        </Riga>
      )}
      {tel ? (
        bottone
      ) : (
        <span className="al-imp__riga-21 al-separato al-testo al-testo--testo">
          <span>{letture}</span>
          {bottone}
        </span>
      )}
    </CartaImpostazioni>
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
  return (
    <CartaImpostazioni formato={formato} colonne={12} gap={0} etichetta={tit}>
      <span className="al-imp__riga-22">
        <span className="al-testo al-testo--titolo al-testo--forte">{tit}</span>
        <span className="al-testo al-testo--piccolo al-testo--tenue">{sub}</span>
      </span>
      {children}
      {nota && <span className="al-testo al-testo--testo al-separato">{nota}</span>}
    </CartaImpostazioni>
  )
}

// Line of a Planner settings card: label, control, then its default or note.
function Riga({ l, s, children }: { l: string; s: string; children: ReactNode }) {
  return (
    <div className="al-imp__riga-15 al-separato al-separato--riga">
      <span className="al-imp__blocco-16 al-testo al-testo--testo al-testo--tenue">{l}</span>
      <span className="al-imp__colonna-12">{children}</span>
      <span className="al-imp__blocco-17 al-testo al-testo--piccolo al-testo--tenue">{s}</span>
    </div>
  )
}

// Moon per object card: per filter band, distance at full Moon and days to halve it.
function CartaLuna({ formato, values, factory, misura, manda, sopra }: Dati & { sopra: string }) {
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
          <span className="al-riga al-spazio-3">
            {pre && <span className="al-testo al-testo--testo al-testo--tenue">{t(pre)}</span>}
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
              className="al-campo al-imp__blocco-19"
            />
            <span className="al-testo al-testo--testo al-testo--tenue">{t(u)}</span>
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
            <span className="al-riga al-a-capo al-spazio-3">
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
  const nome = (k: string) => t(NOMI_CREPUSCOLO[k] ?? "settings.planner.twilight.astronomical")
  const etichetta = t("settings.planner.twilight.narrow")
  return (
    <CartaRighe
      formato={formato}
      tit={t("settings.planner.night")}
      sub={t("settings.planner.night.sub")}
    >
      <Riga l={t("settings.planner.twilight.broad")} s={t("settings.planner.twilight.fixed")}>
        <span className="al-testo al-testo--testo">
          {t("settings.planner.twilight.astronomical")}
        </span>
      </Riga>
      <Riga l={etichetta} s={t("settings.planner.twilight.start", { v: nome(partenza) })}>
        <span className="al-riga al-riga--estesa al-a-capo al-spazio-2">
          <PillolaScelta
            ruolo="radio"
            etichetta={etichetta}
            formato={formato}
            opzioni={scelte.map((k) => ({
              l: nome(k),
              sel: scelto === k,
              on: () => {
                if (k !== scelto) manda({ [TWILIGHT]: k })
              },
            }))}
          />
        </span>
      </Riga>
    </CartaRighe>
  )
}
