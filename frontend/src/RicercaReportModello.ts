/**
 * The look of the **report** while it is being changed (Ricerca): what is chosen shows at once, and is
 * written one answer at a time, always the last version, also when the window closes.
 */
import { useEffect, useRef, useState } from "react"

import { type Modello, ModelloRifiutato, useScriviModello } from "./api/registro"

// What a template is made of: anything else in an answer or a file is not looked at.
const CAMPI = ["title", "heading", "accent", "letters", "logo", "hidden"] as const

// Whether two values of a field are the same: one of them is a list.
const stesso = (a: unknown, b: unknown) => JSON.stringify(a) === JSON.stringify(b)
// Whether two templates say the same.
const uguali = (a: Modello, b: Modello) => CAMPI.every((k) => stesso(a[k], b[k]))

/** What is shown when the template comes from elsewhere, an answer or another device: its fields, but
 *  those the user changed since the version `prima`. */
export function colNuovo(ora: Modello, prima: Modello, nuovo: Modello): Modello {
  const unito = { ...ora }
  const prendi = <K extends keyof Modello>(k: K) => {
    if (stesso(ora[k], prima[k])) unito[k] = nuovo[k]
  }
  CAMPI.forEach(prendi)
  return unito
}

/** Why the last choice is not kept: refused by the service, or never arrived there. */
export type Mancato = "rifiutato" | "fermo" | null

/** The template on screen, how to change it, and how to write it. */
export function useModelloVivo(salvato: Modello) {
  const scrivi = useScriviModello()
  const [m, setM] = useState(salvato)
  const [mancato, setMancato] = useState<Mancato>(null)
  const vivo = useRef({ ora: salvato, tenuto: salvato, inVolo: false })

  const mostra = (nuovo: Modello) => {
    vivo.current.ora = nuovo
    setM(nuovo)
  }
  const salva = async () => {
    const v = vivo.current
    if (v.inVolo || uguali(v.ora, v.tenuto)) return
    v.inVolo = true
    const mandato = v.ora
    try {
      v.tenuto = await scrivi.mutateAsync(mandato)
    } catch (e) {
      const rifiutato = e instanceof ModelloRifiutato
      setMancato(rifiutato ? "rifiutato" : "fermo")
      // never arrived: it stays on screen, and goes with the next choice
      if (!rifiutato) return
    } finally {
      v.inVolo = false
    }
    // refused: what was sent goes back to what it was, what came after stays
    mostra(colNuovo(v.ora, mandato, v.tenuto))
    void salva()
  }
  const ultimo = useRef(salva)
  useEffect(() => {
    ultimo.current = salva
  })
  // Esc takes the window away without a blur
  useEffect(() => () => void ultimo.current(), [])
  // read again, it may be another: from a backup, or from another device
  useEffect(() => {
    const v = vivo.current
    if (v.inVolo || uguali(salvato, v.tenuto)) return
    const nuovo = colNuovo(v.ora, v.tenuto, salvato)
    v.ora = nuovo
    v.tenuto = salvato
    setM(nuovo)
  }, [salvato])

  return {
    m,
    mancato,
    /** Shows a choice; `subito`: and writes it, else it waits for the field to be left. */
    cambia: (parte: Partial<Modello>, subito = false) => {
      setMancato(null)
      mostra({ ...vivo.current.ora, ...parte })
      if (subito) void salva()
    },
    salva: () => void salva(),
  }
}
