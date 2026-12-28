/**
 * The dome's engine (tavola v139 `cupola.js`): the drawing loop, the walks of the camera and the
 * hand's gestures. It draws only when something changes, and tells the page what to write over it.
 */
import { TextureLoader, WebGLRenderer } from "three"

import type { CartaDelCielo, Vista } from "../api/cupola"
import type { Bordo, V3 } from "./conti"
import { mappaDelCalore } from "./calore"
import { creaScena, type Tinta } from "./scena"
import { type Dati, type Segno, segniDelCielo } from "./segni"
import {
  type Camera,
  giriDi,
  type Inquadrato,
  ingrandita,
  inquadrato,
  lungoIlTratto,
  nelMondo,
  occhioDi,
  partenza,
  per,
  type Quadro,
  sguardoDi,
  trascinata,
  type Tratto,
  versoLaVista,
  vistaDi,
  volo,
  voltata,
} from "./vista"

/** What draws: three.js's renderer, or a test's. */
interface Disegnatore {
  setSize: WebGLRenderer["setSize"]
  render: WebGLRenderer["render"]
  dispose: () => void
}

/** What the page gives once, and what it hears back. */
export interface Avvio {
  tela: HTMLCanvasElement
  carta: CartaDelCielo
  vista: Vista
  tinta: Tinta
  /** The marks to write over the drawing, at every draw. */
  onSegni: (s: readonly Segno[]) => void
  /** The view changed by itself: a zoom past the dome, a flight. */
  onVista: (v: Vista) => void
  /** The stretch of sky in view, when the camera rests. */
  onCielo: (c: Inquadrato) => void
  /** A tap: the object under it, or null. */
  onScelto: (key: string | null) => void
  disegnatore?: (tela: HTMLCanvasElement, px: number) => Disegnatore
}

/** What changes with the page. */
export interface Stato extends Dati {
  bassa: Bordo
  alta: Bordo
}

// [T] cupola.js `tCal`, half of it: a stain is degrees wide
const CALORE = { largo: 360, alto: 180 }
// px a press may move and still be a tap
const FERMO = 5
// ms of rest after which the page asks the objects of the view
const RIPOSO_MS = 180

// the real drawer: see-through, as sharp as the screen
const conThree = (tela: HTMLCanvasElement, px: number): Disegnatore => {
  const r = new WebGLRenderer({ canvas: tela, antialias: true, alpha: true })
  r.setPixelRatio(px)
  r.setClearColor(0x000000, 0)
  return r
}

/** Starts the dome on a canvas. Throws where the browser has no WebGL. */
export function creaMotore(a: Avvio) {
  const px = Math.min(window.devicePixelRatio || 1, 2)
  const disegnatore = (a.disegnatore ?? conThree)(a.tela, px)
  const s = creaScena(a.carta, a.tinta, px)
  let camera: Camera | null = null
  let stato: Stato | null = null
  let quadro: Quadro = { largo: 1, alto: 1, sposta: 0 }
  let tratti: Tratto[] = []
  let cammino: { da: Camera; dal: number } | null = null
  // where the flight under way left from; null: no flight
  let daDove: Camera | null = null
  let vista = a.vista
  let sporco = false
  let giro = 0
  let riposo: ReturnType<typeof setTimeout> | undefined
  let sotto: (x: number, y: number) => string | null = () => null
  const calmo = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? false

  const segna = () => {
    sporco = true
    if (giro === 0) giro = requestAnimationFrame(passo)
  }

  // one step of the walk; the next begins where this one ends
  const cammina = (ora: number) => {
    const t = tratti[0]
    if (!t || !camera) return
    cammino ??= { da: camera, dal: ora }
    const k = calmo || t.ms === 0 ? 1 : Math.min(1, (ora - cammino.dal) / t.ms)
    camera = lungoIlTratto(cammino.da, t, k)
    if (k === 1) {
      tratti = tratti.slice(1)
      cammino = null
      if (tratti.length === 0) daDove = null
    }
    sporco = true
  }

  const disegna = () => {
    if (!stato || !camera) return
    const ora = sguardoDi(camera, stato.notte, stato.t, quadro)
    s.aggiorna(ora, stato.mostra, stato.riprese !== null)
    disegnatore.render(s.scena, s.camera)
    const scritto = segniDelCielo(stato, ora)
    sotto = scritto.sotto
    a.onSegni(scritto.segni)
    const v = vistaDi(camera)
    if (v !== vista && tratti.length === 0) a.onVista((vista = v))
    clearTimeout(riposo)
    const guarda = inquadrato(camera, ora.giri, quadro)
    riposo = setTimeout(() => a.onCielo(guarda), RIPOSO_MS)
  }

  function passo(ora: number) {
    giro = 0
    cammina(ora)
    if (sporco) {
      sporco = false
      disegna()
    }
    if (tratti.length > 0) segna()
  }

  const vai = (t: Tratto[]) => {
    tratti = t
    daDove = null
    cammino = null
    segna()
  }
  const vaiAllaVista = (v: Vista) => {
    if (!camera) return
    vista = v
    vai([{ a: versoLaVista(camera, v), ms: 1300 }])
  }
  // the camera at the end of the walk under way: the world is turned as it will be there
  const arrivo = (c: Camera) => tratti.reduce((q, t) => lungoIlTratto(q, t, 1), c)
  const volta = (cerca: (c: Camera, st: Stato) => V3 | null) => {
    if (!stato || !camera) return
    const c = arrivo(camera)
    const w = cerca(c, stato)
    if (w) vai([...tratti, voltata(c, w)])
  }
  // where a place of the sky stands; null: the ground hides it
  const posto = (c: Camera, st: Stato, ra: number, dec: number): V3 | null => {
    const w = nelMondo(giriDi(c, st.notte, st.t), ra, dec)
    return c.sfera < 0.5 && w[1] < 0 ? null : w
  }
  const zoom = (di: number) => {
    if (!camera || tratti.length > 0) return
    const n = ingrandita(camera, di)
    if (typeof n === "string") {
      a.onVista(n)
      return vaiAllaVista(n)
    }
    camera = n
    segna()
  }

  const staccaGesti = gesti(a.tela, {
    trascina: (dx, dy) => {
      if (!camera) return
      // a flight and a change of view get there: stopped halfway, the ground would stay tilted
      if (daDove || tratti[0]?.a.dentro !== undefined) return
      tratti = []
      cammino = null
      camera = trascinata(camera, dx, dy, quadro.alto)
      segna()
    },
    zoom,
    tocca: (x, y) => a.onScelto(sotto(x, y)),
  })

  return {
    /** The page's state; the first one places the camera. */
    dai: (nuovo: Stato) => {
      const prima = stato
      stato = nuovo
      camera ??= partenza(a.vista, nuovo.notte.sud)
      const cambia = (k: keyof Stato) => nuovo[k] !== prima?.[k]
      if (cambia("oggetti")) s.conOggetti(nuovo.oggetti)
      if (nuovo.riprese && cambia("riprese"))
        s.conCalore(mappaDelCalore(nuovo.riprese, CALORE.largo, CALORE.alto), CALORE)
      if (cambia("bassa") || cambia("alta") || cambia("minima"))
        s.conBordi(nuovo.bassa, nuovo.alta, nuovo.minima)
      // a new list, and nobody chosen: the sky shows where its first ones are
      if (cambia("numeri") && !nuovo.scelto) volta(versoLaLista)
      segna()
    },
    misura: (q: Quadro) => {
      quadro = q
      disegnatore.setSize(q.largo, q.alto, false)
      segna()
    },
    viaLattea: (url: string) =>
      void new TextureLoader().load(url, (t) => (s.conViaLattea(t), segna())),
    /** Walks to a view, unless it is there. */
    vista: (v: Vista) => {
      if (v === vista) return
      vaiAllaVista(v)
      // the walk ends on who is chosen, or on the list
      const o = stato?.scelto
      volta(o ? (c, st) => posto(c, st, o.ra, o.dec) : versoLaLista)
    },
    /** Turns to a place of the sky, after the walk under way. */
    volta: (ra: number, dec: number) => volta((c, st) => posto(c, st, ra, dec)),
    /** Flies to a place until `campo` degrees fill the view: the ms it takes, 0 from under. */
    vola: (ra: number, dec: number, campo: number): number => {
      if (!stato || !camera) return 0
      // a change of view under way ends first: the flight leaves from there
      const c = arrivo(camera)
      const w = posto(c, stato, ra, dec)
      if (!w) return 0
      const t = [...tratti, ...volo(c, w, campo)]
      vai(t)
      daDove = c
      return calmo ? 0 : t.reduce((q, x) => q + x.ms, 0)
    },
    /** Calls the flight off: back to where one was looking from. */
    annulla: () => {
      if (daDove) vai([{ a: daDove, ms: 900 }])
    },
    zoom,
    distruggi: () => {
      cancelAnimationFrame(giro)
      clearTimeout(riposo)
      staccaGesti()
      s.libera()
      disegnatore.dispose()
    },
  }
}

/** Where to turn for the list: the most shot on the sphere; over the dome, the middle of its rows
 *  that are up, unless half of them are in front already. Null: stay. */
export function versoLaLista(c: Camera, st: Stato): V3 | null {
  if (c.dentro > 0.5) return null
  const giri = giriDi(c, st.notte, st.t)
  const dove = st.numeri.map((o) => nelMondo(giri, o.ra, o.dec))
  if (c.sfera > 0.5) return dove[0] ?? null
  const su = dove.filter((w) => w[1] > 0)
  const { davanti } = occhioDi(c, { largo: 1, alto: 1, sposta: 0 })
  const visti = su.filter((w) => per(w, davanti) < 0).length
  if (su.length === 0 || visti * 2 >= su.length) return null
  return su.reduce((q, w) => [q[0] + w[0], q[1] + w[1], q[2] + w[2]], [0, 0, 0] as V3)
}

/** The engine as the page holds it. */
export type Motore = ReturnType<typeof creaMotore>

/** Drag, pinch, wheel and tap on the canvas; the answer takes them off. */
function gesti(
  tela: HTMLCanvasElement,
  g: {
    trascina: (dx: number, dy: number) => void
    zoom: (di: number) => void
    tocca: (x: number, y: number) => void
  },
): () => void {
  const dita = new Map<number, { x: number; y: number }>()
  let mosso = 0
  let pinza = 0
  const giu = (e: PointerEvent) => {
    tela.setPointerCapture?.(e.pointerId)
    if (dita.size === 0) mosso = 0
    dita.set(e.pointerId, { x: e.clientX, y: e.clientY })
    tela.dataset["presa"] = "trascina"
  }
  const muovi = (e: PointerEvent) => {
    const prima = dita.get(e.pointerId)
    if (!prima) return
    dita.set(e.pointerId, { x: e.clientX, y: e.clientY })
    const [uno, due] = [...dita.values()]
    if (uno && due) {
      const larga = Math.hypot(uno.x - due.x, uno.y - due.y)
      if (pinza > 0 && larga > 0) g.zoom(pinza / larga)
      pinza = larga
      mosso = Infinity
      return
    }
    const [dx, dy] = [e.clientX - prima.x, e.clientY - prima.y]
    mosso += Math.abs(dx) + Math.abs(dy)
    if (mosso >= FERMO) g.trascina(dx, dy)
  }
  const su = (e: PointerEvent) => {
    if (!dita.delete(e.pointerId)) return
    pinza = 0
    if (dita.size > 0) return
    tela.dataset["presa"] = "libera"
    if (mosso >= FERMO || e.type === "pointercancel") return
    const r = tela.getBoundingClientRect()
    g.tocca(e.clientX - r.left, e.clientY - r.top)
  }
  const rotella = (e: WheelEvent) => {
    e.preventDefault()
    // [T] cupola.js: a line of the wheel is worth thirty px
    g.zoom(1.0015 ** (e.deltaY * (e.deltaMode ? 30 : 1)))
  }
  const via = new AbortController()
  const con = { signal: via.signal }
  tela.addEventListener("pointerdown", giu, con)
  tela.addEventListener("pointermove", muovi, con)
  tela.addEventListener("pointerup", su, con)
  tela.addEventListener("pointercancel", su, con)
  // the names over the canvas do not stop the wheel
  ;(tela.parentElement ?? tela).addEventListener("wheel", rotella, { ...con, passive: false })
  return () => via.abort()
}
