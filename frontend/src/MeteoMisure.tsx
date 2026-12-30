import { type KeyboardEvent, useState } from "react"

import {
  CardMeteo,
  type CellaMeteo,
  type ParoleDellAvviso,
  type StatoMeteo,
} from "./componenti/CardMeteo"
import { Carta } from "./componenti/Carta"
import { ESITO } from "./componenti/esito"
import { gesto } from "./componenti/gesto"
import { type Esito, Pillola } from "./componenti/Pillola"
import type { Formato } from "./componenti/Tema"
import { type Chiave, numero, oraDelSito, oreEMinuti, t, maiuscola } from "./i18n"
import type { Sguardo } from "./Meteo"
import { Campionamento } from "./MeteoCampionamento"
import { RaccontoDellaNotte } from "./MeteoEventi"
import {
  ALTRE,
  capiDellaFinestra,
  CARTE,
  cifre,
  type Codice,
  conUnita,
  disegnate,
  FORME,
  giornoDellaNotte,
  giudizioDi,
  type CartaDellaNotte,
  livelloDellOra,
  type Misura,
  type Notte,
  parola,
  picco,
  quandoDellaMisura,
  quota,
  sotto,
} from "./MeteoDati"
import { ComeVaTelefono, LeMisureTelefono } from "./MeteoMisureTelefono"
import type { WeatherOut as Meteo } from "./api/tipi"
import { nomeDellaMisura } from "./MeteoDati"
import { fattiDelGiorno, giornoDelSole } from "./MeteoGiorno"
import { dice, eGiorno, type Giorno, type Periodo } from "./MeteoPeriodo"

/** A card that cannot show its measure, and the words it says instead. */
export type Stato = { stato: StatoMeteo; parole?: ParoleDellAvviso }

/** Why a card has no number: no key, a refused key, the seeing not asked yet, under the clouds,
 *  or the service did not send it (board v82 `avc`). */
export function statoDellaCarta(
  m: Misura | undefined,
  code: Codice,
  n: Periodo,
  detto: Meteo,
): Stato {
  if (m && m.known_hours > 0) return { stato: "normale" }
  if (code === "seeing") {
    const jet = m?.estimated_from === "jet"
    const stima: ParoleDellAvviso = {
      titolo: t("meteo.seeing.jet.title"),
      pillola: t("meteo.seeing.jet.pill"),
    }
    if (!detto.seeing.key) {
      return jet
        ? { stato: "chiave", parole: { ...stima, testo: t("meteo.seeing.jet.text") } }
        : { stato: "chiave" }
    }
    if (detto.seeing.meteoblue === "refused") return { stato: "chiave non valida" }
    if (detto.seeing.meteoblue === null) return { stato: "in arrivo" }
    // credits run out with no seeing from before: the key is good, it is asked again later
    if (detto.seeing.meteoblue === "limited") {
      return {
        stato: "non disponibile",
        parole: {
          titolo: t("meteoblue.limited"),
          testo: "",
          pillola: t("meteo.seeing.later"),
        },
      }
    }
    if (jet) return { stato: "non disponibile", parole: { ...stima, testo: "" } }
  }
  const nuvole = n.measures.find((x) => x.code === "cloud")?.level === "nogo"
  if (nuvole && (code === "seeing" || code === "aerosol")) return { stato: "non si misura" }
  return { stato: "non disponibile", parole: { testo: dice(n, "meteo.card.missing.text") } }
}

// the cards a night or a day has: by day no condensation (board, `qOff`)
const carteDi = (n: Periodo): readonly Codice[] =>
  eGiorno(n) ? CARTE.filter((c) => c !== "condensation") : CARTE

// weather measures that can be switched onto the night chart
const PLOTTABILI: readonly Codice[] = [
  "condensation",
  "rain",
  "wind",
  "seeing",
  "jet",
  "aerosol",
  "visibility",
]

/** "Luna al 55% dalle 23:00 \u00b7 banda larga fino alle 23:00": the hours it is up, what is left. */
function quandoLaLuna(m: Misura): string {
  if (!m.known_since || !m.known_until || (m.level !== "nogo" && m.level !== "marginal")) return ""
  const valori = {
    pct: numero(m.value ?? 0),
    da: oraDelSito(m.known_since),
    a: oraDelSito(m.known_until),
  }
  if (m.known_all_night) return t("weather.weighs.moon.all", valori)
  const forma = m.known_to_end ? "rises" : m.known_from_start ? "sets" : "middle"
  return t(`weather.weighs.moon.${forma}.${m.level}`, valori)
}

// A row of "what weighs" beside the verdict: measure, pill word, sentence, plottable on the chart.
export type Fattore = {
  code: Codice
  n: string
  esito: Esito
  parola: string
  testo: string
  mette: boolean
}

/** What weighs beside the verdict, worst first as the backend sorts them (board v82 `pesa`). */
function fattori(n: Periodo, detto: Meteo): Fattore[] {
  const giudicati = n.measures.flatMap((m): Fattore[] => {
    if (m.code === "cloud" || m.level === null) return []
    if (m.code === "moon") {
      if (m.known_hours === 0) return []
      return [
        {
          code: m.code,
          n: nomeDellaMisura(m.code, n),
          esito: Math.min(1, ESITO[m.level]) as 0 | 1,
          parola: parola(m.code, m.level),
          testo: quandoLaLuna(m),
          mette: false,
        },
      ]
    }
    if (m.estimated_from === "jet") return []
    const come =
      m.code === "rain"
        ? "total"
        : m.code === "visibility" || m.code === "condensation"
          ? "lowest"
          : "mean"
    const valore =
      m.value === null || m.code === "gust"
        ? ""
        : ` \u00b7 ${dice(n, `meteo.value.${come}`, { v: conUnita(m.code, m.value) })}`
    return [
      {
        code: m.code,
        n: nomeDellaMisura(m.code, n),
        esito: ESITO[m.level],
        parola: parola(m.code, m.level),
        testo: `${quandoDellaMisura(m, n)}${valore}`,
        mette: PLOTTABILI.includes(m.code),
      },
    ]
  })
  // cards without their number come last, with the reason (board: rank -1)
  const mancano = carteDi(n)
    .filter((c) => c !== "cloud")
    .flatMap((c): Fattore[] => {
      const m = n.measures.find((x) => x.code === c)
      const s = statoDellaCarta(m, c, n, detto)
      if (s.stato === "normale") return []
      const k = s.stato.replaceAll(" ", "-")
      return [
        {
          code: c,
          n: nomeDellaMisura(c, n),
          esito: s.stato === "chiave non valida" ? 2 : "mancante",
          parola: s.parole?.pillola ?? t(`ui.weather.${k}.pill` as Chiave),
          testo: s.parole?.titolo ?? t(`ui.weather.${k}.title` as Chiave),
          mette: false,
        },
      ]
    })
  return [...giudicati, ...mancano]
}

/** The night's facts below the factors: its dark, and its Transparency outside a trend. */
function fattiDellaNotte(n: Notte): { k: string; v: string; s: string }[] {
  const buio = capiDellaFinestra(n)
  return [
    ...(buio && n.window
      ? [
          {
            k:
              n.window === "dark"
                ? maiuscola(t("ui.word.dark"))
                : t(`meteo.facts.window.${n.window}`),
            v: buio,
            s:
              n.window === "dark" ? oreEMinuti(n.dark_s) : t(`meteo.facts.window.${n.window}.note`),
          },
        ]
      : []),
    ...(!n.trend && n.transparency != null
      ? [
          {
            k: t("dashboard.legend.transparency"),
            v: t("unit.outOf100", { v: numero(Math.round(n.transparency)) }),
            s: t("meteo.facts.transparency.note"),
          },
        ]
      : []),
  ]
}

/** What the card beside the night shows: the factors, two in view, the facts, its words. */
export function datiDiComeVa(n: Periodo, detto: Meteo, prima: boolean) {
  if (eGiorno(n)) return comeVaDiGiorno(n, detto)
  const righe = n.trend ? fattoriDellaTendenza(n) : fattori(n, detto)
  // with the story the facts step aside (board :428); the trend keeps the dark only
  const racconto = !n.trend && n.events.length > 0
  return {
    vista: righe.slice(0, 2),
    resto: righe.slice(2),
    fatti: racconto ? [] : fattiDellaNotte(n),
    racconto,
    giorno: giornoDellaNotte(n, prima),
    ...paroleDiComeVa(n.trend, righe.length, n.window === "sun_down"),
  }
}

// a day for the Sun: its factors, no story and no Moon, and always its facts
function comeVaDiGiorno(g: Giorno, detto: Meteo) {
  const righe = g.trend ? [] : fattori(g, detto)
  return {
    vista: righe.slice(0, 2),
    resto: righe.slice(2),
    fatti: fattiDelGiorno(g),
    racconto: false,
    giorno: giornoDelSole(g),
    ...paroleDiComeVa(g.trend, righe.length, false),
  }
}

/** A trend night weighs only the Moon, when it has a level. */
function fattoriDellaTendenza(n: Notte): Fattore[] {
  const luna = n.measures.find((m) => m.code === "moon")
  if (!luna?.level) return []
  return [
    {
      code: "moon",
      n: nomeDellaMisura("moon"),
      esito: Math.min(1, ESITO[luna.level]) as 0 | 1,
      parola: parola("moon", luna.level),
      testo: quandoLaLuna(luna),
      mette: false,
    },
  ]
}

/** The card's label over the factors, and its words when none weighs (board :368, :422). */
function paroleDiComeVa(tendenza: boolean, quanti: number, senzaBuio: boolean) {
  if (tendenza) return { etichetta: "", vuoto: t("meteo.weighs.trend") }
  return {
    etichetta: t(quanti === 1 ? "meteo.weighs.lab.one" : "meteo.weighs.lab", {
      n: numero(quanti),
    }),
    vuoto: quanti > 0 ? "" : t(senzaBuio ? "meteo.weighs.noDark" : "weather.weighs.none"),
  }
}

/** "Altri 3 fattori", "Altro fattore". */
export const altriFattori = (resto: number): string =>
  t(resto === 1 ? "weather.weighs.more.one" : "weather.weighs.more", { n: numero(resto) })

/** The card beside the night (board v139 `Come va`): the other factors, two in view, the facts.
 *  The phone keeps its v76 card (`ComeVaTelefono`) until step 48. */
export function ComeVa(props: CartaDellaNotte) {
  const [altri, setAltri] = useState(false)
  if (props.formato === "telefono") return <ComeVaTelefono {...props} />
  const { detto, notte: n, prima, formato, sguardo: g } = props
  const d = datiDiComeVa(n, detto, prima)
  const dentro = (f: Fattore) => (
    <span className="al-riga al-tra al-spazio-3">
      <b className="al-testo al-testo--forte">{f.n}</b>
      <Pillola esito={f.esito} testo={f.parola} dimensione="piccola" />
    </span>
  )
  const sotto = (f: Fattore) => (
    <span className="al-testo al-testo--piccolo al-testo--tenue">{f.testo}</span>
  )
  // [T] Meteo.dc.html 51-61
  return (
    <Carta etichetta={t("meteo.weighs.card")} colonne={4} ritardo={120} padding="s-7 s-6" gap="s-5">
      <div className="al-riga al-riga--base al-tra al-spazio-3">
        <span className="al-testo al-testo--titolo al-testo--forte">{t("meteo.weighs.title")}</span>
        <span className="al-testo al-testo--piccolo al-testo--tenue">{d.giorno}</span>
      </div>
      <div className="al-colonna">
        {d.etichetta && (
          <span className="al-meteo__blocco-5 al-testo al-testo--nota al-testo--tenue">
            {d.etichetta}
          </span>
        )}
        {d.vista.map((f) => (
          <a
            key={f.code}
            className="al-meteo__colonna-7 al-separato al-separato--riga al-meteo__blocco-2"
            href="#"
            role={f.mette ? "button" : undefined}
            tabIndex={f.mette ? undefined : -1}
            data-grafico={f.mette ? "true" : "false"}
            title={f.mette ? t("meteo.card.plot") : undefined}
            onClick={gesto(() => {
              if (f.mette && !g.accese.includes(f.code)) g.accendi(f.code)
            })}
          >
            {dentro(f)}
            {sotto(f)}
          </a>
        ))}
        {d.vuoto && (
          <span className="al-meteo__blocco-6 al-separato al-separato--riga al-testo al-testo--piccolo al-testo--tenue">
            {d.vuoto}
          </span>
        )}
      </div>
      {altri && d.resto.length > 0 && (
        <div className="al-colonna">
          {d.resto.map((f) => (
            <span key={f.code} className="al-meteo__colonna-8 al-separato al-separato--riga">
              {dentro(f)}
              {sotto(f)}
            </span>
          ))}
        </div>
      )}
      {d.resto.length > 0 && (
        <a
          href="#"
          role="button"
          aria-expanded={altri}
          onClick={gesto(() => setAltri(!altri))}
          className="al-bottone al-bottone--tenue al-bottone--blocco al-bottone--a-sinistra al-meteo__blocco-7"
        >
          {altriFattori(d.resto.length)}
          <span className="al-testo al-testo--nota" aria-hidden="true">
            {altri ? "\u25b4" : "\u25be"}
          </span>
        </a>
      )}
      {d.racconto && !eGiorno(n) && <RaccontoDellaNotte notte={n} formato={formato} sguardo={g} />}
      <div className="al-meteo__griglia-3">
        {d.fatti.map((f) => (
          <span key={f.k} className="al-meteo__colonna-10 al-interno">
            <span className="al-testo al-testo--nota al-testo--tenue">{f.k}</span>
            <b className="al-testo al-testo--grande al-testo--forte al-testo--di-fila">{f.v}</b>
            <span className="al-testo al-testo--nota al-testo--tenue">{f.s}</span>
          </span>
        ))}
      </div>
    </Carta>
  )
}

// One Weather page measure card, worded for the night or the pointed hour: value, bars, verdict.
export type Carta9 = {
  code: Codice
  nome: string
  stato: Stato
  valore: string
  unita: string
  celle: CellaMeteo[]
  nota: string
  picco: string
  esito: Esito
  giudizio: string
  /** The word alone, for the phone's small tile. */
  breve: string
  sulGrafico: boolean
  mette: boolean
  fissa: boolean
  aggiornamento: string
}

/** A card's numbers at the night, or at the hour the thread or its own bars point to. */
function cartaDi(code: Codice, n: Periodo, detto: Meteo, g: Sguardo): Carta9 | null {
  const m = n.measures.find((x) => x.code === code)
  const forma = FORME[code]
  if (!forma || (!m && code !== "seeing")) return null
  const stato = statoDellaCarta(m, code, n, detto)
  const ore = disegnate(n)
  const fissata = g.fisse[code]
  const hC = fissata ?? g.ora
  const qui = hC == null ? undefined : ore[hC]
  const v = qui ? qui[forma.campo] : null
  const lv = qui ? livelloDellOra(qui, code) : null
  const sel = g.accese.includes(code)
  const scala = detto.scales.find((s) => s.code === code)
  const notte = m ? giudizioDi(m, scala) : { esito: "mancante" as Esito, parola: "" }
  const celle = ore.map((o, i): CellaMeteo => {
    const x = o[forma.campo]
    const l = livelloDellOra(o, code)
    return {
      h: x === null ? 100 : 25 + Math.max(0, Math.min(1, quota(m, x))) * 75,
      manca: x === null,
      esito: x === null || !o.judged || !l ? null : ESITO[l],
      op: hC == null || hC === i ? 1 : 0.35,
      title: `${oraDelSito(o.at)} \u00b7 ${x === null ? maiuscola(t("state.unavailable.word")) : conUnita(code, x)}${l ? ` \u00b7 ${parola(code, l)}` : ""}`,
      on: () => g.scegliOra(i),
      click: () => g.fissa(code, i),
    }
  })
  const aOra = qui !== undefined && v !== null
  const meteoblue = detto.seeing.meteoblue
  return {
    code,
    nome: nomeDellaMisura(code, n),
    stato,
    valore: aOra ? cifre(code, v) : m?.value == null ? "?" : cifre(code, m.value),
    unita: forma.unita ? t(forma.unita) : "",
    celle,
    nota: aOra
      ? `${t("unit.at", { ora: oraDelSito(qui.at) })}${fissata != null ? ` \u00b7 ${t("meteo.card.only")}` : ""}`
      : m
        ? sotto(m, n)
        : "",
    picco: aOra || !m ? "" : picco(m, n),
    esito: aOra ? (lv ? ESITO[lv] : "neutra") : notte.esito,
    breve: aOra && lv ? parola(code, lv) : notte.parola,
    giudizio: aOra
      ? t("meteo.card.wordAt", {
          parola: lv ? parola(code, lv) : notte.parola,
          ora: oraDelSito(qui.at),
        })
      : m && m.level
        ? `${notte.parola} ${quandoDellaMisura(m, n)}`
        : notte.parola,
    sulGrafico: sel,
    mette: PLOTTABILI.includes(code) && stato.stato === "normale",
    fissa: fissata != null,
    aggiornamento:
      code === "seeing" &&
      detto.seeing.source !== null &&
      (meteoblue === "unreachable" || meteoblue === "bad_answer" || meteoblue === "limited")
        ? meteoblue === "limited"
          ? t("meteoblue.limited")
          : t(`weather.seeing.why.${meteoblue}`)
        : "",
  }
}

/** The measures' cards and the other measures, worded for the night or the thread's hour. */
export function datiDelleMisure(n: Periodo, detto: Meteo, g: Sguardo) {
  const ore = disegnate(n)
  const qui = g.ora == null ? undefined : ore[g.ora]
  const tasto = (code: Codice) => (ev: KeyboardEvent<HTMLDivElement>) => {
    let h = g.fisse[code] ?? g.ora ?? 0
    if (ev.key === "ArrowRight") h += 1
    else if (ev.key === "ArrowLeft") h -= 1
    else if (ev.key === "Escape") {
      g.fissa(code, null)
      return
    } else return
    ev.preventDefault()
    g.fissa(code, Math.max(0, Math.min(ore.length - 1, h)))
  }
  return {
    carte: carteDi(n).flatMap((c) => {
      const k = cartaDi(c, n, detto, g)
      return k ? [k] : []
    }),
    qui,
    tasto,
    altre: ALTRE.flatMap((c) => {
      const m = n.measures.find((x) => x.code === c)
      return m
        ? [
            {
              code: c,
              k: nomeDellaMisura(c, n),
              v: m.value === null ? "?" : numero(m.value),
              u: FORME[c]?.unita ? t(FORME[c].unita) : "",
              n: sotto(m, n),
            },
          ]
        : []
    }),
    // the sampling's subtitle says the seeing card's number
    visto: n.measures.find((m) => m.code === "seeing")?.value,
  }
}

/** The measures of the night, always in their place, then the other measures (board v139). The
 *  phone keeps its v76 card (`LeMisureTelefono`) until step 48. */
export function LeMisure(props: {
  detto: Meteo
  notte: Periodo
  formato: Formato
  sguardo: Sguardo
  aggiorna: () => void
}) {
  if (props.formato === "telefono") return <LeMisureTelefono {...props} />
  const { detto, notte: n, sguardo: g, aggiorna } = props
  const d = datiDelleMisure(n, detto, g)
  const etichetta = (k: Carta9) =>
    k.code === "cloud" || k.code === "cloud_low"
      ? t("meteo.card.tag.pct")
      : k.sulGrafico
        ? t("meteo.card.tag")
        : undefined
  // [T] Meteo.dc.html 63-76
  return (
    <>
      <Carta
        etichetta={t("ui.word.theMeasures")}
        colonne={12}
        ritardo={180}
        padding="s-6 s-7 s-7"
        gap="s-5"
      >
        <div className="al-riga al-riga--base al-tra al-spazio-5">
          <span className="al-testo al-testo--titolo al-testo--forte">
            {dice(n, "meteo.cards.title")}
          </span>
          <span className="al-testo al-testo--piccolo al-testo--tenue">
            {d.qui
              ? dice(n, "meteo.cards.at", { ora: oraDelSito(d.qui.at) })
              : dice(n, "meteo.cards.sub")}
          </span>
        </div>
        <div className="al-meteo__griglia-4">
          {d.carte.map((k) => (
            <CardMeteo
              key={k.code}
              stato={k.stato.stato}
              dette={k.stato.parole}
              nome={k.nome}
              valore={k.valore}
              unita={k.unita}
              celle={k.celle}
              nota={k.nota}
              picco={k.picco}
              esito={k.esito}
              giudizio={k.giudizio}
              anello={k.sulGrafico ? "var(--barretta)" : undefined}
              etichetta={etichetta(k)}
              aggiornamento={k.aggiornamento}
              onAggiorna={aggiorna}
              {...(k.mette ? { onClick: () => g.accendi(k.code) } : {})}
              {...(k.fissa ? { onTorna: () => g.fissa(k.code, null) } : {})}
              onTasto={d.tasto(k.code)}
              onLeave={() => g.scegliOra(null)}
            />
          ))}
        </div>
      </Carta>
      <Carta
        etichetta={t("ui.word.otherMeasures")}
        colonne={12}
        ritardo={240}
        padding="s-6 s-7"
        gap="s-4"
        griglia="var(--z-220) repeat(3,minmax(0,1fr))"
        allinea="center"
      >
        <span className="al-meteo__colonna-11">
          <span className="al-testo al-testo--titolo al-testo--forte">
            {t("ui.word.otherMeasures")}
          </span>
        </span>
        {d.altre.map((e) => (
          <span key={e.code} className="al-meteo__colonna-12 al-interno">
            <span className="al-testo al-testo--testo al-testo--tenue">{e.k}</span>
            <span className="al-riga al-riga--base al-spazio-2">
              <span className="al-testo al-testo--titolo-grande">{e.v}</span>
              <span className="al-testo al-testo--testo al-testo--tenue">{e.u}</span>
            </span>
            <span className="al-testo al-testo--nota al-testo--tenue">{e.n}</span>
          </span>
        ))}
      </Carta>
      {d.visto != null && !eGiorno(n) && <Campionamento notte={n} seeing={d.visto} />}
    </>
  )
}
