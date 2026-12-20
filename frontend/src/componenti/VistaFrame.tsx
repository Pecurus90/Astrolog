import { t } from "../i18n"
import { Icona } from "./Icona"

/** The preview's zoom: the whole frame, its centre, or its four corners and edges. */
export type Ingrandimento = "intero" | "centro" | "angoli"

/** A frame's picture as decoded: where it is and its size in pixels. */
export interface FotoDelFrame {
  src: string
  w: number
  h: number
}

// zoom choices with the sprite's icon and their words
const ZOOM: { k: Ingrandimento; l: "whole" | "centre" | "corners" }[] = [
  { k: "intero", l: "whole" },
  { k: "centro", l: "centre" },
  { k: "angoli", l: "corners" },
]
// the 3 x 3 sheet's cells, top row first (ADR 0051), as column and row
const FOGLIO = [0, 1, 2].flatMap((r) => [0, 1, 2].map((c) => [c, r] as const))

/** The viewBoxes of the cells: the whole picture, or cells of the 3 x 3 sheet the backend draws. */
function scatole(foto: FotoDelFrame, zoom: Ingrandimento): string[] {
  const { w, h } = foto
  const cella = ([c, r]: readonly [number, number]) =>
    `${(c * w) / 3} ${(r * h) / 3} ${w / 3} ${h / 3}`
  if (zoom === "intero") return [`0 0 ${w} ${h}`]
  return zoom === "centro" ? [cella([1, 1])] : FOGLIO.map(cella)
}

/**
 * The frame's picture with its zoom (board v139 `VistaFrame`): one 3:2 cell for Intero and
 * Centro, nine for the corners; the photo whole inside each cell; over it the zoom and full screen.
 */
export function VistaFrame({
  foto,
  zoom,
  setZoom,
  schermo,
  nome,
  schermoL,
}: {
  foto: FotoDelFrame | null
  zoom: Ingrandimento
  setZoom: (z: Ingrandimento) => void
  /** Full screen: open it from the page, close it from full screen. */
  schermo: () => void
  /** The file's name, for who listens. */
  nome: string
  schermoL: string
}) {
  const celle = scatole(foto ?? { src: "", w: 3, h: 2 }, zoom)
  return (
    <>
      <div
        className={
          zoom === "angoli" ? "al-sel__centro-4 al-sel__centro-4--angoli" : "al-sel__centro-4"
        }
        role="img"
        aria-label={t("selection.frame.image", { file: nome })}
      >
        {celle.map((vb, i) => (
          <svg
            key={`${vb}${i}`}
            className="al-c-vista-frame__grafico al-sfondo"
            viewBox={vb}
            width="100%"
            preserveAspectRatio="xMidYMid meet"
          >
            {foto && <image href={foto.src} x="0" y="0" width={foto.w} height={foto.h} />}
          </svg>
        ))}
      </div>
      <div className="al-c-vista-frame__strato al-fondo--immagine-velo">
        <div
          className="al-riga al-riga--estesa al-spazio-1"
          role="radiogroup"
          aria-label={t("selection.frame.zoom")}
        >
          {ZOOM.map((o) => (
            <button
              key={o.k}
              type="button"
              className="al-bottone al-c-vista-frame__tondo-1"
              role="radio"
              aria-checked={o.k === zoom ? "true" : "false"}
              aria-label={t(`selection.frame.zoom.${o.l}`)}
              title={t(`selection.frame.zoom.${o.l}`)}
              onClick={() => setZoom(o.k)}
            >
              <Icona nome={`vista-${o.k}`} />
            </button>
          ))}
        </div>
        <button
          type="button"
          className="al-bottone al-c-vista-frame__tondo-2"
          onClick={schermo}
          aria-label={schermoL}
          title={schermoL}
        >
          <Icona nome="schermo-intero" />
        </button>
      </div>
    </>
  )
}
