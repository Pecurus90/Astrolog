import { type CSSProperties, type KeyboardEvent, useEffect, useRef, useState } from "react"

import {
  type CampoDelCorpo,
  type Corpo,
  type Faccia,
  useMappa,
  useMappeDeiCorpi,
  useNomeDellaLuna,
} from "./api/solare"
import { numero, t } from "./i18n"
import {
  centro,
  cimaDelCampo,
  nomeDelCorpo,
  poligono,
  type Punto,
  rettangolo,
  terminatore,
  vistaDelGlobo,
  zoomEntro,
} from "./PlannerSolareDati"
import {
  type Misure,
  type Posto,
  RUOTA,
  type Vista,
  useMisure,
  useRotella,
  useTrascina,
  useVista,
} from "./PlannerSolareGesti"
import { creaGlobo } from "./PlannerSolareGlobo"
import { LuneDiGiove } from "./PlannerSolareLune"
import type { PianoSolare } from "./PlannerSolareStato"

// the clip that keeps only the Sun's disc of its picture
const RITAGLIO = "solare-disco"

/** A picture ready to wrap; null while it comes or when there is none. */
function useImmaginePronta(src: string | null): HTMLImageElement | null {
  const [pronta, setPronta] = useState<HTMLImageElement | null>(null)
  useEffect(() => {
    setPronta(null)
    if (src === null) return undefined
    let via = false
    const im = new Image()
    im.onload = () => {
      if (!via) setPronta(im)
    }
    im.src = src
    return () => {
      via = true
    }
  }, [src])
  return pronta
}

/** The globe's canvas: the map and the rings brought once, then a frame at every change. */
export function Globo({
  corpo,
  faccia,
  posto,
  box,
}: {
  corpo: Corpo
  faccia: Faccia
  posto: Posto
  box: Misure
}) {
  const tela = useRef<HTMLCanvasElement>(null)
  const globo = useRef<ReturnType<typeof creaGlobo>>(null)
  const mappe = useMappeDeiCorpi().data
  const url = (k: string) => mappe?.maps.find((m) => m.key === k)?.url ?? null
  const mappa = useImmaginePronta(useMappa(url(corpo)))
  const striscia = useImmaginePronta(useMappa(corpo === "saturn" ? url("rings") : null))
  useEffect(() => {
    globo.current = tela.current && creaGlobo(tela.current)
    return () => {
      globo.current?.libera()
      globo.current = null
    }
  }, [])
  useEffect(() => globo.current?.mappa(mappa), [mappa])
  useEffect(() => globo.current?.anelli(striscia), [striscia])
  const anelli = mappe ? ([mappe.rings_from, mappe.rings_to] as const) : null
  useEffect(() => {
    if (box.w > 0)
      globo.current?.disegna(
        vistaDelGlobo(corpo, faccia, posto, anelli),
        box.w,
        box.h,
        window.devicePixelRatio || 1,
      )
  })
  return <canvas ref={tela} className="al-c-planner-solare__scena" data-corpo={corpo} />
}

/** The Sun of today, solar north turned to its place; without a picture the grey disc stays. */
export function Sole({
  faccia,
  posto,
  box,
  sole,
}: {
  faccia: Pick<Faccia, "axis_deg">
  posto: Posto
  box: Misure
  sole: PianoSolare["sole"]
}) {
  const lato = sole.dati && (2 * posto.r) / sole.dati.disc_fraction
  return (
    <>
      <span
        className="al-c-planner-solare__disco"
        data-corpo="fondo"
        style={
          {
            "--disco-x": `${posto.cx - posto.r}px`,
            "--disco-y": `${posto.cy - posto.r}px`,
            "--disco-d": `${2 * posto.r}px`,
          } as CSSProperties
        }
      />
      {sole.foto && lato && (
        // only the disc: the picture around it is black, the sky here is not
        <svg width={box.w} height={box.h} aria-hidden="true" className="al-c-planner-solare__scena">
          <clipPath id={RITAGLIO}>
            <circle r={posto.r} />
          </clipPath>
          <g transform={`translate(${posto.cx} ${posto.cy}) rotate(${-faccia.axis_deg})`}>
            <image
              href={sole.foto}
              x={-lato / 2}
              y={-lato / 2}
              width={lato}
              height={lato}
              clipPath={`url(#${RITAGLIO})`}
            />
          </g>
        </svg>
      )}
    </>
  )
}

/** The panels of the mosaic, numbered in the order to shoot them. */
function Pannelli({ corpo, campo, k }: { corpo: Corpo; campo: CampoDelCorpo | null; k: number }) {
  return (campo?.mosaic?.panels ?? []).map((p, i) => {
    const m = centro(p)
    return (
      <g key={`${m.x.toFixed(1)} ${m.y.toFixed(1)}`}>
        <polygon
          points={poligono(p, k)}
          fill="var(--cielo-accento)"
          fillOpacity={i === 0 && corpo === "moon" ? 0.16 : 0.04}
          stroke="var(--cielo-accento)"
          strokeWidth={1.25}
        />
        <text
          x={m.x * k}
          y={m.y * k + 5}
          fill="var(--bianco)"
          textAnchor="middle"
          data-peso="pieno"
          className="al-c-planner-eventi__etichetta"
        >
          {numero(i + 1)}
        </text>
      </g>
    )
  })
}

/** The Moon's terminator over the globe. */
function Terminatore({ faccia, r }: { faccia: Faccia; r: number }) {
  const ombra = terminatore(faccia, r)
  return (
    <path
      d={ombra.d}
      transform={`rotate(${ombra.giro})`}
      fill="none"
      stroke="var(--cielo-accento)"
      strokeWidth={1}
      strokeOpacity={0.6}
    />
  )
}

/** The sensor with the setup's name: it keeps its place, the body moves under it. */
export function Sensore({
  campo,
  nome,
  vista,
}: {
  campo: Pick<CampoDelCorpo, "field">
  nome: string
  vista: Pick<Vista, "mezzo" | "k">
}) {
  return (
    <g transform={`translate(${vista.mezzo.x} ${vista.mezzo.y})`}>
      <polygon
        points={poligono(campo.field, vista.k)}
        fill="none"
        stroke="var(--cielo-accento)"
        strokeWidth={2}
      />
      <text
        y={cimaDelCampo(campo.field) * vista.k - 10}
        fill="var(--cielo-accento)"
        textAnchor="middle"
        data-peso="forte"
        className="al-c-planner-eventi__etichetta"
      >
        {nome}
      </text>
    </g>
  )
}

/** The corner of North and East, px from the middle of a body. */
export const rosaDa = (largo: number, { cx, cy }: Pick<Posto, "cx" | "cy">): Punto => ({
  x: largo - 28 - cx,
  y: 128 - cy,
})

/** North and East, at the top right of the sky. */
export function Rosa({ largo }: { largo: number }) {
  const { x, y } = rosaDa(largo, { cx: 0, cy: 0 })
  return (
    <g transform={`translate(${x} ${y})`} stroke="var(--bianco)" strokeWidth={1.5}>
      <path d="M0 -26V0H-26" fill="none" />
      <text y={-31} textAnchor="middle" fill="var(--bianco)" stroke="none">
        {t("unit.compass.N")}
      </text>
      <text x={-31} y={4} textAnchor="end" fill="var(--bianco)" stroke="none">
        {t("unit.compass.E")}
      </text>
    </g>
  )
}

/** Over the body: the Moon's terminator, Jupiter's moons, the sensor or the panels, the zone, North and East. */
function Segni({
  corpo,
  faccia,
  piano,
  vista,
  box,
}: {
  corpo: Corpo
  faccia: Faccia
  piano: PianoSolare
  vista: Vista
  box: Misure
}) {
  const { campo, conMosaico, zona } = piano
  const { k, posto } = vista
  return (
    <svg
      width={box.w}
      height={box.h}
      aria-hidden="true"
      className="al-c-planner-solare__scena al-c-planner-solare__scena--disegno"
    >
      <g transform={`translate(${posto.cx} ${posto.cy})`}>
        {corpo === "moon" && <Terminatore faccia={faccia} r={posto.r} />}
        {corpo === "jupiter" && (
          <LuneDiGiove lune={faccia.moons} k={k} r={posto.r} rosa={rosaDa(box.w, posto)} />
        )}
        {conMosaico && <Pannelli corpo={corpo} campo={campo} k={k} />}
        {conMosaico && zona && (
          <rect
            {...rettangolo(zona, k)}
            fill="none"
            stroke="var(--bianco)"
            strokeWidth={1.25}
            strokeDasharray="5 4"
          />
        )}
      </g>
      {campo && !conMosaico && <Sensore campo={campo} nome={piano.setup.nome} vista={vista} />}
      <Rosa largo={box.w} />
    </svg>
  )
}

/** The name of what was touched on the Moon, over its place. */
function NomeToccato({ tocco, at, vista }: { tocco: Punto; at: string | null; vista: Vista }) {
  const nome = useNomeDellaLuna(tocco, at).data
  if (!nome) return null
  return (
    <span
      role="status"
      className="al-c-planner-solare__strato-15 al-fondo--cielo-accento al-tinta--cielo-accento-testo al-peso-600 al-c-planner-solare__blocco-3"
      style={
        {
          "--planner-solare-left": `${vista.posto.cx + tocco.x * vista.k}px`,
          "--planner-solare-top": `${vista.posto.cy + tocco.y * vista.k}px`,
        } as CSSProperties
      }
    >
      {nome.name}
    </span>
  )
}

/** Over the sky: the field is out of sight, or the Sun's picture did not come. */
function Avvertenza({
  corpo,
  volte,
  manca,
}: {
  corpo: Corpo
  volte: number | null
  manca: boolean
}) {
  if (volte === null && !manca) return null
  return (
    <span
      role="status"
      className="al-c-planner-solare__strato-16 al-filo al-fondo--carta al-testo al-testo--piccolo al-testo--pieno al-c-planner-solare__blocco-4"
      style={{ "--planner-solare-top": "var(--z-72)" } as CSSProperties}
    >
      {volte === null
        ? t("solar.stage.noSun")
        : t("solar.stage.huge", { n: numero(volte), corpo: nomeDelCorpo(corpo) })}
    </span>
  )
}

/**
 * **The body in the field** (tavola v139 PlannerSolare2 14-19): the globe as it is at that instant,
 * the sensor over it, the mosaic; dragged, zoomed, and on the Moon touched for a name.
 */
export function ScenaDelCorpo({
  corpo,
  faccia,
  piano,
  onTasto,
}: {
  corpo: Corpo
  faccia: Faccia
  piano: PianoSolare
  onTasto: (e: KeyboardEvent<HTMLDivElement>) => void
}) {
  const { ref, box } = useMisure()
  const vista = useVista(corpo, faccia, piano, box)
  // a name holds for the body and the hour it was asked at
  const [tocco, setTocco] = useState<Punto | null>(null)
  useEffect(() => setTocco(null), [corpo, piano.at])
  const { sguardo, setSguardo } = piano
  useRotella(ref, (e) =>
    setSguardo({ ...sguardo, zoom: zoomEntro(corpo, sguardo.zoom * RUOTA ** -e.deltaY) }),
  )
  const { gesto, gesti } = useTrascina(piano, vista, setTocco)
  const luna = corpo === "moon"
  return (
    <div
      ref={ref}
      role="application"
      tabIndex={0}
      aria-label={t(luna ? "solar.stage.moon" : "solar.stage", { corpo: nomeDelCorpo(corpo) })}
      className="al-c-planner-solare__strato-14 al-c-planner-solare__blocco-2"
      data-gesto={gesto}
      onKeyDown={onTasto}
      {...gesti}
    >
      {box.w > 0 && (
        <>
          {corpo === "sun" ? (
            <Sole faccia={faccia} posto={vista.posto} box={box} sole={piano.sole} />
          ) : (
            <Globo corpo={corpo} faccia={faccia} posto={vista.posto} box={box} />
          )}
          <Segni corpo={corpo} faccia={faccia} piano={piano} vista={vista} box={box} />
          {luna && tocco && <NomeToccato tocco={tocco} at={piano.ora} vista={vista} />}
          <Avvertenza
            corpo={corpo}
            volte={vista.volte}
            manca={corpo === "sun" && piano.sole.manca}
          />
        </>
      )}
    </div>
  )
}
