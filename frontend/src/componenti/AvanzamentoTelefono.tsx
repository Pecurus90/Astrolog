import { type Formato, useTema } from "./Tema"

/** One filter's bar, already written by the page. */
export interface BarraAvanzamento {
  l: string
  /** The bar's ground: the filter's colour. */
  c: string
  /** Width, done over goal, as a CSS length. */
  w: string
  fatte: string
  ob: string
}

/**
 * A project's progress (v82 `Avanzamento`, on the phone until step 48): the ring of hours done over the goal, and a bar per
 * filter. Two sibling blocks (the wrapper is `display: contents`): the page lays them in its grid.
 */
export function AvanzamentoTelefono({
  anello,
  testo,
  sotto,
  fatte,
  obiettivo,
  aria,
  titolo,
  filtri,
  colonna,
  piccola = false,
  formato = "desktop",
}: {
  /** The ring's fill, a conic gradient from the data. */
  anello: string
  testo: string
  /** The word under the number: "delle ore". */
  sotto: string
  fatte: string
  obiettivo: string
  aria: string
  titolo: string
  filtri: BarraAvanzamento[]
  /** The bars' grid column in the page. */
  colonna?: string
  piccola?: boolean
  formato?: Formato
}) {
  const { modo, accento } = useTema()
  return (
    <div
      className="al-c-avanzamento__blocco-1"
      data-modo={modo}
      data-accento={accento}
      data-formato={formato}
    >
      <div
        className={
          piccola
            ? "al-c-avanzamento__colonna-1 al-c-avanzamento--piccola"
            : "al-c-avanzamento__colonna-1"
        }
      >
        <span
          className="al-c-avanzamento__tondo-1"
          role="img"
          aria-label={aria}
          style={{ background: anello }}
        >
          <span className="al-c-avanzamento__tondo-2">
            <span className="al-c-avanzamento__testo-1">{testo}</span>
            <span className="al-c-avanzamento__testo-2">{sotto}</span>
          </span>
        </span>
        <span className="al-c-avanzamento__colonna-2">
          <b className="al-c-avanzamento__testo-3">{fatte}</b>
          <span className="al-c-avanzamento__testo-4">{obiettivo}</span>
        </span>
      </div>
      <div
        className={
          piccola
            ? "al-c-avanzamento__colonna-3 al-c-avanzamento--piccola"
            : "al-c-avanzamento__colonna-3"
        }
        style={colonna ? { gridColumn: colonna } : undefined}
      >
        <span className="al-c-avanzamento__testo-4">{titolo}</span>
        {filtri.map((f, i) => (
          <div key={i} className="al-c-avanzamento__centro-1">
            <b className="al-c-avanzamento__testo-5">{f.l}</b>
            <span className="al-c-avanzamento__pillola-1">
              <span
                className="al-c-avanzamento__strato-1"
                style={{ width: f.w, background: f.c }}
              />
            </span>
            <span className="al-c-avanzamento__testo-6">
              <b className="al-c-avanzamento__testo-7">{f.fatte}</b>
              <span className="al-c-avanzamento__testo-8">{f.ob}</span>
            </span>
          </div>
        ))}
      </div>
    </div>
  )
}
