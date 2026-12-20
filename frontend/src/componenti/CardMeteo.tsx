import type { CSSProperties, KeyboardEvent, MouseEvent } from "react"
import { Link, useNavigate } from "react-router"

import { type Chiave, t } from "../i18n"
import { TRATTEGGIO } from "./disegno"
import { TINTA } from "./esito"
import { Avviso } from "./Avviso"
import { CardMeteoTelefono } from "./CardMeteoTelefono"
import { type Esito, Pillola } from "./Pillola"
import { type Formato, Tema } from "./Tema"

/** An hour's bar: its height in percent and its outcome; `null` outside the dark or unknown. The
 *  Weather's cards also dim it (`op`), point it (`on`) and fix the card to it (`click`). */
export interface CellaMeteo {
  h: number
  esito: 0 | 1 | 2 | null
  /** Unknown hour: hatched. */
  manca?: boolean
  op?: number
  title?: string
  on?: () => void
  click?: () => void
}

/** A bar's fill: hatched when the hour is unknown, off without a verdict, else the verdict's ink. */
export const tintaDellaBarretta = (c: CellaMeteo): string =>
  c.manca ? TRATTEGGIO : c.esito === null ? "var(--barretta-spenta)" : TINTA[c.esito].testo

/** Where the measure is not there, and why (v79 `CardMeteo`, `stato`). */
export type StatoMeteo =
  | "normale"
  | "mancante"
  | "non si misura"
  | "chiave"
  | "chiave non valida"
  | "non disponibile"
  | "in arrivo"

// Each missing state of a weather card: its sign, whether it shows a text, whether an action.
const AVVISI = {
  "non si misura": { segno: "?", testo: true, azione: false },
  chiave: { segno: "?", testo: false, azione: true },
  "chiave non valida": { segno: "!", testo: false, azione: true },
  "non disponibile": { segno: "?", testo: true, azione: false },
  "in arrivo": { segno: "?", testo: true, azione: false },
} as const

// Text key stem of a missing state: its words joined by hyphens.
const chiaveDi = (stato: keyof typeof AVVISI): string => stato.replaceAll(" ", "-")

/** The words of a missing state the page writes itself (the Weather's jet estimate). */
export type ParoleDellAvviso = { titolo?: string; testo?: string; pillola?: string }

/** A phone bar: its key, height, fill and dimming. */
export type BarraMeteo = { key: number; height: string; background: string; op: number }
/** A pill's outcome and words: the weather card's, and a measure tile's. */
export type PillolaMeteo = { esito: Esito; testo: string }

// [T] CardMeteo v139 `KC`: an hour's bar by its outcome, spent outside the dark, hatched unknown
const ORA = {
  0: "al-barrette__ora al-barrette__ora--buona",
  1: "al-barrette__ora al-barrette__ora--incerta",
  2: "al-barrette__ora al-barrette__ora--non-adatta",
  mancante: "al-barrette__ora al-barrette__ora--mancante",
  spenta: "al-barrette__ora",
} as const

// [T] CardMeteo v139 `esK`: the number takes the outcome's ink, else the quiet one
const ESITO_DEL_VALORE: Record<string, string> = {
  0: "ok",
  1: "inc",
  2: "no",
  buona: "ok",
  incerta: "inc",
  "non adatta": "no",
}

// Stops a click inside the card from following the link and from reaching the card.
const ferma = (e: MouseEvent) => {
  e.preventDefault()
  e.stopPropagation()
}

/** The card's props, shared with the Weather page's own card until that page moves. */
export type PropsDellaCarta = {
  formato?: Formato
  /** Phone only: the small tile that opens its detail below. */
  compatta?: boolean
  stato?: StatoMeteo
  nome: string
  valore?: string
  unita?: string
  celle?: CellaMeteo[]
  nota?: string
  picco?: string | undefined
  esito?: Esito
  giudizio?: string
  /** Where the arrow opens the measure. */
  link?: string
  /** Where the key states send. */
  impostazioni?: string
  dette?: ParoleDellAvviso | undefined
  /** The colour of the measure on the chart. */
  anello?: string | undefined
  /** "sul grafico". */
  etichetta?: string | undefined
  /** The seeing kept from before, and why. */
  aggiornamento?: string | undefined
  onAggiorna?: () => void
  onClick?: () => void
  /** Back to the night: the card was fixed to an hour. */
  onTorna?: () => void
  onTasto?: (e: KeyboardEvent<HTMLDivElement>) => void
  onLeave?: () => void
  aperto?: boolean
}

/** The card's pill: the notice's words, or the night's outcome. */
function pillolaDellaCarta(
  av: { segno: string; k: string } | null,
  dette: ParoleDellAvviso | undefined,
  esito: Esito,
  giudizio: string | undefined,
): PillolaMeteo {
  if (!av) return { esito, testo: giudizio ?? t("ui.outcome.good") }
  return {
    esito: av.segno === "!" ? 2 : "mancante",
    testo: dette?.pillola ?? t(`ui.weather.${av.k}.pill` as Chiave),
  }
}

/** What both cards derive from the state: the notice, the pill, the hour bars, the ring. */
function vesteDellaCarta({
  stato,
  dette,
  celle = [],
  esito = 0,
  giudizio,
  anello,
}: {
  stato: Exclude<StatoMeteo, "mancante">
  dette?: ParoleDellAvviso | undefined
  celle?: CellaMeteo[]
  esito?: Esito
  giudizio?: string | undefined
  anello?: string | undefined
}) {
  const av = stato === "normale" ? null : { ...AVVISI[stato], k: chiaveDi(stato) }
  const pillola = pillolaDellaCarta(av, dette, esito, giudizio)
  const barre = av
    ? Array.from({ length: 14 }, (_, i) => ({
        key: i,
        height: "100%",
        background: TRATTEGGIO,
        op: 1,
        c: undefined as CellaMeteo | undefined,
      }))
    : celle.map((c, i) => ({
        key: i,
        height: `${c.h}%`,
        background: tintaDellaBarretta(c),
        op: c.op ?? 1,
        c,
      }))
  const bordo = anello ? { boxShadow: `inset 0 0 0 2px ${anello}` } : {}
  return { av, pillola, barre, bordo }
}

/**
 * A weather measure over the night (v82 `CardMeteo`): name, number, an hour per bar in the
 * outcome's fixed colours, a note, the peak and the pill. Desktop, phone and the phone's compact
 * tile that opens; `mancante` is the dashed box of a forecast that did not come. The Weather adds
 * the ring and tag of a measure on the chart, the bars that fix the card to an hour and its \u00d7.
 */
export function CardMeteo({
  formato = "desktop",
  compatta = false,
  stato = "normale",
  nome,
  valore = "",
  unita = "",
  celle = [],
  nota = "",
  picco,
  esito = 0,
  giudizio,
  link,
  impostazioni = "/impostazioni/servizi",
  dette,
  anello,
  etichetta,
  aggiornamento,
  onAggiorna,
  onClick,
  onTorna,
  onTasto,
  onLeave,
  aperto = false,
}: PropsDellaCarta) {
  const tel = formato === "telefono"
  const vai = useNavigate()
  if (stato === "mancante") {
    // [T] CardMeteo v139 `mancante`: the forecast that did not come, in both formats
    return (
      <Tema foglio="nuovo">
        <div className="al-tessera al-tessera--piccola al-tessera--fissa">
          <span className="al-tessera__nome">{nome}</span>
          <span className="al-testo al-testo--piccolo al-testo--pieno">
            {t("ui.weather.missing")}
          </span>
        </div>
      </Tema>
    )
  }
  const { av, pillola, barre, bordo } = vesteDellaCarta({
    stato,
    dette,
    celle,
    esito,
    giudizio,
    anello,
  })
  if (tel)
    return (
      <CardMeteoTelefono
        compatta={compatta}
        nome={nome}
        valore={valore}
        unita={unita}
        barre={barre}
        pillola={pillola}
        manca={av !== null}
        bordo={bordo}
        aperto={aperto}
        onClick={onClick}
      />
    )
  const segnaOre = celle.some((c) => c.on || c.click)
  // [T] CardMeteo v139: the Tessera with its hours' Barrette; the measure on the chart is lit
  return (
    <Tema foglio="nuovo">
      <div
        className={
          anello
            ? onClick
              ? "al-tessera al-c-card-meteo al-tessera--prima"
              : "al-tessera al-c-card-meteo al-tessera--prima al-tessera--fissa"
            : onClick
              ? "al-tessera al-c-card-meteo"
              : "al-tessera al-c-card-meteo al-tessera--fissa"
        }
        onClick={onClick}
      >
        <span className="al-tessera__nome al-c-card-meteo__testa">
          <span className="al-flessibile">{nome}</span>
          {onTorna && (
            <a
              className="al-bottone al-bottone--tenue al-bottone--icona"
              href="#"
              onClick={(e) => {
                ferma(e)
                onTorna()
              }}
              aria-label={t("ui.weather.back")}
              title={t("ui.weather.back")}
            >
              {"\u00d7"}
            </a>
          )}
          {link && (
            <Link
              className="al-bottone al-bottone--tenue al-bottone--icona"
              to={link}
              aria-label={t("ui.weather.open", { nome })}
            >
              {"\u2197"}
            </Link>
          )}
        </span>
        {av ? (
          <Avviso
            tipo="riga"
            formato="telefono"
            segno={av.segno}
            titolo={dette?.titolo ?? t(`ui.weather.${av.k}.title` as Chiave)}
            testo={dette?.testo ?? (av.testo ? t(`ui.weather.${av.k}.text` as Chiave) : "")}
            {...(av.azione
              ? { azione: t("action.openSettings"), onAzione: () => void vai(impostazioni) }
              : {})}
          />
        ) : (
          <>
            <span
              className="al-tessera__valore"
              data-esito={ESITO_DEL_VALORE[String(esito)] ?? "ten"}
            >
              {`${valore} ${unita}`.trim()}
            </span>
            <span className="al-tessera__sotto">
              {[nota, picco].filter(Boolean).join(" \u00b7 ")}
            </span>
            {etichetta && <span className="al-tessera__etichetta">{etichetta}</span>}
            <span className="al-tessera__pillola">
              <Pillola esito={pillola.esito} testo={pillola.testo} dimensione="piccola" />
            </span>
            <span
              className="al-barrette al-barrette--piena al-c-card-meteo__barrette"
              data-scegli={segnaOre ? "true" : undefined}
              onMouseLeave={onLeave}
              tabIndex={onTasto ? 0 : -1}
              onKeyDown={onTasto}
              role={segnaOre ? "group" : undefined}
              aria-hidden={segnaOre ? undefined : "true"}
              aria-label={segnaOre ? t("ui.weather.bars", { nome }) : undefined}
            >
              {celle.map((c, i) => (
                <span
                  key={i}
                  className="al-c-card-meteo__ora"
                  title={c.title}
                  onMouseEnter={c.on}
                  onClick={
                    c.click
                      ? (e) => {
                          ferma(e)
                          c.click?.()
                        }
                      : undefined
                  }
                >
                  <span
                    className={ORA[c.manca ? "mancante" : c.esito === null ? "spenta" : c.esito]}
                    style={
                      {
                        "--ora-altezza": `${c.h}%`,
                        "--ora-trasparenza": c.op ?? 1,
                      } as CSSProperties
                    }
                  />
                </span>
              ))}
            </span>
            {aggiornamento && (
              <span className="al-riga al-spazio-3 al-separato al-testo al-testo--nota">
                <span className="al-segno al-segno--avviso" aria-hidden="true">
                  !
                </span>
                <span className="al-flessibile">{aggiornamento}</span>
                {onAggiorna && (
                  <a
                    href="#"
                    className="al-bottone al-bottone--testo"
                    onClick={(e) => {
                      ferma(e)
                      onAggiorna()
                    }}
                  >
                    {t("weather.refresh")}
                  </a>
                )}
              </span>
            )}
          </>
        )}
      </div>
    </Tema>
  )
}
