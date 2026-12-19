import { queryOptions, useQuery } from "@tanstack/react-query"
import { Link } from "react-router"

import { api } from "./api/client"
import { PREVISIONE } from "./api/previsione"
import { Avviso } from "./componenti/Avviso"
import { Tema } from "./componenti/Tema"
import { ESITO, type Livello, PAROLA, SEGNO } from "./componenti/esito"
import type { components } from "./api/schema"
import type { TonightOut as Notte } from "./api/tipi"
import {
  type Chiave,
  POSA_MINIMA_S,
  giornoEMese,
  numero,
  oraDelSito,
  oreEMinuti,
  t,
  unite,
} from "./i18n"

/**
 * Stanotte (Telaio v76, pastiglia v70): la pastiglia dice il sito e apre il pannello col sito, la
 * Luna e il meteo della notte. I numeri arrivano fatti da `GET /api/v1/tonight`
 * (`docs/domini/effemeridi.md`): la scala della Luna (`moon_in_dark.level`), i tratti senza Luna,
 * le ore di posa.
 *
 * - **Qui non si calcola niente**: si sceglie la frase, mai un numero.
 * - **Ogni vuoto e' una frase, mai un trattino.**
 */

// reads tonight's sky from the API: Moon, dark stretches, forecast, exposure hours
export function useStanotte() {
  return useQuery(STANOTTE)
}

// the App asks it beside the settings, before the shell mounts
export const STANOTTE = queryOptions({
  queryKey: ["tonight"],
  queryFn: async () => {
    const { data, error } = await api.GET("/api/v1/tonight")
    if (error) throw new Error(t("tonight.failed"))
    return data
  },
  // Questa rotta campiona una notte di cielo e costa cento volte una lettura: la Luna cambia una
  // volta al giorno e il meteo ogni tre ore, e chi li cambia a mano la butta via. Finche' la prima
  // previsione non arriva la si richiede piu' spesso.
  staleTime: 60 * 60 * 1000,
  refetchInterval: (q) => rileggiOgni(q.state.data),
})

/** Cio' che la pastiglia dice: il sito (la freccia la disegna il telaio), o "Aggiungi sito"; vuoto
 *  finche' non si sa. */
export type PastigliaDetta = {
  sito: string | null
  etichetta: string
  aria: string
  senzaSito: boolean
}

/** La pastiglia dalla risposta di stanotte: senza sito porta ad aggiungerlo, finche' non si sa
 *  (o se non si legge) apre il pannello che lo dice. */
export function usePastiglia(): PastigliaDetta {
  const stanotte = useStanotte()
  // enabled false: reads the forecast already in the cache, never asks for it
  const casa = useQuery({ ...PREVISIONE, enabled: false }).data?.site ?? null
  const sito = stanotte.data?.site?.name ?? (stanotte.isError ? casa : null)
  if (sito)
    return {
      sito,
      etichetta: sito,
      aria: t("frame.tonight.aria", { sito }),
      senzaSito: false,
    }
  if (stanotte.data)
    return {
      sito: null,
      etichetta: t("action.addSite"),
      aria: t("frame.tonight.nosite"),
      senzaSito: true,
    }
  return { sito: null, etichetta: "", aria: t("frame.tonight"), senzaSito: false }
}

/** I tre segni del verdetto, come le pillole degli esiti (`Pillola`): il colore non e' mai solo. */
const VERDETTI: Record<Livello, { segno: string; esito: Chiave }> = {
  go: { segno: SEGNO[ESITO.go], esito: PAROLA[ESITO.go] },
  marginal: { segno: SEGNO[ESITO.marginal], esito: PAROLA[ESITO.marginal] },
  nogo: { segno: SEGNO[ESITO.nogo], esito: PAROLA[ESITO.nogo] },
}

/** Quando la Luna sta nel buio, nelle parole della risposta di Marco (10/11): dopo, fino, dalle-alle,
 *  tutta la notte. */
function quandoNelBuio(nelBuio: components["schemas"]["MoonInDarkOut"]): string {
  if (nelBuio.from_start && nelBuio.to_end) return t("frame.moon.all")
  if (nelBuio.to_end) return t("frame.moon.after", { da: oraDelSito(nelBuio.since) })
  if (nelBuio.from_start) return t("unit.until", { a: oraDelSito(nelBuio.until) })
  return t("unit.span", { da: oraDelSito(nelBuio.since), a: oraDelSito(nelBuio.until) })
}

/** La frase della Luna per la banda larga, dal gradino che il backend ha gia' deciso. */
export function fraseDellaLuna(notte: Notte): string {
  const nelBuio = notte.moon_in_dark ?? null
  if (nelBuio === null) return t("frame.moon.none")
  if (nelBuio.level === "go") return t("frame.moon.go")
  return t(nelBuio.level === "nogo" ? "frame.moon.nogo" : "frame.moon.marginal", {
    quando: quandoNelBuio(nelBuio),
  })
}

/** Il verdetto della notte con le ore di posa, o la frase che dice che la previsione non c'e'. */
function verdettoDelMeteo(notte: Notte): string {
  const meteo = notte.weather ?? null
  if (meteo?.verdict == null) return t("tonight.weather.none")
  const { segno, esito } = VERDETTI[meteo.verdict]
  const verdetto = t("frame.tonight.verdict", { segno, esito: t(esito) })
  const secondi = meteo.exposure_s ?? null
  if (secondi === null) return verdetto
  return secondi < POSA_MINIMA_S
    ? t("frame.tonight.exposure.none", { verdetto })
    : t("frame.tonight.exposure", { verdetto, ore: oreEMinuti(secondi) })
}

// One unbroken stretch of tonight's astronomical dark, with or without Moon: start, end.
type Tratto = components["schemas"]["DarkStretchOut"]
// a night stretch as "from-to" in the site's time
const tratto = (s: Tratto) =>
  t("frame.tonight.stretch", { da: oraDelSito(s.starts_at), a: oraDelSito(s.ends_at) })

/** I tratti del buio, uniti come la lingua unisce; `null` senza buio. Il crepuscolo puo' romperlo. */
export function trattiDelBuio(notte: Pick<Notte, "chart">): string | null {
  const c = notte.chart
  if (c?.dark_all_night) return t("frame.tonight.stretch.all")
  if (c?.dark && c.dark.length > 1) return unite(c.dark.map(tratto))
  return c?.dark_from && c.dark_until
    ? tratto({ starts_at: c.dark_from, ends_at: c.dark_until })
    : null
}

/** I tratti senza Luna: "20:48-23:40", o tutta la notte se la Luna non sale mai nel buio. */
export function trattiSenzaLuna(notte: Pick<Notte, "moonless_dark" | "moonless_all_night">) {
  if (notte.moonless_all_night) return t("frame.tonight.stretch.all")
  const tratti = (notte.moonless_dark ?? []).map(tratto)
  return tratti.length > 0 ? tratti.join(", ") : null
}

/** Il buio della notte e i suoi tratti senza Luna: "buio 20:48-05:48, senza Luna 20:48-23:40". */
export function buioDellaNotte(notte: Notte): string {
  const buio = trattiDelBuio(notte)
  const senza = trattiSenzaLuna(notte)
  const parti: string[] = []
  if (buio) parti.push(t("frame.tonight.dark", { tratti: buio }))
  if (senza) parti.push(t("frame.tonight.moonless", { tratti: senza }))
  return parti.join(" \u{00b7} ")
}

// A row of the Tonight panel (site, Moon, weather): label, value, subline, optional link.
type Riga = { l: string; v: string; s: string; a: { l: string; a: string } | null }

/** Le tre righe del pannello: sito, Luna, meteo (Telaio v76, `sn.righe`). */
function righeDi(notte: Notte, sito: components["schemas"]["SiteSkyOut"]): Riga[] {
  const cielo = sito.bortle === null ? t("tonight.sky.none") : t("site.bortle", { n: sito.bortle })
  const luna = notte.moon
  return [
    {
      l: t("frame.tonight.row.site"),
      v: sito.name,
      s: t("frame.tonight.default", { cielo }),
      a: { l: t("frame.tonight.change"), a: "/impostazioni/siti" },
    },
    {
      l: t("frame.tonight.row.moon"),
      v:
        luna === null
          ? t("tonight.notimezone")
          : luna.rise === null
            ? t("frame.tonight.moon.norise", { pct: numero(luna.illumination_pct) })
            : t("frame.tonight.moon", {
                pct: numero(luna.illumination_pct),
                ora: oraDelSito(luna.rise),
              }),
      s: luna === null ? "" : fraseDellaLuna(notte),
      a: null,
    },
    {
      l: t("frame.tonight.row.weather"),
      v: verdettoDelMeteo(notte),
      s: buioDellaNotte(notte),
      a: { l: t("frame.tonight.weather"), a: "/meteo" },
    },
  ]
}

/** Il pannello di Stanotte (Telaio v139, `al-c-telaio__notte`): sotto la pastiglia. */
export function PannelloStanotte() {
  const stanotte = useStanotte()
  const notte = stanotte.data
  const sito = notte?.site ?? null
  const titolo = notte?.night
    ? t("frame.tonight.title", { giorno: giornoEMese(notte.night) })
    : t("frame.tonight")
  return (
    <div
      className="al-c-telaio__notte al-fondo--carta al-tinta--testo"
      role="dialog"
      aria-label={t("frame.tonight")}
      data-menu="1"
    >
      <span className="al-c-telaio__notte-testa">
        <b className="al-testo al-testo--medio al-testo--forte">{titolo}</b>
        {sito && <span className="al-testo al-testo--nota al-testo--tenue">{sito.name}</span>}
      </span>
      {stanotte.isPending && (
        <span className="al-testo al-testo--nota al-testo--tenue">{t("state.loading")}</span>
      )}
      {stanotte.isError && (
        // the row notice wears the old sheet until Avviso moves (piano 44.3.2.5)
        <Tema foglio="vecchio">
          <Avviso tipo="riga" titolo={t("tonight.failed")} />
        </Tema>
      )}
      {notte &&
        sito &&
        righeDi(notte, sito).map((r) => (
          <div className="al-c-telaio__notte-riga al-separato al-separato--riga" key={r.l}>
            <span className="al-c-telaio__notte-l al-testo al-testo--piccolo al-testo--tenue">
              {r.l}
            </span>
            <span className="al-c-telaio__notte-v al-testo al-testo--testo">
              <b>{r.v}</b>
              <span className="al-testo al-testo--nota al-testo--tenue">{r.s}</span>
            </span>
            {r.a && (
              <Link to={r.a.a} className="al-bottone al-bottone--testo">
                {r.a.l}
              </Link>
            )}
          </div>
        ))}
      <span className="al-c-telaio__notte-gesti al-separato">
        <Link to="/meteo" className="al-bottone al-bottone--pieno">
          {t("frame.tonight.open.weather")}
        </Link>
        <Link to="/piano-della-notte" className="al-bottone al-bottone--contorno">
          {t("frame.tonight.open.plan")}
        </Link>
      </span>
    </div>
  )
}

/** Ogni quanto rileggere Stanotte: spesso solo mentre c'e' una notte da dividere e la sua previsione
 *  non e' ancora arrivata; senza fuso non arrivera' mai, e con la previsione basta la scadenza. */
export function rileggiOgni(
  detto: { moon: unknown; weather?: unknown; night_ends_at?: string | null } | undefined,
  ora: number = Date.now(),
): number | false {
  const previsione = detto?.moon && !detto.weather ? 5 * 60 * 1000 : false
  if (!detto?.night_ends_at) return previsione
  // at the site's noon the night is another: read again then, not an hour later
  const mezzogiorno = Math.max(1000, Date.parse(detto.night_ends_at) - ora)
  return previsione === false ? mezzogiorno : Math.min(previsione, mezzogiorno)
}
