import type { ReactNode } from "react"

import type { Punto } from "./PlannerSolareDati"

/** A word over the sky, with its dark edge. */
export function Etichetta({
  x,
  y,
  verso = "middle",
  children,
}: Punto & { verso?: "start" | "middle" | "end"; children: ReactNode }) {
  return (
    <text
      x={x}
      y={y}
      textAnchor={verso}
      fill="var(--bianco)"
      data-peso="forte"
      className="al-c-planner-eventi__etichetta"
    >
      {children}
    </text>
  )
}
