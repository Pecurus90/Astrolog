/** A line icon of the delivery's sprite (`componenti/icone.js`, mounted by main.tsx), by name. */
export function Icona({
  nome,
  piccola = false,
  classe = "",
}: {
  /** The sprite's name, without `ico-`. */
  nome: string
  piccola?: boolean
  /** A class of the place, from the page's own section of the sheet. */
  classe?: string
}) {
  return (
    <svg
      className={`al-icona ${piccola ? "al-icona--piccola" : ""} ${classe}`.trim()}
      aria-hidden="true"
    >
      <use href={`#ico-${nome}`} />
    </svg>
  )
}
