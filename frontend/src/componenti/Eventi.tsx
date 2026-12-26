import type { CSSProperties } from "react"

import { Tema } from "./Tema"

/** One row of the night's events (board v139 `Eventi`): time, name, line under, and its mark. */
export interface RigaEvento {
  chiave: string
  ora: string
  nome: string
  sotto?: string
  /** `esito` the catalogue's Sign, `punto` a full dot, `anello` an empty one. */
  tipo: "esito" | "punto" | "anello"
  /** The Sign's outcome; on a dot, its ink. */
  esito?: "ok" | "inc" | "no" | "ignoto"
  /** The Sign's own mark instead of the outcome's. */
  segno?: string
  /** A dot's own colour (Sun, Moon). */
  colore?: string
  forte?: boolean
  /** The row the chart points at. */
  su?: boolean
  aria: string
  onPremi?: () => void
}

// [T] Eventi v139 `SG`: the sign of each outcome
const SEGNI = { ok: "\u2713", inc: "!", no: "\u2715", ignoto: "?" } as const
// the Sign's class of each outcome
const SEGNO_DI = {
  ok: "al-segno--buona",
  inc: "al-segno--avviso",
  no: "al-segno--non-adatta",
  ignoto: "al-segno--neutra",
} as const

/** The night's events (board v139 `Eventi`): a list on a line with a mark per row; `scorre` the
 *  list scrolls inside its card. A row that can be pressed points the chart. */
export function Eventi({
  titolo,
  righe,
  scorre = false,
}: {
  titolo?: string
  righe: RigaEvento[]
  scorre?: boolean
}) {
  const conOra = righe.some((e) => e.ora)
  return (
    <Tema foglio="nuovo">
      <div
        className={`al-eventi ${scorre ? "al-eventi--scorre" : ""} ${conOra ? "" : "al-eventi--senza-ora"}`}
      >
        {titolo && <span className="al-eventi__titolo">{titolo}</span>}
        <div className="al-eventi__corpo">
          <div className="al-eventi__lista" role="list">
            {righe.map((e) => (
              <a
                key={e.chiave}
                className="al-eventi__riga"
                role="listitem"
                tabIndex={e.onPremi ? 0 : -1}
                onKeyDown={(ev) => {
                  if (!e.onPremi || (ev.key !== "Enter" && ev.key !== " ")) return
                  ev.preventDefault()
                  e.onPremi()
                }}
                aria-label={e.aria}
                data-su={e.su ? "true" : "false"}
                data-premibile={e.onPremi ? "true" : "false"}
                onClick={(ev) => {
                  ev.preventDefault()
                  e.onPremi?.()
                }}
              >
                <b className="al-eventi__ora">{e.ora}</b>
                <span className="al-eventi__asse">
                  <span className="al-eventi__linea" />
                  {e.tipo === "esito" ? (
                    <span
                      className={`al-segno ${SEGNO_DI[e.esito ?? "ignoto"]}`}
                      aria-hidden="true"
                    >
                      {e.segno ?? SEGNI[e.esito ?? "ignoto"]}
                    </span>
                  ) : (
                    <span
                      className="al-eventi__segno al-sfondo"
                      aria-hidden="true"
                      data-tipo={e.tipo}
                      data-esito={e.esito}
                      style={{ "--sfondo": e.colore } as CSSProperties}
                    />
                  )}
                </span>
                <span className="al-eventi__testi">
                  <span className="al-eventi__nome" data-forte={e.forte ? "true" : "false"}>
                    {e.nome}
                  </span>
                  {e.sotto && <span className="al-eventi__sotto">{e.sotto}</span>}
                </span>
              </a>
            ))}
          </div>
        </div>
      </div>
    </Tema>
  )
}
