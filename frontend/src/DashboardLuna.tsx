import { useQuery } from "@tanstack/react-query"
import { useState } from "react"
import { Link } from "react-router"

import { useAdesso } from "./adesso"
import { api } from "./api/client"
import type { components } from "./api/schema"
import { Avviso } from "./componenti/Avviso"
import { CalendarioLuna, type GiornoLuna } from "./componenti/CalendarioLuna"
import { Carta } from "./componenti/Carta"
import { ESITO } from "./componenti/esito"
import { gesto } from "./componenti/gesto"
import { Icona } from "./componenti/Icona"
import { Luna } from "./componenti/Luna"
import { Pillola } from "./componenti/Pillola"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { Ripresa } from "./componenti/Ripresa"
import type { Formato } from "./componenti/Tema"
import { latiDellaRipresa } from "./DashboardDati"
import type { TonightOut as Stanotte, WeatherOut as Meteo } from "./api/tipi"
import { quandoDellEvento, quandoDellaLuna } from "./DashboardNotte"
import { pigra } from "./pigra"
import { Pigre } from "./Pigre"
import { useStanotte } from "./Stanotte"
import {
  giornoDelMese,
  giornoEMese,
  giornoENumero,
  maiuscola,
  numero,
  oraDelSito,
  oreEMinuti,
  oreOSenzaDurata,
  t,
  annoIso,
  meseIso,
  numeroDelGiorno,
  numeroDelMese,
} from "./i18n"

/**
 * The Moon card of the Dashboard (board v139, `Dashboard.dc.html` 40-54): tonight's phase and
 * pills, the shooting sides, the details, the month's Moon with the nights shot; on the other
 * side of the choice, the Sun (`DashboardSole`). The phone keeps its v76 card, with the Moon only
 * (`DashboardLunaTelefono`), until step 48.
 */

// The Sun's side: its file comes when it is chosen.
const DashboardSole = pigra(() => import("./DashboardSole"), "DashboardSole")

// Answer of `GET /moon/calendar`: this month and the next, with the Moon rule's bounds.
type Calendario = components["schemas"]["MoonCalendarOut"]
// A calendar day: phase, lit fraction, dark with and without Moon, verdict, nights shot.
type GiornoDetto = Calendario["nights"][number]

/** This month and the next as the background round wrote them; empty until it has run. */
export function useCalendario() {
  // the night in the key: at sunrise tonight changes, and the calendar's "today" with it
  const notte = useStanotte().data?.night ?? null
  return useQuery({
    queryKey: ["moon-calendar", notte],
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/moon/calendar")
      if (error) throw new Error(t("dashboard.moon.calendar.failed"))
      return data
    },
    staleTime: 60 * 60 * 1000,
    // the round passes every minute: reread until it writes
    refetchInterval: (q) => (q.state.data?.nights.length === 0 ? 15_000 : false),
  })
}

/** The Moon scale's two bounds from the forecast's scales (Meteo, ING 25/65). */
function soglieDellaLuna(meteo: Meteo | undefined): { buona: string; limite: string } | null {
  const passi = meteo?.scales.find((s) => s.code === "moon")?.steps ?? []
  const buona = passi.find((p) => p.level === "marginal")?.bound
  const limite = passi.find((p) => p.level === "nogo")?.bound
  return buona == null || limite == null ? null : { buona: numero(buona), limite: numero(limite) }
}

/** "Casa: M 31, M 33, 180 frame", for each night shot that day. */
function cosaRipreso(g: GiornoDetto): string {
  return g.shots
    .map(
      (s) =>
        `${s.site}: ${[...s.objects, t("unit.frames", { n: numero(s.frames) })].join(" \u00b7 ")}`,
    )
    .join(" \u00b7 ")
}

// tonight's Moon, as `/tonight` writes it
type LunaStanotte = NonNullable<Stanotte["moon"]>

/** A calendar day as the calendar draws it: step, hours without Moon, event, star, words. */
function giornoDi(n: GiornoDetto, sel: boolean, scegli: (d: string) => void): GiornoLuna {
  const ore = oreEMinuti(n.moonless_dark_s)
  const ripreso = n.shots.length > 0
  return {
    d: numeroDelGiorno(n.date),
    g: ESITO[n.level],
    ore,
    ...(n.event ? { evento: n.event === "new" ? ("nuova" as const) : ("piena" as const) } : {}),
    stella: ripreso,
    sel,
    ...(ripreso ? { on: () => scegli(n.date) } : {}),
    aria:
      t("dashboard.moon.day.aria", {
        giorno: giornoEMese(n.date),
        gradino: t(`weather.word.moon.${n.level}`),
        ore,
      }) + (ripreso ? t("dashboard.moon.day.shot") : ""),
  }
}

/** The pills under the phase: highest in the chart, distance, age, where it rises. */
function pilloleDi(luna: LunaStanotte): string[] {
  const alta = luna.highest_in_chart ?? luna.highest
  return [
    t("dashboard.moon.pill.highest", {
      gradi: numero(Math.round(alta.altitude_deg)),
      ora: oraDelSito(alta.at),
    }),
    t("dashboard.moon.pill.distance", { km: numero(luna.distance_km) }),
    t(luna.age_days === 1 ? "dashboard.moon.pill.age.one" : "dashboard.moon.pill.age", {
      n: numero(luna.age_days),
    }),
    ...(luna.rise_compass
      ? [t("dashboard.moon.pill.rises", { dove: t(`unit.compass.${luna.rise_compass}`) })]
      : []),
  ]
}

/** The detail's three values: age with the next full Moon, distance, where and when it rises. */
function dettagliDi(s: Stanotte, luna: LunaStanotte, adesso: number) {
  return [
    {
      l: t("dashboard.moon.age"),
      v: t(luna.age_days === 1 ? "dashboard.moon.age.value.one" : "dashboard.moon.age.value", {
        n: numero(luna.age_days),
      }),
      s: luna.next_full
        ? t("dashboard.moon.fullDate", { giorno: giornoDelMese(luna.next_full) })
        : "",
    },
    {
      l: t("ui.word.distance"),
      v: t("dashboard.moon.distance.value", { km: numero(luna.distance_km) }),
      s: "",
    },
    {
      l: t("ui.word.rises"),
      v: luna.rise_compass ? t(`unit.compass.${luna.rise_compass}`) : t("ui.word.notTonight"),
      s: luna.rise ? quandoDellEvento(s, "at", luna.rise, adesso) : "",
    },
  ]
}

/** The chosen night shot: title with the hours, its page in Notti, what was shot. */
function notteRipresa(sel: GiornoDetto) {
  // as the board: the day's first night gives the hours, the others go in words
  const primo = sel.shots[0]
  return {
    titolo: t("dashboard.moon.shot.title", {
      giorno: maiuscola(giornoEMese(sel.date)),
      ore: primo ? oreOSenzaDurata(primo.integration_s, primo.untimed) : "",
    }),
    a: `/notti?notte=${primo?.night_id ?? ""}`,
    cosa: cosaRipreso(sel),
  }
}

/**
 * The Moon card worked out once for both forms: the pills, the details, the calendar's days
 * and its navigation, the night shot that was chosen. Only wording: the API judged it all.
 */
export function useLunaDellaDashboard(s: Stanotte, meteo: Meteo | undefined, formato: Formato) {
  const [dettaglio, setDettaglio] = useState(false)
  const [scelto, setScelto] = useState<string | null>(null)
  const adesso = useAdesso()
  const luna = s.moon
  const soglie = soglieDellaLuna(meteo)
  const { cal, sel } = useMeseDellaLuna(formato, soglie, scelto, setScelto)
  return {
    luna,
    pillole: luna ? pilloleDi(luna) : [],
    dettagli: luna ? dettagliDi(s, luna, adesso) : [],
    legenda: soglie ? t("dashboard.moon.detail.legend", soglie) : "",
    dettaglio: dettaglio && luna !== null && luna !== undefined,
    apri: gesto(() => setDettaglio(!dettaglio)),
    chiudi: gesto(() => setDettaglio(false)),
    aperto: dettaglio,
    lati: s.shooting?.length ? latiDellaRipresa(s) : [],
    cal,
    notte: sel ? { ...notteRipresa(sel), chiudi: gesto(() => setScelto(null)) } : null,
    pct: luna ? t("dashboard.moon.pct", { pct: numero(luna.illumination_pct) }) : "",
    quando: quandoDellaLuna(s, adesso),
    scelta: [{ l: t("ui.word.moon"), sel: true }],
  }
}

/**
 * The month's Moon in the card: the calendar or why it is missing, its months back and forth,
 * and the night shot chosen in it (forgotten on a month change).
 */
function useMeseDellaLuna(
  formato: Formato,
  soglie: { buona: string; limite: string } | null,
  scelto: string | null,
  setScelto: (d: string | null) => void,
) {
  const calendario = useCalendario()
  const [mese, setMese] = useState<string | null>(null)
  const { mesi, visto, iMese, delMese, oggi } = meseVisto(calendario.data, mese)
  const scegli = (d: string) => setScelto(scelto === d ? null : d)
  const giorni = delMese.map((n) => giornoDi(n, scelto === n.date, scegli))
  const sel = delMese.find((n) => n.date === scelto && n.shots.length)
  const avviso = avvisoDelCalendario(calendario.isError, calendario.data, formato)
  const cal =
    avviso ??
    (visto && (
      <CalendarioLuna
        anno={Number(annoIso(visto))}
        mese={numeroDelMese(visto) - 1}
        giorni={giorni}
        {...oggi}
        {...(soglie ?? SENZA_SOGLIE)}
        nuova={eventoDetto(delMese, "new")}
        piena={eventoDetto(delMese, "full")}
        onPrima={() => {
          setMese(mesi[iMese - 1] ?? null)
          setScelto(null)
        }}
        onDopo={() => {
          setMese(mesi[iMese + 1] ?? null)
          setScelto(null)
        }}
        primaNo={iMese <= 0}
        dopoNo={iMese >= mesi.length - 1}
        formato={formato}
      />
    ))
  return { cal, sel }
}

// the legend's bounds when the forecast has no Moon scale: the steps without percent
const SENZA_SOGLIE = { buona: "", limite: "" }

/** Today's number when today is in the shown month, as the calendar's prop; else nothing. */
function oggiNelMese(oggi: string | null | undefined, visto: string | null): { oggi?: number } {
  return visto && oggi?.startsWith(visto) ? { oggi: numeroDelGiorno(oggi) } : {}
}

/** The months the calendar has, the one shown (the chosen one, else the first) and its days. */
function meseVisto(cal: Calendario | undefined, mese: string | null) {
  const notti = cal?.nights ?? []
  const mesi = [...new Set(notti.map((n) => meseIso(n.date)))]
  const visto = mese && mesi.includes(mese) ? mese : (mesi[0] ?? null)
  return {
    mesi,
    visto,
    oggi: oggiNelMese(cal?.today, visto),
    iMese: visto ? mesi.indexOf(visto) : -1,
    delMese: visto ? notti.filter((n) => n.date.startsWith(visto)) : [],
  }
}

/** Why the calendar is missing: the API did not answer, or the round has not written it yet. */
function avvisoDelCalendario(errore: boolean, dati: Calendario | undefined, formato: Formato) {
  if (errore)
    return (
      <Avviso
        tipo="riga"
        formato={formato}
        segno="!"
        titolo={t("dashboard.moon.calendar.failed")}
      />
    )
  if (dati && !dati.nights.length)
    return (
      <Avviso tipo="riga" formato={formato} segno="?" titolo={t("dashboard.moon.calendar.none")} />
    )
  return null
}

/** The legend's new or full Moon of the month with its day, or nothing. */
function eventoDetto(delMese: GiornoDetto[], k: "new" | "full"): string {
  const g = delMese.find((n) => n.event === k)
  if (!g) return ""
  return t(k === "new" ? "dashboard.moon.newOn" : "dashboard.moon.fullOn", {
    giorno: giornoENumero(g.date),
  })
}

/** The Moon and Sun card on desktop, as the board draws it: the Moon stays under the Sun, so that
 *  the choice does not shrink the card. */
export function DashboardLuna({
  stanotte: s,
  meteo,
}: {
  stanotte: Stanotte
  meteo: Meteo | undefined
  formato?: Formato
}) {
  const [vista, setVista] = useState<"moon" | "sun">("moon")
  const m = useLunaDellaDashboard(s, meteo, "desktop")
  const luna = m.luna
  return (
    <Carta colonne={5} ritardo={60}>
      <div className="al-dash__riga-10">
        <PillolaScelta
          forma="segmentato"
          classe="al-scelta--sottili"
          misura="piccola"
          opzioni={(["moon", "sun"] as const).map((k) => ({
            l: t(`ui.word.${k}`),
            sel: vista === k,
            on: () => setVista(k),
          }))}
          etichetta={t("dashboard.moon.choice")}
        />
      </div>
      <div className="al-dash__centro-1">
        {vista === "sun" && (
          <Pigre>
            <DashboardSole notte={s.night} />
          </Pigre>
        )}
        <div className="al-dash__colonna-4" data-mostra={String(vista === "moon")}>
          {luna ? (
            <div className="al-riga al-spazio-5">
              <span className="al-dash__blocco-4">
                <Luna
                  percento={luna.illumination_pct}
                  lato={luna.lit_side === "right" ? "destra" : "sinistra"}
                  misura={64}
                  piena
                />
              </span>
              <div className="al-colonna al-spazio-1 al-flessibile">
                <span className="al-testo al-testo--testo al-testo--tenue">
                  {t("dashboard.moon.tonight")}
                </span>
                <span className="al-testo al-testo--titolo al-testo--forte">
                  {t(`moon.${luna.phase_key}`)}
                </span>
                <span className="al-testo al-testo--testo al-testo--tenue">{m.quando}</span>
              </div>
              <div className="al-colonna al-colonna--a-destra al-spazio-3">
                <a
                  className="al-bottone al-bottone--tenue al-bottone--icona"
                  href="#"
                  onClick={m.apri}
                  aria-expanded={m.aperto}
                  aria-label={t("dashboard.moon.detail.open")}
                >
                  {"\u2197"}
                </a>
                <span className="al-testo al-testo--numero">{m.pct}</span>
              </div>
            </div>
          ) : (
            <Avviso tipo="riga" segno="?" titolo={t("dashboard.moon.noZone")} />
          )}
          <div className="al-riga al-riga--estesa al-a-capo al-spazio-2">
            {m.pillole.map((p) => (
              <Pillola key={p} esito="neutra" dimensione="piccola" testo={p} />
            ))}
          </div>
          {m.lati.length > 0 && (
            <div className="al-dash__griglia-3">
              {m.lati.map((r) => (
                <span key={r.tipo} className="al-dash__colonna-7 al-interno">
                  <Ripresa tipo={r.tipo} testo={r.nome} forma="segno" />
                  <b className="al-testo al-testo--grande">{r.v}</b>
                  <span className="al-testo al-testo--nota al-testo--tenue">{r.sotto}</span>
                </span>
              ))}
            </div>
          )}
          {m.dettaglio && (
            <div
              className="al-dash__colonna-8 al-interno"
              role="region"
              aria-label={t("dashboard.moon.detail")}
            >
              <span className="al-riga al-tra al-spazio-3">
                <b className="al-testo al-testo--testo al-testo--forte">
                  {t("dashboard.moon.detail")}
                </b>
                <a
                  className="al-bottone al-bottone--tenue al-bottone--icona"
                  href="#"
                  onClick={m.chiudi}
                  aria-label={t("dashboard.moon.detail.close")}
                >
                  <Icona nome="croce" />
                </a>
              </span>
              <div className="al-comune__griglia-4">
                {m.dettagli.map((v) => (
                  <span key={v.l} className="al-colonna al-spazio-1 al-riducibile">
                    <span className="al-testo al-testo--nota al-testo--tenue">{v.l}</span>
                    <b className="al-testo al-testo--medio al-testo--forte">{v.v}</b>
                    <span className="al-testo al-testo--nota al-testo--tenue">{v.s}</span>
                  </span>
                ))}
              </div>
              {m.legenda && (
                <span className="al-testo al-testo--nota al-testo--tenue">{m.legenda}</span>
              )}
            </div>
          )}
          {m.cal}
          {m.notte && (
            <div className="al-comune__griglia-5 al-interno al-dash__blocco-15">
              <b className="al-testo al-testo--forte">{m.notte.titolo}</b>
              <Link
                className="al-bottone al-bottone--tenue al-bottone--icona"
                to={m.notte.a}
                aria-label={t("dashboard.moon.shot.open")}
                title={t("nav.nights")}
              >
                {"\u2197"}
              </Link>
              <a
                className="al-bottone al-bottone--tenue al-bottone--icona al-comune__chiudi"
                href="#"
                onClick={m.notte.chiudi}
                aria-label={t("action.close")}
              >
                <Icona nome="croce" />
              </a>
              <span className="al-testo al-testo--piccolo al-testo--tenue al-dash__blocco-14">
                {m.notte.cosa}
              </span>
            </div>
          )}
        </div>
      </div>
    </Carta>
  )
}
