/**
 * **L'anteprima del frame** nella Selezione (tavola v139, `VistaFrame` e `PVF`; ADR 0051): la
 * foto scritta da chi misura, Intero, Centro ingrandito, Angoli e bordi 3 x 3, lo stretch per
 * frame o uguale per tutti, lo schermo intero. Formatta e basta: le foto le fa il backend.
 */
import { type CSSProperties, type TouchEvent, useEffect, useRef, useState } from "react"

import { api } from "./api/client"
import type { components } from "./api/schema"
import { Finestra } from "./componenti/Finestra"
import { SceltaIcone, type VoceIcona } from "./componenti/SceltaIcone"
import { Pillola } from "./componenti/Pillola"
import type { Formato } from "./componenti/Tema"
import { type FotoDelFrame, type Ingrandimento, VistaFrame } from "./componenti/VistaFrame"
import { t } from "./i18n"

// Which preview picture to fetch: the frame's own stretch, the group's shared one, or the tiles.
type View = components["schemas"]["View"]
// Whether a frame's previews are ready, coming later or never, and why.
type PreviewOut = components["schemas"]["PreviewOut"]

// API route of a frame's preview image in one view
const PATH = "/api/v1/selection/frames/{frame_id}/preview/{view}"
const TENUTE = 24 // [T] foto in memoria: il blink a 0,1 s e il frame dopo, senza rileggere
// px of horizontal swipe that moves to the next or previous frame
const SWIPE_PX = 50 // [D tavola v82: PV.te, 50 px]

// preview loads by frame, view and signature, oldest first, for the in-memory cache
const memoria = new Map<string, Promise<FotoDelFrame | null>>()
// previews already decoded, by the same key, for showing them at once
const fatte = new Map<string, FotoDelFrame>()

// downloads a frame preview, decodes it once and returns its object URL and size
async function leggi(id: number, view: View): Promise<FotoDelFrame | null> {
  const { data } = await api.GET(PATH, {
    params: { path: { frame_id: id, view } },
    parseAs: "blob",
  })
  if (!(data instanceof Blob)) return null
  // decoded once here, so the blink shows it at once; a browser without it gets a 3:2 photo
  const bm =
    typeof createImageBitmap === "function" ? await createImageBitmap(data).catch(() => null) : null
  const misura = bm ? { w: bm.width, h: bm.height } : { w: 3, h: 2 }
  bm?.close()
  return { src: URL.createObjectURL(data), ...misura }
}

/** Una foto per chiave, letta una volta; le piu' vecchie oltre TENUTE si lasciano. */
function prendi(id: number, view: View, firma: string): Promise<FotoDelFrame | null> {
  const k = `${id}/${view}/${firma}`
  const c = memoria.get(k)
  if (c) {
    memoria.delete(k)
    memoria.set(k, c)
    return c
  }
  const p = leggi(id, view)
    .then((f) => {
      if (!f)
        memoria.delete(k) // "not yet": asked again next time
      else if (memoria.get(k) === p) fatte.set(k, f)
      else URL.revokeObjectURL(f.src) // let go while in flight: nobody revokes it later
      return f
    })
    .catch(() => {
      memoria.delete(k)
      return null
    })
  memoria.set(k, p)
  for (const vecchia of [...memoria.keys()].slice(0, Math.max(0, memoria.size - TENUTE))) {
    memoria.delete(vecchia)
    const f = fatte.get(vecchia)
    if (f) URL.revokeObjectURL(f.src)
    fatte.delete(vecchia)
  }
  return p
}

/** La vista che serve: `tiles` per centro e angoli, se no la foto dello stretch scelto. */
export function vistaDi(zoom: Ingrandimento, uguale: boolean): View {
  if (zoom !== "intero") return "tiles"
  return uguale ? "same" : "own"
}

/** Ogni lettura dei frame (`giro`) richiede la foto: ready resta ready anche se la curva cambia,
 * e l'ETag del backend risponde 304 quando e' la stessa. */
const firmaDi = (p: PreviewOut, giro: number) => `${p.state}-${p.same}-${giro}`

/** La foto chiesta, e `manca` quando la rotta non l'ha data (cartella svuotata, errore). */
function useFoto(id: number, view: View, p: PreviewOut, giro: number, pronta: boolean) {
  const [foto, setFoto] = useState<{ k: string; view: View; f: FotoDelFrame | null } | null>(null)
  const k = `${id}/${view}/${firmaDi(p, giro)}`
  useEffect(() => {
    if (!pronta) return undefined
    let spento = false
    void prendi(id, view, firmaDi(p, giro)).then((f) => {
      if (!spento) setFoto({ k, view, f })
    })
    return () => {
      spento = true
    }
  }, [id, view, k, p, giro, pronta])
  // the last photo of the same view stays until the next is in: the blink does not flash empty;
  // another view (whole vs sheet) does not, or the cells would cut the wrong photo
  return {
    foto: pronta && foto?.view === view ? foto.f : null,
    manca: pronta && foto?.k === k && foto.f === null,
  }
}

/** Il perche' al posto della foto (tavola, `.provvisorio`). */
export function Nota({ testo }: { testo: string }) {
  return (
    <div className="al-sel__provvisorio al-interno al-testo al-testo--testo" role="note">
      <Pillola forma="segno" esito="mancante" fondo="carta2" />
      <span>{testo}</span>
    </div>
  )
}

/** Il frame dopo si legge prima, nella vista di adesso: il blink non aspetta la rete. */
export function usePrecarica(id: number | null, view: View, p: PreviewOut | null, giro: number) {
  const pronta = p !== null && (view === "same" ? p.same === "ready" : p.state === "ready")
  const firma = p ? firmaDi(p, giro) : ""
  useEffect(() => {
    if (id !== null && pronta) void prendi(id, view, firma)
  }, [id, view, firma, pronta])
}

/** A frame's outcome as given: pressed, its words, what a press does. */
export interface Gesto {
  p: boolean
  l: string
  on: () => void
}

/** Scarta e Tieni (tavola v139, "Esito del frame"): le due voci con la croce e la spunta. */
export function EsitoDelFrame({ ko, ok, tasti = true }: { ko: Gesto; ok: Gesto; tasti?: boolean }) {
  const voce = (g: Gesto, icona: string, tasto: string): VoceIcona => ({
    l: g.l,
    icona,
    sel: g.p,
    on: g.on,
    titolo: tasti ? `${g.l} (${tasto})` : g.l,
  })
  return (
    <SceltaIcone
      etichetta={t("selection.frame.outcome")}
      voci={[voce(ko, "croce", "S"), voce(ok, "spunta", "T")]}
    />
  )
}

/** Il riquadro della foto, nella pagina: tocca e scorri di lato per il frame dopo. */
export function Quadro({
  id,
  nome,
  p,
  zoom,
  setZoom,
  uguale,
  vai,
  schermo,
  giro,
}: {
  id: number
  nome: string
  p: PreviewOut
  /** Quando i frame sono stati letti: a ogni lettura la foto si richiede. */
  giro: number
  zoom: Ingrandimento
  setZoom: (z: Ingrandimento) => void
  uguale: boolean
  vai: (d: number) => boolean
  schermo: () => void
}) {
  const view = vistaDi(zoom, uguale)
  const { foto, manca } = useFoto(id, view, p, giro, view !== "same" || p.same === "ready")
  const tocco = useRef<number | null>(null)
  const inizio = (e: TouchEvent) => {
    tocco.current = e.touches[0]?.clientX ?? null
  }
  const fine = (e: TouchEvent) => {
    const x = e.changedTouches[0]?.clientX
    const da = tocco.current
    tocco.current = null
    if (da !== null && x !== undefined && Math.abs(x - da) > SWIPE_PX) vai(x < da ? 1 : -1)
  }
  // the row said ready but the route gave none: the next round writes it again
  if (manca) return <Nota testo={t("selection.frame.noImage")} />
  return (
    <div
      className="al-sel__blocco-9 al-angolo-4 al-sfondo"
      style={{ "--sfondo": "var(--frame-fondo)" } as CSSProperties}
      onTouchStart={inizio}
      onTouchEnd={fine}
    >
      <VistaFrame
        foto={foto}
        zoom={zoom}
        setZoom={setZoom}
        schermo={schermo}
        nome={nome}
        schermoL={t("selection.frame.fullscreen")}
      />
    </div>
  )
}

/** Il frame a schermo intero (tavola, `PVF`): frecce, S, T, Esc per tornare. */
export function SchermoIntero({
  id,
  nome,
  sotto,
  pos,
  p,
  nota,
  zoom,
  setZoom,
  uguale,
  tel,
  formato,
  vai,
  scarta,
  tieni,
  ko,
  ok,
  chiudi,
  giro,
}: {
  id: number
  giro: number
  nome: string
  /** Notte, ora, gruppo, stato: la riga sotto il nome. */
  sotto: string
  pos: string
  p: PreviewOut
  /** Il perche' quando la foto non c'e', come nella pagina. */
  nota: string | null
  zoom: Ingrandimento
  setZoom: (z: Ingrandimento) => void
  uguale: boolean
  tel: boolean
  formato: Formato
  vai: (d: number) => boolean
  scarta: () => void
  tieni: () => void
  ko: { p: boolean; l: string }
  ok: { p: boolean; l: string }
  chiudi: () => void
}) {
  const view = vistaDi(zoom, uguale)
  const { foto, manca } = useFoto(
    id,
    view,
    p,
    giro,
    p.state === "ready" && (view !== "same" || p.same === "ready"),
  )
  const testo = nota ?? (manca ? t("selection.frame.noImage") : null)
  const gesti = useRef({ vai, scarta, tieni, tel })
  gesti.current = { vai, scarta, tieni, tel }
  useEffect(() => {
    const tasto = (e: KeyboardEvent) => {
      const k = e.key.toLowerCase()
      const g = gesti.current
      if (k === "arrowright" || k === "arrowleft") g.vai(k === "arrowright" ? 1 : -1)
      else if (k === "s" && !g.tel) g.scarta()
      else if (k === "t" && !g.tel) g.tieni()
      else return
      e.preventDefault()
    }
    document.addEventListener("keydown", tasto)
    return () => document.removeEventListener("keydown", tasto)
  }, [])
  return (
    <Finestra
      larghezza="schermo"
      testa={false}
      titolo={t("selection.frame.fullscreen.title")}
      formato={formato}
      onChiudi={chiudi}
    >
      <div className="al-riga al-a-capo al-tra al-spazio-4">
        <span className="al-colonna al-spazio-1 al-riducibile">
          <b className="al-testo al-testo--testo al-testo--forte">{nome}</b>
          <span className="al-testo al-testo--piccolo">{sotto}</span>
        </span>
        <span className="al-riga al-spazio-3 al-testo al-testo--piccolo">
          {t("selection.frame.fullscreen.keys")}
          <button
            type="button"
            className="al-bottone al-sel__tondo-7 al-tondo"
            onClick={chiudi}
            aria-label={t("selection.frame.fullscreen.back")}
          >
            {"\u00d7"}
          </button>
        </span>
      </div>
      <div className="al-sel__riga-40">
        {testo ? (
          <Nota testo={testo} />
        ) : (
          <div
            className="al-sel__blocco-23 al-sfondo"
            style={{ "--sfondo": "var(--frame-fondo)" } as CSSProperties}
          >
            <VistaFrame
              foto={foto}
              zoom={zoom}
              setZoom={setZoom}
              schermo={chiudi}
              nome={nome}
              schermoL={t("selection.frame.fullscreen")}
            />
          </div>
        )}
      </div>
      <div className="al-riga al-centra al-spazio-4">
        <button
          type="button"
          className="al-bottone al-sel__tondo-8 al-tondo"
          onClick={() => vai(-1)}
          aria-label={t("shot.prev")}
        >
          {"\u2039"}
        </button>
        {!tel && (
          <EsitoDelFrame ko={{ ...ko, on: scarta }} ok={{ ...ok, on: tieni }} tasti={false} />
        )}
        <span className="al-sel__blocco-24 al-testo--centro al-testo al-testo--piccolo">{pos}</span>
        <button
          type="button"
          className="al-bottone al-sel__tondo-8 al-tondo"
          onClick={() => vai(1)}
          aria-label={t("shot.next")}
        >
          {"\u203a"}
        </button>
      </div>
    </Finestra>
  )
}
