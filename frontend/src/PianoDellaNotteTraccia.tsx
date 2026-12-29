import {
  type CSSProperties,
  type DOMAttributes,
  type ReactNode,
  type Ref,
  useEffect,
  useState,
} from "react"

import type { PianoPagina } from "./api/pianoDellaNotte"
import { ESITO, PAROLA, SEGNO, TINTA } from "./componenti/esito"
import { Luna } from "./componenti/Luna"
import { LIVELLO } from "./CieloFasce"
import { numero, t } from "./i18n"
import { Strato } from "./PianoDellaNotteBlocco"
import {
  adesso,
  type Asse,
  curveDellaLuna,
  larghezza,
  percento,
  quota,
  RIPRESA,
  tacche,
} from "./PianoDellaNotteDati"
import { MINUTO_MS } from "./tempo"

// [T] Piano della notte v100 `met.lab`: a Meteo stretch under 6% of the axis has no word
const METEO_PAROLA_PCT = 6

/** What the track draws behind the blocks: the same night on the Deep sky and the Ricerca page. */
type NotteDisegnata = Pick<PianoPagina, "sky_bands" | "moon" | "shooting" | "forecast" | "weather">

/**
 * The night's track (board v100 `La notte`): the hour ticks and the rows' names, the Sun's bands,
 * the "adesso" line, the Moon, the Meteo row; the plan's row is the page's own.
 */
export function TracciaDellaNotte({
  piano,
  asse,
  strisce = true,
  rif,
  gesti,
  children,
}: {
  piano: NotteDisegnata
  asse: Asse
  /** The Moon rule's strip and dashes: not for a photometry, which the Moon does not stop. */
  strisce?: boolean
  rif?: Ref<HTMLDivElement>
  /** What the track does with something dragged over it. */
  gesti?: Pick<DOMAttributes<HTMLDivElement>, "onDragOver" | "onDragLeave" | "onDrop">
  children: ReactNode
}) {
  return (
    <div className="al-piano__griglia-3">
      <span />
      <Tacche asse={asse} />
      <EtichetteDellaTraccia luna={piano.moon} />
      <div className="al-piano__colonna-15" ref={rif} {...gesti}>
        <Cielo fasce={piano.sky_bands} asse={asse} />
        <Adesso asse={asse} />
        <div className="al-comune__blocco-13">
          {piano.moon && <CurvaDellaLuna luna={piano.moon} asse={asse} conta={strisce} />}
          {strisce &&
            piano.shooting.map((s) => (
              <Strato
                key={s.start}
                className="al-piano__strato-7"
                data-k={RIPRESA[s.kind].k}
                aria-hidden="true"
                da={s.start}
                a={s.end}
                su={asse}
              />
            ))}
        </div>
        <RigaMeteo piano={piano} asse={asse} />
        <div className="al-piano__blocco-18">{children}</div>
      </div>
    </div>
  )
}

// The browser's clock, again each minute: where the "adesso" line stands.
function useOra(): number {
  const [ora, setOra] = useState(() => Date.now())
  useEffect(() => {
    const giro = window.setInterval(() => setOra(Date.now()), MINUTO_MS)
    return () => window.clearInterval(giro)
  }, [])
  return ora
}

// The rows' names on the left: Luna with its phase, Meteo, Piano.
function EtichetteDellaTraccia({ luna }: { luna: PianoPagina["moon"] }) {
  return (
    <div className="al-colonna al-testo al-testo--nota al-testo--tenue">
      <span className="al-piano__colonna-14">
        <span>{t("ui.word.moon")}</span>
        {luna && (
          <span className="al-riga al-spazio-2 al-testo al-testo--micro al-testo--pieno">
            <span className="al-piano__blocco-15">
              <Luna
                percento={luna.illumination_pct}
                lato={luna.lit_side === "left" ? "sinistra" : "destra"}
                misura={13}
                piena
              />
            </span>
            {numero(luna.illumination_pct)}%
          </span>
        )}
      </span>
      <span className="al-piano__riga-33">{t("nav.weather")}</span>
      <span className="al-piano__riga-34">{t("plan.row.plan")}</span>
    </div>
  )
}

// The hour ticks above the track, each at its place.
function Tacche({ asse }: { asse: Asse }) {
  return (
    <div className="al-piano__blocco-14 al-testo al-testo--micro al-testo--tenue">
      {tacche(asse).map((o) => (
        <span
          key={o.l}
          className="al-comune__strato-3"
          style={{ "--piano-l": percento(o.l) } as CSSProperties}
        >
          {o.s}
        </span>
      ))}
    </div>
  )
}

// The Sun's bands behind the whole track.
function Cielo({ fasce, asse }: { fasce: PianoPagina["sky_bands"]; asse: Asse }) {
  return fasce.map((f) => (
    <Strato
      key={f.starts_at}
      className="al-piano__strato-4"
      data-livello={LIVELLO[f.kind]}
      aria-hidden="true"
      da={f.starts_at}
      a={f.ends_at}
      su={asse}
    />
  ))
}

// "adesso 22:40": the browser's now, only while it falls inside the axis (tonight).
function Adesso({ asse }: { asse: Asse }) {
  const ora = adesso(asse, useOra())
  if (!ora) return null
  return (
    <span
      className="al-piano__strato-5"
      aria-hidden="true"
      style={{ "--piano-l": percento(ora.l) } as CSSProperties}
    >
      <span className="al-piano__strato-6 al-testo al-testo--micro al-testo--tenue">
        {t("plan.now", { ora: ora.s })}
      </span>
    </span>
  )
}

// The Moon: thin whole curve, dashed where it counts; one plain line where its rule is not used.
function CurvaDellaLuna({
  luna,
  asse,
  conta,
}: {
  luna: NonNullable<PianoPagina["moon"]>
  asse: Asse
  conta: boolean
}) {
  const c = curveDellaLuna(luna, asse)
  return (
    <svg
      className="al-piano__grafico-1"
      aria-hidden="true"
      viewBox="0 0 1000 100"
      preserveAspectRatio="none"
    >
      {c.tutta && (
        <path
          d={c.tutta}
          fill="none"
          stroke={conta ? "var(--luna-linea)" : "var(--tenue)"}
          strokeWidth={conta ? "1" : "1.5"}
          opacity={conta ? ".55" : undefined}
          vectorEffect="non-scaling-stroke"
        />
      )}
      {conta && c.conta && (
        <path
          d={c.conta}
          fill="none"
          stroke="var(--luna-linea)"
          strokeWidth="2"
          strokeDasharray="5 3"
          vectorEffect="non-scaling-stroke"
        />
      )}
    </svg>
  )
}

// The Meteo row: the hours' word, or "Previsione non disponibile".
function RigaMeteo({ piano, asse }: { piano: NotteDisegnata; asse: Asse }) {
  if (piano.forecast === "no_forecast")
    return (
      <div className="al-piano__blocco-17">
        <span className="al-piano__strato-10 al-testo al-testo--nota al-testo--tenue">
          {t("weather.failed")}
        </span>
      </div>
    )
  return (
    <div className="al-piano__blocco-17" role="img" aria-label={t("plan.row.weather")}>
      {piano.weather.map((w) => {
        if (w.verdict === "unknown" || larghezza(w.start, w.end, asse) <= 0) return null
        const e = ESITO[w.verdict]
        const l = percento(quota(w.start, asse))
        return (
          <span key={w.start}>
            <Strato
              className="al-piano__strato-8"
              da={w.start}
              a={w.end}
              su={asse}
              sfondo={TINTA[e].fondo}
            />
            {larghezza(w.start, w.end, asse) > METEO_PAROLA_PCT && (
              <span
                className="al-piano__strato-9 al-testo al-testo--micro al-testo--forte"
                style={{ "--piano-l": l } as CSSProperties}
              >
                {SEGNO[e]} {t(PAROLA[e])}
              </span>
            )}
          </span>
        )
      })}
    </div>
  )
}
