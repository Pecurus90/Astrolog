import { type CSSProperties, useState } from "react"
import { Link } from "react-router"

import type { components } from "./api/schema"
import { type LuceDelSole, useAttivitaDelSole, useSoleDiOggi } from "./api/solare"
import { Avviso } from "./componenti/Avviso"
import { Pillola } from "./componenti/Pillola"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { creditoDelSole, FotoDelSole } from "./FotoDelSole"
import { type Chiave, giornoDelMese, giornoENumero, giornoIso, numero, oraDelSito, t } from "./i18n"
import { Etichetta } from "./PlannerEtichetta"
import { chiaveDelCorpo } from "./PlannerSolareDati"

/**
 * The Sun in the Dashboard's Moon and Sun card (board v139, `Dashboard.dc.html` 55-72): NOAA's
 * activity, today's picture with the largest regions numbered, the Kp of three days and the
 * aurora. When to shoot it, with the day's seeing, waits for step 46.11. Desktop only until 48.
 */

// Answer of `GET /sun/activity`: the round's status and the card, once written.
type Attivita = components["schemas"]["SunActivity"]
// The Sun's card as the round wrote it.
type CartaDelSole = NonNullable<Attivita["card"]>
// What a Kp says: quiet, active, storm.
type LivelloKp = components["schemas"]["KpLevel"]

// Each level of the Kp: the sheet's name, the outcome of its pill, the sign over its bar.
const KP: Record<LivelloKp, { livello: string; esito: 0 | 1 | 2; segno: string }> = {
  quiet: { livello: "calmo", esito: 0, segno: "" },
  active: { livello: "attivo", esito: 1, segno: "!" },
  storm: { livello: "tempesta", esito: 2, segno: "\u2715" },
}
// [T] Dashboard.dc.html:455: the top of the Kp's scale, a full bar
const KP_MASSIMO = 9
// [T] Dashboard.dc.html:455: percent of the bar under it, so that a zero shows
const KP_PIEDE = 8
// The disc's radius in its drawing.
const RAGGIO = 100
// Half the drawing: a little air around the disc for the numbers on the limb.
const RIQUADRO = 112

/** "sorge 07:54, tramonta 16:39", or that it does neither today. */
function quandoDelSole({ rises_at, sets_at, always }: CartaDelSole["sky"]): string {
  if (always) return t(always === "up" ? "dashboard.sun.alwaysUp" : "dashboard.sun.alwaysDown")
  return [
    rises_at && t("dashboard.moon.rise", { ora: oraDelSito(rises_at) }),
    sets_at && t("dashboard.moon.set", { ora: oraDelSito(sets_at) }),
  ]
    .filter(Boolean)
    .join(" \u00b7 ")
}

/** The big number: the spots counted, or NOAA's number when they are not known; null: neither. */
function numeroDelSole({ day }: CartaDelSole): { n: string; che: string } | null {
  if (day?.spots != null)
    return {
      n: numero(day.spots),
      che: t(day.spots === 1 ? "dashboard.sun.spots.one" : "dashboard.sun.spots"),
    }
  if (day?.wolf != null) return { n: numero(day.wolf), che: t("dashboard.sun.wolf.label") }
  return null
}

/** The day's pills: the regions, NOAA's number when it is not the big one, the radio flux. */
function pilloleDelGiorno(day: NonNullable<CartaDelSole["day"]>): (string | null)[] {
  const gruppi = {
    n: numero(day.groups ?? 0),
    giorno: giornoDelMese(day.day),
  }
  return [
    day.groups
      ? t(day.groups === 1 ? "dashboard.sun.groups.one" : "dashboard.sun.groups", gruppi)
      : t("dashboard.sun.day", gruppi),
    day.spots !== null && day.wolf !== null
      ? t("dashboard.sun.wolf", { n: numero(day.wolf) })
      : null,
    day.flux === null ? null : t("dashboard.sun.flux", { n: numero(day.flux) }),
  ]
}

/** The pills: the day's, then the strongest flare of the last 24 hours. */
function pilloleDelSole({ day, flare, days }: CartaDelSole): string[] {
  const oggi = flare && giornoIso(flare.at) === days[0]
  const brillamento =
    flare &&
    t(oggi ? "dashboard.sun.flare" : "dashboard.sun.flare.yesterday", {
      classe: flare.flare_class,
      ora: oraDelSito(flare.at),
    })
  return [...(day ? pilloleDelGiorno(day) : []), brillamento].filter((p) => p !== null)
}

/** "6 macchie, complessa, appena comparsa". */
function comeE(r: CartaDelSole["regions"][number]): string {
  return [
    t(r.spots === 1 ? "dashboard.sun.region.spots.one" : "dashboard.sun.region.spots", {
      n: numero(r.spots),
    }),
    ...(r.is_complex === null
      ? []
      : [t(r.is_complex ? "dashboard.sun.region.complex" : "dashboard.sun.region.simple")]),
    ...(r.is_new ? [t("dashboard.sun.region.new")] : []),
  ].join(" \u00b7 ")
}

/** Today's disc with the largest regions numbered as in the list beside it. */
function Disco({
  sole: { dati, foto },
  luce,
  regioni,
}: {
  sole: ReturnType<typeof useSoleDiOggi>
  luce: LuceDelSole
  regioni: CartaDelSole["regions"]
}) {
  const segni = regioni.flatMap((r, i) => {
    const posto = dati?.regions.find((m) => m.number === r.number)
    return posto ? [{ ...posto, n: i + 1 }] : []
  })
  return (
    <svg
      viewBox={`${-RIQUADRO} ${-RIQUADRO} ${2 * RIQUADRO} ${2 * RIQUADRO}`}
      className="al-dash__sole"
      role="img"
      aria-label={t("dashboard.sun.picture")}
    >
      <circle r={RAGGIO} fill="var(--cielo-disco)" />
      {dati && foto && (
        <>
          <FotoDelSole
            id="dashboard-sole"
            raggio={RAGGIO}
            asse={dati.axis_deg}
            sole={dati}
            foto={foto}
            oltreIlBordo={luce === "ha"}
          />
          {segni.map(({ n, west, south }) => (
            <g
              key={n}
              transform={`translate(${west * RAGGIO} ${south * RAGGIO})`}
              fontSize="var(--t-medio)"
            >
              <circle r={9} fill="none" stroke="var(--sole-raggio)" strokeWidth={1.5} />
              <Etichetta x={0} y={-13}>
                {n}
              </Etichetta>
            </g>
          ))}
        </>
      )}
    </svg>
  )
}

/** The active regions: the disc in the light chosen, the list, who took the picture. */
function Regioni({ carta }: { carta: CartaDelSole }) {
  const [luce, setLuce] = useState<LuceDelSole>("white")
  const sole = useSoleDiOggi(luce)
  const sotto = sole.manca
    ? t("dashboard.sun.picture.none")
    : sole.dati && creditoDelSole(sole.dati)
  const senza = carta.day?.spots === 0 ? "dashboard.sun.regions.zero" : "dashboard.sun.regions.none"
  return (
    <div className="al-dash__colonna-7 al-interno">
      <div className="al-pannello__testa">
        <b className="al-testo al-testo--testo al-testo--forte">{t("dashboard.sun.regions")}</b>
        <PillolaScelta
          forma="segmentato"
          classe="al-scelta--sottili"
          misura="piccola"
          opzioni={[
            { l: t("solar.sun.white"), sel: luce === "white", on: () => setLuce("white") },
            { l: t("solar.filter.ha"), sel: luce === "ha", on: () => setLuce("ha") },
          ]}
          etichetta={t("solar.sun.light")}
        />
      </div>
      <div className="al-dash__griglia-3">
        <Disco sole={sole} luce={luce} regioni={carta.regions} />
        <div className="al-colonna al-spazio-3">
          {carta.regions.map((r, i) => (
            <span key={r.number} className="al-colonna al-spazio-1">
              <b className="al-testo al-testo--testo al-testo--forte">
                {t("dashboard.sun.region", { i: numero(i + 1), n: String(r.number) })}
              </b>
              <span className="al-testo al-testo--nota al-testo--tenue">{comeE(r)}</span>
            </span>
          ))}
          {carta.regions.length === 0 && (
            <span className="al-testo al-testo--testo al-testo--tenue">{t(senza)}</span>
          )}
        </div>
      </div>
      {sotto && <span className="al-testo al-testo--nota al-testo--tenue">{sotto}</span>}
    </div>
  )
}

/** What the aurora may do from here. */
function dettoDellAurora({ chance, needs_kp, kp, night }: NonNullable<CartaDelSole["aurora"]>) {
  if (chance === "possible")
    return t("dashboard.sun.aurora.possible", {
      giorno: giornoDelMese(night ?? ""),
      kp: numero(kp ?? 0),
      serve: numero(needs_kp ?? 0),
    })
  if (chance === "unlikely")
    return t("dashboard.sun.aurora.unlikely", { serve: numero(needs_kp ?? 0) })
  return t(chance === "never" ? "dashboard.sun.aurora.never" : "dashboard.sun.aurora.noNight")
}

/** One bar of the Kp: full by night, hatched by day, its sign over it from active on. */
function Barra({ s }: { s: CartaDelSole["slots"][number] }) {
  if (s.kp === null || s.kp_level === null) return <span />
  const { livello, segno } = KP[s.kp_level]
  const alta = (s.kp / KP_MASSIMO) * 100 + KP_PIEDE
  return (
    <span
      className="al-dash__kp-ora"
      data-notte={s.night ? "si" : "no"}
      data-livello={livello}
      title={t("dashboard.sun.kp.at", {
        ora: oraDelSito(s.starts_at),
        n: numero(s.kp),
        parola: t(`dashboard.sun.kp.${s.kp_level}`),
      })}
      style={{ "--kp-h": `${alta}%` } as CSSProperties}
    >
      {segno && (
        <b aria-hidden="true" className="al-dash__kp-segno al-tinta--testo">
          {segno}
        </b>
      )}
    </span>
  )
}

/** The Earth's magnetic field in the three days, and the aurora from here. */
function EffettiSullaNotte({ carta }: { carta: CartaDelSole }) {
  const ora = carta.kp_now
  return (
    <div className="al-dash__colonna-7 al-interno">
      <div className="al-pannello__testa">
        <b className="al-testo al-testo--testo al-testo--forte">{t("dashboard.sun.night")}</b>
        {ora && (
          <Pillola
            esito={KP[ora.kp_level].esito}
            dimensione="piccola"
            testo={t("dashboard.sun.kp.now", {
              n: numero(ora.kp),
              parola: t(`dashboard.sun.kp.${ora.kp_level}`),
            })}
          />
        )}
      </div>
      {carta.slots.length > 0 ? (
        <div className="al-colonna al-spazio-2">
          <div className="al-dash__kp" role="img" aria-label={t("dashboard.sun.kp.aria")}>
            {carta.slots.map((s) => (
              <Barra key={s.starts_at} s={s} />
            ))}
          </div>
          <div className="al-dash__kp-giorni al-tinta--tenue">
            {carta.days.map((g) => (
              <span key={g}>{giornoENumero(g, true)}</span>
            ))}
          </div>
          <span className="al-testo al-testo--nota al-testo--tenue">
            {t("dashboard.sun.kp.legend")}
          </span>
        </div>
      ) : (
        <span className="al-testo al-testo--testo al-testo--tenue">
          {t("dashboard.sun.kp.none")}
        </span>
      )}
      {carta.aurora && (
        <span className="al-testo al-testo--testo">{dettoDellAurora(carta.aurora)}</span>
      )}
    </div>
  )
}

/** The Sun's card once NOAA's data are here. */
function DatiDelSole({ carta }: { carta: CartaDelSole }) {
  const grande = numeroDelSole(carta)
  return (
    <>
      <div className="al-riga al-spazio-5">
        <div className="al-colonna al-spazio-1 al-flessibile">
          <span className="al-testo al-testo--testo al-testo--tenue">
            {t("dashboard.sun.today")}
          </span>
          <span className="al-testo al-testo--titolo al-testo--forte">
            {t(`dashboard.sun.activity.${carta.flare_activity ?? "unknown"}`)}
          </span>
          <span className="al-testo al-testo--testo al-testo--tenue">
            {quandoDelSole(carta.sky)}
          </span>
        </div>
        <div className="al-colonna al-colonna--a-destra al-spazio-3">
          <Link
            className="al-bottone al-bottone--tenue al-bottone--icona"
            to={`/planner?corpo=${encodeURIComponent(chiaveDelCorpo("sun"))}`}
            aria-label={t("dashboard.sun.open")}
            title={t("nav.planner")}
          >
            {"\u2197"}
          </Link>
          {grande && (
            <span className="al-riga al-riga--base al-spazio-2">
              <span className="al-testo al-testo--numero">{grande.n}</span>
              <span className="al-testo al-testo--nota al-testo--tenue">{grande.che}</span>
            </span>
          )}
        </div>
      </div>
      <div className="al-riga al-riga--estesa al-a-capo al-spazio-2">
        {pilloleDelSole(carta).map((p) => (
          <Pillola key={p} esito="neutra" dimensione="piccola" testo={p} />
        ))}
      </div>
      {carta.stale_since && (
        <Avviso
          tipo="riga"
          segno="!"
          titolo={t("dashboard.sun.stale", {
            ora: oraDelSito(carta.stale_since),
            giorno: giornoDelMese(giornoIso(carta.stale_since)),
          })}
        />
      )}
      <Regioni carta={carta} />
      <EffettiSullaNotte carta={carta} />
    </>
  )
}

/** Why the card is not there: AstroLog silent, no time zone, NOAA silent, or not yet arrived. */
function percheManca(
  errore: boolean,
  notte: string | null,
  dati: Attivita | undefined,
): { segno: "!" | "?"; testo: Chiave } | null {
  if (errore) return { segno: "!", testo: "dashboard.sun.failed" }
  if (notte === null) return { segno: "?", testo: "dashboard.sun.noZone" }
  if (!dati) return null
  const muto = dati.status !== null && dati.status !== "ok"
  return muto
    ? { segno: "!", testo: "dashboard.sun.unreachable" }
    : { segno: "?", testo: "dashboard.sun.arriving" }
}

/** The Sun's side of the card. `notte`: tonight's date, null when the site has no time zone. */
export function DashboardSole({ notte }: { notte: string | null }) {
  const { data, isError } = useAttivitaDelSole()
  const manca = percheManca(isError && !data, notte, data)
  return (
    <div className="al-dash__colonna-4" data-mostra="true">
      {data?.card ? (
        <DatiDelSole carta={data.card} />
      ) : (
        manca && <Avviso tipo="riga" segno={manca.segno} titolo={t(manca.testo)} />
      )}
    </div>
  )
}
