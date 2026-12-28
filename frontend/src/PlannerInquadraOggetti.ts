import { useMemo, useState } from "react"

import {
  type GruppoDelCielo,
  type OggettoSulCielo,
  type VistaDelCielo,
  useOggettiDelCielo,
  useOggettiSotto,
} from "./api/cielo"
import type { SetupFrame } from "./api/planner"
import { campoVisivo, type Posto, type Scarto, type Segno, scalaDelCampo } from "./cielo/messaggi"
import { lettoDalBrowser, scrittoNelBrowser } from "./memoriaDelBrowser"
import type { Disposizione } from "./PlannerInquadraSchema"
import { disegnati, siglaSotto } from "./PlannerInquadraSegni"

/** The legend's groups, in the order that gives an object of many catalogues its colour. */
export const GRUPPI: readonly GruppoDelCielo[] = [
  "messier",
  "ngc",
  "ic",
  "sharpless",
  "lbn",
  "vdb",
  "dark",
  "recent",
  "other",
]

/** The switches of "Cosa c'e' qui", as this browser remembers them. */
export interface Scelte {
  acceso: boolean
  spenti: GruppoDelCielo[]
  mai: boolean
  buoni: boolean
  adatti: boolean
  /** How many objects, percent of the most that fit: the least important leave first. */
  quanti: number
}

// Where the browser keeps them.
const RICORDA = "astrolog.cielo.oggetti"
// as a road map: everything lit, no filter, half of the objects that fit
const PARTENZA: Scelte = {
  acceso: true,
  spenti: [],
  mai: false,
  buoni: false,
  adatti: false,
  quanti: 50,
}
// px a label keeps free from the ones of its group, at 50%; at 100% twice the objects, half the area
const POSTO = 150
// the same empty list every time: a new one would tell the frame again
const NIENTE = { state: null, archive_empty: false, objects: [] as OggettoSulCielo[] }
// px around a tap where a dot answers
const DITO = 12
/** Degrees across the widest view: several constellations. */
export const LARGO = 90
/** Degrees across the closest view: the smallest objects apart. */
export const STRETTO = 0.5

// The switches as the browser kept them; unreadable or none: the start.
function lette(): Scelte {
  try {
    return { ...PARTENZA, ...(JSON.parse(lettoDalBrowser(RICORDA) ?? "{}") as Partial<Scelte>) }
  } catch {
    return PARTENZA
  }
}

/** The setup's field, one panel. */
export type Campo = Pick<SetupFrame, "width_deg" | "height_deg">

/** Where the user asked "what is here": a place, and the object when it was its label. */
export interface Qui {
  posto: Posto
  key: string | null
  /** px per arcmin at the tap: a later zoom does not change the answer. */
  k: number
  /** Asked with the keyboard: the answer takes the focus. */
  tasti: boolean
}

/** px each label keeps free, with `quanti` percent of the objects that fit. */
export const postoLibero = (quanti: number): number => POSTO * Math.sqrt(50 / quanti)
/** A width of sky by steps of the zoom: turning the wheel does not ask at every notch. A hair
 *  less: a view on a step comes back from px a bit wider. */
export const aScatti = (gradi: number): number => 2 ** (Math.ceil(Math.log2(gradi) * 2 - 1e-6) / 2)

// The view to ask.
function vistaDa(centro: Posto, fov: number, quadro: { w: number; h: number }, quanti: number) {
  // a field wider than LARGO is asked whole
  const gradi = fov > LARGO ? fov : Math.min(LARGO, aScatti(fov))
  const k = scalaDelCampo(quadro.w, gradi)
  return {
    ra_deg: centro.ra,
    dec_deg: centro.dec,
    radius_deg: campoVisivo(Math.hypot(quadro.w, quadro.h), k) / 2,
    // the closest view has room for everyone
    spacing_deg: gradi <= STRETTO ? 0 : (gradi * postoLibero(quanti)) / quadro.w,
  }
}

/** The switches with the browser's memory, and how to change some: photo and dome share them. */
export function useScelte() {
  const [scelte, setScelte] = useState(lette)
  const cambia = (c: Partial<Scelte>) => {
    const nuove = { ...scelte, ...c }
    setScelte(nuove)
    scrittoNelBrowser(RICORDA, JSON.stringify(nuove))
  }
  return { scelte, cambia }
}

// What the switches and the setup's field ask the backend to keep.
type Tenuti = Pick<VistaDelCielo, "group" | "never" | "fits" | "width_deg" | "height_deg">

// What to keep, from the switches and the field of the setup, if there is one.
const tenutiDa = (s: Scelte, campo: Campo | null): Tenuti => ({
  group: GRUPPI.filter((g) => !s.spenti.includes(g)),
  never: s.mai,
  fits: s.adatti,
  ...(campo && { width_deg: campo.width_deg, height_deg: campo.height_deg }),
})

// The objects of the view, with tonight's state; none while everything is off.
function useInVista(vista: ReturnType<typeof vistaDa> | null, tenuti: Tenuti) {
  const { data, isError, refetch } = useOggettiDelCielo(vista && { ...vista, ...tenuti })
  const dati = (vista && data) ?? NIENTE
  const oggetti = dati.objects
  const posti = useMemo(
    () => oggetti.map((o) => ({ key: o.key, ra: o.ra_deg, dec: o.dec_deg })),
    [oggetti],
  )
  return {
    oggetti,
    posti,
    /** The sky of tonight, for "Buoni stanotte"; null: not asked yet. */
    stato: dati.state,
    archivioVuoto: dati.archive_empty,
    /** They did not come: how to ask again; else null. */
    riprova: vista && isError ? () => void refetch() : null,
  }
}

// What is under the place asked, and which of them is the card.
function useSotto(chiesto: Qui | null, tenuti: Tenuti) {
  const sotto = useOggettiSotto(
    chiesto && {
      ra_deg: chiesto.posto.ra,
      dec_deg: chiesto.posto.dec,
      tolerance_deg: Math.min(10, DITO / chiesto.k / 60),
      ...tenuti,
    },
  )
  const trovati = chiesto ? sotto.data : undefined
  // one alone, or the one whose label was tapped, is the card; more are a list
  const solo = trovati?.length === 1 ? trovati[0] : undefined
  return {
    /** Undefined: on its way. */
    trovati,
    errore: chiesto !== null && sotto.isError,
    scelto: trovati?.find((o) => o.key === chiesto?.key) ?? solo ?? null,
  }
}

/**
 * "Cosa c'e' qui" (carta.md): which objects of the catalogue go over the photo, where, and what is
 * under a tap. The switches are the browser's; what they keep is the backend's.
 */
export function useOggetti({
  attivo,
  centro,
  fov,
  quadro,
  d,
  box,
  campo,
  segni,
  qui,
  setQui,
}: {
  /** The photo is there: without it nothing is drawn. */
  attivo: boolean
  centro: Posto
  fov: number
  quadro: { w: number; h: number }
  d: Disposizione
  box: { w: number; h: number }
  /** Null: no setup. */
  campo: Campo | null
  segni: Readonly<Record<string, Segno>>
  qui: Qui | null
  setQui: (q: Qui | null) => void
}) {
  const { scelte, cambia } = useScelte()
  const acceso = attivo && scelte.acceso
  const tenuti = tenutiDa(scelte, campo)
  const { oggetti, ...vista } = useInVista(
    acceso && fov > 0 ? vistaDa(centro, fov, quadro, scelte.quanti) : null,
    tenuti,
  )
  const segnati = disegnati(oggetti, segni, d, box, {
    conPannelli: scelte.adatti,
    soloBuoni: scelte.buoni,
  })

  const chiesto = acceso ? qui : null
  const sotto = useSotto(chiesto, tenuti)

  return {
    scelte,
    cambia,
    /** The photo is there: the legend has something to switch. */
    attivo,
    ...vista,
    segnati,
    conSetup: campo !== null,
    qui: chiesto,
    ...sotto,
    apri: (key: string | null) => chiesto && setQui({ ...chiesto, key }),
    chiudi: () => setQui(null),
    /** The object whose label is there: its card, without asking the sky. */
    toccaSigla: (p: Scarto, tasti: boolean): boolean => {
      const s = acceso ? siglaSotto(segnati, { x: d.cx + p.x, y: d.cy + p.y }) : null
      const o = s && oggetti.find((x) => x.key === s.key)
      const posto = o && { ra: o.ra_deg, dec: o.dec_deg }
      if (posto) setQui({ posto, key: o.key, k: d.k, tasti })
      return !!o
    },
    acceso,
  }
}

/** What is on the sky, as the page draws it. */
export type Oggetti = ReturnType<typeof useOggetti>
