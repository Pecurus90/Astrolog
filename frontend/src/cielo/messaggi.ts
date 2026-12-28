/**
 * What the Planner and Aladin's frame say to each other (ADR 0057). The frame draws the
 * photographed sky and turns pixels into sky; field, handle and words stay the Planner's.
 */

import type { MappaDelCielo } from "../api/cielo"

/** A place on the sky, J2000 degrees. */
export interface Posto {
  ra: number
  dec: number
}

/** Px from the field's centre, x to the right and y down. */
export type Scarto = { x: number; y: number }

/** A map for Aladin: its HiPS folder on our server, its tiles, how to draw it when they are
 *  measures. */
export interface Mappa {
  url: string
  formato: string
  aspetto?: MappaDelCielo["look"]
}

/** The view to draw: field's centre, width in degrees, the object to point at, the logo's height.
 *  Asked again with the same centre, the sky stays where a push left it. */
export interface Vista extends Posto {
  fov: number
  oggetto: Posto
  /** px between the frame's bottom and Aladin's logo */
  logo: number
}

/** An object of the catalogue on the sky: its px, and how a degree toward North goes from there
 *  (its length is the scale at that place). */
export interface Segno extends Scarto {
  nord: Scarto
}

/** From the Planner to the frame; `vista`, `sposta` and `oggetti` are answered by a `centro`. */
export type Domanda =
  /** The objects to follow from now on, by key. */
  | { tipo: "oggetti"; posti: readonly (Posto & { key: string })[] }
  /** Which place of the sky is under these px from the centre. */
  | { tipo: "tocco"; x: number; y: number }
  | ({ tipo: "vista" } & Vista)
  /** Which map; asked again, it starts over. */
  | ({ tipo: "mappa" } & Mappa)
  /** A second map over the first, this opaque (0-1); null: none. */
  | { tipo: "velo"; mappa: Mappa | null; quanto: number }
  /** The sky moves by these px under the field. */
  | { tipo: "sposta"; dx: number; dy: number }

/** From the frame to the Planner. */
export type Risposta =
  /** The viewer is up, or this browser cannot draw it (no WebGL 2). */
  | { tipo: "pronta" }
  | { tipo: "senza" }
  /** The map's first tile is there, or the map does not answer. */
  | { tipo: "arrivata"; url: string }
  | { tipo: "muta"; url: string }
  /** The centre now, and the object's px from it; null: it is not on this side of the sky. Of the
   *  objects followed, the ones on this side. */
  | { tipo: "centro"; centro: Posto; oggetto: Scarto | null; segni: Record<string, Segno> }
  /** What `tocco` asked; null: off the sky. */
  | { tipo: "punto"; posto: Posto | null }

/**
 * The view's width in degrees, for `k` px per arcmin on the backend's plane: stereographic, as
 * N.I.N.A.'s Framing Assistant (planner.md, "Il mosaico"), r = 2 tan(angle / 2) radians
 * (Calabretta & Greisen 2002, eq. 54-56).
 */
export function campoVisivo(larghezza: number, k: number): number {
  const mezzo = ((larghezza / 2 / k / 60) * Math.PI) / 180
  return (4 * Math.atan(mezzo / 2) * 180) / Math.PI
}

/** The other way: the px per arcmin that make a view of `larghezza` px this many degrees wide. */
export function scalaDelCampo(larghezza: number, gradi: number): number {
  const mezzo = 2 * Math.tan((gradi * Math.PI) / 180 / 4)
  return larghezza / 2 / (((mezzo * 180) / Math.PI) * 60)
}
