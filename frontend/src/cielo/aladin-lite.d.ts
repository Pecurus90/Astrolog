// Aladin Lite ships no types: only what `visore.ts` uses, from its API page
// (cds-astro.github.io/aladin-lite), checked on 3.9.5.
declare module "aladin-lite" {
  /** A HiPS map as `A.HiPS` makes it. */
  export interface HiPS {
    readonly url: string
    setOpacity(quanto: number): void
  }
  /** How a map is drawn; the cuts and the curve count for FITS tiles. */
  export interface OpzioniHiPS {
    imgFormat: string
    minCut?: number
    maxCut?: number
    stretch?: string
    colormap?: string
    errorCallback?: () => void
  }
  /** The viewer. */
  export interface Aladin {
    setFoV(gradi: number): void
    gotoRaDec(ra: number, dec: number): void
    getRaDec(): [number, number]
    pix2world(x: number, y: number): [number, number] | null
    world2pix(ra: number, dec: number): [number, number] | null
    getSize(): [number, number]
    setBaseImageLayer(mappa: HiPS): void
    setOverlayImageLayer(mappa: HiPS, nome: string): void
    removeImageLayer(nome: string): void
  }
  const A: {
    init: Promise<void>
    aladin(dove: string, opzioni: Record<string, unknown>): Aladin
    HiPS(url: string, opzioni: OpzioniHiPS): HiPS
  }
  export default A
}
