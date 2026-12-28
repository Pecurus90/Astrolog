import { type PointerEvent, useCallback, useEffect, useRef, useState } from "react"

import { type MappaDelCielo, useMappeDelCielo } from "./api/cielo"
import {
  campoVisivo,
  type Domanda,
  type Mappa,
  type Posto,
  type Risposta,
  type Scarto,
  type Segno,
} from "./cielo/messaggi"
import { type Chiave, t } from "./i18n"
import { lettoDalBrowser, scrittoNelBrowser } from "./memoriaDelBrowser"
import { type Campo, type Qui, useOggetti } from "./PlannerInquadraOggetti"
import type { Disposizione } from "./PlannerInquadraSchema"

// Where the browser keeps the map chosen last.
const RICORDA = "astrolog.cielo.mappa"
// [T] px from the sky's bottom to Aladin's logo: above the ruler, that a narrow page widens
const LOGO = 92
// [T] Planner v139 `su`: under 3 px a press is a tap, not a drag
const TOCCO = 3

/** Each map's name (tavola v139 Planner, `SV`). */
export const NOMI: Record<MappaDelCielo["key"], Chiave> = {
  dss2: "planner.sky.map.dss2",
  panstarrs: "planner.sky.map.panstarrs",
  ha: "planner.sky.map.ha",
  oiii: "planner.sky.map.oiii",
  sii: "planner.sky.map.sii",
  ohs: "planner.sky.map.ohs",
  ha_south: "planner.sky.map.haSouth",
  dust: "planner.sky.map.dust",
}
// The part of the sky a map covers, when it is not the northern one.
const ZONE: Partial<Record<MappaDelCielo["key"], Chiave>> = {
  panstarrs: "planner.sky.zone.panstarrs",
  ha_south: "planner.sky.zone.south",
}

/** What the sky under the field is doing: on its way, there, silent, or not for this browser. */
export type StatoDelCielo = "carico" | "arrivata" | "muta" | "senza"

/** A map as Aladin's frame takes it. */
const perAladin = (m: MappaDelCielo): Mappa => ({
  url: m.url,
  formato: m.format,
  aspetto: m.look,
})

/** The map chosen and the one shown: outside its sky a map is black, so DSS2, the list's first,
 *  takes its place and it is said. */
function useMappa(dec: number, attivo: boolean) {
  const [scelta, setScelta] = useState(() => lettoDalBrowser(RICORDA))
  const mappe = useMappeDelCielo(dec, attivo).data ?? []
  const voluta = mappe.find((m) => m.key === scelta) ?? mappe[0]
  const mappa = voluta?.covered ? voluta : mappe[0]
  const copre =
    voluta && voluta !== mappa
      ? t("planner.sky.only", {
          mappa: t(NOMI[voluta.key]),
          zona: t(ZONE[voluta.key] ?? "planner.sky.zone.north"),
        })
      : null
  const scegli = (k: string) => {
    setScelta(k)
    scrittoNelBrowser(RICORDA, k)
  }
  return {
    mappe,
    mappa,
    scelta: voluta?.key ?? null,
    copre,
    scegli,
  }
}

/** The fade of the map shown toward DSS2, the list's first: how much of the map is seen, %, and
 *  DSS2 over it (`velo`) only while it is asked. */
function useDissolvenza(mappa: MappaDelCielo | undefined, dss2: MappaDelCielo | undefined) {
  const [quota, setQuota] = useState(100)
  const sfuma = mappa !== undefined && mappa !== dss2
  return {
    velo: sfuma && quota < 100 ? dss2 : undefined,
    quanto: 1 - quota / 100,
    /** The page's slider; null: DSS2 itself is shown. */
    dissolvenza: sfuma ? { nome: t(NOMI[mappa.key]), quota, cambia: setQuota } : null,
  }
}

/** Aladin's frame: what it says of itself, and the way to ask it. `onCentro`: a centre reached,
 *  `ultimo` when no other answer is on its way; `onPunto`: the place a tap asked. */
function useCornice(
  attivo: boolean,
  onCentro: (c: Posto, ultimo: boolean) => void,
  onPunto: (p: Posto | null) => void,
) {
  const cornice = useRef<HTMLIFrameElement>(null)
  const [pronta, setPronta] = useState(false)
  const [stato, setStato] = useState<StatoDelCielo>("carico")
  const [segno, setSegno] = useState<Scarto | null>(null)
  const [segni, setSegni] = useState<Readonly<Record<string, Segno>>>({})
  // the questions still without their centre: Aladin answers each, in order
  const attese = useRef(0)
  // the listener below is set once: it reads the page's latest gesture here
  const ascolta = useRef({ onCentro, onPunto })
  useEffect(() => {
    ascolta.current = { onCentro, onPunto }
  })
  useEffect(() => {
    if (!attivo) return
    const senti = (e: MessageEvent<Risposta>) => {
      if (e.source !== cornice.current?.contentWindow || e.origin !== window.location.origin) return
      const r = e.data
      if (r.tipo === "pronta") {
        attese.current = 0
        setPronta(true)
      } else if (r.tipo === "centro") {
        setSegno(r.oggetto)
        setSegni(r.segni)
        attese.current = Math.max(0, attese.current - 1)
        ascolta.current.onCentro(r.centro, attese.current === 0)
      } else if (r.tipo === "punto") ascolta.current.onPunto(r.posto)
      else setStato(r.tipo)
    }
    window.addEventListener("message", senti)
    return () => {
      window.removeEventListener("message", senti)
      // the frame goes with it: the next one says when it is ready
      setPronta(false)
    }
  }, [attivo])
  const chiedi = useCallback((x: Domanda) => {
    if (x.tipo === "mappa") setStato("carico")
    else if (x.tipo !== "tocco" && x.tipo !== "velo") attese.current += 1
    cornice.current?.contentWindow?.postMessage(x, window.location.origin)
  }, [])
  return { cornice, pronta, stato, segno, segni, chiedi }
}

/**
 * The photographed sky under the field (carta.md): which map, Aladin's frame and what it says,
 * the drag of the sky. The field stays put, the sky moves; the centre comes from Aladin.
 */
export function useCielo({
  attivo,
  centro,
  oggetto,
  campo,
  d,
  box,
  onCentro,
}: {
  attivo: boolean
  centro: Posto
  oggetto: Posto
  /** The setup's field, one panel; null: no setup. */
  campo: Campo | null
  d: Disposizione
  box: { w: number; h: number }
  /** The field's new centre, when the sky is let go. */
  onCentro: (c: Posto) => void
}) {
  // the centre while the sky moves; null: the field's own
  const [vivo, setVivo] = useState<Posto | null>(null)
  const [giro, setGiro] = useState(0)
  const presa = useRef<{ x: number; y: number; mossa: boolean } | null>(null)
  // the sky was pushed: once it is let go, the last centre that comes back is the field's new one
  const spinta = useRef(false)
  const [qui, setQui] = useState<Qui | null>(null)
  // the place on its way was asked with the keyboard
  const tasti = useRef(false)
  const { mappa, ...scelta } = useMappa(centro.dec, attivo)
  const { velo, quanto, dissolvenza } = useDissolvenza(mappa, scelta.mappe[0])
  const { cornice, pronta, stato, segno, segni, chiedi } = useCornice(
    attivo,
    (c, ultimo) => {
      if (presa.current || (spinta.current && !ultimo)) setVivo(c)
      else if (spinta.current) {
        spinta.current = false
        setVivo(null)
        onCentro(c)
      }
    },
    (posto) => setQui(posto && { posto, key: null, k: d.k, tasti: tasti.current }),
  )
  const sposta = (dx: number, dy: number) => {
    spinta.current = true
    chiedi({ tipo: "sposta", dx, dy })
  }

  // as text: every declination reads the list anew, and the same map is not to start over
  const chiesta = mappa && JSON.stringify(perAladin(mappa))
  useEffect(() => {
    if (pronta && chiesta) chiedi({ tipo: "mappa", ...(JSON.parse(chiesta) as Mappa) })
  }, [pronta, chiesta, giro, chiedi])
  // once the map under it is there: laid on an empty sky, Aladin takes it for the map
  const sopra = stato === "arrivata" && velo ? JSON.stringify(perAladin(velo)) : null
  useEffect(() => {
    if (!pronta) return
    chiedi({ tipo: "velo", mappa: sopra ? (JSON.parse(sopra) as Mappa) : null, quanto })
  }, [pronta, sopra, quanto, chiedi])

  // Aladin draws its centre in the middle of its frame: the frame's middle goes on the field's
  const altezza = 2 * Math.max(d.cy, box.h - d.cy)
  const fov = box.w > 0 ? campoVisivo(box.w, d.k) : 0
  const logo = d.cy + altezza / 2 - box.h + LOGO
  const oggetti = useOggetti({
    attivo: attivo && stato === "arrivata",
    centro,
    fov,
    quadro: { w: box.w, h: altezza },
    d,
    box,
    campo,
    segni,
    qui,
    setQui,
  })
  const { posti, acceso } = oggetti
  useEffect(() => {
    if (!pronta || !fov) return
    chiedi({
      tipo: "vista",
      ra: centro.ra,
      dec: centro.dec,
      fov,
      logo,
      oggetto: { ra: oggetto.ra, dec: oggetto.dec },
    })
  }, [pronta, centro.ra, centro.dec, fov, logo, oggetto.ra, oggetto.dec, chiedi])
  // after the view above: without one the frame has nothing to answer from
  const conVista = pronta && fov > 0
  useEffect(() => {
    if (conVista) chiedi({ tipo: "oggetti", posti })
  }, [conVista, posti, chiedi])

  /** What is `p` px from the field's centre: a label's object, else all that is under it. */
  const guarda = (p: Scarto, daiTasti: boolean) => {
    if (!acceso || oggetti.toccaSigla(p, daiTasti)) return
    tasti.current = daiTasti
    chiedi({ tipo: "tocco", ...p })
  }

  const lascia = (e: PointerEvent<HTMLDivElement>) => {
    const p = presa.current
    presa.current = null
    delete e.currentTarget.dataset["presa"]
    if (p && !p.mossa && e.type === "pointerup") {
      const r = e.currentTarget.getBoundingClientRect()
      guarda({ x: e.clientX - r.left - d.cx, y: e.clientY - r.top - d.cy }, false)
    }
    // a still push: its answer comes after the drag's last one, and is the centre to keep
    if (spinta.current) sposta(0, 0)
    else setVivo(null)
  }

  return {
    ...scelta,
    dissolvenza,
    attivo,
    cornice,
    /** The frame's size, px; its middle is the field's centre. */
    quadro: { w: box.w, h: altezza },
    stato,
    segno,
    oggetti,
    /** "What is here" at the field's centre, for the keyboard. */
    guardaAlCentro: () => guarda({ x: 0, y: 0 }, true),
    vivo,
    /** Who made what is seen: both maps, when one fades into the other. */
    credito: [mappa, velo].flatMap((m) => (m ? [m.credit] : [])).join(" \u{00b7} "),
    riprova: () => setGiro(giro + 1),
    spingi: (dx: number, dy: number) => {
      if (pronta) sposta(dx, dy)
    },
    gesti: {
      onPointerDown: (e: PointerEvent<HTMLDivElement>) => {
        // a button on the sky keeps its click: the capture would take it
        if (e.button > 0 || !pronta || (e.target as Element).closest("button")) return
        e.currentTarget.setPointerCapture(e.pointerId)
        e.currentTarget.dataset["presa"] = "trascina"
        presa.current = { x: e.clientX, y: e.clientY, mossa: false }
      },
      onPointerMove: (e: PointerEvent<HTMLDivElement>) => {
        const p = presa.current
        if (!p) return
        const [dx, dy] = [e.clientX - p.x, e.clientY - p.y]
        const mossa = p.mossa || Math.hypot(dx, dy) >= TOCCO
        if (!mossa) return
        sposta(dx, dy)
        presa.current = { x: e.clientX, y: e.clientY, mossa }
      },
      onPointerUp: lascia,
      onPointerCancel: lascia,
    },
  }
}

/** The sky's state and gestures, as the page draws them. */
export type Cielo = ReturnType<typeof useCielo>
