import { type CSSProperties, type MouseEvent, useEffect, useRef } from "react"

import { t } from "../i18n"
import { type Esito, Pillola } from "./Pillola"
import { Ripresa, type TipoRipresa } from "./Ripresa"
import { type Formato, Tema, useTema } from "./Tema"

/** An hour's outcome as the sheet names its bar (board v139 `Striscia` `ORA`), classes whole. */
const ORA = [
  "al-barrette__ora al-barrette__ora--buona",
  "al-barrette__ora al-barrette__ora--incerta",
  "al-barrette__ora al-barrette__ora--non-adatta",
] as const

/** One hour of the night's spark line: height in %, and the outcome; null outside the dark. */
export interface CellaStriscia {
  h: number
  esito: 0 | 1 | 2 | null
}

/** A night of the strip, written by the app; the keys are the delivery's. */
export interface NotteStriscia {
  /** The day, as "mer 30". */
  day: string
  /** Desktop tag beside the day (the month, "stanotte"). */
  tag?: string
  /** Phone tag beside the day. */
  tagS?: string
  /** A trend night: dashed, less reliable. */
  tend?: boolean
  sel?: boolean
  esito: Esito
  /** Word of the pill; without it, the outcome's word. */
  pillT?: string
  rip?: { tipo: TipoRipresa; testo: string }
  /** Hours, already written. */
  hours: string
  /** The line below the hours (time span, site). */
  range: string
  cells?: CellaStriscia[]
  on?: () => void
}

/**
 * The strip of nights (board v139 `Striscia`): one tab per night, the chosen one ringed and
 * brought into view when it changes. The phone keeps its v76 tiles on the old sheet (step 48).
 */
export function Striscia({
  notti,
  etichetta,
  rientro = 20,
  formato = "desktop",
  intestazione = false,
}: {
  notti: NotteStriscia[]
  /** Desktop: "ora per ora" over the full nights, "tendenza, meno affidabile" over the trend. */
  intestazione?: boolean
  /** The tab list's name; without it, the dictionary's. */
  etichetta?: string
  /** Phone side margin in px. */
  rientro?: number
  formato?: Formato
}) {
  const { modo, accento } = useTema()
  const fila = useRef<HTMLDivElement>(null)
  const ultima = useRef(-1)
  const scelta = notti.findIndex((n) => n.sel)

  useEffect(() => {
    const c = fila.current
    if (!c || c.scrollWidth <= c.clientWidth + 1 || scelta < 0 || scelta === ultima.current) return
    ultima.current = scelta
    // scrollLeft, never scrollIntoView: the page itself must not move
    const s = c.querySelectorAll("[role=tab]")[scelta]?.getBoundingClientRect()
    const r = c.getBoundingClientRect()
    if (s && (s.left < r.left + 8 || s.right > r.right - 8)) c.scrollLeft += s.left - r.left - 16
  }, [scelta])

  const telefono = formato === "telefono"
  const scorre = !telefono && notti.length > 8
  const nome = etichetta || t("ui.strip.label")
  const piene = notti.filter((n) => !n.tend).length
  const tessere = notti.map((n) => {
    const vuota = n.tend && !n.sel
    return {
      n,
      clic: (e: MouseEvent) => {
        e.preventDefault()
        n.on?.()
      },
      stile: {
        background: vuota ? "transparent" : "var(--carta-2)",
        color: "var(--testo)",
        border: `1.5px dashed ${vuota ? "var(--linea)" : "transparent"}`,
        boxShadow: n.sel ? "inset 0 0 0 2px var(--accento)" : "none",
      },
    }
  })

  const corpo = telefono ? (
    <div
      ref={fila}
      className="al-c-striscia__riga-3"
      role="tablist"
      aria-label={nome}
      style={{ padding: `0 ${rientro}px 2px`, scrollPadding: `0 ${rientro}px` }}
    >
      {tessere.map(({ n, clic, stile }, i) => (
        <a
          key={i}
          className="al-c-striscia__colonna-3"
          href="#"
          role="tab"
          aria-selected={n.sel ? "true" : "false"}
          onClick={clic}
          style={stile}
        >
          <span className="al-c-striscia__riga-4">
            <b className="al-c-striscia__testo-5">{n.day}</b>
            <span className="al-c-striscia__testo-6" style={{ color: "var(--tenue)" }}>
              {n.tagS}
            </span>
          </span>
          <Pillola
            esito={n.esito}
            {...(n.pillT === undefined ? {} : { testo: n.pillT })}
            dimensione="micro"
            allinea="flex-start"
          />
          {n.rip && (
            <span className="al-c-striscia__blocco-4">
              <Ripresa tipo={n.rip.tipo} testo={n.rip.testo} />
            </span>
          )}
          <span className="al-c-striscia__testo-7">{n.hours}</span>
          <span className="al-c-striscia__testo-8" style={{ color: "var(--tenue)" }}>
            {n.range}
          </span>
        </a>
      ))}
    </div>
  ) : (
    <Tema foglio="nuovo">
      <div
        ref={fila}
        className="al-c-striscia__blocco-2 al-tinta--testo al-c-striscia__blocco-1"
        role="tablist"
        aria-label={nome}
        data-scorre={scorre}
        // v79: --n lets the sheet keep 176 px tiles, scrolling inside the card
        style={
          {
            "--n": notti.length,
            "--striscia-sotto": scorre ? "var(--s-2)" : "0",
          } as CSSProperties
        }
      >
        {intestazione && (
          <>
            <span
              className="al-comune__blocco-6 al-testo al-testo--nota al-testo--tenue al-c-striscia__blocco-3"
              style={{ "--striscia-grid-column": `span ${piene}` } as CSSProperties}
            >
              {t("ui.strip.hourly")}
            </span>
            {notti.length > piene && (
              <span
                className="al-comune__blocco-6 al-testo al-testo--nota al-testo--tenue al-c-striscia__blocco-3"
                style={
                  { "--striscia-grid-column": `span ${notti.length - piene}` } as CSSProperties
                }
              >
                {t("ui.strip.trend")}
              </span>
            )}
          </>
        )}
        {tessere.map(({ n, clic }, i) => (
          <a
            key={i}
            className={`al-tessera ${n.sel ? "al-tessera--scelta " : n.tend ? "al-tessera--seconda " : ""}al-c-striscia__casella`}
            href="#"
            role="tab"
            aria-selected={n.sel ? "true" : "false"}
            onClick={clic}
          >
            <span className="al-riga al-riga--base al-tra al-spazio-2">
              <b className="al-testo al-testo--medio al-testo--forte al-testo--di-fila">{n.day}</b>
              <span className="al-testo al-testo--nota al-testo--tenue">{n.tag}</span>
            </span>
            <Pillola
              esito={n.esito}
              {...(n.pillT === undefined ? {} : { testo: n.pillT })}
              dimensione="piccola"
              allinea="flex-start"
            />
            {n.rip && <Ripresa tipo={n.rip.tipo} testo={n.rip.testo} />}
            <span className="al-colonna al-riducibile">
              <span className="al-testo al-testo--titolo al-testo--leggero al-testo--compatto al-testo--di-fila">
                {n.hours}
              </span>
              <span
                className="al-c-striscia__testo-4 al-testo al-testo--nota al-testo--tenue"
                title={n.range}
              >
                {n.range}
              </span>
            </span>
            <span className="al-barrette al-barrette--piena al-c-striscia__barrette">
              {(n.cells ?? []).map((c, j) => (
                <span
                  key={j}
                  className={c.esito === null ? "al-barrette__ora" : ORA[c.esito]}
                  style={{ "--ora-altezza": `${c.h}%` } as CSSProperties}
                />
              ))}
            </span>
          </a>
        ))}
      </div>
    </Tema>
  )

  if (!telefono) return corpo
  return (
    <div className="al-c-striscia__blocco-1" data-modo={modo} data-accento={accento}>
      {corpo}
    </div>
  )
}
