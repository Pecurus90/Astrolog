import type { SVGProps } from "react"

/** A line icon from one SVG path: the stroke takes the text colour, the shape is aria-hidden. */
export function IconaATratto({
  d,
  lato,
  spessore = 1.6,
  quadro = 24,
  ...svg
}: {
  d: string
  lato: number
  spessore?: number
  /** Side of the viewBox the path is drawn in. */
  quadro?: number
} & Omit<SVGProps<SVGSVGElement>, "d">) {
  return (
    <svg
      {...svg}
      width={lato}
      height={lato}
      viewBox={`0 0 ${quadro} ${quadro}`}
      fill="none"
      stroke="currentColor"
      strokeWidth={spessore}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d={d} />
    </svg>
  )
}
