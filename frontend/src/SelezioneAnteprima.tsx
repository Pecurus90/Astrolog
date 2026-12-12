/**
 * **L'anteprima del frame** nella Selezione (tavola v82, righe 108-115 e 560-586; ADR 0051): la
 * foto scritta da chi misura, Intero, Centro ingrandito, Angoli e bordi 3 x 3, lo stretch per
 * frame o uguale per tutti, lo schermo intero. Formatta e basta: le foto le fa il backend.
 */
import { type TouchEvent, useEffect, useRef, useState } from "react"

import { api } from "./api/client"
import type { components } from "./api/schema"
import { Finestra } from "./componenti/Finestra"
import { IconaATratto } from "./componenti/IconaATratto"
import { Pillola } from "./componenti/Pillola"
import type { Formato } from "./componenti/Tema"
import { type Chiave, t } from "./i18n"

// The preview's zoom: the whole frame, its centre, or its four corners.
export type Ingrandimento = "intero" | "centro" | "angoli"
// Which preview picture to fetch: the frame's own stretch, the group's shared one, or the tiles.
type View = components["schemas"]["View"]
// Whether a frame's previews are ready, coming later or never, and why.
type PreviewOut = components["schemas"]["PreviewOut"]

// API route of a frame's preview image in one view
const PATH = "/api/v1/selection/frames/{frame_id}/preview/{view}"
const TENUTE = 24 // [T] foto in memoria: il blink a 0,1 s e il frame dopo, senza rileggere
// px of horizontal swipe that moves to the next or previous frame
const SWIPE_PX = 50 // [D tavola v82: PV.te, 50 px]

// A fetched preview ready to show: its object URL and aspect ratio.
interface Foto {
  src: string
  /** Lato largo su lato alto: il riquadro prende la forma della foto. */
  forma: string
}

// preview loads by frame, view and signature, oldest first, for the in-memory cache
const memoria = new Map<string, Promise<Foto | null>>()
// previews already decoded, by the same key, for showing them at once
const fatte = new Map<string, Foto>()

// downloads a frame preview, decodes it once and returns its object URL and aspect ratio
async function leggi(id: number, view: View): Promise<Foto | null> {
  const { data } = await api.GET(PATH, {
    params: { path: { frame_id: id, view } },
    parseAs: "blob",
  })
  if (!(data instanceof Blob)) return null
  // decoded once here, so the blink shows it at once; a browser without it gets a 3:2 box
  const bm =
    typeof createImageBitmap === "function" ? await createImageBitmap(data).catch(() => null) : null
  const forma = bm ? `${bm.width} / ${bm.height}` : "3 / 2"
  bm?.close()
  return { src: URL.createObjectURL(data), forma }
}

/** Una foto per chiave, letta una volta; le piu' vecchie oltre TENUTE si lasciano. */
function prendi(id: number, view: View, firma: string): Promise<Foto | null> {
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
  const [foto, setFoto] = useState<{ k: string; view: View; f: Foto | null } | null>(null)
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
    <div className="al-sel__provvisorio" role="note">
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

// preview zoom choices with their icons: whole frame, centre, corners
const ZOOM: { k: Ingrandimento; l: Chiave; d: string }[] = [
  { k: "intero", l: "selection.frame.zoom.whole", d: "M2.5 4.5h13v9h-13z" },
  { k: "centro", l: "selection.frame.zoom.centre", d: "M2.5 4.5h13v9h-13zM7 7.5h4v3h-4z" },
  {
    k: "angoli",
    l: "selection.frame.zoom.corners",
    d: "M2.5 3.5h13v11h-13zM6.8 3.5v11M11.2 3.5v11M2.5 7.2h13M2.5 10.8h13",
  },
]
// SVG path of the full-screen icon
const FULL = "M3 7V3h4M11 3h4v4M15 11v4h-4M7 15H3v-4"
// the 3 x 3 sheet's cells, top row first (ADR 0051): where each sits in the sheet
const CELLE = [
  "0% 0%",
  "50% 0%",
  "100% 0%",
  "0% 50%",
  "50% 50%",
  "100% 50%",
  "0% 100%",
  "50% 100%",
  "100% 100%",
]

/** I tondi sull'immagine: le tre viste e lo schermo intero. */
function Strato({
  zoom,
  setZoom,
  schermo,
}: {
  zoom: Ingrandimento
  setZoom: (z: Ingrandimento) => void
  schermo: () => void
}) {
  return (
    <div className="al-sel__strato-4">
      <div className="al-sel__riga-14" role="radiogroup" aria-label={t("selection.frame.zoom")}>
        {ZOOM.map((o) => (
          <button
            key={o.k}
            type="button"
            className="al-bottone al-sel__tondo-3"
            role="radio"
            aria-checked={o.k === zoom ? "true" : "false"}
            aria-label={t(o.l)}
            title={t(o.l)}
            onClick={() => setZoom(o.k)}
          >
            <IconaATratto d={o.d} lato={18} quadro={18} />
          </button>
        ))}
      </div>
      <button
        type="button"
        className="al-bottone al-sel__tondo-4"
        onClick={schermo}
        aria-label={t("selection.frame.fullscreen")}
        title={t("selection.frame.fullscreen")}
      >
        <IconaATratto d={FULL} lato={18} quadro={18} />
      </button>
    </div>
  )
}

/** La foto nelle sue celle: una per Intero e Centro, nove per gli angoli. */
function Celle({ foto, zoom, nome }: { foto: Foto | null; zoom: Ingrandimento; nome: string }) {
  const celle = zoom === "angoli" ? CELLE : zoom === "centro" ? ["50% 50%"] : [null]
  return (
    <div
      className={
        zoom === "angoli" ? "al-sel__centro-4 al-sel__centro-4--angoli" : "al-sel__centro-4"
      }
      role="img"
      aria-label={t("selection.frame.image", { file: nome })}
    >
      {celle.map((c, i) => (
        <div
          key={c ?? i}
          className="al-sel__grafico-1"
          style={
            foto
              ? {
                  aspectRatio: foto.forma,
                  backgroundImage: `url(${foto.src})`,
                  backgroundSize: c === null ? "100% 100%" : "300% 300%",
                  backgroundPosition: c ?? "0 0",
                }
              : undefined
          }
        />
      ))}
    </div>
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
    <div className="al-sel__blocco-9" onTouchStart={inizio} onTouchEnd={fine}>
      <Celle foto={foto} zoom={zoom} nome={nome} />
      <Strato zoom={zoom} setZoom={setZoom} schermo={schermo} />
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
      <div className="al-sel__riga-38">
        <span className="al-sel__colonna-12">
          <b className="al-sel__testo-40">{nome}</b>
          <span className="al-sel__testo-29">{sotto}</span>
        </span>
        <span className="al-sel__riga-39">
          {t("selection.frame.fullscreen.keys")}
          <button
            type="button"
            className="al-bottone al-sel__tondo-7"
            onClick={chiudi}
            aria-label={t("selection.frame.fullscreen.back")}
          >
            {"\u00d7"}
          </button>
        </span>
      </div>
      <div className="al-sel__riga-40">
        {testo ? (
          <p className="al-sel__testo-29" role="note">
            {testo}
          </p>
        ) : (
          <div className="al-sel__blocco-23">
            <Celle foto={foto} zoom={zoom} nome={nome} />
            <Strato zoom={zoom} setZoom={setZoom} schermo={chiudi} />
          </div>
        )}
      </div>
      <div className="al-sel__riga-15">
        <button
          type="button"
          className="al-bottone al-sel__tondo-8"
          onClick={() => vai(-1)}
          aria-label={t("shot.prev")}
        >
          {"\u2039"}
        </button>
        {!tel && (
          <button
            type="button"
            className="al-bottone al-sel__tondo-5 al-sel__tondo-5--pericolo al-sel__tondo-5--su-immagine"
            onClick={scarta}
            aria-pressed={ko.p ? "true" : "false"}
            aria-label={ko.l}
          >
            {"\u2715"}
          </button>
        )}
        <span className="al-sel__blocco-24">{pos}</span>
        {!tel && (
          <button
            type="button"
            className="al-bottone al-sel__tondo-5 al-sel__tondo-5--tieni al-sel__tondo-5--su-immagine"
            onClick={tieni}
            aria-pressed={ok.p ? "true" : "false"}
            aria-label={ok.l}
          >
            {"\u2713"}
          </button>
        )}
        <button
          type="button"
          className="al-bottone al-sel__tondo-8"
          onClick={() => vai(1)}
          aria-label={t("shot.next")}
        >
          {"\u203a"}
        </button>
      </div>
    </Finestra>
  )
}
