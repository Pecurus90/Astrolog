import { createContext, useContext, useEffect } from "react"

/** The frame's setter for the full window (Telaio 104-110, Planner 969 `pienoD`): a page asks
 *  for it while it shows something that fills the window, the frame answers. */
export const CornicePiena = createContext<(piena: boolean) => void>(() => {})

/** Asks for the full frame while `piena` holds, and gives it back on leaving the page. */
export function useCornicePiena(piena: boolean): void {
  const segna = useContext(CornicePiena)
  useEffect(() => {
    segna(piena)
    return () => segna(false)
  }, [segna, piena])
}
