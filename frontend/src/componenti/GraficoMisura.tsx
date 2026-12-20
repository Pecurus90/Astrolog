/** A measures chart's floor (`al-grafico-misura`): the base line, and a dashed line between objects. */
export function BaseDelGrafico({
  x0,
  x1,
  cima,
  base,
  separa,
}: {
  x0: number
  x1: number
  /** Where the separators start, in the drawing's units. */
  cima: number
  base: number
  /** The separators' x, one between two objects. */
  separa: readonly (number | string)[]
}) {
  return (
    <>
      <line
        className="al-grafico-misura__griglia"
        x1={x0}
        x2={x1}
        y1={base}
        y2={base}
        strokeWidth="1"
      />
      {separa.map((x) => (
        <line
          key={x}
          className="al-grafico-misura__separa"
          x1={x}
          x2={x}
          y1={cima}
          y2={base}
          strokeWidth="1"
          strokeDasharray="3 4"
        />
      ))}
    </>
  )
}
