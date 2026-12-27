import type { Aladin, HiPS } from "aladin-lite"

import type { Domanda, Risposta, Vista } from "./messaggi"

/** What the viewer needs from outside: Aladin, the network, the voice towards the Planner. */
export interface Attorno {
  aladin: Aladin
  mappa: (url: string, formato: string) => HiPS
  fetch: typeof fetch
  di: (r: Risposta) => void
  /** Where Aladin's logo sits, px from the bottom. */
  logo: (px: number) => void
}

// a tile of a map, among the files Aladin asks (IVOA HiPS 1.0, 4.1)
const TESSERA = /\/Norder\d+\//

/**
 * Aladin Lite as the Planner drives it: a view, a map, a push of the sky. It answers with the
 * centre it reached, and tells a map that arrives from one that stays silent by its tiles.
 */
export function visore({ aladin, mappa, fetch, di, logo }: Attorno) {
  let vista: Vista | null = null
  // the map asked last: the answers of the one before no longer count
  let attuale = ""
  let detto = false

  const esito = (tipo: "arrivata" | "muta") => {
    if (detto) return
    detto = true
    di({ tipo, url: attuale })
  }

  // the centre Aladin is on now, and the object from it
  const rispondi = () => {
    if (!vista) return
    const [ra, dec] = aladin.getRaDec()
    const [w, h] = aladin.getSize()
    const p = aladin.world2pix(vista.oggetto.ra, vista.oggetto.dec)
    const oggetto = p && { x: p[0] - w / 2, y: p[1] - h / 2 }
    di({ tipo: "centro", centro: { ra, dec }, oggetto })
  }

  const mostra = (v: Vista) => {
    // the same centre asked again is a zoom: a sky being dragged keeps the one it reached
    const altrove = vista?.ra !== v.ra || vista.dec !== v.dec
    vista = v
    logo(v.logo)
    aladin.setFoV(v.fov)
    if (altrove) aladin.gotoRaDec(v.ra, v.dec)
    rispondi()
  }

  const sposta = (dx: number, dy: number) => {
    const [w, h] = aladin.getSize()
    const p = aladin.pix2world(w / 2 - dx, h / 2 - dy)
    // off the sky it stays put, and still answers: the Planner waits for one answer a push
    if (p) aladin.gotoRaDec(p[0], p[1])
    rispondi()
  }

  // its card first: a map that does not answer never becomes a black sky
  const cambia = async (url: string, formato: string) => {
    attuale = url
    detto = false
    const c = await fetch(url + "/properties").catch(() => null)
    if (attuale !== url) return
    if (c?.ok) aladin.setBaseImageLayer(mappa(url, formato))
    else esito("muta")
  }

  return {
    ricevi: (d: Domanda) => {
      if (d.tipo === "vista") mostra(d)
      else if (d.tipo === "sposta") sposta(d.dx, d.dy)
      else void cambia(d.url, d.formato)
    },
    /** The frame changed size: Aladin keeps its px per degree, the width in degrees is ours. */
    misura: () => {
      if (vista) mostra(vista)
    },
    /** Aladin's own requests pass here: a tile that comes is the map arrived, a 504 its silence;
     *  a 404 is a place without sky. */
    chiede: async (dove: RequestInfo | URL, come?: RequestInit): Promise<Response> => {
      const url = dove instanceof Request ? dove.url : String(dove)
      const tessera = attuale !== "" && url.includes(attuale + "/") && TESSERA.test(url)
      const r = await fetch(dove, come).catch((e: unknown) => {
        if (tessera) esito("muta")
        throw e
      })
      if (tessera && r.ok) esito("arrivata")
      else if (tessera && r.status !== 404) esito("muta")
      return r
    },
  }
}
