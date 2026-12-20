import { type ReactNode, createContext, useContext, useMemo } from "react"

/** The two modes of the v58 sheet (`data-modo`). */
export type Modo = "scuro" | "chiaro"
/** What the user picks: a mode, or Automatico, which wears the one the API says is in force. */
export type ModoScelto = Modo | "automatico"
/** The five accents of the v58 sheet (`data-accento`); the sheet's default is amber. */
export type Accento = "originale" | "ambra" | "turchese" | "corallo" | "ghiaccio"
/** Desktop or phone: the delivery's components take it as a parameter, never guess it. */
export type Formato = "desktop" | "telefono"

/** The theme actually worn: a resolved mode (never Automatico) and an accent. */
export interface Veste {
  modo: Modo
  accento: Accento
}

// Theme worn before any choice and in place of an unknown one: dark, amber.
const PARTENZA: Veste = { modo: "scuro", accento: "ambra" }

// The theme in force where a component sits, as the nearest Tema set it; null outside any Tema.
const Contesto = createContext<Veste | null>(null)
// The user's saved choice (Impostazioni, Tema): what an outermost `Tema` without props wears.
const Salvata = createContext<Veste>(PARTENZA)

// The theme modes a user can save: dark, light, automatic.
const SCELTE: readonly ModoScelto[] = ["scuro", "chiaro", "automatico"]
// The five accent colours of the theme.
export const ACCENTI: readonly Accento[] = ["originale", "ambra", "turchese", "corallo", "ghiaccio"]

/** What the user saved: Automatico stays itself, unlike the `Veste` worn. */
export interface Scelta {
  modo: ModoScelto
  accento: Accento
}

/** The saved values; an unknown one stays the sheet's default. */
export function sceltaDa(modo: unknown, accento: unknown): Scelta {
  return {
    modo: SCELTE.find((m) => m === modo) ?? PARTENZA.modo,
    accento: ACCENTI.find((a) => a === accento) ?? PARTENZA.accento,
  }
}

/**
 * The saved values as the `Veste` worn. Automatico wears `ora`, the mode in force from the API
 * (`theme_now`), and scuro while it is not known (board v82).
 */
export function vesteDa(modo: unknown, accento: unknown, ora?: Modo | null): Veste {
  const scelta = sceltaDa(modo, accento)
  return {
    modo: scelta.modo === "automatico" ? (ora ?? PARTENZA.modo) : scelta.modo,
    accento: scelta.accento,
  }
}

/** The saved mode and accent, for an outermost `Tema` below that does not name its own. */
export function VesteSalvata({ veste, children }: { veste: Veste; children: ReactNode }) {
  return <Salvata.Provider value={veste}>{children}</Salvata.Provider>
}

// the sheet that dresses this place: the old copy's `argine` reverts the new sheet's rules
const Foglio = createContext<"vecchio" | "nuovo">("nuovo")

/** The sheet of the nearest region (piano 44.3.2.5); the new one outside any. */
export function useFoglio(): "vecchio" | "nuovo" {
  return useContext(Foglio)
}

/** Says the old sheet dresses `children`, for a region whose class the page writes itself. */
export function FoglioVecchio({ children }: { children: ReactNode }) {
  return <Foglio.Provider value="vecchio">{children}</Foglio.Provider>
}

/** Mode and accent of the nearest `Tema`; dark and amber without one. */
export function useTema(): Veste {
  return useContext(Contesto) ?? PARTENZA
}

/**
 * The theme's wrapper: the sheet's tokens hang from `data-modo` / `data-accento`. No box of its
 * own. `foglio` says which sheet dresses what is inside (piano 44.3.2.5): `vecchio` the v58 copy,
 * for pages not yet moved; `nuovo` the delivery's, a hole for a moved piece inside an old page.
 * The sheet's root sits inside the attributes: the old copy reads its tokens from an ancestor.
 */
export function Tema({
  modo,
  accento,
  foglio,
  children,
}: {
  modo?: Modo
  accento?: Accento
  foglio?: "vecchio" | "nuovo" | undefined
  children: ReactNode
}) {
  // what is not named comes from the nearest Tema, else from the saved choice
  const salvata = useContext(Salvata)
  const base = useContext(Contesto) ?? salvata
  const veste = useMemo(
    () => ({ modo: modo ?? base.modo, accento: accento ?? base.accento }),
    [modo, accento, base],
  )
  return (
    <Contesto.Provider value={veste}>
      <div className="al-riquadro__riga" data-modo={veste.modo} data-accento={veste.accento}>
        {foglio ? (
          <Foglio.Provider value={foglio}>
            <div className={`foglio-${foglio} al-riquadro__riga`}>{children}</div>
          </Foglio.Provider>
        ) : (
          children
        )}
      </div>
    </Contesto.Provider>
  )
}
