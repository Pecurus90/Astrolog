import { type CSSProperties, type KeyboardEvent, type PointerEvent, useRef, useState } from "react"

import { type PassaggioDiSatellite, useCartaStradale, useTesseraStradale } from "./api/eventi"
import { Avviso, NonDisponibile } from "./componenti/Avviso"
import { Icona } from "./componenti/Icona"
import { t } from "./i18n"
import {
  LATO,
  type Luogo,
  type Sguardo,
  type Tessera,
  avvicinato,
  contorno,
  sguardoDiPartenza,
  sullaMappa,
  tessereInVista,
  tracciato,
  trascinato,
  verso,
} from "./PlannerEventiMappaDati"
import { type Misure, useMisure, useRotella } from "./PlannerSolareGesti"

// px an arrow key moves the map
const PASSO = 80
// how much of the wheel is a step nearer: one notch
const TACCA = 100
// the arrow of the way the satellite goes, its tip at the origin
const PUNTA = "M-12 -7L0 0L-12 7"

// where each arrow moves the map, px
const TASTI: Readonly<Record<string, readonly [number, number]>> = {
  ArrowLeft: [PASSO, 0],
  ArrowRight: [-PASSO, 0],
  ArrowUp: [0, PASSO],
  ArrowDown: [0, -PASSO],
}

/** One tile of the street map, when it is here. */
function Quadro({ q, onMuta }: { q: Tessera; onMuta: () => void }) {
  const src = useTesseraStradale(q, onMuta)
  // half a pixel more, or the seams show
  return src && <image href={src} x={q.a.x} y={q.a.y} width={LATO + 0.5} height={LATO + 0.5} />
}

/** The strip over the streets: its two edges, the centre line, the way it goes, the site. */
function Striscia({
  s,
  sito,
  v,
  box,
  muta,
}: {
  s: PassaggioDiSatellite
  sito: Luogo
  v: Sguardo
  box: Misure
  /** Streets are missing: the dark line gets a light under it, or the dark ground hides it. */
  muta: boolean
}) {
  const qui = sullaMappa(sito, v, box)
  const freccia = verso(s, v, box)
  const posa = `translate(${freccia.a.x} ${freccia.a.y}) rotate(${freccia.giro})`
  const linea = tracciato(
    s.track.map((p) => p.line),
    v,
    box,
  )
  return (
    <>
      <path
        d={contorno(s, v, box)}
        fill="var(--cielo-accento)"
        fillOpacity={0.3}
        stroke="var(--cielo-accento)"
        strokeWidth={2}
      />
      {muta && (
        <g fill="none" stroke="var(--bianco)">
          <path d={linea} strokeWidth={5} />
          <path d={PUNTA} transform={posa} strokeWidth={7} />
        </g>
      )}
      <path
        d={linea}
        fill="none"
        stroke="var(--mappa-segno)"
        strokeWidth={2}
        strokeDasharray="8 6"
      />
      <path d={PUNTA} transform={posa} fill="none" stroke="var(--mappa-segno)" strokeWidth={3} />
      <circle
        cx={qui.x}
        cy={qui.y}
        r={7}
        fill="var(--mappa-segno)"
        stroke="var(--bianco)"
        strokeWidth={3}
      />
    </>
  )
}

/** The streets in sight, the strip over them, the site's name in its white pill. */
function Disegno({
  nome,
  strade,
  onMuta,
  ...posto
}: {
  s: PassaggioDiSatellite
  sito: Luogo
  nome: string
  v: Sguardo
  box: Misure
  /** Which time the streets are asked, and whether this time they do not come. */
  strade: { giro: number; mute: boolean }
  onMuta: () => void
}) {
  const { sito, v, box } = posto
  const qui = sullaMappa(sito, v, box)
  return (
    <>
      <svg width={box.w} height={box.h} aria-hidden="true" className="al-c-planner-eventi__scena">
        <rect width={box.w} height={box.h} fill="var(--mappa-fondo)" />
        {tessereInVista(v, box).map((q) => (
          <Quadro
            key={`${strade.giro}/${q.z}/${q.x}/${q.y}/${Math.round(q.a.x / LATO)}`}
            q={q}
            onMuta={onMuta}
          />
        ))}
        <Striscia {...posto} muta={strade.mute} />
      </svg>
      <span
        aria-hidden="true"
        className="al-mappa__nome"
        // [T] Mappa del transito v139, the site's name: 13 px right of the dot, 11 above
        style={{ "--nome-x": `${qui.x + 13}px`, "--nome-y": `${qui.y - 11}px` } as CSSProperties}
      >
        {nome}
      </span>
    </>
  )
}

/** The drag on the map: where it was taken, moved with the pointer. */
function useTrascinaMappa(muovi: (dx: number, dy: number) => void) {
  const presa = useRef<{ x: number; y: number } | null>(null)
  const lascia = () => {
    presa.current = null
  }
  return {
    onPointerDown: (e: PointerEvent<HTMLDivElement>) => {
      e.currentTarget.setPointerCapture(e.pointerId)
      presa.current = { x: e.clientX, y: e.clientY }
    },
    onPointerMove: (e: PointerEvent<HTMLDivElement>) => {
      if (!presa.current) return
      muovi(e.clientX - presa.current.x, e.clientY - presa.current.y)
      presa.current = { x: e.clientX, y: e.clientY }
    },
    onPointerUp: lascia,
    onPointerCancel: lascia,
  }
}

/** The map's foot: nearer, farther, back to the site, and who made it, always in sight. */
function Piede({
  chi,
  mute,
  onRiprova,
  onZoom,
  onSito,
}: {
  chi: { credit: string; credit_url: string }
  /** The streets do not come. */
  mute: boolean
  onRiprova: () => void
  onZoom: (passi: 1 | -1) => void
  onSito: () => void
}) {
  return (
    <div className="al-pannello al-pannello--sopra al-c-planner-eventi__strato-8">
      <div className="al-colonna al-spazio-4">
        <div className="al-riga al-spazio-4">
          <span className="al-c-planner-eventi__colonna-7">
            <span className="al-riga al-spazio-2">
              {([-1, 1] as const).map((p) => (
                <button
                  key={p}
                  type="button"
                  className="al-bottone al-bottone--tenue al-bottone--icona"
                  onClick={() => onZoom(p)}
                  aria-label={t(p > 0 ? "solar.zoom.in" : "solar.zoom.out")}
                >
                  <Icona nome={p > 0 ? "piu" : "meno"} />
                </button>
              ))}
              <button type="button" className="al-bottone al-bottone--tenue" onClick={onSito}>
                {t("events.map.site")}
              </button>
            </span>
          </span>
          <a
            className="al-c-planner-eventi__colonna-7 al-testo al-testo--nota al-testo--di-fila"
            href={chi.credit_url}
            target="_blank"
            rel="noopener"
          >
            {chi.credit}
          </a>
        </div>
        {mute && (
          <Avviso
            tipo="riga"
            segno="?"
            titolo={t("events.map.silent")}
            azione={t("action.retry")}
            onAzione={onRiprova}
          />
        )}
      </div>
    </div>
  )
}

/**
 * **The strip on the street map** (eventi.md): from where the satellite crosses the disc, its
 * centre line, and the site. The tiles come only while it is open, only those in sight.
 */
export function MappaDellaStriscia({
  s,
  sito,
  nome,
}: {
  s: PassaggioDiSatellite
  sito: Luogo
  nome: string
}) {
  const { ref, box } = useMisure()
  const { data: carta, isError, refetch } = useCartaStradale()
  const [strade, setStrade] = useState({ giro: 0, mute: false })
  const riprova = () => setStrade((p) => ({ giro: p.giro + 1, mute: false }))
  const [scelto, setScelto] = useState<Sguardo | null>(null)
  const zoom = { min: carta?.zoom_min ?? 0, max: carta?.zoom_max ?? 0 }
  const v = scelto ?? sguardoDiPartenza(sito, s, box, zoom)
  const girata = useRef(0)
  useRotella(ref, (e) => {
    girata.current -= e.deltaY
    const passi = Math.trunc(girata.current / TACCA)
    if (passi === 0) return
    girata.current -= passi * TACCA
    const r = ref.current?.getBoundingClientRect()
    const fermo = r && { x: e.clientX - r.left - box.w / 2, y: e.clientY - r.top - box.h / 2 }
    setScelto(avvicinato(v, passi, zoom, fermo))
  })
  const gesti = useTrascinaMappa((dx, dy) => setScelto((p) => trascinato(p ?? v, dx, dy)))
  const tasto = (e: KeyboardEvent) => {
    const d = TASTI[e.key]
    if (!d) return
    e.preventDefault()
    setScelto(trascinato(v, ...d))
  }
  return (
    <>
      <div
        ref={ref}
        role="application"
        tabIndex={0}
        aria-label={t("events.map", { sito: nome })}
        className="al-c-planner-eventi__strato-4 al-c-planner-solare__blocco-2"
        onKeyDown={tasto}
        {...gesti}
      >
        {box.w > 0 && carta && (
          <Disegno
            s={s}
            sito={sito}
            nome={nome}
            v={v}
            box={box}
            strade={strade}
            onMuta={() => setStrade((p) => ({ ...p, mute: true }))}
          />
        )}
      </div>
      {isError && (
        <div className="al-c-planner-eventi__strato-6">
          <NonDisponibile
            tipo="blocco"
            formato="desktop"
            titolo={t("events.map.failed")}
            riprova={() => void refetch()}
          />
        </div>
      )}
      {carta && (
        <Piede
          chi={carta}
          mute={strade.mute}
          onRiprova={riprova}
          onZoom={(p) => setScelto(avvicinato(v, p, zoom))}
          onSito={() => setScelto(null)}
        />
      )}
    </>
  )
}
