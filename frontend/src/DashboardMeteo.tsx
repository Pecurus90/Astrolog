import type { CSSProperties } from "react"
import { Link } from "react-router"

import { Avviso, type SegnoAvviso } from "./componenti/Avviso"
import { CardMeteo, type CellaMeteo, type StatoMeteo } from "./componenti/CardMeteo"
import { Carta } from "./componenti/Carta"
import { puntoDellaLinea } from "./componenti/disegno"
import { ESITO } from "./componenti/esito"
import {
  AreaDelGrafico,
  FondoDelGrafico,
  LineaDelGrafico,
  SvgDelGrafico,
} from "./componenti/Grafico"
import { Pillola } from "./componenti/Pillola"
import { Ripresa } from "./componenti/Ripresa"
import { Tema } from "./componenti/Tema"
import {
  type Codice,
  cifre,
  FORME,
  giudizioDi as giudizioDellaMisura,
  nomeDellaMisura,
  picco,
  quota,
  sotto,
} from "./MeteoDati"
import {
  type NotteMeteo,
  cieloDellaNotte,
  esitoDellaNotte,
  oreDellaNotte,
  ripresaDellaNotte,
} from "./DashboardDati"
import type { WeatherOut as Meteo } from "./api/tipi"
import { LIVELLO } from "./CieloFasce"
import { useCalendario } from "./DashboardLuna"
import { quotaSulloZenit } from "./disegnoDellaLuna"
import {
  fa,
  giornoBreve,
  giornoENumero,
  maiuscola,
  numero,
  oraDelSito,
  orario,
  oreEMinuti,
  t,
} from "./i18n"
import { useAggiorna } from "./api/previsione"
import { ORA_MS } from "./tempo"

// One weather measure of a forecast night (cloud, seeing, wind, ...) as the backend judged it.
type Misura = NotteMeteo["measures"][number]

/** The six cards of the night, always in their place (board v79, `defs`). */
export const SEI: readonly Codice[] = ["cloud", "seeing", "jet", "wind", "condensation", "aerosol"]

/** What the weather card says when there is no forecast to show, and why. */
export type Mancanza = {
  segno: SegnoAvviso
  titolo: string
  testo: string
  riprova: boolean
} | null

// Why there is no forecast to show (no time zone, first fetch, service down), or null if there is.
export function mancanzaDelMeteo(m: Meteo): Mancanza {
  if (m.missing === "no_timezone")
    return {
      segno: "?",
      titolo: t("dashboard.weather.noZone.title"),
      testo: t("dashboard.weather.noZone.text"),
      riprova: false,
    }
  if (m.fetched_at === null && (m.last_request === null || m.last_request.status === "ok")) {
    return {
      segno: "?",
      titolo: t("dashboard.weather.first.title"),
      testo: t("dashboard.weather.first.text"),
      riprova: false,
    }
  }
  if (m.nights.length === 0 || m.fetched_at === null) {
    const da = m.last_request?.at
    return {
      segno: "!",
      titolo: t("dashboard.weather.down.title"),
      testo: da
        ? t("dashboard.weather.down.since", {
            ora: orario(da),
            minuti: numero(Math.round(m.retry_s / 60)),
          })
        : t("dashboard.weather.down.never", { minuti: numero(Math.round(m.retry_s / 60)) }),
      riprova: true,
    }
  }
  return null
}

/** "Previsione del 30 settembre, 18:05 (2 ore fa)" and the other heads of the card. */
export function sottotitolo(m: Meteo, manca: Mancanza): string {
  if (m.missing === "no_timezone") return t("dashboard.weather.sub.noZone")
  if (m.fetched_at === null) return t("dashboard.weather.sub.none")
  const quando = {
    giorno: giornoBreve(m.fetched_at),
    ora: orario(m.fetched_at),
    fa: fa(m.fetched_at),
  }
  return t(manca ? "dashboard.weather.sub.last" : "dashboard.weather.sub", quando)
}

// One of the Dashboard's six weather cards, worded: value, unit, hour bars, note, verdict.
export type Carta6 = {
  codice: Codice
  stato: StatoMeteo
  valore: string
  unita: string
  celle: CellaMeteo[]
  nota: string
  esito: 0 | 1 | 2 | "mancante" | "neutra"
  giudizio: string
}

/** A card's numbers from the measure the backend wrote; the bars are the shown hours. */
export function cartaDi(codice: Codice, n: NotteMeteo, meteo: Meteo): Carta6 {
  const m = n.measures.find((x) => x.code === codice)
  const forma = FORME[codice]
  const ore = n.hours.filter((o) => o.shown)
  const spente = ore.map(() => ({ h: 100, esito: null }))
  const vuota = {
    codice,
    valore: "",
    unita: "",
    celle: spente,
    nota: "",
    esito: "mancante" as const,
    giudizio: "",
  }
  const jet = m?.estimated_from === "jet"
  const senzaChiave = !meteo.seeing.key || meteo.seeing.meteoblue === "refused"
  if (codice === "seeing" && (!m || m.known_hours === 0) && (senzaChiave || jet)) {
    // no number: the backend's estimate from a strong jet, and why no key when that's the cause
    const perche = senzaChiave
      ? t(meteo.seeing.key ? "dashboard.seeing.refused" : "dashboard.seeing.noKey")
      : ""
    const stima = t("dashboard.seeing.fromJet")
    return {
      ...vuota,
      stato: "normale",
      valore: jet ? t("dashboard.seeing.poor") : "?",
      nota: jet ? (perche ? `${stima} \u00b7 ${perche}` : stima) : perche,
      giudizio: jet ? t("dashboard.seeing.estimate") : maiuscola(t("state.unavailable.word")),
    }
  }
  if (!m || !forma || m.known_hours === 0) {
    const nuvole = n.measures.find((x) => x.code === "cloud")?.level === "nogo"
    return {
      ...vuota,
      stato:
        nuvole && (codice === "seeing" || codice === "aerosol")
          ? "non si misura"
          : "non disponibile",
    }
  }
  const celle = ore.map((o) => {
    const v = o[forma.campo]
    const livello = codice in o.levels ? o.levels[codice as keyof typeof o.levels] : null
    return {
      h: v === null ? 25 : 25 + Math.max(0, Math.min(1, quota(m, v))) * 75,
      esito: o.sky !== "dark" || !livello ? null : ESITO[livello],
    }
  })
  const scala = meteo.scales.find((s) => s.code === codice)
  return {
    codice,
    stato: "normale",
    valore: m.value === null ? "?" : cifre(codice, m.value),
    unita: forma.unita ? t(forma.unita) : "",
    celle,
    nota: [sotto(m, n), picco(m, n)].filter(Boolean).join(" \u00b7 "),
    ...giudizioDi(m, scala),
  }
}

/** The pill, as the Weather words it; the Dashboard's missing word starts upper case. */
function giudizioDi(
  m: Misura,
  scala: Meteo["scales"][number] | undefined,
): Pick<Carta6, "esito" | "giudizio"> {
  const g = giudizioDellaMisura(m, scala)
  return {
    esito: g.esito,
    giudizio: g.esito === "mancante" ? maiuscola(t("state.unavailable.word")) : g.parola,
  }
}

// What both forms of the weather card read: the missing forecast and its notice, tonight, names.
export function useMeteoDellaNotte(meteo: Meteo) {
  const riprova = useAggiorna()
  const manca = mancanzaDelMeteo(meteo)
  return {
    manca,
    avviso: manca && {
      segno: manca.segno,
      titolo: manca.titolo,
      testo: manca.testo,
      ...(manca.riprova
        ? { azione: t("dashboard.weather.down.how"), onAzione: () => riprova.mutate() }
        : {}),
    },
    notte: manca ? undefined : meteo.nights[0],
    titolo: t("dashboard.weather.title"),
    nome: nomeDellaMisura,
  }
}

// Tonight's weather card of the Dashboard (board v139, 76-83): the six measure cards, or why the
// forecast is missing with the six names waiting.
export function MeteoDellaNotte({ meteo }: { meteo: Meteo }) {
  const { manca, avviso, notte, titolo, nome } = useMeteoDellaNotte(meteo)
  return (
    <Carta colonne={12} ritardo={120} padding="s-6 s-7 s-7" etichetta={titolo}>
      <div className="al-pannello__testa">
        <div className="al-riga al-riga--base al-spazio-4">
          <span className="al-testo al-testo--titolo al-testo--forte">{titolo}</span>
          <span className="al-testo al-testo--piccolo al-testo--tenue">
            {sottotitolo(meteo, manca)}
          </span>
        </div>
        <span className="al-riga al-riga--estesa al-spazio-3">
          <Link
            className="al-bottone al-bottone--tenue al-bottone--icona"
            to="/meteo"
            aria-label={t("dashboard.weather.open")}
            title={t("nav.weather")}
          >
            {"\u2197"}
          </Link>
        </span>
      </div>
      {notte ? (
        <div className="al-dash__griglia-6">
          {SEI.map((codice) => {
            const c = cartaDi(codice, notte, meteo)
            return (
              <CardMeteo
                key={c.codice}
                stato={c.stato}
                nome={nome(c.codice)}
                valore={c.valore}
                unita={c.unita}
                celle={c.celle}
                nota={c.nota}
                esito={c.esito}
                giudizio={c.giudizio}
                link="/meteo"
              />
            )
          })}
        </div>
      ) : (
        <>
          {avviso && <Avviso tipo="blocco" {...avviso} />}
          <div className="al-dash__griglia-6">
            {SEI.map((c) => (
              <CardMeteo key={c} stato="mancante" nome={nome(c)} />
            ))}
          </div>
        </>
      )}
    </Carta>
  )
}

/** A label under the small chart: its words, its place in percent, its anchor. */
type Voce = { l: string; p: number; al: "l" | "c" | "r" }

/**
 * A next night's small chart (board v139 \`curve\`, 384-393): the Transparency in the dark and the
 * Moon's rise or set over the sky's bands, the dark's edges, the Moon dashed, the hours under it.
 */
export function Curva({ notte: n }: { notte: NotteMeteo }) {
  const ore = n.hours.filter((o) => o.shown)
  const passo = 1000 / (ore.length || 1)
  const y = (v: number) => 46 - (v / 100) * 42
  const noti = ore.flatMap((o, i) =>
    o.transparency == null ? [] : [{ x: (i + 0.5) * passo, v: o.transparency }],
  )
  const linea = noti.map((p, i) => puntoDellaLinea(i > 0, p.x, y(p.v))).join(" ")
  // the Moon on the same scale as the board: 90 degrees at the top, below the horizon on the floor
  const t0 = Date.parse(ore[0]?.at ?? "")
  const luna = (n.moon_track ?? [])
    .map((p, i) => {
      const x = ((Date.parse(p.at) - t0) / ORA_MS + 0.5) * passo
      return puntoDellaLinea(i > 0, x, y(quotaSulloZenit(p.altitude_deg)))
    })
    .join(" ")
  // the dark's edges to the minute, as the board's lines and hours (20:48, 05:48)
  const quota100 = (iso: string) => ((Date.parse(iso) - t0) / (ore.length * ORA_MS)) * 100
  const scuri = (n.sky_bands ?? []).filter((b) => b.kind === "dark")
  const buio = scuri[0]?.starts_at
  const fine = scuri[scuri.length - 1]?.ends_at
  const mezzanotte = ore.findIndex((o) => oraDelSito(o.at) === "00:00")
  // an edge of the dark on the scale's ends is already said by the first or last hour
  const bordo = (iso: string | undefined): Voce[] =>
    iso && quota100(iso) > 0 && quota100(iso) < 100
      ? [{ l: oraDelSito(iso), p: quota100(iso), al: "c" }]
      : []
  const etichette: Voce[] = [
    { l: oraDelSito(ore[0]?.at ?? "").slice(0, 2), p: 0, al: "l" },
    ...bordo(buio),
    ...(mezzanotte > 0 ? [{ l: "00", p: (mezzanotte / ore.length) * 100, al: "c" as const }] : []),
    ...bordo(fine),
    { l: oraDelSito(ore[ore.length - 1]?.at ?? "").slice(0, 2), p: 100, al: "r" },
  ]
  return (
    <Tema foglio="nuovo">
      <div className="al-colonna al-spazio-2">
        <div className="al-dash__mini-testa al-tinta--tenue">
          <span>
            {n.transparency != null && (
              <>
                {t("dashboard.next.transparency")}{" "}
                <b className="al-peso-600 al-tinta--testo">
                  {t("unit.outOf100", { v: numero(Math.round(n.transparency)) })}
                </b>
              </>
            )}
          </span>
          {n.moon_event != null && (
            <span className="al-dash__mini-voce">
              <i
                className="al-legenda__linea"
                data-tratto="dashed"
                style={{ "--legenda-colore": "var(--luna-linea)" } as CSSProperties}
              />
              <span className="al-testo--di-fila">
                {t(`dashboard.next.moon.${n.moon_event}`, {
                  ora: oraDelSito(n.moon_event_at ?? ""),
                })}
              </span>
            </span>
          )}
        </div>
        {/* the board's head is one line: the moonless dark (#141) has its own line under it */}
        {n.moonless_dark_s != null && (
          <div className="al-dash__mini-testa al-tinta--tenue">
            <span>{t("dashboard.next.moonless", { n: oreEMinuti(n.moonless_dark_s) })}</span>
          </div>
        )}
        {ore.length > 0 && (
          <>
            <div className="al-dash__mini-disegno">
              <SvgDelGrafico h={48}>
                <FondoDelGrafico
                  h={48}
                  griglia={false}
                  bande={ore.map((o, i) => ({
                    x0: i * passo,
                    x1: (i + 1) * passo,
                    livello: LIVELLO[o.sky],
                  }))}
                  crepuscoli={
                    buio && fine && quota100(fine) > quota100(buio)
                      ? [quota100(buio) * 10, quota100(fine) * 10]
                      : []
                  }
                />
                {noti.length > 1 && (
                  <AreaDelGrafico
                    id={`dash-mq-${n.night}`}
                    d={`M${noti[0]?.x ?? 0} 46 ${linea.replace(/^M/, "L")} L${noti[noti.length - 1]?.x ?? 0} 46 Z`}
                    c="var(--barretta)"
                  />
                )}
                {luna.includes("L") && (
                  <LineaDelGrafico d={luna} c="var(--luna-linea)" principale={false} tratteggio />
                )}
                {noti.length > 1 && <LineaDelGrafico d={linea} c="var(--barretta)" />}
              </SvgDelGrafico>
            </div>
            <div className="al-dash__scala al-tinta--tenue">
              {etichette.map((e) => (
                <span
                  key={`${e.l}${e.p}`}
                  className="al-dash__scala-voce"
                  data-al={e.al}
                  style={{ "--scala-x": `${e.p}%` } as CSSProperties}
                >
                  {e.l}
                </span>
              ))}
            </div>
          </>
        )}
      </div>
    </Tema>
  )
}

/** The next nights to show: with a forecast its three, without one the dark the Moon round wrote. */
export function useProssimeNotti(meteo: Meteo) {
  const calendario = useCalendario().data
  const manca = mancanzaDelMeteo(meteo)
  const notti = manca ? [] : meteo.nights.slice(1, 4)
  // without a forecast the nights stay with the dark the Moon round wrote (board 526)
  const oggi = calendario?.today
  const buie = manca && oggi ? calendario.nights.filter((g) => g.date > oggi).slice(0, 3) : []
  return { notti, buie }
}

// Next three nights card of the Dashboard (board v139, 109-119): each night's verdict, hours, sky
// and small chart; without a forecast only their dark hours.
export function ProssimeNotti({ meteo, colonne }: { meteo: Meteo; colonne: number }) {
  const { notti, buie } = useProssimeNotti(meteo)
  if (!notti.length && !buie.length) return null
  const titolo = t("dashboard.next.title")
  return (
    <Carta colonne={colonne} ritardo={300} padding="s-6" gap="s-4" etichetta={titolo}>
      <div className="al-pannello__testa">
        <span className="al-testo al-testo--titolo al-testo--forte">{titolo}</span>
      </div>
      {notti.length
        ? notti.map((n) => {
            const rip = ripresaDellaNotte(n)
            const es = esitoDellaNotte(n)
            return (
              <div key={n.night} className="al-dash__griglia-11 al-interno">
                <b className="al-testo al-testo--medio al-testo--forte">
                  {maiuscola(giornoENumero(n.night))}
                </b>
                <span className="al-riga al-a-capo al-in-fondo al-spazio-3">
                  {rip && <Ripresa tipo={rip.tipo} testo={rip.testo} forma="segno" />}
                  <Pillola esito={es.esito} testo={es.testo} fondo="carta" dimensione="media" />
                </span>
                <span className="al-dash__blocco-8 al-testo al-testo--titolo al-testo--leggero">
                  {oreDellaNotte(n)}
                </span>
                <span className="al-dash__blocco-9 al-testo al-testo--piccolo al-testo--tenue">
                  {cieloDellaNotte(n)}
                </span>
                <span className="al-dash__blocco-10">
                  <Curva notte={n} />
                </span>
              </div>
            )
          })
        : buie.map((g) => (
            <div key={g.date} className="al-dash__griglia-11 al-interno">
              <b className="al-testo al-testo--medio al-testo--forte">
                {maiuscola(giornoENumero(g.date))}
              </b>
              <span className="al-riga al-a-capo al-in-fondo al-spazio-3">
                <Pillola
                  esito="mancante"
                  testo={t("state.noWeather")}
                  fondo="carta"
                  dimensione="media"
                />
              </span>
              <span className="al-dash__blocco-8 al-testo al-testo--titolo al-testo--leggero">
                {t("dashboard.next.dark", { ore: oreEMinuti(g.dark_s) })}
              </span>
              <span className="al-dash__blocco-9 al-testo al-testo--piccolo al-testo--tenue">
                {t("dashboard.next.needsForecast")}
              </span>
            </div>
          ))}
    </Carta>
  )
}
