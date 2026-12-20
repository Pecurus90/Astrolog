import type { CSSProperties, MouseEvent, RefObject } from "react"

import { Pillola } from "./Pillola"
import { Ripresa } from "./Ripresa"
import type { NotteStriscia } from "./Striscia"
import { useTema } from "./Tema"

/** A night's tile as the strip draws it: the night, its click, its v76 look. */
export interface TesseraStriscia {
  n: NotteStriscia
  clic: (e: MouseEvent) => void
  stile: CSSProperties
}

/** The strip's v76 tiles on the phone, on the old copy until step 48. */
export function StrisciaTelefono({
  tessere,
  fila,
  nome,
  rientro,
}: {
  tessere: TesseraStriscia[]
  fila: RefObject<HTMLDivElement | null>
  nome: string
  rientro: number
}) {
  const { modo, accento } = useTema()
  return (
    <div className="al-c-striscia__blocco-1" data-modo={modo} data-accento={accento}>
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
    </div>
  )
}
